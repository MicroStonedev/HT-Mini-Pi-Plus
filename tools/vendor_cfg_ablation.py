# -*- coding: utf-8 -*-
"""把他人部署的仿真参数换进我们的管线，只保留我们的 actor.onnx。

对比：
  A 基线          我们的 kp/kd + 我们的默认姿态
  B 厂商 kd       kp 不变, kd 换成 amp.yaml 现役值(1.9/1.3/2.3)
  C ROS1 增益     kp 换 110/210/6 (ROS1 pd.yaml), kd 1.1~1.4
  D cjh 增益      kp ~51, kd ~3.24
  E cjh 默认姿态  腿: hip -0.452, calf 0.741, ankle -0.369
  F 厂商默认姿态  臂: shoulder_pitch 1.57, shoulder_roll ∓1.37
"""
from __future__ import annotations
import os, sys
import numpy as np
import torch
import mujoco

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mujoco_pi_plus_walk as mw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICY = os.path.join(ROOT, "results", "checkpoints", "policy.pt")
MODEL = os.path.join(ROOT, "third_party", "Mini-Pi-Plus_AMP", "legged_lab",
                     "assets", "hightorque", "pi_plus", "pi_plus.xml")

BASE_KP = [80, 80, 80, 80, 60, 60, 30, 30, 30, 30] * 2
BASE_KD = [1.1, 1.1, 1.1, 1.1, 1.2, 1.2, 0.6, 0.6, 0.6, 0.6] * 2
BASE_DFLT = np.array([-0.25, 0.0, 0.0, 0.65, -0.4, 0.0, 0.0, 0.2, 0.0, -1.2,
                      -0.25, 0.0, 0.0, 0.65, -0.4, 0.0, 0.0, -0.2, 0.0, -1.2])

# sim 顺序: [l_hip_pitch, l_hip_roll, l_thigh, l_calf, l_ankle_pitch, l_ankle_roll, arm×4] ×2
VENDOR_KD = [1.9, 1.3, 1.3, 1.3, 2.3, 2.3, 1.1, 1.1, 1.1, 1.1] * 2
ROS1_KP = [110, 110, 110, 110, 210, 110, 6, 6, 6, 6] * 2
ROS1_KD = [1.1, 1.1, 1.1, 1.1, 1.1, 1.1, 0.6, 0.6, 0.6, 0.6] * 2
CJH_KP = [51, 51, 51, 51, 51, 51, 32.5, 32.5, 32.5, 32.5] * 2
CJH_KD = [3.24, 3.24, 3.24, 3.24, 3.24, 3.24, 2.07, 2.07, 2.07, 2.07] * 2

CJH_DFLT = np.array([-0.452, -0.01, 0.033, 0.741, -0.369, 0.0, -0.017, 0.105, 0.034, -0.468,
                     -0.452, 0.01, -0.033, 0.741, -0.369, 0.0, -0.017, -0.07, -0.034, -0.468])
VENDOR_DFLT = np.array([-0.25, 0.0, 0.0, 0.65, -0.40, 0.0, 1.57, -1.37, 0.0, -1.20,
                        -0.25, 0.0, 0.0, 0.65, -0.40, 0.0, 1.57, 1.37, 0.0, -1.20])


def run(tag, kp, kd, dflt, dur=8.0, cmd=(0.4, 0.0, 0.0)):
    mw.KPS = list(kp); mw.KDS = list(kd)
    runner = mw.WalkRunner(POLICY, MODEL, mw.WalkParams())
    orig = mw.DEFAULT_DOF_POS.copy()
    mw.DEFAULT_DOF_POS[:] = dflt
    try:
        runner._reset()
        cmd_arr = np.asarray(cmd, dtype=np.float32)
        fall = None
        while runner.data.time < dur:
            obs = runner._get_obs(cmd_arr)
            with torch.no_grad():
                act = runner.policy(torch.tensor(obs, dtype=torch.float32).unsqueeze(0)).numpy()[0]
            runner.action[:] = act[: runner.p.num_action]
            target = runner.action * runner.p.action_scale
            target_dof = target[mw.ISAAC_TO_MUJOCO_IDX] + mw.DEFAULT_DOF_POS
            for _ in range(runner.p.decimation):
                tau = (target_dof - runner.data.qpos[7:]) * mw.KPS - runner.data.qvel[6:] * mw.KDS
                tau = np.clip(tau, -20.0, 20.0)
                runner.data.ctrl = tau
                mujoco.mj_step(runner.model, runner.data)
            if fall is None and runner.data.qpos[2] < runner.p.fall_height:
                fall = runner.data.time
                break
        dist = float(runner.data.qpos[0]); t = max(runner.data.time, 1e-6)
        print(f"{tag:22s} 速度={dist/t:+.3f} m/s  存活={'是' if fall is None else '否(%.2fs)' % fall}"
              f"  前进={dist:+.2f} m")
        return fall is None
    finally:
        mw.DEFAULT_DOF_POS[:] = orig


def main():
    print("只换参数、不换策略（actor.onnx 不变），MuJoCo 8s / cmd=0.4 m/s\n")
    run("A 基线(我们)",      BASE_KP, BASE_KD, BASE_DFLT)
    run("B 厂商 kd",         BASE_KP, VENDOR_KD, BASE_DFLT)
    run("C ROS1 增益",       ROS1_KP, ROS1_KD, BASE_DFLT)
    run("D cjh 增益",        CJH_KP, CJH_KD, BASE_DFLT)
    run("E cjh 默认姿态",    BASE_KP, BASE_KD, CJH_DFLT)
    run("F 厂商默认姿态",    BASE_KP, BASE_KD, VENDOR_DFLT)
    run("G 厂商kd+默认姿态", BASE_KP, VENDOR_KD, VENDOR_DFLT)


if __name__ == "__main__":
    main()
