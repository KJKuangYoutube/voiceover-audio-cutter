#!/usr/bin/env bash
set -euo pipefail

echo "=========================================="
echo "  Voiceover Audio Cutter 一键安装脚本"
echo "=========================================="
echo "请选择你的运行平台："
echo "  1) macOS (Apple Silicon M1/M2/M3/M4 - 使用 MLX-Whisper GPU 加速)"
echo "  2) Linux / Intel Mac (使用 Faster-Whisper 跨平台引擎)"
read -rp "请输入选项 [1/2] (默认自动检测): " CHOICE || true

if [[ -z "${CHOICE}" ]]; then
    if [[ "$(uname -s)" == "Darwin" && "$(uname -m)" == "arm64" ]]; then
        CHOICE="1"
    else
        CHOICE="2"
    fi
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "[!] 未检测到 ffmpeg，请先安装："
    echo "    macOS: brew install ffmpeg"
    echo "    Ubuntu/Debian: sudo apt install ffmpeg"
    exit 1
fi

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip

if [[ "${CHOICE}" == "1" ]]; then
    echo "[*] 正在安装 macOS Apple Silicon (MLX-Whisper) 套件..."
    pip install -e ".[mac]"
else
    echo "[*] 正在安装跨平台 (Faster-Whisper) 套件..."
    pip install -e ".[cross]"
fi

echo ""
echo "[✓] 安装完成！请先激活虚拟环境："
echo "    source .venv/bin/activate"
echo "然后即可直接使用命令：voice-transcribe / voice-cut / voice-mix / voice-scale"
