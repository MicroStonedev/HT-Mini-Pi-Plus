# -*- coding: utf-8 -*-
"""北通 A2P3A(BFM 模式) -> 标准 Xbox 360 布局 归一化节点。

为什么需要: 该手柄的 HID 布局与框架假设不一致, 实测
    左摇杆 X = axes[0](左推为正), 左摇杆 Y = axes[1]
    右摇杆 X = axes[2](左推为正), 右摇杆 Y = axes[3]
    扳机     = axes[5]
    肩键     = buttons[6](L1) / buttons[7](R1)
而框架假设 axes[2]=LT、axes[3]=右摇杆X、buttons[4]=L1、buttons[5]=R1。
框架的急停判据是 axes[2] < -0.5, 于是"右摇杆往右推"会直接把进程杀掉。

本节点把 /joy_raw 重新映射为 /joy(标准布局):
    axes[0] = -raw[0]   左摇杆X: 右为正
    axes[1] =  raw[1]   左摇杆Y: 前为正
    axes[2] =  0.0      LT 置零(避免误急停; 急停改用 L1 / Ctrl+C)
    axes[3] = -raw[2]   右摇杆X: 右为正
    axes[4] =  0.0
    axes[5] =  0.0      RT 置零
    axes[6] =  raw[6]   十字键
    axes[7] =  raw[7]
    buttons[0..3] = raw[0], raw[1], raw[3], raw[4]   (A B X Y)
    buttons[4]    = raw[6]   (L1)
    buttons[5]    = raw[7]   (R1)

用法: ros2 run joy_linux joy_linux_node --ros-args -r joy:=/joy_raw
      python3 joy_remap.py
"""
from __future__ import annotations

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy

N_AXES = 8
N_BUTTONS = 8


def _at(seq, i, default=0.0):
    return seq[i] if 0 <= i < len(seq) else default


def remap(msg: Joy) -> Joy:
    out = Joy()
    out.header = msg.header
    r = msg.axes
    out.axes = [
        -_at(r, 0),
        _at(r, 1),
        0.0,
        -_at(r, 2),
        0.0,
        0.0,
        _at(r, 6),
        _at(r, 7),
    ]
    b = msg.buttons
    out.buttons = [0] * N_BUTTONS
    out.buttons[0] = int(_at(b, 0))
    out.buttons[1] = int(_at(b, 1))
    out.buttons[2] = int(_at(b, 3))
    out.buttons[3] = int(_at(b, 4))
    out.buttons[4] = int(_at(b, 6))
    out.buttons[5] = int(_at(b, 7))
    return out


class JoyRemap(Node):
    def __init__(self):
        super().__init__("joy_remap")
        self.pub = self.create_publisher(Joy, "/joy", 10)
        self.last = None
        self.create_subscription(Joy, "/joy_raw", self._cb, 10)
        # 心跳: 手柄空闲时也保持 20Hz, 避免框架等待"wireless controller messages"
        self.create_timer(0.05, self._tick)

    def _cb(self, msg):
        self.last = remap(msg)

    def _tick(self):
        if self.last is not None:
            self.pub.publish(self.last)


def main():
    rclpy.init()
    n = JoyRemap()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    n.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
