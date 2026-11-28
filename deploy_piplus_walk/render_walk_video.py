# -*- coding: utf-8 -*-
"""在机器人主机上离屏渲染策略行走视频（不依赖 ROS，不发任何电机指令）。

用法（机器人上）:
    cd ~/deploy_piplus_walk
    MUJOCO_GL=egl python3 render_walk_video.py --duration 8 --cmd 0.3 0 0
    MUJOCO_GL=egl python3 render_walk_video.py --duration 8 --cmd 0.3 0 0 --push 40
    MUJOCO_GL=egl python3 render_walk_video.py --duration 8 --cmd 0.3 0 0 --label "cmd=0.3 m/s"

输出:
    ~/deploy_piplus_walk/walk_sim.mp4  (640x480, 25fps)

依赖: mujoco(EGL) / torch / opencv
"""
from __future__ import annotations

import argparse
import os
import sys
import time

os.environ.setdefault("MUJOCO_GL", "egl")

import cv2
import mujoco
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mujoco_pi_plus_walk as mw  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/home/nvidia/mujoco_assets/pi_plus/pi_plus.xml")
    ap.add_argument("--policy", default=os.path.join(HERE, "policy.pt"))
    ap.add_argument("--cmd", type=float, nargs=3, default=[0.3, 0.0, 0.0])
    ap.add_argument("--duration", type=float, default=8.0)
    ap.add_argument("--out", default=os.path.join(HERE, "walk_sim.mp4"))
    ap.add_argument("--width", type=int, default=640)
    ap.add_argument("--height", type=int, default=480)
    ap.add_argument("--fps", type=int, default=25)
    ap.add_argument("--label", default="")
    # 推力扰动（与 mujoco_pi_plus_walk.WalkParams 同义）
    ap.add_argument("--push", type=float, default=0.0, help="水平推力 N，0=关闭")
    ap.add_argument("--push-interval", type=float, default=3.0)
    ap.add_argument("--push-duration", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    r = mw.WalkRunner(a.policy, a.model)
    r._reset()
    start_xy = r.data.qpos[:2].copy()
    # 初始朝向（机体 +x 在世界系的方向），用于统计"前进"位移
    q = r.data.qpos[3:7]
    fwd_dir = np.array([1 - 2 * (q[2] ** 2 + q[3] ** 2),
                        2 * (q[0] * q[3] + q[1] * q[2])])
    p = r.p
    control_dt = p.decimation * p.dt
    n_steps = int(a.duration / control_dt)
    render_every = max(1, int(round((1.0 / a.fps) / control_dt)))
    rng = np.random.default_rng(a.seed)
    push_dir = rng.uniform(0, 2 * np.pi)

    renderer = mujoco.Renderer(r.model, a.height, a.width)
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_TRACKING
    cam.trackbodyid = r.base_body_id
    cam.distance = 1.5
    cam.azimuth = 135.0
    cam.elevation = -15.0

    vw = cv2.VideoWriter(a.out, cv2.VideoWriter_fourcc(*"mp4v"), a.fps, (a.width, a.height))
    if not vw.isOpened():
        print("[ERR] cv2.VideoWriter 打不开, 退出")
        return 2

    cmd = np.asarray(a.cmd, dtype=np.float32)
    zs = []
    print(f"[render] policy={os.path.basename(a.policy)} model={os.path.basename(a.model)} "
          f"cmd={cmd.tolist()} duration={a.duration}s push={a.push}N", flush=True)
    t0 = time.time()
    fall_t = None
    for k in range(n_steps):
        obs = r._get_obs(cmd)
        with torch.no_grad():
            act = r.policy(torch.tensor(obs, dtype=torch.float32).unsqueeze(0))
        r.action = np.clip(act.numpy()[0][:p.num_action], -p.clip_actions, p.clip_actions)
        target = r.action * p.action_scale
        target_dof = target[mw.ISAAC_TO_MUJOCO_IDX] + mw.DEFAULT_DOF_POS

        # 推力扰动：周期性水平推基座
        phase = r.data.time % a.push_interval
        if a.push > 0 and phase < a.push_duration:
            fx = a.push * np.cos(push_dir)
            fy = a.push * np.sin(push_dir)
        else:
            fx = fy = 0.0
        r.data.xfrc_applied[r.base_body_id, [0, 1]] = [fx, fy]

        for _ in range(p.decimation):
            tau = (target_dof - r.data.qpos[7:]) * mw.KPS - r.data.qvel[6:] * mw.KDS
            r.data.ctrl = tau
            mujoco.mj_step(r.model, r.data)

        z = float(r.data.qpos[2])
        zs.append(z)
        if fall_t is None and z < p.fall_height:
            fall_t = k * control_dt

        if k % render_every == 0:
            cam.lookat[:] = r.data.qpos[:3]
            renderer.update_scene(r.data, camera=cam)
            img = renderer.render()
            img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
            if a.label:
                cv2.putText(img, a.label, (10, 28), cv2.FONT_HERSHEY_SIMPLEX,
                            0.7, (0, 0, 0), 4, cv2.LINE_AA)
                cv2.putText(img, a.label, (10, 28), cv2.FONT_HERSHEY_SIMPLEX,
                            0.7, (255, 255, 255), 1, cv2.LINE_AA)
            vw.write(img)

    vw.release()
    renderer.close()

    fwd = float(np.dot(r.data.qpos[:2] - start_xy, fwd_dir))
    print(f"[render] 用时 {time.time()-t0:.1f}s | 帧数 {k//render_every + 1}")
    print(f"[render] 基高 mean={np.mean(zs):.3f} min={np.min(zs):.3f} m | "
          f"前进={fwd:.2f} m 平均速度={fwd/a.duration:.3f} m/s | "
          f"{'摔倒 @ %.2fs' % fall_t if fall_t is not None else '全程未摔'}")
    print(f"[render] 输出: {a.out} ({os.path.getsize(a.out)/1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
