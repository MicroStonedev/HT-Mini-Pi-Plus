# -*- coding: utf-8 -*-
"""执行器延迟消融：验证"真机抬不起腿"是否由控制延迟导致。

真机链路: 策略50Hz → ROS2 → midware → CAN → 电机PD 1kHz
cjh 的训练配置里 min_delay=0 / max_delay=3 (0~60ms) —— 说明真机确实有可达 3 步的延迟。
本脚本把 D 步前的动作施加到仿真，看策略何时崩溃。
"""
from __future__ import annotations
import os, sys
from collections import deque
import numpy as np
import torch
import mujoco

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mujoco_pi_plus_walk as mw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICY = os.path.join(ROOT, "results", "checkpoints", "policy.pt")
MODEL = os.path.join(ROOT, "third_party", "Mini-Pi-Plus_AMP", "legged_lab",
                     "assets", "hightorque", "pi_plus", "pi_plus.xml")


def run(delay_steps, dur=10.0, cmd=(0.4, 0.0, 0.0)):
    runner = mw.WalkRunner(POLICY, MODEL, mw.WalkParams())
    runner._reset()
    buf = deque([np.zeros(runner.p.num_action)] * max(delay_steps, 1), maxlen=max(delay_steps, 1))
    cmd_arr = np.asarray(cmd, dtype=np.float32)
    fall = None
    while runner.data.time < dur:
        obs = runner._get_obs(cmd_arr)
        with torch.no_grad():
            act = runner.policy(torch.tensor(obs, dtype=torch.float32).unsqueeze(0)).numpy()[0]
        a = act[: runner.p.num_action]
        if delay_steps == 0:
            applied = a
        else:
            buf.append(a)
            applied = buf[0]
        runner.action[:] = applied
        target = runner.action * runner.p.action_scale
        target_dof = target[mw.ISAAC_TO_MUJOCO_IDX] + mw.DEFAULT_DOF_POS
        for _ in range(runner.p.decimation):
            tau = (target_dof - runner.data.qpos[7:]) * mw.KPS - runner.data.qvel[6:] * mw.KDS
            runner.data.ctrl = np.clip(tau, -20, 20)
            mujoco.mj_step(runner.model, runner.data)
        if fall is None and runner.data.qpos[2] < runner.p.fall_height:
            fall = runner.data.time
            break
    dist = float(runner.data.qpos[0]); t = max(runner.data.time, 1e-6)
    return dict(d=delay_steps, ms=delay_steps * 20, speed=dist / t, fall=fall,
                survived=fall is None)


def main():
    print("执行器延迟消融（策略固定，cmd=0.4 m/s，10s）\n")
    print(f"{'延迟':>10s}{'速度(m/s)':>12s}{'存活':>8s}{'跌倒时刻':>12s}")
    for d in (0, 1, 2, 3, 4, 5):
        r = run(d)
        print(f"{r['ms']:>8d}ms{r['speed']:+12.3f}{'是' if r['survived'] else '否':>8s}"
              f"{(('%.2fs' % r['fall']) if r['fall'] else '-'):>12s}")


if __name__ == "__main__":
    main()
