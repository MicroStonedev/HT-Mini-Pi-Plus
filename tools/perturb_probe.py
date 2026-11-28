# -*- coding: utf-8 -*-
"""扰动 / 延迟 采集探针（机器人上运行，只读话题，不干预控制）。

采集：
  /imu                 → roll, pitch
  /piplus_cmd          → 速度指令 (vx, vy, wz)
  /piplus_raw_actions  → 策略原始动作范数
  /joint_states        → 左髋 pitch / 左踝 pitch 的位置与速度

用法：
  采集（默认 30 s）:
      python3 perturb_probe.py --secs 30 --out /tmp/perturb.csv
  分析:
      python3 perturb_probe.py --analyze /tmp/perturb.csv --mode push
      python3 perturb_probe.py --analyze /tmp/perturb.csv --mode latency
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
import time

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu, JointState
from std_msgs.msg import Float32MultiArray

J_HIP = "l_hip_pitch_joint"
J_ANKLE = "l_ankle_pitch_joint"


class Probe(Node):
    def __init__(self, out_path: str):
        super().__init__("perturb_probe")
        self.f = open(out_path, "w", newline="")
        self.w = csv.writer(self.f)
        self.w.writerow(["t", "roll", "pitch", "cmd_vx", "cmd_wz", "act_norm",
                         "hip_q", "hip_dq", "ankle_q", "ankle_dq"])
        self.t0 = time.time()
        self.roll = 0.0
        self.pitch = 0.0
        self.cmd = [0.0, 0.0, 0.0]
        self.act_norm = 0.0
        self.jq = {J_HIP: 0.0, J_ANKLE: 0.0}
        self.jdq = {J_HIP: 0.0, J_ANKLE: 0.0}

        self.create_subscription(Imu, "/imu", self._imu, qos_profile_sensor_data)
        self.create_subscription(Float32MultiArray, "/piplus_cmd", self._cmd, 50)
        self.create_subscription(Float32MultiArray, "/piplus_raw_actions", self._act, 50)
        self.create_subscription(JointState, "/joint_states", self._js, 50)
        self.create_timer(0.02, self._tick)   # 50 Hz 落盘

    def _imu(self, m):
        q = m.orientation
        w, x, y, z = q.w, q.x, q.y, q.z
        self.roll = math.degrees(math.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y)))
        self.pitch = math.degrees(math.asin(max(-1.0, min(1.0, 2 * (w * y - z * x)))))

    def _cmd(self, m):
        if len(m.data) >= 3:
            self.cmd = list(m.data[:3])

    def _act(self, m):
        a = np.asarray(m.data, dtype=float)
        self.act_norm = float(np.linalg.norm(a)) if a.size else 0.0

    def _js(self, m):
        d = {n: i for i, n in enumerate(m.name)}
        for jn in (J_HIP, J_ANKLE):
            if jn in d:
                i = d[jn]
                self.jq[jn] = m.position[i]
                self.jdq[jn] = m.velocity[i] if i < len(m.velocity) else 0.0

    def _tick(self):
        self.w.writerow([time.time() - self.t0, self.roll, self.pitch,
                         self.cmd[0], self.cmd[2], self.act_norm,
                         self.jq[J_HIP], self.jdq[J_HIP], self.jq[J_ANKLE], self.jdq[J_ANKLE]])

    def close(self):
        self.f.close()


def load(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            try:
                rows.append({k: float(v) for k, v in r.items()})
            except ValueError:
                continue
    return rows


def analyze_push(rows):
    t = np.array([r["t"] for r in rows])
    tilt = np.maximum(np.abs([r["roll"] for r in rows]), np.abs([r["pitch"] for r in rows]))
    base = np.median(tilt[: max(10, len(tilt) // 10)])
    peak = tilt.max()
    i_peak = int(np.argmax(tilt))
    thr = base + 1.5
    # 峰值之后第一次回到阈值内
    rec = None
    for i in range(i_peak, len(tilt)):
        if tilt[i] <= thr:
            rec = t[i] - t[i_peak]
            break
    print("基线倾角 %.2f°  峰值 %.2f°  峰值时刻 %.2fs" % (base, peak, t[i_peak]))
    print("恢复时间（峰值→回到基线+1.5°）: %s" % ("%.2f s" % rec if rec is not None else "未恢复/超时"))
    print("结论: %s" % ("已恢复" if rec is not None and rec < 3.0 else "需要关注"))


def analyze_latency(rows):
    # 用 cmd_vx 的阶跃与踝关节速度做互相关
    t = np.array([r["t"] for r in rows])
    cmd = np.array([r["cmd_vx"] for r in rows])
    dq = np.array([r["ankle_dq"] for r in rows])
    fs = 1.0 / np.median(np.diff(t))
    # 找 cmd 的上升沿
    dcmd = np.diff(cmd)
    edges = np.where(dcmd > 0.1)[0]
    # 每个上升沿后 0~0.5s 内 dq 的首次显著变化
    lags = []
    for e in edges:
        seg = dq[e: e + int(0.5 * fs)]
        if len(seg) < 5:
            continue
        sigma = np.std(seg[: max(5, len(seg) // 10)]) + 1e-6
        idx = np.where(np.abs(seg) > 3 * sigma)[0]
        if len(idx):
            lags.append(idx[0] / fs)
    if not lags:
        print("未检测到有效阶跃或响应，检查是否推了摇杆")
        return
    lags = np.array(lags)
    print("检测到 %d 次阶跃" % len(lags))
    print("延迟: 平均 %.3f s  中位 %.3f s  范围 %.3f~%.3f s"
          % (lags.mean(), np.median(lags), lags.min(), lags.max()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=30.0)
    ap.add_argument("--out", default="/tmp/perturb.csv")
    ap.add_argument("--analyze", default=None)
    ap.add_argument("--mode", choices=["push", "latency"], default="push")
    a = ap.parse_args()

    if a.analyze:
        rows = load(a.analyze)
        if not rows:
            print("文件为空或格式不对")
            return 1
        print("样本 %d，时长 %.1fs" % (len(rows), rows[-1]["t"]))
        if a.mode == "push":
            analyze_push(rows)
        else:
            analyze_latency(rows)
        return 0

    rclpy.init()
    n = Probe(a.out)
    print("采集中 %.0fs → %s（现在做动作）..." % (a.secs, a.out), flush=True)
    t0 = time.time()
    while time.time() - t0 < a.secs:
        rclpy.spin_once(n, timeout_sec=0.02)
    n.close()
    n.destroy_node()
    rclpy.shutdown()
    print("完成，用 --analyze %s --mode push|latency 分析" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
