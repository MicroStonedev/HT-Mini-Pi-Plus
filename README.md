# 让强化学习策略走上真机

**Mini Pi+ 人形机器人运动控制与 Sim2Real 实践**

清华 SIGS 人工智能创新设计课程 · 第七组 · 企业合作课题（高擎机电 × 群核科技）· 2026.11

一份在 Isaac Lab 里训练出来的行走策略，不改权重、不重新训练，依次穿过另一个物理引擎和一台真实的 20 关节人形机器人。这个仓库记录整条链路、每一步的验证方式，以及途中查出的一个不报错的接口错误。

---

## 结果

真机七项验收指标全部通过：

| 指标 | 结果 | 测量方式 |
|---|---|---|
| 冷启动 | **5 / 5** | 每次冷启动后行走 2 m，重复 5 次 |
| 连续行走 | **> 120 s** | 单次连续运行，现场计时 |
| 3 m 直线偏移 | **+3.3 cm** | 3 次有符号偏移平均（绝对均值 4.0 cm） |
| 90° 转向误差 | **+0.93°** | 静止读 IMU 偏航，转向前后对比 |
| 速度跟踪 | **88.1 – 90.7 %** | 四档定速 0.2/0.3/0.4/0.5 m·s⁻¹，3 m 标线，每档 3 次 |
| 抗扰恢复 | **5 / 5** | 峰值倾角 6.7–12.1°，恢复 0.06–0.68 s |
| 端到端延迟 | **40 – 80 ms**（中位 50） | 指令阶跃至踝关节响应，50 Hz 采样 |

仿真侧：同一策略零微调进入 MuJoCo，四档指令速度跟踪 78–90 %。

> 真机测试时左膝旷量与右腿异响尚未修复，因此每段测试控制在 30 s 以内并有人员保护；数据来自 [`docs/真机测试记录_1116.md`](docs/真机测试记录_1116.md) 与现场日志。

---

## 链路

```
Isaac Lab                       导出                     MuJoCo                    Mini Pi+
AMP + PPO     ──────────▶   actor.onnx   ──────────▶   sim2sim      ──────────▶   Jetson Orin NX
4096 envs                    345 → 20                  零微调                      ROS 2 · 50 Hz
15,000 iter                                            跨引擎一致性                  PD 1 kHz
```

策略权重全程不变。每一次交接必须保留输入输出语义——这是整个项目的主线，也是问题所在。

**接口约定**

| 项 | 规格 |
|---|---|
| 观测 | 345 = 69 × 5 帧，帧优先堆叠，最新帧在末尾 |
| 单帧 69 | 角速度 3 + 重力投影 3 + 速度指令 3 + 关节位置 20 + 关节速度 20 + 上一帧动作 20 |
| 动作 | 20 个关节位置目标，`target = action × 0.25 + 默认角` |
| 控制 | 策略 50 Hz（dt 0.005 × decimation 4），底层 PD 1 kHz |
| 增益 | Kp = 80/80/80/80/60/60/30×4（左右各一套），Kd = 1.1×4 / 1.2×2 / 0.6×4 |

---

## 关键发现：一个不报错的接口错误

真机第一次跑策略时，机器人全身高频抖动、向右倾倒、腿抬不起来。五种直觉方向逐一证伪——调 PD 增益、查手柄输入、查 IMU、改手臂动作、怀疑训练不够——都不能解释现象。

换成逐项核对策略实际收到的数据后，三条证据指向同一件事：

1. 动作幅值一直顶在策略输出上限 **3.25**，而正常站立只有 **0.19–0.26**
2. 20 个动作通道逐个比对，**19 个** 对应的关节与训练时不同
3. MuJoCo 单变量对照：同一 `policy.pt`、同一 0.3 m/s 指令，**按训练顺序存活 10 s，按部署顺序 1.26 s 摔倒**

根因：训练侧按 Isaac 关节树左右交错排列（左髋、左肩、右髋、右肩……），部署侧按部位分组排列（左腿 6 → 左臂 4 → 右腿 6 → 右臂 4）。两边各自都自洽，**没有任何一端写错过顺序，只是这个约定从未被记录下来**；ONNX 不保存关节名，所以错误的顺序也能正常运行，只是把动作发给了错误的关节。

修复不是重训，而是把约定显式化：新增 [`deploy_piplus_walk/joint_order.py`](deploy_piplus_walk/joint_order.py) 作为唯一事实来源，运行器与仿真工具都从它派生顺序，并在启动时自检。同一份权重立刻恢复：站立动作幅值 **3.25 → 0.20**。

---

## 仓库结构

```
deploy_piplus_walk/     真机部署包（零侵入：不修改厂商 instinct_onboard 任何文件）
  joint_order.py          关节顺序唯一事实来源（训练/仿真/真机共用）
  run_piplus_walk.py      ROS 2 运行器：观测堆叠、冷启动状态机、安全层
  exported/actor.onnx     策略（与 policy.pt 数值等价，误差 5.7e-6）
  params/env.yaml         训练配置快照
  README_DEPLOY.md        部署阶梯与验收流程

tools/                  评测与诊断工具链
  mujoco_pi_plus_walk.py   MuJoCo 无头 sim2sim 运行器
  sim2sim_onnx_demo.py     直接用待上真机的 ONNX 驱动仿真
  error_quant.py           四类误差注入（延迟/增益/噪声/质量）
  disturbance_test.py      推力 × 摩擦消融
  delay_ablation.py        控制延迟敏感性
  jitter_diagnose.py       抖动根因判定（raw_action vs joint_state 相关性）
  scene_builder.py         群核点云 → MuJoCo 场景
  check_joint_mapping.py   关节映射静态核对
  robot_*.py               真机文件传输与只读命令（凭据读环境变量）

scenes/                 场景（平地 / 真实重建教室 / 合成教室）
results/                实验证据：训练曲线、消融 CSV、真机日志、视频
docs/                   技术文档与测试记录
```

---

## 快速开始

### 0. 获取官方机器人资源

`third_party/` 未入库（体积 + 上游版权），首次使用需拉取：

```bash
git clone --depth 1 https://github.com/HighTorque-Robotics/Mini-Pi-Plus_AMP.git third_party/Mini-Pi-Plus_AMP
```

场景 XML 引用其中的 mesh，**跳过这步会报找不到 STL**。

### 1. 环境

Python 3.10+，`mujoco==3.3.2`、`torch`（CPU 即可）、`trimesh`、`fast-simplification`、`matplotlib`、`mujoco-python-viewer`、`pynput`、`pygame`。完整快照见 [`tools/requirements-freeze.txt`](tools/requirements-freeze.txt)。

### 2. 仿真验证

```bash
python tools/mujoco_pi_plus_walk.py --duration 10                                     # 平地
python tools/mujoco_pi_plus_walk.py --model scenes/scene_classroom.xml --duration 10  # 真实重建教室
python tools/sim2sim_onnx_demo.py --duration 12                                       # 用待部署的 ONNX 跑
```

### 3. 误差归因

```bash
python tools/error_quant.py            # 四类误差注入，输出 CSV
python tools/error_quant.py --sanity   # 极端值自检：确认扰动确实生效
python tools/disturbance_test.py       # 推力 × 摩擦消融
python tools/delay_ablation.py         # 延迟阈值
```

结论：该策略对增益、噪声、质量高度鲁棒，**只对控制延迟敏感**——20 ms 降速 6 %，40 ms 降 9 %，**100 ms 在 1.1 s 内摔倒**。这直接给出真机部署的硬要求：端到端延迟必须压在 40 ms 量级；实测 40–80 ms，位于可用区间。

### 4. 场景重建

```bash
python tools/scene_builder.py --synthetic                                          # 保底合成教室
python tools/scene_builder.py --ply scenes/<场景>.ply -o scenes/scene_new.xml --scale 0.01
```

[`tools/ply_parser.py`](tools/ply_parser.py) 直接解析 3DGS 二进制 PLY（197 万点，球谐 DC 分量还原颜色）。三轮统计确认该点云缺少桌椅几何后，场景采用「真实房间参数 + 程序化家具」：房间 9.4 × 8.8 m、地面高度与地板色来自真实扫描，25 张课桌按标准尺寸生成。

### 5. 真机部署

见 [`deploy_piplus_walk/README_DEPLOY.md`](deploy_piplus_walk/README_DEPLOY.md)。六级验收阶梯：自检 → dryrun → 关节映射静态核对 → 吊装上电 → 行走 → 指标测试，每层通过才进下一层。

```bash
export ROBOT_HOST=<机器人 IP> ROBOT_USER=nvidia ROBOT_PWD=<密码>
python tools/robot_put.py          # 断点续传上传部署包
python tools/robot_ssh.py "ls -l ~/deploy_piplus_walk"
```

---

## 文档索引

| 文档 | 内容 |
|---|---|
| [`deploy_piplus_walk/README_DEPLOY.md`](deploy_piplus_walk/README_DEPLOY.md) | 部署包说明、六级验收阶梯、常见故障 |
| [`docs/策略部署步骤.md`](docs/策略部署步骤.md) | 完整六阶段流程与 7 类常见坑 |
| [`docs/真机测试记录_1116.md`](docs/真机测试记录_1116.md) | 关节顺序问题的完整定位过程 |
| [`docs/真机测试记录_1114.md`](docs/真机测试记录_1114.md) | 抖动三层判定、手柄映射故障 |
| [`docs/误差量化结果.md`](docs/误差量化结果.md) | 四类误差注入的完整数据 |
| [`docs/真机部署分析_instinct_onboard.md`](docs/真机部署分析_instinct_onboard.md) | 厂商框架分析、与训练栈的三大差异 |
| [`docs/高擎官方文档要点.md`](docs/高擎官方文档要点.md) | 厂商部署路线与配置字段 |
| [`docs/W1周报.md`](docs/W1周报.md) · [`docs/W2周报.md`](docs/W2周报.md) | 训练与消融阶段记录 |

---

## 局限

- 只有 20 个自由度参与控制，头颈 2 个关节未使用；硬件为 22 自由度
- 全程平地，未做地形泛化
- 手臂力矩上限约为真机允许值的一半（训练按 20 N·m，实测约 10 N·m），摆幅受限，需改资产重训
- 训练量 15,000 轮，约为厂商产品级配置的三分之一
- 未做参数辨识与课程式训练
- 硬件侧遗留问题：IMU 周期性冻结、左膝旷量、右腿异响（已报厂商）

下一阶段：换 22 自由度资产，加入 0–100 ms 延迟随机化重训，复测同一套指标。

---

## 团队

| 成员 | 负责 |
|---|---|
| 赵小刚 | 仿真环境搭建、策略训练、跨引擎验证、真机部署与故障诊断、厂商设备对接、文档与汇报材料 |
| 赵胤泽 | 参与 MuJoCo 跨引擎验证；真机性能测试共同完成 |

---

## 许可与致谢

本仓库代码采用 [MIT License](LICENSE)。

未包含的第三方内容遵循各自许可：训练框架 [Mini-Pi-Plus_AMP](https://github.com/HighTorque-Robotics/Mini-Pi-Plus_AMP)（高擎机电）、Isaac Lab、RSL-RL。机器人模型、厂商产品级配置与整机网格版权归高擎机电所有，仅本地保留、不入库。群核科技的教室点云受其平台条款约束，仓库中只保留由它派生的场景参数。

感谢高擎机电提供 Mini Pi+ 机器人与技术支持，群核科技提供真实场景重建数据与平台。
