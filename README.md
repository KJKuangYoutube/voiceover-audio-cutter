# Voiceover Audio Cutter

> 达芬奇（DaVinci Resolve Fairlight）级声学分贝扫描 + 15ms 等功率交叉淡化 + Markdown 划线无损口播剪辑工具。
> 支持 **macOS (Apple Silicon MLX GPU 加速)**、**Windows** 与 **Linux**。

## 核心特性

- **达芬奇 Fairlight 声学检测与缓冲**：支持 `SILENCE_DB`、`PRE_ROLL`（句首呼吸保留）、`POST_ROLL`（句尾衰减保留）、`MIN_PAUSE`、`COMPRESS_GAP` 参数实时微调，拒绝生硬硬切。
- **15ms 等功率交叉淡化（Equal-Power Crossfade）**：在拼接处应用 $\cos / \sin$ 等功率过渡曲线，彻底消除电音与数字爆音。
- **三文件无损工作流**：自动生成 `*_original.srt`（原始底稿）、`transcript.md`（VS Code 划线剪辑草稿）、`*_clean.srt`（剪辑后毫秒级重排字幕）。
- **跨平台语音转写**：macOS Apple Silicon 自动使用 `mlx-whisper`，Windows / Linux 自动使用 `faster-whisper`。
- **配套工具链**：内置 BGM 智能避让混音（`voice-mix`）与字幕倍速重排（`voice-scale`）。

---

## 一键安装

### 前置要求
- Python >= 3.10
- `ffmpeg` 与 `ffprobe`（macOS: `brew install ffmpeg`，Windows: `winget install Gyan.FFmpeg`，Ubuntu: `sudo apt install ffmpeg`）

### macOS / Linux
```bash
git clone https://github.com/<your-username>/voiceover-audio-cutter.git
cd voiceover-audio-cutter
chmod +x install.sh
./install.sh
```
安装脚本会提示你选择：
1. **macOS (Apple Silicon)**：安装 `mlx-whisper`
2. **Linux / Intel Mac**：安装 `faster-whisper`

### Windows (PowerShell)
```powershell
git clone https://github.com/<your-username>/voiceover-audio-cutter.git
cd voiceover-audio-cutter
.\install.ps1
```

---

## 快速上手

1. **转写生成编辑稿**
   ```bash
   voice-transcribe your_audio.m4a
   ```
   生成 `transcript.md` 与 `your_audio_original.srt`。

2. **在 VS Code 中划线剪辑**
   打开 `transcript.md`，选中不需要的口误词句加删除线 `~~词句~~`（或直接删字），也可在文件顶部修改 `SILENCE_DB` 等参数，保存即可。

3. **无损剪辑并重排字幕**
   ```bash
   voice-cut transcript.md
   ```
   自动输出剪辑后的音频与时间轴重新校准的 `*_clean.srt`。

4. **可选：BGM 智能混音 & 字幕变速**
   ```bash
   voice-mix clean_audio.m4a --bgm path/to/bgm.mp3
   voice-scale clean_audio_clean.srt --speed 1.15
   ```

## License

MIT
