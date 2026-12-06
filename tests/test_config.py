from __future__ import annotations

from pathlib import Path

import yaml

from tts_clone_toolkit.config import Config


def test_defaults_when_no_file(monkeypatch, tmp_path):
    # Config.load uses config.example.yaml if present; test explicit empty file.
    config_file = tmp_path / "empty.yaml"
    config_file.write_text("", encoding="utf-8")
    config = Config.load(config_file)
    assert config.tts.engine == "cosyvoice3"
    assert config.tts.text_frontend == "auto"
    assert config.tts.ref_max_seconds == 10.0
    assert config.tts.stream is False
    assert config.tts.warmup is False


def test_reads_tts_fields(tmp_path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        yaml.safe_dump(
            {
                "tts": {
                    "speed": 1.1,
                    "fp16": "false",
                    "text_frontend": "off",
                    "ref_max_seconds": 8,
                },
                "paths": {"output_dir": str(tmp_path / "out")},
            }
        ),
        encoding="utf-8",
    )
    config = Config.load(config_file)
    assert config.tts.speed == 1.1
    assert config.tts.fp16 is False
    assert config.tts.text_frontend == "off"
    assert config.tts.ref_max_seconds == 8
    assert config.output_dir == (tmp_path / "out").resolve()
