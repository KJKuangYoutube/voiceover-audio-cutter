#!/usr/bin/env python3
"""
mix_bgm.py - 创作者高保真口播与背景音乐智能混音引擎
打通 ~/Music/00_视频音频工作台 资产，实现：
1. BGM 智能循环（Loop）与总长对齐（自动裁切至人声终点）
2. 广播级响度平衡（人声主导，BGM 黄金 -24dB ~ -26dB 衬底）
3. 频率避让（Frequency Carving：切除次低频，在 1k~4k 人声存在感频段温和下切 2.5dB）
4. 头部 1.5s 柔和淡入 + 尾部 3.0s 自然淡出
"""
import sys
import os
import argparse
import shutil
import subprocess

BGM_HUB_ROOT = os.path.expanduser("~/Music/00_视频音频工作台/🎵 01_YouTube免版权背景音乐")

def get_ffmpeg_bin():
    for p in ["ffmpeg", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg"]:
        if shutil.which(p) or os.path.exists(p):
            return p
    raise FileNotFoundError("未找到 ffmpeg 工具。")

def get_ffprobe_bin():
    for p in ["ffprobe", "/opt/homebrew/bin/ffprobe", "/usr/local/bin/ffprobe", "/usr/bin/ffprobe"]:
        if shutil.which(p) or os.path.exists(p):
            return p
    raise FileNotFoundError("未找到 ffprobe 工具。")

def get_audio_duration(file_path: str) -> float:
    ffprobe = get_ffprobe_bin()
    cmd = [ffprobe, "-i", file_path, "-show_entries", "format=duration", "-v", "quiet", "-of", "csv=p=0"]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())

def list_available_bgm():
    bgms = []
    if os.path.exists(BGM_HUB_ROOT):
        for root, _, files in os.walk(BGM_HUB_ROOT):
            for f in files:
                if f.lower().endswith((".mp3", ".m4a", ".wav", ".aac")):
                    rel_dir = os.path.basename(root)
                    bgms.append((rel_dir, f, os.path.join(root, f)))
    return bgms

def resolve_bgm_path(bgm_input: str) -> str:
    if os.path.exists(bgm_input):
        return os.path.abspath(bgm_input)
    
    # 模糊匹配工作台内的 BGM
    all_bgm = list_available_bgm()
    query = bgm_input.lower().strip()
    
    # 1. 尝试全名匹配
    for cat, name, full_path in all_bgm:
        if query in name.lower() or query in cat.lower():
            return full_path
    
    raise FileNotFoundError(f"未在工作台找到匹配 '{bgm_input}' 的 BGM。可用文件可通过 --list 查看。")

def mix_vocal_and_bgm(
    vocal_path: str,
    bgm_path: str,
    output_path: str = None,
    bgm_db: float = -25.0,
    fade_in_sec: float = 1.5,
    fade_out_sec: float = 3.0,
    frequency_carving: bool = True
):
    ffmpeg = get_ffmpeg_bin()
    vocal_abs = os.path.abspath(vocal_path)
    bgm_abs = resolve_bgm_path(bgm_path)
    
    if not os.path.exists(vocal_abs):
        raise FileNotFoundError(f"人声音频不存在: {vocal_abs}")
    
    vocal_dur = get_audio_duration(vocal_abs)
    
    if not output_path:
        base, ext = os.path.splitext(vocal_abs)
        output_path = f"{base}_mixed.m4a"
    
    print(f"[*] 混音任务初始化:")
    print(f"    ├─ 人声音频: {vocal_abs} (时长: {vocal_dur:.2f}s)")
    print(f"    ├─ 背景音乐: {bgm_abs}")
    print(f"    ├─ BGM 相对音量: {bgm_db:.1f} dBFS (推荐 -24 ~ -28dB 黄金衬底)")
    print(f"    └─ 声学避让与淡化: 80Hz低切 + 2.5kHz微凹陷，头 {fade_in_sec}s 淡入，尾 {fade_out_sec}s 淡出")

    # 构建 BGM 音频滤镜链
    fade_out_start = max(0.0, vocal_dur - fade_out_sec)
    bgm_filters = []
    
    # 1. 频率雕刻（Frequency Carving）：避让人声敏感区
    if frequency_carving:
        bgm_filters.append("highpass=f=80")
        bgm_filters.append("equalizer=f=2500:width_type=o:w=1.5:g=-2.5")
        bgm_filters.append("lowpass=f=12000")
        
    # 2. 衰减音量到黄金衬底分贝
    bgm_filters.append(f"volume={bgm_db}dB")
    
    # 3. 头尾平滑淡入淡出
    bgm_filters.append(f"afade=t=in:st=0:d={fade_in_sec}")
    bgm_filters.append(f"afade=t=out:st={fade_out_start:.2f}:d={fade_out_sec}")

    filter_complex = (
        f"[1:a]{','.join(bgm_filters)}[bgm_proc];"
        f"[0:a][bgm_proc]amix=inputs=2:duration=first:dropout_transition=2[outa]"
    )

    cmd = [
        ffmpeg, "-y",
        "-i", vocal_abs,
        "-stream_loop", "-1", "-i", bgm_abs,
        "-filter_complex", filter_complex,
        "-map", "[outa]",
        "-c:a", "aac", "-b:a", "320k",
        output_path
    ]

    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    
    print(f"\n[🎉 混音导出完成！]")
    print(f"├─ 成果音频: {output_path}")
    print(f"└─ 听感规范: 人声清晰透亮，BGM 柔和铺底无冲突，直接可用！")
    return output_path

def main():
    parser = argparse.ArgumentParser(description="创作者口播与 BGM 智能混音工具")
    parser.add_argument("vocal", nargs="?", default=None, help="人声音频路径 (如 clean.m4a)")
    parser.add_argument("--bgm", "-b", default=None, help="BGM 路径或工作台内关键词 (如 'Forever' 或 'Crazy')")
    parser.add_argument("--volume", "-v", type=float, default=-25.0, help="BGM 相对电平增益 (默认 -25.0 dB)")
    parser.add_argument("--output", "-o", default=None, help="输出文件路径")
    parser.add_argument("--list", "-l", action="store_true", help="列出工作台所有可用免版权 BGM")
    args = parser.parse_args()

    if args.list:
        print("=== 00_视频音频工作台 现存免版权 BGM 库 ===")
        for cat, name, path in list_available_bgm():
            print(f"[{cat}] {name}")
        sys.exit(0)

    if not args.vocal:
        parser.print_help()
        sys.exit(1)

    if not args.bgm:
        print("[!] 请通过 --bgm 或 -b 指定一首背景乐（或使用 --list 查看工作台曲目）")
        sys.exit(1)

    mix_vocal_and_bgm(args.vocal, args.bgm, args.output, bgm_db=args.volume)


if __name__ == "__main__":
    main()
