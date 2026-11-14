# -*- coding: utf-8 -*-
"""上电前门禁检查：三路数据 + 电机状态 + 手柄扳机。

机器人上运行（instinct_venv 或系统 python3 + ROS2 环境）：
    source /opt/ros/foxy/setup.bash
    python3 gate_check.py
"""
from __future__ import annotations

import sys
import time

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu, JointState, Joy

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


class Gate(Node):
    def __init__(self):
        super().__init__("gate_check")
        self.js = 0
        self.imu = 0
        self.joy = 0
        self.pos = None
        self.names = None
        self.axes = None
        self.buttons = None

        self.create_subscription(JointState, "/joint_states", self._js, 10)
        self.create_subscription(Imu, "/imu", self._imu, 10)
        self.create_subscription(Joy, "/joy", self._joy, 10)

    def _js(self, m):
        self.js += 1
        self.pos = list(m.position)
        self.names = list(m.name)

    def _imu(self, m):
        self.imu += 1

    def _joy(self, m):
        self.joy += 1
        self.axes = list(m.axes)
        self.buttons = list(m.buttons)


def main() -> int:
    rclpy.init()
    n = Gate()
    t0 = time.time()
    while time.time() - t0 < 4.0:
        rclpy.spin_once(n, timeout_sec=0.1)

    ok = True
    print("=== 门禁检查 ===")
    print(f"  joint_states: {n.js:5d} 条/4s   {'OK' if n.js > 100 else '不足'}")
    print(f"  imu         : {n.imu:5d} 条/4s   {'OK' if n.imu > 50 else '不足'}")
    print(f"  joy         : {n.joy:5d} 条/4s   {'OK' if n.joy > 2 else '不足（手柄没开/接收器）'}")

    if n.pos:
        placeholder = all(abs(p + 1000) < 1e-3 for p in n.pos)
        print(f"  关节数      : {len(n.pos)}  占位值(-1000): {placeholder}")
        print(f"  前 6 角度   : {[round(x, 2) for x in n.pos[:6]]}")
        if placeholder:
            ok = False
            print("  ⚠ 全是 -1000 → 电机未连接（检查电机供电/midware 是否在电机上电后启动）")
    else:
        ok = False
        print("  ⚠ 没有 /joint_states")

    if n.axes:
        print(f"  手柄 axes   : {[round(x, 2) for x in n.axes]}")
        lt, rt = n.axes[2], n.axes[5]
        print(f"  LT={lt:+.2f}  RT={rt:+.2f}  → 扳机{'已松开 OK' if (lt > -0.1 and rt > -0.1) else '被压住！会触发急停'}")
        if not (lt > -0.1 and rt > -0.1):
            ok = False
        centered = all(abs(n.axes[i]) < 0.1 for i in (0, 1, 3))
        print(f"  摇杆居中    : {'是 OK' if centered else '否（启动前请回中）'}")
    else:
        ok = False

    print("\n结论:", "✅ 全部通过，可以启动冷启动" if ok else "❌ 有项目未通过，先处理")
    n.destroy_node()
    rclpy.shutdown()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
