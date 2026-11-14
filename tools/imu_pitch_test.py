# -*- coding: utf-8 -*-
"""IMU 机身前向的带符号测定(前倾法)。

原理: 机身前倾 θ 时, 体系重力投影 g_body = [sinθ, 0, -cosθ],
      故 Δg(前倾-直立) 沿机身 +x —— 自带方向感, 可区分 ±90°。
"""
from __future__ import annotations
import time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu


def g_of(q):
    q = np.asarray(q, float); q = q / np.linalg.norm(q)
    w, qv = q[0], q[1:]
    u = np.array([0.0, 0.0, -1.0])
    return u * (2 * w * w - 1) - np.cross(qv, u) * w * 2 + qv * np.dot(qv, u) * 2


class W(Node):
    def __init__(self):
        super().__init__("imu_pitch_test")
        self.g = []
        self.create_subscription(Imu, "/imu", self._cb, qos_profile_sensor_data)

    def _cb(self, m):
        o = m.orientation
        self.g.append(g_of([o.w, o.x, o.y, o.z]))


def collect(n, secs, prompt):
    print(prompt, flush=True)
    t0 = time.time()
    n.g = []
    while time.time() - t0 < secs:
        rclpy.spin_once(n, timeout_sec=0.02)
    return np.array(n.g)


def main():
    rclpy.init(); n = W()
    base = collect(n, 3, "保持【直立】3 秒...")
    fwd = collect(n, 5, "慢慢【前倾】约 20° 并保持 5 秒...")
    back = collect(n, 5, "回正后【后仰】约 20° 并保持 5 秒...")
    B, F, K = base.mean(0), fwd.mean(0), back.mean(0)
    df, db = F - B, K - B
    print("\n直立 g = %s" % np.round(B, 3))
    print("前倾 g = %s (倾角 %.0f°)" % (np.round(F, 3), np.degrees(np.arccos(-F[2]))))
    print("后仰 g = %s (倾角 %.0f°)" % (np.round(K, 3), np.degrees(np.arccos(-K[2]))))
    print("\nΔg(前倾) = %s  |Δg|=%.3f" % (np.round(df, 3), np.linalg.norm(df[:2])))
    print("Δg(后仰) = %s" % np.round(db, 3))
    if np.linalg.norm(df[:2]) < 0.1 or np.linalg.norm(db[:2]) < 0.1:
        print("\n⚠ 倾角不够(要 20°), 重测"); n.destroy_node(); rclpy.shutdown(); return
    c = float(np.dot(df[:2], db[:2]))
    print("前后一致性 dot(Δg_fwd, Δg_back) = %+.3f (应为负)" % c)
    x_b = df[:2] / np.linalg.norm(df[:2])
    psi = np.degrees(np.arctan2(x_b[1], x_b[0]))
    print("\n机身 +x(前) 在 yesense 平面 = [%+.3f, %+.3f]  ψ = %+.0f°" % (x_b[0], x_b[1], psi))
    y_b = np.cross([0, 0, 1.0], [x_b[0], x_b[1], 0])[:2]
    print("机身 +y(左) = [%+.3f, %+.3f]" % (y_b[0], y_b[1]))
    print("\n>>> 启动参数: --imu-yaw-deg %d" % round(psi))
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
