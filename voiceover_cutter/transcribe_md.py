#!/usr/bin/env python3
import sys
import os
import re
import json
import shutil
import argparse
import subprocess

try:
    import mlx_whisper
    HAS_MLX = True
except ImportError:
    HAS_MLX = False

try:
    from faster_whisper import WhisperModel
    HAS_FASTER_WHISPER = True
except ImportError:
    HAS_FASTER_WHISPER = False

def get_ffmpeg_bin():
    """智能查找 ffmpeg 路径，优先 Homebrew 与系统 PATH"""
    bin_path = shutil.which("ffmpeg")
    if bin_path:
        return bin_path
    for candidate in ["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg"]:
        if os.path.exists(candidate):
            return candidate
    raise FileNotFoundError("未在系统中找到 ffmpeg，请检查安装路径。")

def format_timestamp_srt(seconds: float) -> str:
    millis = int(round((seconds - int(seconds)) * 1000))
    seconds = int(seconds)
    mins, secs = divmod(seconds, 60)
    hours, mins = divmod(mins, 60)
    return f"{hours:02d}:{mins:02d}:{secs:02d},{millis:03d}"

def extract_audio(input_media: str, target_dir: str):
    ffmpeg = get_ffmpeg_bin()
    temp_wav = os.path.join(target_dir, "temp_16k.wav")
    cmd = [
        ffmpeg, "-y", "-i", input_media,
        "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
        temp_wav
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return temp_wav

# 默认的中英文夹杂/科技/AI/客户端专属词典提示词（可以自由扩充）
DEFAULT_HOTWORDS = (
    "这是一个科技与软件口播节目，涉及专有名词、App名称和AI术语："
    "Clash, Shadowrocket, Quantumult X, Loon, Surge, Sing-box, Stash, v2ray, Xray, Hysteria, "
    "Claude, ChatGPT, OpenAI, Gemini, DeepSeek, Cursor, VS Code, Python, macOS, iOS, Android, "
    "LLM, Agent, API, UI, App, Token, Web, URL, GitHub, Proxy, Node, SSR, Sub."
)

LOCAL_MODEL_DIR = os.environ.get(
    "VOICE_CUTTER_MODEL_DIR",
    os.path.expanduser("~/.cache/voiceover-cutter/models/whisper-small-mlx"),
)

# 若本地缓存模型已存在，则启用纯离线模式，杜绝联网检查与二次下载
if os.path.exists(LOCAL_MODEL_DIR):
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"

def transcribe_and_export_both(
    input_file: str,
    output_md: str = "transcript.md",
    model_name: str = LOCAL_MODEL_DIR,
    db_threshold: float = -38.0,
    min_pause_sec: float = 0.40,
    preroll_sec: float = 0.10,     # 默认留出 100ms 头部呼吸过渡
    postroll_sec: float = 0.12,    # 默认留出 120ms 尾部自然过渡
    hotwords: str = DEFAULT_HOTWORDS
):
    out_dir = os.path.dirname(os.path.abspath(output_md))
    os.makedirs(out_dir, exist_ok=True)

    print(f"[*] 正在提取音轨: {input_file} ...")
    temp_wav = extract_audio(input_file, out_dir)

    if HAS_MLX:
        print(f"[*] 正在使用 Apple Silicon MLX-Whisper 转写口播...")
        actual_model = LOCAL_MODEL_DIR if os.path.exists(LOCAL_MODEL_DIR) else "mlx-community/whisper-small-mlx"
        result = mlx_whisper.transcribe(
            temp_wav,
            path_or_hf_repo=actual_model,
            word_timestamps=True,
            language="zh",
            initial_prompt=hotwords
        )
    elif HAS_FASTER_WHISPER:
        print(f"[*] 正在使用 Faster-Whisper 转写口播...")
        fw_model = WhisperModel("small", device="auto", compute_type="auto")
        segments_gen, _ = fw_model.transcribe(
            temp_wav,
            language="zh",
            initial_prompt=hotwords,
            word_timestamps=True
        )
        segments_list = []
        for seg in segments_gen:
            words_list = []
            if seg.words:
                for w in seg.words:
                    words_list.append({"word": w.word, "start": w.start, "end": w.end})
            segments_list.append({
                "start": seg.start,
                "end": seg.end,
                "text": seg.text,
                "words": words_list
            })
        result = {"segments": segments_list}
    else:
        raise RuntimeError(
            "未检测到语音转写引擎。macOS 请安装 mlx-whisper，Windows/Linux 请安装 faster-whisper。"
        )

    out_dir = os.path.dirname(os.path.abspath(output_md))
    base_name = os.path.splitext(os.path.basename(input_file))[0]
    orig_srt_path = os.path.join(out_dir, f"{base_name}_original.srt")

    # 1. 导出原始完整版 SRT
    srt_lines = []
    srt_idx = 1
    for seg in result.get("segments", []):
        s_str = format_timestamp_srt(seg["start"])
        e_str = format_timestamp_srt(seg["end"])
        text = seg["text"].strip()
        if text:
            srt_lines.append(f"{srt_idx}\n{s_str} --> {e_str}\n{text}\n\n")
            srt_idx += 1

    with open(orig_srt_path, "w", encoding="utf-8") as f:
        f.writelines(srt_lines)

    # 2. 导出可调参数的 Markdown 工作稿
    meta_data = {
        "source_file": os.path.abspath(input_file),
        "db_threshold": db_threshold,
        "min_pause_sec": min_pause_sec,
        "preroll_sec": preroll_sec,
        "postroll_sec": postroll_sec,
        "compress_gap_to": 0.15,
        "segments": result.get("segments", [])
    }
    
    meta_path = os.path.join(out_dir, "timestamps_raw.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta_data, f, ensure_ascii=False, indent=2)

    lines = [
        f"# 口播修剪工作稿: {os.path.basename(input_file)}\n\n",
        "<!-- 达芬奇 Fairlight 声学核心参数调优 (你可以在这里直接修改数值) -->\n",
        f"<!-- SILENCE_DB: {db_threshold} (低于此分贝切除，如 -38 到 -42) -->\n",
        f"<!-- PRE_ROLL: {preroll_sec} (句首呼吸保留，防生硬) -->\n",
        f"<!-- POST_ROLL: {postroll_sec} (句尾衰减保留，防生硬) -->\n",
        f"<!-- MIN_PAUSE: {min_pause_sec} (超过多少秒的停顿才被切) -->\n",
        f"<!-- COMPRESS_GAP: 0.15 (停顿压缩后的呼吸间隙) -->\n\n",
        "> 【使用说明】\n",
        "> 1. 选中不要的口误词句，按 **Option + S** 加删除线 `~~词句~~` (或直接退格 Backspace 删字)\n",
        "> 2. 停顿标记 `[停顿: X.Xs]` 会按照上面设置的自然过渡缓冲自动修剪。\n",
        "> 3. 修改完成后按 Cmd + S 保存，直接双击运行剪辑 App 即可。\n\n",
        "---\n\n"
    ]

    last_end = 0.0
    for seg in result.get("segments", []):
        words = seg.get("words", [])
        seg_parts = []
        for w in words:
            word = w.get("word", "").strip()
            start = w.get("start", 0.0)
            end = w.get("end", 0.0)

            pause = start - last_end
            if pause >= min_pause_sec and last_end > 0:
                seg_parts.append(f" [停顿: {pause:.2f}s] ")

            seg_parts.append(word)
            last_end = end

        time_tag = f"[{seg['start']:.2f} -> {seg['end']:.2f}]"
        lines.append(f"{time_tag} {''.join(seg_parts)}\n\n")

    with open(output_md, "w", encoding="utf-8") as f:
        f.writelines(lines)

    if os.path.exists(temp_wav):
        os.remove(temp_wav)

    print(f"[✓] 转录完成！")
    print(f"├─ 原始对照字幕: {orig_srt_path}")
    print(f"└─ 可编辑标记稿: {output_md}")
    return output_md

def main():
    parser = argparse.ArgumentParser(description="转写口播并生成 SRT 对照及编辑 Markdown")
    parser.add_argument("input", help="输入音频或视频文件路径")
    parser.add_argument("--output", default="transcript.md", help="输出 Markdown 路径")
    parser.add_argument("--db", type=float, default=-38.0, help="静音分贝阈值(默认 -38dB)")
    parser.add_argument("--pause", type=float, default=0.40, help="最小停顿时长(秒，默认0.40)")
    parser.add_argument("--preroll", type=float, default=0.10, help="句首过渡保留(秒，默认0.10)")
    parser.add_argument("--postroll", type=float, default=0.12, help="句尾过渡保留(秒，默认0.12)")
    args = parser.parse_args()

    transcribe_and_export_both(
        args.input,
        args.output,
        db_threshold=args.db,
        min_pause_sec=args.pause,
        preroll_sec=args.preroll,
        postroll_sec=args.postroll
    )


if __name__ == "__main__":
    main()
