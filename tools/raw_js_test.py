# -*- coding: utf-8 -*-
"""直接读 /dev/input/js0 的原始事件，区分 INIT 包与真实按键/轴事件。

用法（机器人上）：python3 raw_js_test.py --secs 10
"""
from __future__ import annotations
import argparse, os, select, struct, sys, time


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=10.0)
    ap.add_argument("--dev", default="/dev/input/js0")
    a = ap.parse_args()
    try:
        fd = os.open(a.dev, os.O_RDONLY | os.O_NONBLOCK)
    except Exception as e:
        print("打不开设备:", e); return 1
    init, real, samples = 0, 0, []
    t0 = time.time()
    print("监听 %s %.0fs（请按 R1/L1、推摇杆）..." % (a.dev, a.secs), flush=True)
    while time.time() - t0 < a.secs:
        r, _, _ = select.select([fd], [], [], 0.2)
        if not r:
            continue
        try:
            d = os.read(fd, 8)
        except BlockingIOError:
            continue
        if len(d) != 8:
            continue
        val = struct.unpack("<h", d[4:6])[0]
        typ = d[6]
        num = d[7]
        if typ & 0x80:
            init += 1
        else:
            real += 1
            if len(samples) < 12:
                kind = "BUTTON" if (typ & 0x01) else "AXIS"
                samples.append((round(time.time() - t0, 2), kind, num, val))
    os.close(fd)
    print("INIT 包: %d  真实事件: %d" % (init, real))
    if samples:
        print("前 12 个真实事件 (t, 类型, 编号, 值):")
        for s in samples:
            print("  ", s)
    if real == 0:
        print("\n判定：设备只发 INIT、无真实输入 → 手柄未在发送（或未真正配对到本 dongle）")
    else:
        print("\n判定：设备在发送真实事件 → ROS joy 节点应能收到；若 /joy 仍无数据，重启发 joy 节点")
    return 0


if __name__ == "__main__":
    sys.exit(main())
