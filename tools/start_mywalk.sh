#!/bin/bash
# 我的策略启动器（ROS2 开发栈）：补齐 rclpy / hightorque_msgs / instinct_onboard 环境
# 用法: ./start_mywalk.sh [run_piplus_walk.py 的参数...]
set -e
source /opt/ros/foxy/setup.bash
source /home/nvidia/ros2_ws/install/setup.bash
export PYTHONPATH=/home/nvidia/CYP/Projects/instinct_onboard:${PYTHONPATH}
cd /home/nvidia/deploy_piplus_walk
exec python3 -u run_piplus_walk.py "$@"
