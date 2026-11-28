# -*- coding: utf-8 -*-
"""手柄轴采样：抓 /joy 的 axes[2](LT) / axes[5](RT) 是否被误触发。

用法（机器人上）:
    python3 joy_probe.py --secs 8
输出：每 0.5 s 打印 axes[2]/axes[5] 的最小值，以及是否越过 -0.5 阈值。
"""
import argparse
import time

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy


class P(Node):
    def __init__(self, topic):
        super().__init__("joy_probe")
        self.axes = []
        self.n = 0
        self.stamp = None
        self.create_subscription(Joy, topic, self._cb, 10)

    def _cb(self, m):
        self.axes = list(m.axes)
        self.stamp = (m.header.stamp.sec, m.header.stamp.nanosec)
        self.n += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=8.0)
    ap.add_argument("--topic", default="/joy", help="/joy=归一化后 /joy_raw=原始")
    a = ap.parse_args()
    rclpy.init()
    n = P(a.topic)
    t0 = time.time()
    min2 = 1.0
    min5 = 1.0
    last_print = 0.0
    while time.time() - t0 < a.secs:
        rclpy.spin_once(n, timeout_sec=0.02)
        if len(n.axes) > 5:
            min2 = min(min2, n.axes[2])
            min5 = min(min5, n.axes[5])
            if time.time() - last_print > 0.5:
                last_print = time.time()
                print("t=%.1f  LT(ax2)=%.3f  RT(ax5)=%.3f  msgs=%d  stamp=%s"
                      % (time.time() - t0, n.axes[2], n.axes[5], n.n, n.stamp), flush=True)
    print("\n最小值: LT(ax2)=%.3f  RT(ax5)=%.3f  阈值=-0.5" % (min2, min5))
    print("误触发: %s" % ("是（未触碰也越界）" if (min2 < -0.5 or min5 < -0.5) else "否（都在安全区）"))
    n.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
