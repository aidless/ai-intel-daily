# 《SkillBridge: Cost-Aware Diagnosis and Repair of Cross-OS Compatibility Defects in Agent Skills》精读

> 来源：arXiv:2611.26256v1（cs.SE，2026-11-19 提交）
> 链接：https://arxiv.org/abs/2611.26256 ｜代码与数据：https://github.com/TankTechnology/SkillBridge
> 精读日期：2026-11-22（`arxiv.org/html/2611.26256v1` 渲染全文实读；`abs` 页已核对 id–题–日期一致）
> 梯队：第一梯队（把「skill 生态的可靠性」从 prompt 问题变成**契约 + 预算分配**问题，给出可直接抄的成本表）

**一句话结论**：agent skill 的跨 OS 失败大多是**契约缺陷**而不是模型能力问题——205 条根因里 **86 条（42.0%）是命令/路径/shell 假设**（Windows 独占 57 条）、31 条（15.1%）是依赖/安装契约、16 条（7.8%）是**支持元数据撒谎**；用静态证据先筛、只对候选跑动态验证，拿到同样 **38 个确认 OS 缺陷**只需 **185 次**动态验证（均匀随机需 ≈**865 次**），成本 **$77.6 → $11.1（−85.7%）**、agent 工时 **170.7 → 24.3 h（−85.8%）**；契约修复把目标 OS 任务通过率从 **30.6% 拉到 38.4%（+7.8pp）**。

---

## 一句话背景

Codex / Claude Code / OpenCode / OpenClaw 这些 harness 把 skill 当作打包单位：一份 `SKILL.md` 加脚本、依赖、元数据、安装说明，以及**对运行 OS 的隐含假设**。作者和测试通常只在一种 OS 上做，于是同一个 skill 在 Linux 过、在 Windows 挂，而失败症状与"缺凭据""服务不可用""planning 错"无法区分——**动态跑一遍才知道，代价已经付了**。传统可移植性工作看源码/API/syscall，agent benchmark 只报任务级 pass/fail，两者都接不上这个混合工件。

## 关键证据与数字

> 来源：https://arxiv.org/html/2611.26256v1（2026-11-19）。均为原文事实，可 Ctrl+F 复核；标「折算」的是我按原文数做的算术。

**问题定义与抽象**
- 症状：同一 skill 在某些 OS 稳定通过、在目标 OS 持续失败。**只有能追到契约里的 OS 假设才算 OS 缺陷**（否则是缺凭据 / 服务不可用 / benchmark fixture / 非 OS 的 planning 错）。
- 契约五元组：`C(s) = ⟨G_s, P_s, M_s, D_s, A_s⟩`（guide 文本与示例 / package / metadata / 依赖 / OS 假设）。修复 = 编辑**造成缺陷的那个字段**（命令分支、wrapper、安装说明、支持声明）。

**语料与执行环境**
- 1,090 个归一化 skill（取自 ClawHub 与 SkillSh 榜单条目，且在 Linux/macOS/Windows 三套数据集里都出现）× 3 OS = **3,270 个 skill–OS 用例**。
- 动态回放用 **OpenCode** 作 agent harness（含模型、工具循环、文件系统、shell、任务 harness），runner 剖面 = **Ubuntu 22.04 / Apple Silicon macOS / Windows 11**。
- 205 条根因标注（一个用例可暴露多个契约缺陷）；RQ2 队列 **175 个 skill–OS 对**（含"修复后通过数不变或变低"的用例，carry-forward 固定分母，所以涨幅是净效应）；预算分析用 **1,298 个审过的 Linux/macOS 验证候选**。

**根因分布（Table III，205 条）**

| 根因 | 条数 | OS 分布 (linux/mac/win) | 观察到的形态 |
|---|---|---|---|
| 命令/路径/shell 假设 | **86（42.0%）** | 11/18/**57** | 原生 Windows 上跑 POSIX shell、BSD/GNU flag 不一致、硬编码路径、缺可移植 wrapper、Windows 路径/编码/locale/长度约定 |
| 原生 app/API 假设 | 65（31.7%） | 31/11/23 | AppleScript、COM、X11、浏览器自动化、桌面控制、平台内建 app |
| 依赖/安装契约 | 31（15.1%） | 16/6/9 | 安装步骤或必需工具只在某个包管理器/本地 CLI/runtime/桌面 app/宿主服务上存在 |
| 支持元数据不符 | **16（7.8%）** | 0/0/**16** | 元数据或 guide 文本**宣称支持**但实际不支持（全部落在 Windows） |

**RQ2：契约修复的效果（175 个目标 OS 用例）**
- reviewer 判定的目标 OS 任务通过率：**30.6% → 38.4%，+7.8pp**。
- 口径限制（原文自陈）：**只回放目标 OS，没有一致回放此前已通过的 OS** → 报的是 **target-OS repair effectiveness**，不是 cross-OS repair correctness。

**RQ3：工作流消融（同 175 例、同 issue packets、同 OpenCode harness、同预算，仅去掉 issue 提交/评审回环）**

| OS | 方法 | 通过率 (Δ) | + / = / − |
|---|---|---|---|
| Linux | Direct Agent | 46.8% (+2.0) | 13/18/11 |
| Linux | **SkillBridge** | **48.4% (+3.6)** | 14/20/8 |
| macOS | Direct Agent | 42.2% (+9.3) | 8/16/1 |
| macOS | **SkillBridge** | **42.9% (+9.9)** | 5/19/1 |
| Windows | Direct Agent | 33.7% (+7.7) | 28/61/19 |
| Windows | **SkillBridge** | **34.7% (+8.7)** | 25/72/11 |
| All | Direct Agent | 37.4% (+6.8) | 49/95/31 |
| All | **SkillBridge** | **38.4% (+7.8)** | **44/111/20** |

- 读法：直接给 agent 也能拿到大部分涨幅（37.4% vs 38.4%，**只差 1.0pp**）；**回环的价值主要不在均值，在尾部**——变差的用例 **20 vs 31**（少 11 个回归）。折算：回归率 20/175=**11.4%** vs 31/175=**17.7%**。

**RQ3：预算表（Table V，1,298 个候选，DeepSeek-V4-Flash 官方价，Linux runner 计数器）**

| 策略 | runs | OS 缺陷 | recall | 非缓存 tok | cache tok | 成本 | agent-h |
|---|---|---|---|---|---|---|---|
| Full dynamic | 1,298 | 57.0 | 1.000 | 391.1M | 3.95B | $77.6 | 170.7 |
| 随机无静态 | 865 | 38.0 | 0.667 | 260.7M | 2.63B | $51.7 | 113.8 |
| **SkillBridge** | **185** | 38.0 | 0.667 | **55.7M** | **562.9M** | **$11.1** | **24.3** |

- 折算：vs Full dynamic → runs **−85.7%**、非缓存 tok **−85.8%**、cost **−85.7%**、agent-h **−85.8%**；vs 随机无静态（同产量 38 个缺陷）→ runs **−78.6%**、cost **−78.5%**、agent-h **−78.6%**。原文另给"补足差距需 ≈680 次额外验证、205.0M 额外非缓存 tok、$40.6、89.5 额外 agent-h"。
- **代价写在 recall 列**：静态筛的 recall 上限 **0.667**（57 → 38），即静态引导**主动放弃约 1/3 的 OS 缺陷**换成本。

## 可抄要点（工程实践）

1. **修 skill 前先建五字段契约，把症状映射到字段**。不映射就不算 OS 缺陷——这一条挡住"把 planning 错 / 缺凭据当成 OS 不兼容"的误判，也是本文唯一不能省的抽象。
2. **静态 lint 的 ROI 最高，且规则可枚举**：单包管理器（只写 `apt` 或只写 `brew`）、`./xxx.sh` 式 POSIX 依赖、硬编码绝对路径、`/proc`、path 长度/编码/locale 约定、AppleScript/COM 调用。这覆盖 **42.0% + 15.1% = 57.1%** 的根因。写一台 lint 比做全量动态回放便宜两个数量级。
3. **别让元数据撒谎**：16 条根因**全部**是"宣称支持 Windows 但实际不支持"（0/0/16）。若 skill 只在 Linux 测过，`metadata` 里的支持列表就该收窄——这是零成本修复。
4. **动态验证是选择问题，不是覆盖问题**：预算固定时用静态证据算 `h(s,o)` 排序再跑，185 次拿 38 个缺陷（随机要 865 次）。但要在报告里同时写 recall=0.667，否则"便宜 85%"会被读成"同等效果"。
5. **评审回环防的是回归，不是均值**：去掉回环只掉 1.0pp 通过率，但回归用例从 20 涨到 31。**要防"修一个坏一个"，回环不能砍**；要省预算，砍的是动态验证的覆盖面。
6. **成本表要双币种**：非缓存 tok 与 cache tok 分开列（本例 55.7M vs 562.9M，差 10 倍），再加 agent-hours。只报 token 会漏掉"人/agent 排队时间"这一维。
7. **Windows 要单独出一条流水线**：57/86 命令假设、16/16 元数据不符都指向 Windows 是唯一的系统性重灾区。Linux/macOS 上绿的 skill 不能外推。

## 局限

- **只回放目标 OS**，未一致回放此前通过的 OS → 结论是 target-OS repair effectiveness，**cross-OS correctness 未测**（作者明示）。
- **成本只用 Linux runner 计数器 + DeepSeek-V4-Flash 官方价**；原文说 macOS/Windows 的回放发布"不暴露可比的 runner token 日志"，所以跨 OS 成本不可比，$ 数字不可外推到别的模型价位。
- **判定是 reviewer 给的**（review packet + review stage 指派 replay judgment），不是独立双盲人工；175 例含"通过数不变或变低"的用例，靠固定分母保住了可比性，但**judge 是否是 LLM 评审我未在正文确认**——引用 +7.8pp 时应带"reviewer-judged"这个限定词。
- **静态筛 recall=0.667 是自设上限**：随机无静态与 SkillBridge 在表里被控制到同一产量（38），所以表实际比较的是"达到同一 recall 的成本"，不是"谁找得多"。
- 根因表 205 条来自**一个 175 例队列 + 1,090 skill 语料**（ClawHub/SkillSh 榜单条目），榜单偏热门 skill，**长尾 skill 的根因分布可能不同**（未测）。
- G1：只有 3 个 OS、每种 OS 一个 runner 剖面（Ubuntu 22.04 / Apple Silicon macOS / Win11）→ **同一 OS 内的发行版差异（如 Ubuntu 20.04、Intel macOS）未覆盖**，而 shell/路径假设恰恰对发行版敏感。
