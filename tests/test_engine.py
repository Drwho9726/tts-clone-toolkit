from __future__ import annotations

import logging

import numpy as np

from tts_clone_toolkit.config import TTSConfig
from tts_clone_toolkit.engine import CosyVoice3Engine


class _FakeInnerModel:
    token_hop_len = 25


class _FakeModel:
    sample_rate = 24000

    def __init__(self) -> None:
        self.model = _FakeInnerModel()
        self.seen_hop_lengths: list[int] = []

    def inference_zero_shot(self, *args, **kwargs):
        self.seen_hop_lengths.append(self.model.token_hop_len)
        self.model.token_hop_len = 100
        yield {"tts_speech": np.zeros(240, dtype=np.float32)}


def test_stream_chunk_size_is_reset_for_each_call():
    engine = CosyVoice3Engine(TTSConfig())
    fake = _FakeModel()
    engine._model = fake
    engine._stream_token_hop_len = 25

    list(engine.synthesize("first"))
    list(engine.synthesize("second"))

    assert fake.seen_hop_lengths == [25, 25]
