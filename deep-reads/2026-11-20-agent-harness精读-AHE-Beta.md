# arXiv 精读 · AHE-Beta / 需求驱动的 harness 进化（2611.24924）

- **来源**：https://arxiv.org/abs/2611.24924 — *Agentic Harness Engineering Beta: Requirement-Centered Evolution of Agent Harnesses*（2026-11-18；cs.SE/cs.AI；复旦 / 北大 / 人大 / 上海启智智丰；代码 § Curry09/AHE-Beta；47 页 PDF 已全文读完）
- **一句话结论**：把 harness 进化从「单 agent 改代码 + benchmark 分数选改动」改成「**模拟用户多轮提 issue → Gitea 团队式泛化改动 → 只合并解决已验证需求且过审的改动**」三步闭环，38 个 held-out 任务上 pass@1 **21.9%→33.3%**、用户评分 **2.59→3.04**、token **−40.8%**；最关键的一条证据是**进化期间完全不跑 verifier**（分数只在进化后评），仍能涨——说明「需求」可以替代「分数」当合并门。反例同样重要：**137 个通过的会话里有 34 个从未交付完整回复**（拿最低用户评分 1），pass@1 单独不足以衡量需求满足。

## 关键证据与数字

**三步循环**（Algorithm 1：每轮 SIMULATE → TRIAGE → PM → ARCHITECT → 合并准入 → DEVELOPERS → Ht+1；最后一轮只评分不再进化）
1. **User-driven evaluation**：模拟用户在多轮使用中提 issue、给 1–4 分用户评分。**50 个 persona、7 个维度**（接受门槛、期望自主度、检查结果的能力等），persona 由真实开发者的公开写作 + GitHub 活动蒸馏而成，**只有模拟器能看到 persona，harness 只能从消息里推**。模拟器只看用户可见界面（回复、进度、帮助），**永远看不到 harness 内部**；每轮先用自己的话声明意图，再拿动作菜单选项，并**记录「意图与可选项之间的落差」**（Norman 的意图-行动-评估环）；跨轮维护 **goal ledger**（原任务、新目标、修改理由）。
2. **Team-based modification**（Gitea 仓库，四角色）：**Triage** 逐条处理 issue，拒掉「其实是用户任务问题 / 不成立 / 当前 harness 已满足」的，并把留下的改写成**不含项目名、任务 ID、具体答案**的需求（带 kind / priority / 会话证据引用），**故意不去重**；**Architect** 把同根因的需求合并成 consolidated requirement（**必须覆盖 ≥2 条**，写明关系、共同张力、结构方向、预期杠杆，只到机制层不点函数名）；**PM** 读全部会话的评分与理由，推断用户**未明说**的需求，**每轮最多 3 个 PRD**，直接绕过 Architect 进准入；**Developers** 为每条需求/PRD 写 RFC（`docs/specs/`，含 objective/constraints/non-goals、候选设计对比、拆成 **2–6 个 task**、每 task 文件集不相交 + 验收标准 + 依赖），按依赖序实现、跑 lint 与测试、开 PR。
3. **Requirement-driven selection**：两道门。**Admission** 只放行带证据包的需求/PRD（证据包 = 会话的 harness runtime log + 公开任务描述 + 执行条件如预算与追问可用性；**用户对话、隐藏测试、grader 不进包**；原始 issue、被拒 issue、被覆盖需求永不直达 Developers）。**Review**：设计评审检查 RFC 是否保住目标、是否改在拥有该行为的层、接口与状态边界、**是否给出一个能证伪该设计的测试**（失败退回改一次）；代码评审按 RFC 验收标准给 PASS / REWORK；**merge 必须绑定 PR 当前 head 且 RFC 仍与评审过的设计一致**，合并即关闭对应需求。

| 数字 | 含义 | 出处 |
|---|---|---|
| pass@1 **21.9% → 33.3%** | 38 个 held-out 任务（GLM-5.3-Flash，带交互评测） | §4.2 |
| 用户评分 **2.59 → 3.04** | 同一批任务，1–4 分，模拟器只评过程 | §4.2 |
| token **2.40 → 1.42 M/任务（−40.8%）** | 执行 token，不含用户模拟 | 图 2 / 表 4 |
| 对比：Claude Code **27.2%** / AHE **23.7%** / Meta-Harness **21.1%** | 同执行模型的 pass@1；三者的用户评分 2.46 / 2.53 / **1.69**，**全部低于 Base Harness 2.59** | §4.2 |
| 逐域 pass@1（Base → AHE-Beta） | Coding 38.1→**40.5**、Optimization 19.4→**38.9**、Analysis 9.5→**14.3**、Tool Use 0.0→**26.7** | 图 2 |
| 逐域 token（Base → AHE-Beta） | 3.94→1.82 / 2.01→1.49 / 1.19→1.03 / 0.75→0.65 M | 图 2 |
| 逐任务：pass@1 高 12 / 低 3；评分高 16 / 低 0 | 不是靠平均数吃掉的 | §4.2 |
| 跨轮：held-out 评分 2.59 → 2.89 → **3.04**；pass@1 21.9% → 26.3% → **33.3%** | R1/R3/R6（只在 R1/R3/R6 观测 held-out） | 图 3 |
| 进化内评分 **3.00 → 3.66** | 训练/进化侧同向变好 | 图 3 |

**用户反馈 vs 只用 verifier（RQ2，N=8）**

| 设置 | pass@1 | token (M/任务) |
|---|---|---|
| Base Harness | 21.9% | 2.40 |
| AHE-Beta (N=8, w/o interaction) | 23.7% | 3.15 |
| AHE-Beta (N=8, 带交互) | **28.9%** | **1.71** |

带交互版本比不带交互**少 45.7% token**（1.71 vs 3.15），且在「两者都通过的任务」上也更省——原因是阶段 checkpoint 让进度与剩余工作显式化，模型调用更少、输入更短。

**评测时去掉用户模拟器（Table 3）**：Claude Code 27.2→23.7（2.89→3.24M）、Meta-Harness 21.1→13.2（2.26→2.53M）、AHE-Beta 33.3→**26.3**（1.42→1.55M）——所有 harness 都掉，AHE-Beta 仍最高最省，说明优势**不来自评测期的用户帮忙**。

**人 A/B（6 个 coding 任务，48 个有效对，1–7 分，越高越好）**

| 维度 | Base | AHE-Beta | 更高/持平/更低 |
|---|---|---|---|
| Overall | 5.39 | **6.01** | **31** / 10 / 7 |
| 过程可理解性 | 4.13 | **5.33** | 29 / 15 / 4 |
| 有用性 | 5.40 | 6.15 | 16 / 26 / 5 |
| 控制感 | 5.23 | 5.77 | 18 / 25 / 4 |
| 用户负担 | 5.98 | 6.27 | 17 / 25 / 6 |
| 易用性 | 6.21 | 6.54 | 14 / 29 / 5 |

偏好方向与用户模拟器一致（模拟器 held-out 评分 2.59→3.04），**最大增益在「过程可理解性」（4.13→5.33）**——对应附录 G 里进度呈现方式的改动。

**跨模型迁移（不重新进化，Table 4；三方对照均在各自 Base 上配对）**

| 执行模型 | pass@1 Base→AHE-Beta | 用户评分 Base→AHE-Beta | token (M) Base→AHE-Beta |
|---|---|---|---|
| GLM-5.3-Flash（进化用） | 21.9% → **33.3%** | 2.59 → **3.04** | 2.40 → **1.42** |
| GLM-5.3 | 23.7% → **39.5%**（+15.8pt） | 1.70 → **3.03** | 1.91 → 1.99（**略升**） |
| DeepSeek-V4.1-Flash | 36.8% → **42.1%**（+5.3pt） | 3.33 → **3.39** | 3.80 → **2.81** |

**进化设置**：N=8/16/32 三个种子规模（同一六轮日程，报 N=32）；每个 seed = 一个进化任务 + 一个进化 persona；execution model 与用户模拟器用 **GLM-5.3-Flash**，harness 工程团队用 **GLM-5.3**；**任何变体都拿不到 task-verifier 结果，也拿不到 benchmark 分数**。

## 可抄要点
1. **合并门写成「解决已验证需求 + 过审」，不写「分数涨了」**：这是避开 benchmark-specific local optimum 的结构性做法，而不是靠正则化。
2. **需求必须去具体化**：Triage 把 issue 改写成不含项目名/任务 ID/具体答案的表述，Architect 要求覆盖 ≥2 条——这两条直接过滤 task-specific patch。
3. **准入只看证据包，且证据包要有边界**：runtime log + 任务描述 + 执行条件（预算/追问可用性）进包，用户对话、隐藏测试、grader **不进包**。
4. **设计评审要求「写出一个能证伪该设计的测试」**：把可证伪性做成合并前置条件，比事后回归更便宜。
5. **评测分两种：with interaction / without**：两者都报，才能证明增益不是评测期用户帮忙带来的（本文 Table 3 就是这个对照）。
6. **交付也要进验收**：137 个通过会话里 34 个没交付完整回复——「verifier 读 workspace，用户只看见回复」这个错位必须单独设门。
7. **token 与 pass@1 一起报，且分模型报**：GLM-5.3 上 token 略升（1.91→1.99），说明省 token 不是 harness 的普适属性。
8. **跨底座迁移是 harness 改动的真伪判据**：+15.8 / +5.3pt 且不重新进化，才算改的是 harness 而不是拟合了某个模型的行为。

## 局限
- **作者自述**（Limitations 节）：只做了**最多 32 个场景 × 六轮**、**一个模拟器模型**、一组精选 persona（另配人 A/B 补证）；更大规模下还能挖出多少需求、对 harness 质量与算力成本的影响**未评估**；persona 有偏可能偏袒某些群体；需求不清时 **harness 可能过度主动、越过用户允许的边界**。
- **样本极小**：38 个任务里 Coding 14 / Optimization 12 / Analysis 7 / **Tool Use 仅 5**——Tool Use 一题 = 20pp，Coding 一题 = 7.1pp，总体一题 = 2.6pp；逐域结论只能当方向。
- **人 A/B 只有 6 个 coding 任务、48 个有效对**，无置信区间；「31/48 偏好」的二项检验 p≈0.03（按 48 对、31 胜粗算），但作者未报，且 6 个任务是作者挑的。
- **「进化期间不跑 verifier」是双刃**：需求是否被真正满足，最终由 Triage/Architect/评审三个 LLM 角色判定，角色同源、可能共谋漂移；本文没有任何「角色判定 vs 真人判定」的一致性测量。
- **迁移的 token 账不干净**：GLM-5.3 上 pass@1 +15.8pt 但 token 也 +4.2%，「效率增益」不可迁移；DeepSeek 上 token −26% 与 +5.3pt 同时出现，无法拆出哪个是 harness 哪个是模型本身。
- **与自家前代 AHE（2604.25850）同源**：AHE 23.7% 是作者自己的实现，Meta-Harness（2603.28052）与 Claude Code 的配置细节未给，横向对比的口径不完全对等。
- **未验证**：单轮进化的墙钟与美元成本、需求库在轮次间的净增长、被 Triage 拒掉的 issue 里有多少其实是真需求（假阴性）——这三项都没有数据。

## 装置层核对（2026-11-21，源码逐行，非论文数字复现）

本节的目的是把「进化期间不跑 verifier / 需求当合并门」这条主线从**论文陈述**核对到**代码级事实**，并明确本项目对它的可控边界。所有断言带 `/tmp/AHE-Beta`（GitHub `Curry09/AHE-Beta`，MIT，commit `0370ec2`，2026-11-19）落盘源码 path:line；**不是对上表任何 performance 数字的复现**。

| 论文/机制声称 | 代码落点（逐字） | 核对结论 |
|---|---|---|
| 进化期间 benchmark 不进选择回路 | `backend/ahe_beta/loop/metrics.py:6`「Benchmark results are observational only and never influence run_round.」 | **设计声明成立，但仅文档级**：全仓 grep `metrics.` 与 benchmark 断言只命中这一处 docstring，无 assert / 运行闸强制。即「benchmark 不进 run_round」靠的是代码结构（selection 只读 feeling/backlog），不是可失败的护栏。 |
| 选择/退化信号 = 用户主观评分 + 可执行 backlog | `metrics.py` `Metrics.feeling_trend()` 读 `SessionStore.index()` 的 `score`（`type(score) is int` 过滤）；`issue_curve()` 从全 issue 状态 derive executable backlog（unclosed triaged issues + RFCs，排除 needs-triage/rejected/needs-info/superseded） | 与论文 §3 一致。**注意本地 `SessionStore` 无 labels/closure 时间戳 → `issue_curve` 返回空序列**（docstring 自陈），即 offline 单跑时这条信号是缺席的。 |
| 评分计划冻结在派发前（防判据漂移） | `backend/ahe_beta/experiment/grading_inputs.py:27 def selections(self, known_tasks: set[str]) -> dict[str, dict]`：未知 task / 重复 task 均 `raise ConfigError`；`read_material()` 拒 symlink、`O_NOFOLLOW|O_NONBLOCK`、限长；`GradingPlan` frozen dataclass 带 `digest`/`payload` | **有运行时强校验**（与 benchmark 排除那条形成对比：真正要防的漂移做了 assert，benchmark 排除没做）。这是本框架「判据无验证器」缺口的一个可抄结构：把判据冻结 + 白名单做成 fail-closed。 |
| 同一 SHA 快照 + shared workspace 防 harness 嘴硬 | `orchestrator.py:204 def run_round(self, ref, *, deliver=True, round_no=None)`：launcher 按 SHA checkout（Spec-0007/T2，`ref` 只是上一轮观测游标，trunk 跟 live main HEAD）；shared workspace 同目录注入给 harness 的 `SANDBOX_WORK_DIR` 和用户 agent（Spec-0008/T1 v2） | 设计意图明确写进 docstring：**防「harness 嘴硬说 test passed」**（环境缺失时用户 agent 在同目录自己验）。与本工作区 AGENTS §29「收尾在目标树重跑」同型。 |

**装置可执行性取证**：`cd /tmp/AHE-Beta && python3 backend/scripts/offline_demo.py` → rc=0，末行 `Offline demo complete: scripted sessions only; no model, forge or delivery invoked.`。demo 走 4 个 scripted turn（TURN3 `failed_blame_harness`→`send_message` 要求 harness 改用标准 pytz 并跑纽约 DST 检查；TURN4 `satisfied`→`accept`；FEELING SCORE llm-rated 4/4、derived 4/4；FEEDBACK SIGNALS 含 `GOAL_TERMINAL_AUDIT_WARNING: terminal_effect_mismatch:accept:missing` 与 `GOAL_ACCEPT_UNVERIFIED: B0`）。**关键**：这是 scripted persona、零模型调用、零 forge/delivery，demo 里的 4/4 评分是脚本写死的，与上表任何实验数字无关，不能拿来对照。

**与本项目主线的关系**：判决文档的主线是「判据选择比执行重要且无验证器」（P9 选不出 / P12a 判不准 / CG1 只能剔除无分辨力判据）。AHE-Beta 提供的是一个**异质对照**——它不试图自动选判据，而是把「判据」外置成真实用户接受/报障（`feeling_trend`）与可执行 backlog，再叠加评分计划冻结（`grading_inputs.py`）与同目录验证（`orchestrator.py`）两道 fail-closed。这解释了为什么它能「不跑 verifier 仍涨」：**它不是解决了判据选择问题，而是换了一个不会漂移的判据来源**。对本项目的可迁移点是那两道 fail-closed 结构（判据冻结白名单 + 执行同目录），不是它的分数。

**边界与未闭合**：①本核对只读源码 + 跑 scripted demo，**没有** OpenAI/Anthropic 兼容模型端点、Docker(local)/E2B 执行后端，无法做真复现；②benchmark 排除是文档声明无 assert，不能声称「已验证不会泄漏 benchmark」；③上表所有论文数字（pass@1 / token / 迁移）均为外部读数，本项目未复现，禁止在任何收据里写成「我们复现了」。
