#!/usr/bin/env python3
import sys
import os
import re
import json
import shutil
import difflib
import argparse
import numpy as np
import soundfile as sf
import subprocess

def get_ffmpeg_bin():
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

def map_old_time_to_new(old_time: float, keep_intervals: list) -> float:
    new_time = 0.0
    for s, e in keep_intervals:
        if old_time >= e:
            new_time += (e - s)
        elif old_time >= s:
            new_time += (old_time - s)
            return new_time
        else:
            return new_time
    return new_time

def detect_silence_by_db(
    wav_data: np.ndarray,
    sr: int,
    threshold_db: float = -38.0,
    min_silence_sec: float = 0.40,
    preroll_sec: float = 0.10,
    postroll_sec: float = 0.12,
    compress_gap_to: float = 0.15
):
    """
    达芬奇 Fairlight 声学分贝物理检测引擎:
    - 对 48kHz 音频做 10ms 帧平滑 RMS 能量扫描
    - 精准找出低于 threshold_db (如 -38dB) 的噪音/静音段
    - 应用 Pre-roll 和 Post-roll 缓冲与呼吸压缩
    """
    if wav_data.ndim > 1:
        mono = np.mean(wav_data, axis=1)
    else:
        mono = wav_data

    frame_len = int(sr * 0.010) # 10ms 一帧
    hop_len = int(sr * 0.005)   # 5ms 步进
    num_frames = (len(mono) - frame_len) // hop_len + 1

    # 计算每帧的分贝能量 (dBFS)
    # RMS = sqrt(mean(x^2))
    # dB = 20 * log10(RMS + 1e-9)
    frames = np.lib.stride_tricks.sliding_window_view(mono[:(num_frames-1)*hop_len + frame_len], frame_len)[::hop_len]
    rms = np.sqrt(np.mean(frames**2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)

    # 标记低于阈值的静音帧
    is_silent = db < threshold_db

    # 聚合连续静音区间
    silence_intervals = []
    in_silence = False
    start_frame = 0

    for i, silent in enumerate(is_silent):
        if silent and not in_silence:
            in_silence = True
            start_frame = i
        elif not silent and in_silence:
            in_silence = False
            duration = (i - start_frame) * 0.005
            if duration >= min_silence_sec:
                s_sec = start_frame * 0.005
                e_sec = i * 0.005
                silence_intervals.append((s_sec, e_sec))

    if in_silence:
        duration = (len(is_silent) - start_frame) * 0.005
        if duration >= min_silence_sec:
            silence_intervals.append((start_frame * 0.005, len(is_silent) * 0.005))

    # 在声学切除点应用达芬奇过渡保护 (Pre-roll / Post-roll / 呼吸压缩)
    db_cuts = []
    for s, e in silence_intervals:
        cut_start = s + postroll_sec + compress_gap_to
        cut_end = e - preroll_sec
        if cut_end > cut_start:
            db_cuts.append((cut_start, cut_end))

    return db_cuts

def parse_edited_markdown(md_file: str, wav_data: np.ndarray, sr: int):
    md_dir = os.path.dirname(os.path.abspath(md_file))
    raw_json = os.path.join(md_dir, "timestamps_raw.json")
    if not os.path.exists(raw_json):
        raw_json = "timestamps_raw.json"

    with open(raw_json, "r", encoding="utf-8") as f:
        meta = json.load(f)
    with open(md_file, "r", encoding="utf-8") as f:
        content = f.read()

    # 达芬奇参数读取（支持用户在 Markdown 顶部修改）
    threshold_db = meta.get("db_threshold", -38.0)
    min_pause_sec = meta.get("min_pause_sec", 0.40)
    preroll_sec = meta.get("preroll_sec", 0.10)
    postroll_sec = meta.get("postroll_sec", 0.12)
    compress_gap_to = meta.get("compress_gap_to", 0.15)

    m_db = re.search(r"<!--\s*SILENCE_DB:\s*([-\d\.]+)", content)
    if m_db:
        threshold_db = float(m_db.group(1))
    m_pre = re.search(r"<!--\s*PRE_ROLL:\s*([\d\.]+)", content)
    if m_pre:
        preroll_sec = float(m_pre.group(1))
    m_post = re.search(r"<!--\s*POST_ROLL:\s*([\d\.]+)", content)
    if m_post:
        postroll_sec = float(m_post.group(1))
    m_pause = re.search(r"<!--\s*MIN_PAUSE:\s*([\d\.]+)", content)
    if m_pause:
        min_pause_sec = float(m_pause.group(1))
    m_gap = re.search(r"<!--\s*COMPRESS_GAP:\s*([\d\.]+)", content)
    if m_gap:
        compress_gap_to = float(m_gap.group(1))

    print(f"[*] 达芬奇声学分贝参数:")
    print(f"    ├─ 低于分贝阈值切除: {threshold_db:.1f} dB (低于此音量视为底噪/停顿)")
    print(f"    ├─ 句首呼吸保留 (Pre-roll): {preroll_sec*1000:.0f} ms (防止吞字生硬)")
    print(f"    ├─ 句尾衰减保留 (Post-roll): {postroll_sec*1000:.0f} ms (保持自然声学尾韵)")
    print(f"    └─ 自然呼吸留白 (Gap): {compress_gap_to*1000:.0f} ms")

    all_words = []
    for seg in meta.get("segments", []):
        for w in seg.get("words", []):
            all_words.append({
                "word": w.get("word", "").strip(),
                "start": w.get("start", 0.0),
                "end": w.get("end", 0.0)
            })

    delete_intervals = []

    # 1. 达芬奇分贝扫描切除
    db_cuts = detect_silence_by_db(
        wav_data, sr,
        threshold_db=threshold_db,
        min_silence_sec=min_pause_sec,
        preroll_sec=preroll_sec,
        postroll_sec=postroll_sec,
        compress_gap_to=compress_gap_to
    )
    delete_intervals.extend(db_cuts)

    # 2. 用户选词划线删除 ~~废话~~
    deleted_patterns = re.findall(r"~~(.*?)~~", content)
    for p in deleted_patterns:
        clean_text = re.sub(r"\[停顿:.*?\]", "", p).strip()
        if not clean_text:
            continue
        for i in range(len(all_words)):
            matched = ""
            for j in range(i, min(len(all_words), i + 35)):
                matched += all_words[j]["word"]
                if clean_text in matched:
                    delete_intervals.append((all_words[i]["start"], all_words[j]["end"]))
                    break

    # 3. 用户退格 Backspace 删字 Diff
    orig_chars = "".join([w["word"] for w in all_words])
    clean_content = re.sub(r"<!--.*?-->", "", content, flags=re.DOTALL)
    clean_content = re.sub(r"#.*?\n", "", clean_content)
    clean_content = re.sub(r">.*?\n", "", clean_content)
    clean_content = re.sub(r"\[\d+:\d+.*?\d+\]", "", clean_content)
    clean_content = re.sub(r"\[停顿:.*?\]", "", clean_content)
    clean_content = re.sub(r"~~.*?~~", "", clean_content)
    edited_chars = "".join(re.findall(r"[\u4e00-\u9fa5a-zA-Z0-9]+", clean_content))

    matcher = difflib.SequenceMatcher(None, orig_chars, edited_chars)
    word_char_map = []
    for w in all_words:
        for ch in w["word"]:
            word_char_map.append(w)

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == 'delete':
            if i1 < len(word_char_map) and i2 <= len(word_char_map):
                s_time = word_char_map[i1]["start"]
                e_time = word_char_map[min(i2 - 1, len(word_char_map) - 1)]["end"]
                delete_intervals.append((s_time, e_time))

    # 合并所有删除区间
    delete_intervals = sorted(delete_intervals, key=lambda x: x[0])
    merged_deletes = []
    for interval in delete_intervals:
        if not merged_deletes:
            merged_deletes.append(interval)
        else:
            prev_s, prev_e = merged_deletes[-1]
            if interval[0] <= prev_e:
                merged_deletes[-1] = (prev_s, max(prev_e, interval[1]))
            else:
                merged_deletes.append(interval)

    return meta["source_file"], merged_deletes, meta.get("segments", [])

def generate_realigned_srt(segments: list, keep_intervals: list, deletes: list, out_srt_path: str):
    srt_entries = []
    idx = 1

    for seg in segments:
        words = seg.get("words", [])
        kept_words = []
        for w in words:
            w_start = w["start"]
            w_end = w["end"]
            is_deleted = any(d_s <= w_start and w_end <= d_e for d_s, d_e in deletes)
            if not is_deleted:
                kept_words.append(w)

        if not kept_words:
            continue

        new_start = map_old_time_to_new(kept_words[0]["start"], keep_intervals)
        new_end = map_old_time_to_new(kept_words[-1]["end"], keep_intervals)
        line_text = "".join([w["word"].strip() for w in kept_words])

        if new_end > new_start and line_text:
            s_str = format_timestamp_srt(new_start)
            e_str = format_timestamp_srt(new_end)
            srt_entries.append(f"{idx}\n{s_str} --> {e_str}\n{line_text}\n\n")
            idx += 1

    with open(out_srt_path, "w", encoding="utf-8") as f:
        f.writelines(srt_entries)
    return out_srt_path

def render_smooth_audio_cut(
    md_file: str,
    output_audio: str = None,
    crossfade_ms: int = 15
):
    ffmpeg = get_ffmpeg_bin()
    md_dir = os.path.dirname(os.path.abspath(md_file))
    
    # 预读源音频
    raw_json = os.path.join(md_dir, "timestamps_raw.json")
    if not os.path.exists(raw_json):
        raw_json = "timestamps_raw.json"
    with open(raw_json, "r", encoding="utf-8") as f:
        meta = json.load(f)
    source_file = meta["source_file"]

    base_name = os.path.splitext(os.path.basename(source_file))[0]
    if not output_audio:
        base, ext = os.path.splitext(source_file)
        if ext.lower() in [".wav", ".mp3", ".m4a", ".aac", ".flac"]:
            output_audio = os.path.join(md_dir, f"{base_name}_clean{ext}")
        else:
            output_audio = os.path.join(md_dir, f"{base_name}_clean.wav")

    final_srt_path = os.path.join(md_dir, f"{base_name}_clean.srt")

    # 转为高精度浮点 PCM
    temp_wav_in = os.path.join(md_dir, "temp_render_in.wav")
    subprocess.run([
        ffmpeg, "-y", "-i", source_file,
        "-vn", "-acodec", "pcm_s24le", "-ar", "48000", temp_wav_in
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    wav, sr = sf.read(temp_wav_in, dtype='float32')
    total_sec = len(wav) / sr

    # 声学分贝物理检测 + 用户划线解析
    source_file, deletes, segments = parse_edited_markdown(md_file, wav, sr)

    print(f"[*] 源录音文件: {source_file}")
    print(f"[*] 声学分贝扫描与废话剔除共: {len(deletes)} 处")

    # 计算保留区间
    keep_intervals = []
    curr = 0.0
    for d_start, d_end in deletes:
        if d_start > curr:
            keep_intervals.append((curr, d_start))
        curr = max(curr, d_end)
    if curr < total_sec:
        keep_intervals.append((curr, total_sec))

    if not keep_intervals:
        print("[!] 错误：未找到保留片段！")
        return

    # 等功率交叉淡化核心计算
    cf_samples = int(sr * (crossfade_ms / 1000.0))
    fade_out = np.cos(np.linspace(0, np.pi / 2, cf_samples))
    fade_in = np.sin(np.linspace(0, np.pi / 2, cf_samples))

    if wav.ndim > 1:
        fade_out = fade_out[:, np.newaxis]
        fade_in = fade_in[:, np.newaxis]

    chunks = []
    for s, e in keep_intervals:
        s_idx = max(0, int(s * sr))
        e_idx = min(len(wav), int(e * sr))
        if e_idx > s_idx:
            chunks.append(wav[s_idx:e_idx])

    stitched = chunks[0].copy()
    for next_chunk in chunks[1:]:
        if len(stitched) < cf_samples or len(next_chunk) < cf_samples:
            stitched = np.concatenate([stitched, next_chunk])
            continue
        stitched[-cf_samples:] = stitched[-cf_samples:] * fade_out + next_chunk[:cf_samples] * fade_in
        stitched = np.concatenate([stitched, next_chunk[cf_samples:]])

    temp_wav_out = os.path.join(md_dir, "temp_render_out.wav")
    sf.write(temp_wav_out, stitched, sr, subtype='PCM_24')

    print(f"[*] 正在导出广播级平滑音频: {output_audio} ...")
    out_ext = os.path.splitext(output_audio)[1].lower()

    if out_ext in [".wav"]:
        if os.path.exists(output_audio):
            os.remove(output_audio)
        os.rename(temp_wav_out, output_audio)
    elif out_ext in [".m4a", ".aac"]:
        subprocess.run([ffmpeg, "-y", "-i", temp_wav_out, "-c:a", "aac", "-b:a", "320k", output_audio],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    elif out_ext in [".mp3"]:
        subprocess.run([ffmpeg, "-y", "-i", temp_wav_out, "-c:a", "libmp3lame", "-q:a", "0", output_audio],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    elif out_ext in [".flac"]:
        subprocess.run([ffmpeg, "-y", "-i", temp_wav_out, "-c:a", "flac", output_audio],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    else:
        subprocess.run([ffmpeg, "-y", "-i", temp_wav_out, output_audio],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    for f in [temp_wav_in, temp_wav_out]:
        if os.path.exists(f):
            os.remove(f)

    generate_realigned_srt(segments, keep_intervals, deletes, final_srt_path)

    new_len = len(stitched) / sr
    saved_time = total_sec - new_len
    print(f"\n[🎉 剪辑导出完毕！]")
    print(f"├─ 原音频时长: {total_sec:.2f} 秒")
    print(f"├─ 剪后净时长: {new_len:.2f} 秒 (剔除停顿与口误: {saved_time:.2f} 秒)")
    print(f"├─ 成果音频: {output_audio}")
    print(f"└─ 成果字幕: {final_srt_path} (时间轴已重新自动校准)")
    return output_audio

def main():
    parser = argparse.ArgumentParser(description="执行音频平滑剪切与字幕重排")
    parser.add_argument("md", nargs="?", default="transcript.md")
    parser.add_argument("--output", "-o", default=None)
    args = parser.parse_args()

    render_smooth_audio_cut(args.md, args.output)


if __name__ == "__main__":
    main()
