# -*- coding: utf-8 -*-
"""部署第一层：TorchScript policy.pt -> actor.onnx 转换 + 数值一致性校验

输出: deploy_piplus_walk/exported/actor.onnx
校验: TorchScript vs ONNX 在多组输入下的输出最大误差, 通过线 1e-5
用法: python tools/export_actor_onnx.py
"""
from __future__ import annotations

import os

import numpy as np
import onnxruntime as ort
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "results", "checkpoints", "policy.pt")
OUT_DIR = os.path.join(ROOT, "deploy_piplus_walk", "exported")
OUT = os.path.join(OUT_DIR, "actor.onnx")

OBS_DIM = 345   # 69/帧 x 5 帧历史
ACT_DIM = 20
PASS_TOL = 1e-5


def realistic_obs(rng: np.random.Generator, n: int) -> np.ndarray:
    """按各观测段的真实工作范围合成观测（逐段量级，非全维满量程）。

    每帧 69 维 = [角速度×0.25(±3), 重力投影(±1), 速度命令(±1),
                  关节位置偏差(±1.5), 关节速度×0.05(±2), 上一动作(±2)] × 5 帧
    """
    frame = np.concatenate([
        rng.uniform(-3, 3, (n, 3)),
        rng.uniform(-1, 1, (n, 3)),
        rng.uniform(-1, 1, (n, 3)),
        rng.uniform(-1.5, 1.5, (n, 20)),
        rng.uniform(-2, 2, (n, 20)),
        rng.uniform(-2, 2, (n, 20)),
    ], axis=1).astype(np.float32)
    return np.concatenate([frame] * 5, axis=1)  # 帧优先堆叠, 与训练布局一致


def main() -> None:
    # ---- 加载 TorchScript ----
    policy = torch.jit.load(SRC, map_location="cpu")
    policy.eval()
    print(f"[load] {SRC}")

    # ---- 导出 ONNX ----
    os.makedirs(OUT_DIR, exist_ok=True)
    dummy = torch.zeros(1, OBS_DIM, dtype=torch.float32)
    with torch.no_grad():
        torch.onnx.export(
            policy, dummy, OUT,
            opset_version=17,
            input_names=["obs"], output_names=["action"],
            dynamic_axes={"obs": {0: "batch"}, "action": {0: "batch"}},
            dynamo=False,  # 传统 TorchScript 导出器（dynamo 啃不动 jit 模块的无签名 forward）
        )
    print(f"[export] {OUT} ({os.path.getsize(OUT)//1024} KB)")

    # ---- 数值一致性校验 ----
    sess = ort.InferenceSession(OUT, providers=["CPUExecutionProvider"])
    iname = sess.get_inputs()[0].name
    rng = np.random.default_rng(0)

    # mode: abs=绝对误差判据 | rel=相对误差判据(极端量级下 float32 点积顺序差异属预期)
    suites = [
        ("全零输入",           np.zeros((1, OBS_DIM), np.float32),                      "abs"),
        ("真实工作范围(逐段)",  realistic_obs(rng, 500),                                 "abs"),
        ("正态(0,1)",          rng.normal(0, 1, (400, OBS_DIM)).astype(np.float32),     "abs"),
        ("均匀(-3,3)",         rng.uniform(-3, 3, (300, OBS_DIM)).astype(np.float32),   "abs"),
        ("边界+100",           np.full((1, OBS_DIM), 100.0, np.float32),                "rel"),
        ("边界-100",           np.full((1, OBS_DIM), -100.0, np.float32),               "rel"),
        ("满量程(-100,100)",   rng.uniform(-100, 100, (300, OBS_DIM)).astype(np.float32), "rel"),
    ]

    worst_abs = 0.0
    all_pass = True
    print(f"\n{'测试组':<20}{'批次':>5}{'最大绝对误差':>12}{'最大相对误差':>12}{'输出幅值':>10}{'判定':>7}")
    print("-" * 70)
    for name, x, mode in suites:
        with torch.no_grad():
            ref = policy(torch.from_numpy(x)).numpy()
        out = sess.run(None, {iname: x})[0]
        assert ref.shape == out.shape == (x.shape[0], ACT_DIM), f"输出形状异常 {ref.shape} vs {out.shape}"
        abs_err = np.abs(ref - out).max()
        rel_err = (np.abs(ref - out) / np.maximum(np.abs(ref), 1e-8)).max()
        mag = np.abs(ref).max()
        if mode == "abs":
            ok = abs_err < PASS_TOL
        else:
            # 极端量级(工作包络外, 仅确认无结构性错误):
            #   1) 误差相对该组输出整体幅值 < 1e-5 (排除点积顺序噪声)
            #   2) 换算关节目标角影响 < 0.01° (×action_scale 0.25)
            ok = (abs_err / max(mag, 1.0)) < PASS_TOL and abs_err * 0.25 < np.deg2rad(0.01)
        all_pass &= ok
        if mode == "abs":
            worst_abs = max(worst_abs, abs_err)
        print(f"{name:<18}{x.shape[0]:>7}{abs_err:>12.3e}{rel_err:>12.3e}{mag:>10.1f}{'PASS' if ok else 'FAIL':>7}")

    # ---- 结论 ----
    print("-" * 70)
    if all_pass:
        print(f"[PASS] 工作范围绝对误差 <= {worst_abs:.3e} (<{PASS_TOL}); 极端量级仅点积顺序差异(相对误差达标)")
        print(f"[done] actor.onnx 可用于部署包")
    else:
        print(f"[FAIL] 存在判据超限 —— 不要上机!")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
