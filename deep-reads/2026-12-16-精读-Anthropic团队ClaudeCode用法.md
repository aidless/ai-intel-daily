---
title: "精读：Anthropic 团队怎么用 Claude Code（2025-07 案例文）——7 类用法、自述数字与 2026 官方修正"
source_url: "https://claude.com/resources/articles/how-anthropic-teams-use-claude-code"
published: 2025-07-24
read_date: 2026-12-16
verification: "一手：claude.com 原文页直接抓取（HTTP 200）；2026-12-08 修正来自 claude.dev/blog/unhobbling-agent-harnesses/ 原文抓取；官方文档 code.claude.com/docs/en/sub-agents 与 /docs/en/memory 直接抓取；交叉核验子代理 verify-claims、edge-evidence（本会话）。原文所有数字均为自述轶事，无样本量/基线/统计方法。"
---

# 精读：Anthropic 团队怎么用 Claude Code

## 来源与链接

- 原文：https://claude.com/resources/articles/how-anthropic-teams-use-claude-code
  - 页面信息：Claude Resources → Articles；分类 Best practices；产品 Claude Code；日期 July 24, 2025；9 min read；未署名作者。
- 2026 修正：Anthropic（Lance Martin）《Unhobbling agent harnesses》https://claude.dev/blog/unhobbling-agent-harnesses/ ，2026-12-08。
- 官方文档（2026-12-16 抓取）：https://code.claude.com/docs/en/sub-agents 、https://code.claude.com/docs/en/memory
- 对照：本工作区笔记 `notes/2026-12-15-精读-Anthropic-agent团队规模化.md`（2026-12-15 技术报告）

## 一句话结论

这篇文章是 2025-07 的**定性案例集**：7 类场景（导航/测试评审/调试/原型/文档/自动化/总结），全部是员工自述；给出的 3x、80%、20 分钟等数字**没有样本量、基线或统计方法**。可迁移的是三种工作方式——**文件优先定位**、**对独立且耗上下文的单元做子代理 fan-out**、**设计阶段先枚举错误/边界状态**——但 Anthropic 2026-12 的官方规则对同批做法给出反证（强制 subagent 委派 +55%、验证仪式 +23%、冗余审查 +89% 的无收益成本），所以落地时必须写成**带触发条件的判断**，而不是固定流程。

## 原报告的 7 类用法（逐条摘要）

### 1. 代码库导航与理解

- 基础设施新 data scientists：把整个代码库交给 Claude Code，读 `CLAUDE.md` 文件，找相关文件，解释数据管道依赖、展示上游数据源→看板，替代传统数据目录工具。
- Product Engineering：把 Claude Code 当任何编程任务的 “first stop”，先问它要检查哪些文件（bug fix / feature / analysis），省掉人工收集上下文。
- 可迁移：**先定位文件与入口图**。

### 2. 测试与代码评审

- Product Design：给新功能写全面测试；GitHub Actions 自动 PR 评论，Claude 处理格式与测试重构。
- Security Engineering：从 “design doc → janky code → refactor → 放弃测试” 改为：要伪代码 → 引导 TDD → 定期检查。
- Inference：让 Claude 用 Rust 等不熟悉的语言写测试逻辑。

### 3. 调试与排障

- Security Engineering：事故中把 stack trace 与文档交给 Claude 追踪控制流；原话 “10-15 minutes of manual scanning now resolve 3x as quickly”。
- Product Engineering：在陌生代码库里问「Can you fix this bug? This is the behavior I'm seeing」并 review 方案。
- Data Infra：Kubernetes 集群不再调度 pod；喂 dashboard 截图，Claude 按菜单引导 GCP UI 找到 pod IP 耗尽，给出建新 IP 池并加入集群的精确命令，“saving them 20 minutes”。

### 4. 原型与功能开发

- Product Design：喂 Figma 设计文件，设 autonomous loops（写代码、跑测试、连续迭代）；在沙箱 one-shot 后让 Claude 自己迭代；让 Claude 给自己实现 Vim key bindings（“minimal human review”）。
- 意外用法：让 Claude 画出 error states / logic flows / system statuses，在**设计阶段**找 edge cases，而不是开发时才发现。
- Data Scientists：不熟 TypeScript 也能用 Claude 写整个 React 应用可视化 RL 模型性能。

### 5. 文档与知识管理

- Inference：无 ML 背景的人让 Claude 解释模型函数；原话 “normally requires an hour of Google searching now takes 10-20 minutes—an 80% reduction”。
- Security Engineering：用 Claude 读多份文档，产出 markdown runbooks 与 troubleshooting guides，作为生产排障上下文。

### 6. 自动化与工作流

- Growth Marketing：agentic workflow 处理含数百条广告的 CSV → 找出表现差的 → 在严格字数限制内生新变体；“two specialized sub-agents” 几分钟生成数百条（非数小时）。
- Figma 插件：程序化换标题/描述生成 up to 100 ad variations，“hours of copy-pasting to half a second per batch”。
- Legal：做电话树原型，帮人找到对的律师。

### 7. 作者总结

“Claude Code works best when you focus on the human workflows that it can augment… treat Claude Code as a thought partner rather than a code generator.”

## 数字逐条核对

| 原文字句（逐字摘） | 数值 | 上下文 | 判定 |
|---|---|---|---|
| “10-15 minutes of manual scanning now resolve 3x as quickly” | 10–15 min → 3× 快 | 安全工程排障 | 自述，无计时样本/任务清单/方法 |
| “an hour of Google searching now takes 10-20 minutes—an 80% reduction” | 1h→10–20min，称 80%↓ | 推理团队解释模型函数 | 自述；1h→10–20min 按算术是 67%–83%，与 80% 大致相符但区间宽，口径不明 |
| “saving them 20 minutes of valuable time” | 省 20 min | 单次 K8s 事故 | 单次自述 |
| “two specialized sub-agents … hundreds of new ads in minutes instead of hours” | 数百条，分钟 vs 小时 | 增长营销 CSV 流程 | 自述，无对照 |
| “up to 100 ad variations” | ≤100 | Figma 插件换标题描述 | 自述 |
| “hours of copy-pasting to half a second per batch” | 数小时→0.5s/批 | 同上 | 自述，口径不明（什么算 batch） |
| “minimal human review”（Vim key bindings） | 定性 | 产品设计内部 | 轶事 |

关键判定：全文没有样本量、基线组、统计方法或可复算工件；这些数字只能当**轶事/线索**，不能当测量结果引用（对应 AGENTS.md 铁律 1/2）。

## 三条可迁移做法与 2026 官方修正

### 做法 1：文件优先导航（先列候选文件，再读）

**2025 原文依据**：Product Engineering 把 Claude Code 当 “first stop”，先问 “which files to examine”；新 data scientists 靠 `CLAUDE.md` 找上下文。

**2026 官方文档**（code.claude.com/docs/en/memory，直接抓取）：
- `CLAUDE.md` 在启动时加载；子目录中的文件在读到该目录文件时才加载。
- “target under 200 lines per CLAUDE.md file. Longer files consume more context and reduce adherence.”
- “Claude treats CLAUDE.md files as context, not enforced configuration.”

**2026 官方文档**（/docs/en/sub-agents，直接抓取）：
- 内置 Explore 子代理：「file discovery, code search, codebase exploration」，并「keeps exploration results out of your main conversation context」；Explore/Plan 不带 CLAUDE.md 与 git status，保持研究快而便宜。

**落地判据**：改码/排障/评审首轮先列 3–8 个候选文件（`path`+一句理由）再读；不先全库 grep。用户给了路径则跳过。
**未测量**：对轮数/token 的实际影响，本工作区没有 A/B。

### 做法 2：子代理 fan-out（只在独立且耗上下文的单元）

**2025 原文依据**：Growth Marketing 用两个专门子代理批量生成广告变体。

**2026 文档**：子代理有独立 context window，把探索/日志/页面挡在主对话之外，只回摘要；sub-agents 文档列出 “Run parallel research” 模式。

**2026 反证**（claude.dev/blog/unhobbling-agent-harnesses/，2026-12-08，直接抓取）：
- “requiring Claude to send fact-finding to a specialist, rather than just making one available, raised cost per ticket by ~55%”（$1.63→$2.52；一个玩具 support-desk benchmark）。
- “a single agent using skills to manage its context often outperformed a pre-defined team of specialist sub-agents.”
- 该文建议：“Tell Claude when sub-agent delegation is worthwhile / Avoid mandatory delegation / Let Claude divide work by the context each part needs / Avoid fixed sub-agent roles”。

**落地判据**：派发前过两问（互不依赖 + 独立上下文价值 > 开销），且每单元会撑爆主上下文；prompt 写死输出 schema、字数上限、停止条件；主会话只收摘要并复核关键数字。禁止强制委派、禁止固定专家角色。
**未测量**：我们的广告变体 / 多来源核验任务上的单代理 vs 2 子代理对照未做。

### 做法 3：设计阶段枚举错误/边界状态

**2025 原文依据**：Product Design 让 Claude 画 error states、logic flows、system statuses，在设计阶段找 edge cases；作者称 “fundamentally improves their initial design quality and saves them hours of debugging later on”。

**2026 文档**：/docs/en/sub-agents 的 Plan 子代理用于设计实现计划；Unhobbling 建议「Give Claude the goal, the reasons behind it, and completion criteria」「Avoid prescribing steps unless their order or completeness matters」，验证放在完成时而非每步。

**2026 官方文档补充**（直接抓取核对，2026-12-16）：
- code.claude.com/docs/en/costs：“Use plan mode for complex tasks: Start in plan mode before implementation. Claude explores the codebase and proposes an approach for your approval, preventing expensive re-work when the initial direction is wrong.”
- code.claude.com/docs/en/best-practices：给 scope 时可说 “be ambitious: empty and error states, the save flow wired up, keyboard navigation, not just the layout”；评审 prompt 例子含 “check every requirement is implemented and the listed edge cases have tests”。（这是「说清范围/验收」而非独立的设计期枚举规则）
- **没找到**官方给出的「设计期 edge-case 枚举减少返工/token」的实测数字：Unhobbling 的 23%/89% 都是删结构省下的成本，不能反向当作加枚举的收益。

**落地判据**：设计产出先附 ≤1 页表「状态/触发 → 预期行为 → 验证方式」，每行可观察；只列验收点，不预设实现步骤；完成后按表逐条验。
**未测量**：原文没有给 edge-case 枚举的收益数字（“saves them hours” 是定性自述）；本工作区未做对照。

## 同文反证：2026 的「goldilocks」

- 验证仪式（“double-check your work”）+23% 成本，无性能收益（support-desk 44 tickets；$1.59→$1.95/ticket）。
- 每工具调用都过审查 +89% 成本，无准确率提升（$1.81→$3.42）。
- 强制 subagent 委派 +55% 成本。
- 把 booster（IMPORTANT/MUST/CRITICAL）当 effort 信号 +11% 成本。
- prompt/harness audit 在人工埋入 8 个反模式的 benchmark 上降成本约 23%、准确率 +0.8pt——作者明说 “we planted these patterns ourselves, so treat this as illustrative”。
- 结论：模型升级后要为过去的最优结构做减法；规则要写「何时适用」。

## 交叉核验（子代理 verify-claims / edge-evidence，2026-12-16）

- **原文数字**：与主会话逐条一致；未见公开的底层数据，也未见 Anthropic 对 3x/80%/20 分钟等数字的撤回或更正。80% 与「1 小时→10-20 分钟」按算术是 67%–83%（只有约 12 分钟才是 80%），原文没有 n 或方法。
- **2025 → 2026 的方向变化（关键）**：
  - memory 文档：“Claude skips anything it can derive from the codebase, such as architecture, file paths, or debugging fixes.”
  - best-practices 旧建议表：“Describe your architecture and file layout in CLAUDE.md → Claude reads the repo itself. Only write down what isn't in there.” 以及 “Claude starts every task by reading your code”。→ 2025 年「把整个代码库喂进去」式的做法已转为**精简 CLAUDE.md、让模型自己读代码**。
  - best-practices 旧建议表：“Use subagents to protect your context window → Running out of context is rarely the problem anymore. Subagents are still great for parallel work ... but each of those costs extra tokens.”
  - sub-agents：鼓励 “For independent investigations, spawn multiple subagents to work simultaneously”，也警告 “each subagent spends tokens of its own while it runs”；仍鼓励 “Design focused subagents: each subagent should excel at one specific task”。
  - 因此被 2026 论据否定的是**强制委派 + 按组织架构固定专家角色**，不是所有专业子代理。
- **设计/plan 阶段**：best-practices 推荐 “Brainstorm with Claude first”“Ask Claude to interview you instead”（直到写出 SPEC.md）以及 “Once SPEC.md exists, start a fresh session to build from it”；sub-agents 的 Plan 代理只读（不含 Edit/Write），“designing implementation plans”。
- **证据强度**：2026 Unhobbling 的 benchmark 是 44 张工单的玩具 support-desk，只报成本不报方差，作者自注 “We planted these patterns ourselves, so treat this as illustrative.”；未在广告变体任务上复现。
- **缺口**：未查 Wayback 比对 2025-07-24 原始快照；未找到 2026 官方对「设计期枚举错误状态」收益的量化证据；文档中没有 “file-first” 这个术语（那是本文的标签）。

## 落地记录（本次实际改动，2026-12-16）

工作区 `F:\deepseek`：

1. `AGENTS.md` 新增 §40（7 行）：三条判断规则 + 判据 + 指针；已走 shared_file_guard claim/verify/release；`git diff` 只增 7 行。
2. 新 skill `~/.dsh/skills/anthropic-team-patterns/SKILL.md`：三条的触发条件、反例、模板；本会话已出现在技能目录。
3. 以做法 2 实跑两个子代理（verify-claims 核验数字与 2026 修正；edge-evidence 查设计期边缘状态证据），主会话只收摘要——用户 agent 目录：本会话子代理结果并入下方「交叉核验」。
4. 以做法 3 对三条规则本身做错误状态枚举：产物 `notes/2026-12-16-三条做法-错误状态表.md`（4 列），用检查器验过：
   - `python3 scripts/error_state_table_check.py notes/2026-12-16-三条做法-错误状态表.md` → `verdict=PASS  8 条数据行，0 个问题`（rc=0）。
   - 检查器（2026-12-17 另一会话加进 skill 的落地件）判 4 列顺序、每行非空、「验证方式」列可执行证据。

## 信息缺口 / 未测量

- 原文各数字的原始计时/任务/样本不可得；不能复算。
- 「文件优先」候选清单对轮数/token 的收益未测。
- 子代理 fan-out 的净收益（含派发/回收成本）未测；2026 官方反证在 Claude 模型 + toy benchmark 上，未必可外推到本机 DSH。
- Product Design 的 edge-case 枚举收益没有数字，只有自述。
- 文章作者未署名；页面日期 2025-07-24（未见更新记录）。
