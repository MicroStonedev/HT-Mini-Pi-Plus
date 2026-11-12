# -*- coding: utf-8 -*-
"""引导式关节映射核对：一个关节一个关节地测，3 秒内看"哪个关节动得最多"。

修正了上一版的时间基准 bug：不比较相邻消息（7ms 间隔差太小），
而是每个采样周期（0.15s）比较一次，并在 3 秒窗口内统计各关节变化范围。

用法（机器人上，instinct_venv + ROS2）：
    python guided_joint_check.py

流程：屏幕提示"请掰 X 关节" → 你掰 3 秒 → 脚本报告"检测到动的是 Y 关节"
      → 若 Y == X 判 PASS，否则判 MISMATCH（映射错位）
"""
from __future__ import annotations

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
SAMPLE_DT = 0.15      # 采样周期（秒）
WIN = 3.0             # 每个关节的测试窗口（秒）
MOVE_TH = 0.08        # 判定"动了"的最小角度变化（rad）


class Probe(Node):
    def __init__(self):
        super().__init__("guided_joint_check")
        self.names = []
        self.pos = None
        self.create_subscription(JointState, "/joint_states", self._cb, 50)

    def _cb(self, m):
        self.names = list(m.name)
        self.pos = np.asarray(m.position, dtype=np.float64)


def spin_for(node, dur):
    t0 = time.time()
    while time.time() - t0 < dur:
        rclpy.spin_once(node, timeout_sec=0.02)


def main() -> int:
    rclpy.init()
    n = Probe()
    print("[初始化] 等待 /joint_states ...", flush=True)
    t0 = time.time()
    while n.pos is None and time.time() - t0 < 10:
        rclpy.spin_once(n, timeout_sec=0.2)
    if n.pos is None:
        print("[错误] 无 /joint_states", flush=True); return 1

    name2idx = {nm: i for i, nm in enumerate(n.names)}
    idx = [name2idx.get(nm) for nm in SIM_JOINT_NAMES]

    print(f"\n共 {len(SIM_JOINT_NAMES)} 个关节，每个 {WIN:.0f} 秒。跟着提示掰即可。\n", flush=True)
    results = []
    for k, nm in enumerate(SIM_JOINT_NAMES):
        print(f"\n>>> [{k+1}/20] 请掰：{nm}   （3 秒内幅度 ≥0.1 rad，来回掰两下）", flush=True)
        # 采样
        lo = {i: np.inf for i in range(len(SIM_JOINT_NAMES))}
        hi = {i: -np.inf for i in range(len(SIM_JOINT_NAMES))}
        t_start = time.time()
        while time.time() - t_start < WIN:
            spin_for(n, SAMPLE_DT)
            if n.pos is None:
                continue
            for i in range(len(SIM_JOINT_NAMES)):
                r = idx[i]
                if r is not None and r < len(n.pos):
                    v = n.pos[r]
                    if v < lo[i]: lo[i] = v
                    if v > hi[i]: hi[i] = v
        rng = {i: (hi[i] - lo[i]) if np.isfinite(lo[i]) else 0.0 for i in lo}
        # 谁动得最多
        best_i = max(rng, key=lambda i: rng[i])
        best_r = rng[best_i]
        moved = best_r >= MOVE_TH
        ok = moved and best_i == k
        if not moved:
            verdict = "未检测到运动（幅度太小/没掰/该关节被锁住）"
        elif ok:
            verdict = f"PASS —— 动的是 {SIM_JOINT_NAMES[best_i]}，范围 {best_r:.2f} rad"
        else:
            verdict = (f"MISMATCH —— 你掰的是 {nm}，但读数变化最大的是 "
                       f"sim#{best_i} {SIM_JOINT_NAMES[best_i]}（{best_r:.2f} rad）")
        print(f"    {verdict}", flush=True)
        results.append((nm, moved, ok, best_i, best_r, lo[k] if np.isfinite(lo[k]) else None,
                        hi[k] if np.isfinite(hi[k]) else None))

    print("\n\n=========== 汇总 ===========", flush=True)
    n_pass = n_mis = n_none = 0
    for nm, moved, ok, bi, br, a, b in results:
        if not moved:
            tag = "❌ 未动"; n_none += 1
        elif ok:
            tag = "✅ PASS"; n_pass += 1
        else:
            tag = f"⚠️ 错位→{SIM_JOINT_NAMES[bi]}"; n_mis += 1
        rngs = f"[{a:+.2f},{b:+.2f}]" if a is not None else "-"
        print(f"  {nm:24s} {tag:28s} 读数范围 {rngs}", flush=True)
    print(f"\n  PASS {n_pass}/20 | 错位 {n_mis} | 未动 {n_none}", flush=True)
    if n_pass == 20:
        print("  ✅ 全部通过：映射与接线一致，可进入上电测试", flush=True)
    else:
        print("  ⚠️ 有异常项，请把上面结果发给开发者", flush=True)
    n.destroy_node(); rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
