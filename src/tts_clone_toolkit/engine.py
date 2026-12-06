from __future__ import annotations

"""CosyVoice3 zero-shot TTS wrapper used by the text-only CLI."""

import logging
import re
import sys
import time
import wave
from collections.abc import Iterator
from pathlib import Path

import numpy as np

from .config import PROJECT_ROOT, TTSConfig

LOGGER = logging.getLogger(__name__)


class TTSError(RuntimeError):
    """A user-facing TTS problem."""


def split_text(text: str, max_chars: int = 160) -> list[str]:
    """Split text at sentence boundaries, then by size.

    This keeps each zero-shot call short enough that the model does not have to
    generate one huge sentence in a single decoding pass.
    """
    value = (text or "").strip()
    if not value:
        return []
    if max_chars < 1:
        raise ValueError("max_chars 必须大于 0")

    units = [part for part in re.split(r"(?<=[。！？!?；;])", value) if part.strip()]
    chunks: list[str] = []
    current = ""
    for unit in units:
        unit = unit.strip()
        if not unit:
            continue
        if len(current) + len(unit) <= max_chars:
            current += unit
            continue
        if current:
            chunks.append(current.strip())
            current = ""
        while len(unit) > max_chars:
            chunks.append(unit[:max_chars].strip())
            unit = unit[max_chars:]
        current = unit
    if current.strip():
        chunks.append(current.strip())
    return [chunk for chunk in chunks if chunk]


class CosyVoice3Engine:
    """Load CosyVoice3 once and synthesize text in the reference voice."""

    def __init__(self, config: TTSConfig) -> None:
        self.config = config
        self.model_dir = Path(config.model_dir)
        self.ref_audio = Path(config.ref_audio)
        self.ref_text = config.ref_text
        self.speed = config.speed
        self.text_frontend = config.text_frontend
        self.ref_max_seconds = config.ref_max_seconds
        self._model = None
        self.sample_rate = 24000
        self._stream_token_hop_len = 25

    @property
    def loaded(self) -> bool:
        return self._model is not None

    def load(self) -> None:
        if self._model is not None:
            return
        if not self.model_dir.is_dir():
            raise TTSError(
                f"找不到 CosyVoice3 模型目录：{self.model_dir}\n"
                "请先下载 Fun-CosyVoice3-0.5B-2512（见 DOWNLOAD.md）。"
            )
        if not self.ref_audio.is_file():
            raise TTSError(
                f"找不到参考音频：{self.ref_audio}\n"
                "请放入 voices/sample/ref.wav，或修改 config.yaml 的 tts.ref_audio。"
            )
        if not self.ref_text.strip():
            raise TTSError("tts.ref_text 为空：请填写参考音频对应的文字稿")

        # CosyVoice imports modules through these paths.
        repo = PROJECT_ROOT / "third_party" / "CosyVoice"
        matcha = repo / "third_party" / "Matcha-TTS"
        for path in (str(matcha), str(repo)):
            if path not in sys.path:
                sys.path.insert(0, path)

        # wetext downloads normalization data on first use.  "off" avoids a
        # slow retry when the model host is unavailable; TTS still works.
        if self.text_frontend == "off":
            sys.modules["wetext"] = None

        try:
            import torch
            from cosyvoice.cli.cosyvoice import AutoModel
        except ImportError as exc:  # pragma: no cover
            raise TTSError(
                "无法导入 CosyVoice3，请先运行 setup.ps1 安装依赖："
                f"{exc}"
            ) from exc

        torch.backends.cudnn.benchmark = True
        torch.backends.cudnn.allow_tf32 = True
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.set_float32_matmul_precision("high")

        self._warn_reference_length()
        use_fp16 = bool(self.config.fp16)
        if not torch.cuda.is_available():
            LOGGER.warning("CUDA 不可用，CosyVoice3 将使用 CPU（会非常慢）；已关闭 fp16。")
            use_fp16 = False

        started = time.perf_counter()
        LOGGER.info("加载 CosyVoice3：%s", self.model_dir)
        self._model = AutoModel(
            model_dir=str(self.model_dir),
            fp16=use_fp16,
        )
        if self.text_frontend == "off":
            sys.modules.pop("wetext", None)
        self.sample_rate = int(self._model.sample_rate)
        inner_model = getattr(self._model, "model", None)
        self._stream_token_hop_len = int(getattr(inner_model, "token_hop_len", 25))
        LOGGER.info(
            "模型已加载（%.1fs），采样率 %d Hz",
            time.perf_counter() - started,
            self.sample_rate,
        )

        started = time.perf_counter()
        ok = self._model.add_zero_shot_spk(
            self.ref_text, str(self.ref_audio), "default"
        )
        if not ok:
            raise TTSError("参考音频注册失败（add_zero_shot_spk 返回 False）")
        LOGGER.info(
            "参考音色已注册（%.2fs）：%s",
            time.perf_counter() - started,
            self.ref_audio.name,
        )
        if self.config.warmup:
            self._warmup()

    def _warn_reference_length(self) -> None:
        if self.ref_max_seconds <= 0:
            return
        try:
            with wave.open(str(self.ref_audio), "rb") as handle:
                seconds = handle.getnframes() / float(handle.getframerate())
        except Exception:  # noqa: BLE001 - optional diagnostic only
            return
        if seconds > self.ref_max_seconds:
            LOGGER.warning(
                "参考音频时长 %.1fs 超过建议的 %.1fs；会增加每次 flow 推理时间，"
                "建议裁剪到 3–10s 并同步更新 tts.ref_text。",
                seconds,
                self.ref_max_seconds,
            )

    def _warmup(self) -> None:
        started = time.perf_counter()
        try:
            for _ in self.synthesize("你好。"):
                pass
        except Exception as exc:  # noqa: BLE001
            raise TTSError(f"TTS 预热失败：{exc}") from exc
        LOGGER.info("TTS 预热完成（%.2fs）", time.perf_counter() - started)

    def synthesize(self, text: str) -> Iterator[np.ndarray]:
        """Yield float32 mono chunks at the model sample rate."""
        if self._model is None:
            self.load()
        value = (text or "").strip()
        if not value:
            return

        import torch

        assert self._model is not None
        # CosyVoice's streaming code grows token_hop_len (25 -> 50 -> 100) and
        # never resets it between calls.  Reset each call so the first chunk
        # stays around one second instead of growing to ~4 seconds.
        inner_model = getattr(self._model, "model", None)
        if inner_model is not None and hasattr(inner_model, "token_hop_len"):
            inner_model.token_hop_len = self._stream_token_hop_len
        with torch.inference_mode():
            for output in self._model.inference_zero_shot(
                value,
                "",
                "",
                zero_shot_spk_id="default",
                stream=bool(self.config.stream),
                speed=self.speed,
            ):
                speech = output.get("tts_speech")
                if speech is None:
                    continue
                if isinstance(speech, torch.Tensor):
                    speech = speech.detach().float().cpu().numpy()
                audio = np.asarray(speech, dtype=np.float32).reshape(-1)
                if audio.size:
                    yield np.clip(audio, -1.0, 1.0)
