# -*- coding: utf-8 -*-
"""不依赖 ffmpeg 的 MP4 元数据读取：时长 / 分辨率 / 编码。

用途：ffmpeg 还没装好时先摸清素材规格，方便规划剪辑。
用法：python tools/probe_mp4.py results/videos/raw_1118
"""
import struct
import sys
from pathlib import Path

CONTAINERS = {b"moov", b"trak", b"mdia", b"minf", b"stbl"}
CODEC_NAMES = {
    b"hvc1": "HEVC", b"hev1": "HEVC", b"avc1": "H.264", b"avc3": "H.264",
    b"mp4v": "MPEG-4", b"av01": "AV1", b"vp09": "VP9",
}


def boxes(data, start, end):
    i = start
    while i + 8 <= end:
        size = struct.unpack(">I", data[i:i + 4])[0]
        typ = data[i + 4:i + 8]
        if size == 1:
            size = struct.unpack(">Q", data[i + 8:i + 16])[0]
            hdr = 16
        elif size == 0:
            size = end - i
            hdr = 8
        else:
            hdr = 8
        if size < hdr or i + size > end:
            return
        yield typ, i + hdr, i + size
        i += size


def find(data, start, end, want, depth=0):
    for typ, s, e in boxes(data, start, end):
        if typ == want:
            yield s, e
        elif typ in CONTAINERS and depth < 6:
            yield from find(data, s, e, want, depth + 1)


def probe(path: Path):
    data = path.read_bytes()
    dur = None
    w = h = None
    codec = None

    for s, e in find(data, 0, len(data), b"mvhd"):
        ver = data[s]
        if ver == 1:
            ts, d = struct.unpack(">IQ", data[s + 20:s + 32])
        else:
            ts, d = struct.unpack(">II", data[s + 12:s + 20])
        dur = d / ts if ts else None

    for s, e in find(data, 0, len(data), b"tkhd"):
        ver = data[s]
        off = s + (88 if ver == 1 else 76)
        wf, hf = struct.unpack(">II", data[off:off + 8])
        w, h = wf >> 16, hf >> 16
        break

    for s, e in find(data, 0, len(data), b"stsd"):
        # stsd: 4 size + 4 type + 4 ver/flags + 4 entry_count + [4 size + 4 format]
        four = data[s + 12:s + 16]
        codec = CODEC_NAMES.get(four, four.decode("latin-1", "ignore").strip())
        break

    return dur, w, h, codec


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "results/videos/raw_1118")
    files = sorted(root.glob("*.mp4"))
    total = 0.0
    print(f"{'文件':<24} {'时长':>7}  {'分辨率':>10}  {'编码':>6}")
    print("-" * 56)
    for f in files:
        try:
            dur, w, h, codec = probe(f)
        except Exception as ex:
            print(f"{f.name:<24} 解析失败: {ex}")
            continue
        mm, ss = int(dur // 60), dur - int(dur // 60) * 60
        total += dur
        print(f"{f.name:<24} {mm:>2}:{ss:04.1f}  {w}x{h}  {str(codec):>6}")
    print("-" * 56)
    print(f"共 {len(files)} 段，合计 {int(total//60)} 分 {total%60:.0f} 秒")


if __name__ == "__main__":
    main()
