# -*- coding: utf-8 -*-
"""生成《面试速成手册》Word 文档"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = r"D:\zcodeproject\HT-Mini-Pi-Plus-Robot\docs\面试速成手册.docx"
ACCENT = RGBColor(0x1F, 0x4E, 0x79)
MUTED = RGBColor(0x5C, 0x6B, 0x7A)
RED = RGBColor(0xC4, 0x41, 0x2D)


def sf(run, size=10.5, bold=False, color=None, name="Calibri"):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color


def para(doc, text, size=10.5, bold=False, color=None, indent=0):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.left_indent = Cm(indent)
    r = p.add_run(text)
    sf(r, size, bold, color)
    return p


def title(doc, text, size=16, color=ACCENT):
    para(doc, text, size, True, color)


def heading(doc, text, size=13, color=ACCENT):
    para(doc, text, size, True, color)


def code(doc, lines, size=9):
    for ln in lines.split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1)
        r = p.add_run(ln)
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
        r.font.size = Pt(size)
        r.font.color.rgb = RED


def table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    for j, h in enumerate(headers):
        c = t.rows[0].cells[j]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        sf(r, 10, True, RGBColor(0xFF, 0xFF, 0xFF))
        shd = c._tc.get_or_add_tcPr()
        shd.append(shd.makeelement(qn("w:shd"), {qn("w:val"): "clear", qn("w:fill"): "1F4E79"}))
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.rows[i + 1].cells[j]
            c.text = ""
            r = c.paragraphs[0].add_run(str(v))
            sf(r, 9.5)
    if widths:
        for j, w in enumerate(widths):
            for row in t.rows:
                row.cells[j].width = Cm(w)
    return t


doc = Document()
for s in doc.sections:
    s.top_margin, s.bottom_margin = Cm(2), Cm(2)
    s.left_margin, s.right_margin = Cm(2.2), Cm(2.2)

title(doc, "面试速成手册（两天冲刺版）", 18)
para(doc, "适用：10/30 面试，具身智能/机器人算法实习岗", 11, color=MUTED)
para(doc, "核心判断：你缺的不是知识，是「能脱口而出的表达」。项目素材已齐全，两天要做的是压缩成三件套：项目叙事 + 理论四件 + 代码一段。", 10.5, color=MUTED)

# ============================== 一、30秒介绍
heading(doc, "一、30 秒项目介绍（必须背到不卡壳）")
para(doc, "「我在课题组做了一个 Mini Pi+ 人形机器人的强化学习运控项目。核心是用 Isaac Sim 在 4096 个并行环境上自主训练 AMP 策略，"
          "15000 次迭代，奖励从负 2 涨到 95、回合长度从 17 步涨到 998 步。训练完把策略零微调迁移到 MuJoCo 做跨引擎验证，"
          "达到官方预训练模型的 87–88%。另外自己写了一套消融工具，测出推力扰动和地面摩擦的鲁棒边界。」", 11, indent=0.5)
para(doc, "验收：不看稿、不卡壳、30 秒内说完。", 10.5, True)

heading(doc, "2 分钟展开版（面试官说「详细讲讲」时）", 12)
para(doc, "第一阶段——策略复现", 11, True)
para(doc, "把高擎官方的预训练策略在自己的环境里跑通。我用 MuJoCo 搭建了无头评测环境，观测构建、PD 控制、动作映射逐行对齐官方脚本，"
          "实测速度 0.51 米每秒，和官方口径一致。这一步建立了信任：我的环境是对的，后面所有实验才有意义。", 10.5, indent=0.5)
para(doc, "第二阶段——自主训练（核心）", 11, True)
para(doc, "在云端 4090 上跑 Isaac Sim，4096 个环境并行，用 AMP 算法训练 15000 次迭代，11 小时。奖励从负 2 爬到 95，"
          "回合长度从 17 步（0.3 秒就摔）涨到 998 步（顶到回合上限）。我做了三档 checkpoint 验证：5000 次时追平官方、"
          "10000 次反超、15000 次终验跑了 335 秒零跌倒。显存只用了 4 GB，说明还有提速空间。", 10.5, indent=0.5)
para(doc, "第三阶段——跨引擎验证与消融", 11, True)
para(doc, "训练完的策略导出成 TorchScript，拿到本地 MuJoCo 里零微调直接跑。平地 0.45 米每秒、教室场景 0.443，都达到官方水平的 87–88%。"
          "消融方面，我自己写了参数化的扰动注入工具，测出推力边界自训策略在 40–80 牛、官方在 80–120 牛——差距由训练量决定（37.5%），"
          "三档验证曲线显示还在上升期。摩擦 0.4 到 1.2 三档全部零跌倒。", 10.5, indent=0.5)
para(doc, "全部代码和数据在 GitHub 仓库里，任何人 clone 即可复现。", 10.5, indent=0.5)

# ============================== 二、五道必答
heading(doc, "二、五道必答题")

heading(doc, "Q1 为什么用 AMP，不手工设计 reward？", 12)
para(doc, "AMP 用判别器替代手工奖励设计。判别器对比「策略动作」与「参考动作数据」，输出风格奖励——策略做得越像参考数据，得分越高。"
          "好处有三：不用给 20 个关节逐个设计权重（工作量巨大且难调）、天然学到自然步态、奖励信号随策略水平自适应。"
          "代价是需要参考动作数据、判别器训练稳定性要盯（我监控 Loss/amp 和两条 pred 曲线的拉锯）。"
          "本质上是 GAN 思想在 RL 里的应用——生成器是策略，判别器是评委。", 10.5, indent=0.5)
para(doc, "追问预案：", 10.5, True)
para(doc, "「参考数据从哪来」→ 高擎官方提供，Mini Pi+ 的运动捕捉/遥操作数据", 10, indent=0.8)
para(doc, "「判别器崩了怎么办」→ 监控 amp_policy_pred 和 amp_expert_pred 曲线，差距消失时降低判别器学习率或更新频率", 10, indent=0.8)

heading(doc, "Q2 sim2sim 怎么做的？为什么重要？", 12)
para(doc, "Isaac 里训练 → 导出 TorchScript → 本地 MuJoCo 零微调直接跑。两个引擎的接触求解器和积分器完全不同，策略在 Isaac 里学好后"
          "拿到 MuJoCo 还能保持 87–88% 的性能，说明学到的是运动能力本身，而不是拟合了某个引擎的物理特性——这正是 Sim2Real 需要验证的性质。"
          "如果策略只在 Isaac 里好、到 MuJoCo 就摔，说明过拟合了 Isaac 的物理，上了真机大概率也会摔。", 10.5, indent=0.5)

heading(doc, "Q3 最大困难（STAR 格式讲 S3 资产加载失败）", 12)
para(doc, "S：Isaac 环境搭好，引擎能启动，但地面模型加载不出来——程序卡死或报错。云端 GPU 服务器上出现，本地无法复现。", 10.5, indent=0.5)
para(doc, "T：定位为什么引擎里加载不了地面模型。", 10.5, indent=0.5)
para(doc, "A：① curl 能直接下载资产文件 → 网络通；② 但引擎内加载仍失败 → 问题不在网络本身；"
          "③ 查 Kit 原生日志（Isaac 的底层日志，不走 Python stdout）→ 发现是 HTTPS 通道问题（平台 NAT 层掐了 HTTPS 大文件传输）；"
          "④ 修复：资产手动下载到本地 + 修改 IsaacLab 源码默认路径指向本地文件。", 10.5, indent=0.5)
para(doc, "R：根治。后续所有实例不再依赖境外 CDN。经验推广为通用做法——所有关键资产全部本地化。", 10.5, indent=0.5)

heading(doc, "Q4 和官方差在哪", 12)
para(doc, "速度 88%、抗扰边界低一档（40–80 vs 80–120 N）。主因训练量：15000 vs 40000 迭代，样本量 37.5%。"
          "三档 checkpoint 验证曲线显示还在上升期（5000 追平→10000 反超→15000 零跌倒），补训到 40000 预计可追平。"
          "这是资源约束下的取舍——我选了「快速拿到可用策略做下游验证」而非「一步训到位」，因为项目核心价值在 Sim2Real 全链路。", 10.5, indent=0.5)

heading(doc, "Q5 你的 GitHub 仓库里有什么", 12)
para(doc, "代码和全部数据。16 个工具脚本（评测、消融、场景构建、相机录制）、三周全部证据（训练曲线、回放日志、消融 CSV、sim2sim 实测）、"
          "三份汇报 PPT 和讲稿、环境一键复原脚本（任何新机器 20 分钟重建）、自训策略 TorchScript。clone 后跑一行命令即可复现。", 10.5, indent=0.5)

# ============================== 三、理论四件
heading(doc, "三、理论四件（白纸能画出来）")

heading(doc, "1. PPO clip 目标", 12)
code(doc, "L_clip = -E[ min( r(θ)·A, clip(r(θ), 1-ε, 1+ε)·A) ]\n"
          "  r(θ) = π_θ(a|s) / π_old(a|s)    （概率比）\n"
          "  A = GAE(λ) 优势估计 | ε 通常 0.2")
para(doc, "一句话：限制每次策略更新的幅度——概率比偏离 1 超过 ε 就裁剪，防止单步太猛导致策略崩坏。", 10.5, indent=0.5)

heading(doc, "2. GAE（广义优势估计）", 12)
code(doc, "A_t = Σ (γλ)^l · δ_{t+l}\n"
          "δ_t = r_t + γ·V(s_{t+1}) - V(s_t)   （TD 误差）\n"
          "λ=0：偏差大方差小 | λ=1：偏差小方差大 | 常用 0.95")

heading(doc, "3. AMP 判别器", 12)
code(doc, "参考动作 ──┐\n"
          "          ├──→ 判别器 D → [0,1] 分数\n"
          "策略动作 ──┘         ↓\n"
          "              分数作为奖励 → 策略模仿参考动作")
para(doc, "一句话：训练一个评委来区分策略动作和参考动作，策略的目标是骗过评委。"
          "和 BC 的区别：BC 直接模仿（L2 loss），没有对抗信号，容易过平滑；AMP 有对抗压力，策略被迫产出更逼真的动作。", 10.5, indent=0.5)

heading(doc, "4. Sim2Real gap 五类", 12)
table(doc, ["类别", "含义", "你的数据"], [
    ("动力学", "引擎间物理差异", "跨引擎 87–88%"),
    ("驱动器", "PD 增益误差", "待测（方法已就绪）"),
    ("传感", "IMU 噪声", "待测"),
    ("延迟", "控制/观测延迟", "待测"),
    ("场景", "训练 vs 真实场景", "点云边界三轮统计"),
], [2.5, 4.5, 4.5])

# ============================== 四、手撕 PPO
heading(doc, "四、手撕 PPO loss（10 行，能默写）")
code(doc, "def ppo_loss(log_prob, old_log_prob, advantage, values, returns, dist,\n"
          "             clip_eps=0.2, vf_coef=0.5, ent_coef=0.01):\n"
          "    ratio = torch.exp(log_prob - old_log_prob)\n"
          "    surr1 = ratio * advantage\n"
          "    surr2 = torch.clamp(ratio, 1 - clip_eps, 1 + clip_eps) * advantage\n"
          "    policy_loss = -torch.min(surr1, surr2).mean()\n"
          "    value_loss = F.mse_loss(values, returns)\n"
          "    entropy = dist.entropy().mean()\n"
          "    return policy_loss + vf_coef * value_loss - ent_coef * entropy")
para(doc, "问「为什么要取 min」：当概率比在 clip 范围外且优势为正时，取 min 让梯度为零——即「已经够好了，不再往这个方向推」。"
          "当优势为负时，取 min 允许概率比自由下降（鼓励偏离）。", 10.5, indent=0.5)

# ============================== 五、当天
heading(doc, "五、面试当天")
heading(doc, "开场主动说（控制节奏）", 12)
para(doc, "「这个项目我做了三周，主要在云端 4090 上跑训练，本地做验证。我从头讲还是您指定部分？」", 11, indent=0.5)
para(doc, "作用：显示有结构、能控制节奏、暗示「你想深挖哪里都行」。", 10.5)

heading(doc, "答不上来的万能句", 12)
para(doc, "「这一块我在项目里主要用到了 X，底层细节没有深入过，但我知道大概的原理是……」", 10.5, indent=0.5)
para(doc, "「我在项目里实测过的是 X，理论推导没有做过，如果需要可以后续补充」", 10.5, indent=0.5)

heading(doc, "千万不要说的", 12)
para(doc, "❌ 「这个是 AI 帮我做的」（面试官考察的是你能否理解和讲解，代码来源不是考察点）", 10.5, indent=0.5)
para(doc, "❌ 「我还没做完」（改说「已完成 X，Y 在计划中」——同样的信息，不同的表达）", 10.5, indent=0.5)
para(doc, "❌ 具体平台的负面评价（「云平台很烂」→ 改说「平台网络不稳定，我做了自愈脚本」）", 10.5, indent=0.5)

# ============================== 六、错题本
heading(doc, "六、错题本")
table(doc, ["问题", "我当时的回答", "正确答案", "下次怎么答"], [
    ("", "", "", ""),
    ("", "", "", ""),
    ("", "", "", ""),
    ("", "", "", ""),
], [3.5, 3.5, 3.5, 3.5])
para(doc, "面试结束后 1 小时内填完——这时记忆最清晰。", 10.5, color=MUTED)

doc.save(OUT)
import os
print("[ok] 已生成", OUT, os.path.getsize(OUT) // 1024, "KB")
