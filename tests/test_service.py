from __future__ import annotations

import numpy as np

from tts_clone_toolkit import TTSClone, TTSConfig


class _Backend:
    sample_rate = 24000

    def __init__(self) -> None:
        self.loaded = False
        self.texts: list[str] = []

    def load(self) -> None:
        self.loaded = True

    def synthesize(self, text: str):
        self.texts.append(text)
        yield np.zeros(240, dtype=np.float32)


def test_public_facade_writes_one_wav(tmp_path):
    backend = _Backend()
    clone = TTSClone(config=TTSConfig(), backend=backend)
    output = tmp_path / "out.wav"
    result = clone.synthesize_to_file("hello", output)
    assert backend.loaded is True
    assert output.is_file()
    assert result.sample_rate == 24000
    assert result.characters == 5
    assert result.seconds > 0
    assert backend.texts == ["hello"]
