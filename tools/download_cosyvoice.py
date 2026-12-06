"""Download the files Fun-CosyVoice3-0.5B-2512 actually needs at inference time.

Usage (from the project root, with the venv Python):
    .venv\\Scripts\\python.exe tools\\download_cosyvoice.py
"""

from __future__ import annotations

import os
from pathlib import Path

from huggingface_hub import snapshot_download

REPO = "FunAudioLLM/Fun-CosyVoice3-0.5B-2512"
DEST = Path(__file__).resolve().parent.parent / "models" / "Fun-CosyVoice3-0.5B-2512"

# Skip llm.rl.pt, the ONNX flow decoder, the batch tokenizer and demo assets.
PATTERNS = [
    "cosyvoice3.yaml",
    "campplus.onnx",
    "speech_tokenizer_v3.onnx",
    "llm.pt",
    "flow.pt",
    "hift.pt",
    "config.json",
    "configuration.json",
    "CosyVoice-BlankEN/*",
]


def main() -> int:
    DEST.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("HF_HUB_ENABLE_HF_TRANSFER", "0")
    print(f"下载 {REPO} -> {DEST}")
    snapshot_download(
        repo_id=REPO,
        local_dir=str(DEST),
        allow_patterns=PATTERNS,
        max_workers=4,
    )
    total = sum(path.stat().st_size for path in DEST.rglob("*") if path.is_file())
    print(f"完成：{total / 1e9:.2f} GB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
