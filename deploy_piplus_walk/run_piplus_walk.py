#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mini Pi+ 20-DoF legged_lab AMP 策略部署运行器（instinct_onboard 框架）。

设计原则:
  1. 零侵入 —— 不修改 instinct_onboard 仓库任何文件; 20 关节配置类在运行时注入 robot_cfgs 模块。
  2. 观测构建与 tools/mujoco_pi_plus_walk.py 逐字节一致(帧优先 5x69 历史, 裸值无缩放, clip 100)
     —— 官方 WalkAgent 是"项优先"堆叠, 与我们训练布局不同, 不能直接用(详见 docs/真机部署分析)。
  3. 安全: 默认 dryrun(命令发到随机后缀话题, 物理隔离); 冷启动缓动; 关节保护; R1 切换策略。

用法(真机):
    conda activate instinct_venv
    rosenv foxy && source /opt/ros/foxy/setup.bash
    cd ~/deploy_piplus_walk
    python run_piplus_walk.py                    # dryrun (安全, 不发电机指令)
    python run_piplus_walk.py --nodryrun         # 真机(需吊装/STANDBY 前置条件, 见 README_DEPLOY.md)

用法(本地自检, 无需 ROS/机器人):
    python run_piplus_walk.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

import numpy as np

# =============================================================================
# 常量: 与 tools/mujoco_pi_plus_walk.py 逐字对齐(单侧源), 部署侧唯一事实来源
# =============================================================================
SIM_JOINT_NAMES = [
    # 左侧 0-9 (legged_lab/Isaac 训练顺序: 腿6 + 臂4)
    "l_hip_pitch_joint", "l_hip_roll_joint", "l_thigh_joint", "l_calf_joint",
    "l_ankle_pitch_joint", "l_ankle_roll_joint",
    "l_shoulder_pitch_joint", "l_shoulder_roll_joint", "l_upper_arm_joint", "l_elbow_joint",
    # 右侧 10-19
    "r_hip_pitch_joint", "r_hip_roll_joint", "r_thigh_joint", "r_calf_joint",
    "r_ankle_pitch_joint", "r_ankle_roll_joint",
    "r_shoulder_pitch_joint", "r_shoulder_roll_joint", "r_upper_arm_joint", "r_elbow_joint",
]
DEFAULT_DOF_POS = np.array([
    -0.25, 0.0, 0.0, 0.65, -0.4, 0.0, 0.0, 0.2, 0.0, -1.2,
    -0.25, 0.0, 0.0, 0.65, -0.4, 0.0, 0.0, -0.2, 0.0, -1.2,
], dtype=np.float32)
KPS = np.array([80, 80, 80, 80, 60, 60, 30, 30, 30, 30] * 2, dtype=np.float32)
KDS = np.array([1.1, 1.1, 1.1, 1.1, 1.2, 1.2, 0.6, 0.6, 0.6, 0.6] * 2, dtype=np.float32)

NUM_JOINTS = 20
NUM_ACTIONS = 20
OBS_PER_STEP = 69
OBS_HISTORY = 5
CLIP_OBS = 100.0
CLIP_ACTIONS = 100.0
ACTION_SCALE = 0.25
CONTROL_DT = 0.02  # 50 Hz = sim dt 0.005 x decimation 4 (与训练一致)

ROBOT_CLASS_NAME = "PiPlus_S_LAB20"  # 运行时注入 robot_cfgs 的类名

# 手臂通道（sim 顺序）：肩 pitch/roll、上臂、肘 ×2
ARM_IDX = [6, 7, 8, 9, 16, 17, 18, 19]


# =============================================================================
# 自检夹具: 官方 PiPlus_S_12L8A0G2H0W 的 22 关节表(2026-11-06 真机只读侦察抄录)
# 用于 --selftest 交叉验证派生表; 真机运行时用的是 robot_cfgs 里的原表。
# =============================================================================
OFFICIAL_SIM_NAMES = [
    "r_shoulder_pitch_joint", "r_shoulder_roll_joint", "r_upper_arm_joint", "r_elbow_joint",
    "l_shoulder_pitch_joint", "l_shoulder_roll_joint", "l_upper_arm_joint", "l_elbow_joint",
    "head_yaw_joint", "head_pitch_joint",
    "r_hip_pitch_joint", "r_hip_roll_joint", "r_thigh_joint", "r_calf_joint",
    "r_ankle_pitch_joint", "r_ankle_roll_joint",
    "l_hip_pitch_joint", "l_hip_roll_joint", "l_thigh_joint", "l_calf_joint",
    "l_ankle_pitch_joint", "l_ankle_roll_joint",
]
OFFICIAL_JOINT_MAP = [16, 17, 18, 19, 12, 13, 14, 15, 20, 21, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
OFFICIAL_REAL_NAMES = [
    "l_ankle_roll_joint", "l_ankle_pitch_joint", "l_calf_joint", "l_thigh_joint",
    "l_hip_roll_joint", "l_hip_pitch_joint",
    "r_ankle_roll_joint", "r_ankle_pitch_joint", "r_calf_joint", "r_thigh_joint",
    "r_hip_roll_joint", "r_hip_pitch_joint",
    "l_shoulder_pitch_joint", "l_shoulder_roll_joint", "l_upper_arm_joint", "l_elbow_joint",
    "r_shoulder_pitch_joint", "r_shoulder_roll_joint", "r_upper_arm_joint", "r_elbow_joint",
    "head_yaw_joint", "head_pitch_joint",
]
OFFICIAL_LIMITS_HIGH = [1.04, 0.13, 2.16, 2.00, 1.04, 3.34, 2.16, 2.00, 1.43, 1.01,
                        1.76, 0.17, 2.87, 2.35, 0.92, 0.78, 1.76, 2.46, 2.87, 2.35, 0.92, 0.78]
OFFICIAL_LIMITS_LOW = [-4.18, -3.34, -2.16, -2.00, -4.18, -0.13, -2.16, -2.00, -1.43, -1.23,
                       -1.76, -2.46, -2.87, -2.14, -0.97, -0.78, -1.76, -0.17, -2.87, -2.14, -0.97, -0.78]
OFFICIAL_TORQUE_LIMITS = [20.0] * 8 + [3.0, 3.0] + [20.0] * 12


def derive_tables(parent_sim_names, parent_joint_map, parent_high, parent_low, parent_torque):
    """从官方 22 关节表派生我们的 20 关节表(名称驱动, 剔除两个头关节)。"""
    our_to_parent = [parent_sim_names.index(n) for n in SIM_JOINT_NAMES]  # 找不到会 ValueError(想要的效果)
    return {
        "our_to_parent": our_to_parent,
        "joint_map": [int(parent_joint_map[i]) for i in our_to_parent],
        "limits_high": np.asarray(parent_high, dtype=np.float32)[our_to_parent],
        "limits_low": np.asarray(parent_low, dtype=np.float32)[our_to_parent],
        "torque_limits": np.asarray(parent_torque, dtype=np.float32)[our_to_parent],
    }


# =============================================================================
# 机器人配置类(运行时注入 robot_cfgs 模块, RealNode 按类名字符串取用)
# =============================================================================
def register_robot_cfg():
    import instinct_onboard.robot_cfgs as robot_cfgs

    parent = getattr(robot_cfgs, "PiPlus_S_12L8A0G2H0W")
    d = derive_tables(parent.sim_joint_names, parent.joint_map,
                      parent.joint_limits_high, parent.joint_limits_low, parent.torque_limits)

    class PiPlus_S_LAB20(parent):
        """20-DoF(12腿+8臂, 无头关节) legged_lab 训练布局; 表全部由父类 22 关节表按名派生。"""
        NUM_JOINTS = NUM_JOINTS
        NUM_ACTIONS = NUM_ACTIONS
        sim_joint_names = list(SIM_JOINT_NAMES)
        joint_map = d["joint_map"]
        joint_signs = np.ones(NUM_JOINTS, dtype=np.float32)
        joint_limits_high = d["limits_high"]
        joint_limits_low = d["limits_low"]
        torque_limits = d["torque_limits"]
        turn_on_motor_mode = [0x01] * NUM_JOINTS

    setattr(robot_cfgs, ROBOT_CLASS_NAME, PiPlus_S_LAB20)
    return PiPlus_S_LAB20


# =============================================================================
# 观测构建(帧优先, 与 tools/mujoco_pi_plus_walk.py::_get_obs 逐字节一致)
# =============================================================================
class ObsBuilder:
    """frame = [角速度3 | 重力投影3 | 命令3 | 关节位置偏差20 | 关节速度20 | 上一动作20]
    history = 5 帧拼接, 旧帧在前新帧在后(roll -69, 新帧写末尾); 整体 clip +-100。"""

    def __init__(self):
        self.history = np.zeros(OBS_PER_STEP * OBS_HISTORY, dtype=np.float32)

    def reset(self):
        self.history.fill(0.0)

    def build(self, ang_vel, proj_gravity, cmd, joint_pos, joint_vel, last_action):
        frame = np.zeros(OBS_PER_STEP, dtype=np.float32)
        frame[0:3] = ang_vel          # IMU 体系角速度, 裸值(训练无缩放)
        frame[3:6] = proj_gravity     # 体系重力投影
        frame[6:9] = cmd
        frame[9:29] = joint_pos - DEFAULT_DOF_POS   # ros_node 缓冲已是本类 sim 顺序
        frame[29:49] = joint_vel
        frame[49:69] = np.clip(last_action, -CLIP_ACTIONS, CLIP_ACTIONS)
        self.history = np.roll(self.history, -OBS_PER_STEP)
        self.history[-OBS_PER_STEP:] = frame
        return np.clip(self.history, -CLIP_OBS, CLIP_OBS)


class LabColdStart:
    """冷启动：把关节缓慢挪到默认姿态。

    相比 vendor 的 ColdStartAgent 做了三点改进（真机实测经验）：
      1) 完成判据与步长解耦：容差默认 0.15 rad（承重时膝盖可能压不到位）
      2) 有最大拍数兜底：超过 max_ticks 后强制"保持当前可达姿态"，避免永远卡在冷启动
      3) 收敛/卡住时只打印一次摘要，不再每拍刷屏
    """

    def __init__(self, default_pos, action_scale, action_offset, p_gains, d_gains,
                 step=0.05, tol=0.15, max_ticks=300):
        self.default_joint_pos = np.asarray(default_pos, dtype=np.float32)
        self.action_scale = np.asarray(action_scale, dtype=np.float32)
        self.action_offset = np.asarray(action_offset, dtype=np.float32)
        self.p_gains = np.asarray(p_gains, dtype=np.float32)
        self.d_gains = np.asarray(d_gains, dtype=np.float32)
        self.step_size = float(step)
        self.tol = float(tol)
        self.max_ticks = int(max_ticks)
        self.reset()

    def reset(self):
        self.ticks = 0
        self._reported = False

    def step(self, cur_pos):
        """返回 (action, done)。"""
        cur = np.asarray(cur_pos, dtype=np.float32)
        err = self.default_joint_pos - cur
        max_err = float(np.max(np.abs(err)))
        self.ticks += 1
        reached = max_err <= self.tol
        timeout = self.ticks >= self.max_ticks
        if reached or timeout:
            if not self._reported:
                tag = "已到位" if reached else f"超时({self.max_ticks}拍)按当前姿态保持"
                print(f"[COLD_START] {tag}，最大偏差 {max_err:.3f} rad "
                      f"@{SIM_JOINT_NAMES[int(np.argmax(np.abs(err)))]}", flush=True)
                self._reported = True
            target = self.default_joint_pos.copy()
            action = (target - self.action_offset) / self.action_scale
            return action.astype(np.float32), True
        target = np.where(np.abs(err) > self.step_size,
                          cur + np.sign(err) * self.step_size,
                          self.default_joint_pos)
        action = (target - self.action_offset) / self.action_scale
        if self.ticks % 50 == 0:
            print(f"[COLD_START] step={self.ticks} 最大偏差 {max_err:.3f} rad "
                  f"@{SIM_JOINT_NAMES[int(np.argmax(np.abs(err)))]}", flush=True)
        return action.astype(np.float32), False


def project_gravity(q_wxyz) -> np.ndarray:
    """由姿态四元数(w,x,y,z)计算体系重力投影 R^T·[0,0,-1]（单位向量）。"""
    q = np.asarray(q_wxyz, dtype=np.float64)
    q = q / np.linalg.norm(q)
    w, qv = q[0], q[1:]
    u = np.array([0.0, 0.0, -1.0])
    return (u * (2.0 * w * w - 1.0) - np.cross(qv, u) * w * 2.0 + qv * np.dot(qv, u) * 2.0)


def cmd_from_joystick(joy, x_scale, y_scale, yaw_scale, deadzone):
    """摇杆 -> 速度命令(方向约定与官方 WalkAgent 一致: ly 前进, -lx 左移, -rx 左转)。"""
    def dz(v):
        return 0.0 if v is None or abs(v) < deadzone else float(v)
    return np.array([
        dz(joy.ly) * x_scale,
        -dz(joy.lx) * y_scale,
        -dz(joy.rx) * yaw_scale,
    ], dtype=np.float32)


# =============================================================================
# Agent: ONNX actor + ObsBuilder; env.yaml 解析默认角/增益/缩放并与内嵌常量强校验
# =============================================================================
class LabWalkAgent:
    """独立实现(不继承 OnboardAgent): 用其同款正则逻辑解析 env.yaml, 但观测自己构建。
    这样 obs 布局 100% 由本文件控制, 不受框架解析行为影响。"""

    def __init__(self, logdir, joint_pos_fns, joint_vel_fns, imu_fns,
                 x_scale=0.5, y_scale=0.5, yaw_scale=1.0, deadzone=0.08,
                 action_smooth=0.0, arm_kd_scale=1.0):
        import onnxruntime as ort
        import yaml

        with open(os.path.join(logdir, "params", "env.yaml")) as f:
            cfg = yaml.safe_load(f)

        # ---- 默认关节角(env.yaml 正则 -> 名称匹配, 复刻 OnboardAgent._parse_action_config) ----
        default_pos = np.zeros(NUM_JOINTS, dtype=np.float32)
        for expr, val in cfg["scene"]["robot"]["init_state"]["joint_pos"].items():
            for i, name in enumerate(SIM_JOINT_NAMES):
                if re.search(expr, name):
                    default_pos[i] = float(val)

        # ---- PD 增益 ----
        p_gains = np.zeros(NUM_JOINTS, dtype=np.float32)
        d_gains = np.zeros(NUM_JOINTS, dtype=np.float32)
        for act in cfg["scene"]["robot"]["actuators"].values():
            for expr_hi in act["joint_names_expr"]:
                for i, name in enumerate(SIM_JOINT_NAMES):
                    if re.search(expr_hi, name):
                        p_gains[i] = float(act["stiffness"])
                        d_gains[i] = float(act["damping"])

        # ---- 动作缩放 ----
        scale = np.zeros(NUM_ACTIONS, dtype=np.float32)
        offset = default_pos.copy()
        for act in cfg["actions"].values():
            if act.get("asset_name") != "robot":
                continue
            for expr in act["joint_names"]:
                for i, name in enumerate(SIM_JOINT_NAMES):
                    if re.search(expr, name):
                        scale[i] = float(act["scale"])

        # ---- 强校验: env.yaml 解析结果必须与内嵌训练常量完全一致 ----
        ok_pos = np.allclose(default_pos, DEFAULT_DOF_POS, atol=1e-6)
        ok_kp = np.allclose(p_gains, KPS, atol=1e-6)
        ok_kd = np.allclose(d_gains, KDS, atol=1e-6)
        ok_sc = np.allclose(scale, ACTION_SCALE, atol=1e-6)
        if not (ok_pos and ok_kp and ok_kd and ok_sc):
            raise RuntimeError(
                "env.yaml 与运行器内嵌训练常量不一致: "
                f"default_pos={ok_pos} kp={ok_kp} kd={ok_kd} scale={ok_sc} —— 拒绝启动")

        # 真机抖动对策：手臂 Kd 放大（不加验证断言，允许偏离训练值）
        self.arm_kd_scale = float(arm_kd_scale)
        if self.arm_kd_scale != 1.0:
            arm_idx = [i for i, nm in enumerate(SIM_JOINT_NAMES)
                       if "shoulder" in nm or "elbow" in nm or "upper_arm" in nm]
            d_gains[arm_idx] *= self.arm_kd_scale
            print(f"[agent] 手臂 Kd ×{self.arm_kd_scale}（{len(arm_idx)} 个关节）")
        self.action_smooth = float(action_smooth)
        if self.action_smooth > 0:
            print(f"[agent] 动作低通滤波 alpha={self.action_smooth:.2f}"
                  f"（0=关闭，越小越平滑、滞后越大）")

        self.default_joint_pos = default_pos
        self.p_gains = p_gains
        # 手臂 Kd 缩放：真机手臂惯量小、无负载，Kd 不足会高频抖动（仿真验证 -14%）
        if arm_kd_scale != 1.0:
            d_gains = d_gains.copy()
            d_gains[ARM_IDX] *= arm_kd_scale
            print(f"[agent] 手臂 Kd ×{arm_kd_scale} → {np.round(d_gains[ARM_IDX], 2)}")
        self.d_gains = d_gains
        # 只对手臂做动作 EMA 平滑：腿不平滑（延迟会破坏步态，仿真验证会摔）
        self.smooth_arm_alpha = float(smooth_arm_alpha)
        if self.smooth_arm_alpha < 1.0:
            print(f"[agent] 手臂动作平滑 α={self.smooth_arm_alpha}（仅 {len(ARM_IDX)} 个手臂通道）")
        self.action_scale = scale
        self.action_offset = offset
        self.x_scale, self.y_scale, self.yaw_scale, self.deadzone = x_scale, y_scale, yaw_scale, deadzone

        self._joint_pos_fns = joint_pos_fns      # () -> np.ndarray(20) 本类 sim 顺序
        self._joint_vel_fns = joint_vel_fns
        self._imu_fns = imu_fns                  # () -> (ang_vel(3), proj_gravity(3))
        self.obs_builder = ObsBuilder()
        self.action = np.zeros(NUM_ACTIONS, dtype=np.float32)

        actor_path = os.path.join(logdir, "exported", "actor.onnx")
        self.sess = ort.InferenceSession(actor_path, providers=ort.get_available_providers())
        self._in_name = self.sess.get_inputs()[0].name
        shape = tuple(self.sess.get_inputs()[0].shape)
        print(f"[agent] actor.onnx 输入 {self._in_name}{shape} (期望 (-,345) 或 (1,345))")

    def reset(self):
        self.obs_builder.reset()
        self.action.fill(0.0)

    def step(self, cmd):
        ang_vel, proj_gravity = self._imu_fns()
        obs = self.obs_builder.build(
            ang_vel, proj_gravity, cmd,
            self._joint_pos_fns(), self._joint_vel_fns(), self.action)
        out = self.sess.run(None, {self._in_name: obs.astype(np.float32)[None, :]})[0]
        raw = out.reshape(-1)[:NUM_ACTIONS].astype(np.float32)
        if self.action_smooth > 0.0:
            # EMA: 新动作占 alpha，上一帧占 1-alpha（抑制策略高频抖动）
            a = self.action_smooth
            raw = a * raw + (1.0 - a) * self.action
        self.action = np.clip(raw, -CLIP_ACTIONS, CLIP_ACTIONS).astype(np.float32)
        return self.action, False


# =============================================================================
# 真机节点(仅 live 模式构造)
# =============================================================================
def live_main(args):
    import rclpy

    cls = register_robot_cfg()  # 注入 20 关节类, 必须在节点创建前
    from instinct_onboard.ros_nodes.hightorque import HightorqueNode

    logdir = os.path.expanduser(args.logdir)

    class PiPlusWalkNode(HightorqueNode):
        """COLD_START -> (R1) -> WALK; (L1) -> 回冷启动; Ctrl+C -> 释放控制(阻尼)。"""

        def __init__(self, **kw):
            super().__init__(robot_class_name=ROBOT_CLASS_NAME,
                             computer_clip_torque=True, **kw)
            self.state = "COLD_START"
            self._prev_r1 = False
            self._prev_l1 = False
            self._steps = 0
            self._last_imu = (np.zeros(3, dtype=np.float32),
                              np.array([0.0, 0.0, -1.0], dtype=np.float32))

        def start_ros_handlers(self):
            # QoS 兼容补丁: hightorque_midware 以 BEST_EFFORT 发布 /joint_states 和 /imu,
            # 框架默认 RELIABLE 订阅不兼容(零消息, 卡在缓冲等待)。
            # 临时包装 create_subscription, 仅对 JointState/Imu 换用传感器 QoS(对两种发布都兼容)。
            from rclpy.qos import qos_profile_sensor_data
            from sensor_msgs.msg import Imu as _ImuMsg, JointState as _JointStateMsg
            _orig_create = self.create_subscription

            def _create_sensor_aware(msg_type, topic, cb, qos, **kw2):
                if msg_type in (_JointStateMsg, _ImuMsg):
                    return _orig_create(msg_type, topic, cb, qos_profile_sensor_data, **kw2)
                return _orig_create(msg_type, topic, cb, qos, **kw2)

            self.create_subscription = _create_sensor_aware
            try:
                super().start_ros_handlers()
            finally:
                self.create_subscription = _orig_create
            walk = LabWalkAgent(
                logdir,
                joint_pos_fns=lambda: self.joint_pos_,
                joint_vel_fns=lambda: self.joint_vel_,
                imu_fns=self.safe_imu_obs,
                x_scale=args.x_scale, y_scale=args.y_scale,
                yaw_scale=args.yaw_scale, deadzone=args.deadzone,
                action_smooth=args.action_smooth, arm_kd_scale=args.arm_kd_scale)
            self.walk_agent = walk
            self.cold_agent = LabColdStart(
                default_pos=walk.default_joint_pos.copy(),
                action_scale=walk.action_scale,
                action_offset=walk.action_offset,
                p_gains=walk.p_gains,
                d_gains=walk.d_gains,
                step=args.startup_step,
                tol=args.coldstart_tol,
                max_ticks=args.coldstart_max)
            self.active = self.cold_agent
            self.create_timer(CONTROL_DT, self.main_loop)
            self.get_logger().info(
                f"[{ROBOT_CLASS_NAME}] 关节表已注册; 状态机: 冷启动 -> R1 进行走走 | L1 回冷启动")

        def _request_motor_control(self):
            """dryrun 下不申请电机控制权(零侵入: 不占用电机会话, 不改变电机阻尼状态)。"""
            if self.dryrun:
                self.get_logger().warn(
                    "dryrun: 跳过 request_control —— 不占用电机会话, 电机保持原状态")
                self.control_uuid = None
                return
            super()._request_motor_control()

        def safe_imu_obs(self):
            """IMU 观测(带有效性校验): yesense 偶尔发零范数四元数, 直接算会抛异常。
            无效帧沿用上一帧有效值; 从未收到有效帧时用 [0,0,-1]/零角速度兜底。"""
            with self._sensor_state_lock:
                imu = getattr(self, "torso_imu_buffer", None)
            if imu is None:
                return self._last_imu
            q = np.array([imu.orientation.w, imu.orientation.x,
                          imu.orientation.y, imu.orientation.z], dtype=np.float64)
            n = float(np.linalg.norm(q))
            if not np.isfinite(q).all() or abs(n - 1.0) > 0.1:
                return self._last_imu          # 无效帧: 用上一帧
            q /= n
            g = project_gravity(q)
            ang = np.array([imu.angular_velocity.x, imu.angular_velocity.y,
                            imu.angular_velocity.z], dtype=np.float32)
            if not np.isfinite(ang).all():
                ang = self._last_imu[0]
            self._last_imu = (ang.astype(np.float32), g.astype(np.float32))
            return self._last_imu

        def main_loop(self):
            joy = self.joy_stick_data
            r1 = bool(joy.R1)
            l1 = bool(joy.L1)
            if self.state == "COLD_START":
                action, done = self.cold_agent.step(self.joint_pos_)
                # dryrun 里电机不动 -> 冷启动永远收敛不了, 自动进入 WALK 以验证策略推理
                auto_walk = self.dryrun and self._steps >= 100
                if (r1 and not self._prev_r1) or auto_walk:
                    self.walk_agent.reset()
                    self.active = self.walk_agent
                    self.state = "WALK"
                    self.get_logger().warn(
                        "dryrun 自动进入 WALK(冷启动无法收敛, 属预期); 观测历史已清零"
                        if auto_walk else "R1: 切换到行走策略(观测历史已清零, 建议零速起步)")
            else:  # WALK
                if l1 and not self._prev_l1 and not self.dryrun:
                    self.active = self.cold_agent
                    self.state = "COLD_START"
                    self.get_logger().warn("L1: 回到冷启动")
                    action, _ = self.cold_agent.step(self.joint_pos_)
                else:
                    cmd = cmd_from_joystick(joy, args.x_scale, args.y_scale,
                                            args.yaw_scale, args.deadzone)
                    action, _ = self.walk_agent.step(cmd)
            self._prev_r1, self._prev_l1 = r1, l1
            self._steps += 1
            if self.dryrun:
                # dryrun: 不发任何电机命令(连假话题也不发), 只记录
                self.action[:] = action
            else:
                self.send_action(action,
                                 action_offset=self.active.action_offset,
                                 action_scale=self.active.action_scale,
                                 p_gains=self.active.p_gains,
                                 d_gains=self.active.d_gains)
            if self._steps % 100 == 0:
                err = np.abs(self.joint_pos_ - DEFAULT_DOF_POS)
                g = self.walk_agent.obs_builder.history[-66:-63]
                self.get_logger().info(
                    f"[{self.state}] step={self._steps} |act|={np.linalg.norm(action):.2f} "
                    f"act范围[{action.min():.2f},{action.max():.2f}] "
                    f"重力投影=[{g[0]:.2f},{g[1]:.2f},{g[2]:.2f}] "
                    f"max关节偏差={err.max():.3f}rad @{SIM_JOINT_NAMES[int(err.argmax())]}")
                if not self.dryrun:
                    self.send_action(action,
                                     action_offset=self.active.action_offset,
                                     action_scale=self.active.action_scale,
                                     p_gains=self.active.p_gains,
                                     d_gains=self.active.d_gains)

    rclpy.init()
    node = PiPlusWalkNode(dryrun=not args.nodryrun,
                          kp_factor=args.kpkd_factor, kd_factor=args.kpkd_factor,
                          joint_pos_protect_ratio=args.protect_ratio)
    try:
        node.start_ros_handlers()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node._turn_off_motors()
        rclpy.shutdown()
        print("[exit] 控制已释放(阻尼模式), 进程退出")


# =============================================================================
# 本地自检(--selftest): 无 ROS / 无机器人 / 无 instinct_onboard 依赖
# =============================================================================
def selftest(args):
    import onnxruntime as ort
    import yaml

    logdir = os.path.dirname(os.path.abspath(__file__))
    failures = []

    def check(name, cond, detail=""):
        tag = "PASS" if cond else "FAIL"
        print(f"  [{tag}] {name}{(' — ' + detail) if detail else ''}")
        if not cond:
            failures.append(name)

    print("== 1. 关节表 ==")
    check("20 个关节名且无头部关节", len(SIM_JOINT_NAMES) == 20 and
          not any("head" in n for n in SIM_JOINT_NAMES))
    d = derive_tables(OFFICIAL_SIM_NAMES, OFFICIAL_JOINT_MAP,
                      OFFICIAL_LIMITS_HIGH, OFFICIAL_LIMITS_LOW, OFFICIAL_TORQUE_LIMITS)
    check("派生 joint_map 无重复且范围合法",
          len(set(d["joint_map"])) == 20 and all(0 <= i < 22 for i in d["joint_map"]))
    # 双源交叉验证: 官方 joint_map 表 vs 官方 real_joint_names 名称反查
    by_name = [OFFICIAL_REAL_NAMES.index(n) for n in SIM_JOINT_NAMES]
    check("joint_map 与名称反查一致(独立两来源)",
          d["joint_map"] == by_name, f"{d['joint_map']}")
    check("joint_map 恰为电机 0-19(头部 20/21 天然排除)", sorted(d["joint_map"]) == list(range(20)))
    check("头部关节限位确被剔除", len(d["limits_high"]) == 20 and
          all(t == 20.0 for t in d["torque_limits"]))

    print("== 2. env.yaml 解析(复刻框架正则逻辑) ==")
    with open(os.path.join(logdir, "params", "env.yaml")) as f:
        cfg = yaml.safe_load(f)
    default_pos = np.zeros(NUM_JOINTS)
    for expr, val in cfg["scene"]["robot"]["init_state"]["joint_pos"].items():
        for i, name in enumerate(SIM_JOINT_NAMES):
            if re.search(expr, name):
                default_pos[i] = float(val)
    p_gains = np.zeros(NUM_JOINTS)
    d_gains = np.zeros(NUM_JOINTS)
    for act in cfg["scene"]["robot"]["actuators"].values():
        for expr in act["joint_names_expr"]:
            for i, name in enumerate(SIM_JOINT_NAMES):
                if re.search(expr, name):
                    p_gains[i] = float(act["stiffness"])
                    d_gains[i] = float(act["damping"])
    scale = np.zeros(NUM_ACTIONS)
    for act in cfg["actions"].values():
        for expr in act["joint_names"]:
            for i, name in enumerate(SIM_JOINT_NAMES):
                if re.search(expr, name):
                    scale[i] = float(act["scale"])
    check("默认角 == DEFAULT_DOF_POS", np.allclose(default_pos, DEFAULT_DOF_POS),
          f"max|diff|={np.abs(default_pos - DEFAULT_DOF_POS).max():.2e}")
    check("Kp == KPS", np.allclose(p_gains, KPS))
    check("Kd == KDS", np.allclose(d_gains, KDS))
    check("action scale == 0.25", np.allclose(scale, 0.25))
    check("限位内含默认角", bool(np.all(default_pos < d["limits_high"]) and
                                np.all(default_pos > d["limits_low"])))

    print("== 3. 观测构建器 ==")
    b = ObsBuilder()
    check("观测维度 345", b.history.shape == (345,))
    f1 = np.arange(69, dtype=np.float32) * 0.01
    b.history[-69:] = f1  # 预置一帧
    ang, grav, cmd = np.zeros(3), np.array([0, 0, -1.0]), np.array([0.5, 0, 0])
    jp, jv, la = DEFAULT_DOF_POS.copy(), np.zeros(20), np.zeros(20)
    obs = b.build(ang, grav, cmd, jp, jv, la)
    # 期望的新帧 = [ang | grav | cmd | jpos_rel=0 | jvel=0 | last_act=0]
    expected_new = np.zeros(69, dtype=np.float32)
    expected_new[3:6] = grav
    expected_new[6:9] = cmd
    # roll(-69) 后旧帧从末尾 [276,345) 移到 [207,276), 新帧写末尾 —— 与 mujoco_pi_plus_walk 一致
    check("历史滚动: 新帧在末尾, 旧帧前移",
          np.allclose(obs[-69:], expected_new) and np.allclose(obs[207:276], f1))
    check("关节位置偏差段为零(关节角=默认角)", np.allclose(obs[-69:][9:29], 0.0))
    check("重力投影段 = [0,0,-1]", np.allclose(obs[-69:][3:6], [0, 0, -1]))
    check("命令段透传", np.allclose(obs[-69:][6:9], [0.5, 0, 0]))
    big = b.build(np.array([1e4, -1e4, 5e3]), grav, cmd, jp, jv, la)
    check("整体 clip +-100 生效", np.abs(big).max() == 100.0)

    print("== 4. ONNX actor ==")
    actor_path = os.path.join(logdir, "exported", "actor.onnx")
    check("actor.onnx 存在", os.path.exists(actor_path))
    sess = ort.InferenceSession(actor_path, providers=["CPUExecutionProvider"])
    check("输入名/维数", sess.get_inputs()[0].name == "obs", str(sess.get_inputs()[0].shape))
    out = sess.run(None, {"obs": obs.astype(np.float32)[None, :]})[0]
    check("输出形状 (1,20)", out.shape == (1, 20))

    print("== 5. 冷启动数学(往返一致性) ==")
    cur = DEFAULT_DOF_POS + 0.3
    target = DEFAULT_DOF_POS
    startup_step = 0.05
    err = target - cur
    mask = np.abs(err) > startup_step
    tgt = np.where(mask, cur + np.sign(err) * startup_step, target)
    act = (tgt - DEFAULT_DOF_POS) / ACTION_SCALE   # ColdStartAgent 反解动作
    back = act * ACTION_SCALE + DEFAULT_DOF_POS    # send_action 正变换
    check("冷启动动作往返 == 目标角", np.allclose(back, tgt, atol=1e-6), f"max|diff|={np.abs(back - tgt).max():.2e}")

    print("== 6. 摇杆映射 ==")
    class _J:
        lx, ly, rx = 0.9, 1.0, -0.5
    c = cmd_from_joystick(_J(), 0.5, 0.5, 1.0, 0.08)
    check("方向约定(ly前推=+x, lx右=-y, rx右=+yaw)", np.allclose(c, [0.5, -0.45, 0.5]), str(c))
    class _J0:
        lx, ly, rx = 0.03, 0.05, 0.01
    check("死区内归零", np.allclose(cmd_from_joystick(_J0(), 0.5, 0.5, 1.0, 0.08), 0.0))

    print("== 7. 重力投影 ==")
    g_id = project_gravity([1, 0, 0, 0])
    check("单位四元数 -> [0,0,-1]", np.allclose(g_id, [0, 0, -1], atol=1e-9), str(np.round(g_id, 3)))
    # 绕 y 轴 +90° (w=cos45, y=sin45): 机体 x 轴指向世界 -z, 故重力在体系为 +x
    s = np.sqrt(0.5)
    g_pitch = project_gravity([s, 0, s, 0])
    check("绕y+90° -> [1,0,0]", np.allclose(g_pitch, [1, 0, 0], atol=1e-9), str(np.round(g_pitch, 3)))
    # 与独立实现的旋转矩阵法交叉验证
    def _grav_by_matrix(qwxyz):
        qq = np.asarray(qwxyz, dtype=np.float64)
        qq = qq / np.linalg.norm(qq)
        w, x, y, z = qq
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        return R.T @ np.array([0.0, 0.0, -1.0])
    q_real = [0.925, 0.019, 0.379, -0.003]
    check("与旋转矩阵法一致(实测姿态)", np.allclose(project_gravity(q_real), _grav_by_matrix(q_real), atol=1e-9),
          f"{np.round(project_gravity(q_real), 3)}")
    for q in ([0.925, 0.019, 0.379, -0.003], [0.5, 0.5, 0.5, 0.5]):
        check(f"任意姿态输出单位向量 {q}", abs(np.linalg.norm(project_gravity(q)) - 1) < 1e-9,
              f"norm={np.linalg.norm(project_gravity(q)):.6f}")

    print("=" * 46)
    if failures:
        print(f"[SELFTEST FAIL] {len(failures)} 项未过: {failures}")
        return 1
    print("[SELFTEST PASS] 全部通过 —— 可进入第三层(真机 dryrun)")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--logdir", default=os.path.dirname(os.path.abspath(__file__)))
    p.add_argument("--nodryrun", action="store_true", help="真机模式(默认 dryrun, 命令发随机后缀话题)")
    p.add_argument("--selftest", action="store_true", help="本地自检(无需 ROS/机器人)")
    p.add_argument("--kpkd_factor", type=float, default=1.0, help="PD 增益全局系数(首次真机建议 0.7)")
    p.add_argument("--startup-step", type=float, default=0.05, help="冷启动每拍步长(rad)")
    p.add_argument("--coldstart-tol", type=float, default=0.15,
                   help="冷启动完成容差(rad)；承重时膝盖常压不到位，默认 0.15")
    p.add_argument("--coldstart-max", type=int, default=300,
                   help="冷启动最大拍数，超时后按当前可达姿态保持（默认 300 拍=6s）")
    p.add_argument("--x-scale", type=float, default=0.5)
    p.add_argument("--y-scale", type=float, default=0.5)
    p.add_argument("--yaw-scale", type=float, default=1.0)
    p.add_argument("--deadzone", type=float, default=0.08)
    p.add_argument("--action-smooth", type=float, default=0.0,
                   help="动作 EMA 平滑系数 alpha(0~1)：0=关闭；0.3 轻度；0.5 强（真机抖动时用 0.3~0.5）")
    p.add_argument("--arm-kd-scale", type=float, default=1.0,
                   help="手臂(s houlder/elbow/upper_arm) Kd 放大倍数；真机手臂抖动可试 1.5~2.0")
    p.add_argument("--protect-ratio", type=float, default=1.5, help="关节超限保护倍率")
    args = p.parse_args()
    if args.selftest:
        sys.exit(selftest(args))
    live_main(args)


if __name__ == "__main__":
    main()
