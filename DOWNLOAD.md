# 缺失文件下载清单

仓库只包含源码和文档。CosyVoice 代码、模型权重、PyTorch wheel、参考音频都不入库。

推荐直接运行 `setup.ps1`；手动安装按本表放置。

## 1. 基础环境

| 组件 | 要求 | 下载 |
|---|---|---|
| Python | 3.10.x | https://www.python.org/downloads/ |
| Git | 任意较新版本 | https://git-scm.com/download/win |
| NVIDIA 驱动 | 支持 CUDA 12.1（GPU 推荐） | https://www.nvidia.com/Download/index.aspx |

不需要 VB-CABLE、麦克风或语音软件；本项目只写 WAV。

## 2. CosyVoice 代码

```powershell
git clone https://github.com/QwenAudio/CosyVoice.git third_party/CosyVoice
git -C third_party/CosyVoice checkout 074ca6dc9e80a2f424f1f74b48bdd7d3fea531cc
git -C third_party/CosyVoice submodule update --init --recursive
```

- 放置：`third_party/CosyVoice/`
- 许可：Apache-2.0
- Matcha-TTS 子模块：`dd9105b34bf2be2230f4aa1e4769fb586a3c824e`

## 3. PyTorch / torchaudio wheel

| 文件 | 大小 | 下载 |
|---|---:|---|
| `torch-2.3.1+cu121-cp310-cp310-win_amd64.whl` | 2,423,503,526 B | https://mirrors.nju.edu.cn/pytorch/whl/cu121/torch-2.3.1%2Bcu121-cp310-cp310-win_amd64.whl |
| `torchaudio-2.3.1+cu121-cp310-cp310-win_amd64.whl` | 4,062,356 B | https://mirrors.nju.edu.cn/pytorch/whl/cu121/torchaudio-2.3.1%2Bcu121-cp310-cp310-win_amd64.whl |

放置：`wheels/`。许可：PyTorch BSD 风格。

## 4. CosyVoice3 模型

来源：ModelScope `FunAudioLLM/Fun-CosyVoice3-0.5B-2512`

基础 URL：

```text
https://modelscope.cn/models/FunAudioLLM/Fun-CosyVoice3-0.5B-2512/resolve/master/<file>
```

放置目录：`models/Fun-CosyVoice3-0.5B-2512/`

| 文件 | 大小（字节） |
|---|---:|
| `cosyvoice3.yaml` | 6,934 |
| `campplus.onnx` | 28,303,423 |
| `speech_tokenizer_v3.onnx` | 969,451,503 |
| `llm.pt` | 2,024,669,519 |
| `flow.pt` | 1,329,116,148 |
| `hift.pt` | 83,202,622 |
| `configuration.json` | 47 |
| `CosyVoice-BlankEN/config.json` | 659 |
| `CosyVoice-BlankEN/generation_config.json` | 242 |
| `CosyVoice-BlankEN/merges.txt` | 1,402,109 |
| `CosyVoice-BlankEN/model.safetensors` | 988,097,824 |
| `CosyVoice-BlankEN/tokenizer_config.json` | 1,287 |
| `CosyVoice-BlankEN/vocab.json` | 2,776,833 |

总计约 5.1 GB。权重许可见模型卡。

## 5. 参考音频

默认路径：`voices/sample/ref.wav`

官方示例：

```text
https://raw.githubusercontent.com/QwenAudio/CosyVoice/main/asset/zero_shot_prompt.wav
```

`setup.ps1` 会自动下载。替换成自己的 5–8 秒音频时，必须同步填写 `tts.ref_text`。

## 6. 手动校验

```powershell
.\.venv\Scripts\python.exe -m tts_clone_toolkit.cli tts "测试一句话。" -o test.wav
```
