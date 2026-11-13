# -*- coding: utf-8 -*-
"""部署产物（actor.onnx）在 MuJoCo 里的运动仿真 + 视频录制。

用途：证明"要上真机的那个文件"能驱动行走，并产出可放进 PPT 的视频。
    python tools/sim2sim_onnx_demo.py                  # 10 秒，出视频
    python tools/sim2sim_onnx_demo.py --duration 20 --cmd 0.5 0 0
    python tools/sim2sim_onnx_demo.py --no-video       # 只看数据

输出：
    results/w3/deploy_sim2sim.mp4   行走视频（1280x720, 30fps）
    results/w3/deploy_sim2sim.json  遥测指标
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import mujoco
import numpy as np
import onnxruntime as ort
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mujoco_pi_plus_walk as mw  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ONNX = ROOT / "deploy_piplus_walk" / "exported" / "actor.onnx"
MODEL = ROOT / "third_party" / "Mini-Pi-Plus_AMP" / "legged_lab" / "assets" / "hightorque" / "pi_plus" / "pi_plus.xml"
OUT_DIR = ROOT / "results" / "w3"


class ONNXPolicy:
    """把 actor.onnx 包装成 WalkRunner 期望的 callable(tensor)->tensor。"""

    def __init__(self, path: Path):
        self.sess = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
        self.in_name = self.sess.get_inputs()[0].name

    def __call__(self, obs_tensor):
        obs = obs_tensor.detach().cpu().numpy().astype(np.float32)
        out = self.sess.run(None, {self.in_name: obs})[0]
        return torch.from_numpy(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--duration", type=float, default=10.0)
    ap.add_argument("--cmd", type=float, nargs=3, default=[0.5, 0.0, 0.0])
    ap.add_argument("--no-video", action="store_true")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--distance", type=float, default=1.9, help="相机距离(米)")
    ap.add_argument("--azimuth", type=float, default=130.0, help="相机方位角(度)")
    ap.add_argument("--elevation", type=float, default=-10.0, help="相机俯仰角(度)")
    ap.add_argument("--out", default="deploy_sim2sim.mp4", help="输出视频文件名")
    ap.add_argument("--model", default=str(MODEL), help="MuJoCo XML 路径")
    ap.add_argument("--policy", default=str(ONNX), help="actor.onnx 路径")
    ap.add_argument("--out-dir", default=str(OUT_DIR), help="输出目录")
    ap.add_argument("--placeholder", default=str(ROOT/"results"/"checkpoints"/"policy.pt"),
                    help="仅用于构造 WalkRunner 的 torch 占位策略")
    a = ap.parse_args()

    out_dir = Path(a.out_dir); onnx_path = Path(a.policy); model_path = Path(a.model)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[1/3] 加载部署产物: {onnx_path.name}")
    # WalkRunner 构造时会加载 torch 策略；先用等价 .pt 占位，随后替换为 ONNX
    runner = mw.WalkRunner(str(a.placeholder), str(model_path), mw.WalkParams())
    runner.policy = ONNXPolicy(onnx_path)          # 用 ONNX 替换 TorchScript
    print(f"      输入 {runner.policy.sess.get_inputs()[0].shape} -> "
          f"输出 {runner.policy.sess.get_outputs()[0].shape}")

    video_path = out_dir / a.out
    writer = None
    renderer = None
    cam = None
    if not a.no_video:
        print(f"[2/3] 初始化离屏渲染 {a.width}x{a.height}@{a.fps}fps")
        import cv2
        runner.model.vis.global_.offwidth = a.width
        runner.model.vis.global_.offheight = a.height
        renderer = mujoco.Renderer(runner.model, height=a.height, width=a.width)
        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        cam.distance, cam.azimuth, cam.elevation = a.distance, a.azimuth, a.elevation
        cam.lookat[:] = [0.0, 0.0, 0.35]
        writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"mp4v"), a.fps,
                                 (a.width, a.height))
        print(f"      写入 {video_path}")
    else:
        print("[2/3] 跳过录制")

    print(f"[3/3] 运行 {a.duration}s，命令 cmd={tuple(a.cmd)}")
    # 复用 WalkRunner 的物理与观测逻辑，但自己跑循环以便逐帧渲染
    runner._reset()
    cmd = np.asarray(a.cmd, dtype=np.float32)
    control_dt = runner.p.decimation * runner.p.dt
    next_frame = 0.0
    frames = 0
    tele = {"t": [], "z": [], "fwd": [], "speed": []}
    start_xy = runner.data.qpos[:2].copy()
    q = runner.data.qpos[3:7]
    fwd_dir = np.array([1 - 2 * (q[2] ** 2 + q[3] ** 2), 2 * (q[0] * q[3] + q[1] * q[2])])
    fell_at = None

    while runner.data.time < a.duration:
        obs = runner._get_obs(cmd)
        action = runner.policy(torch.tensor(obs, dtype=torch.float32).unsqueeze(0))
        runner.action[:] = action.numpy()[0, : runner.p.num_action]
        runner.action = np.clip(runner.action, -runner.p.clip_actions, runner.p.clip_actions)
        target = runner.action * runner.p.action_scale
        target_dof = target[mw.ISAAC_TO_MUJOCO_IDX] + mw.DEFAULT_DOF_POS

        for _ in range(runner.p.decimation):
            tau = (target_dof - runner.data.qpos[7:]) * mw.KPS - runner.data.qvel[6:] * mw.KDS
            runner.data.ctrl = tau
            mujoco.mj_step(runner.model, runner.data)

        z = float(runner.data.qpos[2])
        fwd = float(np.dot(runner.data.qpos[:2] - start_xy, fwd_dir))
        tele["t"].append(float(runner.data.time)); tele["z"].append(z)
        tele["fwd"].append(fwd); tele["speed"].append(fwd / max(runner.data.time, 1e-6))

        if runner.data.time >= next_frame and writer is not None:
            next_frame += 1.0 / a.fps
            if renderer is not None:
                # 相机跟随机体
                cam.lookat[:] = [float(runner.data.qpos[0]), float(runner.data.qpos[1]), 0.35]
                renderer.update_scene(runner.data, camera=cam)
                img = renderer.render()
                writer.write(cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
                frames += 1

        if fell_at is None and z < runner.p.fall_height:
            fell_at = float(runner.data.time)

    if writer is not None:
        writer.release()
    if renderer is not None:
        renderer.close()

    z_arr = np.array(tele["z"])
    result = {
        "policy": str(onnx_path),
        "duration_s": a.duration,
        "cmd": list(a.cmd),
        "survived": fell_at is None,
        "fall_time_s": fell_at,
        "forward_m": round(float(tele["fwd"][-1]), 3),
        "mean_speed_mps": round(float(tele["fwd"][-1] / max(tele["t"][-1], 1e-6)), 3),
        "base_height_mean_m": round(float(z_arr.mean()), 3),
        "base_height_min_m": round(float(z_arr.min()), 3),
        "video": str(video_path) if writer is not None else None,
        "video_frames": frames,
    }
    (out_dir / (Path(a.out).stem + ".json")).write_text(json.dumps(result, ensure_ascii=False, indent=2),
                                                 encoding="utf-8")
    print("\n=== 结果 ===")
    for k, v in result.items():
        print(f"  {k:20s} {v}")
    print(f"\n[done] {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
