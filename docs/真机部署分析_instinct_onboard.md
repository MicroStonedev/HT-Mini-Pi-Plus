# 真机部署分析：instinct_onboard 框架 × 我们的 AMP 行走策略

> 侦察时间：2026-11-06（全程只读，未在真机写入/修改/重启任何东西）
> 侦察工具：`tools/robot_ssh.py`（paramiko 密码认证，逐条只读命令）
> 真机：nvidia@192.168.150.55（Jetson，Ubuntu 20.04，L4T 5.10.216-tegra，MAC 90:DE:80:33:47:62）

---

## 一、结论（TL;DR）

**我们的策略可以部署，且不需要动真机上官方仓库的任何一行代码。** 部署包是"四件套"（ONNX 模型 + env.yaml + 20 关节子类 + 运行器脚本），全部在我们本地构建，装进一个独立目录，用官方框架的公开接口运行。

但有一个**必须绕开的陷阱**：官方 `WalkAgent` 的观测历史堆叠顺序与我们训练时的布局不同（5.2 节），直接套用会把乱码喂给策略。解法是自定义 Agent（把我们在 MuJoCo 里已验证过的观测构建代码原样移植）。

---

## 二、真机栈盘点（侦察所见）

### 2.1 硬件与系统

| 项 | 值 | 依据 |
|---|---|---|
| 机载电脑 | **NVIDIA Jetson Orin**（不是此前以为的 RK3588） | `uname -a` = 5.10.216-tegra aarch64；账号 nvidia |
| 系统 | Ubuntu 20.04 (L4T/JetPack 5.x) | SSH banner OpenSSH 8.2p1 |
| ROS | **ROS2 Foxy**（另有 ROS1 catkin 目录但主栈是 Foxy） | README、ros2_ws、rosenv foxy |
| 网卡 | 深圳世纪信阳 WiFi 模组（板载 M.2） | MAC OUI 90:DE:80 |
| 开放端口 | 仅 22（无 ADB/VNC/rosbridge） | 端口扫描 |

### 2.2 部署框架 instinct_onboard（/home/nvidia/CYP/Projects/instinct_onboard）

两条技术线并存：

- **BFM 线**（高擎自研运动大模型）：z encoder + BFM actor + 参考动作 pkl，跑 `piplus_bfm.py`，输入 616 维（22DoF）。**与我们无关**。
- **RL Agent 线**（通用 RL 策略部署）：`OnboardAgent` 基类 + `WalkAgent`/`ParkourAgent`/`TrackingAgent` 等，**这是我们走的路**。

### 2.3 硬件抽象架构（ARCHITECTURE.txt + ros_nodes/）

```
我们的运行器脚本（Agent + 节点子类，全部在我们自己的文件里）
        │  send_action(action, offset, scale, kp, kd)
        ▼
HightorqueNode（官方 ros_nodes/hightorque.py）
  ├─ 订阅 /joint_states（200Hz 节流回调，real→sim 重排 ×joint_signs）
  ├─ 订阅 torso IMU → 角速度/重力投影观测
  ├─ 发布 /control_command（位置目标 + kp/kd，PD 在电机侧执行）
  └─ 服务 /request_control /release_control（UUID 控制会话）
        ▼
hightorque_midware（motor_manager）→ CAN 总线 → 电机
```

关键点：**PD 控制在电机固件里跑**，脚本只发位置目标和增益；脚本侧有"反向力矩裁剪"（把位置目标限制在力矩可达范围）。

### 2.4 机器人本体：22 自由度 = 12 腿 + 8 臂 + 2 头

`PiPlus_S_12L8A0G2H0W`（robot_cfgs.py:628）：
- **"2H" 是头部关节**（head_yaw + head_pitch），不是手爪
- 我们训练的是 **20 关节**（12 腿 + 8 臂，无头）→ 头部 2 关节在我们的策略控制范围之外
- 其"策略侧关节顺序"（sim_joint_names）：右臂4 → 左臂4 → 头2 → 右腿6 → 左腿6（HT_BFM 训练顺序）
- 真机电机侧顺序（real_joint_names）：左踝→左小腿→…→左臂→右臂→头（midware 的 /joint_states 顺序）
- 两套顺序靠 `joint_map[]`（索引重排）+ `joint_signs[]`（方向 ±1）桥接

---

## 三、官方部署包格式（黄金样例：/home/nvidia/cjh/）

现成样例结构（cjh 工程师的 G1 策略部署）：

```
logdir/
├── params/
│   └── env.yaml            ← 完整 IsaacLab 环境配置 dump（~900 行）
└── exported/
    ├── actor.onnx          ← 策略 ONNX（825KB）
    └── policy_normalizer.npz ← 观测归一化统计（可选，5.9KB）
```

`OnboardAgent._parse_action_config()` 从 env.yaml 读：
- `scene.robot.init_state.joint_pos` → 默认关节角（观测的 joint_pos_rel 基准 + 动作偏移）
- `scene.robot.actuators.*.stiffness/damping` → **PD 增益（逐关节名称正则匹配）**
- `actions.*.scale / offset / use_default_offset` → 动作缩放与偏移

`_parse_obs_config()` 从 env.yaml 的 `observations.policy` 读观测项（func/clip/scale/history_length）。

**即：env.yaml 就是训练环境的"配置快照"，框架据此在真机上复刻 IsaacLab 的观测-动作管线。**

---

## 四、兼容性对照（我们的策略 vs 框架能力）

| 维度 | 我们（legged_lab 训练） | 框架支持 | 结论 |
|---|---|---|---|
| 控制频率 | 20ms / 50Hz（sim dt0.005×decimation4） | 定时器主循环，周期可配 | ✓ |
| 观测项 | 角速度×0.25、重力投影、速度命令、关节位置偏差、关节速度×0.05、上一动作 | imu_ang_vel / projected_gravity / generated_commands / joint_pos_rel / joint_vel_rel / last_action 全部内置 | ✓ 六项一一对应 |
| 动作语义 | action×0.25 + default_dof_pos，clip ±100 | action×scale + offset，力矩反向裁剪 | ✓ |
| PD | Kp[80,80,80,80,60,60,30×4]×2 / Kd[1.1×4,1.2×2,0.6×4]×2 | env.yaml 逐关节 stiffness/damping + kp/kd_factor + clip(500/10) | ✓ |
| 模型格式 | TorchScript policy.pt | **ONNX actor.onnx** | 需转换（本地 torch 2.14 可做） |
| 观测归一化 | 已烘焙进 policy.pt（MuJoCo 直喂裸观测可走 → 证明） | npz 可选加载 | 不需要 npz ✓ |
| 关节数 | 20 | 框架现成类是 22/23 | 需自定义子类 |
| 关节顺序 | 我们 Isaac 顺序 | 框架类是 HT_BFM 顺序 | 需自定义子类 |

## 五、三个必须处理的差异

### 5.1 关节数与顺序（22 vs 20；HT_BFM 顺序 vs 我们顺序）

框架按"每个机器人变体一个 cfg 类"设计，且运行器脚本可以**在自己的文件里定义子类**（piplus_parkour.py 就是这么用 robot_cfgs 的）——零侵入。

我们需要的子类（在部署包自己的脚本里）：

```python
class PiPlus_S_20Dof_LAB(PiPlus_S_12L8A0G2H0W):
    NUM_JOINTS = 20
    NUM_ACTIONS = 20
    sim_joint_names = [...]   # ← 我们 legged_lab Isaac 训练顺序的 20 个关节名
                              #   （tools/mujoco_pi_plus_walk.py 里已有确切清单）
    joint_map = [...]         # ← 每个我们顺序的关节 → real_joint_names 索引
                              #   （从官方 22 关节表中剔除 head 两行即可）
    joint_signs = np.ones(20) # 方向待静态核对（同为高擎 URDF，大概率全 +1）
```

official 22 关节表已侦察到（见 2.4），剔除 head_yaw/head_pitch 两行、按我们的顺序重排即得。

### 5.2 【致命陷阱】观测历史堆叠顺序

- **官方 WalkAgent 布局**（cjh 样例）：每项观测各自的历史环形缓冲，最后按"项"拼接 →
  `[angvel×5帧, gravity×5帧, cmd×5帧, jpos×5帧, jvel×5帧, act×5帧]`（项优先）
- **我们训练布局**：每帧 69 维整体入历史，按"帧"拼接 →
  `[第t帧69维, 第t-1帧69维, …, 第t-4帧69维]`（帧优先，69 = 3+3+3+20+20+20）

**同样 345 维，元素排列完全不同。** 直接把 history_length=5 填进 env.yaml 用官方 WalkAgent，策略收到的是乱序观测，上机必摔。

**解法**：自定义 Agent（部署包内，继承 OnboardAgent），`_get_observation()` 用我们自己的帧优先构建——这段代码在 `tools/mujoco_pi_plus_walk.py` 已存在且经过 MuJoCo 实测验证（0.45 m/s），原样移植，只把数据源从 MuJoCo 状态换成 ros_node 缓冲区。这反而更安全：**观测构建代码与 MuJoCo 验证版逐字节一致，引入差异的面最小。**

### 5.3 模型格式：TorchScript → ONNX

本地转换（torch 2.14 CPU 已装）：

```python
import torch
policy = torch.jit.load("results/checkpoints/policy.pt")
policy.eval()
dummy = torch.zeros(1, 345)
torch.onnx.export(policy, dummy, "deploy/exported/actor.onnx",
                  opset_version=17, input_names=["obs"], output_names=["action"])
```

**必须做数值一致性校验**：随机 1000 组 345 维输入，TorchScript 与 ONNX 输出最大误差 < 1e-5 才放行（MLP[512,256,128]+ELU 理论上无损）。

---

## 六、部署包蓝图（四件套，全部本地构建）

```
deploy_piplus_walk/                ← 打包 scp 到真机 ~/（独立目录，不碰官方仓库）
├── run_piplus_walk.py             ← 运行器：robot cfg 子类 + 自定义 Agent + 主循环 + 手柄状态机
│                                     （骨架抄 scripts/piplus_parkour.py：ColdStart→Walk 切换、
│                                       默认 dryrun、--kpkd_factor、R1 切换策略）
├── params/env.yaml                ← 手工最小化版（见下）
├── exported/actor.onnx            ← policy.pt 转换 + 数值校验
└── README_DEPLOY.md               ← 验收流程 + 回滚方法（删目录即回滚）
```

env.yaml 只需包含解析器真正读的段（不追求和官方 900 行一样全）：

```yaml
sim: {dt: 0.005, decimation: 4}          # → 主循环 20ms/50Hz
scene.robot.init_state.joint_pos:        # 我们训练的默认角（pi_plus.py asset 原值）
  .*_hip_pitch_joint: -0.25
  .*_calf_joint: 0.65
  .*_ankle_pitch_joint: -0.4
  .*_elbow_joint: -1.2
  l_shoulder_roll_joint: 0.2 / r: -0.2 …
scene.robot.actuators:                   # 我们训练的 KPS/KDS（名称正则逐关节）
actions.joint_pos: {scale: 0.25, use_default_offset: true}
observations.policy: 六项 + 各自 scale/clip —— 注意：history 由自定义 Agent 自己管，
                                              env.yaml 里不放 history（防御性：避免歧义）
```

各字段原值出处：`third_party/.../assets/hightorque/pi_plus.py`（init_state/actuators）、`tools/mujoco_pi_plus_walk.py`（obs 构建/scale/clip/关节顺序）、我们 KPS/KDS 常量。

---

## 七、安全机制盘点（框架自带 + 我们附加）

| 层 | 机制 | 说明 |
|---|---|---|
| 官方 | dryrun 默认开启 | 不 --nodryrun 不发电机指令 |
| 官方 | 控制会话 UUID | request/release_control，独占控制权 |
| 官方 | kp_clip=500 / kd_clip=10 | 增益上限保护 |
| 官方 | 反向力矩裁剪 | 位置目标限制在力矩可达范围 |
| 官方 | joint_pos_protect_ratio=1.5 | 关节超限×1.5 自动停机 |
| 官方 | NaN 检查 | 动作含 NaN 拒发 |
| 官方 | ColdStartAgent 缓动 | startup_step_size 逐拍逼近默认角 |
| 我们 | kpkd_factor 保守起步 | 首次真机 0.7（官方 BFM 同款做法） |
| 我们 | 首测吊装 | STANDBY 状态下吊装架空验证 |

## 八、验收流程（分层递进，每层通过才进下一层）

1. **本地**：ONNX 数值校验（1000 组随机输入 vs TorchScript）→ 全绿才出门
2. **本地**：deploy 包在本地 Python 干跑 run_piplus_walk.py --dryrun（无 ROS 时 mock ros_node）确认无 import/逻辑错误
3. **真机 dryrun**：scp 上去，`--dryrun` 跑通：obs 维度=345、各帧数值合理（关节角=实际反馈）、action 维度=20、发布 /raw_actions 可见
4. **关节映射静态核对**：对照官方 `verify_joint_order.py` / `check_piplus_sim_real_contract.py` 的输出，人工确认我们 20 关节表（joint_map/signs）逐关节正确
5. **上电吊装**：STANDBY 模式 + 吊装架，kpkd_factor 0.7，观察目标角轨迹（先不放手）
6. **落地保守步态**：原地站立（零速命令）→ 前进 0.1 m/s 档 → 逐步放开
7. 回滚 = 杀进程 + release_control + 删 deploy 目录，官方栈不受任何影响

## 九、开放问题（拜访/微信问高擎，按优先级）

1. **头部 2 关节**在我们的控制会话里如何处置——保持 midware 默认？会不会因无指令而掉电点头？
2. joint_signs：我们的 URDF 与真机电机方向是否全部同号（静态核对后仍建议口头确认）
3. IMU 坐标系约定：`imu_ang_vel` 是否已转到与 Isaac base 系一致（官方代码看着是，确认一下安装朝向补偿）
4. 真机 pd.yaml / 电机侧增益上限（我们 Kp=80 是否在电机允许范围内——kp_clip=500 是框架侧，电机固件侧限值未知）
5. 建议观摩一次官方 BFM 栈完整上电流程（手柄两次 RB 的细节）

## 十、与既有材料的关系

- 拜访清单 C 类问题大半已被本次侦察回答（ROS 版本=Foxy、板卡=Jetson、部署目录结构、策略格式=ONNX）——剩余待问项见第九节
- 面试手册可加一节"部署框架分析"素材（观测管线复刻、反向力矩裁剪、控制会话）
- 云端 run1 的 params/env.yaml 若还能取到（实例若未释放），可与我们的手工 env.yaml 对拍降低风险；取不到则以本报告第四节对照表为准

---

## 附：本次侦察执行记录（全部只读）

uname/ls/find/cat/grep/sed head/wc，涉及路径：`/home/nvidia/CYP/Projects/instinct_onboard/**`、`/home/nvidia/cjh/params/env.yaml`（读）、robot_cfgs.py、agents/*.py、ros_nodes/base.py、hightorque.py（结构 grep）、scripts/ 目录、docs/*.md。未写入、未修改、未重启任何服务。
