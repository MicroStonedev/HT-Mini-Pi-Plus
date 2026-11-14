# -*- coding: utf-8 -*-
"""记录 /joy 中所有"非中性"帧（有按键或摇杆偏离），用于核对按键映射。"""
from __future__ import annotations
import argparse, time
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy


class W(Node):
    def __init__(self):
        super().__init__("joy_watch")
        self.n = 0
        self.hits = []
        self.t0 = time.time()
        self.create_subscription(Joy, "/joy", self._cb, 20)

    def _cb(self, m):
        self.n += 1
        btns = [i for i, b in enumerate(m.buttons) if b]
        axes = [(i, round(a, 2)) for i, a in enumerate(m.axes) if abs(a) > 0.15]
        if btns or axes:
            t = time.time() - self.t0
            self.hits.append((t, btns, axes))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=60.0)
    a = ap.parse_args()
    rclpy.init()
    w = W()
    t0 = time.time()
    while time.time() - t0 < a.secs:
        rclpy.spin_once(w, timeout_sec=0.05)
    print("总消息 %d，非中性帧 %d" % (w.n, len(w.hits)))
    seen_b, seen_a = set(), set()
    for t, b, ax in w.hits:
        seen_b.update(b); seen_a.update(i for i, _ in ax)
    if w.hits:
        print("出现过的 button 索引:", sorted(seen_b))
        print("出现过偏离的 axis 索引:", sorted(seen_a))
        print("\n前 25 条非中性帧:")
        for t, b, ax in w.hits[:25]:
            print("  t=%6.2fs  buttons=%s  axes=%s" % (t, b, ax))
    else:
        print("全程无非中性帧 → 按键/摇杆数据未到达 ROS")
    w.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
