# -*- coding: utf-8 -*-
"""抖动根因诊断：同时采集 /raw_actions（策略输出）与 /joint_states（实际关节），
对比两者的抖动强度与相关性，自动判断根因是"策略指令噪声"还是"机械/PD 谐振"。

判据：
  · 动作很吵 + 关节也吵 + 二者高度相关  → 策略指令噪声（修策略侧：EMA 平滑）
  · 动作平稳 + 关节却吵                → PD/机械谐振（修控制侧：提 Kd）
  · 两者都安静                        → 无抖动（该状态下正常）

用法（机器人上，运行器已在跑时执行）：
    source /opt/ros/foxy/setup.bash
    python3 jitter_diagnose.py --secs 3
"""
from __future__ import annotations

import argparse
import sys
import time

import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import Float32MultiArray

ARM_NAMES = {"l_shoulder_pitch_joint", "l_shoulder_roll_joint", "l_upper_arm_joint", "l_elbow_joint",
             "r_shoulder_pitch_joint", "r_shoulder_roll_joint", "r_upper_arm_joint", "r_elbow_joint"}
# sim 顺序下手臂索引（策略输出 20 维用）
ARM_SIM_IDX = [6, 7, 8, 9, 16, 17, 18, 19]


class Probe(Node):
    def __init__(self, topic="/piplus_raw_actions"):
        super().__init__("jitter_diagnose")
        self.a_t, self.a_v = [], []      # 动作
        self.j_t, self.j_v, self.j_n = [], [], []
        self.create_subscription(Float32MultiArray, topic, self._act, 50)
        self.create_subscription(JointState, "/joint_states", self._js, 50)

    def _act(self, m):
        self.a_t.append(time.time())
        self.a_v.append(list(m.data))

    def _js(self, m):
        self.j_t.append(time.time())
        self.j_v.append(list(m.position))
        if not self.j_n:
            self.j_n = list(m.name)


def stats(x):
    x = np.asarray(x, dtype=float)
    d = np.diff(x, axis=0)
    return x.std(axis=0), np.abs(d).mean(axis=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=3.0)
    ap.add_argument("--topic", default="/piplus_raw_actions",
                    help="策略原始动作话题(不能用 /raw_actions: 框架已占用且发零值)")
    ap.add_argument("--delay", type=float, default=0.0,
                    help="检测到策略输出后再等 N 秒才开始采样(留时间推摇杆开始行走)")
    ap.add_argument("--auto", action="store_true",
                    help="等到 /raw_actions 出现(即按 R1 进策略)后自动开始计时, 无需人工对时")
    ap.add_argument("--wait-max", type=float, default=120.0,
                    help="--auto 模式下最多等待多少秒")
    a = ap.parse_args()

    rclpy.init()
    n = Probe(a.topic)
    if a.auto:
        print(f"等待 {a.topic}（请按 R1 进入行走策略）...", flush=True)
        tw = time.time()
        while not n.a_v and time.time() - tw < a.wait_max:
            rclpy.spin_once(n, timeout_sec=0.02)
        if not n.a_v:
            print(f"等待超时：未收到 {a.topic}（是否没按 R1 / 运行器没跑？）")
            return 1
        # 清空等待期间累积的帧, 只统计触发之后的数据
        n.a_v.clear(); n.a_t.clear(); n.j_v.clear(); n.j_t.clear()
        if a.delay > 0:
            print("检测到策略输出，等待 %.1fs 后开始采集（请现在推摇杆）..." % a.delay, flush=True)
            td = time.time()
            while time.time() - td < a.delay:
                rclpy.spin_once(n, timeout_sec=0.01)
            n.a_v.clear(); n.a_t.clear(); n.j_v.clear(); n.j_t.clear()
        print("开始采集 %.0fs ..." % a.secs, flush=True)
    t0 = time.time()
    while time.time() - t0 < a.secs:
        rclpy.spin_once(n, timeout_sec=0.01)

    if len(n.a_v) < 10 or len(n.j_v) < 10:
        print(f"数据不足：动作 {len(n.a_v)} 帧、关节 {len(n.j_v)} 帧")
        print("（动作话题 /raw_actions 需要运行器在跑；关节需要 midware）")
        return 1

    A = np.array(n.a_v)
    J = np.array(n.j_v)
    names = n.j_n
    a_std, a_d = stats(A)
    j_std, j_d = stats(J[:, : len(A[0])] if J.shape[1] >= len(A[0]) else J)

    # 关节名 -> 索引
    name2i = {nm: i for i, nm in enumerate(names)}
    arm_j = [name2i[nm] for nm in ARM_NAMES if nm in name2i]
    leg_j = [i for i, nm in enumerate(names)
             if ("ankle" in nm or "hip" in nm or "thigh" in nm or "calf" in nm)]

    print(f"采样：动作 {len(A)} 帧 / 关节 {len(J)} 帧，{a.secs:.0f}s\n")
    print(f"{'量':28s}{'手臂':>12s}{'腿':>12s}")
    print(f"{'动作 mean|Δ| (raw)':28s}{a_d[ARM_SIM_IDX].mean():12.4f}{a_d[[0,1,2,3,4,5,10,11,12,13,14,15]].mean():12.4f}")
    print(f"{'关节 mean|Δ| (rad/帧)':28s}{j_d[arm_j].mean():12.5f}{j_d[leg_j].mean():12.5f}")
    print(f"{'关节 std (rad)':28s}{j_std[arm_j].mean():12.5f}{j_std[leg_j].mean():12.5f}")

    # 逐关节最吵的
    print("\n关节抖动排名（mean|Δ|，前 6）：")
    order = np.argsort(-j_d)
    for i in order[:6]:
        print(f"  {names[i]:26s}{j_d[i]:.5f} rad/帧")

    # 相关性：动作通道 -> 对应关节
    print("\n动作与关节的相关性（手臂通道）：")
    corrs = []
    for sim_i, nm_j in zip(ARM_SIM_IDX, ["l_shoulder_pitch_joint", "l_shoulder_roll_joint",
                                         "l_upper_arm_joint", "l_elbow_joint",
                                         "r_shoulder_pitch_joint", "r_shoulder_roll_joint",
                                         "r_upper_arm_joint", "r_elbow_joint"]):
        if nm_j not in name2i or sim_i >= A.shape[1]:
            continue
        ja = A[:, sim_i] - A[:, sim_i].mean()
        jj = J[:, name2i[nm_j]] - J[:, name2i[nm_j]].mean()
        # 取等长部分
        m = min(len(ja), len(jj))
        c = np.corrcoef(ja[:m], jj[:m])[0, 1] if m > 5 else float("nan")
        corrs.append(c)
        print(f"  {nm_j:26s} corr={c:+.3f}")

    a_arm = a_d[ARM_SIM_IDX].mean()
    j_arm = j_d[arm_j].mean()
    print("\n=== 判定 ===")
    if j_arm < 2e-4:
        print("手臂几乎不动（<0.0002 rad/帧）→ 当前状态下无抖动")
    elif a_arm > 0.02 and np.nanmean(corrs) > 0.3:
        print("手臂抖动明显、且与动作高度相关 → 【策略指令噪声】")
        print("  修复：--action-smooth 0.3（仅手臂 EMA）+ 可选 --arm-kd-scale 2.0")
    elif a_arm <= 0.02 and j_arm > 2e-4:
        print("动作平稳但关节抖 → 【PD/机械谐振】")
        print("  修复：--arm-kd-scale 2.0（提阻尼）；若无效查机械松动")
    else:
        print("抖动存在但相关性弱 → 混合原因，建议同时上两个参数")
    n.destroy_node()
    rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
