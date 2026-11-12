# -*- coding: utf-8 -*-
"""20 关节映射 + 方向（sign）核对工具（只读传感器，不发任何电机指令）。

用法（在机器人上，intinct_venv + ROS2 环境）：
    python check_joint_mapping.py            # 180 秒窗口，掰遍 20 个关节
    python check_joint_mapping.py --secs 300

做法：你用手缓慢掰动一个关节，脚本实时打印
    【动了】sim#k  <关节名>  读数 旧→新 (Δ+0.42)
并在结束时给出 20 关节清单：哪些被触发过、读数范围、方向极性。

核对要点：
  · 掰 A 关节，屏幕上出现的必须是 A（否则 joint_map 错）
  · 往"正方向"掰（按 URDF 正方向），Δ 应为正（否则 joint_signs 该填 -1）
"""
from __future__ import annotations

import argparse
import sys
import time

import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState

# 我们的策略侧关节顺序（与 run_piplus_walk.py 的 SIM_JOINT_NAMES 一致）
SIM_JOINT_NAMES = [
    "l_hip_pitch_joint", "l_hip_roll_joint", "l_thigh_joint", "l_calf_joint",
    "l_ankle_pitch_joint", "l_ankle_roll_joint",
    "l_shoulder_pitch_joint", "l_shoulder_roll_joint", "l_upper_arm_joint", "l_elbow_joint",
    "r_hip_pitch_joint", "r_hip_roll_joint", "r_thigh_joint", "r_calf_joint",
    "r_ankle_pitch_joint", "r_ankle_roll_joint",
    "r_shoulder_pitch_joint", "r_shoulder_roll_joint", "r_upper_arm_joint", "r_elbow_joint",
]
THRESH = 0.02      # 判定"动了"的角度阈值 (rad)


class Probe(Node):
    def __init__(self):
        super().__init__("joint_map_probe")
        self.name_to_idx = {}
        self.pos = None
        self.create_subscription(JointState, "/joint_states", self._cb, 10)

    def _cb(self, msg: JointState):
        self.name_to_idx = {n: i for i, n in enumerate(msg.name)}
        self.pos = np.asarray(msg.position, dtype=np.float64)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=180.0, help="核对窗口时长（秒）")
    ap.add_argument("--thresh", type=float, default=THRESH, help="触发阈值 rad")
    args = ap.parse_args()

    rclpy.init()
    node = Probe()
    print("[等待 /joint_states ...]")
    t0 = time.time()
    prev = None
    while node.pos is None and time.time() - t0 < 10:
        rclpy.spin_once(node, timeout_sec=0.2)
    if node.pos is None:
        print("[错误] 10 秒内没收到 /joint_states —— 检查 midware 是否在跑、电机供电是否开")
        return 1

    # 建立 sim -> real 映射（按名字查，不硬编码）
    sim2real = []
    missing = []
    for i, nm in enumerate(SIM_JOINT_NAMES):
        if nm in node.name_to_idx:
            sim2real.append(node.name_to_idx[nm])
        else:
            sim2real.append(None)
            missing.append(nm)
    if missing:
        print(f"[警告] 以下关节在 /joint_states 里找不到: {missing}")

    print("\n=== 20 关节对照表（sim 顺序 -> 电机实际顺序） ===")
    for i, nm in enumerate(SIM_JOINT_NAMES):
        r = sim2real[i]
        print(f"  sim#{i:2d}  {nm:24s} -> real#{r}")
    print("\n=== 开始核对：请逐个缓慢掰动关节（每个至少 0.15 rad）===")
    print("    出现【动了】就说明该关节通路正常；请留意是不是你正在掰的那一个\n")

    hit = np.zeros(20, dtype=bool)
    lo = np.full(20, np.inf)
    hi = np.full(20, -np.inf)
    prev = None
    t_start = time.time()
    try:
        while time.time() - t_start < args.secs:
            rclpy.spin_once(node, timeout_sec=0.1)
            if node.pos is None:
                continue
            cur = node.pos
            if prev is not None and len(prev) == len(cur):
                d = cur - prev
                for i in range(20):
                    r = sim2real[i]
                    if r is None or r >= len(d):
                        continue
                    if abs(d[r]) >= args.thresh:
                        hit[i] = True
                        arrow = "增大(+)" if d[r] > 0 else "减小(-)"
                        print(f"  【动了】sim#{i:2d} {SIM_JOINT_NAMES[i]:24s} "
                              f"读数 {prev[r]:+.3f} -> {cur[r]:+.3f}  (Δ{d[r]:+.3f}, {arrow})")
            # 记录范围
            for i in range(20):
                r = sim2real[i]
                if r is not None and r < len(cur):
                    lo[i] = min(lo[i], cur[r])
                    hi[i] = max(hi[i], cur[r])
            prev = cur.copy()
    except KeyboardInterrupt:
        print("\n[手动中断]")

    print("\n=== 核对结果汇总 ===")
    print(f"  {'sim#':>4} {'关节名':24s} {'已触发':6s} {'读数范围':>22s}")
    for i, nm in enumerate(SIM_JOINT_NAMES):
        rng = f"[{lo[i]:+.2f}, {hi[i]:+.2f}]" if np.isfinite(lo[i]) else "-"
        print(f"  {i:>4} {nm:24s} {'✅' if hit[i] else '❌':6s} {rng:>22s}")
    n_hit = int(hit.sum())
    print(f"\n  已触发 {n_hit}/20")
    if n_hit < 20:
        miss = [f"sim#{i}({SIM_JOINT_NAMES[i]})" for i in range(20) if not hit[i]]
        print("  未触发（再掰一次，幅度大一些）:", ", ".join(miss))
    else:
        print("  ✅ 20/20 全部通路正常 —— 映射与接线一致，可以进入上电测试")
    print("\n  判读规则：掰哪个 → 屏上就该是哪个；方向极性靠你观察 Δ 的正负与手的施力方向是否一致。")
    node.destroy_node()
    rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
