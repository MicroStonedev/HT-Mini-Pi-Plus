# -*- coding: utf-8 -*-
"""生成《一页纸数据摘要》（高擎拜访用，打印 3 份）"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = r"D:\zcodeproject\HT-Mini-Pi-Plus-Robot\docs\一页纸数据摘要.docx"
IMG1 = r"D:\zcodeproject\HT-Mini-Pi-Plus-Robot\results\w2\plots\run1_training_curves.png"
IMG2 = r"D:\zcodeproject\HT-Mini-Pi-Plus-Robot\results\w2\plots\ablation_BC.png"
BLUE = RGBColor(0x1F, 0x4E, 0x79)
GRAY = RGBColor(0x5C, 0x6B, 0x7A)
RED = RGBColor(0xC4, 0x41, 0x2D)
GREEN = RGBColor(0x2E, 0x7D, 0x4F)


def sf(run, size=10.5, bold=False, color=None):
    run.font.name = "Calibri"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color


doc = Document()
for s in doc.sections:
    s.top_margin, s.bottom_margin = Cm(1.1), Cm(1.0)
    s.left_margin, s.right_margin = Cm(1.4), Cm(1.4)

# ---- 标题 ----
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(2)
r = p.add_run("Mini Pi+ 强化学习运控：阶段数据摘要")
sf(r, 17, True, BLUE)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(6)
r = p.add_run("清华 SIGS AIID · 第 7 组（赵小刚 / 赵胤泽）· 企业合作课题（高擎机电 × 群核科技）· 2026-11")
sf(r, 9, color=GRAY)


def TBL(headers, rows, widths, fs=9):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    for j, h in enumerate(headers):
        c = t.rows[0].cells[j]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        sf(r, fs, True, RGBColor(0xFF, 0xFF, 0xFF))
        c._tc.get_or_add_tcPr().append(
            c._tc.makeelement(qn("w:shd"), {qn("w:val"): "clear", qn("w:fill"): "1F4E79"}))
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.rows[i + 1].cells[j]
            c.text = ""
            r = c.paragraphs[0].add_run(str(v))
            sf(r, fs)
    for j, w in enumerate(widths):
        for row in t.rows:
            row.cells[j].width = Cm(w)
    return t


# ---- 核心数字表 ----
TBL(["指标", "结果", "说明"], [
    ("官方策略复现", "0.51 m/s", "自建 MuJoCo 无头评测，与官方口径一致"),
    ("自训策略规模", "4096 env / 15000 iter / 11 h", "RTX 4090，AMP 算法，显存 10.6/24 GB"),
    ("训练曲线", "奖励 −2 → 95", "回合长度 17 → 998 步（2000 步上限）"),
    ("三档 checkpoint", "5000 追平 / 10000 反超 / 15000 零跌倒", "15000 档终验 335 s 零跌倒"),
    ("跨引擎迁移", "平地 0.45 / 教室 0.44 m/s", "Isaac→MuJoCo 零微调，达官方 87–88%"),
    ("抗扰边界", "自训 40–80 N / 官方 80–120 N", "差距与训练量一致（15000 vs 40000 iter）"),
    ("摩擦鲁棒性", "0.4 / 0.8 / 1.2 三档零跌倒", "Isaac 侧数据；MuJoCo 侧参数未生效已披露"),
    ("教室场景", "9.4 × 8.8 m，25 张课桌", "基于群核 197 万点真实点云参数重建"),
    ("环境可复现", "26 项问题归档 → 复原脚本", "任意新机 20 分钟重建全套环境"),
], [3.6, 6.2, 7.2])

# ---- 曲线图 ----
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(4)
p.paragraph_format.space_after = Pt(0)
p.add_run().add_picture(IMG1, width=Cm(18.2))

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(2)
p.paragraph_format.space_after = Pt(0)
p.add_run().add_picture(IMG2, width=Cm(17.0))

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(2)
r = p.add_run("上：训练曲线（奖励 / 回合长度 / 两条 AMP 判别器曲线）　下：消融对比（推力 / 摩擦，自训 vs 官方）")
sf(r, 8, color=GRAY)

# ---- 底部 ----
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(4)
r = p.add_run("边界说明：训练框架 / 任务定义 / AMP 参考动作数据为高擎官方提供；本组工作为环境搭建、训练执行、跨引擎验证、"
              "消融工具开发、教室场景重建。仓库：github.com/ HT-Mini-Pi-Plus（含 policy.pt 与全部实验脚本）")
sf(r, 8.5, color=GRAY)

doc.save(OUT)
import os
print("[ok]", OUT, os.path.getsize(OUT) // 1024, "KB")
