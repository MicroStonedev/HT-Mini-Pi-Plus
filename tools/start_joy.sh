#!/bin/bash
# 只重启 joy_node（不动电机、不重启产品栈）
# 用途：手柄重新枚举 / 切换 XINPUT-BFM 后，重新绑定 /dev/input/js0
# 参数与 sim2real_master/launch/joy_teleop.launch 保持一致
source /opt/ros/noetic/setup.bash
source /home/nvidia/sim2real/install/setup.bash
exec rosrun joy joy_node \
    _dev:=/dev/input/js0 \
    _deadzone:=0.001 \
    _autorepeat_rate:=0 \
    _coalesce_interval:=0.05 \
    __name:=joy_node \
    /joy:=/joy_input
