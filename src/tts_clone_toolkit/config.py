from __future__ import annotations

"""Configuration for the text-only voice-cloning TTS project."""

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


class ConfigError(RuntimeError):
    """A configuration problem the user can fix."""


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {"true", "1", "yes", "on"}:
            return True
        if text in {"false", "0", "no", "off"}:
            return False
    return bool(value)


def _expand_env(value: Any) -> Any:
    if isinstance(value, str):
        def repl(match: re.Match[str]) -> str:
            name, default = match.group(1), match.group(2)
            if name in os.environ:
                return os.environ[name]
            return default if default is not None else ""

        return _ENV_PATTERN.sub(repl, value)
    if isinstance(value, dict):
        return {key: _expand_env(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_expand_env(item) for item in value]
    return value


def _resolve(path: str | None, root: Path, fallback: Path) -> Path:
    if not path or not str(path).strip():
        return fallback.resolve()
    value = Path(str(path)).expanduser()
    if not value.is_absolute():
        value = root / value
    return value.resolve()


@dataclass
class TTSConfig:
    engine: str = "cosyvoice3"
    model_dir: Path = PROJECT_ROOT / "models" / "Fun-CosyVoice3-0.5B-2512"
    ref_audio: Path = PROJECT_ROOT / "voices" / "sample" / "ref.wav"
    ref_text: str = ""
    fp16: bool = True
    # File generation does not need low-latency chunking; non-streaming is
    # typically faster for the same text.
    stream: bool = False
    warmup: bool = False
    speed: float = 1.0
    text_frontend: str = "auto"
    ref_max_seconds: float = 10.0


@dataclass
class Config:
    tts: TTSConfig
    root: Path = PROJECT_ROOT
    output_dir: Path = PROJECT_ROOT / "outputs"

    @classmethod
    def load(cls, path: str | Path | None = None) -> "Config":
        root = PROJECT_ROOT
        if path is None:
            for name in ("config.yaml", "config.example.yaml"):
                candidate = root / name
                if candidate.is_file():
                    path = candidate
                    break
        if path is None:
            raw: dict[str, Any] = {}
        else:
            config_path = Path(path).expanduser()
            if not config_path.is_absolute():
                config_path = root / config_path
            if not config_path.is_file():
                raise ConfigError(f"配置文件不存在：{config_path}")
            with config_path.open("r", encoding="utf-8") as handle:
                raw = _expand_env(yaml.safe_load(handle) or {})
            if not isinstance(raw, dict):
                raise ConfigError("配置文件顶层必须是映射（key: value）")

        tts_raw = raw.get("tts") or {}
        paths_raw = raw.get("paths") or {}
        model_dir = _resolve(
            tts_raw.get("model_dir"),
            root,
            root / "models" / "Fun-CosyVoice3-0.5B-2512",
        )
        ref_audio = _resolve(
            tts_raw.get("ref_audio"),
            root,
            root / "voices" / "sample" / "ref.wav",
        )
        tts = TTSConfig(
            engine=str(tts_raw.get("engine", "cosyvoice3")).lower(),
            model_dir=model_dir,
            ref_audio=ref_audio,
            ref_text=str(tts_raw.get("ref_text", "")),
            fp16=_as_bool(tts_raw.get("fp16", True), True),
            stream=_as_bool(tts_raw.get("stream", False), False),
            warmup=_as_bool(tts_raw.get("warmup", False), False),
            speed=float(tts_raw.get("speed", 1.0)),
            text_frontend=str(tts_raw.get("text_frontend", "auto")).lower(),
            ref_max_seconds=float(tts_raw.get("ref_max_seconds", 10.0)),
        )
        if tts.engine != "cosyvoice3":
            raise ConfigError("tts.engine 目前只支持 cosyvoice3")
        if tts.text_frontend not in {"auto", "off"}:
            raise ConfigError("tts.text_frontend 必须是 auto / off 之一")
        if tts.ref_max_seconds < 0:
            raise ConfigError("tts.ref_max_seconds 不能为负数")
        if tts.speed <= 0:
            raise ConfigError("tts.speed 必须大于 0")

        output_dir = _resolve(
            paths_raw.get("output_dir"),
            root,
            root / "outputs",
        )
        output_dir.mkdir(parents=True, exist_ok=True)
        return cls(tts=tts, root=root, output_dir=output_dir)
