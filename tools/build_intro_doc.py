# -*- coding: utf-8 -*-
"""生成《项目介绍稿》Word 文档"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn

OUT = r"D:\zcodeproject\HT-Mini-Pi-Plus-Robot\docs\项目介绍稿.docx"
BLUE = RGBColor(0x1F, 0x4E, 0x79)
GRAY = RGBColor(0x5C, 0x6B, 0x7A)
RED = RGBColor(0xC4, 0x41, 0x2D)
GREEN = RGBColor(0x2E, 0x7D, 0x4F)


def sf(run, size=10.5, bold=False, color=None, name="Calibri"):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color


def P(doc, text, size=10.5, bold=False, color=None, indent=0.0, space_after=5):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.left_indent = Cm(indent)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.2
    r = p.add_run(text)
    sf(r, size, bold, color)
    return p


def H1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    sf(r, 15, True, BLUE)


def H2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    sf(r, 12, True, BLUE)


def SCRIPT(doc, text):
    """口播稿：浅底框样式（用缩进 + 灰字模拟）"""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.right_indent = Cm(0.3)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.35
    r = p.add_run(text)
    sf(r, 11, color=RGBColor(0x1A, 0x1A, 0x1A))


def TBL(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    for j, h in enumerate(headers):
        c = t.rows[0].cells[j]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        sf(r, 9.5, True, RGBColor(0xFF, 0xFF, 0xFF))
        c._tc.get_or_add_tcPr().append(
            c._tc.makeelement(qn("w:shd"), {qn("w:val"): "clear", qn("w:fill"): "1F4E79"}))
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
    s.top_margin, s.bottom_margin = Cm(1.8), Cm(1.8)
    s.left_margin, s.right_margin = Cm(2.0), Cm(2.0)

p = doc.add_paragraph()
r = p.add_run("项目介绍稿")
sf(r, 22, True, BLUE)
P(doc, "Mini Pi+ 人形机器人强化学习运控与 Sim2Real（企业合作课题）", 11.5, color=GRAY)
P(doc, "用途：面试开场 / 技术分享 / 文档书面版 —— 按场合选一段用", 10.5, color=GRAY)
P(doc, "核心原则：讲任何长度都是「场景 → 方法 → 结果 → 验证 → 边界」五段，时间紧就压缩每段，时间松就展开。",
  10.5, True, color=GREEN)

# ---- 一句话
H1(doc, "一、一句话版（10 秒 · 自我介绍、群聊里提一句）")
SCRIPT(doc, "让一台 20 关节的人形机器人在仿真里从零学会走路，再把训练好的策略零微调迁移到另一个物理引擎验证——"
            "达到官方预训练模型的 88%。")

# ---- 30 秒
H1(doc, "二、三十秒版（电梯演讲 · 面试开场）")
SCRIPT(doc, "我在课题组做一个 Mini Pi+ 人形机器人的强化学习运控项目。用 Isaac Sim 在 4096 个并行环境上训练 "
            "AMP 策略，15000 次迭代，奖励从负 2 涨到 95、回合长度从 17 步涨到 998 步。训练完把策略零微调迁到 "
            "MuJoCo 做跨引擎验证，达到官方预训练模型的 87–88%。另外自己写了一套消融工具，"
            "测出抗扰边界 40–80 牛、地面摩擦 0.4 到 1.2 三档全部零跌倒。")
P(doc, "语速提示：正常语速约 25 秒，讲慢一点正好 30 秒。六句话的顺序不要乱——场景、方法、数据、验证、附加、"
      "结构清晰。", 10, True, color=RED, indent=0.6)

# ---- 2 分钟
H1(doc, "三、两分钟版（面试主答 · 三阶段）")
H2(doc, "开场（15 秒）")
SCRIPT(doc, "这个项目分三个层次：先复现官方策略建立可信基线，再自己训练策略，最后做跨引擎验证和鲁棒性量化。我逐个说。")

H2(doc, "第一段 · 复现（30 秒）")
SCRIPT(doc, "高擎官方给了机器人模型、训练框架和三个预训练 checkpoint。我写了一个 MuJoCo 无头评测环境，"
            "把官方脚本的观测构建、PD 控制、动作映射逐行复刻——这样在没有显示器的服务器上也能跑批量实验。"
            "实测官方策略 0.51 米每秒，跟官方口径一致。这一步的价值是：证明我的环境是对的，后面所有实验才有意义。")

H2(doc, "第二段 · 训练（40 秒）")
SCRIPT(doc, "在云端 4090 上跑 Isaac Sim，4096 环境并行、AMP 算法、15000 次迭代。奖励从负 2 爬到 95，"
            "回合长度从 17 步涨到 998 步——回合长度是最直接的学习指标，从一步就摔到能稳定走到回合上限。"
            "我做了三档 checkpoint 验证：5000 次追平官方、10000 次回放奖励反超、15000 次终验 335 秒零跌倒。"
            "显存只用了 10.6 GB / 24 GB。")

H2(doc, "第三段 · 验证（35 秒）")
SCRIPT(doc, "训练好的策略导出成 TorchScript，拿到本地 MuJoCo 零微调直接跑：平地 0.45、教室 0.44 米每秒，"
            "都达到官方 87–88%。两个引擎的接触求解器和积分器完全不同，策略还能保持性能，说明学到的是运动能力"
            "而不是拟合某个引擎的物理——这正是 Sim2Real 要验证的性质。消融方面我写了参数化工具注入推力和摩擦，"
            "测出边界自训 40–80 牛、官方 80–120 牛，差距由训练量决定。")

# ---- 5 分钟
H1(doc, "四、五分钟版（技术分享 / 答辩开场 · 分五节）")
H2(doc, "① 问题（40 秒）")
SCRIPT(doc, "人形机器人运控有两条路：传统控制要精确建模，但真实世界总有建模不到的扰动；强化学习不建模，"
            "直接从交互里学。难点在于：仿真里学会的策略，上了真机经常摔——这叫 Sim2Real gap。"
            "我的项目就是完整走一遍这条链路，并把每一步的误差量化出来。")

H2(doc, "② 环境与数据（60 秒）")
SCRIPT(doc, "训练侧用 Isaac Sim 4.5 + Isaac Lab 2.1，跑在云端 4090 上，4096 个环境并行。场景侧是群核科技提供的"
            "真实教室点云——197 万个点、余姚四中的一间空教室。我们做了三轮统计发现 3DGS 点云里没有桌椅几何，"
            "所以采用「真实房间参数 + 程序化家具」的方案：房间 9.4×8.8 米、地面高度 −1.4 厘米来自真实扫描，"
            "25 张课桌按标准中学尺寸建模。")

H2(doc, "③ 训练（80 秒）")
SCRIPT(doc, "算法是 AMP——用判别器替代手工奖励设计：判别器对比「策略动作」和「参考动作数据」，输出风格分数当奖励，"
            "策略努力骗过判别器。好处是不用给 20 个关节手工设权重，而且天然学到自然步态。训练 15000 个迭代，"
            "每个迭代 4096 环境各跑 24 步、采 9.8 万条经验，再更新 20 次。11 小时，奖励 −2→95，回合长度 17→998 步。")

H2(doc, "④ 验证（80 秒）")
SCRIPT(doc, "跨引擎验证是最关键的一步：Isaac 训练、MuJoCo 部署，零微调。平地 0.45、教室 0.44 米每秒，"
            "达到官方 87–88%。这证明策略学到的是运动能力，不是过拟合某个引擎。另外做了消融：推力脉冲测试抗扰边界"
            "（自训 40–80 N / 官方 80–120 N），摩擦覆盖 0.4–1.2 三档全部零跌倒。")

H2(doc, "⑤ 我的贡献与边界（40 秒）")
SCRIPT(doc, "需要说清边界：训练框架、任务定义、AMP 参考动作数据都是高擎官方的；我做的是环境搭建"
            "（把 Isaac 在云端跑通，踩了 26 个技术坑并固化成 20 分钟可重建的脚本）、训练执行、跨引擎验证、"
            "消融工具的开发，以及教室场景的重建。算法创新不是这个项目的目标——价值在全链路打通和每一步可验证。")

# ---- 书面版
H1(doc, "五、书面版（README / 简历 / 项目文档）")
P(doc, "项目：Mini Pi+ 人形机器人强化学习运控与 Sim2Real（企业合作课题）", 10.5, True)
P(doc, "技术栈：Isaac Sim 4.5 / Isaac Lab 2.1 / AMP / MuJoCo 3.3", 10.5)
P(doc, "规模：4096 并行环境，15000 迭代，11 小时（RTX 4090）", 10.5)
P(doc, "完成从官方策略复现到自主训练、跨引擎验证、鲁棒性量化的全链路：", 10.5)
for line in [
    "· 策略复现：逐行复刻官方观测构建（345 维）、PD 控制、动作映射，构建 MuJoCo 无头评测环境，实测 0.51 m/s 与官方口径一致",
    "· 自主训练：4096 环境并行训练 AMP 策略 15000 迭代，奖励 −2→95、回合长度 17→998 步；三档 checkpoint 验证（5000 追平 / 10000 反超 / 15000 终验 335 秒零跌倒）",
    "· 跨引擎验证：策略零微调迁移 MuJoCo，平地 0.45 / 教室 0.44 m/s，达官方基线 87–88%",
    "· 消融实验：自研参数化工具（推力冲量注入 + 摩擦覆盖），抗扰边界自训 40–80 N、官方 80–120 N；摩擦 0.4–1.2 三档零跌倒",
    "· 场景重建：解析群核 197 万点激光点云，量化数据边界后构建 9.4×8.8 m 教室场景（25 张课桌、讲台、1.6 m 中央过道）",
    "· 工程：26 项环境问题完整记录并固化为复原脚本（任意新机 20 分钟重建）；全部实验脚本化、数据归档至 GitHub",
]:
    P(doc, line, 10, indent=0.5, space_after=3)

# ---- 按听众调整
H1(doc, "六、按听众调整（重要）")
TBL(doc, ["听众", "重点说什么", "省略什么"], [
    ("算法面试官", "AMP 判别器、PPO 超参、GAE、跨引擎验证的方法论", "环境搭建的坑（除非他问工程）"),
    ("工程面试官", "26 个坑的诊断链、可复现性、自动化脚本", "理论推导细节"),
    ("非技术同学 / 老师", "效果（会走、速度多少、抗扰）、和官方对比、「从零训练」这件事本身", "所有超参和框架细节"),
    ("企业（高擎 / 群核）", "数据边界分析、误差量化、下一步计划", "复现细节"),
], [3.5, 7.5, 5.0])

# ---- 被打断
H1(doc, "七、被打断时的应对")
P(doc, "面试官常常在开场 30 秒内就插话。三种常见打断：", 10.5)
P(doc, "① 打断问「为什么选这个课题」", 11, True)
SCRIPT(doc, "两个原因：一是它和我本科机械背景接得上——从结构设计转到控制；二是这个课题覆盖了从数据到训练到部署的"
            "完整链路，不是只做算法的一小块。")
P(doc, "② 打断问「你具体做了什么」", 11, True)
SCRIPT(doc, "直接跳到「我的贡献与边界」那段——先说清官方给了什么、我做了什么。这是最容易被追问的点，"
            "主动说比被问出来好。")
P(doc, "③ 打断问技术细节（如「AMP 判别器输入什么」）", 11, True)
SCRIPT(doc, "停下宏观叙述，直接答细节，答完问一句「要我继续讲整体还是深入这块？」——把节奏控制权拿回来。")

# ---- 骨架
H1(doc, "八、一句话记住的骨架")
TBL(doc, ["顺序", "内容"], [
    ("场景", "人形机器人走路，仿真里学 → 真机要能用"),
    ("方法", "Isaac 4096 环境 + AMP，15000 迭代"),
    ("结果", "奖励 −2→95，回合 17→998，跨引擎 87–88%"),
    ("验证", "三档 checkpoint + 抗扰消融 + 摩擦消融"),
    ("边界", "算法是官方的，我做环境/训练/验证/工具"),
], [2.5, 13.0])
P(doc, "讲任何长度的版本，都是这五段。时间紧就压缩每段，时间松就展开每段。", 10.5, True, color=GREEN)

doc.save(OUT)
import os
print("[ok]", OUT, os.path.getsize(OUT) // 1024, "KB")
