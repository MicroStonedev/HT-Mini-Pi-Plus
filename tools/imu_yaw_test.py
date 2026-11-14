# -*- coding: utf-8 -*-
"""IMU 安装偏航角测定(纯侧倾法)。

原理: 抱着机器人做"左右侧倾"(像钟摆一样向左倒-回正-向右倒),
      旋转轴 = 机身前后方向(+x_b, 定义)。若 IMU 对齐, 角速度应
      集中在 ±x_yes 一条直线上; 偏航 ψ 则集中线转过 ψ。
      不依赖关节、不需要第二传感器、脚可以悬空。
"""
from __future__ import annotations
import argparse, math, time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu


class W(Node):
    def __init__(self):
        super().__init__("imu_yaw_test")
        self.t, self.w = [], []
        self.create_subscription(Imu, "/imu", self._cb, qos_profile_sensor_data)

    def _cb(self, m):
        a = m.angular_velocity
        self.t.append(time.time())
        self.w.append([a.x, a.y, a.z])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=12.0)
    a = ap.parse_args()
    rclpy.init(); n = W()
    print("请抱住机器人做【左右侧倾】%.0f 秒(向左倒→回正→向右倒, 脚可悬空)..." % a.secs, flush=True)
    t0 = time.time()
    while time.time() - t0 < a.secs:
        rclpy.spin_once(n, timeout_sec=0.02)
    Wv = np.array(n.w)
    if len(Wv) < 100:
        print("数据不足"); return
    m = np.linalg.norm(Wv[:, :2], axis=1) > 0.08     # 只取明显运动
    A = Wv[m]
    print("\n样本 %d, 有效 %d, ω_xy RMS=%.3f rad/s" % (len(Wv), len(A), np.sqrt((Wv[:, :2]**2).mean())))
    if len(A) < 50:
        print("晃动幅度太小, 请用力摇"); return
    # 轴角: θ 与 θ+180 等价 → 用双倍角平均
    th = np.arctan2(A[:, 1], A[:, 0])
    s2, c2 = np.sin(2 * th).mean(), np.cos(2 * th).mean()
    psi = 0.5 * math.degrees(math.atan2(s2, c2))
    if psi < 0:
        psi += 180                    # 统一到 [0,180)
    conc = np.hypot(s2, c2)           # 集中度 0~1
    zfrac = np.abs(A[:, 2]).mean() / (np.abs(A[:, :2]).mean() + 1e-9)
    print("侧倾轴在 IMU 平面上的方向 ψ = %.0f°  (集中度 %.2f, z 分量占比 %.2f)" % (psi, conc, zfrac))
    print("\n判读:")
    if conc < 0.3:
        print("  集中度太低(动作不纯), 建议重测")
    elif psi < 20 or psi > 160:
        print("  ψ≈0°/180° → IMU 前向与机身前向一致(对齐或前后颠倒, 结合 z 朝上可区分)")
    elif 70 < psi < 110:
        print("  ψ≈90° → IMU 绕竖直轴装歪了 90°!!(行走乱抖的根因)")
    else:
        print("  ψ=%.0f° → IMU 绕竖直轴装歪 %.0f°(非 90 的任意角)" % (psi, psi))
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
