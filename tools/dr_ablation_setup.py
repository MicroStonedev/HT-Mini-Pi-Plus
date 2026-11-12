# -*- coding: utf-8 -*-
"""DR（域随机化）对照实验：生成"关闭 DR"的任务变体 + 打印训练/评测命令。

做什么
------
本脚本**不训练**，它做三件事：
  1. 在训练仓库里生成 `pi_plus_amp_sym_nodr_cfg.py`（继承原配置，把 5 个随机化项置空）
  2. 把新任务注册进 `legged_lab/envs/__init__.py`（幂等，重复执行不会重复写）
  3. 打印两组训练命令 + 评测命令（训练需要 GPU，本机 CPU 跑不动）

被关闭的随机化项（其余保持不动）：
    physics_material           地面摩擦/弹性随机化
    add_base_mass              基座质量随机化
    push_robot                 周期性推力扰动
    randomize_actuator_gains   PD 增益 ×0.75–1.25
    randomize_joint_parameters 关节摩擦 ×0.5–1.5
    randomize_com              质心 ±3cm

保留：reset_base / reset_robot_joints（初始状态随机化，不属于"鲁棒性 DR"）

用法
----
    python tools/dr_ablation_setup.py          # 生成变体
    python tools/dr_ablation_setup.py --revert # 撤销（删除生成的文件与注册行）
"""
from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(ROOT, "third_party", "Mini-Pi-Plus_AMP")
CFG_DIR = os.path.join(REPO, "legged_lab", "envs", "pi_plus")
NEW_CFG = os.path.join(CFG_DIR, "pi_plus_amp_sym_nodr_cfg.py")
INIT = os.path.join(REPO, "legged_lab", "envs", "__init__.py")

DISABLE = ["physics_material", "add_base_mass", "push_robot",
           "randomize_actuator_gains", "randomize_joint_parameters", "randomize_com"]

TASK_NAME = "pi_plus_amp_sym_flat_nodr"

CFG_TEMPLATE = '''# -*- coding: utf-8 -*-
"""自动生成：关闭域随机化的对照任务（由 tools/dr_ablation_setup.py 生成）。

用途：与 pi_plus_amp_sym_flat 做 A/B 对照，验证"鲁棒性来自 DR 而不是训练量"。
被关闭项：{disable}
保留项：reset_base / reset_robot_joints（初始状态随机化）

注意：这里用「置 None」关闭事件。Isaac Lab 的 EventManager 会跳过 None 项。
若某个版本启动时报 `NoneType` 相关错误，改成 no-op 事件即可：
    from isaaclab.managers import EventTermCfg as EventTerm
    setattr(self.domain_rand.events, name,
            EventTerm(func=lambda env, env_ids=None, **kw: None, mode="startup"))
"""
from legged_lab.envs.pi_plus.pi_plus_amp_sym_cfg import PiPlusAMPSymFlatEnvCfg


class PiPlusAMPSymFlatNoDREnvCfg(PiPlusAMPSymFlatEnvCfg):
    def __post_init__(self):
        super().__post_init__()
        disabled = {disable}
        for name in disabled:
            if hasattr(self.domain_rand.events, name):
                setattr(self.domain_rand.events, name, None)
            else:
                print(f"[nodr] 警告: EventCfg 无字段 {{name}}")
        print(f"[nodr] 已关闭随机化: {{sorted(disabled)}}")
'''

REG_IMPORT = ("from legged_lab.envs.pi_plus.pi_plus_amp_sym_nodr_cfg import "
              "PiPlusAMPSymFlatNoDREnvCfg\n")
REG_LINE = (f'task_registry.register("{TASK_NAME}", PiPlusEnv, '
            'PiPlusAMPSymFlatNoDREnvCfg(), PiPlusAMPSymAgentCfg())\n')


def setup() -> None:
    with open(NEW_CFG, "w", encoding="utf-8") as f:
        f.write(CFG_TEMPLATE.format(disable=DISABLE))
    print(f"[ok] 生成 {NEW_CFG}")

    s = open(INIT, encoding="utf-8").read()
    changed = False
    if REG_IMPORT not in s:
        anchor = "from legged_lab.envs.pi_plus.pi_plus_amp_sym_cfg import("
        i = s.find(anchor)
        if i < 0:
            print("[错误] 找不到插入锚点（__init__.py 结构变了）"); sys.exit(1)
        # 插到该 import 块结束后
        j = s.find(")\n", s.find("PiPlusAMPSymAgentCfg", i)) + 2
        s = s[:j] + "\n" + REG_IMPORT + s[j:]
        changed = True
    if REG_LINE not in s:
        s = s.rstrip("\n") + "\n" + REG_LINE
        changed = True
    if changed:
        open(INIT, "w", encoding="utf-8").write(s)
        print(f"[ok] 注册任务 {TASK_NAME}")
    else:
        print("[skip] 注册已存在")

    print(f"""
{'='*70}
接下来在 GPU 机器上跑两组训练（各 5000 iter，约 4 小时/组）：

  # A 组：带 DR（现成任务）
  python legged_lab/scripts/train.py --task=pi_plus_amp_sym_flat \\
      --num_envs=4096 --max_iterations=5000 --headless --run_name=dr_on

  # B 组：关 DR（本脚本生成的任务）
  python legged_lab/scripts/train.py --task={TASK_NAME} \\
      --num_envs=4096 --max_iterations=5000 --headless --run_name=dr_off

训练完成后用同一套评测（本机 CPU 即可）：

  # 1) MuJoCo 抗扰/摩擦评测（复用现有工具，逐 checkpoint 跑）
  python tools/ablation_log.py --policy logs/dr_on/model_5000.pt  --push 40 --friction 0.8 --tag dr_on_p40
  python tools/ablation_log.py --policy logs/dr_off/model_5000.pt --push 40 --friction 0.8 --tag dr_off_p40
  # 推力梯度：--push 20/40/60/80/120，摩擦：--friction 0.4/0.8/1.2

  # 2) 跨引擎速度（平地/教室各自跑 10s）
  python tools/mujoco_pi_plus_walk.py --policy logs/dr_on/model_5000.pt  --duration 10 --cmd 0.5 0 0
  python tools/mujoco_pi_plus_walk.py --policy logs/dr_off/model_5000.pt --duration 10 --cmd 0.5 0 0

  # 3) 误差量化四项（本脚本新增）
  python tools/error_quant.py

期望结论形式（写进报告用）：
  "DR 关闭后，抗扰边界从 __ N 降到 __ N；跨引擎速度从 __ 降到 __；
   说明鲁棒性主要来自域随机化，而不是训练迭代数。"
{'='*70}
""")


def revert() -> None:
    if os.path.exists(NEW_CFG):
        os.remove(NEW_CFG); print(f"[ok] 删除 {NEW_CFG}")
    s = open(INIT, encoding="utf-8").read()
    s2 = s.replace("\n" + REG_IMPORT, "").replace(REG_LINE, "")
    if s2 != s:
        open(INIT, "w", encoding="utf-8").write(s2)
        print("[ok] 移除注册")
    else:
        print("[skip] 无可撤销内容")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--revert", action="store_true")
    a = ap.parse_args()
    revert() if a.revert else setup()
