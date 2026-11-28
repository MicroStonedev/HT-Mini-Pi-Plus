# -*- coding: utf-8 -*-
"""本地渲染「与真机同动作序列」的 MuJoCo 仿真视频（竖屏 9:16）。

八段与真机演示一一对应，**每段独立 reset**：
策略在长时间静止后会卡在“站立吸引子”里出不来（实测空闲 2 s 后前进
7 s 只位移 3 cm，而直接从零起跑能走 1.08 m），所以按段重启最稳，
这也和真机“每段单独录一条”的做法一致。

指令（按实测跟踪率标定，让画面动作幅度与真机可比）：
    静坐/启动/站立    cmd = 0
    缓慢前进          vx = +0.20 m/s   （实测 77%）
    缓慢后退          vx = -0.15 m/s   （实测 58%）
    转向              wz = +0.60 rad/s  （4 s ≈ 90°；0.4 只转 14.5°，跟不起来）
    左右移动          vy = +0.20 m/s   （实测 56%）
    背后推力扰动      cmd = 0 + 25 N 背后脉冲（机身 x 轴，0.6–0.9 s，实测俯仰约 12.5°）

注：MuJoCo 侧策略从站姿起跑，没有真机那样的蹲坐/起立过程，前 9 秒
    实际是「站立保持」，合成画面里会明确标注。

产物：results/videos/demo_1118/仿真_同指令序列.mp4
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).parent))

import mujoco
import imageio.v2 as imageio

from mujoco_pi_plus_walk import (WalkRunner, DEFAULT_MODEL, DEFAULT_DOF_POS,
                                 ISAAC_TO_MUJOCO_IDX, KPS, KDS)

OUT = Path("results/videos/demo_1118")
W, H, FPS = 720, 1280, 30

# (动作名, 时长s, cmd, 推力N, 推力窗口)
# 每段都重置：这个策略一旦切换指令就会冻结（实测连续推进时，
# 后退/横移/扰动位移全部为 0），只能按段重启。
# "重新入场"的观感用段间淡入淡出黑场来化解。
# 前 9 秒（静坐/启动/站立）在仿真里都是 cmd=0，合并成一段连续镜头不切画面，
# 合成画面里的三段标签按时间照常切换。
SEGMENTS = [
    ("站立保持",   9, (0.0, 0.0, 0.0),   0.0, None),
    ("缓慢前进",   7, (0.20, 0.0, 0.0),  0.0, None),
    ("缓慢后退",   9, (-0.15, 0.0, 0.0), 0.0, None),
    ("转向",       4, (0.0, 0.0, 0.60),  0.0, None),
    ("左右移动",   8, (0.0, 0.20, 0.0),  0.0, None),
    ("背后推力扰动", 4, (0.0, 0.0, 0.0), 25.0, (0.6, 0.9)),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", default="results/checkpoints/policy.pt")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--out", default=str(OUT / "仿真_同指令序列.mp4"))
    a = ap.parse_args()

    runner = WalkRunner(a.policy, a.model)
    p = runner.p
    runner.model.vis.global_.offwidth = W
    runner.model.vis.global_.offheight = H
    renderer = mujoco.Renderer(runner.model, H, W)
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.distance = 1.85
    cam.azimuth = 118.0
    cam.elevation = -7.0
    # 跟随相机带滞后（低通），机器人会在画面里前后漂移，位移可见
    look = np.array([0.0, 0.0, 0.32])
    cam.lookat[:] = look
    LAG = 0.05
    base_id = runner.base_body_id

    frames = []
    # 无淡入淡出：段间硬切，靠位置连续性消除"入场感"
    print(f"总时长 {sum(s[1] for s in SEGMENTS)} s  {W}x{H} @{FPS}fps")
    for name, dur, cmd, push, win in SEGMENTS:
        # 重置关节/速度，但保留世界位置与朝向 —— 避免每段都瞬移回原点
        if frames:
            keep_xy = runner.data.qpos[:2].copy()
            keep_quat = runner.data.qpos[3:7].copy()
        else:
            keep_xy = keep_quat = None
        runner._reset()
        if keep_xy is not None:
            runner.data.qpos[:2] = keep_xy
            runner.data.qpos[3:7] = keep_quat
            mujoco.mj_forward(runner.model, runner.data)
        look[:] = [runner.data.qpos[0], runner.data.qpos[1],
                   float(runner.data.qpos[2]) + 0.18]
        t, nxt = 0.0, 0.0
        seg_frames = 0
        while runner.data.time < dur:
            t = runner.data.time
            obs = runner._get_obs(np.asarray(cmd, dtype=np.float32))
            with torch.no_grad():
                act = runner.policy(torch.tensor(obs, dtype=torch.float32).unsqueeze(0))
            runner.action[:] = np.clip(act.numpy()[0, :p.num_action],
                                       -p.clip_actions, p.clip_actions)
            target = runner.action * p.action_scale
            target_dof = target[ISAAC_TO_MUJOCO_IDX] + DEFAULT_DOF_POS

            # 背后推：沿「机身」x 轴（与真机演示一致）。
            # 必须用机身坐标系 —— 转向段之后机身已转向，世界 x 就不再是"从背后推"。
            if push > 0 and win and (win[0] <= t < win[1]):
                R = np.zeros(9)
                mujoco.mju_quat2Mat(R, runner.data.qpos[3:7])
                x_body = R.reshape(3, 3)[:, 0]
                runner.data.xfrc_applied[base_id, [0, 1]] = [
                    push * x_body[0], push * x_body[1]]
            else:
                runner.data.xfrc_applied[base_id, [0, 1]] = [0.0, 0.0]
            for _ in range(p.decimation):
                tau = (target_dof - runner.data.qpos[7:]) * KPS \
                    - runner.data.qvel[6:] * KDS
                runner.data.ctrl = tau
                mujoco.mj_step(runner.model, runner.data)

            t = runner.data.time
            while nxt <= t:
                target = np.array([runner.data.qpos[0], runner.data.qpos[1],
                                   float(runner.data.qpos[2]) + 0.18])
                look += (target - look) * LAG
                cam.lookat[:] = look
                renderer.update_scene(runner.data, cam)
                frames.append(renderer.render())
                nxt += 1.0 / FPS
                seg_frames += 1

            if runner.data.qpos[2] < p.fall_height:
                print(f"  [warn] {name} 在 {t:.2f}s 跌倒")
                break

        need = int(dur * FPS)
        while seg_frames < need:
            frames.append(frames[-1])
            seg_frames += 1
        print(f"  {name:<6} {dur}s  {seg_frames} 帧  "
              f"位移 x={runner.data.qpos[0]:+.2f} y={runner.data.qpos[1]:+.2f}")

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    imageio.mimsave(str(out), frames, fps=FPS, codec="libx264",
                    quality=8, pixelformat="yuv420p")
    print(f"完成：{out}  {len(frames)} 帧")


if __name__ == "__main__":
    main()
