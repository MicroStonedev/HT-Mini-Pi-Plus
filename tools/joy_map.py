# -*- coding: utf-8 -*-
"""按键映射测绘（顺序法，不依赖精确计时）。

原理：记录每个 button 索引 / 每根 axis 正负方向【首次被触发的时间】，
按时间排序即得到"你按压的先后顺序"，与预设按压顺序一一对应。

用法：开始后按预定义顺序，每个部件按住约 2 秒、依次进行、不要重叠。
"""
from __future__ import annotations
import time
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy

DUR = 120.0


class M(Node):
    def __init__(self):
        super().__init__("joy_map")
        self.n = 0
        self.first_b = {}   # idx -> t
        self.first_a = {}   # (idx, sign) -> t
        self.t0 = time.time()
        self.create_subscription(Joy, "/joy", self._cb, 30)

    def _cb(self, m):
        self.n += 1
        t = time.time() - self.t0
        for i, b in enumerate(m.buttons):
            if b and i not in self.first_b:
                self.first_b[i] = t
        for i, v in enumerate(m.axes):
            if abs(v) > 0.5:
                key = (i, "+" if v > 0 else "-")
                if key not in self.first_a:
                    self.first_a[key] = t


def main():
    rclpy.init()
    n = M()
    t0 = time.time()
    while time.time() - t0 < DUR:
        rclpy.spin_once(n, timeout_sec=0.02)

    print("总消息 %d\n" % n.n)
    print("=== button 首次触发顺序 ===")
    for idx, t in sorted(n.first_b.items(), key=lambda kv: kv[1]):
        print("  button[%2d]  首次触发 %6.1fs" % (idx, t))
    print("\n=== axis 首次偏离顺序（|v|>0.5）===")
    for (idx, sg), t in sorted(n.first_a.items(), key=lambda kv: kv[1]):
        print("  axes[%2d] %s  首次偏离 %6.1fs" % (idx, sg, t))
    print("\n说明：按触发时间排序后，与你按压的先后顺序对应。")
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
