# -*- coding: utf-8 -*-
"""生成《高擎机电拜访准备清单》Word 文档"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn

OUT = r"D:\zcodeproject\HT-Mini-Pi-Plus-Robot\docs\高擎拜访准备清单.docx"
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


def P(doc, text, size=10.5, bold=False, color=None, indent=0.0, space_after=4):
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
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(5)
    r = p.add_run(text)
    sf(r, 14.5, True, BLUE)


def H2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    sf(r, 11.5, True, BLUE)


def QUOTE(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.3
    r = p.add_run(text)
    sf(r, 10, color=RGBColor(0x2A, 0x2A, 0x2A))


def CK(doc, text, indent=0.4):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(indent)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run("☐  " + text)
    sf(r, 10.5)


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
    s.top_margin, s.bottom_margin = Cm(1.6), Cm(1.6)
    s.left_margin, s.right_margin = Cm(1.8), Cm(1.8)

p = doc.add_paragraph()
r = p.add_run("高擎机电拜访准备清单")
sf(r, 20, True, BLUE)
P(doc, "人员：赵小刚（技术主讲）、赵胤泽（记录 + 补充提问）", 10.5, color=GRAY)
P(doc, "真机窗口 11/06–11/12 已开始，此行大概率是关键节点（技术交流 / 领机器 / 培训）", 10.5, color=GRAY)
P(doc, "核心目的：不是「汇报我们做了什么」，而是「把真机相关的不确定性全部消除」", 11, True, color=GREEN)

# 一
H1(doc, "一、行前必做（出发前 1–2 天）")
H2(doc, "1. 问清议程（决定带什么）")
QUOTE(doc, "老师好，我们计划 X 月 X 日到访，想先确认行程安排：\n"
          "① 当天主要议程是什么（技术交流 / 真机演示 / 领机器 / 培训）？\n"
          "② 大概多长时间、在哪个场地？\n"
          "③ 需要我们准备什么材料或演示吗？\n"
          "④ 真机当天能否带回来，还是需要另外安排运输？\n"
          "⑤ 停车/门禁怎么进（访客登记、身份证、联系人电话）？")
P(doc, "不问清就会白带或漏带——议程决定带不带笔记本、运输箱、PPT。", 10, color=RED, indent=0.4)

H2(doc, "2. 技术材料打印（3 份）")
TBL(doc, ["材料", "用途", "页数"], [
    ("一页纸数据摘要", "给他们看我们做到什么程度（关键数字 + 曲线图）", "1 页"),
    ("误差追踪表 v1", "展示我们做了误差量化（Proposal 交付项）", "1 页"),
    ("物料/场地确认清单（已有）", "现场逐项过，当场打勾签字", "2–3 页"),
], [5.0, 8.5, 2.0])
P(doc, "一页纸摘要要包含：官方复现 0.51 m/s｜自训 15000 iter / 4096 envs｜三档 checkpoint 验证｜"
      "跨引擎 87–88%｜抗扰 40–80 N（官方 80–120 N）｜摩擦 0.4–1.2 零跌倒｜平地 0.45 / 教室 0.44 m/s",
      10, indent=0.4)

# 二
H1(doc, "二、带什么（设备清单）")
H2(doc, "必备")
for x in [
    "笔记本 + 充电器（能跑 MuJoCo demo 的那台）",
    "HDMI 线 + Type-C 转接头（现场投屏，别指望对方有）",
    "U 盘 32GB 以上（拷官方资料、驱动、SDK、部署文档）",
    "手机 + 充电宝（拍照、录音、记录）",
    "身份证（访客登记）",
    "打印材料（上文 3 份）",
    "笔 + 纸质笔记本（比手机快）",
]:
    CK(doc, x)

H2(doc, "如果可能领真机（务必提前确认）")
for x in [
    "运输箱或大号行李箱（先问机器人 + 吊装架的尺寸重量）",
    "软质填充物（气泡膜、旧衣服）",
    "胶带、扎带",
    "签收单模板（写清设备清单、数量、状态，双方签字）",
]:
    CK(doc, x)

H2(doc, "演示用（现场要跑 demo 时）")
for x in [
    "本地下好的视频（现场可能没网，不能靠在线播放）",
    "本地能跑的 MuJoCo 环境（提前测一遍）",
    "训练曲线图 PNG（放大打印，防投屏失败）",
]:
    CK(doc, x)

# 三
H1(doc, "三、现场必做：看、量、拍、问")
H2(doc, "1. 看实物（此行最大价值）")
TBL(doc, ["看什么", "记录什么"], [
    ("整体外观", "尺寸（长宽高）、重量（能称就称）、关节布局"),
    ("关节结构", "类型（转动/直线）、实际限位范围（能手动掰一下感受）"),
    ("电机铭牌", "型号、额定/堵转扭矩、减速比（★拍照，仿真补不上的关键参数）"),
    ("IMU 位置", "装在哪个部位、朝向标记（★必须拍照 + 画坐标系）"),
    ("控制器/机载电脑", "RK3588 位置、接口（网口/USB/HDMI）、散热方式"),
    ("电池", "型号、电压、容量、接口类型、拆装方式"),
    ("急停按钮", "位置、操作方式（★让他们演示一次）"),
    ("线缆走向", "电源线、通信线走法（后面维护要用）"),
], [3.5, 11.5])
P(doc, "拍照要求：每个关节特写（带参照物）｜IMU 三视图（正/侧/俯）｜电机铭牌拍清晰｜整机正侧底三张",
      10, indent=0.4)

H2(doc, "2. 量（带卷尺或手机测距）")
for x in [
    "整机高度（站立姿态）",
    "肩宽、腿长、足部尺寸",
    "关节到关节的连杆长度（★核对 URDF 与实物是否一致）",
]:
    CK(doc, x)

H2(doc, "3. 拍（视频，先征求同意）")
for x in [
    "开机流程演示（15 秒短视频）",
    "急停操作手法",
    "正常行走（看实际步态、步频）",
    "手柄操作（模式切换按键顺序）",
]:
    CK(doc, x)
P(doc, "⚠ 企业内部可能有保密要求，拍照前问一句「这些可以拍吗」", 10, True, color=RED, indent=0.4)

# 四
H1(doc, "四、技术问题清单（按优先级）")

H2(doc, "A. 安全问题（最重要，必须当场问清）")
for x in [
    "急停按钮在哪、怎么用？（要求亲手操作一次）",
    "吊装保护架怎么装？绑缚点在哪？",
    "首次上电流程是什么？（什么状态不能通电）",
    "摔倒后的复位流程？（会不会损伤关节）",
    "哪些操作会导致保修失效？（自己刷固件、拆关节）",
]:
    CK(doc, x)

H2(doc, "B. 硬件参数（仿真里补不上，只有现场能问）")
for x in [
    "电机型号 + 堵转扭矩 + 减速比（三样都要，用于 PD 参数校准）",
    "关节实际限位（与 URDF 是否一致）",
    "IMU 型号 + 安装位置 + 坐标定义（哪根轴朝前）",
    "整机重量（我们仿真算 10.98 kg，核对）",
    "电池续航（实际行走多少分钟）+ 几块轮换",
    "足部有没有力传感器？（误差表「传感」那项要用）",
]:
    CK(doc, x)

H2(doc, "C. 软件与部署（决定真机能不能跑我们的策略）")
for x in [
    "机载 RK3588 怎么访问？（SSH 账号、IP、网口位置）",
    "ROS2 版本 + 关键话题名（/sim2real_master_node/rbt_state 等）",
    "官方部署流程文档在哪？能否拷一份",
    "策略怎么换？（我们的 policy.pt 替换路径和格式）",
    "STANDBY 安全模式怎么进？（手柄按键组合）",
    "推理频率？（真机控制环 100Hz 还是 500Hz）",
    "RKNN 转换有没有官方脚本/参考",
]:
    CK(doc, x)

H2(doc, "D. 数据与后续")
for x in [
    "官方 pd.yaml（PD 参数参考表）能否提供",
    "官方训练配置（仓库版本 / commit）确认",
    "技术支持渠道：遇到问题找谁、多久响应",
    "真机窗口：11/06–11/12 能否一直用，还是需预约",
]:
    CK(doc, x)

H2(doc, "E. 时间充裕再问（加分）")
for x in [
    "公司实际做什么产品/场景（了解行业落地）",
    "他们最希望学生课题解决什么问题（对齐期望）",
    "是否有实习/招聘计划（顺手了解）",
]:
    CK(doc, x)

# 五
H1(doc, "五、两人分工")
TBL(doc, ["赵小刚", "赵胤泽"], [
    ("技术主讲：介绍工作、答技术问题", "记录：拍照、记笔记、补充提问"),
    ("主导真机参数提问（硬件类）", "主导软件/部署类提问"),
    ("演示 demo（如需）", "拍视频、管理设备清单"),
    ("与工程师深入技术讨论", "对照清单打勾，留意遗漏项"),
], [8.0, 8.0])
P(doc, "约定暗号：一方讲太久或答不上来，另一方用「这块我补充一下」接手。", 10, indent=0.4)

# 六
H1(doc, "六、如果是去领真机（额外准备）")
H2(doc, "领之前")
for x in [
    "确认运输方式：自己带 vs 他们送 vs 快递",
    "确认包装：有没有原厂箱、吊装架怎么装",
    "确认随附件清单：电池 ×?、充电器 ×?、手柄 ×?、路由器 ×?、网线 ×?",
]:
    CK(doc, x)

H2(doc, "当面验收（逐项检查，拍照留证）")
for x in [
    "外观：关节有无磕碰、线缆有无破损、螺丝有无缺失",
    "通电测试：能否正常开机、能否进入 STANDBY",
    "关节活动：每个关节手动转一下，有无异响/卡滞",
    "传感器：IMU 数据能否读到、数值是否合理",
    "通信：SSH 能否连上、ROS2 话题能否列出",
    "电池：每块测电压、确认能充电",
]:
    CK(doc, x)

H2(doc, "交接单（必须要，双方签字）")
QUOTE(doc, "设备名称：Mini Pi+ 人形机器人\n"
          "数量：1 台\n"
          "序列号/编号：____\n"
          "随机附件：电池 _ 块、充电器 _ 个、手柄 _ 个、路由器 _ 个、网线 _ 根\n"
          "设备状态：（外观/功能检查结论）\n"
          "借用期限：____ 至 ____\n"
          "保管人：赵小刚（清华 SIGS）")
P(doc, "为什么必须要：万一后面出问题（摔机、关节损坏），交接单能说清责任起点。", 10, True, color=RED, indent=0.4)

# 七
H1(doc, "七、记录模板（现场用，别靠脑子）")
H2(doc, "拍照命名规范")
QUOTE(doc, "YYYYMMDD_部位_说明.jpg\n"
          "例：20261106_电机铭牌_左髋.jpg\n"
          "    20261106_IMU位置_俯视.jpg\n"
          "    20261106_整机_正面.jpg")
H2(doc, "笔记模板（每个问题记三行）")
QUOTE(doc, "问题：电机堵转扭矩多少？\n"
          "回答：XX N·m（型号 XXX，减速比 XX:1）\n"
          "后续：需要确认是否与 URDF 里的 effort limit 一致")
P(doc, "关键：每问完一个问题立刻记「答案 + 待办」，否则当天问一堆回来全忘。", 10, indent=0.4)

# 八
H1(doc, "八、回来后 24 小时内要做")
for x in [
    "整理照片和笔记（当天做，隔天忘一半）",
    "填写物料/场地确认清单（把打勾结果录入文档）",
    "更新仿真参数（实测与 URDF 有差异的部分）",
    "调整 W5 计划（根据真机到手的实际情况）",
    "发感谢 + 确认邮件（口头确认的事项书面化）",
]:
    CK(doc, x)
P(doc, "★ 最后一件事最重要：口头确认的事项一定要书面确认一遍，例如「按今天沟通，真机借用期 11/06–11/19，"
      "共 X 台，随机附件包括 A/B/C」。书面记录是保护双方的。", 10.5, True, color=GREEN, indent=0.4)

# 九
H1(doc, "九、一句话总结")
P(doc, "这趟的核心目的不是「汇报我们做了什么」，而是「把真机相关的不确定性全部消除」。", 12, True, color=BLUE)
P(doc, "所以：材料带够（展示专业度）→ 问题问透（硬件参数 + 部署流程 + 安全操作）→ "
      "实物看细（拍照 + 测量 + 操作演示）→ 交接留证（如果是领机器）。", 10.5)
P(doc, "带上清单，逐项打勾，别靠记忆。", 11, True, color=GREEN)

doc.save(OUT)
import os
print("[ok]", OUT, os.path.getsize(OUT) // 1024, "KB")
