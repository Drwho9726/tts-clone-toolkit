from __future__ import annotations

from tts_clone_toolkit.engine import split_text


def test_splits_at_sentence_boundaries():
    assert split_text("第一句。第二句！", max_chars=100) == ["第一句。第二句！"]


def test_splits_when_over_limit():
    text = "第一句。" * 10
    pieces = split_text(text, max_chars=20)
    assert pieces
    assert all(len(piece) <= 20 for piece in pieces)
    assert "".join(pieces) == text


def test_empty_text():
    assert split_text("") == []
    assert split_text("   ") == []


def test_english_boundaries():
    assert split_text("Hello. World!", max_chars=100) == ["Hello. World!"]
