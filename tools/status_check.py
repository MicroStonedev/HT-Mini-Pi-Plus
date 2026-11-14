# -*- coding: utf-8 -*-
"""真机开跑前状态检查: 关节 / 电池 / IMU / 手柄。"""
from __future__ import annotations
import time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import JointState, Imu, Joy
from std_msgs.msg import Float32


class Chk(Node):
    def __init__(self):
        super().__init__("status_check")
        self.js = None
        self.imu = None
        self.volt = None
        self.joy = None
        self.n_js = 0
        self.n_imu = 0
        self.n_joy = 0
        self.create_subscription(JointState, "/joint_states", self._js, qos_profile_sensor_data)
        self.create_subscription(Imu, "/imu", self._imu, qos_profile_sensor_data)
        self.create_subscription(Float32, "/battery_voltage", self._volt, qos_profile_sensor_data)
        self.create_subscription(Joy, "/joy", self._joy, 20)

    def _js(self, m):
        self.js = m; self.n_js += 1

    def _imu(self, m):
        self.imu = m; self.n_imu += 1

    def _volt(self, m):
        self.volt = m.data

    def _joy(self, m):
        self.joy = m; self.n_joy += 1


def main():
    rclpy.init()
    n = Chk()
    t0 = time.time()
    while time.time() - t0 < 5:
        rclpy.spin_once(n, timeout_sec=0.05)

    print("关节消息 %d, IMU %d, 手柄 %d" % (n.n_js, n.n_imu, n.n_joy))
    if n.volt is not None:
        print("电池电压 %.2f V" % n.volt)
    if n.js is not None:
        pos = np.array(n.js.position)
        bad = [nm for nm, p in zip(n.js.name, pos) if p < -100 or p > 100]
        print("关节数 %d, 异常 %d" % (len(pos), len(bad)))
        print("前 6 个角度:", np.round(pos[:6], 3).tolist())
    if n.imu is not None:
        q = n.imu.orientation
        v = np.array([q.w, q.x, q.y, q.z]); nv = np.linalg.norm(v)
        print("IMU 四元数模长 %.3f" % nv)
        if nv > 0.9:
            v = v / nv
            w, qv = v[0], v[1:]
            u = np.array([0.0, 0.0, -1.0])
            g = u * (2 * w * w - 1) - np.cross(qv, u) * w * 2 + qv * np.dot(qv, u) * 2
            tilt = np.degrees(np.arccos(np.clip(-g[2], -1, 1)))
            print("重力投影", np.round(g, 3).tolist(), "倾角 %.1f°" % tilt)
    if n.joy is not None:
        print("手柄 axes=%d buttons=%d" % (len(n.joy.axes), len(n.joy.buttons)))
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
