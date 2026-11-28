# -*- coding: utf-8 -*-
"""逐关节「策略目标 vs 实际角度」探针。

同时订阅 /piplus_raw_actions（策略输出，sim 顺序 20 维）与 /joint_states，
把 action 反解成目标角 target = action*0.25 + default，与真实关节角对比。
输出每个腿关节的：目标范围、实际范围、平均跟踪误差。
"""
from __future__ import annotations
import argparse
import time

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import JointState
from std_msgs.msg import Float32MultiArray

SIM_NAMES = ["l_hip_pitch", "l_hip_roll", "l_thigh", "l_calf", "l_ankle_pitch", "l_ankle_roll",
             "l_shoulder_pitch", "l_shoulder_roll", "l_upper_arm", "l_elbow",
             "r_hip_pitch", "r_hip_roll", "r_thigh", "r_calf", "r_ankle_pitch", "r_ankle_roll",
             "r_shoulder_pitch", "r_shoulder_roll", "r_upper_arm", "r_elbow"]
DEFAULT = np.array([-0.25, 0.0, 0.0, 0.65, -0.4, 0.0, 0.0, 0.2, 0.0, -1.2,
                    -0.25, 0.0, 0.0, 0.65, -0.4, 0.0, 0.0, -0.2, 0.0, -1.2])
# sim index -> joint_states 索引
JOINT_MAP = [5, 4, 3, 2, 1, 0, 12, 13, 14, 15, 11, 10, 9, 8, 7, 6, 16, 17, 18, 19]


class P(Node):
    def __init__(self):
        super().__init__("leg_probe")
        self.acts, self.qs, self.ts = [], [], []
        self.create_subscription(Float32MultiArray, "/piplus_raw_actions", self._a, 50)
        self.create_subscription(JointState, "/joint_states", self._j, qos_profile_sensor_data)

    def _a(self, m):
        self.acts.append(np.array(m.data, dtype=float))

    def _j(self, m):
        pos = np.array(m.position, dtype=float)
        if len(pos) >= 20:
            self.qs.append(pos)
            self.ts.append(time.time())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=10.0)
    ap.add_argument("--wait-max", type=float, default=120.0)
    a = ap.parse_args()
    rclpy.init(); n = P()
    print("等待 /piplus_raw_actions（请按 R1 进策略）...", flush=True)
    tw = time.time()
    while not n.acts and time.time() - tw < a.wait_max:
        rclpy.spin_once(n, timeout_sec=0.02)
    if not n.acts:
        print("等待超时：没收到动作，是否没按 R1？")
        return
    # 清掉等待期间的关节缓存，只统计进入 WALK 之后
    n.qs.clear(); n.ts.clear(); n.acts.clear()
    print("检测到策略输出！记录 %.0fs（请现在推杆）..." % a.secs, flush=True)
    t0 = time.time()
    while time.time() - t0 < a.secs:
        rclpy.spin_once(n, timeout_sec=0.01)
    if len(n.acts) < 20 or len(n.qs) < 100:
        print(f"数据不足: 动作 {len(n.acts)} 帧, 关节 {len(n.qs)} 帧")
        return
    A = np.array(n.acts)
    Q = np.array(n.qs)
    TGT = A * 0.25 + DEFAULT                        # sim 顺序目标
    ACT = Q[:, JOINT_MAP]                           # 关节角映射到 sim 顺序
    m = min(len(TGT), len(ACT))
    TGT, ACT = TGT[:m], ACT[:m]
    print(f"\n动作 {len(A)} 帧 / 关节 {m} 帧，动作幅值 |a| 均值 {np.abs(A).mean():.3f}\n")
    print(f"{'关节':<16}{'目标范围':>14}{'实际范围':>14}{'平均|误差|':>11}{'最大|误差|':>11}")
    for i, nm in enumerate(SIM_NAMES[:6] + SIM_NAMES[10:16]):
        t, q = TGT[:, i], ACT[:, i]
        print(f"{nm:<16}{t.min():+.2f}~{t.max():+.2f}{q.min():+.2f}~{q.max():+.2f}"
              f"{np.abs(t-q).mean():>11.3f}{np.abs(t-q).max():>11.3f}")
    legs = list(range(6)) + list(range(10, 16))
    print(f"\n腿部：目标平均变化量 {np.abs(np.diff(TGT[:, legs], axis=0)).mean():.4f} rad/帧")
    print(f"      实际平均变化量 {np.abs(np.diff(ACT[:, legs], axis=0)).mean():.4f} rad/帧")
    print(f"      跟踪误差均值 {np.abs(TGT[:, legs]-ACT[:, legs]).mean():.4f} rad")
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
