from __future__ import annotations

"""Command-line entry point for text-only voice cloning."""

import argparse
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

from .audio import write_wav
from .config import Config, ConfigError, PROJECT_ROOT
from .engine import CosyVoice3Engine, TTSError, split_text

LOGGER = logging.getLogger("vctts")


def _enable_utf8_console() -> None:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
            ctypes.windll.kernel32.SetConsoleCP(65001)
        except Exception:  # noqa: BLE001
            pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass


def setup_logging(verbose: bool = False) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    for noisy in ("httpx", "httpcore", "urllib3", "cosyvoice", "modelscope", "wetext"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def _read_text(args: argparse.Namespace) -> str:
    if args.text:
        return args.text
    if args.file:
        return Path(args.file).read_text(encoding="utf-8")
    if args.stdin:
        return sys.stdin.read()
    raise ConfigError("请提供文字：位置参数、-f/--file 或 --stdin")


def _output_path(config: Config, value: str | None) -> Path:
    if value:
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path
        return path
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return config.output_dir / f"tts-{stamp}.wav"


def cmd_tts(args: argparse.Namespace) -> int:
    config = Config.load(args.config)
    if args.ref_audio:
        path = Path(args.ref_audio).expanduser()
        config.tts.ref_audio = path if path.is_absolute() else PROJECT_ROOT / path
    if args.ref_text is not None:
        config.tts.ref_text = args.ref_text
    if args.model_dir:
        path = Path(args.model_dir).expanduser()
        config.tts.model_dir = path if path.is_absolute() else PROJECT_ROOT / path
    if args.text_frontend is not None:
        config.tts.text_frontend = args.text_frontend
    if args.speed is not None:
        config.tts.speed = args.speed
    if args.no_fp16:
        config.tts.fp16 = False
    if args.stream:
        config.tts.stream = True
    if args.no_stream:
        config.tts.stream = False
    if args.warmup:
        config.tts.warmup = True
    if args.no_warmup:
        config.tts.warmup = False

    pieces = split_text(_read_text(args), max_chars=args.max_chars)
    if not pieces:
        raise ConfigError("文字为空")

    engine = CosyVoice3Engine(config.tts)
    engine.load()

    started = time.perf_counter()
    first_chunk: float | None = None
    audio_parts: list[np.ndarray] = []
    for index, piece in enumerate(pieces, start=1):
        LOGGER.info("合成第 %d/%d 段（%d 字）", index, len(pieces), len(piece))
        for chunk in engine.synthesize(piece):
            if first_chunk is None:
                first_chunk = time.perf_counter() - started
            audio_parts.append(chunk)
    if not audio_parts:
        raise TTSError("TTS 没有生成音频")

    audio = np.concatenate(audio_parts)
    out = _output_path(config, args.output)
    write_wav(out, audio, engine.sample_rate)

    elapsed = time.perf_counter() - started
    audio_seconds = audio.size / engine.sample_rate
    first_text = f"{first_chunk:.2f}s" if first_chunk is not None else "-"
    print(f"已写入：{out}")
    print(
        f"首块 {first_text} | 总 {elapsed:.2f}s | "
        f"音频 {audio_seconds:.2f}s @ {engine.sample_rate} Hz | "
        f"RTF {elapsed / audio_seconds:.2f}"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tts-clone",
        description="纯文字输入：用参考音色把文字读出来（CosyVoice3 零样本克隆）",
    )
    parser.add_argument("--config", default=None, help="配置文件（默认 config.yaml）")
    parser.add_argument("-v", "--verbose", action="store_true", help="调试日志")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("tts", help="把文字合成为克隆音色 WAV")
    p.add_argument("text", nargs="?", help="要朗读的文字")
    p.add_argument("-f", "--file", help="从 UTF-8 文本文件读取")
    p.add_argument("--stdin", action="store_true", help="从 stdin 读取")
    p.add_argument("-o", "--output", help="输出 WAV 路径")
    p.add_argument("--ref-audio", help="参考音色 WAV")
    p.add_argument("--ref-text", help="参考音色逐字稿")
    p.add_argument("--model-dir", help="CosyVoice3 模型目录")
    p.add_argument(
        "--text-frontend",
        choices=("auto", "off"),
        help="auto=wetext；off=跳过下载/归一化，启动更快",
    )
    p.add_argument("--speed", type=float, help="语速倍率，默认 1.0")
    p.add_argument("--max-chars", type=int, default=160, help="每段最大字符数")
    p.add_argument("--no-fp16", action="store_true", help="关闭 fp16（CPU 建议）")
    p.add_argument("--stream", action="store_true", help="启用流式合成（首块更低延迟，总耗时通常更高）")
    p.add_argument("--no-stream", action="store_true", help="关闭流式合成（文件生成默认）")
    p.add_argument("--warmup", action="store_true", help="启动时预热（批量任务建议）")
    p.add_argument("--no-warmup", action="store_true", help="跳过预热（单次生成默认）")
    p.set_defaults(func=cmd_tts)
    return parser


def main(argv: list[str] | None = None) -> int:
    _enable_utf8_console()
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(args.verbose)
    try:
        return int(args.func(args) or 0)
    except (ConfigError, TTSError) as exc:
        LOGGER.error("%s", exc)
        return 2
    except KeyboardInterrupt:
        return 130

if __name__ == "__main__":
    raise SystemExit(main())
