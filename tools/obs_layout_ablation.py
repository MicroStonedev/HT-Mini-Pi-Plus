# -*- coding: utf-8 -*-
"""观测布局消融：验证我们的 345 维布局是否唯一正确。

对比四种布局，看哪种能让策略在 MuJoCo 里走起来：
  A. frame-major, 最新帧在末尾（我们当前实现）
  B. frame-major, 最新帧在开头
  C. term-major, 最新帧在末尾（每项5个历史值连续）
  D. term-major, 最新帧在开头
若只有 A 能走 → 我们的布局正确；若 B/C/D 也能走 → 布局不是瓶颈；
若某个非 A 明显更好 → 我们的代码错了。
"""
from __future__ import annotations
import os, sys
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mujoco_pi_plus_walk as mw
import mujoco

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICY = os.path.join(ROOT, "results", "checkpoints", "policy.pt")
MODEL = os.path.join(ROOT, "third_party", "Mini-Pi-Plus_AMP", "legged_lab",
                     "assets", "hightorque", "pi_plus", "pi_plus.xml")
N, H = 69, 5


def reassemble(hist_frames, mode):
    """hist_frames: 列表，[-1] 为最新帧（每帧 69 维）。返回 345 维。"""
    frames = list(hist_frames)                      # 旧 -> 新
    if mode == "frame_last":
        return np.concatenate(frames)
    if mode == "frame_first":
        return np.concatenate(frames[::-1])
    if mode == "term_last":
        return np.concatenate(frames, axis=0).reshape(H, N).T.reshape(-1)
    if mode == "term_first":
        return np.concatenate(frames[::-1], axis=0).reshape(H, N).T.reshape(-1)
    raise ValueError(mode)


def run(mode, dur=10.0, cmd=(0.4, 0.0, 0.0)):
    runner = mw.WalkRunner(POLICY, MODEL, mw.WalkParams())
    runner._reset()
    frames = [np.zeros(N, dtype=np.float32) for _ in range(H)]
    cmd_arr = np.asarray(cmd, dtype=np.float32)
    fall = None
    qs = []
    while runner.data.time < dur:
        dof_pos, dof_vel = runner.data.qpos[7:], runner.data.qvel[6:]
        f = np.zeros(N, dtype=np.float32)
        f[0:3] = runner.data.sensor("angular-velocity").data
        f[3:6] = mw.quat_apply_inverse(
            runner.data.sensor("orientation").data[[1, 2, 3, 0]], np.array([0, 0, -1]))
        f[6:9] = cmd_arr
        f[9:29] = (dof_pos - mw.DEFAULT_DOF_POS)[mw.MUJOCO_TO_ISAAC_IDX]
        f[29:49] = dof_vel[mw.MUJOCO_TO_ISAAC_IDX]
        f[49:69] = np.clip(runner.action, -runner.p.clip_actions, runner.p.clip_actions)
        frames.pop(0); frames.append(f)
        obs = np.clip(reassemble(frames, mode), -runner.p.clip_observations,
                      runner.p.clip_observations).astype(np.float32)
        with torch.no_grad():
            act = runner.policy(torch.tensor(obs).unsqueeze(0)).numpy()[0, :runner.p.num_action]
        runner.action[:] = np.clip(act, -runner.p.clip_actions, runner.p.clip_actions)
        target = runner.action * runner.p.action_scale
        target_dof = target[mw.ISAAC_TO_MUJOCO_IDX] + mw.DEFAULT_DOF_POS
        for _ in range(runner.p.decimation):
            tau = (target_dof - runner.data.qpos[7:]) * mw.KPS - runner.data.qvel[6:] * mw.KDS
            runner.data.ctrl = tau
            mujoco.mj_step(runner.model, runner.data)
        qs.append(runner.data.qpos[2])
        if fall is None and runner.data.qpos[2] < runner.p.fall_height:
            fall = runner.data.time
        if fall is not None:
            break
    dist = float(runner.data.qpos[0])
    t = max(runner.data.time, 1e-6)
    return dict(mode=mode, speed=dist / t, survived=fall is None, fall=fall,
                min_z=float(np.min(qs)) if qs else float("nan"))


def main():
    print("MuJoCo 观测布局消融（cmd=0.4 m/s, 10s）\n")
    print(f"{'布局':14s}{'速度(m/s)':>12s}{'存活':>8s}{'跌倒时刻':>10s}{'最低高度':>10s}")
    for mode in ["frame_last", "frame_first", "term_last", "term_first"]:
        r = run(mode)
        tag = " ← 当前实现" if mode == "frame_last" else ""
        print(f"{mode:14s}{r['speed']:12.3f}{'是' if r['survived'] else '否':>8s}"
              f"{(('%.2f' % r['fall']) if r['fall'] else '-'):>10s}{r['min_z']:10.3f}{tag}")


if __name__ == "__main__":
    main()
