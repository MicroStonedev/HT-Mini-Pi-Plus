# -*- coding: utf-8 -*-
"""量化策略输出的"高频抖动"：记录每个关节动作序列，算标准差与一阶差分幅度。

目的：解释"冷启动安静、R1 后手臂抖"——检验策略输出是否含高频分量，
      以及手臂通道是否比腿部更"吵"。

用法：python tools/action_jitter.py [--policy ...] [--secs 6]
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mujoco_pi_plus_walk as mw  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.path.join(ROOT, "third_party", "Mini-Pi-Plus_AMP", "legged_lab",
                     "assets", "hightorque", "pi_plus", "pi_plus.xml")
POLICY = os.path.join(ROOT, "results", "checkpoints", "policy.pt")

NAMES = mw.SIM_JOINT_NAMES if hasattr(mw, "SIM_JOINT_NAMES") else None
NAMES = ["l_hip_pitch", "l_hip_roll", "l_thigh", "l_calf", "l_ankle_pitch", "l_ankle_roll",
         "l_shoulder_pitch", "l_shoulder_roll", "l_upper_arm", "l_elbow",
         "r_hip_pitch", "r_hip_roll", "r_thigh", "r_calf", "r_ankle_pitch", "r_ankle_roll",
         "r_shoulder_pitch", "r_shoulder_roll", "r_upper_arm", "r_elbow"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", default=POLICY)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--secs", type=float, default=6.0)
    a = ap.parse_args()

    runner = mw.WalkRunner(a.policy, a.model, mw.WalkParams())
    runner._reset()
    cmd = np.array([0.5, 0.0, 0.0], dtype=np.float32)
    acts = []
    t0 = 0.0
    while runner.data.time < a.secs:
        obs = runner._get_obs(cmd)
        with torch.no_grad():
            act = runner.policy(torch.tensor(obs, dtype=torch.float32).unsqueeze(0)).numpy()[0]
        runner.action[:] = act[: runner.p.num_action]
        acts.append(runner.action.copy())
        target = runner.action * runner.p.action_scale
        target_dof = target[mw.ISAAC_TO_MUJOCO_IDX] + mw.DEFAULT_DOF_POS
        for _ in range(runner.p.decimation):
            tau = (target_dof - runner.data.qpos[7:]) * mw.KPS - runner.data.qvel[6:] * mw.KDS
            runner.data.ctrl = tau
            mujoco_step(runner)
    A = np.array(acts)
    d = np.diff(A, axis=0)
    print(f"样本 {len(A)} 帧（50Hz，{a.secs}s），动作维度 {A.shape[1]}\n")
    print(f"{'关节':20s}{'std':>8s}{'mean|Δ|':>10s}{'max|Δ|':>9s}  判定")
    for i, nm in enumerate(NAMES):
        s = A[:, i].std()
        md = np.abs(d[:, i]).mean()
        mx = np.abs(d[:, i]).max()
        tag = "★高频" if md > 0.03 else ""
        print(f"{nm:20s}{s:8.3f}{md:10.4f}{mx:9.3f}  {tag}")
    arms = [6, 7, 8, 9, 16, 17, 18, 19]
    legs = [0, 1, 2, 3, 4, 5, 10, 11, 12, 13, 14, 15]
    print(f"\n手臂通道 mean|Δ| 平均 = {np.abs(d[:, arms]).mean():.4f}")
    print(f"腿部通道 mean|Δ| 平均 = {np.abs(d[:, legs]).mean():.4f}")
    print("判读：mean|Δ| 越大 = 每帧动作跳得越厉害（= 高频抖动源）")
    return 0


def mujoco_step(runner):
    import mujoco
    mujoco.mj_step(runner.model, runner.data)


if __name__ == "__main__":
    sys.exit(main())
