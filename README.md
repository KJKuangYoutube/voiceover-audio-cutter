# Voiceover Audio Cutter · 达芬奇级口播无损智能剪辑引擎 🎙️

<p align="center">
  <a href="https://kjkuang.win/">
    <img src="https://img.shields.io/badge/官方网站-kjkuang.win-orange?style=for-the-badge&logo=safari" alt="Official Website" />
  </a>
  <a href="https://www.youtube.com/@KJKUANG">
    <img src="https://img.shields.io/badge/YouTube-KJKUANG科技狂-red?style=for-the-badge&logo=youtube" alt="YouTube Channel" />
  </a>
  <img src="https://img.shields.io/badge/Platform-macOS%20|%20Windows%20|%20Linux-blueviolet?style=for-the-badge" alt="Platform" />
  <img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License" />
</p>

本项目由 **[KJKUANG 科技狂](https://kjkuang.win/)** 开源维护，是一套专为视频创作者与播客主打造的**纯本地、高保真口播无损剪辑与字幕工作流**。

通过 **字级语音转写** + **达芬奇 Fairlight 级声学分贝扫描** + **15ms 等功率交叉淡化算法** + **Markdown 划线文本剪辑**，彻底解决传统硬切带来的“电音/爆音”、“气口生硬”与“逐帧对齐字幕”痛点，实现比肩甚至超越 DaVinci Resolve 的极速纯音频口播修剪。

> 💡 **设计哲学**：  
> 完全专注创作者个人真实声音的高保真治理——**真人原声录制 + AI 极速气口废话修剪 + 广播级平滑缝合**，100% 本地离线运行，隐私安全零上传。

---

## 目录 (Table of Contents)

- [一、 核心特性与声学黑科技](#一-核心特性与声学黑科技)
- [二、 全平台支持与引擎架构](#二-全平台支持与引擎架构)
- [三、 一键安装指南](#三-一键安装指南)
- [四、 三步极速剪辑工作流](#四-三步极速剪辑工作流)
- [五、 达芬奇 Fairlight 声学参数调优](#五-达芬奇-fairlight-声学参数调优)
- [六、 配套工具命令速查](#六-配套工具命令速查)

---

## 一、 核心特性与声学黑科技

| 核心能力 | 技术实现 | 解决的痛点 |
| :--- | :--- | :--- |
| **达芬奇级分贝扫描** | 10ms 帧平滑 RMS 能量扫描 + `PRE_ROLL` / `POST_ROLL` 呼吸缓冲 | 拒绝一刀切静音，保留自然进气声与句尾衰减尾韵 |
| **15ms 等功率交叉淡化** | $\cos(t \cdot \frac{\pi}{2})$ 与 $\sin(t \cdot \frac{\pi}{2})$ 拼接过渡 | 彻底消灭硬切导致的波形突变、电音与数字爆音 (Clicks & Pops) |
| **Markdown 划线剪辑** | VS Code 中直接对口误词句加删除线 `~~词句~~` 或删字 | 像改文档一样剪音频，无需在时间轴上放大缩小找波形 |
| **三文件无损资产规范** | 自动维护 `*_original.srt`、`transcript.md`、`*_clean.srt` | 原始底稿永久保留，成片字幕毫秒级自动重排严丝合缝 |
| **中英文术语热词引导** | 内置科技 / AI / 软件专有名词 `initial_prompt` | 避免 Whisper 将英文 App 名或技术缩写强行音译为中文 |

---

## 二、 全平台支持与引擎架构

安装脚本会自动检测或由你手动选择平台，匹配最优本地推理引擎：

| 运行平台 | 语音转写引擎 | 硬件加速 | 安装方式 |
| :--- | :--- | :--- | :--- |
| **macOS (Apple Silicon M1/M2/M3/M4)** | `mlx-whisper` | Apple GPU 硬件加速 | `./install.sh` 选 `1` 或 `pip install -e ".[mac]"` |
| **Windows / Linux / Intel Mac** | `faster-whisper` | CPU / NVIDIA CUDA | `.\install.ps1` 或 `./install.sh` 选 `2` |

> 🔒 **纯离线说明**：首次运行会自动拉取模型到本地缓存目录（`~/.cache/voiceover-cutter/models/`），后续运行自动启用纯离线模式，0 秒秒读模型。

---

## 三、 一键安装指南

### 前置依赖
请确保系统已安装 **Python >= 3.10** 与 **FFmpeg**：
- **macOS**：`brew install ffmpeg`
- **Windows**：`winget install Gyan.FFmpeg`
- **Ubuntu / Debian**：`sudo apt install ffmpeg`

### 1. macOS / Linux 一键安装
```bash
git clone https://github.com/KJKuangYoutube/voiceover-audio-cutter.git
cd voiceover-audio-cutter
chmod +x install.sh
./install.sh
```
> 运行后根据提示选择 `1`（macOS Apple Silicon）或 `2`（Linux / Intel Mac），激活虚拟环境即可使用：
> ```bash
> source .venv/bin/activate
> ```

### 2. Windows (PowerShell) 一键安装
```powershell
git clone https://github.com/KJKuangYoutube/voiceover-audio-cutter.git
cd voiceover-audio-cutter
.\install.ps1
```
> 安装完成后激活虚拟环境：
> ```powershell
> .\.venv\Scripts\Activate.ps1
> ```

---

## 四、 三步极速剪辑工作流

### 第 1 步：语音转写生成编辑稿
```bash
voice-transcribe your_audio.m4a
```
会在同目录生成：
- `your_audio_original.srt`：原始完整对照字幕（永久保留）
- `transcript.md`：带字级时间戳与停顿标记的可编辑草稿

### 第 2 步：像改文档一样剪辑口误
用 VS Code 打开 `transcript.md`：
- 选中多余口误或废话，按 `Option + S`（或手动加 `~~删除线~~` / 直接删字）
- 停顿标记 `[停顿: X.Xs]` 会按顶部参数自动压缩，无需手动处理
- 按 `Cmd + S` / `Ctrl + S` 保存

### 第 3 步：无损剪辑并重排字幕
```bash
voice-cut transcript.md
```
自动输出：
- 经过 **15ms 等功率交叉淡化** 的无损成片音频
- 时间轴毫秒级重新校准的 **`*_clean.srt`** 最终字幕

---

## 五、 达芬奇 Fairlight 声学参数调优

在 `transcript.md` 顶部可直接修改以下参数，`voice-cut` 会实时动态读取：

| 参数 | 高保真长视频（推荐） | 紧凑快节奏短视频 | 作用说明 |
| :--- | :--- | :--- | :--- |
| `SILENCE_DB` | `-40.0` | `-38.0` | 低于此分贝判定为静音/底噪 |
| `PRE_ROLL` | `0.12` | `0.10` | 句首呼吸保留（秒），防止吞字头爆破音 |
| `POST_ROLL` | `0.12` | `0.12` | 句尾衰减保留（秒），保留自然声学尾韵 |
| `MIN_PAUSE` | `0.65` | `0.40` | 超过该时长的停顿才会被压缩 |
| `COMPRESS_GAP` | `0.20` | `0.15` | 长停顿压缩后的呼吸留白（秒） |

---

## 六、 配套工具命令速查

| 命令 | 功能说明 | 使用示例 |
| :--- | :--- | :--- |
| `voice-transcribe` | 音视频转写并生成 `transcript.md` 与原始 SRT | `voice-transcribe input.m4a` |
| `voice-cut` | 按 Markdown 标记与声学参数无损剪辑并重排字幕 | `voice-cut transcript.md` |
| `voice-mix` | 人声与 BGM 智能混音（80Hz 低切 + 2.5kHz 频段避让 + 淡入淡出） | `voice-mix clean.m4a --bgm bgm.mp3` |
| `voice-scale` | 按音频变速比等比例重排 SRT 字幕时间戳 | `voice-scale clean.srt --speed 1.15` |

---

## 七、 AI Agent 协同（Skill 支持）

本项目内置了完整的 AI Agent 技能说明书：[skills/voiceover-audio-cutter/SKILL.md](skills/voiceover-audio-cutter/SKILL.md)。  
如果你使用 **Antigravity、Claude Code、Cursor** 等 AI 助手，只需加载该 Skill，即可让 AI 自动帮你：
- 调用 `voice-transcribe` / `voice-cut` / `voice-mix` / `voice-scale`
- 批量校准 `transcript.md` 与字幕中的中英文科技专有名词
- 自动识别口误、重复句与废话，并加上 `~~删除线~~` 交给引擎无损剪切

---

## License

本项目采用 [MIT License](LICENSE) 开源。
