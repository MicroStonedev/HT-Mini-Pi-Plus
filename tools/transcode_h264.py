# -*- coding: utf-8 -*-
"""批量把手机 HEVC 素材转成 H.264（Windows 可直接播放 / 交付规格）。

不修改原始素材：输出到 <src>_h264/ 目录。

用法：
    python tools/transcode_h264.py results/videos/raw_1118
    python tools/transcode_h264.py results/videos/raw_1118 --jobs 4 --crf 20

参数说明：
    --crf   18(高质量) ~ 23(小体积)，默认 20：肉眼无损且体积约 HEVC 的 3~4 倍
    --jobs  并行数，默认 4（机器多为 8 核，4 路 x264 veryfast 基本吃满）
    --height 输出高度上限，默认 0=保持原分辨率（竖屏 1080x1920 原样保留）
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from imageio_ffmpeg import get_ffmpeg_exe

FFMPEG = get_ffmpeg_exe()


def probe(path: Path):
    """返回 (编码, 宽, 高, 时长, 是否有音轨)。"""
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True, errors="ignore")
    txt = r.stderr
    codec = w = h = dur = None
    has_audio = "Audio:" in txt
    for line in txt.splitlines():
        s = line.strip()
        if "Video:" in s and codec is None:
            if "hevc" in s:
                codec = "HEVC"
            elif "h264" in s:
                codec = "H.264"
            else:
                codec = s.split("Video:")[1].split()[0].strip(",")
            if "x" in s:
                for tok in s.split(","):
                    tok = tok.strip()
                    if "x" in tok and tok.replace("x", "").isdigit():
                        w, h = (int(x) for x in tok.split("x"))
                        break
        if s.startswith("Duration:"):
            hh, mm, ss = s.split("Duration:")[1].split(",")[0].strip().split(":")
            dur = int(hh) * 3600 + int(mm) * 60 + float(ss)
    return codec, w, h, dur, has_audio


def transcode(src: Path, dst: Path, crf: int, height: int):
    vf = []
    if height:
        vf.append(f"scale=-2:{height}")
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
           "-i", str(src), "-map", "0:v:0"]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    # 音轨：有就转 aac，没有就不加
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(src)],
                       capture_output=True, text=True, errors="ignore")
    if "Audio:" in r.stderr:
        cmd += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "128k"]
    cmd += [str(dst)]
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
    if p.returncode != 0:
        return False, 0.0, p.stderr.strip()[-300:]
    return True, time.time() - t0, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="?", default="results/videos/raw_1118")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--height", type=int, default=0)
    a = ap.parse_args()

    src_dir = Path(a.src)
    dst_dir = src_dir.parent / (src_dir.name + "_h264")
    dst_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(src_dir.glob("*.mp4"))
    if not files:
        print(f"没找到 mp4：{src_dir}")
        return 1

    print(f"源目录：{src_dir}   共 {len(files)} 段")
    print(f"输出  ：{dst_dir}   CRF={a.crf}  并行={a.jobs}\n")

    todo = [(f, dst_dir / f.name) for f in files
            if not (dst_dir / f.name).exists()]

    ok = skipped = 0
    total_t = 0.0
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        futs = {ex.submit(transcode, s, d, a.crf, a.height): (s, d) for s, d in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            s, d = futs[fut]
            good, dt, err = fut.result()
            if good:
                ok += 1
                total_t += dt
                in_mb = s.stat().st_size / 1e6
                out_mb = d.stat().st_size / 1e6
                print(f"[{i:>2}/{len(todo)}] {s.name:<22} "
                      f"{in_mb:6.1f} MB → {out_mb:6.1f} MB  {dt:5.1f}s")
            else:
                print(f"[{i:>2}/{len(todo)}] {s.name:<22} 失败：{err}")
    skipped = len(files) - len(todo)

    print(f"\n完成：成功 {ok}，跳过已存在 {skipped}")
    if ok:
        print(f"平均每段 {total_t/ok:.1f} s")


if __name__ == "__main__":
    sys.exit(main())
