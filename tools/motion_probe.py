# -*- coding: utf-8 -*-
"""测量冷启动收敛程度：当前关节角 vs 默认姿态，以及 3 秒内的实际运动量。"""
from __future__ import annotations

import sys
import time

import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState

DEFAULT = {
    "l_hip_pitch_joint": -0.25, "l_hip_roll_joint": 0.0, "l_thigh_joint": 0.0,
    "l_calf_joint": 0.65, "l_ankle_pitch_joint": -0.4, "l_ankle_roll_joint": 0.0,
    "l_shoulder_pitch_joint": 0.0, "l_shoulder_roll_joint": 0.2,
    "l_upper_arm_joint": 0.0, "l_elbow_joint": -1.2,
    "r_hip_pitch_joint": -0.25, "r_hip_roll_joint": 0.0, "r_thigh_joint": 0.0,
    "r_calf_joint": 0.65, "r_ankle_pitch_joint": -0.4, "r_ankle_roll_joint": 0.0,
    "r_shoulder_pitch_joint": 0.0, "r_shoulder_roll_joint": -0.2,
    "r_upper_arm_joint": 0.0, "r_elbow_joint": -1.2,
}


class Probe(Node):
    def __init__(self):
        super().__init__("motion_probe")
        self.names = []
        self.pos = None
        self.create_subscription(JointState, "/joint_states", self._cb, 10)

    def _cb(self, m):
        self.names = list(m.name)
        self.pos = np.array(m.position, dtype=float)


def sample(n, dur):
    t0 = time.time()
    while time.time() - t0 < dur:
        rclpy.spin_once(n, timeout_sec=0.02)
    return n.pos.copy() if n.pos is not None else None


def main():
    rclpy.init()
    n = Probe()
    a = sample(n, 0.6)
    time.sleep(3.0)
    b = sample(n, 0.6)
    if a is None or b is None:
        print("无 /joint_states 数据")
        return 1
    names = n.names
    print(f"{'关节':24s}{'当前':>8s}{'3s前':>8s}{'3s内Δ':>8s}{'距默认':>9s}")
    total_d = 0.0
    max_dev = 0.0
    max_name = ""
    for i, nm in enumerate(names):
        cur, old = b[i], a[i]
        dev = abs(cur - DEFAULT[nm]) if nm in DEFAULT else float("nan")
        if nm in DEFAULT:
            total_d += abs(cur - old)
            if dev > max_dev:
                max_dev, max_name = dev, nm
        print(f"{nm:24s}{cur:+8.3f}{old:+8.3f}{abs(cur-old):8.3f}{dev:9.3f}")
    print(f"\n3 秒内总运动量 Σ|Δ| = {total_d:.3f} rad")
    print(f"距默认姿态最大偏差 = {max_dev:.3f} rad @ {max_name}")
    print("判读：总运动量 >0.1 → 电机在动；最大偏差 <0.05 → 冷启动已到位")
    n.destroy_node()
    rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
