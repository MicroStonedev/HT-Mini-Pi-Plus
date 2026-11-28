# deploy_piplus_walk 部署包使用说明

> 内容：legged_lab AMP 自训行走策略（15000 iter）→ Mini Pi+ 真机（Jetson / ROS2 Foxy / instinct_onboard 框架）
> 版本：2026-11-06 · 配套分析见 `docs/真机部署分析_instinct_onboard.md`
> 原则：**零侵入** —— 不修改 instinct_onboard 官方仓库任何文件；回滚 = 停进程 + 删本目录

## 一、包内容

| 文件 | 作用 | 校验状态 |
|---|---|---|
| `exported/actor.onnx` | 策略（TorchScript 转换，动态 batch） | 与 policy.pt 工作范围数值等价（误差 5.7e-6） |
| `params/env.yaml` | 训练环境配置快照（默认角/KPS/KDS/scale） | 与运行器内嵌常量强一致（启动时断言） |
| `run_piplus_walk.py` | 运行器：20 关节子类 + 帧优先观测 Agent + 冷启动状态机 | `--selftest` 23 项全过 |

关键参数（与训练逐字对齐）：控制 50Hz（dt 0.005 × decimation 4）· 观测 345 = 69×5 帧优先历史 ·
裸值无缩放 · clip ±100 · action×0.25 + 默认角 · Kp[80,80,80,80,60,60,30×4]×2 / Kd[1.1×4,1.2×2,0.6×4]×2 ·
默认角 [hip_pitch −0.25, calf 0.65, ankle_pitch −0.4, elbow −1.2, shoulder_roll ±0.2]

## 二、上真机（scp 传输）

```bash
scp -r deploy_piplus_walk nvidia@192.168.150.55:~/   # 地址按现场网段调整
# 密码见随机附带说明，勿写入仓库；建议在路由器给机器人 MAC 绑定静态 IP
```

## 三、验收阶梯（每层通过才进下一层，禁止跳级）

**第 3 层 · 真机 dryrun（机器人可不上电站立，需 midware 在跑）**
```bash
ssh nvidia@192.168.150.55   # 密码同上
conda activate instinct_venv
rosenv foxy && source /opt/ros/foxy/setup.bash
python run_piplus_walk.py --selftest     # 先在真机上再自检一遍(交叉环境)
python run_piplus_walk.py                # dryrun: 命令发到 *_dryrun_* 随机话题, 物理隔离
```
观察点：关节表注册日志、actor.onnx 输入 [batch,345]、`[COLD_START] step=... max关节偏差` 每秒刷新、
摇杆推动时命令变化。`ros2 topic echo /raw_actions` 应看到 20 维动作流。
退出：Ctrl+C → 自动 release_control（阻尼模式）。

**第 4 层 · 关节映射静态核对（吊装下、STANDBY）**
- 运行 dryrun，手动轻掰每个关节看 `joint_pos_` 日志对应通道是否正确变化（20 个逐一过）
- 与官方 `scripts/verify_joint_order.py` 输出对照
- 确认 joint_signs：关节角为正的方向与我们 URDF 一致（正负号错是摔机头号原因）

**第 5 层 · 上电吊装**
前置：吊装架承重、急停在手边、周围清空、电池电压正常、STANDBY 模式。
```bash
python run_piplus_walk.py --nodryrun --kpkd_factor 0.7
```
冷启动缓动到位（ joints 到默认角，幅度小、每拍 0.05 rad）→ 观察 30 秒无异常 → 按 **R1** 进入行走策略
（摇杆保持居中 = 零速站立）。观察：是否站稳、关节是否有异响、日志 max关节偏差是否收敛。

**第 6 层 · 落地保守步态**
吊装验证通过后落地：零速站立 1 分钟 → 左摇杆轻推（x≈0.1）→ 逐步加大到 0.5。
任何异常立即 L1 回冷启动 或 急停。

**回滚**：Ctrl+C 退出（自动阻尼释放）→ `rm -rf ~/deploy_piplus_walk`。官方 BFM 栈不受任何影响。

## 四、操作速查

| 操作 | 方式 |
|---|---|
| 进入行走 | **R1**（冷启动到位后；观测历史清零，务必零速起步） |
| 回冷启动 | **L1** |
| 前后/左右/转向 | 左摇杆 Y/X、右摇杆 X（死区 0.08，幅度×0.5/0.5/1.0） |
| 退出 | Ctrl+C（自动释放控制为阻尼模式） |
| PD 保守系数 | `--kpkd_factor 0.7`（首次上机必带，官方 BFM 同款做法） |

## 五、已知风险与开放问题

1. **真机力矩限 20 N·m**（官方表）< 我们训练 URDF 腿部 effort 30 —— 框架会做反向力矩裁剪，行为偏保守，
   预期可用；若站不稳优先排查此项。
2. **头部 2 关节**（head_yaw/pitch，电机 20/21）不在我们的控制指令集内（`motor_ids` 只含 0-19）。
   控制会话对其的影响 → 问高擎（预期：保持 midware 默认行为）。
3. **joint_signs 全 +1 是推定**（同为高擎 URDF 家族），第 4 层静态核对必须逐一确认。
4. **IMU 安装朝向**：框架 `_get_imu_state_obs` 输出体系值，与我们训练一致的前提是 IMU 安装与官方 BFM
   栈同向 —— 拿真机日志与 MuJoCo 仿真遥测对比验证（静止时 gravity ≈ [0,0,−1]）。
5. 训练含域随机化（增益×0.75–1.25、摩擦×0.5–1.5、质心±3cm、间隔推扰），PD/摩擦小偏差在包络内。

## 六、故障排查

| 现象 | 首查 |
|---|---|
| `Service request_control not available` | hightorque_midware 没跑：`ros2 launch hightorque_bringup pi_plus_orin.launch.py` |
| `env.yaml 与内嵌常量不一致` | env.yaml 被改动 —— 用 git 版本覆盖 |
| 关节猛跳一下 | joint_map/signs 错 → 停止，回第 4 层核对 |
| 站立发抖 | `--kpkd_factor 0.7`；仍抖 → 降 `--startup-step`，查 IMU 方向 |
| 缓慢瘫软 | 力矩裁剪过强（见风险 1），或电池电压不足 |

---

## 七、真机实测踩到的新坑（2026-11-08 补充）

### 坑 A：ROS1 / ROS2 双栈争抢通信板（最致命）
**症状**：ROS2 midware 卡在 `error_run_state = 0`，读不到电机；反复 `SerialException ... (device disconnected?)` 后段错误（exit -11）；`/joint_states` 零消息。
**根因**：桌面自启动 `~/.config/autostart/sim2real.sh.desktop` 会拉起 ROS1 官方栈（`roslaunch sim2real_master pi_plus_orin.launch`）。当 IMU 打不开时 `sim2real_master_node` 段错误进入崩溃循环，但其 `lr_control_node` **持续独占 ttyACM0-6**，ROS2 栈抢不到通信板。
**检查**：`sudo fuser -v /dev/ttyACM0`，若同时出现 `sim2real_master` 与 `hightorque_midw` 即是此坑。
**解决**：停掉 ROS1 栈（`pkill -f roslaunch; pkill -f lr_control; pkill -f rosmaster`），再启 ROS2 bringup。恢复官方栈：`roslaunch sim2real_master pi_plus_orin.launch`。

### 坑 B：换电池后串口枚举顺序改变
**症状**：`yesense_imu_node: Unable to open serial port: /dev/ttyUSB0`（IMU 变成 `/dev/ttyUSB1`）。
**解决**：冷启动（长按电源键关机 → 断开电池 10 秒 → 接回 → 开机）恢复枚举顺序。若长期存在，建议加 udev 规则按 CP2102N 序列号固定符号链接。

### 坑 C：通信板固件挂死
**症状**：USB 枚举正常（7 个 ttyACM），但协议查询无响应（读不到 CANboard 版本）。
**解决**：`sudo bash /USB_RES.sh`（高擎自带，GPIO PX.07 硬件复位）；无效则必须冷启动。

### 坑 D：joy_linux_node 句柄失效
**症状**：`/dev/input/js0` 存在且 `joy_node` 打印 "Opened joystick"，但 `/joy` 零消息。
**验证**：可直接读设备确认硬件是否在发数据（6 秒应有若干事件包）。
**解决**：`kill joy_linux_node` 后重启该节点即可（重新打开设备句柄）。

### 坑 E：IMU 偶发零范数四元数
**症状**：策略推理时抛 `ZeroDivisionError: as_rotation_matrix ... zero norm`（vendor 的 `quat_rotate_inverse` 不做校验）。
**解决**：运行器已内置 `safe_imu_obs`：四元数模长偏离 1 超过 0.1 即判为无效帧，沿用上一帧有效值。

### 坑 F：dryrun 仍然申请了电机控制权
**症状**：dryrun 日志出现 `Motor control granted: UUID=...`，电机被切到阻尼态。
**原因**：`HightorqueNode.start_ros_handlers()` 末尾无条件调用 `_request_motor_control()`。
**解决**：运行器已重写该方法——dryrun 下跳过申请（零侵入）；dryrun 下也不发任何电机命令（`send_action` 调用被跳过）。

## 八、dryrun 验收记录（2026-11-08 实测通过）

```
Requesting control for 20 motors: [0..19]      ← 均可在真机复现（--nodryrun 才有）
[agent] actor.onnx 输入 obs('batch', 345)
[WALK] step=2500 |act|=6.19 act范围[-1.94,2.42]
       重力投影=[0.70,-0.03,-0.71] max关节偏差=3.215rad @l_elbow_joint
```

- `/joint_states` 真实角度（454 Hz）、`/imu`（47 Hz）、`/joy`（20 Hz）三路数据齐全
- 关节映射端到端验证：sim 索引 9 = `l_elbow_joint`，冷启动日志报 2.015 rad，与 `/joint_states` 实测 2.015 一致
- 电机状态 `22 idle, 0 occupied, 0 fault`（硬件健康）
- 重力投影为**单位向量**且与旋转矩阵法独立交叉验证一致；坐姿躯干后仰约 45°，故不是 [0,0,-1]（绝对判据需直立/吊装时再做）

---

## 九、关节符号（joint_signs）验证结果（2026-11-12 实测）

**背景**：厂商 `joints.yaml` 里的 `direction` 数组并非全 +1（如 `l_calf = -1`、`l_hip_pitch = +1`），
而 ROS2 框架 `robot_cfgs.py` 的 `joint_signs` 全为 +1。必须确认 midware 是否已在
`/joint_states` 输出时应用了 `direction`，否则我们的表会把关节往反方向推。

**方法**：让关节走到机械极限（绝对锚点），对照 URDF 约定判读。

| 关节 | vendor direction | URDF 约定 | 实测 | 判定 |
|---|---|---|---|---|
| `l_calf` | **−1** | 伸直≈0 ~ 负、屈膝=正（限位 ±2.49） | 蹬直 **−0.87**，弯到底 **+1.74** | ✅ 符合 URDF 约定 |
| `l_hip_pitch` | **+1** | 中立≈0、屈髋（抬腿）=负（限位 −3.12~+2.94） | 抬高 **−1.62**，放下 **+0.04** | ✅ 符合 URDF 约定 |

**结论**：midware 已在 `/joint_states` 中应用 `direction`，因此运行器的 `joint_signs = 全 +1`
**成立**（无需逐关节加符号）。两个被选中的关节恰好覆盖 `direction = −1` 与 `+1` 两种情形。

**证据文件**：`robot_snapshot/sign_test.csv`、`robot_snapshot/sign_test2.csv`（10Hz 连续录制）
