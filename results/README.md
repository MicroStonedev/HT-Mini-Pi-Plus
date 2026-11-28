# results/ 实验与日志归档索引

> 用途：期末交付的「实验结果与日志归档」。所有数字都能在这里找到出处。
> 约定：`w1 / w2 / w3` 按周次保留（历史文档已引用这些路径，不移动）；**按实验找东西看下面的表**。
> 最后更新：2026-11-17

---

## 0. 按实验找

| 实验 | 目录 | 关键产物 | 结论一句话 |
|---|---|---|---|
| ① 云端训练（D3 组） | `w1/` | `d3_train.log`、`plots/d3_training_curves.png` | 15000 iter 收敛，回放 300 s 零跌倒 |
| ② 消融：推力 / 摩擦 | `w2/` | `ablation_results.csv`、`ablation_消融总结.md` | 抗扰边界 40–80 N；摩擦 0.4~1.2 均不摔 |
| ③ 定量误差（mu 消融） | `w3/` | `error_quant.csv`、`error_quant_sanity.csv` | 延迟 100 ms 摔倒；增益/质量不敏感 |
| ④ sim2sim 跨引擎 | `w3/` | `deploy_walk_*.json/.mp4`、`multicam_walk.mp4` | Isaac → MuJoCo 零微调，速度达 88% |
| ⑤ 真机排查（11/14） | `w3/realbot_1114/` | `imu_*`、`jitter_*`、`yaw_walk_*` | 定位 IMU 冻结、偏航漂移、乱抖 |
| ⑥ 真机验证（11/17） | 日志在机器人上 | `docs/真机指标汇总_20261117.md` | 7 项指标全部达标（见 §4） |
| ⑦ 修复前后对照 | `videos/raw_1114/` | `before_shake_14s.mp4` | 关节顺序修正前：|act| 饱和、全身乱抖 |

---

## 1. 训练与自训策略（`w1/`）

| 文件 | 内容 |
|---|---|
| `d3_train.log` | D3 组 15000 iter 训练日志（奖励 / 回合长度 / loss 逐轮） |
| `isaac_playback_300s_evidence.log` | 300 s 回放证据：零跌倒 |
| `plots/d3_training_curves.png` | 训练曲线汇总 |
| `plots/d3_tb_loss.png`、`d3_tb_奖励.png`、`d3_tb_回合长度.png` | TensorBoard 单指标曲线 |

**结论**：4096 并行环境、AMP、15000 iter，训练侧收敛且回放稳定。

---

## 2. 消融实验（`w2/`，model_14999 自训策略）

### B 组：推力扰动（t = 50/100/150 s，每档 3 次，冲量 = 力 × 0.5 s）

| 文件 | 内容 |
|---|---|
| `abl_b40.log` / `abl_b80.log` / `abl_b120.log` | 40 / 80 / 120 N 三档原始日志 |
| `ablation_results.csv` | 汇总：`tag, 推力, 摩擦, 时长, 跌倒次数, 各次 ep_len, 平均奖励` |

**结论**：40 N 100% 存活；80 N / 120 N 全部击倒 → **自训策略抗扰边界 40–80 N**（官方基线 80–120 N，训练量为官方 37.5%，边界下移符合预期）。

### C 组：地面摩擦（200 s 正常行走）

| 文件 | 内容 |
|---|---|
| `abl_c04.log` / `abl_c08.log` / `abl_c12.log` | 摩擦系数 0.4 / 0.8 / 1.2 |
| `ablation_消融总结.md` | 完整结论表 |

**结论**：三档摩擦均 0 跌倒，奖励 0.0883 / 0.0861 / 0.0828（摩擦越大奖励越低，符合物理直觉）。

### 其他

| 文件 | 内容 |
|---|---|
| `midcheck10000.log` | 10000 iter 中间检查点评测 |
| `run1_slim.log` | Run1 训练精简日志 |
| `w2_final_300s.log` | 最终策略 300 s 回放 |
| `sim2sim_自训策略实测.md` | 自训策略 MuJoCo 实测记录 |
| `plots/ablation_BC.png`、`run1_training_curves.png` | 消融与训练曲线图 |

---

## 3. 定量误差与 sim2sim（`w3/`）

### 误差量化（mu 消融）

`error_quant.csv` 列定义：

```
tag, kp_scale, kd_scale, angvel_sigma, gravity_sigma,
delay, mass_pct, com_x, com_z, survived, fall_time,
speed, fwd, z_mean, z_min
```

每行是一次「单项扰动」实验，`survived=0` 即该扰动下摔倒。

| 文件 | 内容 |
|---|---|
| `error_quant.csv` | 主实验：Kp/Kd 缩放、角速度/重力噪声、延迟、质量、质心 |
| `error_quant_sanity.csv` | 对照组（无扰动基线复测） |

**核心读数**：基线速度 0.452 m/s；延迟 20/40 ms 分别降到 0.423 / 0.411；100 ms 在 1.1 s 摔倒。

### sim2sim 部署验证

| 文件 | 内容 |
|---|---|
| `deploy_walk_3q.json` / `.mp4` | 斜前机位部署回放（含逐帧数据） |
| `deploy_walk_side.json` / `.mp4` | 侧视机位 |
| `cam_3q.mp4` / `cam_front.mp4` / `cam_side.mp4` | 三机位原始素材 |
| `multicam_walk.mp4` | 三机位合成 |
| `sheet_3q.png` / `sheet_side.png` | 关键帧拼图 |

---

## 4. 真机（`w3/realbot_1114/`，11/14 排查期）

| 文件前缀 | 用途 | 结论 |
|---|---|---|
| `imu_mount_v1..v4.log` | IMU 安装轴向标定 | **+y 为机身前方**，偏航补偿角 ψ≈2° |
| `imu_pitch_alive.log` / `imu_pitch_frozen1..5.log` / `imu_pitch_motoroff.log` | 四元数冻结复现 | 每 10~20 s 冻结 >2 s，**硬件故障** |
| `imu_dualfit.log` / `imu_sidesway.log` | 双 IMU 拟合、侧摆测试 | 补充证据 |
| `jitter_walk.log` / `jitter_zerovel.log` / `runner_jitter_r1.log` | 乱抖现象记录 | |act| 饱和到 3.25 |
| `yaw_walk_baseline.log` / `yaw_walk_kpkd1.log` / `yaw_walk_final_liveimu.log` / `yaw_walk_frozenimu.log` / `yaw_walk_armfix.log` | 偏航漂移对照（无补偿 / kpkd / 实时 IMU / 冻结 IMU / 手臂修正） | 无补偿约 5°/m 左偏 |
| `runner_launch_final.log` / `runner_walk_final.log` | 运行器最终启动与行走日志 | 修复后 |act| 0.19~0.26 |
| `stack_bringup.log` | 双栈切换记录 | ROS1/ROS2 互斥验证 |

### 11/17 真机验证（日志在机器人 `/tmp/mywalk*.log`，本机未归档）

数值已整理进 `docs/真机指标汇总_20261117.md`：

| 指标 | 结果 |
|---|---|
| 冷启动成功率 | 5/5 |
| 连续行走 | >120 s |
| 3 m 直线偏移 | 平均 +3.3 cm（0.21 °/m） |
| 90° 转向误差 | +0.93° |
| 速度跟踪 | 88~91%（四档） |
| 抗扰动恢复 | 5/5，峰值 6.7~12.1°，恢复 0.06~0.68 s |
| 端到端延迟 | 40~80 ms，中位 50 ms |

> ⚠️ 机器人在 11/17 晚断电后无法启动（UEFI 可见、内核未起），上述原始日志若需复核，需等主机恢复后从 `/tmp/` 导出。

---

## 5. 视频（`videos/`）

### 修复前后对照

| 文件 | 内容 | 说明 |
|---|---|---|
| `raw_1114/before_shake_14s.mp4` | 关节顺序修正**前**实拍 | |act| 饱和、全身乱抖 |
| `raw_1114/before_shake_4s.mp4` | 同上，短版 | 剪辑用 |
| `raw_1118/` | 11/17 修复**后**真机素材 | 待用户从手机导入 |

### 仿真渲染（机器人主机 MuJoCo EGL）

| 文件 | 内容 |
|---|---|
| `robot_walk_cmd0.2/0.3/0.4/0.5.mp4` | 四档速度单条 |
| `speed_compare_2x2.mp4` | 四速度 2×2 对比 |
| `robot_walk_push40.mp4` | 40 N 推力扰动 |
| `robot_sim_walk_20261116.mp4` | 常规行走 |

### Isaac 侧

| 文件 | 内容 |
|---|---|
| `isaac_cam.mp4` / `isaac_top.mp4` | Isaac 视角回放 |
| `w3_官方_平地/教室.mp4`、`w3_自训_平地/教室.mp4`、`w3_对比_*.mp4` | 官方 vs 自训、平地 vs 教室 四象限对照 |
| `demo_classroom_*.mp4` | 教室重建场景演示 |

---

## 6. 厂商资产（`vendor_actions/`、`w3/vendor_data/`）

| 路径 | 内容 |
|---|---|
| `vendor_actions/byd_zzx/` | 猪猪侠舞蹈：`byd_zzx.yaml`、`param.yaml`、`byd_zzx.json`（2247 帧）、`.rknn`、`.trt` |
| `vendor_actions/audio/` | 配乐 `ZZX3-KR.wav`（48.07 s）、`BB_kangrao.wav` |
| `vendor_actions/custom_action.yaml` | 技能按键绑定（`byd_zzx` ← `lt+rt+dpr`） |
| `vendor_actions/action_audio_map.yaml` | 动作-音频映射（`byd_zzx` 已注释＝静音） |
| `w3/vendor_data/` | 厂商产品级配置：`vendor_amp.yaml`、`pd.yaml`、`robot_param.yaml`、`custom_action.yaml`、`mujoco_pi_plus_onboard.xml` 等 |

> 二进制权重（`.rknn`/`.trt`/`.wav`）已加入 `.gitignore`，不入库；需要时从机器人 `~/action_library/` 取。

---

## 7. 模型权重（`checkpoints/`）

| 文件 | 内容 |
|---|---|
| `policy.pt` / `policy.onnx` | 当前部署用策略（15000 iter） |
| `model_27000_jit.pt` / `model_30000_15_jit.pt` / `model_40000_jit.pt` | 后续迭代检查点（TorchScript） |
| `run1_series/` | 逐 1000 iter 的完整检查点序列 |

> `*.pt` / `*.onnx` 已在 `.gitignore`，不入库。

---

## 8. 命名与存放约定（新实验照此办）

```
results/
├─ w<n>/                     # 按周次归档（历史路径不移动）
│  ├─ <实验组>_<条件>.log     # 例：abl_b80.log、yaw_walk_frozenimu.log
│  ├─ <实验组>_results.csv    # 汇总表，首列 tag 必须能对上日志名
│  └─ plots/                 # 该周图表
├─ videos/                   # 视频（不入库）
│  ├─ raw_MMDD/              # 真机原始素材
│  └─ <描述>.mp4             # 剪辑/渲染产物
├─ checkpoints/              # 模型（不入库）
└─ vendor_actions/           # 厂商资产（二进制不入库，yaml/json 入库）
```

**三条硬规则**

1. **每个数字可追溯**：报告里出现的数值，必须能在这个目录里定位到日志或 CSV。
2. **日志与汇总表同名**：`abl_b80.log` ↔ `ablation_results.csv` 里的 `tag=b80`。
3. **大文件不入库**：`.mp4 / .pt / .onnx / .rknn / .trt / .wav` 全部走 `.gitignore`，用云盘或机器人本机保存。
