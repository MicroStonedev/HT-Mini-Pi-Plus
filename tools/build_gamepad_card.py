# -*- coding: utf-8 -*-
"""生成《手柄速查卡》一页纸 Word（真机测试时打印/手机看）"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = r"D:\zcodeproject\HT-Mini-Pi-Plus-Robot\docs\手柄速查卡.docx"
BLUE = RGBColor(0x1F, 0x4E, 0x79)
RED = RGBColor(0xC4, 0x41, 0x2D)
GREEN = RGBColor(0x2E, 0x7D, 0x4F)
GRAY = RGBColor(0x5C, 0x6B, 0x7A)


def sf(run, size=10, bold=False, color=None):
    run.font.name = "Calibri"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color


def P(doc, text, size=10, bold=False, color=None, space_after=2, align=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.1
    if align:
        p.alignment = align
    r = p.add_run(text)
    sf(r, size, bold, color)
    return p


def H(doc, text, size=12):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text)
    sf(r, size, True, BLUE)


def TBL(doc, headers, rows, widths, fs=9):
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


doc = Document()
for s in doc.sections:
    s.top_margin, s.bottom_margin = Cm(1.2), Cm(1.2)
    s.left_margin, s.right_margin = Cm(1.5), Cm(1.5)

P(doc, "Mini Pi Plus 手柄速查卡（真机测试）", 16, True, BLUE, align=WD_ALIGN_PARAGRAPH.CENTER)
P(doc, "北通 BEITONG A2P3A ｜ ROS2 + deploy_piplus_walk ｜ /joy: 8 轴 16 键",
  8.5, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)

P(doc, "⚠ 最重要：LT / RT 是急停，不是油门", 11, True, RED)
P(doc, "HightorqueNode 里 axes[2] 或 axes[5] < −0.5（扳机压过半程）→ 立即关电机并退出进程。"
       "握把时食指不要搭在扳机上；手柄朝天放。", 9)

H(doc, "一、按键映射")
TBL(doc, ["操作", "索引", "作用"], [
    ("左摇杆 前后", "axes[1]", "前进 / 后退（推多少走多快）"),
    ("左摇杆 左右", "axes[0]", "侧移"),
    ("右摇杆 左右", "axes[3]", "原地转向"),
    ("LT 左扳机", "axes[2]", "⛔ 急停（单按即停）"),
    ("RT 右扳机", "axes[5]", "⛔ 急停（单按即停）"),
    ("R1 右肩键", "buttons[5]", "✅ 进入行走策略"),
    ("L1 左肩键", "buttons[4]", "🔙 回冷启动（软停）"),
    ("十字键", "axes[6]/[7]", "未使用"),
], [4.2, 3.0, 9.3])

H(doc, "二、测试流程（按顺序）")
TBL(doc, ["步骤", "你做什么", "期望现象"], [
    ("0 自检", "看日志/终端：22 idle 0 fault、/joy 有数据", "三路数据全绿"),
    ("1 冷启动", "启动 --nodryrun --kpkd_factor 0.7；什么都不按", "腿缓慢展开到默认姿态，无抖动"),
    ("2 零速站立", "冷启动到位后，轻按一次 R1；摇杆居中", "机器人站住、轻微调整重心"),
    ("3 第一步", "左摇杆前推 20%（vx≈0.1 m/s），保持 2–3 秒", "迈步、前进一小段"),
    ("4 加大", "20% → 40% → 60% → 100%（0.5 m/s 上限）", "每轮之间回中站立 5 秒"),
], [2.2, 8.3, 6.0])

H(doc, "三、紧急处置")
TBL(doc, ["情况", "第一动作", "第二动作"], [
    ("机器人前扑", "松摇杆回中（策略会自救）", "仍失衡 → 按 L1"),
    ("关节剧烈抖动/异响", "按 L1 回冷启动", "仍异常 → 按电源键断电"),
    ("冲向人/物", "按绿色电源键断电（最快）", "不要用手去拦"),
    ("日志出现 shuts down", "属正常保护（误碰扳机）", "检查食指位置"),
], [3.5, 7.0, 6.0])
P(doc, "L1 = 软停（缓动回默认姿态）　｜　电源键 = 硬停（立刻断电，机器人会瘫软，需人扶）",
  9, True, GREEN)

H(doc, "四、启动前检查")
for line in [
    "□ 扳机松开：ros2 topic echo /joy → axes[2] 与 axes[5] ≥ −0.1",
    "□ 摇杆回中：axes[0]/[1]/[3] ≈ 0（防一进 WALK 就冲出去）",
    "□ 电机：日志出现「22 idle, 0 occupied, 0 fault」",
    "□ 保护：吊装架或两人虚扶；手能随时按到绿色电源键",
    "□ 周围清空 2 米，人站侧面不站正前方",
]:
    P(doc, line, 9.5, space_after=1)

P(doc, "完整版见 docs/手柄操控指南.md（含盲操作速查、常见误操作清单）", 8, color=GRAY,
  space_after=0)

doc.save(OUT)
import os
print("[ok]", OUT, os.path.getsize(OUT) // 1024, "KB")
