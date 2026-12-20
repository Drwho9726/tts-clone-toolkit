# TTS Clone Toolkit

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

> 这是一个可复用的 **TTS 克隆工具包 / CosyVoice3 适配层**，不是基础模型。

**只输入文字，不输入实时语音。** 用 5–8 秒参考音色，让 CosyVoice3 把任意文字朗读成克隆音色的 WAV。

```text
文字 -> CosyVoice3 零样本克隆 -> 24 kHz 单声道 WAV
```

这个项目不包含麦克风采集、ASR、LLM 或语音软件注入；适合批量配音、旁白、角色台词和离线生成。

## 功能

- 纯文字输入：位置参数、`-f/--file` 或 `--stdin`
- 参考音色零样本克隆，无需训练
- 长文本按句子/长度切分，逐段合成
- `--speed`、`--text-frontend auto/off`、`--no-fp16`、`--no-stream`
- 输出 WAV 和首块/总耗时/RTF 统计
- 无遥测、无自动上传

## 环境

- Windows 10/11 x64
- Python 3.10
- NVIDIA GPU 推荐（CPU 也能跑，但很慢）
- 不需要 VB-CABLE、麦克风或语音软件

## 安装

```powershell
git clone https://github.com/Drwho9726/tts-clone-toolkit
cd tts-clone-toolkit
powershell -ExecutionPolicy Bypass -File setup.ps1
```

`setup.ps1` 会：

1. 克隆固定版本的 CosyVoice（含 Matcha-TTS 子模块）；
2. 创建 Python 3.10 `.venv`；
3. 下载并安装 PyTorch 2.3.1 + cu121；
4. 安装 CosyVoice3 推理依赖；
5. 下载 CosyVoice3 模型（约 5.1 GB）和官方示例参考音频；
6. 复制 `config.example.yaml` → `config.yaml`。

需要代理时：

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1 -Proxy http://127.0.0.1:YOUR_PORT
```

按 [DOWNLOAD.md](DOWNLOAD.md) 可手动下载缺失文件。

## 使用

```powershell
# 一句话
.\.venv\Scripts\python.exe -m tts_clone_toolkit.cli tts "你好，这是克隆音色。" -o hello.wav

# 长文本
.\.venv\Scripts\python.exe -m tts_clone_toolkit.cli tts -f script.txt -o narration.wav

# 从 stdin
Get-Content script.txt -Raw | .\.venv\Scripts\python.exe -m tts_clone_toolkit.cli tts --stdin -o out.wav

# 换参考音色
.\.venv\Scripts\python.exe -m tts_clone_toolkit.cli tts "测试。" `
  --ref-audio .\voices\my_voice.wav `
  --ref-text "You are a helpful assistant.<|endofprompt|>参考音频的逐字稿。" `
  -o my.wav
```

## 作为模块接入

项目是可安装的 Python 包；`setup.ps1` 最后会执行 `pip install -e .`。

```python
from pathlib import Path

from tts_clone_toolkit import TTSClone, TTSConfig

config = TTSConfig(
    ref_audio=Path("voices/my_voice.wav"),
    ref_text="You are a helpful assistant.<|endofprompt|>参考音频逐字稿。",
    stream=False,
    warmup=False,
)
clone = TTSClone(config)
result = clone.synthesize_to_file("要朗读的文字", "out.wav")
print(result.seconds, result.elapsed, result.sample_rate)
```

只想流式拿音频块：

```python
clone.load()
for chunk in clone.synthesize("要朗读的文字"):
    # chunk: float32 mono numpy, clone.sample_rate Hz
    ...
```

可以注入自己的后端（实现 `load()` 和 `synthesize(text)`）：

```python
blank = TTSClone(config, backend=my_backend)
```

不要直接依赖 `cli.py`；它只是示例入口。稳定 API 在 `tts_clone_toolkit/__init__.py`。

## 配置

编辑 `config.yaml`（从 `config.example.yaml` 复制）：

| 配置 | 默认 | 说明 |
|---|---|---|
| `tts.model_dir` | `models/Fun-CosyVoice3-0.5B-2512` | 权重目录 |
| `tts.ref_audio` | `voices/sample/ref.wav` | 参考音频 |
| `tts.ref_text` | 示例文本 | 参考音频逐字稿，必须匹配 |
| `tts.fp16` | true | GPU 建议 true；CPU 建议 false |
| `tts.stream` | false | false=文件吞吐；true=低延迟首块 |
| `tts.warmup` | false | 启动预热；批量任务建议 true |
| `tts.speed` | 1.0 | 语速倍率 |
| `tts.text_frontend` | auto | auto/off；off 跳过 wetext 下载，启动更快 |
| `tts.ref_max_seconds` | 10 | 参考音频超过会警告；建议 5–8 秒 |
| `paths.output_dir` | `outputs` | 默认输出目录 |

## 速度

在 RTX 4060 Ti 上的参考结果（英文固定测试句）：

| 模式 | 参考音频 | 首块/首输出 | 总耗时 | RTF | 音色相似度 |
|---|---:|---:|---:|---:|---:|
| **文件默认（非流式）** | 10s | 3.41s | 3.41s | 0.62 | 0.865 |
| **文件默认（非流式）** | 8s | 3.20s | 3.20s | 0.59 | 0.871 |
| **文件默认（非流式）** | 5s | 2.85s | 2.85s | 0.56 | 0.869 |
| 低延迟（`--stream`） | 5s | 约 1.8s（冷启动；预热后约 1.0s） | 约 3.8s | 0.76 | — |

结论：

- **文件生成默认用非流式**：总耗时最低，首输出在最后，适合写 WAV。
- **要低延迟首块**用 `--stream`；冷启动首块约 1.8 秒，先 `--warmup` 后约 1.0 秒，但会多约 2 秒启动预热。
- **参考音频 5–8 秒**是速度/音色平衡区；5 秒最快，8 秒更稳。10 秒以上会拖慢 flow。
- `warmup: false` 是单次生成默认；批量任务可开 `--warmup`，避免每条都冷启动。
- `text_frontend: "off"` 可跳过 wetext 下载/重试，启动更快但不做文本归一化。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

当前 8 个单元测试覆盖文本切分、配置解析、WAV 写出和流式 chunk 重置；模型推理用真实 GPU 做端到端验收。

## 隐私与许可

- 只克隆你有权使用的声音；不要克隆公众人物、未成年人或未经同意的人声。
- 参考音频、生成音频和文字稿不要提交到公开仓库。
- 本仓库原创代码 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)（`LicenseRef-MITNC-1.0`）；CosyVoice 代码 Apache-2.0，模型权重许可见模型卡。
- 详见 [docs/PRIVACY.md](docs/PRIVACY.md)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 已知问题

见 [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md)。

## License

MIT + NO CLAUDE License (MITNC-1.0)（`LicenseRef-MITNC-1.0`），见 [LICENSE](LICENSE)。第三方组件不随仓库分发。
