# -*- coding: utf-8 -*-
"""生成《面试速成手册 v2》——严格对齐当前简历"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn

OUT = r"D:\zcodeproject\HT-Mini-Pi-Plus-Robot\docs\面试速成手册_简历版.docx"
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
    p.paragraph_format.line_spacing = 1.15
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


def H3(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    sf(r, 11, True, RGBColor(0x2A, 0x2A, 0x2A))


def Q(doc, text):
    """面试官可能的问法"""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.4)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("▸ 面试官：" + text)
    sf(r, 10.5, True, RED)


def A(doc, text, indent=0.8):
    """你的回答"""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(indent)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run("答：" + text)
    sf(r, 10.5)


def CODE(doc, text):
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        # 除最后一行外都 keep_with_next：整块代码不会被分页切断
        if i < len(lines) - 1:
            p.paragraph_format.keep_with_next = True
        r = p.add_run(ln)
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
        r.font.size = Pt(9)
        r.font.color.rgb = RED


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

# 封面
p = doc.add_paragraph()
r = p.add_run("面试速成手册")
sf(r, 24, True, BLUE)
P(doc, "严格对齐《实习简历_面试版》· 逐条拆解 + 追问预案 + 理论补充", 11.5, color=GRAY)
P(doc, "面试时间：2026-10-30 ｜ 岗位：具身智能 / 机器人算法实习", 10.5, color=GRAY)
P(doc, "使用方式：今天背第一、二部分（必答）；明天过第三、四部分（深挖）；面试前只看第五、六部分。", 10.5, True, color=GREEN)

# ============================================================ 一
H1(doc, "第一部分　开场三件套（必须背到条件反射）")

H2(doc, "1.1 三十秒版（任何面试的开场）")
p = doc.add_paragraph()
p.paragraph_format.left_indent = Cm(0.5)
r = p.add_run("「我在课题组做一个 Mini Pi+ 人形机器人的强化学习运控项目。用 Isaac Sim 在 4096 个并行环境上"
              "训练 AMP 策略，15000 次迭代，奖励从负 2 涨到 95、回合长度从 17 步涨到 998 步。"
              "训练完把策略零微调迁到 MuJoCo 做跨引擎验证，达到官方预训练模型的 87–88%。"
              "另外自己写了一套消融工具，测出抗扰边界 40–80 牛、摩擦 0.4 到 1.2 三档零跌倒。」")
sf(r, 11, color=RGBColor(0x1A, 0x1A, 0x1A))
P(doc, "要求：不看稿、不卡壳、30 秒内说完。这段决定面试官对你的第一印象分档。", 10, True, color=GREEN, indent=0.5)

H2(doc, "1.2 两分钟版（当面试官说「详细讲讲」）")
P(doc, "第一阶段 · 策略复现（建立信任）", 11, True)
P(doc, "官方提供了 URDF、训练框架和三个预训练 checkpoint。我做了两件事让它可以被定量测试："
      "一是写 MuJoCo 无头运行器，把官方脚本的观测构建、PD 控制、动作映射逐行复刻——"
      "这样在没有显示器的服务器上也能跑批量实验；二是把 checkpoint 导出成 TorchScript，"
      "绕开官方脚本对训练库的加载依赖。实测官方策略 0.51 米每秒，与官方口径一致——"
      "这一步的价值是：证明我的环境是对的，后面所有实验才有意义。", 10.5, indent=0.4)
P(doc, "第二阶段 · 自主训练（核心成果）", 11, True)
P(doc, "在云端 4090 上跑 Isaac Sim，4096 环境并行、AMP 算法、15000 次迭代、11 小时。"
      "奖励从负 2 爬到 95，回合长度从 17 步（0.3 秒就摔）涨到 998 步（顶到回合上限）。"
      "我做了三档 checkpoint 验证：5000 次追平官方、10000 次回放奖励反超、15000 次终验 335 秒零跌倒。"
      "显存在 4096 环境只用了 10.6 GB / 24 GB，说明还有提速空间。", 10.5, indent=0.4)
P(doc, "第三阶段 · 跨引擎验证与消融（最有说服力的部分）", 11, True)
P(doc, "策略导出成 TorchScript，拿到本地 MuJoCo 零微调直接跑：平地 0.45、教室 0.44 米每秒，"
      "都达到官方 87–88%。两个引擎的接触求解器和积分器完全不同，策略还能保持性能，"
      "说明学到的是运动能力而不是拟合某个引擎的物理。消融方面，我自己写了参数化工具"
      "注入推力脉冲和摩擦覆盖，测出抗扰边界自训 40–80 牛、官方 80–120 牛——差距由训练量决定"
      "（15000 vs 40000 迭代，37.5%），三档验证曲线显示还在上升期。摩擦 0.4/0.8/1.2 三档全部零跌倒。", 10.5, indent=0.4)

H2(doc, "1.3 一个 STAR 故事（必考「最大困难」）")
P(doc, "推荐讲「地面资产加载失败」——它展示完整的排查链路，比「我跑通了训练」有信息量得多。", 10, color=GRAY)
P(doc, "S 情境", 10.5, True)
P(doc, "Isaac 环境搭建完成后，引擎能启动，但地面模型加载不出来——程序卡死或报错。"
      "这个问题只在云端 GPU 服务器上出现，本地无法复现。", 10.5, indent=0.4)
P(doc, "T 任务", 10.5, True)
P(doc, "定位为什么引擎内加载不了地面模型。", 10.5, indent=0.4)
P(doc, "A 行动（四步）", 10.5, True)
P(doc, "① 先用 curl 直接请求那个资产 URL —— 能下载，说明网络通；"
      "② 但引擎内加载仍失败，说明问题不在网络本身，而在引擎侧的加载路径；"
      "③ 去看 Kit 的原生日志（Isaac 底层日志，不走 Python 的 stdout，是被忽略的一层）——"
      "发现下载走的是 HTTPS，而平台 NAT 层对大文件的持续 HTTPS 传输会掐断，curl 走 HTTP 所以能通；"
      "④ 修复：把 USD 资产手动下载到本地磁盘，修改 IsaacLab 源码里 GroundPlaneCfg 的默认路径指向本地文件。", 10.5, indent=0.4)
P(doc, "R 结果", 10.5, True)
P(doc, "根治。之后所有实例都不再依赖境外 CDN。这条经验后来推广成通用原则：所有关键资产本地化。", 10.5, indent=0.4)

# ============================================================ 二
H1(doc, "第二部分　简历逐条拆解（面试官会盯着你的字读）")

# ---- 2.1 教育
H2(doc, "2.1 教育背景")
Q(doc, "你本科机械工程，为什么转具身智能？")
A(doc, "机械给了我结构设计和动力学的底子——比如毕设做膝关节假肢测试平台，就是纯机械的活儿，"
       "关键件要做强度寿命校核、用 Adams 做动力学仿真。但在做那个项目时我发现："
       "机械设计出来的机构，控制策略往往决定了它实际好不好用。具身智能正好是这两者的交点——"
       "用 RL 让机构自己学会怎么动。所以研究生转到电子信息方向，做运控算法。")
Q(doc, "本科绩点 3.22 不算高，怎么解释？")
A(doc, "本科前两年确实分散了精力（社团 + 竞赛），绩点不算突出。但从大三开始专注专业课后成绩回升，"
       "而且我更看重实际产出——毕设是独立完成的完整机械设计项目，从结构方案到 Adams 仿真验证全是自己做的。"
       "研究生阶段重心明确放在了具身智能方向上。")
P(doc, "原则：不辩解、不找借口、把话题引到「我现在专注什么、做出了什么」。", 10, True, color=GREEN, indent=0.4)

# ---- 2.2 总述
H2(doc, "2.2 项目总述（Sim2Real 全链路）")
Q(doc, "你说的「Sim2Real 全链路」具体包括哪些环节？")
A(doc, "四段：① 策略复现——把官方策略在自己的环境里跑通，建立可信基线；"
       "② 自主训练——Isaac Sim 里从零训练自己的策略；"
       "③ 跨引擎验证——训练结果搬到 MuJoCo 验证，检验是否过拟合训练引擎；"
       "④ 鲁棒性与误差量化——用参数化扰动测边界、逐类量化误差来源。"
       "真机部署是第五段，目前还没做（等硬件）。")
Q(doc, "为什么强调「可复现」？")
A(doc, "因为实验结论只有可复现才有价值。我做了三件事：所有实验脚本化（一条命令跑完）、"
       "环境用复原脚本固化（任何新机器 20 分钟重建，不依赖手工步骤）、"
       "数据和产物全部归档到 GitHub（训练曲线、消融 CSV、回放日志）。")

# ---- 2.3 W1
H2(doc, "2.3 W1 策略复现与评测基座")
P(doc, "简历原文：「逐行复刻官方链路（345 维观测→MLP→20 维动作→PD 控制）；自建 MuJoCo 无头评测环境，"
       "实测 0.51 m/s 与官方一致；Isaac 回放 365 秒零跌倒」", 10, color=GRAY)

H3(doc, "★ 必背：三个前置概念（URDF / 训练框架 / checkpoint）")
P(doc, "面试官常从「官方给了你什么」问起。答案是一套三层：结构描述 + 训练代码 + 训练好的权重。", 10.5)

P(doc, "① URDF —— 机器人的「身份证」", 11, True)
P(doc, "Unified Robot Description Format，一个 XML 文件，只描述机器人的物理结构，不含任何控制逻辑。"
      "里面定义两类东西：link（连杆：几何外形、质量、惯性张量）和 joint（关节：类型、父子连杆、旋转轴、"
      "限位、以及驱动增益 Kp/Kd）。Mini Pi+ 的 URDF 就定义了那 20 个驱动关节——双腿各 6 个、双臂各 4 个。", 10.5, indent=0.4)
P(doc, "我们的实际用法：官方给 URDF，但 MuJoCo 用 MJCF 格式，所以要转换（pi_plus.xml 就是转来的 MJCF）。"
      "我在 sim2sim 里说「Kp/Kd 从 URDF 读」，指的就是这些增益写在描述文件里、不是我们调的。", 10.5, indent=0.4)
Q(doc, "URDF 和 MJCF 有什么区别？")
A(doc, "URDF 是 ROS 生态的通用格式，MJCF 是 MuJoCo 专用、功能更强（原生支持接触参数、执行器建模、场景组合）。"
       "URDF 要靠转换脚本才能给 MuJoCo 用，转换会丢信息，所以转完一般还要手工补。")

P(doc, "② 训练框架 —— 一条四层流水线", 11, True)
CODE(doc, "Isaac Sim 4.5      仿真器：物理引擎 + 渲染（跑 4096 环境的那个）\n"
          "      ↓\n"
          "Isaac Lab 2.1      环境框架：包装成 Gym 接口（reset/step、观测拼接、\n"
          "                   奖励计算、终止判定）\n"
          "      ↓\n"
          "legged_lab         任务层（高擎自己写的）：定义 pi_plus_amp_sym_flat 这个\n"
          "                   具体任务——用哪个机器人、什么奖励、平地还是地形、\n"
          "                   AMP 参考数据在哪\n"
          "      ↓\n"
          "rsl_rl             算法层：PPO 和 AMP 的实现（ActorCritic 网络、GAE、\n"
          "                   判别器、优化器调度）")
Q(doc, "这四层各自负责什么？你改了哪一层？")
A(doc, "Isaac Sim 提供物理，Isaac Lab 提供 Gym 环境抽象，legged_lab 定义具体任务，rsl_rl 提供训练算法。"
       "我改配置主要在 legged_lab 层（奖励权重、命令范围、地形参数），没动过 rsl_rl 的算法实现。")

H3(doc, "★ 必背：Isaac Lab 的 Gym 接口到底做了什么（会被深挖）")
P(doc, "这是「环境框架」这四个字背后的全部内容。核心作用：把 4096 并行的 GPU 物理仿真，"
      "包装成 RL 算法认识的标准接口——算法和仿真器靠这个接口解耦。", 10.5)
CODE(doc, "obs, info = env.reset()\n"
          "while True:\n"
          "    obs, reward, terminated, truncated, info = env.step(action)   # Gymnasium 标准\n"
          "    if terminated or truncated:\n"
          "        obs, info = env.reset()")

P(doc, "① reset() —— 把环境放回起点", 11, True)
CODE(doc, "def reset(self, env_ids):\n"
          "    self.command_generator.reset(env_ids)   # 重新采样速度命令\n"
          "    self.episode_length_buf[env_ids] = 0    # 计时归零\n"
          "    # 关节回默认站姿、速度清零、基座回出生高度 0.39 m、清空观测历史")
P(doc, "★ 关键：不是全部重置，只重置终止的那几个（env_ids）。4096 个环境异步跑、各自计时——"
      "这是并行训练效率的来源。命令的随机采样范围在配置里（vx 范围 -0.5~1.0、每 3–5 秒重采样）——"
      "这就是演示时机器人自己乱走的原因，也是我在相机录制脚本里把它改成 9999 秒才让机器人持续前进的原因。",
      10.5, indent=0.4)

P(doc, "② step() —— 一次完整的前进（六步流水线）", 11, True)
CODE(doc, "输入：20 维动作（4096×20 张量）\n"
          "  ↓ ① 动作映射：裁剪[-100,100] → ×0.25 → +默认姿态 → 索引重排\n"
          "  ↓ ② PD 控制 + 物理推进 × decimation(10) 次 → 共 20ms → 控制 50Hz\n"
          "  ↓ ③ 观测拼装：69 维/帧 × 5 帧历史 = 345 维\n"
          "  ↓ ④ 奖励计算：任务奖励 + AMP 风格奖励\n"
          "  ↓ ⑤ 终止判定（摔倒？超时？）\n"
          "  ↓ ⑥ 对终止的环境自动 reset(env_ids)\n"
          "输出：(obs, reward, reset_buf, extras)")

P(doc, "③ 观测拼接：actor 与 critic 分组", 11, True)
TBL(doc, ["观测项", "内容", "维度"], [
    ("base_ang_vel", "IMU 角速度", "3"),
    ("projected_gravity", "重力在机体系投影", "3"),
    ("velocity_commands", "vx / vy / yaw 命令", "3"),
    ("joint_pos", "关节角 − 默认姿态", "20"),
    ("joint_vel", "关节速度", "20"),
    ("last_action", "上一帧动作", "20"),
    ("合计", "× history_length 5 帧", "69→345"),
], [4.5, 7.0, 3.0])
P(doc, "★ 两个关键机制：① actor_obs 和 critic_obs 分开——actor 只能看真实传感器能测的（不能作弊），"
      "critic 可以看特权信息（真实速度、接触力），这是 Asymmetric Actor-Critic；"
      "② 顺序即契约——这六项的顺序写死在配置里，改了 checkpoint 就不匹配（输入语义错位），"
      "这也是 sim2sim 必须逐行复刻的根本原因。", 10.5, indent=0.4)

P(doc, "④ 奖励计算：20 多个 term 的加权和", 11, True)
P(doc, "任务奖励（正向）：速度跟踪 2.5、转向跟踪 2.5", 10.5, indent=0.4)
P(doc, "正则惩罚（负向）：termination_penalty −200（摔倒重罚）、body_orientation −2、"
      "feet_slide −0.25、feet_force −3e-3、dof_pos_limits −2、energy −1e-3、action_rate −0.01、"
      "undesired_contacts −1（小腿/肩/肘/躯干不该被碰）", 10.5, indent=0.4)
CODE(doc, "总奖励 = Σ(weight × func(...)) × dt  +  amp_reward_coef(0.4) × 判别器风格奖励")
P(doc, "看权重能读出设计意图：termination_penalty −200 是「极度怕摔」，feet_slide −0.25 是「轻微引导」。",
      10.5, indent=0.4)

P(doc, "⑤ 终止判定：terminated 与 truncated 必须分开", 11, True)
CODE(doc, "def check_reset(self):\n"
          "    # 真终止：躯干/小腿/肩/肘触地受力 > 1.0 N\n"
          "    reset_buf = 接触力超阈值\n"
          "    # 截断：回合步数达到上限 2000 步（40 秒）\n"
          "    time_out_buf = self.episode_length_buf >= self.max_episode_length\n"
          "    return reset_buf, time_out_buf        # 两个分开返回")
TBL(doc, ["", "terminated（真终止）", "truncated（截断）"], [
    ("触发", "躯干/小腿/肩/肘受力 > 1 N", "episode_length ≥ 2000 步（40 s）"),
    ("含义", "失败，摔了", "正常到期，不是失败"),
    ("价值估计", "bootstrap=False（不引导后续）", "bootstrap=True（继续引导）"),
], [2.0, 6.5, 6.5])
P(doc, "★ 这就是「365 秒零跌倒」的判定基础：看每次重置时的回合长度——1999→0 是走满 40 秒（truncated），"
      "515→0 是中途摔倒（terminated）。9 次重置全是 1999→0，所以零跌倒。数字本身就说明问题，不依赖看视频。",
      10.5, True, color=GREEN, indent=0.4)

Q(doc, "为什么要区分 terminated 和 truncated？")
A(doc, "因为对价值估计的影响不同。真终止是「这个状态已经没用了」，后续价值要归零（bootstrap=False）；"
       "截断是「时间到了但状态还在正常延续」，应该继续估计后续价值（bootstrap=True）。"
       "混在一起会让 critic 学到错误的目标——把「走满 40 秒」误标成失败。")

P(doc, "③ 三个预训练 checkpoint —— 官方的「训练存档」", 11, True)
TBL(doc, ["文件", "迭代数", "说明"], [
    ("model_27000.pt", "27000", "早期版本"),
    ("model_30000_15.pt", "30000", "后缀 _15 是官方某种配置变体"),
    ("model_40000.pt", "40000", "我们用的主基线"),
], [4.5, 3.0, 7.0])
P(doc, "每个 17 MB，装的是：actor + critic + AMP 判别器 + 优化器状态 + 观测归一化统计。"
      "注意不是只有策略——所以部署前必须导成 TorchScript（见 4.1）。", 10.5, indent=0.4)
Q(doc, "三个 checkpoint 你怎么用的？")
A(doc, "三个我都跑过完整的抗扰测试，结果完全一致（80 N 以下全存活、120 N 全跌倒），"
       "说明这个结论不依赖某个特定 checkpoint。日常基线用 40000 那个。"
       "这么做的目的是排除偶然性——只有一个模型测出边界可能是碰巧，三个一致说明是训练配置的固有性质。")

H3(doc, "★ 必背：checkpoint 里到底装了什么（17 MB 的构成）")
P(doc, "源码依据：rsl_rl 的 AmpOnPolicyRunner.save()（amp_on_policy_runner.py:461）。"
      "⚠ 注意：不是「三个优化器」，是「一个 Adam 优化器管三个参数组」——这个细节说错会被懂 rsl_rl 的面试官戳穿。",
      10.5)
CODE(doc, 'saved_dict = {\n'
          '    "model_state_dict":         policy.state_dict(),         # ① actor + critic\n'
          '    "optimizer_state_dict":     optimizer.state_dict(),      # ④ Adam 动量（3 个参数组）\n'
          '    "discriminator_state_dict": discriminator.state_dict(),  # ③ AMP 判别器\n'
          '    "amp_normalizer":           amp_normalizer,              # ⑤ AMP 奖励归一化\n'
          '    "iter": current_learning_iteration, "infos": infos,\n'
          '    # 若开 empirical_normalization：\n'
          '    "obs_norm_state_dict", "privileged_obs_norm_state_dict"\n'
          '}')

TBL(doc, ["组件", "作用", "训练时", "推理时"], [
    ("① actor", "观测 345 维 → 动作 20 维（MLP 512/256/128 + 可学 log_std）", "需要", "★ 需要"),
    ("② critic", "观测 → 价值 V(s)，算优势 A = 回报 − V 用", "需要", "不需要"),
    ("③ AMP 判别器", "状态-动作 → 风格分数（trunk + amp_linear 两段）", "需要", "不需要"),
    ("④ 优化器状态", "Adam 的 m（一阶动量）/ v（二阶动量），每个参数两份", "续训必需", "不需要"),
    ("⑤ 归一化统计", "obs 标准化的 running mean/var + AMP 奖励尺度的 mean/var", "续训必需", "★ 需要"),
], [2.6, 7.4, 2.0, 2.0])

P(doc, "一个 Adam 管三个参数组（源码 amp_ppo.py:124-130）", 11, True)
CODE(doc, 'params = [\n'
          '    {"params": policy.parameters(),                    "name": "policy"},\n'
          '    {"params": discriminator.trunk.parameters(),       "weight_decay": 5e-3},\n'
          '    {"params": discriminator.amp_linear.parameters(),  "weight_decay": 1e-1},\n'
          ']\n'
          'optimizer = optim.Adam(params, lr=1e-3)   # 一个优化器，三组参数')

P(doc, "体积账单（17 MB 是怎么来的）", 11, True)
TBL(doc, ["内容", "估算", "说明"], [
    ("actor + critic 权重", "~2.8 MB", "各约 344k 参数 × 4 字节"),
    ("AMP 判别器权重", "~0.5 MB", "trunk + 输出头"),
    ("Adam 动量（m + v × 814k 参数）", "~6.5 MB", "★ 最占空间的一块"),
    ("归一化统计 + 序列化开销", "< 1 MB", "345 维的 mean/var + pickle 元数据"),
], [6.0, 3.0, 5.5])
P(doc, "结论：一半以上是优化器状态——这直接说明为什么推理用不上、为什么 TorchScript 只有 1.3 MB（只留 actor）。",
      10.5, True, color=GREEN, indent=0.4)

Q(doc, "为什么 checkpoint 必须存优化器状态和归一化统计？")
A(doc, "两个都会导致「权重没变但行为崩了」。① 优化器动量是 Adam 的「方向记忆」，续训时不带它就等于让 Adam 失忆，"
       "前几百步会剧烈震荡，可能把已经训好的策略搞坏；② 归一化统计决定输入尺度，"
       "如果续训时重新统计，策略收到的输入分布突变，权重没变但行为完全不同。"
       "所以部署时也必须带 normalizer——只导 actor 权重是不够的。")

Q(doc, "为什么部署不需要 critic 和判别器？")
A(doc, "它们是训练期专用。critic 只用于算优势 A = 回报 − V(s) 来更新策略；判别器只用于产生风格奖励。"
       "推理时策略只需要 obs → action 这一条前向路径，所以 TorchScript 里只有 actor（1.3 MB 对比 17 MB）。")

H3(doc, "★ 必背：345 维观测是怎么组成的")
CODE(doc, "每帧 69 维 × 5 帧历史 = 345 维\n"
          "  3  角速度（IMU gyro）\n"
          "  3  重力方向在机体系的投影（由四元数算）\n"
          "  3  速度命令（vx, vy, yaw_rate）\n"
          " 20  关节位置偏差（当前 - 默认站立姿态）\n"
          " 20  关节速度\n"
          " 20  上一帧动作\n"
          " ---- 合计 69")
Q(doc, "为什么观测要 5 帧历史？")
A(doc, "单帧观测看不到运动趋势——不知道关节是在加速还是减速。5 帧历史（50Hz 下 100 毫秒）"
       "让策略能推断速度和加速度，这是运动控制的常用做法。代价是观测维度乘了 5 倍，"
       "但对 MLP 来说 345 维不算大。")

H3(doc, "★ 必背：20 维动作怎么变成关节力矩")
P(doc, "这是 PD 位控的标准链路，四步：", 10.5)
CODE(doc, "① 策略输出 20 维原始动作 a（连续值）\n"
          "② a 裁剪到 [-100, 100]，乘以 action_scale = 0.25  →  增量\n"
          "③ 目标关节角 q_des = 默认站立姿态 + 增量 × 关节方向映射\n"
          "④ PD 控制算力矩：τ = Kp·(q_des - q) - Kd·q̇\n"
          "   物理步长 dt = 0.002s（500Hz），decimation = 10 → 控制频率 50Hz")
Q(doc, "为什么用 PD 位置控制，不直接输出力矩？")
A(doc, "三个原因：① 位置控制对模型误差更宽容——目标角度是物理量，即使 Kp 有偏差，机器人还是会朝目标走；"
       "直接输出力矩一旦符号错了就是灾难；② 真机上的电机驱动器大多本身就是位置环，"
       "策略输出目标角度可以直接对接；③ 位置控制天然带阻尼（Kd 项），比纯力矩平滑。"
       "代价是策略的响应速度受 Kp 限制。")
Q(doc, "Kp、Kd 的数值是多少？从哪来？")
A(doc, "从官方配置里读的（不是我们调的），各关节分档：髋/大腿/膝 Kp=80、踝关节 60、手臂 30。"
       "Kd 大致按比例配：腿部 1.1、踝 1.2、手臂 0.6。用官方值是为了保证 sim2sim 两边一致。")

H3(doc, "★ 必背：Kp / Kd 是什么（驱动增益）")
P(doc, "「驱动增益」= PD 控制器的两个参数。公式：τ = Kp·(q_des − q) − Kd·q̇。", 10.5)
TBL(doc, ["参数", "含义", "单位", "调大的后果", "调小的后果"], [
    ("Kp（刚度）", "偏离目标多远，就施多大力矩拉回来", "N·m/rad", "跟得紧、响应快，但容易震荡过冲", "软塌塌、站不稳"),
    ("Kd（阻尼）", "转得越快，反向力矩越大，抑制震荡", "N·m·s/rad", "稳但迟钝（像在糖浆里动）", "有弹性但抖"),
], [2.5, 5.5, 2.0, 3.0, 3.0])
P(doc, "直觉：Kp 是弹簧硬度，Kd 是减震器阻尼。Kp 调高必须同步加 Kd，否则像没装减震器的车。",
      10.5, indent=0.4)

P(doc, "本项目实际数值（能说出来是加分项）", 11, True)
TBL(doc, ["关节", "Kp", "Kd", "为什么这个值"], [
    ("髋 pitch/roll、大腿、膝", "80", "1.1", "承重大关节，高刚度撑住身体"),
    ("踝 pitch/roll", "60", "1.2", "唯一接触地面，略柔以吸收冲击；阻尼最高防震"),
    ("肩 pitch/roll、上臂、肘", "30", "0.6", "手臂不承重，低刚度够用"),
], [5.5, 1.5, 1.5, 7.0])
P(doc, "量级感受：Kp=80 表示「关节偏 0.1 弧度（5.7°）就施加 8 N·m 力矩」；整机 10.98 kg（自重约 108 N），"
      "所以这些关节的力矩能力相当强。", 10.5, indent=0.4)

Q(doc, "为什么 Kp/Kd 是 Sim2Real 的一类误差来源？")
A(doc, "仿真里是理想值，真机有四个偏差：① 电机力矩上限（饱和）——仿真要 80 N·m、真机只能出 40，腿撑不住；"
       "② 减速器间隙与柔性——目标角和实际角有滞后；③ 电流环延迟——Kd 项（速度反馈）部分失效，引起震荡；"
       "④ 驱动器内部还有一层 PD，级联后等效增益和设定值不同。这四点就是误差追踪表里「驱动器」那一类的含义，"
       "也是真机必须先跑 STANDBY 安全模式的原因。")

Q(doc, "为什么 sim2sim 必须用同一组 Kp/Kd？")
A(doc, "因为如果不一致，跨引擎对比就失去意义——你分不清性能差异来自「引擎物理不同」还是「PD 参数不同」。"
       "所以我把 Isaac 训练时的增益原样搬到了 MuJoCo 侧，这是「逐行复刻」的一部分。")

H3(doc, "★ 必背：三个环节各自的含义（观测构建 / PD 控制 / 动作映射）")
P(doc, "简历里「逐行复刻官方链路的观测构建、PD 控制、动作映射」这三个词，是被追问的高危区。"
      "它们其实是「策略与仿真器之间的三道翻译」。", 10.5)

P(doc, "① 观测构建（observation construction）", 11, True)
P(doc, "把仿真器内部散落的一堆数据，按固定顺序拼成一个向量喂给网络。仿真器里有的是："
      "sensor 读的角速度、由四元数算出的重力投影、速度命令、关节角、关节速度、上一帧动作——"
      "这些必须按训练时的顺序拼成 69 维，再叠 5 帧历史成 345 维。", 10.5, indent=0.4)
P(doc, "★ 为什么必须逐行复刻：差一个位置，策略收到的输入语义就错位了（比如把角速度当成重力投影），"
      "策略会立刻乱动甚至摔倒。所以「复刻」不是抄代码，是保证输入语义完全对齐。", 10.5, True, color=RED, indent=0.4)

P(doc, "② PD 控制（PD control）", 11, True)
P(doc, "策略输出的不是力矩，是目标关节角度。PD 控制器把目标角度换算成电机力矩指令："
      "τ = Kp·(q_des − q) − Kd·q̇。Kp 是刚度（偏离目标多少就施加多大力矩拉回来），"
      "Kd 是阻尼（转得越快反向力矩越大，防止过冲震荡）。", 10.5, indent=0.4)
P(doc, "为什么必须有这一层：真实电机吃的是电流/力矩，它不理解「我要到 30 度」。"
      "策略出位置目标、PD 负责跟踪，是人形运控的标准做法——对模型误差宽容，比直接出力矩安全。", 10.5, indent=0.4)

P(doc, "③ 动作映射（action mapping）", 11, True)
CODE(doc, "action = policy(obs)                        # 20 个连续值\n"
          "action = clip(action, -100, 100)           # ① 裁剪，防输出爆炸\n"
          "increment = action * 0.25                  # ② 缩放（action_scale）\n"
          "q_des = default_dof_pos + increment        # ③ 叠加到默认站立姿态\n"
          "q_des_mj = q_des[isaac_to_mujoco_idx]      # ④ 关节顺序映射 ★最易错")
P(doc, "第 ④ 步是 sim2sim 的头号坑：Isaac 与 MuJoCo 的关节索引顺序不同。差一个，机器人就会做出完全荒谬的动作。"
      "我第一版就踩过这个坑。", 10.5, indent=0.4)

H3(doc, "★ 必背：两个引擎的关节顺序为什么不同（真实对照表）")
P(doc, "MuJoCo 的顺序（从 pi_plus.xml 读出，去掉 floating base）——按「左右肢体」分组：", 10.5)
CODE(doc, " 0 l_hip_pitch      10 r_hip_pitch\n"
          " 1 l_hip_roll       11 r_hip_roll\n"
          " 2 l_thigh          12 r_thigh\n"
          " 3 l_calf           13 r_calf\n"
          " 4 l_ankle_pitch    14 r_ankle_pitch\n"
          " 5 l_ankle_roll     15 r_ankle_roll\n"
          " 6 l_shoulder_pitch 16 r_shoulder_pitch\n"
          " 7 l_shoulder_roll  17 r_shoulder_roll\n"
          " 8 l_upper_arm      18 r_upper_arm\n"
          " 9 l_elbow          19 r_elbow\n"
          "    └── 左腿6 + 左臂4 ──┘   └── 右腿6 + 右臂4 ──┘")
P(doc, "Isaac 的顺序（从映射数组反推）——按「关节类型层」分组：", 10.5)
CODE(doc, " 0 l_hip_pitch      10 r_thigh\n"
          " 1 l_shoulder_pitch 11 r_upper_arm\n"
          " 2 r_hip_pitch      12 l_calf\n"
          " 3 r_shoulder_pitch 13 l_elbow\n"
          " 4 l_hip_roll       14 r_calf\n"
          " 5 l_shoulder_roll  15 r_elbow\n"
          " 6 r_hip_roll       16 l_ankle_pitch\n"
          " 7 r_shoulder_roll  17 r_ankle_pitch\n"
          " 8 l_thigh          18 l_ankle_roll\n"
          " 9 l_upper_arm      19 r_ankle_roll")
P(doc, "★ 只有第 0 个碰巧一样，第 1 个就完全不同（MuJoCo 是 l_hip_roll，Isaac 是 l_shoulder_pitch）。", 10.5, True, color=RED, indent=0.4)

P(doc, "所以需要两个方向的映射数组（项目真实代码）", 11, True)
CODE(doc, "# 策略输出(Isaac顺序) → MuJoCo 顺序\n"
          "ISAAC_TO_MUJOCO_IDX = [0, 4, 8, 12, 16, 18, 1, 5, 9, 13,\n"
          "                       2, 6, 10, 14, 17, 19, 3, 7, 11, 15]\n"
          "# 从 MuJoCo 读状态 → 拼 Isaac 顺序的观测\n"
          "MUJOCO_TO_ISAAC_IDX = [0, 6, 10, 16, 1, 7, 11, 17, 2, 8,\n"
          "                       12, 18, 3, 9, 13, 19, 4, 14, 5, 15]\n"
          "\n"
          "# 观测：dof_pos[MUJOCO_TO_ISAAC_IDX]     ← 重排成 Isaac 顺序\n"
          "# 动作：target[ISAAC_TO_MUJOCO_IDX]      ← 重排成 MuJoCo 顺序")

P(doc, "为什么两个引擎顺序不同（根源）", 11, True)
TBL(doc, ["", "排列依据"], [
    ("MuJoCo（MJCF）", "按 body 树遍历顺序——从根往下逐个 body，每个 body 的关节依次编号，所以左边整条链先排完"),
    ("Isaac（URDF）", "按关节在 URDF 里的声明顺序，通常按「关节类型」写（所有 hip_pitch 一起、所有 hip_roll 一起）"),
], [4.0, 11.0])
P(doc, "根本原因：MJCF 以运动树为骨架，URDF 以关节为条目——两套格式的组织哲学不同。", 10.5, indent=0.4)

Q(doc, "不映射会怎样？")
A(doc, "现象不是「走不好」，而是「动作完全不像走路」——腿向后扭、手臂乱甩、立刻摔倒。"
       "因为策略说「左髋偏航转 10 度」，MuJoCo 执行成了「左胯俯仰转 10 度」；"
       "策略说「右大腿抬 30 度」，MuJoCo 以为「右臂上抬 30 度」。第一次遇到很难立刻想到是索引问题。")

P(doc, "一句话总结（背这段）", 11, True)
P(doc, "「这三件事是 sim2sim 一致性的全部内容：观测构建决定策略看到什么（345 维的拼装顺序和历史帧数必须"
      "与训练一致）；动作映射决定策略输出怎么变成关节目标（缩放系数、默认姿态、关节索引顺序，差一个就乱动）；"
      "PD 控制决定目标角度怎么变成力矩（策略不直接出力矩，PD 负责跟踪）。我逐行复刻官方脚本就是为了保证"
      "这三件事语义完全一致——这样我的 MuJoCo 环境才能代表官方的 Isaac 环境。」",
      10.5, True, color=GREEN, indent=0.4)

H3(doc, "★ 必背：为什么自建无头评测环境（官方脚本的四个不足）")
Q(doc, "官方不是有 sim2sim 脚本吗，为什么自己写一套？")
A(doc, "官方那套是给人现场演示用的，我的需求是批量、可对比的定量实验——四点不匹配，"
       "所以我在它的基础上重写了一版。")

P(doc, "① 强制开 GUI，不能无头批量", 11, True)
CODE(doc, "# 官方 sim2sim_pi_plus.py:177 / 371\n"
          "self.viewer = mujoco_viewer.MujocoViewer(self.model, self.data)\n"
          "self.viewer.render()          # 每步渲染，必须实时")
P(doc, "带窗口就必须按实时节拍跑（否则画面飞了），无法加速、无法并行。我的无头版去掉渲染后快 5–10 倍——"
      "36 组实验（3 checkpoint × 4 档推力 × 3 档摩擦）可以写个 for 循环自动跑完。", 10.5, indent=0.4)

P(doc, "② 参数缺失：没有扰动和摩擦注入", 11, True)
TBL(doc, ["官方只有 4 个参数", "我需要但官方没有"], [
    ("--task / --policy / --model / --duration",
     "--push 80（推力牛顿）、--push_times 50,100（注入时刻）、--push_dur 0.5（持续时长）、"
     "--friction 0.4（地面摩擦覆盖）、--maxspeed（关实时节拍）"),
], [5.5, 9.5])
P(doc, "没有这些参数，扰动和摩擦消融就做不了——而这两组消融正是简历上「抗扰边界 40–80 N」"
      "和「摩擦三档零跌倒」的数据来源。", 10.5, indent=0.4)

P(doc, "③ 无遥测输出：只能在窗口里肉眼看", 11, True)
P(doc, "官方脚本不输出任何数据。我需要的是：", 10.5, indent=0.4)
CODE(doc, "每 250 步：仿真时间 / 步数 / 重置次数 / 平均奖励\n"
          "每次重置：重置时的回合长度（判断自然到期 vs 中途摔倒）\n"
          "实验结束：CSV 一行 (tag, push, friction, 时长, 重置数, 回合长度列表, 平均奖励)")
P(doc, "没有这些，「抗扰边界」和「零跌倒」就只能靠肉眼判断——不可复现、不可对比、写不进报告。",
      10.5, indent=0.4)

P(doc, "④ 键盘控制与全局变量冲突（顺带修的一个 bug）", 11, True)
CODE(doc, "# 官方：obs 每帧用全局变量覆盖\n"
          "self.command_vel[0] = x_vel_cmd        # 第 313 行\n"
          "# 但键盘回调改的是 self.command_vel\n"
          "def adjust_command_vel(self, idx, increment):\n"
          "    self.command_vel[idx] += increment  # 下一帧就被覆盖 → 键盘无效")
P(doc, "★ 讲这条要注意措辞：不要说「官方代码写错了」，说「官方脚本是给现场演示用的，"
      "交互逻辑和自动化需求不完全一致，我按自己的需求改了一版」。", 10.5, True, color=RED, indent=0.4)

Q(doc, "那你自己写的版本，策略行为还对得上官方吗？（关键追问）")
A(doc, "对。观测构建和 PD 控制是逐行对照官方脚本的——这两部分必须一致，否则策略行为就变了。"
       "我改的只是外围：参数（加扰动/摩擦注入）、输出（遥测 + CSV）、运行方式（去渲染、可无头批量）。"
       "验证方式：用官方 checkpoint 跑，速度 0.51 m/s 与官方口径一致——说明我的环境是可信的。")

P(doc, "一句话总结（背这段）", 11, True)
P(doc, "「官方有 sim2sim 脚本，但它是给人现场演示用的——强制开 GUI、只有四个参数、不输出任何数据。"
      "我要做的是批量可对比的定量实验：3 个 checkpoint × 4 档推力 × 3 档摩擦 = 36 组，需要脚本化跑完、"
      "自动统计摔倒次数、结果写 CSV。所以我在它基础上重写了一版：去掉渲染依赖（无头，快 5–10 倍）、"
      "加了扰动和摩擦参数化注入、加了遥测和 CSV 输出。观测构建和 PD 逻辑是逐行对照官方脚本的——"
      "核心逻辑复刻、外围改造。验证方式是官方 checkpoint 跑出 0.51 m/s，与官方口径一致。」",
      10.5, True, color=GREEN, indent=0.4)

H3(doc, "365 秒零跌倒是怎么测的")
Q(doc, "「365 秒零跌倒」这个数字怎么来的？")
A(doc, "在 Isaac 里用官方 checkpoint 回放，我写了一个带仪表的重放脚本，记录仿真时间、"
       "步数、回合重置次数和每次重置时的回合长度。判定逻辑很简单：如果回合长度达到上限（2000 步 / 40 秒）"
       "才重置，说明是正常到期；如果是中途重置（比如 500 步）就是摔了。"
       "跑 365 秒过程中 9 次重置全部是 1999 步到期，一次都没中途终止，所以是零跌倒。"
       "这个判定比看视频可靠——数字不会骗人。")

# ---- 2.4 W2
H2(doc, "2.4 W2 AMP 自训练与双引擎验证（简历最重的一条）")
P(doc, "简历原文：「Isaac Sim 4096 并行环境训练 15000 迭代，奖励 -2→95、回合长度 17→998 步；"
       "策略零微调迁移 MuJoCo，平地 0.45 / 教室 0.44 m/s，达官方基线 87–88%」", 10, color=GRAY)

H3(doc, "★ 最高危追问：你的策略和官方的有什么关系？")
P(doc, "这是简历里「从零训练」四个字引发的必然追问，答不好会被质疑「你的工作在哪」。"
      "核心答案：同一套训练配置下的两个独立训练实例——不是微调，是同学关系。", 10.5)

P(doc, "先讲清楚边界（主动说，不等对方问）", 11, True)
TBL(doc, ["是官方提供的", "是我做的"], [
    ("训练框架（Isaac Lab + legged_lab + rsl_rl）", "云端环境搭建（4096 环境跑通，26 个坑）"),
    ("任务定义（345 维观测 / 20 维动作空间）", "训练执行与监控（15000 迭代、三档 checkpoint 验证）"),
    ("奖励结构与 AMP 判别器设计", "跨引擎验证（Isaac → MuJoCo，87–88%）"),
    ("★ AMP 参考动作数据（决定「什么步态算自然」）", "消融工具（参数化推力 / 摩擦注入）"),
    ("PPO 超参（clip 0.2、γ0.99、lr1e-3 等）", "场景重建（197 万点 → 教室场景）"),
], [7.0, 8.0])
P(doc, "★ 最关键一条：AMP 参考动作数据是官方的。这意味着「走得像人」这件事由官方数据定义，"
      "不是我们采的。面试官如果懂 AMP 一定会问「参考动作哪来的」——必须诚实说这是官方数据。",
      10.5, True, color=RED, indent=0.4)

P(doc, "「从零训练」的确切含义", 11, True)
CODE(doc, "model_0.pt    ← 训练刚开始的存档 = 随机初始化权重\n"
          "  平均奖励 -2.15\n"
          "  回合长度 17 步（0.3 秒就摔）\n"
          "\n"
          "model_14999.pt ← 我训练 15000 迭代后的结果\n"
          "  平均奖励 95\n"
          "  回合长度 998 步（顶到上限）\n"
          "\n"
          "官方 model_40000 = 官方用自己的配置训 40000 次的结果\n"
          "→ 两者是「同一套配置、不同训练量」的两个独立训练结果，不是微调关系")
Q(doc, "所以你的策略和官方是微调关系吗？")
A(doc, "不是。我没有加载官方的任何权重，是从随机初始化开始训的（model_0 的奖励负 2、回合 17 步就是证据）。"
       "关系更像「同一门课的两个学生」——同一套教材（框架+任务定义+参考数据）、同样的老师（AMP 判别器），"
       "但训练时长不同：我 15000 次、官方 40000 次，所以性能在 87–88%。")

Q(doc, "那你的工作体现在哪？（关键问题）")
A(doc, "三个层面。① 环境：把训练环境在云端从零搭起来并能稳定跑 4096 环境，踩了 26 个坑，"
       "最后固化成 20 分钟可重建的脚本；② 验证：训练出来的策略是不是真的有用——我做了跨引擎验证"
       "（Isaac 训、MuJoCo 验，87–88% 说明没有过度拟合训练引擎）和消融（抗扰边界、摩擦鲁棒性）；"
       "③ 工具：写了一套参数化消融工具和无头评测框架，让后续实验能自动化、结果可复现。"
       "算法创新不是这个项目的目标——价值在全链路打通和可验证性，而不是发明新算法。")

Q(doc, "为什么不自己设计奖励，或者换别的算法？")
A(doc, "项目周期只有三周，优先建立可信的基线。用官方配置的好处是对比公平——同环境、同奖励、"
       "只有训练量不同，性能差异就能干净地归因到训练量。如果一开始就改奖励，性能下降时分不清"
       "是奖励设计问题还是训练量不足。改奖励和上 DR 是下一步，消融工具已经就绪，改起来很快。")

Q(doc, "用官方配置训出来的策略，算你的成果吗？")
A(doc, "训练过程是我做的，但算法和任务定义是官方的。所以我在简历上写的是「完成策略复现、自训练、"
       "跨引擎验证与消融」，不是「提出新算法」。这个项目的定位是打通 Sim2Real 全链路并把每一步量化，"
       "不是算法研究。")
P(doc, "★ 这一问答的要点：诚实划清边界，反而显得你清楚自己在做什么。硬吹「我训出了超过官方的策略」"
      "会被一追问就露——而且实际上我们确实只有官方 37.5% 的训练量。", 10.5, True, color=GREEN, indent=0.4)

H3(doc, "★ 必背：三个网络的输入输出与配合（actor / critic / 判别器）")
P(doc, "这是理解 AMP+PPO 训练循环的核心。面试问「actor 输入多少维」「critic 有什么用」「判别器怎么配合」都在这里。",
      10.5)
TBL(doc, ["网络", "输入", "输出", "一句话作用", "类比"], [
    ("actor", "345 维（69×5 帧历史）", "20 维动作均值", "决定做什么", "运动员"),
    ("critic", "370 维（74×5 帧，含特权信息）", "1 维状态价值 V(s)", "评估局面值多少", "积分裁判"),
    ("AMP 判别器", "52 维（单帧，无历史）", "1 维风格分数", "定义什么动作算好", "技术裁判"),
], [2.2, 4.2, 3.0, 3.5, 2.0])

P(doc, "输入维度的差异（有讲究）", 11, True)
CODE(doc, "actor   69 维/帧 × 5 = 345     3 角速度 + 3 重力 + 3 命令\n"
          "                              + 20 关节位置 + 20 关节速度 + 20 上一动作\n"
          "\n"
          "critic  74 维/帧 × 5 = 370     同上 + ★3 根节点真实线速度 + ★2 足部接触标志\n"
          "\n"
          "判别器  52 维（单帧）          20 关节位置 + 20 关节速度\n"
          "                              + ★12 手脚末端在机体系下的位置")
P(doc, "★ critic 多的两项是「特权信息」：真实根速度（真机测不到，只能靠 IMU 积分估计）、"
      "足部接触标志（真机没有足底压力传感器）。这叫 Asymmetric Actor-Critic——critic 在仿真里看得多、"
      "估得准，帮 actor 学到更好的策略；部署时不需要 critic，所以 actor 不需要这些信息。",
      10.5, True, color=RED, indent=0.4)
P(doc, "★ 判别器不含速度命令、不含历史帧：风格与命令无关（不管走多快，「像不像人」是同一件事）；"
      "单帧姿态 + 末端位置就足以判断风格，不需要时序。", 10.5, True, color=RED, indent=0.4)

P(doc, "一个 iter 里的配合（闭环）", 11, True)
CODE(doc, "① 采集（参数全冻结）\n"
          "   actor 看 obs → 动作 a → 环境执行 → 任务奖励 r_task\n"
          "   判别器看 (关节状态+末端位置) → 风格分 → r_style\n"
          "   总奖励 r = r_task + 0.4 × r_style → 存进 buffer\n"
          "\n"
          "② 更新（20 次梯度下降）\n"
          "   critic 算 V(s) → 优势 A = 回报 − V(s)（用更新前的 critic，detach）\n"
          "   actor 用 A 加权更新（PPO clip）→ 高优势动作概率↑\n"
          "   critic 回归更新 → 让 V(s) 逼近真实回报\n"
          "   判别器对抗更新 → 努力区分 expert 与 policy")

TBL(doc, ["如果缺了", "后果"], [
    ("判别器", "没有风格奖励，只能靠手工 reward 设计（退化成普通 PPO）"),
    ("critic", "无法算优势，策略梯度方差极大（退化成 REINFORCE，训练极慢）"),
    ("actor", "没有策略，无从部署"),
], [3.0, 12.0])

Q(doc, "为什么 AMP 的奖励信号不会像手工 reward 那样饱和？")
A(doc, "因为判别器和策略是此消彼长的：策略变强、动作更像人 → 判别器更难区分、必须变强 → "
       "判别器变强又让奖励更严格 → 策略必须更努力。这个循环让奖励信号始终有效。"
       "对比手工 reward：一旦策略达到目标（比如高度保持在 0.35m），偏差归零、梯度消失，就学不动了。"
       "这是 AMP 能训到 15000 iter 还在进步的根本原因。")

P(doc, "一句话总结（背这段）", 11, True)
P(doc, "「三个网络分工不同：actor 决定做什么（345 维观测 → 20 维动作），critic 评估局面值多少"
      "（370 维含特权信息 → 1 维价值），判别器定义什么动作算好（52 维关节与末端位置 → 1 维风格分）。"
      "配合方式是闭环：判别器的风格分变成奖励，critic 用这个奖励学价值、算出优势交给 actor 更新，"
      "actor 的新动作又被判别器评估。缺一个都不行——没判别器就没风格奖励，没 critic 梯度方差太大。"
      "最关键是判别器和策略此消彼长，所以奖励不会饱和。部署时只剩 actor。」",
      10.5, True, color=GREEN, indent=0.4)

H3(doc, "★ 必背：AMP 是什么，为什么用它")
Q(doc, "介绍一下 AMP，为什么不用传统 reward？")
A(doc, "AMP 是 Adversarial Motion Priors，用判别器替代手工奖励设计。原理："
       "判别器的任务是区分「策略产生的动作」和「参考动作数据」；判别器给的分数被当作风格奖励，"
       "策略的目标是让自己的动作越来越像参考数据、骗过判别器。"
       "好处三个：① 不用给 20 个关节逐个设计奖励权重（手工设计极其繁琐且容易调坏）；"
       "② 天然学到自然的步态，因为参考数据就是真人动作；③ 奖励信号随策略水平自适应——"
       "策略变强了判别器也会变强，训练信号不会消失。"
       "本质是 GAN 思想用在 RL 上：策略是生成器，判别器是评委。")
Q(doc, "那它还用手工设计的奖励吗？")
A(doc, "用，但是混合的。AMP 的奖励是两部分相加：amp_reward_coef × 判别器风格奖励 + 少量任务奖励。"
       "配置里 amp_reward_coef = 0.4，参考动作数据预加载了 20 万条转移（amp_num_preload_transitions）。"
       "任务奖励主要是速度跟踪这类明确目标，风格奖励负责「怎么走好看」。")
Q(doc, "判别器崩了怎么办？")
A(doc, "看两条曲线：amp_policy_pred（判别器给策略动作的打分）和 amp_expert_pred（给参考数据的打分）。"
       "健康状态是判别器能区分两者、分数有差距；如果差距归零说明判别器失效"
       "（被策略骗过了或者根本没学到）。对策：降低判别器学习率、加梯度惩罚"
       "（Loss/amp_grad_pen 这条曲线）、或者减少判别器更新频率。")

H3(doc, "★ 必背：两条判别器曲线怎么看（amp_expert_pred / amp_policy_pred）")
P(doc, "这是 TensorBoard 里最容易被追问的一组曲线，要能讲清「它们分别是什么」+「为什么要看差距」。", 10.5)
CODE(doc, "参考动作 ──→ 判别器 ──→ amp_expert_pred   （给「真货」打的分，应该高）\n"
          "策略动作 ──→ 判别器 ──→ amp_policy_pred   （给「仿品」打的分，一开始低）\n"
          "\n"
          "同一台判别器，两种输入，两条曲线 —— 单看一条判断不了健康状态")
P(doc, "三种状态（要能描述出来）", 11, True)
TBL(doc, ["阶段", "两条曲线", "说明"], [
    ("训练初期", "expert 高、policy 低（差距大）", "正常：策略在摔，判别器一眼认出「这不是人走的」"),
    ("训练中期", "expert 稳定、policy 上升（差距缩小）", "正常：策略越来越像，判别器仍能区分"),
    ("判别器塌了", "两者接近同一水平且都很低", "不健康：判别器输出常数，什么也分不出来"),
    ("策略追平", "policy ≈ expert", "两种可能：真学会了，或判别器太弱被骗过——看实际行走表现判断"),
], [2.5, 6.5, 6.0])
Q(doc, "amp_policy_pred 上升就说明训练好吗？")
A(doc, "不一定。要有两个前提：① amp_expert_pred 保持稳定（没塌）；② 实际回放验证确实能走。"
       "如果两条一起塌到同一水平，那是判别器崩了、策略收不到有效信号，属于假进步。"
       "所以我判断训练质量是「曲线 + 回放」双确认，不看单一指标。")
Q(doc, "梯度惩罚（amp_grad_pen）有什么用？")
A(doc, "判别器如果太强（几乎完美区分），给策略的梯度会趋近 0——策略收不到学习信号。"
       "梯度惩罚约束判别器梯度的幅值（WGAN-GP 的思路），让它「能区分但不到极端」，"
       "保持对策略有指导意义的梯度。这三条曲线是配套看的：expert/policy 看区分度，grad_pen 看判别器是否过强。")

H3(doc, "★ 必背：训练超参（会被追问）")
TBL(doc, ["参数", "值", "含义"], [
    ("并行环境数", "4096", "单卡 4090，显存 10.6 GB / 24 GB"),
    ("总迭代", "15000", "每 iter = 4096 环境 × 24 步采样"),
    ("网络结构", "MLP [512, 256, 128]，ELU", "actor 和 critic 同构"),
    ("PPO clip", "0.2", "概率比偏离超过 20% 就裁剪"),
    ("γ / λ", "0.99 / 0.95", "折扣因子 / GAE 参数"),
    ("学习率", "1e-3，adaptive", "按 KL 目标 0.01 自适应调整"),
    ("每 iter 更新", "5 epoch × 4 mini-batch", "num_learning_epochs=5, num_mini_batches=4"),
    ("熵系数 / 价值系数", "0.005 / 1.0", "探索强度 / 价值损失权重"),
    ("梯度裁剪", "1.0", "max_grad_norm"),
    ("对称性增强", "开启", "左右对称步态的数据增强（symmetry）"),
], [3.5, 4.5, 6.0])

H3(doc, "★ 必背：iter（迭代）到底是什么")
P(doc, "iter = iteration（迭代）。一句话：一次「采集数据 → 更新网络」的完整循环，就是一个 iter。", 10.5)
CODE(doc, "iter 开始\n"
          "├─ ① 采集：4096 个环境各跑 24 步 → 收集 98,304 条经验\n"
          "└─ ② 更新：用这批数据训练网络 → 5 epoch × 4 mini-batch = 更新 20 次\n"
          "iter 结束 → 进入下一个 iter        15000 iter = 把这个循环重复 15000 次")
P(doc, "类比：学生做题——做一套题（采集）→ 对答案总结错因调整方法（更新）→ 再做下一套。", 10.5, indent=0.4)

P(doc, "★ 三个时间尺度必须分清（面试极易混淆）", 11, True)
TBL(doc, ["单位", "含义", "我们的数值"], [
    ("step（步）", "一次控制动作", "20 ms（50Hz）"),
    ("episode（回合）", "从 reset 到摔倒/超时", "2000 步 = 40 秒"),
    ("iter（迭代）", "一次采集 + 更新", "98,304 条数据 ≈ 2.6 秒墙钟"),
    ("训练全程", "15000 iter", "11 小时 / 14.7 亿步"),
], [3.5, 7.0, 5.0])
P(doc, "换算：1 iter 里每个环境走 24 步 = 0.48 秒仿真时间；"
      "15000 iter ≈ 22.7 iter/分钟 ≈ 2.6 秒/iter；1 个 episode（2000 步）≈ 83 个 iter 的时长。",
      10.5, indent=0.4)

Q(doc, "日志里的「Learning iteration 100/15000」是什么意思？")
A(doc, "已经完成 100 轮「采集+更新」，不是 100 步、也不是 100 个回合。日志每 10 个 iter 打印一次，所以下一个是 110。")

Q(doc, "为什么用 iter 记进度，不用步数？")
A(doc, "因为 iter 才是「学习」的单位——每次 iter 结束网络都更新了一遍。步只是数据采集粒度，"
       "15000 iter 里有 14.7 亿步，数字太大不适合当进度。类比：健身不会说「做了 3000 次肌肉收缩」，"
       "而说「做了 5 组」——iter 就是那「5 组」。")

H3(doc, "★ 必背：参数在哪里更新、什么时候更新（源码三层结构）")
P(doc, "面试官问这个是在确认你懂 on-policy——采集和更新是分开的两段，不是边跑边学。", 10.5)
P(doc, "参数存在哪：GPU 显存里的 tensor —— actor 权重、critic 权重、判别器权重、Adam 的 m/v。", 10.5, indent=0.4)

P(doc, "三层代码结构（带行号，能报出来很有说服力）", 11, True)
CODE(doc, "# runners/amp_on_policy_runner.py\n"
          "for it in range(start_iter, tot_iter):          # 每个 iter\n"
          "    with torch.inference_mode():                 # ★采集阶段：禁止建梯度图\n"
          "        for _ in range(self.num_steps_per_env):  # 24 步\n"
          "            actions = self.alg.act(obs, ...)     # 用当前策略采样\n"
          "            obs, rewards, dones = self.env.step(actions)\n"
          "            self.storage.add_transitions(...)    # 存进 buffer\n"
          "    loss_dict = self.alg.update()                # ← 326 行：更新阶段入口\n"
          "\n"
          "# algorithms/amp_ppo.py\n"
          "def update(self):                                # ← 224 行\n"
          "    for epoch in range(5):                       # num_learning_epochs\n"
          "        for batch in mini_batches:               # num_mini_batches = 4\n"
          "            self.optimizer.zero_grad()           # ← 445 行：清梯度\n"
          "            loss.backward()                      # 反向传播\n"
          "            clip_grad_norm_(..., 1.0)            # ← 458 行：梯度裁剪\n"
          "            self.optimizer.step()                # ★ 459 行：参数真正被改（20 次/iter）")

P(doc, "时间线", 11, True)
CODE(doc, "iter 开始\n"
          "├─ 采集阶段（约 2 秒）★ 参数完全冻结：24 步 × 4096 环境，同一策略版本\n"
          "├─ 更新阶段（约 0.5 秒）★ 参数被改 20 次：5 epoch × 4 batch\n"
          "└─ iter 结束 → 下一个 iter 用新参数采集")

Q(doc, "采集的时候参数会变吗？")
A(doc, "不会。整个采集包在 torch.inference_mode() 里——不只是省显存，它明确禁止建梯度图，参数绝对冻结。"
       "所以 24 步里的所有决策都来自同一个策略版本。这也是 rollout 不能太长的根本原因："
       "如果采 128 步，后 100 步的数据还是这个策略产生的，但更新时策略已经变了，数据就过时了。")

Q(doc, "为什么同一个 iter 里能连续更新 20 次不会跑偏？")
A(doc, "因为 PPO 的 clip 限制单次更新幅度：概率比 r = π_new/π_old 偏离超过 ±20%（clip_param=0.2）就裁剪，"
       "梯度归零。所以 20 次连续梯度下降是安全的——如果没有 clip，20 次会把策略推飞。"
       "另外还有梯度裁剪（max_grad_norm=1.0）和自适应学习率（按 KL 0.01 调整）三层保护。")

P(doc, "一句话总结（背这段）", 11, True)
P(doc, "「参数在 GPU 显存里，是 actor/critic/判别器的权重。更新分两阶段：采集阶段 4096 环境跑 24 步、"
      "参数完全冻结（代码整个包在 inference_mode 里）；然后进入更新阶段，用这 9.8 万条数据做 "
      "5 epoch × 4 mini-batch 共 20 次 optimizer.step()，每次之前清梯度、做梯度裁剪。"
      "更新完立刻用于下一轮采集——这就是 on-policy：数据必须由当前参数产生。"
      "20 次连续更新不会跑偏，靠的是 clip 限制单次幅度。」", 10.5, True, color=GREEN, indent=0.4)

H3(doc, "★ 必背：「每 iter = 4096 环境 × 24 步采样」怎么理解（含换算）")
P(doc, "一个 iter（iteration）是 PPO 的一次「采集 → 更新」循环：先让所有环境跑一段收集数据，再用这批数据训网络。", 10.5)
CODE(doc, "num_envs          = 4096   并行环境数\n"
          "num_steps_per_env = 24     每个环境每次采多少控制步（rollout 长度）\n"
          "\n"
          "一个 iter 的样本量 = 4096 × 24 = 98,304 条转移\n"
          "每条转移 = (obs, action, reward, next_obs, done)")
P(doc, "时间与经验量换算（面试可以现场算）", 11, True)
TBL(doc, ["换算", "结果"], [
    ("每环境每 iter 的仿真时间", "24 步 × 20 ms/步（50Hz）= 0.48 秒"),
    ("每环境全程经历", "15000 iter × 0.48 s = 7200 s = 2 小时"),
    ("全部机器人总经验", "4096 × 2 小时 = 8192 小时的机器人经验"),
    ("实际墙钟", "11 小时（4096 并行带来的加速）"),
    ("总步数", "4096 × 24 × 15000 = 14.7 亿步"),
], [5.5, 10.0])

Q(doc, "为什么 rollout 长度是 24，不是更多或更少？")
A(doc, "rollout 长度是权衡：太短（如 8）每次更新样本太少、梯度噪声大；太长（如 128）后面采的数据是旧策略产生的，"
       "而 PPO 是 on-policy，要求数据尽量新——数据过时会导致更新方向不准。24–32 是运控任务的常见值。"
       "注意 24 不是「总共只有 24 步」，而是 4096 个环境各采 24 步，合起来 9.8 万条。")

Q(doc, "为什么用 4096 环境而不是 1024？")
A(doc, "同样的墙钟时间能采到 4 倍样本。我前期试训练用的是 1024 环境、598 iter，累计 1472 万步；"
       "正式训练换成 4096 环境、15000 iter，累计 14.7 亿步——样本量差 100 倍。"
       "RL 训练的效果主要由「总共经历多少」决定，所以并行环境数是提速的核心杠杆。")
P(doc, "⚠ 易混淆：1472 万（1024 环境 × 598 iter，试训练）和 14.7 亿（4096 环境 × 15000 iter，正式训练）"
      "都以 1472 开头但差 100 倍。被问「训练量」时要答 14.7 亿（正式训练那次）。",
      10.5, True, color=RED, indent=0.4)

H3(doc, "★ 必背：训练曲线怎么读")
Q(doc, "「奖励 -2→95」这个变化说明什么？")
A(doc, "奖励是逐步平均的。起点负 2 是因为刚初始化什么都不会，任务奖励基本都是惩罚项（摔倒、姿态异常）。"
       "爬到 95 说明策略学会了速度跟踪和姿态保持。但要注意一个坑：训练早期奖励可能会先降后升——"
       "因为早期回合很短（17 步），负奖励累积少；等到能站久一点，单回合累积的负奖励反而更多。"
       "所以早期我更看回合长度而不是奖励。")
Q(doc, "998 步是什么概念？")
A(doc, "回合上限是 2000 步，998 是平均回合长度——接近上限的一半，说明大部分回合都能走很久。"
       "按 50Hz 算，998 步 = 约 20 秒。对比训练刚开始的 17 步（0.3 秒），提升约 60 倍。")

H3(doc, "★ 必背：sim2sim 为什么重要")
Q(doc, "为什么一定要做跨引擎验证？")
A(doc, "因为 RL 有个陷阱：策略可能过拟合了训练环境的物理特性，而不是学会了真正的运动能力。"
       "Isaac 和 MuJoCo 是两套独立的物理引擎——接触求解器不同（Isaac 用 GPU 张量化的 PhysX，"
       "MuJoCo 用凸优化求解）、积分器不同、接触模型不同。策略在 Isaac 学好后到 MuJoCo 还能保持 87–88%，"
       "说明它学的是「怎么保持平衡往前移动」这件事本身。如果只在一个引擎里好，上真机大概率也会摔。")
Q(doc, "87–88% 的差距主要在哪？")
A(doc, "速度上的差距。两个引擎对接触的处理不同，高速段（0.5 m/s 附近）姿态会有差异，"
       "低速段基本一致。另外 MuJoCo 里我加了一句地面摩擦覆盖的代码，这个和 Isaac 的接触参数也不完全等价。")

H3(doc, "★ 必背：「平地 0.45 / 教室 0.44，达官方 87–88%」怎么理解")
P(doc, "这句话是三个数字的相对关系，面试官会追问具体算法，要能当场算出来。", 10.5)
CODE(doc, "测试条件完全一致：同一个 MuJoCo 环境、同样命令 0.5 m/s、同样 10–12 秒\n"
          "\n"
          "官方策略 model_40000：平地 0.51   教室 0.509  m/s\n"
          "自训策略 model_14999：平地 0.45   教室 0.443  m/s\n"
          "                        ↓            ↓\n"
          "                    0.45/0.51    0.443/0.509\n"
          "                     = 88.2%       = 87.0%")
Q(doc, "命令是 0.5，为什么跑出 0.51 / 0.45？")
A(doc, "策略不是精确的速度控制器——它跟踪的是平均前进速度，个别时刻会略快或略慢。"
       "0.51 vs 0.50 只差 2%，是正常的跟踪偏差，不是 bug。关键是两个策略在同样条件下比较，"
       "自训打到了官方的 88%。")
Q(doc, "为什么不是 100%？")
A(doc, "训练量。15000 vs 40000 迭代，样本量 37.5%。速度跟踪精度是练出来的——练得多误差就小。"
       "三档 checkpoint 曲线（5000 追平→10000 反超→15000 零跌倒）显示还在上升期，补训应该能追平。")
Q(doc, "为什么平地 0.45、教室 0.44 几乎一样？")
A(doc, "说明课桌布局不构成阻碍。如果教室里掉到 0.3，那说明策略在狭窄空间里变保守了；"
       "实际只差 0.007 m/s，说明它能正常穿过 1.6 米宽的中央过道。这是场景重建做得合理的旁证。")
P(doc, "一句话：这两个数字的价值不在绝对值，而在「同引擎、同命令、同时长下，自训输出是官方的 87–88%」——"
      "这是一个公平的横向对比。", 10.5, True, color=GREEN, indent=0.4)

# ---- 2.5 W3 消融
H2(doc, "2.5 W3 消融实验（自研工具链）")
P(doc, "简历原文：「参数化注入推力脉冲与地面摩擦，测出抗扰边界（自训 40–80 N / 官方 80–120 N）；"
       "摩擦 0.4–1.2 三档全部零跌倒」", 10, color=GRAY)

H3(doc, "★ 必背：扰动怎么注入的（含可讲代码）")
P(doc, "工具是参数化的：--push（牛顿）、--push_times（注入时刻）、--push_dur（持续时长）、"
      "--friction（摩擦系数）、--sim_target（实验时长）、--tag（CSV 标签）。", 10.5)
Q(doc, "推力扰动具体怎么实现的？")
A(doc, "IsaacLab 这个版本没有直接施加外力的 API（apply_external_force_torque 不存在，实测报 AttributeError），"
       "所以改用物理等效的「速度冲量」：按 Δv = F·t/m 算出基座速度跳变，直接写进去。"
       "整机质量在运行时从模型里读（本项目 10.98 kg），所以 80 N × 0.5 s / 10.98 kg = 3.64 m/s 的横向跳变。")
CODE(doc, "total_mass = float(robot.root_physx_view.get_masses().sum())      # 10.98 kg\n"
          "dv = push_force * push_duration / total_mass                     # F·t/m\n"
          "vel = robot.data.root_state_w[:, 7:13].clone()                   # 线速度+角速度\n"
          "vel[0, 1] += dv                                                  # 横向 y 注入\n"
          "robot.write_root_velocity_to_sim(vel)")
P(doc, "为什么这个方案可信：Δp = m·Δv = F·t，速度跳变与瞬时冲量物理等效，且是 Isaac Lab 官方评测扰动的常用做法。"
      "脚本启动时会打印实际算出的 Δv（如 [ABL] total mass 10.98 kg; dv per push = 1.821 m/s），方便核对。"
      "注入时刻为 50/100/150 秒各一次、每次持续 0.5 秒——每档力度在同一起点同一时刻施加，结果才可比。",
      10.5, indent=0.4)

Q(doc, "摩擦怎么改的？")
A(doc, "两个引擎两套做法。Isaac 侧用 PhysX 的材质 API，Read-Modify-Write 三步：")
CODE(doc, "mat = robot.root_physx_view.get_material_properties()   # Read\n"
          "mat = torch.as_tensor(mat, dtype=torch.float32).clone()\n"
          "mat[..., 0] = friction; mat[..., 1] = friction         # Modify（静/动摩擦）\n"
          "robot.root_physx_view.set_material_properties(         # Write\n"
          "    mat.contiguous(), torch.tensor([0], dtype=torch.int32))   # ★索引必须在 CPU")
P(doc, "这里踩了两个坑（讲出来显得有实战经验）：① 数据类型——前端是 torch，我先转 numpy 就报 "
      "'numpy.ndarray object has no attribute to'；② 索引设备——索引张量必须在 CPU，否则报 "
      "expected device -1, received device 0。", 10.5, indent=0.4)
P(doc, "MuJoCo 侧直接改 model.geom_friction（遍历 geom，名字含 floor 或类型为 PLANE 的改成目标值）。"
      "⚠ 但要如实说明：MuJoCo 侧这个参数疑似没生效——0.05 与默认 1.0 结果完全一样（4.504 m，三位小数一致），"
      "怀疑是该 URDF 转 MJCF 后接触参数（solref/solimp）主导了接触行为。所以对外只报 Isaac 侧的摩擦结论，"
      "MuJoCo 这条作废。", 10.5, indent=0.4)

Q(doc, "结果怎么记录？")
A(doc, "每档实验自动写一行 CSV：tag / 推力 / 摩擦 / 时长 / 重置次数 / 每次重置的回合长度 / 平均奖励。"
       "例：b80,80.0,0.0,200,7,\"1999;515;1999;506;1999;491;1999\",0.0813。"
       "从回合长度一眼可判：1999 是自然到期（40 秒走满），515/506/491 是被推倒（推力后约 10 秒终止）。"
       "6 档力度全自动跑完，直接汇总成表——这是「工具」和「随便跑跑」的区别。")

H3(doc, "★ 必背：边界怎么判定")
Q(doc, "「40–80 N」这个边界是怎么得出的？")
A(doc, "每档推力做 3 次脉冲注入，统计有多少次在高推力后 10 秒内摔倒（回合中途终止）。"
       "结果：40 N 三次全部存活；80 N 三次全部被推倒（推力后约 490–515 步就终止了，"
       "说明步态被直接破坏）；120 N 同样三次全倒。所以边界落在 40–80 之间。"
       "官方策略在同样工具下测出边界 80–120 N，方法完全对齐、可以直接比较。")
Q(doc, "为什么自训比官方差一档？")
A(doc, "训练量：15000 vs 40000 迭代，样本量只有 37.5%。三档 checkpoint 验证显示性能还在上升"
       "（5000 追平→10000 反超→15000 零跌倒），如果补训到 40000 应该能追平。"
       "这是资源约束下的取舍——我选了先拿到可用策略做下游验证，而不是一步训练到位，"
       "因为项目核心价值在 Sim2Real 全链路而不只是训练本身。")

H3(doc, "★ 高危追问：抗扰边界不应该是一个数吗？为什么给区间？")
P(doc, "这是简历表述的歧义点，懂行的面试官一定会问。答案要讲清楚「术语定义」+「测量粒度」+「工程判断」三层。", 10.5)
Q(doc, "抗扰边界不是一个阈值吗？为什么你说是 40–80 N？")
A(doc, "边界确实是阈值——能扛住的最大推力，超过就必然摔。但我做的是三档离散测量："
       "40 N 三次全存活、80 N 三次全跌倒，所以能确定的只有「真实边界落在 40 到 80 之间」"
       "（比如可能是 55 N），这是一个区间估计，不是精确值。")
A(doc, "要精确到具体数值需要二分查找——测 60，活了就测 70，倒了就测 65，三到四次能收敛到 ±5 N。"
       "我没做，因为我这个实验的目的是做自训与官方的相对对比（同工具、同档位、同次数），"
       "知道「低一档」就足以支撑结论，不值得为一个绝对值多花机时。"
       "但如果要做真机安全边界标定，那就必须精确——那是安全指标，不能给区间。")
P(doc, "这段话同时展示三件事：① 懂概念（边界是阈值）；② 知道测量粒度的影响（档位间隔决定精度）；"
      "③ 有工程判断力（不为精度过度投入，但知道什么时候必须精确）。这是加分回答。",
      10, True, color=GREEN, indent=0.4)

# ---- 2.6 误差量化
H2(doc, "2.6 W3 误差来源量化（已量化四项）")
Q(doc, "这四项分别怎么量的？")
TBL(doc, ["误差类别", "测量方法", "结果"], [
    ("动力学（引擎差异）", "同一策略在 Isaac 和 MuJoCo 对照", "性能保留 87–88%"),
    ("场景（数据边界）", "点云三轮统计（密度分布/桌面层/桌腿层）", "97% 点集中在扫描原点 0.6 m 内"),
    ("扰动（外部推力）", "参数化推力脉冲，每档 3 次", "自训 40–80 N / 官方 80–120 N"),
    ("地形（地面摩擦）", "摩擦系数覆盖 0.4 / 0.8 / 1.2", "三档全部零跌倒"),
], [4.0, 7.0, 5.0])
Q(doc, "还差哪些没测？")
A(doc, "驱动器（PD 增益偏差）、传感器（IMU 噪声）、控制延迟这三项。方法已经准备好——"
       "消融工具是参数化的，推力和摩擦能注入，PD/IMU/延迟只是换一个注入位置，"
       "本质上在同一个框架里改参数。没做的原因是时间，以及这三项需要在更真实的负载下测才有意义。")
P(doc, "⚠ 这条是简历上唯一的「未完成」痕迹，被问到就这样答：承认 + 说明方法就绪 + 说明优先级判断。", 10, True, color=RED, indent=0.4)

# ---- 2.7 场景
H2(doc, "2.7 真实场景重建与鲁棒性评测")
Q(doc, "197 万点的点云，你怎么变成仿真场景的？")
A(doc, "直接解析不行，我先做了三轮量化分析才定方案："
       "① 密度分布——97% 的点挤在扫描者站立的 0.6 米半径内（手持激光雷达的典型分布）；"
       "② 桌面高度带（0.55–0.85 m）俯视统计——没有课桌行列结构，只有一条斜线（可能是线缆或横梁）；"
       "③ 桌腿层（0.05–0.35 m）——排除原点后仍是连片杂点。"
       "结论：3DGS 点云是体积散射表示，桌椅的几何不在这份点云里。"
       "所以方案是「真实参数 + 程序化家具」：房间尺寸 9.4×8.8 米、地面高度 -1.4 厘米、地板颜色"
       "全部取自真实点云；课桌按标准中学教室尺寸建模（桌面 0.75 m、讲台 1.15 m、中央过道 1.6 m），25 张课桌。")
Q(doc, "为什么不用点云直接做碰撞体？")
A(doc, "两个原因：① 点云密度极不均匀（97% 集中在原点附近），生成的碰撞体会严重畸变；"
       "② 197 万点做碰撞体会让物理仿真慢到不可用。实际做法是把点云降采样成高度场，"
       "家具用包围盒（AABB）近似——这是工程上的标准折中。")

# ---- 2.8 假肢
H2(doc, "2.8 毕业设计（机器人紧凑组合关节模块设计）")
Q(doc, "介绍一下你的毕设。")
A(doc, "面向膝关节假肢测试，设计一个模拟人体下肢的测试平台。工作分三块："
       "① 步态特征分析——确定平台需要模拟的运动范围和负载；"
       "② 结构设计——躯干、大腿、髋关节的连接方案和驱动选型；"
       "③ 校核——关键件做强度与寿命校核，用 Adams 做动力学仿真验证可行性。"
       "这是我第一次做完整的机械设计闭环：从需求到方案到校核到仿真。")
Q(doc, "这个项目和现在做的运控有什么关系？")
A(doc, "结构上是同一个问题：人形机器人的腿也是「关节 + 连杆 + 驱动」。"
       "毕设让我理解了关节的物理约束（行程、负载、刚度），这和现在调 PD 增益、"
       "理解为什么某个关节容易饱和是同一套知识。")

# ============================================================ 三
H1(doc, "第三部分　理论专题（能深挖的部分）")

H2(doc, "3.1 PPO 完整版（最高频）")
H3(doc, "目标函数")
CODE(doc, "L = -E[ min( r(θ)·A,  clip(r(θ), 1-ε, 1+ε)·A ) ]\n"
          "\n"
          "r(θ) = π_θ(a|s) / π_old(a|s)     概率比，初始为 1\n"
          "A     = GAE 优势估计（这个动作比平均好多少）\n"
          "ε     = 0.2（本项目取值）")
P(doc, "为什么取 min：当 A > 0 且 r 已经超过 1+ε 时，min 取到裁剪后的常数，梯度归零——"
       "「这个动作已经够好了，别再加大力度」。当 A < 0 时同理，防止策略在负优势方向上过度修正。"
       "效果是一次更新后策略分布不会离旧策略太远，训练稳定。", 10.5, indent=0.4)
H3(doc, "总损失")
CODE(doc, "total = policy_loss + 1.0 × value_loss + 0.005 × (-entropy)\n"
          "value_loss 用 clipped 版本：max( (V-R)², (clip(V,V_old±ε)-R)² )")
H3(doc, "GAE（优势估计）")
CODE(doc, "δ_t = r_t + γ·V(s_{t+1}) - V(s_t)        单步 TD 误差\n"
          "A_t = Σ_{l≥0} (γλ)^l · δ_{t+l}             λ=0.95, γ=0.99\n"
          "\n"
          "λ→0：只看一步，偏差大、方差小（更依赖 critic）\n"
          "λ→1：看整条轨迹，偏差小、方差大（接近蒙特卡洛）")
H3(doc, "自适应学习率（本项目用了）")
P(doc, "配置里 schedule=adaptive、desired_kl=0.01：每轮更新后测新旧策略的 KL 散度，"
       "如果超过目标值就降学习率、低于就升。好处是训练早期快、后期稳，不用手工调 lr 的衰减曲线。", 10.5, indent=0.4)

H2(doc, "3.2 AMP 判别器（第二高频）")
CODE(doc, "参考动作数据 (20万条转移) ──┐\n"
          "                            ├──→ 判别器 D（MLP）──→ 输出 logit\n"
          "策略当前的动作 ────────────┘              ↓\n"
          "                            风格奖励 = amp_reward_coef × f(D(策略动作))\n"
          "                            amp_reward_coef = 0.4")
P(doc, "判别器损失（含梯度惩罚）：", 10.5, True)
CODE(doc, "L_D = -E_expert[log D(s,a)] - E_policy[log(1 - D(s,a))]\n"
          "      + λ_gp × E[ (‖∇D‖ - 1)² ]        梯度惩罚，防止判别器过强")
Q(doc, "AMP 和 GAN 的区别？")
A(doc, "数学形式几乎一样（都是对抗训练），区别在数据：GAN 的生成器从噪声生成样本，"
       "AMP 的「生成器」是一个策略在环境里产生动作序列。另外 AMP 的判别器输入是状态-动作对"
       "（甚至是一小段轨迹），因为要判断「这个动作品质像不像人」。")
Q(doc, "AMP 和 BC（行为克隆）的区别？")
A(doc, "BC 是监督学习：直接最小化「策略动作 vs 参考动作」的 L2 距离。问题有两个："
       "① 学出来的动作容易过平滑（平均化多个模态，看起来僵硬）；"
       "② 遇到参考数据没覆盖的状态就崩（分布偏移）。"
       "AMP 用判别器代替 L2——只要「整体看起来像人」就给高分，不要求逐帧匹配，"
       "所以动作更自然、泛化更好。")

H2(doc, "3.3 PD 控制")
CODE(doc, "τ = Kp·(q_des - q) - Kd·q̇\n"
          "\n"
          "Kp：位置刚度（越大越硬，响应快但容易震荡）\n"
          "Kd：阻尼（抑制震荡，太大则迟钝）\n"
          "本项目 Kp/Kd 取自官方 URDF，各关节不同")
Q(doc, "为什么物理步长 2ms、控制 50Hz？")
A(doc, "decimation=10：策略每 20ms 输出一次动作，中间物理走 10 个 2ms 的子步。"
       "这么做是因为物理仿真需要小步长才稳定（接触是硬约束），但策略不需要那么高的频率——"
       "50Hz 已经是人形运控的常用值，再高对策略网络是负担、也没必要。")

H2(doc, "3.4 Sim2Real gap 五类（配你的数据）")
TBL(doc, ["类别", "具体含义", "我的数据"], [
    ("动力学", "引擎/模型的物理差异", "跨引擎 87–88%"),
    ("驱动器", "电机 PD 增益与真实不符", "未测（方法已就绪）"),
    ("传感器", "IMU 噪声、编码器误差", "未测"),
    ("延迟", "控制/观测通信延迟", "未测"),
    ("场景", "训练场景与真实场景差异", "点云边界三轮统计"),
], [3.0, 6.5, 5.5])

H2(doc, "3.5 并行仿真（4096 环境怎么做到的）")
Q(doc, "4096 个环境在一张卡上怎么跑？")
A(doc, "Isaac Sim 的物理引擎是 GPU 张量化的——所有环境的刚体状态存在大张量里，"
       "一次 mj_step 等价于对所有环境做同一批矩阵运算，靠 GPU 的并行度吃满。"
       "不是 4096 个独立进程，是一个进程管 4096 份数据。"
       "显存占用随环境数增长（1024 环境 4 GB、4096 环境 10.6 GB），所以显存是规模上限。")
Q(doc, "为什么不继续加到 8192？")
A(doc, "一方面是显存（10.6 GB 到 24 GB 还有空间，但加上渲染/其他开销余量不大）；"
       "另一方面是收益递减——采样量上去之后，瓶颈会转到策略网络的更新速度上，"
       "而且 PDPO 的 batch 太大会让每次更新的信息利用率下降。4096 是这个规模下的合理点。")

# ============================================================ 四
H1(doc, "第四部分　工程专题（展示工程能力）")

H2(doc, "4.1 策略导出（TorchScript）")
P(doc, "这是「工程能力」类问题的高频点：简历写了「策略零微调迁移」，面试官会问迁移的载体是什么。", 10.5)
Q(doc, "为什么要导出 TorchScript？直接用 checkpoint 不行吗？")
A(doc, "直接用 checkpoint 会撞三堵墙。① 缺类定义——checkpoint 是 pickle 序列化的 Python 对象"
       "（ActorCritic 类的实例），反序列化时要能 import 那个类；本地环境没装 rsl_rl 就直接报 "
       "ModuleNotFoundError: No module named 'rsl_rl'（我实测撞过）。"
       "② 体积臃肿 12 倍——17 MB 里塞着 critic、AMP 判别器、Adam 的动量状态（每个参数存 m/v 两份），"
       "观测归一化统计，推理时全用不上。"
       "③ 格式依赖 torch 版本——pickle 对版本敏感，跨版本可能加载失败。")
P(doc, "TorchScript 用 torch.jit.trace 把 actor 的前向计算录成计算图，一次性解决全部三个问题：", 10.5)
CODE(doc, "import torch\n"
          "scripted = torch.jit.trace(actor, example_obs)\n"
          "torch.jit.save(scripted, 'policy.pt')     # 1.3 MB，自包含")
TBL(doc, ["特性", "效果"], [
    ("自包含计算图", "不需要原始类定义，torch.jit.load 直接开"),
    ("只含 actor", "17 MB → 1.3 MB（12 倍）"),
    ("格式稳定", "跨 torch 版本可用"),
    ("可继续部署", "能转 ONNX / LibTorch(C++) / 量化到边缘设备"),
], [4.0, 11.0])
Q(doc, "torch.jit.trace 有什么局限？")
A(doc, "trace 是「记录一次前向的执行轨迹」，所以网络里不能有数据依赖的控制流（比如 if x > 0），"
       "否则只记录当时走的那条分支。我们的策略是纯 MLP 没有分支，所以 trace 完全够用。"
       "如果网络带注意力或动态控制流，得用 torch.jit.script（解析源码）。")
P(doc, "一句话总结：云上训练用 checkpoint（需要 rsl_rl），本地验证和部署用 TorchScript（自包含、1.3 MB）。",
      10.5, True, color=GREEN, indent=0.4)

H2(doc, "4.2 环境可复现（26 个技术问题）")
Q(doc, "环境搭建遇到过什么问题？")
A(doc, "累计记录了 26 项，分三类：① 依赖链（10 项）——比如一个旧依赖在新版 setuptools 下"
       "构建失败（新版删了 pkg_resources）、框架 API 改名（quat_apply_inverse→quat_rotate_inverse）；"
       "② 平台网络（6 项）——GitHub 不可达、资产从境外 CDN 加载失败、大文件下载被掐；"
       "③ 渲染栈（6 项）——云平台 GPU 驱动分计算型和完整型，前者没有 Vulkan，Isaac 渲染初始化直接段错误。"
       "每一项都记了「症状→根因→修法」，最后全固化成一键复原脚本：任何新机器 20–40 分钟重建全套环境。")

H2(doc, "4.3 调试方法论（面试官爱听这个）")
Q(doc, "遇到一个现象诡异的 bug，你怎么排查？")
A(doc, "我的顺序是：① 先确认现象能稳定复现（不能复现的 bug 先加日志）；"
       "② 分层定位——把链路切成几段，看哪一段断了（网络/DLL 加载/引擎初始化/业务逻辑）；"
       "③ 去查最底层日志（比如 Isaac 的 Kit 原生日志不走 Python stdout，是很容易被忽略的一层）；"
       "④ 找到根因后修复，并把这次的经验写进文档，避免下次再踩。"
       "一个具体例子是「窗口一闪就没了」——表面像崩溃，查 Windows 事件日志发现没有 Python 崩溃记录，"
       "最后定位是 duration 参数到点正常退出。这告诉我不要只看表象。")

# ============================================================ 五
H1(doc, "第五部分　行为问题")

Q(doc, "两人团队，你们怎么分工？")
A(doc, "按链路分工：我负责运控算法主线（环境搭建、训练、消融、跨引擎验证），"
       "队友负责场景数据侧和交付材料（点云处理、PPT、汇报）。"
       "接口是场景 XML——我给他约定好需要的格式（机器人 + 地面 + 家具的 MJCF 结构），他产出场景我直接用。"
       "遇到分歧时我们看数据：比如哪个方案更好，跑个 200 iter 短训对比，数据说话。")

Q(doc, "为什么选具身智能方向？")
A(doc, "本科机械的时候做结构设计，发现决定机器人好不好用的往往是控制。"
       "而传统控制需要精确建模，真实世界总有建模不到的扰动。"
       "RL 提供了一条不同的路——不建模，直接从交互里学。这个方向正好在机械和算法的交叉点上。")

Q(doc, "你觉得自己最大的短板是什么？")
A(doc, "工程经验还不够系统。比如这个项目里环境搭建花了大量时间，"
       "如果能提前把平台能力（渲染栈/网络）摸清楚，能省好几天。"
       "下一个项目我会先花半天做环境验证清单，而不是边做边踩坑。")

# ============================================================ 术语速查
H1(doc, "附　术语速查表（面试前翻一遍）")
P(doc, "面试官不一定会问「XX 是什么」，但你答话时用错术语会立刻掉分。这里按类别汇总，每个都给一句话定义 + 在本项目里的位置。", 10.5, color=GRAY)

H2(doc, "A. 网络与运维")
TBL(doc, ["术语", "含义", "在本项目里的位置"], [
    ("URL", "统一资源定位符，就是网址：协议://服务器/路径", "资产地址 omniverse-content-production.s3-..."),
    ("curl", "命令行 HTTP 工具（不经过任何框架的裸网络测试）", "第一步排查：curl 能下 → 网络没问题"),
    ("CDN", "内容分发网络：把文件复制到各地服务器就近取", "NVIDIA 资产在 AWS CloudFront（境外）"),
    ("NAT", "网络地址转换：内网 IP ↔ 公网 IP 的转换层", "平台 NAT 掐断长时间 HTTPS 大文件传输"),
    ("DNS", "域名解析：把域名翻译成 IP", "域名不通时的第一怀疑对象"),
    ("SSH", "加密远程登录协议", "连云端 4090 的全部通道"),
    ("scp", "基于 SSH 的文件传输", "本地下载的 297MB 着色器缓存推上云"),
    ("tmux", "终端复用器：会话与连接解耦，断线任务不死", "所有长任务（训练/安装）都挂在 tmux 里"),
], [2.0, 6.5, 6.5])

H2(doc, "B. 仿真与场景")
TBL(doc, ["术语", "含义", "在本项目里的位置"], [
    ("Isaac Sim", "NVIDIA 的机器人仿真器（物理 + RTX 渲染）", "云端 4096 环境训练"),
    ("Omniverse Kit", "Isaac Sim 的底层应用框架，功能拆成扩展按需加载", "有独立日志系统，排查根因就在这层"),
    ("Isaac Lab", "在 Isaac Sim 上包了一层 Gym 风格的环境框架", "管 reset/step、观测拼接、奖励计算"),
    ("legged_lab", "高擎写的任务层：定义具体机器人任务的配置", "我改奖励/命令范围都在这一层"),
    ("rsl_rl", "RL 算法库（PPO / AMP 的实现）", "checkpoint 加载依赖它 → 本地没装才要 TorchScript"),
    ("USD", "Universal Scene Description，3D 场景描述格式（3D 界的 HTML）", "地面/机器人/家具都是 USD"),
    ("MJCF", "MuJoCo 的 XML 场景格式", "pi_plus.xml（从 URDF 转换来的）"),
    ("URDF", "机器人结构描述格式（连杆/关节/限位/增益，不含控制）", "Kp/Kd 就写在这里"),
    ("MuJoCo", "DeepMind 的物理引擎，本研究用于部署侧验证", "sim2sim 的验证目标"),
    ("Vulkan", "跨平台图形 API，Isaac 渲染初始化依赖它", "计算型 GPU 栈没有它 → 段错误"),
], [2.4, 7.0, 6.0])

H2(doc, "C. 强化学习")
TBL(doc, ["术语", "含义", "在本项目里的位置"], [
    ("PPO", "Proximal Policy Optimization，主流 on-policy RL 算法", "15000 迭代训练用的算法"),
    ("AMP", "Adversarial Motion Priors，用判别器替代手工奖励", "策略风格奖励来自判别器"),
    ("GAE", "Generalized Advantage Estimation，优势估计方法", "λ=0.95，算每个动作好坏"),
    ("clip", "裁剪：限制每次策略更新幅度", "clip_param=0.2"),
    ("判别器", "区分「策略动作」和「参考动作」的网络", "输出当奖励，amp_reward_coef=0.4"),
    ("checkpoint", "训练存档：actor+critic+判别器+优化器状态", "17 MB/个，需 rsl_rl 才能加载"),
    ("episode / 回合", "一次从 reset 到终止的完整过程", "回合长度 17→998 步（学习进度指标）"),
    ("reward / 奖励", "每步的反馈信号", "-2→95 表示学到东西"),
    ("并行环境", "同时在 GPU 上跑的多份仿真副本", "4096 个并行 → 样本吞吐 4 倍"),
    ("Domain Randomization", "训练时随机化物理参数以增强泛化", "摩擦维度做过（0.4–1.2）"),
    ("Sim2Real", "把仿真里学到的策略迁移到真实机器人", "项目主线；真机段未完成"),
    ("sim2sim", "仿真到仿真（跨引擎），验证是否过拟合训练引擎", "Isaac→MuJoCo 87–88%"),
], [2.6, 7.2, 5.6])

H2(doc, "D. 控制与接口")
TBL(doc, ["术语", "含义", "在本项目里的位置"], [
    ("PD 控制", "比例-微分控制：τ = Kp·误差 − Kd·速度", "策略出目标角度，PD 转成力矩"),
    ("Kp / Kd", "刚度（拉回目标的力）/ 阻尼（抑制震荡）", "从 URDF 读，未手工调"),
    ("控制步（control step）", "策略做一次动作决策的周期", "20 ms（50 Hz）"),
    ("物理步（physics step）", "物理引擎做一次时间积分（一次 mj_step）", "2 ms（500 Hz）"),
    ("decimation", "一个控制步内跑几个物理步", "=10：20 ms = 10 × 2 ms"),
    ("action_scale", "动作缩放系数：网络输出 → 真实关节增量", "=0.25"),
    ("观测构建", "把仿真器散落数据拼成固定顺序的向量", "69 维 × 5 帧 = 345 维"),
    ("动作映射", "把网络输出翻译成关节目标角（含索引重排）", "Isaac 与 MuJoCo 关节顺序不同 ★易错"),
    ("力矩 τ", "关节电机输出的旋转力", "PD 算出来的就是它"),
    ("刚度/阻尼", "见 Kp / Kd", "—"),
], [2.8, 7.0, 5.6])

H2(doc, "D-2 控制步与物理步：为什么是两个频率")
P(doc, "这是仿真控制的核心结构，面试问「回合多长」「为什么 decimation=10」都会绕到这里。", 10.5)
CODE(doc, "物理步  dt = 0.002 s = 2 ms   → 500 Hz   一次 mj_step()\n"
          "控制步       20 ms            →  50 Hz   策略一次决策\n"
          "\n"
          "1 秒 = 500 个物理步 = 50 个控制步\n"
          "1 个控制步（20ms）= 10 个物理步（decimation = 10）")
P(doc, "嵌套关系（代码结构）", 11, True)
CODE(doc, "target_dof_pos = policy(obs)                    # 50Hz：决定目标角\n"
          "for _ in range(decimation):                    # 10 次\n"
          "    tau = pd_control(target_dof_pos, qpos, kps, ...)  # ★每个物理步重算 PD\n"
          "    data.ctrl = tau\n"
          "    mujoco.mj_step(model, data)                # 500Hz：物理积分 2ms")
TBL(doc, ["层", "频率", "负责什么", "类比"], [
    ("策略（policy）", "50 Hz（20ms）", "决定宏观意图：往哪走、多快", "导航：决定走哪条路"),
    ("PD 控制", "500 Hz（2ms）", "跟踪目标角度，每步重算力矩", "方向盘：持续微调"),
    ("物理引擎", "500 Hz（2ms）", "接触、积分、状态更新", "轮胎与地面的接触"),
], [3.0, 3.0, 5.5, 4.0])
Q(doc, "为什么物理要 500Hz、控制只要 50Hz？")
A(doc, "物理步必须小，因为接触是「硬」的——脚落地时接触力在几毫秒内从 0 跳到很大。步长太大会穿透地面或数值爆炸。"
       "经验规则：步长 < 系统最快运动周期的 1/10；人形腿部摆动 10–20Hz，所以 dt ≤ 5–10ms，我们取 2ms 更保守。"
       "而控制不需要那么快——人反应时间约 200ms，策略 20ms 一次已经快 10 倍；"
       "神经网络推理要时间（GPU 前向 + 通信），做不到每 2ms 一次，也没必要。")
Q(doc, "为什么 PD 要在每个物理步重算，不能只在控制步算一次？")
A(doc, "因为关节角度和速度每 2ms 就变了，误差也跟着变。如果 20ms 才更新一次力矩，"
       "中间 10 个物理步用的是「过时的」力矩——跟踪精度会下降，接触时容易抖。"
       "所以策略给目标（低频），PD 负责跟踪（高频），这是双层控制。")
Q(doc, "「2000 步 = 40 秒」是走 2000 个步伐吗？")
A(doc, "不是。2000 是控制步：2000 × 20ms = 40 秒。这 40 秒里机器人实际迈步约 40–80 次（步频 1–2 步/秒），"
       "走大约 18 米（0.45 m/s × 40s）。三个「步」要分清：控制步 20ms / 物理步 2ms / 人的步伐约 0.5–1 秒。")
P(doc, "⚠ 这是简历和口语里最容易混淆的一处——「2000 步」被人听成「走了 2000 步」，"
      "面试官如果追问「那岂不是走了很远」，要能立刻澄清是控制步。", 10, True, color=RED, indent=0.4)

H2(doc, "E. 工程与部署")
TBL(doc, ["术语", "含义", "在本项目里的位置"], [
    ("TorchScript", "PyTorch 的编译格式（自包含计算图）", "1.3 MB，本地 MuJoCo 直接加载"),
    ("trace / script", "TorchScript 两种生成方式：记录执行轨迹 / 解析源码", "我们用 trace（纯 MLP 无分支）"),
    ("ONNX", "跨框架模型交换格式", "也导出了，留着以后转 RKNN"),
    ("RKNN", "瑞芯微 NPU 的模型格式", "真机部署时用（未开始）"),
    ("TensorRT", "NVIDIA 推理加速引擎", "服务器端部署可选"),
    ("headless", "无界面运行（无显示器环境）", "云端所有实验都是 headless"),
    ("GUI / GLFW", "图形界面 / OpenGL 窗口库", "交互演示用，也踩过窗口冲突的坑"),
    ("无头评测", "不渲染、只算数字的批量测试", "自建，速度/位移/摔倒判定"),
], [2.4, 7.0, 6.0])

H2(doc, "F. 神经网络基础")
TBL(doc, ["术语", "含义", "在本项目里的位置"], [
    ("MLP", "Multi-Layer Perceptron，全连接网络（线性变换 + 非线性激活堆叠）",
     "策略网络：345→512→256→128→20，约 344k 参数"),
    ("激活函数", "给网络加非线性，否则多层等价于一层", "ELU（负半轴平滑，梯度连续）"),
    ("隐藏层维度", "每层神经元个数", "[512, 256, 128]（运控常见配置）"),
    ("参数 / 参数量", "可学习的权重与偏置个数", "actor 约 344k；17 MB checkpoint 里含 actor+critic+判别器"),
    ("前向传播", "输入逐层算到输出（推理就这一步）", "345 维观测 → 20 维动作，微秒级"),
    ("log_std", "动作分布的标准差（可学习），控制探索强度", "训练时采样用；推理用均值"),
    ("ELU / ReLU", "两种常见激活：ELU 负半轴平滑 / ReLU 负半轴置零", "我们用 ELU"),
    ("样本效率", "达到目标性能所需的交互数据量", "MLP 参数少、样本效率高，适合 15000 iter 预算"),
], [2.4, 7.2, 6.0])
P(doc, "为什么运控用 MLP 不用 Transformer：输入是 345 维向量（无序列/空间结构）；"
      "控制要 50Hz（每 20ms 出一次动作），MLP 前向微秒级、注意力毫秒级；"
      "34 万参数在 15000 iter 内训得动，大模型需要多得多的数据。", 10, color=GRAY, indent=0.3)

# ============================================================ 六
H1(doc, "第七部分　面试当天")
TBL(doc, ["阶段", "动作"], [
    ("面试前 30 分钟", "把 1.1 的 30 秒版念三遍；只看错题本，不看新内容"),
    ("开场", "主动说：「这个项目做了 10 天，主要云端跑训练本地做验证，我从头讲还是您指定部分？」"),
    ("讲项目时", "用 2 分钟版（三阶段），每段结尾留一个「可深挖点」等对方追问"),
    ("被问住时", "用万能句（见下），不要硬编"),
    ("最后 5 分钟", "问面试官 1-2 个问题（见 6.3）"),
], [4.0, 12.0])

H2(doc, "6.2 万能句")
P(doc, "「这块我在项目里主要用到的是 X，底层细节没有深入过，但我知道大概原理是……」", 10.5, indent=0.4)
P(doc, "「我在项目里实测过的是 X，理论推导没做过，如果需要可以后续补」", 10.5, indent=0.4)
P(doc, "「这个我没做过，但如果让我做，我会先从 Y 入手」", 10.5, indent=0.4)

H2(doc, "6.3 反问面试官（选 1-2 个）")
P(doc, "「团队现在主要用什么仿真平台，是 Isaac 还是自研？」，了解技术栈匹配度", 10.5, indent=0.4)
P(doc, "「实习期间是偏算法研究还是偏工程落地？」，了解岗位性质", 10.5, indent=0.4)
P(doc, "「如果我来，第一个月大概会做什么？」，显示你在想长期", 10.5, indent=0.4)

H2(doc, "6.4 三条禁忌")
P(doc, "❌ 不要说「这是 AI 帮我做的」（考察的是你能否理解和讲解）", 10.5, color=RED, indent=0.4)
P(doc, "❌ 不要说「我还没做完」（改说「已完成 X，Y 在计划中」）", 10.5, color=RED, indent=0.4)
P(doc, "❌ 不要吐槽具体平台（改说「平台网络不稳定，我做了自愈脚本应对」）", 10.5, color=RED, indent=0.4)

H2(doc, "6.5 错题本")
TBL(doc, ["问题", "我当时怎么答的", "正确答案", "下次怎么答"], [
    ("", "", "", ""), ("", "", "", ""), ("", "", "", ""),
], [3.5, 3.5, 3.5, 3.5])
P(doc, "面试结束后 1 小时内填完，趁记忆新鲜。", 10, color=GRAY)

doc.save(OUT)
import os
print("[ok]", OUT, os.path.getsize(OUT) // 1024, "KB")
