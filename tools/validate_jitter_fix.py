# -*- coding: utf-8 -*-
"""验证抖动修复手段（动作 EMA 滤波 / 手臂 Kd 提高）是否损失行走性能。

在 MuJoCo 里对比四种配置：
  1. baseline        原始策略
  2. smooth0.3       动作 EMA α=0.3
  3. armkd2          手臂 Kd ×2
  4. smooth+kd       两者叠加

每组测：行走速度、是否存活、动作抖动 mean|Δaction|、关节抖动 mean|Δqpos|（腿/臂分开）

用法：python tools/validate_jitter_fix.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mujoco_pi_plus_walk as mw  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICY = os.path.join(ROOT, "results", "checkpoints", "policy.pt")
MODEL = os.path.join(ROOT, "third_party", "Mini-Pi-Plus_AMP", "legged_lab",
                     "assets", "hightorque", "pi_plus", "pi_plus.xml")
ARMS = [6, 7, 8, 9, 16, 17, 18, 19]      # sim 顺序下的手臂索引
LEGS = [0, 1, 2, 3, 4, 5, 10, 11, 12, 13, 14, 15]
BASE_KD = [1.1, 1.1, 1.1, 1.1, 1.2, 1.2, 0.6, 0.6, 0.6, 0.6] * 2


class SmoothPolicy:
    """动作 EMA 平滑；channels 指定只平滑哪些通道（默认全部）。

    真机经验：腿不能平滑（延迟会破坏步态），只对手臂平滑。
    """

    def __init__(self, policy, alpha: float, channels=None):
        self.policy = policy
        self.alpha = alpha
        self.channels = list(range(20)) if channels is None else list(channels)
        self.prev = None

    def __call__(self, obs):
        raw = self.policy(obs).numpy()[0].astype(np.float32)
        if self.prev is None:
            self.prev = raw.copy()
        out = raw.copy()
        out[self.channels] = self.alpha * raw[self.channels] + (1 - self.alpha) * self.prev[self.channels]
        self.prev = out.copy()
        return torch.from_numpy(out[None, :])


def run(tag, alpha=1.0, arm_kd_scale=1.0, dur=12.0, channels=None):
    # 手臂 Kd 缩放（模块级 KDS 被 run() 引用）
    mw.KDS = [kd * (arm_kd_scale if i in ARMS else 1.0) for i, kd in enumerate(BASE_KD)]
    runner = mw.WalkRunner(POLICY, MODEL, mw.WalkParams())
    if alpha < 1.0:
        runner.policy = SmoothPolicy(runner.policy, alpha, channels)

    cmd = np.array([0.5, 0.0, 0.0], dtype=np.float32)
    runner._reset()
    acts, qs = [], []
    fall = None
    while runner.data.time < dur:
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
            import mujoco
            mujoco.mj_step(runner.model, runner.data)
        if runner.data.time % 0.02 < 1e-9:
            qs.append(runner.data.qpos[7:].copy())
        if fall is None and runner.data.qpos[2] < runner.p.fall_height:
            fall = runner.data.time

    A = np.array(acts)
    dA = np.abs(np.diff(A, axis=0))
    Q = np.array(qs)
    dQ = np.abs(np.diff(Q, axis=0)) if len(Q) > 2 else np.zeros((1, 20))
    # MuJoCo 顺序 -> sim 顺序重排，便于按腿/臂分组
    dQ_sim = dQ[:, mw.MUJOCO_TO_ISAAC_IDX]

    speed = float(runner.data.qpos[0] / max(runner.data.time, 1e-6))
    print(f"{tag:18s} 速度={speed:+.3f} m/s  存活={'是' if fall is None else '否(%.2fs)'%fall}  "
          f"Δaction: 臂={dA[:, ARMS].mean():.4f} 腿={dA[:, LEGS].mean():.4f}  "
          f"Δq(臂)={dQ_sim[:, ARMS].mean():.4f} Δq(腿)={dQ_sim[:, LEGS].mean():.4f}")
    return dict(tag=tag, speed=speed, survived=fall is None,
                dA_arm=dA[:, ARMS].mean(), dA_leg=dA[:, LEGS].mean(),
                dQ_arm=dQ_sim[:, ARMS].mean(), dQ_leg=dQ_sim[:, LEGS].mean())


def main():
    print("在 MuJoCo 中对比四种配置（12 秒、cmd=0.5 m/s）\n")
    rows = []
    rows.append(run("baseline"))
    rows.append(run("smooth all 0.3", alpha=0.3))
    rows.append(run("arm_kd x2", arm_kd_scale=2.0))
    rows.append(run("smooth ARM 0.3", alpha=0.3, channels=ARMS))
    rows.append(run("sARM0.3+kd2", alpha=0.3, arm_kd_scale=2.0, channels=ARMS))
    rows.append(run("smooth ARM 0.5", alpha=0.5, channels=ARMS))
    print("\n判读：")
    print(" · 速度不应显著下降（>0.42 可接受）、必须存活")
    print(" · Δq(臂) 越小 = 手臂抖动越小（这是真机上肉眼看到的量）")
    base = rows[0]
    print(f"\n{'配置':18s}{'速度变化':>10s}{'Δq(臂)变化':>12s}{'Δq(腿)变化':>12s}")
    for r in rows[1:]:
        print(f"{r['tag']:18s}{(r['speed']/base['speed']-1)*100:+9.1f}%"
              f"{(r['dQ_arm']/base['dQ_arm']-1)*100:+11.1f}%{(r['dQ_leg']/base['dQ_leg']-1)*100:+11.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
