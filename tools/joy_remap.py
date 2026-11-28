# -*- coding: utf-8 -*-
"""手柄归一化节点：模式自适应 + 双 profile。

问题背景
--------
北通 A2P3A dongle 有两种枚举模式，按钮/轴索引完全不同：

  XINPUT（Microsoft X-Box 360 pad, 045e:028e, xpad 驱动, 11 按钮）
      A B X Y = 0 1 2 3, LB=4 RB=5, LT=axes[2] RT=axes[5]
      左摇杆 axes[0]/[1]，右摇杆 axes[3]/[4]，扳机空闲 0 / 扣到底 -1

  BFM（BEITONG A2P3A BFM DONGLE, 20bc:511c, hid-generic, 16 按钮）
      A B X Y = 0 1 3 4, L1=6 R1=7, LT=8 RT=9,
      左摇杆 axes[0]/[1]，右摇杆 axes[2]/[3]，左推为正（与标准相反）

本节点先把两种模式都归一化成【标准 Xbox 360 布局】，再按 profile 输出：

  --profile std  标准布局直通（我们自己的运行器 --r1-index 5 --l1-index 4 用）
  --profile cjh  适配 cjh 的 instinct_onboard 框架（它把 rx 读成 axes[2]，
                 且用 axes[4]/[5] < -0.5 判急停）

用法：
    python3 joy_remap.py --profile cjh     # 跑 cjh 策略时
    python3 joy_remap.py --profile std     # 跑我们自己的运行器时
"""
from __future__ import annotations

import argparse

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy


def _at(seq, i, default=0.0):
    return seq[i] if 0 <= i < len(seq) else default


def to_standard(msg: Joy):
    """把任意模式的原始 Joy 归一化为标准 Xbox 360 布局。返回 (axes, buttons, mode)。"""
    a = list(msg.axes)
    b = list(msg.buttons)
    is_xinput = len(b) < 16          # 11 按钮 = XINPUT；16 按钮 = BFM

    if is_xinput:
        axes = (a + [0.0] * 8)[:8]
        buttons = [int(x) for x in b]
        return axes, buttons, "XINPUT"

    # ---- BFM：逐项纠正到标准 ----
    axes = [
        -_at(a, 0),                  # 左摇杆X：BFM 左推为 +，标准右推为 +
        _at(a, 1),                   # 左摇杆Y：前推为 +
        -1.0 if _at(b, 8) else 0.0,  # LT -> axes[2]（标准：扣到底 -1）
        -_at(a, 2),                  # 右摇杆X
        _at(a, 3),                   # 右摇杆Y
        -1.0 if _at(b, 9) else 0.0,  # RT -> axes[5]
        _at(a, 6),                   # 十字X
        _at(a, 7),                   # 十字Y
    ]
    buttons = [
        int(_at(b, 0)),              # A
        int(_at(b, 1)),              # B
        int(_at(b, 3)),              # X
        int(_at(b, 4)),              # Y
        int(_at(b, 6)),              # LB / L1
        int(_at(b, 7)),              # RB / R1
        0, 0,
    ]
    return axes, buttons, "BFM"


def apply_profile(axes, buttons, profile: str):
    """在标准布局基础上按 profile 调整。"""
    if profile != "cjh":
        return axes, buttons

    # cjh 框架：rx 读 axes[2]（标准下 axes[2] 是 LT），L2/R2 读 axes[4]/axes[5]
    # 重排：把右摇杆X放到 axes[2]、右摇杆Y放到 axes[3]，扳机改成 -1 表示按下
    lt = axes[2] < -0.5
    rt = axes[5] < -0.5
    out = list(axes)
    out[2] = axes[3]                 # rx <- 右摇杆X
    out[3] = axes[4]                 # ry <- 右摇杆Y
    out[4] = -1.0 if lt else 0.0     # L2 急停 <- LT
    out[5] = -1.0 if rt else 0.0     # R2 急停 <- RT
    return out, buttons


class JoyRemap(Node):
    def __init__(self, profile: str):
        super().__init__("joy_remap")
        self.profile = profile
        self.pub = self.create_publisher(Joy, "/joy", 10)
        self.last = None
        self.last_mode = None
        self.create_subscription(Joy, "/joy_raw", self._cb, 10)
        # 心跳：手柄空闲时也保持 20Hz，避免框架等待 wireless controller messages
        self.create_timer(0.05, self._tick)

    def _cb(self, msg: Joy):
        axes, buttons, mode = to_standard(msg)
        axes, buttons = apply_profile(axes, buttons, self.profile)
        out = Joy()
        out.header = msg.header
        out.axes = [float(x) for x in axes]
        out.buttons = [int(x) for x in buttons]
        self.last = out
        if mode != self.last_mode:
            self.last_mode = mode
            self.get_logger().info(
                f"检测到手柄模式: {mode} -> profile={self.profile}")

    def _tick(self):
        if self.last is not None:
            self.pub.publish(self.last)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="std", choices=["std", "cjh"],
                    help="std=标准直通(我们的运行器) / cjh=适配 cjh 框架")
    a, _ = ap.parse_known_args()
    rclpy.init()
    n = JoyRemap(a.profile)
    print(f"[joy_remap] started, profile={a.profile}", flush=True)
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    n.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
