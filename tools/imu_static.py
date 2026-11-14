# -*- coding: utf-8 -*-
"""静态测量: realsense 加速度计均值(=其"上"方向) + 打印全部真实外参。"""
import time
import numpy as np
import pyrealsense2 as rs


def rot_of(ext):
    return np.array(ext.rotation, dtype=float).reshape(3, 3)


def main():
    import itertools
    pipe = rs.pipeline()
    last_err = None
    for fmt, fps in itertools.product([rs.format.motion_raw, rs.format.motion_xyz32f], [63, 250, 0]):
        try:
            c2 = rs.config()
            c2.enable_stream(rs.stream.accel, fmt, fps) if fps else c2.enable_stream(rs.stream.accel, fmt)
            profile = pipe.start(c2)
            last_err = None
            break
        except Exception as ex:
            last_err = ex
    if last_err is not None:
        print("无法打开 accel:", last_err)
        return
    time.sleep(0.3)
    dev = profile.get_device()
    profs = {}
    for sensor in dev.query_sensors():
        for sp in sensor.get_stream_profiles():
            tn = str(sp.stream_type()).split(".")[-1]
            if tn == "depth" and sp.format() == rs.format.z16 and "depth" not in profs:
                profs["depth"] = sp
            elif tn in ("gyro", "accel") and tn not in profs:
                profs[tn] = sp
    print("外参(旋转矩阵):")
    for a, b in [("gyro", "accel"), ("gyro", "depth"), ("accel", "depth")]:
        if a in profs and b in profs:
            print("  %s->%s:\n%s" % (a, b, np.round(rot_of(profs[a].get_extrinsics_to(profs[b])), 3)))

    accs = []
    t0 = time.time()
    while time.time() - t0 < 5.0:
        try:
            frames = pipe.wait_for_frames(timeout_ms=50)
        except Exception:
            continue
        af = frames.first_or_default(rs.stream.accel)
        if af:
            d = af.as_motion_frame().get_motion_data()
            accs.append([d.x, d.y, d.z])
    pipe.stop()
    a = np.array(accs).mean(axis=0)
    print("\n静态加速度均值 (accel系): %s  |a|=%.2f m/s^2" % (np.round(a, 3), np.linalg.norm(a)))
    print("→ realsense 的『上』方向(accel系): %s" % np.round(a / np.linalg.norm(a), 3))
    if "gyro" in profs and "accel" in profs:
        E = rot_of(profs["accel"].get_extrinsics_to(profs["gyro"]))
        print("→ 换到 gyro 系: %s" % np.round(E @ (a / np.linalg.norm(a)), 3))


if __name__ == "__main__":
    main()
