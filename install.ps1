Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  Voiceover Audio Cutter Windows 安装脚本" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Host "[!] 未检测到 ffmpeg，请先安装 (例如: winget install Gyan.FFmpeg)" -ForegroundColor Yellow
    exit 1
}

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[cross]"

Write-Host ""
Write-Host "[✓] 安装完成！请先激活虚拟环境：" -ForegroundColor Green
Write-Host "    .\.venv\Scripts\Activate.ps1" -ForegroundColor Green
Write-Host "然后即可直接使用命令：voice-transcribe / voice-cut / voice-mix / voice-scale" -ForegroundColor Green
