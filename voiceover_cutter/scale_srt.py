#!/usr/bin/env python3
"""
scale_srt.py - 字幕毫秒级等比例变速重排工具
支持直接指定倍速 (如 --speed 1.20) 或传入原音频与变速后音频自动对齐。
"""
import sys
import os
import re
import argparse
import shutil
import subprocess

def get_ffprobe_bin():
    for p in ["ffprobe", "/opt/homebrew/bin/ffprobe", "/usr/local/bin/ffprobe", "/usr/bin/ffprobe"]:
        if shutil.which(p) or os.path.exists(p):
            return p
    raise FileNotFoundError("未找到 ffprobe 工具，请检查 ffmpeg 安装。")

def get_audio_duration(file_path: str) -> float:
    ffprobe = get_ffprobe_bin()
    cmd = [ffprobe, "-i", file_path, "-show_entries", "format=duration", "-v", "quiet", "-of", "csv=p=0"]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())

def parse_time(t_str: str) -> float:
    h, m, s = t_str.strip().split(":")
    s, ms = s.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0

def fmt_time(sec: float) -> str:
    if sec < 0:
        sec = 0.0
    total_ms = int(round(sec * 1000))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def scale_srt(input_srt: str, output_srt: str, speed_factor: float):
    with open(input_srt, "r", encoding="utf-8") as f:
        content = f.read().strip()

    blocks = content.split("\n\n")
    new_blocks = []

    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) >= 3 and "-->" in lines[1]:
            idx = lines[0]
            t_start, t_end = lines[1].split("-->")
            s_sec = parse_time(t_start) / speed_factor
            e_sec = parse_time(t_end) / speed_factor
            new_time_line = f"{fmt_time(s_sec)} --> {fmt_time(e_sec)}"
            text_lines = "\n".join(lines[2:])
            new_blocks.append(f"{idx}\n{new_time_line}\n{text_lines}")
        else:
            new_blocks.append(block)

    result = "\n\n".join(new_blocks) + "\n"
    with open(output_srt, "w", encoding="utf-8") as f:
        f.write(result)

    print(f"[✓] 字幕变速缩放完成！")
    print(f"├─ 源字幕文件: {input_srt}")
    print(f"├─ 缩放倍速: {speed_factor:.4f}x")
    print(f"└─ 成果字幕: {output_srt}")

def main():
    parser = argparse.ArgumentParser(description="按音频变速比等比重排 SRT 字幕时间戳")
    parser.add_argument("srt", help="输入 SRT 字幕路径")
    parser.add_argument("--speed", "-s", type=float, default=None, help="加速倍速，如 1.20 或 1.15")
    parser.add_argument("--orig-audio", help="原音频文件路径（用于自动计算倍速）")
    parser.add_argument("--new-audio", help="变速后音频路径（用于自动计算倍速）")
    parser.add_argument("--output", "-o", default=None, help="输出 SRT 路径（默认在原名后加 _speed.srt）")
    args = parser.parse_args()

    speed = args.speed
    if speed is None:
        if args.orig_audio and args.new_audio:
            d_orig = get_audio_duration(args.orig_audio)
            d_new = get_audio_duration(args.new_audio)
            speed = d_orig / d_new
            print(f"[*] 自动测定音频时长: 原音频 {d_orig:.2f}s, 变速后 {d_new:.2f}s => 测定倍速: {speed:.4f}x")
        else:
            print("[!] 错误：请通过 --speed 指定倍速，或同时提供 --orig-audio 与 --new-audio！")
            sys.exit(1)

    out_path = args.output
    if not out_path:
        base, ext = os.path.splitext(args.srt)
        out_path = f"{base}_{speed:.2f}x{ext}"

    scale_srt(args.srt, out_path, speed)


if __name__ == "__main__":
    main()
