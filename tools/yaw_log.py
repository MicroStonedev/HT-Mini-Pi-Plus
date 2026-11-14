# -*- coding: utf-8 -*-
"""记录 IMU 偏航角，用于判断机器人行走时是"转向偏移"还是"横移偏移"。"""
from __future__ import annotations
import argparse, math, time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu


class Y(Node):
    def __init__(self):
        super().__init__("yaw_log")
        self.q = None
        self.create_subscription(Imu, "/imu", self._cb, qos_profile_sensor_data)

    def _cb(self, m):
        self.q = m.orientation


def yaw_of(q):
    w, x, y, z = q.w, q.x, q.y, q.z
    return math.degrees(math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=20.0)
    a = ap.parse_args()
    rclpy.init(); n = Y()
    t0 = time.time(); last = None; t_last = 0
    print("  t(s)    yaw(deg)   dyaw(deg)   tilt(deg)", flush=True)
    while time.time() - t0 < a.secs:
        rclpy.spin_once(n, timeout_sec=0.02)
        t = time.time() - t0
        if n.q is None or t - t_last < 0.5:
            continue
        t_last = t
        q = n.q
        yaw = yaw_of(q)
        v = np.array([q.w, q.x, q.y, q.z]); v /= np.linalg.norm(v)
        w, qv = v[0], v[1:]
        u = np.array([0.0, 0.0, -1.0])
        g = u * (2 * w * w - 1) - np.cross(qv, u) * w * 2 + qv * np.dot(qv, u) * 2
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, -g[2]))))
        d = 0.0 if last is None else (yaw - last + 180) % 360 - 180
        last = yaw
        print("%6.1f  %9.2f  %9.2f  %9.2f" % (t, yaw, d, tilt), flush=True)
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
