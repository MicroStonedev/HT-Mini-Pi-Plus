# -*- coding: utf-8 -*-
"""为每个机位的 8 段素材生成「每秒一帧」接触表，用于挑选裁剪起点。

输出：results/videos/demo_1118/_sheet_<机位>.png
每行 = 一段素材，行首标文件名与总时长，帧上标秒数。
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from imageio_ffmpeg import get_ffmpeg_exe

FFMPEG = get_ffmpeg_exe()
SRC = Path("results/videos/raw_1118")
OUT = Path("results/videos/demo_1118")
FONT = r"C:\Windows\Fonts\msyh.ttc"

ANGLES = {
    "正面": ["正面静坐", "前方启动", "前方站立", "前方缓慢前进",
             "前方缓慢后退", "前方转向", "前方左右移动", "前方横向力扰动"],
    "侧前方": ["正斜方静坐", "侧前方启动", "侧前方站立", "侧前方缓慢前进",
               "侧前方缓慢后退", "侧前方转向", "侧前方左右移动", "侧前方横向力扰动"],
    "侧面": ["侧面静坐", "侧方启动", "侧方站立", "侧方缓慢前进",
             "侧方缓慢后退", "侧方转向", "侧方左右移动", "侧方横向力扰动"],
}

TH_W, TH_H = 96, 171      # 单帧缩略图（竖屏 9:16）
GAP, LABEL_W, HEAD = 4, 190, 34


def duration(p: Path) -> float:
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(p)],
                       capture_output=True, text=True, errors="ignore")
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            hms = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = hms.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def strip(name: str) -> Image.Image:
    """抽每秒一帧，横向拼接，帧上标秒数。"""
    src = SRC / f"{name}.mp4"
    dur = duration(src)
    n = max(1, int(dur))
    tmp = OUT / f"_f_{name}.png"
    font_esc = FONT.replace(":", r"\:")     # 滤镜里冒号必须转义
    vf = (f"fps=1,scale={TH_W}:{TH_H},"
          f"drawtext=fontfile='{font_esc}':text='%{{pts\\:hms}}':"
          f"fontcolor=white:fontsize=12:box=1:boxcolor=black@0.6:x=2:y=2,"
          f"tile={n}x1:padding={GAP}:color=white")
    subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(src), "-vf", vf, "-frames:v", "1", str(tmp)],
                   capture_output=True, text=True, errors="ignore")
    img = Image.open(tmp).convert("RGB")
    tmp.unlink(missing_ok=True)
    return img, dur, n


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for angle, files in ANGLES.items():
        sheets = []
        for f in files:
            img, dur, n = strip(f)
            sheets.append((f, dur, n, img))
        wid = LABEL_W + max(s[3].width for s in sheets)
        hei = HEAD + sum(s[3].height + GAP for s in sheets)
        canvas = Image.new("RGB", (wid, hei), (245, 247, 250))
        d = ImageDraw.Draw(canvas)
        f32 = ImageFont.truetype(FONT, 20)
        f18 = ImageFont.truetype(FONT, 16)
        d.text((12, 8), f"机位：{angle}（每秒一帧，帧上为秒数）", font=f32, fill=(14, 58, 87))
        y = HEAD
        for name, dur, n, img in sheets:
            d.text((12, y + 6), name, font=f18, fill=(27, 39, 51))
            d.text((12, y + 30), f"{dur:.1f}s / {n}帧", font=f18, fill=(92, 107, 122))
            canvas.paste(img, (LABEL_W, y))
            y += img.height + GAP
        out = OUT / f"_sheet_{angle}.png"
        canvas.save(out)
        print("saved", out, canvas.size)


if __name__ == "__main__":
    sys.exit(main())
