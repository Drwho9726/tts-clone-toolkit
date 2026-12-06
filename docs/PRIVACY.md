# 隐私与数据安全

这个项目把**文字**合成为参考音色的 WAV；不接收麦克风、系统音频或实时语音输入。

## 1. 参考音色是个人数据

- 克隆他人声音前必须取得明确授权，并保留授权记录。
- 不要克隆公众人物、未成年人或未经同意的人声。
- 不要把参考音频、生成音频或文字稿提交到公开仓库、Issue、网盘或群聊。
- `voices/sample/ref.wav` 是官方公共示例，不是个人录音。

## 2. 数据流

```text
文字 -> CosyVoice3（本机 GPU/CPU） -> WAV 文件
```

- 文字不会自动上传；没有遥测、云端 TTS 或自动上传。
- 模型只从 ModelScope/Hugging Face 下载一次。
- 生成 WAV 可能包含你的文字内容，分享前请自行检查。

## 3. 仓库卫生

`.gitignore` 已排除 `.venv/`、`models/`、`third_party/CosyVoice/`、
`voices/sample/*.wav`、`outputs/`、`.env`、`config.yaml`。
不要把模型、参考音频或生成音频提交到 git。
