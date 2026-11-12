# -*- coding: utf-8 -*-
"""Sim2Real 误差量化：四类误差在 MuJoCo 里逐项注入，测对行走性能的影响。

对应 Proposal「误差追踪表」的四项：
  A 驱动器：PD 增益误差（Kp/Kd 同比缩放）
  B 传感器：IMU 角速度噪声 / 重力投影噪声
  C 延迟  ：动作延迟 N 个控制步（50Hz → 1 步 = 20ms）
  D 建模  ：整机质量 ±10% / 质心偏移 ±3cm

用法（本机 CPU，无需 GPU/真机）：
    python tools/error_quant.py                      # 跑全部四组
    python tools/error_quant.py --groupA --groupC    # 只跑指定组
输出: results/w3/error_quant.csv + 终端表格
"""
from __future__ import annotations

import argparse
import csv
import os
import sys

import mujoco
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mujoco_pi_plus_walk as mw  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "results", "w3")
POLICY = os.path.join(ROOT, "results", "checkpoints", "policy.pt")
MODEL = os.path.join(ROOT, "third_party", "Mini-Pi-Plus_AMP", "legged_lab",
                     "assets", "hightorque", "pi_plus", "pi_plus.xml")

DUR = 15.0          # 每组评测时长（秒）
CMD = (0.5, 0.0, 0.0)


class DelayPolicy:
    """动作延迟包装：返回 n 步之前的动作。"""

    def __init__(self, policy, n: int, act_dim: int = 20):
        self.policy = policy
        self.n = n
        self.buf = [np.zeros(act_dim, dtype=np.float32) for _ in range(max(n, 1))]

    def __call__(self, obs_tensor):
        out = self.policy(obs_tensor).numpy()[0]
        if self.n <= 0:
            return torch.from_numpy(out[None, :])
        self.buf.append(out)
        delayed = self.buf.pop(0)
        return torch.from_numpy(delayed[None, :])


class NoisyRunner(mw.WalkRunner):
    """在观测的「当前帧」上注入噪声：角速度 3 维 + 重力投影 3 维。"""

    def __init__(self, *a, angvel_sigma=0.0, gravity_sigma=0.0, seed=0, **kw):
        super().__init__(*a, **kw)
        self.angvel_sigma = angvel_sigma
        self.gravity_sigma = gravity_sigma
        self.rng = np.random.default_rng(seed)

    def _get_obs(self, cmd):
        obs = super()._get_obs(cmd)
        if self.angvel_sigma > 0 or self.gravity_sigma > 0:
            n = self.p.num_obs_per_step
            cur = obs[-n:].copy()
            if self.angvel_sigma > 0:
                cur[0:3] += self.rng.normal(0, self.angvel_sigma, 3)
            if self.gravity_sigma > 0:
                cur[3:6] += self.rng.normal(0, self.gravity_sigma, 3)
            obs = obs.copy()
            obs[-n:] = cur
        return obs


def apply_mass_com(model, data, base_id: int, mass_pct: float, com_shift: np.ndarray):
    """质量缩放（全部 body 同比）+ 基座质心偏移。

    注意：改 body_mass / body_ipos 后必须调用 mj_setConst 重算
    body_subtreemass / 惯性等派生量，否则动力学仍用编译时缓存（扰动会失效）。
    """
    if mass_pct == 0.0 and not np.any(com_shift):
        return
    if mass_pct != 0.0:
        # 质量与转动惯量必须同比缩放，否则"质量变大但惯量不变"不是真实扰动
        model.body_mass[:] = model.body_mass * (1.0 + mass_pct)
        model.body_inertia[:] = model.body_inertia * (1.0 + mass_pct)
    if np.any(com_shift):
        model.body_ipos[base_id] = model.body_ipos[base_id] + com_shift
    mujoco.mj_setConst(model, data)


def run_one(tag: str, *, kp_scale=1.0, kd_scale=1.0, angvel_sigma=0.0,
            gravity_sigma=0.0, delay=0, mass_pct=0.0, com_shift=(0, 0, 0),
            seed=0, policy_path=POLICY):
    # PD 增益：修改模块级 KPS/KDS（run() 里直接引用全局）
    base_kp = [80, 80, 80, 80, 60, 60, 30, 30, 30, 30] * 2
    base_kd = [1.1, 1.1, 1.1, 1.1, 1.2, 1.2, 0.6, 0.6, 0.6, 0.6] * 2
    mw.KPS = [k * kp_scale for k in base_kp]
    mw.KDS = [k * kd_scale for k in base_kd]

    runner = NoisyRunner(policy_path, MODEL, mw.WalkParams(),
                         angvel_sigma=angvel_sigma, gravity_sigma=gravity_sigma, seed=seed)
    apply_mass_com(runner.model, runner.data, runner.base_body_id, mass_pct, np.array(com_shift, float))
    if delay > 0:
        runner.policy = DelayPolicy(runner.policy, delay)

    res = runner.run(DUR, CMD, verbose=False)
    row = dict(tag=tag, kp_scale=kp_scale, kd_scale=kd_scale,
               angvel_sigma=angvel_sigma, gravity_sigma=gravity_sigma, delay=delay,
               mass_pct=mass_pct, com_x=com_shift[0], com_z=com_shift[2],
               survived=int(res.survived), fall_time=res.fall_time_s,
               speed=res.mean_forward_vel, fwd=res.forward_displacement,
               z_mean=res.base_height_mean, z_min=res.base_height_min)
    print(f"  {tag:34s} 存活={'是' if res.survived else '否':2s} "
          f"倒下={res.fall_time_s:5.2f}s 速度={res.mean_forward_vel:+.3f} m/s "
          f"前进={res.forward_displacement:+.3f} m 平均高度={res.base_height_mean:.3f}")
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--groupA", action="store_true", help="PD 增益误差")
    ap.add_argument("--groupB", action="store_true", help="IMU 噪声")
    ap.add_argument("--groupC", action="store_true", help="动作延迟")
    ap.add_argument("--groupD", action="store_true", help="质量/质心")
    ap.add_argument("--sanity", action="store_true", help="极端值自检（证明扰动确实生效）")
    a = ap.parse_args()
    all_groups = not any([a.groupA, a.groupB, a.groupC, a.groupD, a.sanity])

    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []
    t0 = os.times().elapsed

    # 基线永远先跑（汇总以它为参照）
    print("\n[基线] 无扰动")
    base_row = run_one("基线")
    rows.append(base_row)

    if a.sanity:
        print("\n[S] 极端值自检（这些若不劣化，说明扰动没生效）")
        rows.append(run_one("SANITY Kp/Kd ×0.2", kp_scale=0.2, kd_scale=0.2))
        rows.append(run_one("SANITY 质量 ×2.0", mass_pct=1.0))
        rows.append(run_one("SANITY 延迟 10 步 (200ms)", delay=10))
        rows.append(run_one("SANITY 角速度噪声 σ=0.5", angvel_sigma=0.5))
        csv_path = os.path.join(OUT_DIR, "error_quant_sanity.csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)
        print(f"\n[done] {csv_path}")
        print("\n=== 自检汇总（相对基线）===")
        for r in rows:
            rel = (r["speed"] / base_row["speed"] * 100) if base_row["speed"] else float("nan")
            print(f"  {r['tag']:30s} 存活={'是' if r['survived'] else '否':2s} "
                  f"速度={r['speed']:+.3f} ({rel:4.0f}%)")
        return 0

    print("\n[A] 驱动器误差：PD 增益同比缩放（Kp/Kd 一起）")
    if all_groups or a.groupA:
        for s, name in [(1.2, "Kp/Kd ×1.2"), (0.8, "Kp/Kd ×0.8"), (0.5, "Kp/Kd ×0.5")]:
            rows.append(run_one(name, kp_scale=s, kd_scale=s))

    print("\n[B] 传感器误差：IMU 角速度噪声（rad/s, 1σ）")
    if all_groups or a.groupB:
        for sg, name in [(0.01, "角速度噪声 σ=0.01"), (0.05, "角速度噪声 σ=0.05"),
                         (0.10, "角速度噪声 σ=0.10")]:
            rows.append(run_one(name, angvel_sigma=sg))

    print("\n[C] 延迟误差：动作延迟 N 个控制步（1 步 = 20 ms）")
    if all_groups or a.groupC:
        for d, name in [(1, "延迟 1 步 (20ms)"), (2, "延迟 2 步 (40ms)"),
                        (5, "延迟 5 步 (100ms)")]:
            rows.append(run_one(name, delay=d))

    print("\n[D] 建模误差：质量 / 质心")
    if all_groups or a.groupD:
        rows.append(run_one("质量 +10%", mass_pct=0.10))
        rows.append(run_one("质量 −10%", mass_pct=-0.10))
        rows.append(run_one("质心 +3cm 前移", com_shift=(0.03, 0, 0)))
        rows.append(run_one("质心 +3cm 上移", com_shift=(0, 0, 0.03)))

    csv_path = os.path.join(OUT_DIR, "error_quant.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\n[done] {csv_path}  ({len(rows)} 组, 耗时 {os.times().elapsed - t0:.0f}s)")

    # 汇总表
    base = base_row
    print("\n=== 汇总（相对基线）===")
    print(f"{'条件':34s}{'存活':6s}{'速度(m/s)':>12s}{'相对基线':>10s}")
    for r in rows:
        rel = (r["speed"] / base["speed"] * 100) if base and base["speed"] else float("nan")
        print(f"{r['tag']:34s}{'是' if r['survived'] else '否':6s}"
              f"{r['speed']:12.3f}{rel:9.0f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
