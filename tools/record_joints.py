# -*- coding: utf-8 -*-
"""连续记录 /joint_states 到 CSV（用于事后分析关节映射/活动）。

用法（机器人上，instinct_venv + ROS2）：
    python record_joints.py --secs 600 --out /home/nvidia/joints_log.csv

输出 CSV 列：t, <20 个 sim 顺序关节角>
采样率 10Hz（足够捕捉手掰动作，文件很小）。
"""
from __future__ import annotations

import argparse
import sys
import time

import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState

SIM_JOINT_NAMES = [
    "l_hip_pitch_joint", "l_hip_roll_joint", "l_thigh_joint", "l_calf_joint",
    "l_ankle_pitch_joint", "l_ankle_roll_joint",
    "l_shoulder_pitch_joint", "l_shoulder_roll_joint", "l_upper_arm_joint", "l_elbow_joint",
    "r_hip_pitch_joint", "r_hip_roll_joint", "r_thigh_joint", "r_calf_joint",
    "r_ankle_pitch_joint", "r_ankle_roll_joint",
    "r_shoulder_pitch_joint", "r_shoulder_roll_joint", "r_upper_arm_joint", "r_elbow_joint",
]


class Rec(Node):
    def __init__(self):
        super().__init__("joint_recorder")
        self.names = []
        self.pos = None
        self.create_subscription(JointState, "/joint_states", self._cb, 50)

    def _cb(self, m):
        self.names = list(m.name)
        self.pos = np.asarray(m.position, dtype=np.float64)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=600.0)
    ap.add_argument("--out", default="/home/nvidia/joints_log.csv")
    ap.add_argument("--hz", type=float, default=10.0)
    a = ap.parse_args()

    rclpy.init()
    n = Rec()
    t0 = time.time()
    while n.pos is None and time.time() - t0 < 10:
        rclpy.spin_once(n, timeout_sec=0.2)
    if n.pos is None:
        print("[错误] 无 /joint_states", flush=True); return 1

    name2idx = {nm: i for i, nm in enumerate(n.names)}
    idx = [name2idx.get(nm) for nm in SIM_JOINT_NAMES]
    missing = [nm for nm, i in zip(SIM_JOINT_NAMES, idx) if i is None]
    if missing:
        print("[警告] /joint_states 缺少:", missing, flush=True)

    with open(a.out, "w", encoding="utf-8") as f:
        f.write("t," + ",".join(SIM_JOINT_NAMES) + "\n")
        f.flush()
        t_start = time.time()
        period = 1.0 / a.hz
        nxt = t_start
        cnt = 0
        print(f"[记录中] {a.out}  采样 {a.hz}Hz, 时长 {a.secs}s", flush=True)
        while time.time() - t_start < a.secs:
            rclpy.spin_once(n, timeout_sec=0.02)
            now = time.time()
            if now >= nxt and n.pos is not None:
                nxt += period
                vals = []
                for i in idx:
                    vals.append(f"{n.pos[i]:.6f}" if (i is not None and i < len(n.pos)) else "nan")
                f.write(f"{now - t_start:.3f}," + ",".join(vals) + "\n")
                cnt += 1
                if cnt % 100 == 0:
                    f.flush()
        f.flush()
    print(f"[完成] 写入 {cnt} 行 -> {a.out}", flush=True)
    n.destroy_node(); rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
