# voices — 参考音色（不入库）

本目录只保留说明。仓库**不包含任何个人参考音频**。

`setup.ps1` 会从 CosyVoice 官方仓库下载公共示例：

```text
voices/sample/ref.wav
```

它来自 `QwenAudio/CosyVoice` 的 `asset/zero_shot_prompt.wav`，仅用于演示。
你可以替换成自己的参考音频，但必须拥有该声音的克隆授权。

## 用自己的声音

1. 准备 5–8 秒、干净、单人、少噪声的 WAV（建议 16 kHz 单声道）。
2. 放到 `voices/sample/ref.wav`，或修改 `config.yaml` 的 `tts.ref_audio`。
3. 在 `tts.ref_text` 填参考音频逐字稿，格式：
   ```yaml
   ref_text: "You are a helpful assistant.<|endofprompt|>参考音频的逐字稿"
   ```
4. 参考音频越长，flow 推理越慢；建议 5–8 秒，并同步修改逐字稿。

不要把真实人声提交到 git；不要克隆未经同意的人、公众人物或未成年人。
