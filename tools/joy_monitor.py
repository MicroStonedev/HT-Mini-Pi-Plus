# -*- coding: utf-8 -*-
"""手柄输入监测：打印被按下的按键索引与动过的轴，用于确认 R1/L1 映射。

用法（机器人上）：
    source /opt/ros/foxy/setup.bash
    python3 joy_monitor.py --secs 30
"""
from __future__ import annotations

import argparse
import sys
import time

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy


class Probe(Node):
    def __init__(self):
        super().__init__("joy_monitor")
        self.n = 0
        self.buttons = None
        self.axes = None
        self.create_subscription(Joy, "/joy", self._cb, 20)

    def _cb(self, m):
        self.n += 1
        self.buttons = list(m.buttons)
        self.axes = list(m.axes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=30.0)
    ap.add_argument("--axis-th", type=float, default=0.5)
    a = ap.parse_args()

    rclpy.init()
    n = Probe()
    print("=== 请依次操作：按 R1(右肩)、按 L1(左肩)、推左摇杆前后 ===", flush=True)
    t0 = time.time()
    seen_b, seen_a = set(), set()
    axes_vals = {}
    while time.time() - t0 < a.secs:
        rclpy.spin_once(n, timeout_sec=0.05)
        if n.buttons is not None:
            for i, v in enumerate(n.buttons):
                if v and i not in seen_b:
                    seen_b.add(i)
                    print("  buttons[%d] 按下   t=%.1fs" % (i, time.time() - t0), flush=True)
        if n.axes is not None:
            for i, v in enumerate(n.axes):
                if abs(v) > a.axis_th:
                    if i not in seen_a:
                        seen_a.add(i)
                        print("  axes[%d]=%+.2f    t=%.1fs" % (i, v, time.time() - t0), flush=True)
                    axes_vals[i] = v

    print()
    print("消息数: %d / %ds" % (n.n, int(a.secs)))
    print("按下的按键索引:", sorted(seen_b) if seen_b else "无")
    print("动过的轴索引  :", sorted(seen_a) if seen_a else "无")
    if not seen_b:
        print("⚠ 完全没收到按键 —— 检查手柄是否开机/接收器是否插好/是否在 DInput 模式")
    elif 5 in seen_b:
        print("✅ buttons[5] = R1 映射正确")
    else:
        print("⚠ 收到按键但没有 buttons[5] —— 该手柄的 R1 可能在别的索引，见上面列表")
    n.destroy_node()
    rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
