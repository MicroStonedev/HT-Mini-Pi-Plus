# -*- coding: utf-8 -*-
"""把电机切到"阻尼模式"（可手动移动），然后监听关节角做映射/方向核对。

原理：电机 idle 时是"保持位置"（硬，人掰不动）。官方 ReleaseControl 支持
      DAMPING_MODE=1（小 kp/kd，可手动移动），切过去后关节可手推、编码器仍上报。

用法（机器人上，instict_venv + ROS2）：
    python free_joints_and_check.py --secs 300

安全：切阻尼后机器人会因自重缓慢下沉（坐着时会略微塌下来），请先扶稳/垫好。
"""
from __future__ import annotations

import argparse
import sys
import time

import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState

try:
    from hightorque_msgs.srv import RequestControl, ReleaseControl
except Exception as e:  # pragma: no cover
    print("[错误] 无法导入 hightorque_msgs 服务:", e)
    sys.exit(2)

SIM_JOINT_NAMES = [
    "l_hip_pitch_joint", "l_hip_roll_joint", "l_thigh_joint", "l_calf_joint",
    "l_ankle_pitch_joint", "l_ankle_roll_joint",
    "l_shoulder_pitch_joint", "l_shoulder_roll_joint", "l_upper_arm_joint", "l_elbow_joint",
    "r_hip_pitch_joint", "r_hip_roll_joint", "r_thigh_joint", "r_calf_joint",
    "r_ankle_pitch_joint", "r_ankle_roll_joint",
    "r_shoulder_pitch_joint", "r_shoulder_roll_joint", "r_upper_arm_joint", "r_elbow_joint",
]
NODE = "joint_free_probe"


class Probe(Node):
    def __init__(self):
        super().__init__(NODE)
        self.name_to_idx = {}
        self.pos = None
        self.create_subscription(JointState, "/joint_states", self._cb, 10)
        self.req_cli = self.create_client(RequestControl, "/request_control")
        self.rel_cli = self.create_client(ReleaseControl, "/release_control")

    def _cb(self, msg):
        self.name_to_idx = {n: i for i, n in enumerate(msg.name)}
        self.pos = np.asarray(msg.position, dtype=np.float64)

    def call(self, cli, req, timeout=8.0):
        fut = cli.call_async(req)
        t0 = time.time()
        while not fut.done() and time.time() - t0 < timeout:
            rclpy.spin_once(self, timeout_sec=0.1)
        return fut.result() if fut.done() else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=300.0)
    ap.add_argument("--thresh", type=float, default=0.02)
    ap.add_argument("--motors", type=int, default=20, help="申请控制的电机数（0..N-1）")
    args = ap.parse_args()

    rclpy.init()
    n = Probe()
    print("[1/3] 等待 /joint_states ...")
    t0 = time.time()
    while n.pos is None and time.time() - t0 < 10:
        rclpy.spin_once(n, timeout_sec=0.2)
    if n.pos is None:
        print("[错误] 无 /joint_states"); return 1

    if not n.req_cli.wait_for_service(timeout_sec=8.0):
        print("[错误] /request_control 服务不可用（midware 没跑？）"); return 1
    if not n.rel_cli.wait_for_service(timeout_sec=8.0):
        print("[错误] /release_control 服务不可用"); return 1

    print("[2/3] 申请控制 → 立即释放为 DAMPING_MODE（可手动移动）...")
    req = RequestControl.Request()
    req.node_name = NODE
    req.motor_ids = list(range(args.motors))
    req.control_mode = RequestControl.Request.POSITION_MODE
    req.default_behavior = RequestControl.Request.DAMPING_MODE
    req.timeout_ms = 5000
    req.default_kp = [0.0] * args.motors
    req.default_kd = [0.0] * args.motors
    res = n.call(n.req_cli, req)
    if res is None or not res.success:
        print(f"[错误] 申请失败: {getattr(res, 'message', 'timeout')}"); return 1
    uuid = res.uuid
    print(f"      控制会话: {uuid}")

    rel = ReleaseControl.Request()
    rel.node_name = NODE
    rel.uuid = uuid
    rel.release_mode = ReleaseControl.Request.DAMPING_MODE
    r2 = n.call(n.rel_cli, rel)
    print(f"      释放结果: {'成功，关节现在可手动移动' if (r2 and r2.success) else getattr(r2, 'message', 'timeout')}")

    # 建立映射
    sim2real = [n.name_to_idx.get(nm) for nm in SIM_JOINT_NAMES]
    print("\n=== 20 关节对照（sim -> real）===")
    for i, nm in enumerate(SIM_JOINT_NAMES):
        print(f"  sim#{i:2d} {nm:24s} -> real#{sim2real[i]}")

    print("\n[3/3] 开始监听：请缓慢掰动关节（每个 ≥0.15 rad）")
    print("      出现【动了】= 该通道通路正常；请确认是不是你正在掰的那个\n")

    hit = np.zeros(20, bool)
    lo = np.full(20, np.inf); hi = np.full(20, -np.inf)
    prev = None
    t_start = time.time()
    try:
        while time.time() - t_start < args.secs:
            rclpy.spin_once(n, timeout_sec=0.1)
            if n.pos is None:
                continue
            cur = n.pos
            if prev is not None and len(prev) == len(cur):
                d = cur - prev
                for i in range(20):
                    r = sim2real[i]
                    if r is None or r >= len(d):
                        continue
                    if abs(d[r]) >= args.thresh:
                        hit[i] = True
                        print(f"  【动了】sim#{i:2d} {SIM_JOINT_NAMES[i]:24s} "
                              f"{prev[r]:+.3f} -> {cur[r]:+.3f} (Δ{d[r]:+.3f}, "
                              f"{'增大' if d[r] > 0 else '减小'})", flush=True)
            for i in range(20):
                r = sim2real[i]
                if r is not None and r < len(cur):
                    lo[i] = min(lo[i], cur[r]); hi[i] = max(hi[i], cur[r])
            prev = cur.copy()
    except KeyboardInterrupt:
        print("\n[中断]")

    print("\n=== 结果 ===")
    for i, nm in enumerate(SIM_JOINT_NAMES):
        rng = f"[{lo[i]:+.2f},{hi[i]:+.2f}]" if np.isfinite(lo[i]) else "-"
        print(f"  sim#{i:2d} {nm:24s} {'已触发' if hit[i] else '未触发':6s} 范围 {rng}")
    print(f"\n  已触发 {int(hit.sum())}/20")
    n.destroy_node(); rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
