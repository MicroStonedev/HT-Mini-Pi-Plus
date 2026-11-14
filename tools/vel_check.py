# -*- coding: utf-8 -*-
"""检查 /joint_states 的速度通道质量（噪声水平/是否有效）。"""
from __future__ import annotations
import time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import JointState


class V(Node):
    def __init__(self):
        super().__init__("vel_check")
        self.names = []
        self.v = []
        self.p = []
        self.create_subscription(JointState, "/joint_states", self._cb, qos_profile_sensor_data)

    def _cb(self, m):
        if not self.names:
            self.names = list(m.name)
        self.v.append(list(m.velocity))
        self.p.append(list(m.position))


def main():
    rclpy.init(); n = V()
    t0 = time.time()
    while time.time() - t0 < 3:
        rclpy.spin_once(n, timeout_sec=0.02)
    Vv = np.array(n.v); Pp = np.array(n.p)
    print("帧数 %d, 关节 %d\n" % (len(Vv), Vv.shape[1]))
    print("%-26s %10s %10s %10s" % ("关节", "vel_std", "vel_mean|Δ|", "pos_mean|Δ|"))
    for i, nm in enumerate(n.names):
        s = Vv[:, i].std()
        md = np.abs(np.diff(Vv[:, i])).mean() if len(Vv) > 2 else 0
        pd = np.abs(np.diff(Pp[:, i])).mean() if len(Pp) > 2 else 0
        print("%-26s %10.4f %10.4f %10.6f" % (nm, s, md, pd))
    print("\n速度通道 std 平均: %.4f   max|v|: %.4f" % (Vv.std(axis=0).mean(), np.abs(Vv).max()))
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
