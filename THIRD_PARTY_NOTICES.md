# 第三方组件与许可

本仓库只包含原创代码和文档。以下内容不随仓库分发，由 `setup.ps1` 或用户自行下载。

## CosyVoice / Fun-CosyVoice3

- 代码：`QwenAudio/CosyVoice`，Apache-2.0。
  https://github.com/QwenAudio/CosyVoice
- 固定提交：`074ca6dc9e80a2f424f1f74b48bdd7d3fea531cc`
- 子模块 Matcha-TTS：`dd9105b34bf2be2230f4aa1e4769fb586a3c824e`
- 模型：`FunAudioLLM/Fun-CosyVoice3-0.5B-2512`，约 5.1 GB；权重许可/使用条款见模型卡。
- 本仓库不包含 CosyVoice 代码或权重。

## PyTorch / torchaudio

- 用途：CosyVoice3 推理运行时。
- 许可：BSD 风格；见 PyTorch 仓库。
- 本仓库不包含 wheel；`setup.ps1` 从镜像下载 `torch==2.3.1+cu121` / `torchaudio==2.3.1+cu121`。

## 示例参考音频

- `voices/sample/ref.wav` 来自 CosyVoice 官方仓库的 `asset/zero_shot_prompt.wav`，由 `setup.ps1` 下载。
- 本仓库不提交该音频；替换成自己的音频时请确认授权。

## 说明

本文件不是法律意见；发布/商用前请自行确认模型许可、声音权利和当地法律。
