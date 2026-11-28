#!/bin/bash
# 厂商 ROS1 产品栈启动器（Mini Pi Plus，22-DoF）
# 用法: ./start_product.sh
# 说明: 起 roscore + lr_control + sim2real_master_node，默认加载 amp 行走策略；
#       启动后机器人进入保护态(fsm=8)，需手柄进 Default 模式再解锁。
set -e
source /opt/ros/noetic/setup.bash
source /home/nvidia/sim2real/install/setup.bash
cd /home/nvidia/sim2real
exec roslaunch sim2real_master pi_plus_orin.launch
