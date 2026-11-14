# -*- coding: utf-8 -*-
"""读取 IMU，计算体系重力投影与倾角，判断机器人是否已竖直站立。

用法（机器人上）：
    source /opt/ros/foxy/setup.bash
    python3 upright_check.py            # 采样 3 秒取平均
"""
from __future__ import annotations

import sys
import time

import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu


class IMUProbe(Node):
    def __init__(self):
        super().__init__("upright_check")
        self.q = None
        self.n = 0
        self.create_subscription(Imu, "/imu", self._cb, 20)

    def _cb(self, m):
        self.q = (m.orientation.w, m.orientation.x, m.orientation.y, m.orientation.z)
        self.n += 1


def gravity_body(q_wxyz):
    q = np.array(q_wxyz, dtype=float)
    n = np.linalg.norm(q)
    if n < 1e-6:
        return None
    q = q / n
    w, v = q[0], q[1:]
    u = np.array([0.0, 0.0, -1.0])
    return u * (2 * w * w - 1) - np.cross(v, u) * w * 2 + v * np.dot(v, u) * 2


def main():
    rclpy.init()
    n = IMUProbe()
    t0 = time.time()
    gs = []
    while time.time() - t0 < 3.0:
        rclpy.spin_once(n, timeout_sec=0.05)
        if n.q is not None:
            g = gravity_body(n.q)
            if g is not None:
                gs.append(g)
    if not gs:
        print("没有 /imu 数据")
        return 1
    g = np.mean(gs, axis=0)
    tilt = np.degrees(np.arccos(np.clip(-g[2], -1, 1)))
    print(f"IMU 采样 {len(gs)} 帧")
    print(f"体系重力投影 = [{g[0]:+.3f}, {g[1]:+.3f}, {g[2]:+.3f}]")
    print(f"机体倾角（相对竖直）= {tilt:.1f}°")
    print()
    if tilt < 15:
        print("✅ 已基本竖直，可以按 R1 进策略")
    elif tilt < 40:
        print("⚠️ 倾斜较大，策略可能不稳；建议先扶正再按 R1")
    else:
        print("❌ 明显倾倒/躺地，不要按 R1 —— 先把机器人扶成站立")
    n.destroy_node()
    rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
