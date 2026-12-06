# third_party — 第三方代码（不入库）

`setup.ps1` 会把 CosyVoice 克隆到 `third_party/CosyVoice/`；`.gitignore` 已排除。

```powershell
git clone https://github.com/QwenAudio/CosyVoice.git third_party/CosyVoice
git -C third_party/CosyVoice checkout 074ca6dc9e80a2f424f1f74b48bdd7d3fea531cc
git -C third_party/CosyVoice submodule update --init --recursive
```

- 许可：Apache-2.0
- 子模块 Matcha-TTS：`dd9105b34bf2be2230f4aa1e4769fb586a3c824e`
- 本项目只调用 CosyVoice 推理接口；不修改其源码。

不要把第三方代码提交进 git；许可证见 `../THIRD_PARTY_NOTICES.md`。
