# Text-only voice cloning setup (Windows).
# VB-CABLE is NOT required for this project; it only writes WAV files.
param(
    [switch]$SkipModels,
    [string]$Proxy = ""
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$env:PYTHONUTF8 = "1"
$Py = Join-Path $Root ".venv\Scripts\python.exe"

function Ensure-Git {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        throw "找不到 git，请先安装 Git for Windows 并加入 PATH。"
    }
}

function Invoke-Pip {
    param([string[]]$Arguments)
    Write-Host "`n>>> pip $($Arguments -join ' ')" -ForegroundColor Cyan
    & $Py -m pip install @Arguments
    if ($LASTEXITCODE -ne 0) { throw "pip install 失败" }
}

function Get-File {
    param(
        [string]$Url,
        [string]$OutFile,
        [switch]$UseProxy,
        [long]$ExpectedSize = 0
    )
    if (Test-Path $OutFile) {
        $len = (Get-Item $OutFile).Length
        if ($len -gt 0 -and ($ExpectedSize -eq 0 -or $len -eq $ExpectedSize)) {
            Write-Host "已存在，跳过：$OutFile"
            return
        }
        Write-Host "文件大小不符，重新下载：$OutFile" -ForegroundColor Yellow
        Remove-Item -Force $OutFile
    }
    $dir = Split-Path -Parent $OutFile
    if ($dir) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    $tmp = "$OutFile.part"
    $curlArgs = @("-L", "--fail", "--retry", "3", "-C", "-", "-o", $tmp, $Url)
    if ($UseProxy -and $Proxy) { $curlArgs = @("-x", $Proxy) + $curlArgs }
    Write-Host "下载：$Url"
    & curl.exe @curlArgs
    if ($LASTEXITCODE -ne 0) {
        Remove-Item -Force $tmp -ErrorAction SilentlyContinue
        $curlArgs = @("-L", "--fail", "--retry", "3", "-o", $tmp, $Url)
        if ($UseProxy -and $Proxy) { $curlArgs = @("-x", $Proxy) + $curlArgs }
        & curl.exe @curlArgs
        if ($LASTEXITCODE -ne 0) { throw "下载失败：$Url" }
    }
    Move-Item -Force $tmp $OutFile
    $actual = (Get-Item $OutFile).Length
    if ($ExpectedSize -gt 0 -and $actual -ne $ExpectedSize) {
        Remove-Item -Force $OutFile
        throw "文件大小校验失败：$OutFile ($actual != $ExpectedSize)"
    }
}

Write-Host "=== 0/5 第三方代码（CosyVoice） ===" -ForegroundColor Green
Ensure-Git
New-Item -ItemType Directory -Force -Path third_party | Out-Null
if (-not (Test-Path "third_party\CosyVoice\cosyvoice")) {
    git clone https://github.com/QwenAudio/CosyVoice.git third_party\CosyVoice
    if ($LASTEXITCODE -ne 0) { throw "CosyVoice 克隆失败；请检查网络/git。" }
    git -C third_party\CosyVoice checkout 074ca6dc9e80a2f424f1f74b48bdd7d3fea531cc
    if ($LASTEXITCODE -ne 0) { throw "CosyVoice checkout 失败。" }
    git -C third_party\CosyVoice submodule update --init --recursive
    if ($LASTEXITCODE -ne 0) { throw "CosyVoice 子模块更新失败。" }
} else {
    Write-Host "CosyVoice 代码已存在，跳过。"
}

Write-Host "=== 1/5 Python 3.10 虚拟环境 ===" -ForegroundColor Green
if (-not (Test-Path $Py)) {
    py -3.10 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "无法创建 .venv，请确认已安装 Python 3.10（py -3.10 --version）" }
}
& $Py -m pip install -q -U pip setuptools wheel
if ($LASTEXITCODE -ne 0) { throw "pip 升级失败" }

Write-Host "=== 2/5 PyTorch 2.3.1 + cu121（本地 wheel） ===" -ForegroundColor Green
New-Item -ItemType Directory -Force -Path wheels | Out-Null
$torchWheel = "wheels\torch-2.3.1+cu121-cp310-cp310-win_amd64.whl"
$audioWheel = "wheels\torchaudio-2.3.1+cu121-cp310-cp310-win_amd64.whl"
Get-File -Url "https://mirrors.nju.edu.cn/pytorch/whl/cu121/torch-2.3.1%2Bcu121-cp310-cp310-win_amd64.whl" -OutFile $torchWheel -ExpectedSize 2423503526
Get-File -Url "https://mirrors.nju.edu.cn/pytorch/whl/cu121/torchaudio-2.3.1%2Bcu121-cp310-cp310-win_amd64.whl" -OutFile $audioWheel -ExpectedSize 4062356
Invoke-Pip -Arguments @("--find-links=wheels", "--index-url", "https://pypi.tuna.tsinghua.edu.cn/simple",
    "torch==2.3.1+cu121", "torchaudio==2.3.1+cu121")

Write-Host "=== 3/5 CosyVoice3 推理依赖 ===" -ForegroundColor Green
Invoke-Pip -Arguments @("-r", "requirements-cosyvoice-min.txt", "-c", "constraints.txt",
    "--index-url", "https://pypi.tuna.tsinghua.edu.cn/simple",
    "--extra-index-url", "https://mirrors.nju.edu.cn/pytorch/whl/cu121")
Invoke-Pip -Arguments @("setuptools<81", "wheel")
Invoke-Pip -Arguments @("-r", "requirements.txt", "--index-url", "https://pypi.tuna.tsinghua.edu.cn/simple")
Invoke-Pip -Arguments @("--no-deps", "-e", ".")

Write-Host "=== 4/5 CosyVoice3 模型与示例音色 ===" -ForegroundColor Green
if (-not $SkipModels) {
    $msBase = "https://modelscope.cn/models/FunAudioLLM/Fun-CosyVoice3-0.5B-2512/resolve/master"
    $cosyDir = "models\Fun-CosyVoice3-0.5B-2512"
    $files = @(
        "cosyvoice3.yaml", "campplus.onnx", "speech_tokenizer_v3.onnx",
        "llm.pt", "flow.pt", "hift.pt", "configuration.json",
        "CosyVoice-BlankEN/config.json", "CosyVoice-BlankEN/generation_config.json",
        "CosyVoice-BlankEN/merges.txt", "CosyVoice-BlankEN/model.safetensors",
        "CosyVoice-BlankEN/tokenizer_config.json", "CosyVoice-BlankEN/vocab.json"
    )
    $fileSizes = @{
        "cosyvoice3.yaml" = 6934
        "campplus.onnx" = 28303423
        "speech_tokenizer_v3.onnx" = 969451503
        "llm.pt" = 2024669519
        "flow.pt" = 1329116148
        "hift.pt" = 83202622
        "configuration.json" = 47
        "CosyVoice-BlankEN/config.json" = 659
        "CosyVoice-BlankEN/generation_config.json" = 242
        "CosyVoice-BlankEN/merges.txt" = 1402109
        "CosyVoice-BlankEN/model.safetensors" = 988097824
        "CosyVoice-BlankEN/tokenizer_config.json" = 1287
        "CosyVoice-BlankEN/vocab.json" = 2776833
    }
    foreach ($file in $files) {
        $expected = if ($fileSizes.ContainsKey($file)) { $fileSizes[$file] } else { 0 }
        Get-File -Url "$msBase/$file" -OutFile "$cosyDir\$file" -ExpectedSize $expected -UseProxy
    }
    Get-File -Url "https://raw.githubusercontent.com/QwenAudio/CosyVoice/main/asset/zero_shot_prompt.wav" `
        -OutFile "voices\sample\ref.wav" -UseProxy
}

Write-Host "=== 5/5 配置文件 ===" -ForegroundColor Green
if (-not (Test-Path "config.yaml")) { Copy-Item "config.example.yaml" "config.yaml" }
New-Item -ItemType Directory -Force -Path outputs | Out-Null

Write-Host ""
Write-Host "安装完成。试听：" -ForegroundColor Green
Write-Host "  .\.venv\Scripts\python.exe -m tts_clone_toolkit.cli tts `"你好，这是克隆音色。`""
Write-Host "  .\.venv\Scripts\python.exe -m tts_clone_toolkit.cli tts -f input.txt -o out.wav"
