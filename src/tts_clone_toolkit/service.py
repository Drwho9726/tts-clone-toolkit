from __future__ import annotations

"""Public, embeddable TTS-clone API.

Typical integration:

    from tts_clone_toolkit import TTSClone, TTSConfig

    clone = TTSClone(TTSConfig(ref_audio=..., ref_text=...))
    clone.synthesize_to_file("hello", "out.wav")

The backend is injectable so another TTS engine can be used without changing
the facade.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from .audio import write_wav
from .config import TTSConfig
from .engine import CosyVoice3Engine, TTSError, split_text


class TTSBackend(Protocol):
    sample_rate: int

    def load(self) -> None: ...

    def synthesize(self, text: str) -> Iterator[np.ndarray]: ...


@dataclass(frozen=True)
class SynthesisResult:
    output: Path
    sample_rate: int
    seconds: float
    elapsed: float
    first_chunk_seconds: float | None
    characters: int


class TTSClone:
    """High-level text-to-cloned-speech facade."""

    def __init__(
        self,
        config: TTSConfig | None = None,
        backend: TTSBackend | None = None,
    ) -> None:
        self.config = config or TTSConfig()
        self.backend = backend or CosyVoice3Engine(self.config)

    @property
    def sample_rate(self) -> int:
        return int(self.backend.sample_rate)

    def load(self) -> None:
        self.backend.load()

    def synthesize(self, text: str) -> Iterator[np.ndarray]:
        value = (text or "").strip()
        if not value:
            raise TTSError("文字为空")
        return self.backend.synthesize(value)

    def synthesize_to_file(
        self,
        text: str,
        output: str | Path,
        *,
        max_chars: int = 160,
    ) -> SynthesisResult:
        """Synthesize text and write one mono WAV."""
        import time

        value = (text or "").strip()
        if not value:
            raise TTSError("文字为空")
        pieces = split_text(value, max_chars=max_chars)
        if not pieces:
            raise TTSError("文字为空")

        target = Path(output).expanduser()
        target.parent.mkdir(parents=True, exist_ok=True)
        self.load()
        started = time.perf_counter()
        first: float | None = None
        chunks: list[np.ndarray] = []
        for piece in pieces:
            for chunk in self.backend.synthesize(piece):
                if first is None:
                    first = time.perf_counter() - started
                chunks.append(chunk)
        if not chunks:
            raise TTSError("TTS 没有生成音频")
        audio = np.concatenate(chunks)
        write_wav(target, audio, self.sample_rate)
        elapsed = time.perf_counter() - started
        return SynthesisResult(
            output=target,
            sample_rate=self.sample_rate,
            seconds=float(audio.size / self.sample_rate),
            elapsed=elapsed,
            first_chunk_seconds=first,
            characters=len(value),
        )


def synthesize_to_file(
    text: str,
    output: str | Path,
    *,
    config: TTSConfig | None = None,
    max_chars: int = 160,
) -> SynthesisResult:
    """One-shot convenience function for scripts and other projects."""
    return TTSClone(config=config).synthesize_to_file(
        text, output, max_chars=max_chars
    )
