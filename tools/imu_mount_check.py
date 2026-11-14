# -*- coding: utf-8 -*-
"""IMU 安装方向校验 v3: 回归矩阵 M: [gx,gy] = M·[P,R], 估计安装偏角 ψ。

动作要求(关键!): 全程双脚平放在地面上, 不抬脚、不拎起来,
                 摇的是"躯干相对脚" —— 踝关节会被压弯, 编码器才有读数。
"""
from __future__ import annotations
import time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu, JointState

T_PITCH = 12.0
T_ROLL = 12.0


def g_of(q):
    q = np.asarray(q, float); q = q / np.linalg.norm(q)
    w, qv = q[0], q[1:]
    u = np.array([0.0, 0.0, -1.0])
    return u * (2 * w * w - 1) - np.cross(qv, u) * w * 2 + qv * np.dot(qv, u) * 2


class C(Node):
    def __init__(self):
        super().__init__("imu_mount_check")
        self.rows = []
        self.js = None
        self.imu = None
        self.create_subscription(Imu, "/imu", self._imu, qos_profile_sensor_data)
        self.create_subscription(JointState, "/joint_states", self._js, qos_profile_sensor_data)

    def _imu(self, m):
        o = m.orientation
        g = g_of([o.w, o.x, o.y, o.z])
        a = m.angular_velocity
        self.imu = (a.x, a.y, g[0], g[1])

    def _js(self, m):
        d = dict(zip(m.name, m.position))
        try:
            P = np.mean([d["l_hip_pitch_joint"] + d["l_ankle_pitch_joint"],
                         d["r_hip_pitch_joint"] + d["r_ankle_pitch_joint"]])
            R = np.mean([d["l_hip_roll_joint"] + d["l_ankle_roll_joint"],
                         d["r_hip_roll_joint"] + d["r_ankle_roll_joint"]])
        except KeyError:
            return
        if self.imu:
            wx, wy, gx, gy = self.imu
            self.rows.append((time.time(), wx, wy, gx, gy, P, R))


def report(tag, A):
    t, wx, wy, gx, gy, P, R = A.T
    print("\n=== %s ===  (P std=%.3f, R std=%.3f)" % (tag, P.std(), R.std()))
    if P.std() < 0.03 and R.std() < 0.03:
        print("  ⚠ 幅度不足, 本段无效")
        return None
    dP, dR = np.gradient(P, t), np.gradient(R, t)
    X = np.stack([P - P.mean(), R - R.mean()], axis=1)     # 机身姿态(编码器)
    Yg = np.stack([gx - gx.mean(), gy - gy.mean()], axis=1)
    Yw = np.stack([wx - wx.mean(), wy - wy.mean()], axis=1)
    Mg, *_ = np.linalg.lstsq(X, Yg, rcond=None)            # 2x2: 列=P,R 行=gx,gy
    Mw, *_ = np.linalg.lstsq(X, Yw, rcond=None)
    print("  重力回归 [gx,gy]ᵀ = M·[P,R]ᵀ:")
    print("    M = [[%+.2f, %+.2f], [%+.2f, %+.2f]]" % (Mg[0,0],Mg[0,1],Mg[1,0],Mg[1,1]))
    print("  角速度回归 [wx,wy]ᵀ = N·[dP,dR]ᵀ:")
    print("    N = [[%+.2f, %+.2f], [%+.2f, %+.2f]]" % (Mw[0,0],Mw[0,1],Mw[1,0],Mw[1,1]))
    return Mg


def interp(M):
    if M is None:
        return
    a = np.hypot(M[0,0], M[1,0])      # 俯仰运动的响应向量
    b = np.hypot(M[0,1], M[1,1])
    psi = np.degrees(np.arctan2(M[1,0], M[0,0]))
    print("\n  俯仰(P) 在 IMU 重力平面上的响应方向 ψ = %.0f°" % psi)
    print("  判读: ψ≈0°或180° → 对齐(仅符号问题); ψ≈±90° → IMU 装歪 90°")


def main():
    rclpy.init(); n = C()
    t0 = time.time()
    print("双脚平放地面! 阶段1/2: 双手推【胸口/后背】前后摇 %.0f 秒..." % T_PITCH, flush=True)
    while time.time() - t0 < T_PITCH:
        rclpy.spin_once(n, timeout_sec=0.02)
    a1 = np.array(n.rows); n.rows = []
    print("双脚平放地面! 阶段2/2: 推【双肩】左右摇 %.0f 秒..." % T_ROLL, flush=True)
    while time.time() - t0 < T_PITCH + T_ROLL:
        rclpy.spin_once(n, timeout_sec=0.02)
    a2 = np.array(n.rows)
    print("\n采样: 阶段1 %d 帧, 阶段2 %d 帧" % (len(a1), len(a2)))
    M1 = report("前后摇(俯仰)阶段", a1) if len(a1) > 200 else None
    M2 = report("左右摇(滚转)阶段", a2) if len(a2) > 200 else None
    interp(M1)
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
