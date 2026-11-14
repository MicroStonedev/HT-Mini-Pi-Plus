# -*- coding: utf-8 -*-
"""IMU 角速度轴向校验。

原理: 体系重力投影 g=R^T·[0,0,-1] 满足 dg/dt = g × ω, 故 ω ≈ -(g × dg/dt)。
用 IMU 四元数算出 g 并数值微分, 反推 ω, 与 IMU 直接上报的 angular_velocity 比对。
若符号反了或轴向被交换, 相关系数会出现明显的负值/错位。

用法: 机器人被扶着缓慢左右/前后摇摆时运行。
"""
from __future__ import annotations
import time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu


def g_of(q):
    q = np.asarray(q, dtype=float)
    q /= np.linalg.norm(q)
    w, qv = q[0], q[1:]
    u = np.array([0.0, 0.0, -1.0])
    return u * (2 * w * w - 1) - np.cross(qv, u) * w * 2 + qv * np.dot(qv, u) * 2


class C(Node):
    def __init__(self):
        super().__init__("imu_check")
        self.t, self.w, self.q = [], [], []
        self.create_subscription(Imu, "/imu", self._cb, qos_profile_sensor_data)

    def _cb(self, m):
        self.t.append(time.time())
        o = m.orientation
        self.q.append([o.w, o.x, o.y, o.z])
        a = m.angular_velocity
        self.w.append([a.x, a.y, a.z])


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=10.0)
    a = ap.parse_args()
    rclpy.init(); n = C()
    t0 = time.time()
    print("采样中(%.0fs)... 请扶着机器人缓慢左右/前后摇摆" % a.secs, flush=True)
    while time.time() - t0 < a.secs:
        rclpy.spin_once(n, timeout_sec=0.02)
    T = np.array(n.t); Q = np.array(n.q); W = np.array(n.w)
    if len(T) < 50:
        print("数据不足", len(T)); return
    G = np.array([g_of(q) for q in Q])
    dt = np.diff(T)[:, None]
    dG = np.diff(G, axis=0) / np.maximum(dt, 1e-6)
    Wm = (W[:-1] + W[1:]) / 2
    # ω ≈ -(g × dg/dt), 取中间帧的 g
    Gm = (G[:-1] + G[1:]) / 2
    West = -np.cross(Gm, dG)
    print("\n采样 %d 帧, 角速度 RMS: IMU=%.4f  反推=%.4f rad/s" %
          (len(T), np.sqrt((W**2).mean()), np.sqrt((West**2).mean())))
    print("\n各轴相关系数 (IMU 轴 × 反推轴):")
    print("        " + "".join("%10s" % ("est_" + ax) for ax in "xyz"))
    for i, ax in enumerate("xyz"):
        row = ""
        for j in range(3):
            c = np.corrcoef(Wm[:, i], West[:, j])[0, 1] if Wm[:, i].std() > 1e-6 and West[:, j].std() > 1e-6 else float("nan")
            row += "%10.2f" % c
        print("imu_%s  %s" % (ax, row))
    print("\n判读: 对角线应接近 +1.0(同轴同号)")
    print("      对��线为负 = 该轴符号反了")
    print("      非对角线出现 +1 = 轴向被交换")
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
