# -*- coding: utf-8 -*-
"""Mini Pi+ 20-DoF 策略的关节顺序 —— 单一事实来源。

【为什么需要这个文件】
策略是一个 345 -> 20 的黑盒，ONNX 里没有关节名。第 k 个输入/输出通道对应
哪个关节，完全由训练代码的顺序决定。部署侧如果用了另一种顺序，程序照样跑、
不报错，但观测和动作会整体错位 —— 真机表现为"全身乱抖、往一侧倾倒"。

【本文件的顺序来源（两处独立证据，逐项一致）】
  1) 训练环境 legged_lab/envs/pi_plus/pi_plus_amp_sym_env.py::_switch_legs_lr
     的索引注释（0..19 逐行写明关节名）
  2) 厂商真机部署配置 action_library/policy/amp/amp.yaml 的 joint_names

【常见误区】
这个顺序 **不是** URDF / MuJoCo XML 的书写顺序，也不是 pi_plus.py 里
actuator 的分块顺序（那是"腿6 + 臂4"）。Isaac 的关节树顺序是左右交错的。

运行器(run_piplus_walk.py) 与仿真(tools/mujoco_pi_plus_walk.py) 都必须从
这里取顺序，禁止各自硬编码。
"""
from __future__ import annotations

import numpy as np

# =============================================================================
# 训练顺序（策略通道 0..19）
# =============================================================================
TRAIN_JOINT_NAMES = [
    # 髋 pitch / 肩 pitch（左右交错）
    "l_hip_pitch_joint", "l_shoulder_pitch_joint",
    "r_hip_pitch_joint", "r_shoulder_pitch_joint",
    # 髋 roll / 肩 roll
    "l_hip_roll_joint", "l_shoulder_roll_joint",
    "r_hip_roll_joint", "r_shoulder_roll_joint",
    # 大腿 yaw / 上臂
    "l_thigh_joint", "l_upper_arm_joint",
    "r_thigh_joint", "r_upper_arm_joint",
    # 膝 / 肘
    "l_calf_joint", "l_elbow_joint",
    "r_calf_joint", "r_elbow_joint",
    # 踝 pitch / 踝 roll
    "l_ankle_pitch_joint", "r_ankle_pitch_joint",
    "l_ankle_roll_joint", "r_ankle_roll_joint",
]

# MuJoCo XML (assets/hightorque/pi_plus/pi_plus.xml) 的 hinge 关节顺序
# 工具会在加载模型后 assert 实际顺序与这里一致，防止资产被换掉后静默错位。
MUJOCO_JOINT_NAMES = [
    "l_hip_pitch_joint", "l_hip_roll_joint", "l_thigh_joint", "l_calf_joint",
    "l_ankle_pitch_joint", "l_ankle_roll_joint",
    "l_shoulder_pitch_joint", "l_shoulder_roll_joint", "l_upper_arm_joint", "l_elbow_joint",
    "r_hip_pitch_joint", "r_hip_roll_joint", "r_thigh_joint", "r_calf_joint",
    "r_ankle_pitch_joint", "r_ankle_roll_joint",
    "r_shoulder_pitch_joint", "r_shoulder_roll_joint", "r_upper_arm_joint", "r_elbow_joint",
]

NUM_JOINTS = 20

# =============================================================================
# 逐关节参数（按名字给出，任何顺序都能派生）
# =============================================================================
DEFAULT_DOF_POS_BY_NAME = {
    "l_hip_pitch_joint": -0.25, "r_hip_pitch_joint": -0.25,
    "l_hip_roll_joint": 0.0,    "r_hip_roll_joint": 0.0,
    "l_thigh_joint": 0.0,       "r_thigh_joint": 0.0,   # 实测左右大腿偏航随姿态变化(1.2~5.5°)，非稳定零位，不做默认姿态补偿
    "r_thigh_joint": 0.0,
    "l_calf_joint": 0.65,       "r_calf_joint": 0.65,
    "l_ankle_pitch_joint": -0.40, "r_ankle_pitch_joint": -0.40,
    "l_ankle_roll_joint": 0.0,  "r_ankle_roll_joint": 0.0,
    "l_shoulder_pitch_joint": 0.0, "r_shoulder_pitch_joint": 0.0,
    "l_shoulder_roll_joint": 0.2,  "r_shoulder_roll_joint": -0.2,
    "l_upper_arm_joint": 0.0,   "r_upper_arm_joint": 0.0,
    "l_elbow_joint": -1.2,      "r_elbow_joint": -1.2,
}

KP_BY_NAME = {
    "l_hip_pitch_joint": 80.0, "r_hip_pitch_joint": 80.0,
    "l_hip_roll_joint": 80.0,  "r_hip_roll_joint": 80.0,
    "l_thigh_joint": 80.0,     "r_thigh_joint": 80.0,
    "l_calf_joint": 80.0,      "r_calf_joint": 80.0,
    "l_ankle_pitch_joint": 60.0, "r_ankle_pitch_joint": 60.0,
    "l_ankle_roll_joint": 60.0,  "r_ankle_roll_joint": 60.0,
    "l_shoulder_pitch_joint": 30.0, "r_shoulder_pitch_joint": 30.0,
    "l_shoulder_roll_joint": 30.0,  "r_shoulder_roll_joint": 30.0,
    "l_upper_arm_joint": 30.0,  "r_upper_arm_joint": 30.0,
    "l_elbow_joint": 30.0,      "r_elbow_joint": 30.0,
}

# kd：当前线上策略（15000 iter，2026-10-25 导出）训练时用的值 —— 部署默认。
# 测试当前策略时用它，保证"训练/部署一致"（只留关节顺序一个变量）。
KD_BY_NAME = {
    "l_hip_pitch_joint": 1.1, "r_hip_pitch_joint": 1.1,
    "l_hip_roll_joint": 1.1,  "r_hip_roll_joint": 1.1,
    "l_thigh_joint": 1.1,     "r_thigh_joint": 1.1,
    "l_calf_joint": 1.1,      "r_calf_joint": 1.1,
    "l_ankle_pitch_joint": 1.2, "r_ankle_pitch_joint": 1.2,
    "l_ankle_roll_joint": 1.2,  "r_ankle_roll_joint": 1.2,
    "l_shoulder_pitch_joint": 0.6, "r_shoulder_pitch_joint": 0.6,
    "l_shoulder_roll_joint": 0.6,  "r_shoulder_roll_joint": 0.6,
    "l_upper_arm_joint": 0.6,  "r_upper_arm_joint": 0.6,
    "l_elbow_joint": 0.6,      "r_elbow_joint": 0.6,
}

# kd：厂商真机配置 amp.yaml 的逐关节值，也是 2026-11-16 重训配置采用的值。
# 不改文件即可对比：--kd-profile vendor；重训完成后可把上面换成这一套。
VENDOR_KD_BY_NAME = {
    "l_hip_pitch_joint": 1.9, "r_hip_pitch_joint": 1.9,
    "l_hip_roll_joint": 1.3,  "r_hip_roll_joint": 1.3,
    "l_thigh_joint": 1.3,     "r_thigh_joint": 1.3,
    "l_calf_joint": 1.3,      "r_calf_joint": 1.3,
    "l_ankle_pitch_joint": 2.3, "r_ankle_pitch_joint": 2.3,
    "l_ankle_roll_joint": 2.3,  "r_ankle_roll_joint": 2.3,
    "l_shoulder_pitch_joint": 1.1, "r_shoulder_pitch_joint": 1.1,
    "l_shoulder_roll_joint": 1.1,  "r_shoulder_roll_joint": 1.1,
    "l_upper_arm_joint": 1.1,  "r_upper_arm_joint": 1.1,
    "l_elbow_joint": 1.1,      "r_elbow_joint": 1.1,
}

ARM_JOINT_NAMES = [
    "l_shoulder_pitch_joint", "l_shoulder_roll_joint", "l_upper_arm_joint", "l_elbow_joint",
    "r_shoulder_pitch_joint", "r_shoulder_roll_joint", "r_upper_arm_joint", "r_elbow_joint",
]
LEG_JOINT_NAMES = [
    "l_hip_pitch_joint", "l_hip_roll_joint", "l_thigh_joint", "l_calf_joint",
    "l_ankle_pitch_joint", "l_ankle_roll_joint",
    "r_hip_pitch_joint", "r_hip_roll_joint", "r_thigh_joint", "r_calf_joint",
    "r_ankle_pitch_joint", "r_ankle_roll_joint",
]


# =============================================================================
# 派生工具
# =============================================================================
def arrays_for(order):
    """按给定关节顺序返回 (default_pos, kp, kd) 三个 float32 数组。"""
    return (
        np.array([DEFAULT_DOF_POS_BY_NAME[n] for n in order], dtype=np.float32),
        np.array([KP_BY_NAME[n] for n in order], dtype=np.float32),
        np.array([KD_BY_NAME[n] for n in order], dtype=np.float32),
    )


def kd_array_for(order, table=None):
    """按给定顺序返回 kd 数组；table 缺省用 KD_BY_NAME（厂商值）。"""
    table = KD_BY_NAME if table is None else table
    return np.array([table[n] for n in order], dtype=np.float32)


def permutation(src_names, dst_names):
    """返回下标表 idx，使 src_vec[idx] 重排为 dst_names 顺序。"""
    return [list(src_names).index(n) for n in dst_names]


def indices_of(names, order):
    """names 在 order 中的下标（用于 ARM_IDX 等）。"""
    return [list(order).index(n) for n in names]


def _self_check():
    expected = set(TRAIN_JOINT_NAMES)
    assert len(TRAIN_JOINT_NAMES) == NUM_JOINTS, "训练顺序必须是 20 个关节"
    assert len(set(TRAIN_JOINT_NAMES)) == NUM_JOINTS, "训练顺序有重复"
    assert set(MUJOCO_JOINT_NAMES) == expected, "MuJoCo 顺序与训练顺序的关节集合不一致"
    for table, name in ((DEFAULT_DOF_POS_BY_NAME, "DEFAULT"),
                        (KP_BY_NAME, "KP"), (KD_BY_NAME, "KD"),
                        (VENDOR_KD_BY_NAME, "VENDOR_KD")):
        assert set(table) == expected, f"{name} 表缺少或多出关节"
    assert set(ARM_JOINT_NAMES) | set(LEG_JOINT_NAMES) == expected
    assert not (set(ARM_JOINT_NAMES) & set(LEG_JOINT_NAMES)), "臂/腿集合重叠"


_self_check()
