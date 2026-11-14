# -*- coding: utf-8 -*-
"""用 D435i 作参照, 标定 yesense IMU 相对相机坐标系的安装旋转。

方法: 同时记录两颗 IMU 的角速度(机器人被随意晃动即可),
      Wahba 问题(SVD)求 R: ω_rs = R·ω_yes, 再用 librealsense 的
      gyro→depth 外参链到相机光学系(z=视线方向)。
判读: 光学系 +z=机器人前方, +y=下方。看 yesense 的 +x/+z 落在哪。
"""
from __future__ import annotations
import time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu
import pyrealsense2 as rs

DUR = 18.0


class Yes(Node):
    def __init__(self):
        super().__init__("imu_ref_fit")
        self.t = []
        self.w = []
        self.create_subscription(Imu, "/imu", self._cb, qos_profile_sensor_data)

    def _cb(self, m):
        a = m.angular_velocity
        self.t.append(time.time())
        self.w.append([a.x, a.y, a.z])


def main():
    # ---- RealSense 陀螺仪(尝试多种配置) ----
    import itertools
    pipe = rs.pipeline()
    cfg = rs.config()
    last_err = None
    for fmt, fps in itertools.product([rs.format.motion_raw, rs.format.motion_xyz32f], [200, 400, 0]):
        try:
            c2 = rs.config()
            c2.enable_stream(rs.stream.gyro, fmt, fps) if fps else c2.enable_stream(rs.stream.gyro, fmt)
            profile = pipe.start(c2)
            last_err = None
            break
        except Exception as ex:
            last_err = ex
    if last_err is not None:
        print("无法打开 D435i 陀螺仪:", last_err)
        return
    time.sleep(0.3)
    # gyro->depth 外参(从设备传感器静态查询, 不需开深度流)
    E = np.eye(3)
    try:
        dev = profile.get_device()
        gyro_sp = depth_sp = None
        for sensor in dev.query_sensors():
            for sp in sensor.get_stream_profiles():
                tn = str(sp.stream_type())
                if tn.endswith("gyro") and gyro_sp is None:
                    gyro_sp = sp
                if tn.endswith("depth") and depth_sp is None and sp.format() == rs.format.z16:
                    depth_sp = sp
        if gyro_sp is not None and depth_sp is not None:
            ext = gyro_sp.get_extrinsics_to(depth_sp)
            E = np.array(ext.rotation, dtype=float).reshape(3, 3)
            print("(gyro->depth 外参已取得)")
        else:
            print("(未取得外参, E=单位阵)")
    except Exception as ex:
        print("(外参查询失败:", ex, ", E=单位阵)")

    rclpy.init(); yn = Yes()
    rt, rw = [], []      # realsense gyro
    print("请现在开始【随意晃动】机器人 %.0f 秒(任何方向, 幅度随意)..." % DUR, flush=True)
    t0 = time.time()
    while time.time() - t0 < DUR:
        try:
            frames = pipe.wait_for_frames(timeout_ms=15)
        except Exception:
            rclpy.spin_once(yn, timeout_sec=0.0)
            continue
        gf = frames.first_or_default(rs.stream.gyro)
        if gf:
            d = gf.as_motion_frame().get_motion_data()
            rt.append(time.time())
            rw.append([d.x, d.y, d.z])
        rclpy.spin_once(yn, timeout_sec=0.0)
    pipe.stop()

    yt = np.array(yn.t); YW = np.array(yn.w)
    RT = np.array(rt);   RW = np.array(rw)
    print("\n样本: yesense %d, realsense-gyro %d" % (len(yt), len(RT)))
    if len(yt) < 100 or len(RT) < 100:
        print("数据不足"); rclpy.shutdown(); return

    # 就近配对(<=8ms)
    idx = np.searchsorted(yt, RT)
    idx = np.clip(idx, 1, len(yt) - 1)
    pick = np.where(np.abs(yt[idx] - RT) < np.abs(yt[idx - 1] - RT), idx, idx - 1)
    ok = np.abs(yt[pick] - RT) < 0.008
    A = YW[pick[ok]]     # yesense
    B = RW[ok]           # realsense gyro
    print("配对样本 %d, 角速度 RMS: yes=%.3f rs=%.3f rad/s" %
          (len(A), np.sqrt((A**2).mean()), np.sqrt((B**2).mean())))
    if np.sqrt((A**2).mean()) < 0.05:
        print("晃动幅度太小, 请用力一点摇"); rclpy.shutdown(); return

    # Wahba: max trace(R·AᵀB) → SVD of BᵀA
    H = B.T @ A
    U, S, Vt = np.linalg.svd(H)
    R = U @ np.diag([1, 1, np.linalg.det(U @ Vt)]) @ Vt
    resid = np.linalg.norm(B - A @ R.T, axis=1).mean()
    print("拟合残差 %.4f rad/s (越小越可信, <0.05 为刚性一致)" % resid)

    # R: yesense -> gyro系; E: gyro->depth光学系; 总变换 T = E·R
    T = E @ R
    print("\nyesense -> realsense gyro 系旋转 R:")
    print(np.round(R, 3))
    print("gyro->depth 外参 E:")
    print(np.round(E, 3))
    print("总变换 T = E·R (yesense -> 相机光学系, +z=视线前方, +y=下):")
    print(np.round(T, 3))

    # yesense 三根轴在光学系中的方向
    names = ["yesense +x", "yesense +y", "yesense +z"]
    axname = ["optical x(右)", "optical y(下)", "optical z(前)"]
    print("\nyesense 各轴指向(相机光学系):")
    for i, nm in enumerate(names):
        v = T[:, i]
        j = int(np.argmax(np.abs(v)))
        print("  %-11s -> %+0.2f × %s" % (nm, v[j], axname[j]))

    print("\n判读(机器人坐标系: 前=光学的+z, 上=光学的-y):")
    col_x = T[:, 0]
    if abs(col_x[2]) > 0.9:
        print("  yesense+x 指向机器人【前】→ IMU 朝向正确(0°)")
    elif abs(col_x[1]) > 0.9:
        print("  yesense+x 指向机器人【下】→ IMU 装歪了 90°!")
    elif abs(col_x[0]) > 0.9:
        print("  yesense+x 指向机器人【左/右】→ IMU 绕竖直轴装歪 90°!")
    yn.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
