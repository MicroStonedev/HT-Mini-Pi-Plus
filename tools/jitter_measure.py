# -*- coding: utf-8 -*-
"""量化真机站立抖动：采集 /joint_states，算每关节标准差与逐帧跳变。

用法（机器人上）：
    source /opt/ros/foxy/setup.bash
    python3 jitter_measure.py --secs 3
"""
from __future__ import annotations

import argparse
import sys
import time

import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState

ARMS = {"l_shoulder_pitch_joint", "l_shoulder_roll_joint", "l_upper_arm_joint", "l_elbow_joint",
        "r_shoulder_pitch_joint", "r_shoulder_roll_joint", "r_upper_arm_joint", "r_elbow_joint"}


class Probe(Node):
    def __init__(self):
        super().__init__("jitter_measure")
        self.names = []
        self.rows = []
        self.t = []
        self.create_subscription(JointState, "/joint_states", self._cb, 50)

    def _cb(self, m):
        if not self.names:
            self.names = list(m.name)
        self.rows.append(list(m.position))
        self.t.append(time.time())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=3.0)
    a = ap.parse_args()

    rclpy.init()
    n = Probe()
    print(f"采集 {a.secs}s ...", flush=True)
    t0 = time.time()
    while time.time() - t0 < a.secs:
        rclpy.spin_once(n, timeout_sec=0.01)
    if len(n.rows) < 20:
        print("数据太少:", len(n.rows))
        return 1

    X = np.array(n.rows)
    dt = np.diff(n.t)
    rate = 1.0 / np.median(dt)
    d = np.diff(X, axis=0)

    print(f"采样 {len(X)} 帧, 约 {rate:.0f} Hz\n")
    print(f"{'关节':26s}{'std(rad)':>10s}{'mean|Δ|':>10s}{'峰峰值':>9s}  归属")
    idx = []
    for i, nm in enumerate(n.names):
        s = X[:, i].std()
        md = np.abs(d[:, i]).mean()
        pp = X[:, i].max() - X[:, i].min()
        owner = "手臂" if nm in ARMS else ("腿" if "ankle" in nm or "hip" in nm or "thigh" in nm or "calf" in nm else "头")
        idx.append((nm, s, md, pp, owner))
    for nm, s, md, pp, owner in sorted(idx, key=lambda r: -r[2]):
        print(f"{nm:26s}{s:10.5f}{md:10.5f}{pp:9.4f}  {owner}")

    arms = [r for r in idx if r[4] == "手臂"]
    legs = [r for r in idx if r[4] == "腿"]
    print(f"\n手臂 mean|Δ| 平均 : {np.mean([r[2] for r in arms]):.5f} rad/帧")
    print(f"腿部 mean|Δ| 平均 : {np.mean([r[2] for r in legs]):.5f} rad/帧")
    print(f"手臂 std 平均     : {np.mean([r[1] for r in arms]):.5f}")
    print(f"腿部 std 平均     : {np.mean([r[1] for r in legs]):.5f}")
    print("\n判读：mean|Δ| 大 = 每帧跳变明显（高频抖动）；std 大 = 整体摆动幅度大")
    n.destroy_node()
    rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
