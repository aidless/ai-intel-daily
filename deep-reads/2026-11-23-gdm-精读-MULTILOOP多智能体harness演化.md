---
confidence: 🟢 高
verified: arXiv HTML 正文与附录 A–H 全文；作者归属另核 arXiv TeX 源 /tmp/src15754/neurips_2026.tex:97-107
verified_date: 2026-11-23
scope: 摘要、正文与附录数字；第四节工程迁移与第六节判断为推测（未核）
notes: 作者归属为 Google Research 与 Tel Aviv University，非 Google DeepMind；未见公开代码链接；未独立复现
---

> 一句话总结：MultiLoop 让 coding agent 读 rollout 并迭代修改 harness，在 10 个训练难题上把多智能体 DeepSearchQA FC 从 67.27% 提到 71.88%（+4.61pp），但增益主要来自 prompt 与新工具，且伴随推理量上升，orchestration failures 大体保留。

> **基本信息**：MULTILOOP: Evolving Multi-Agent Harnesses for Complex Information-Seeking Tasks（arXiv:2611.15754）  
> 作者：Daniela Gottesman、Gal Yona、Ori Ram、Zorik Gekhman、Jonathan Herzig、Mor Geva、Roee Aharoni  
> venue：Accepted to NeurIPS 2026 CL4FMAgents Workshop（abs 页评论）；DOI：10.48550/arXiv.2611.15754  
> 归属核实：HTML 作者块与 TeX 源 `/tmp/src15754/neurips_2026.tex:97-107` 一致；Daniela Gottesman 为 Tel Aviv University 且致谢 Google Research 实习，Gal Yona、Ori Ram、Zorik Gekhman、Jonathan Herzig、Roee Aharoni 属 Google Research，Mor Geva 属 Tel Aviv University；作者机构写作 `Google Research` 与 `Tel Aviv University`，非 `Google DeepMind`  
> 代码链接：论文 abs 页与 HTML 正文未见公开仓库链接

## 一、核心问题与动机

- LLM agent 表现由底层模型与 harness 共同决定，harness 包含 prompts、tools 与 orchestration logic（§1）。
- 已有 automated harness optimization 多聚焦 single-agent；multi-agent 还涉及 subagent 交互方式、委托边界与信息共享，故障会跨 agent 级联（§1、§5）。
- 作者问：coding agent 驱动的优化 loop 能否诊断并修复多智能体 harness 的失败；优化后哪些 failure modes 仍保留（§1）。
- 任务载体是 DeepSearchQA 的多步信息检索，评测目标是完整实体集合 exact match，适合观察检索、综合与委派错误（§3）。

## 二、方法

| 模块 | 论文做法 | 证据位置 |
|---|---|---|
| Evaluate | 把 rollouts 转 markdown，区分 orchestrator 与 subagent，保留 thought、tool call、tool output、answer；记录 accuracy history 并支持 rollback | §2.1、§2.3 |
| Optimize | Antigravity coding-agent SDK 读写 harness 文件、grep、执行 shell、使用版本控制；每轮依据 evaluator 反馈提出并实施编辑 | §2.2 |
| 初始多智能体 | orchestrator 通过 `spawn_sub_agent` 委派；subagent 在独立 context 调工具，orchestrator 只收 final answer | 附录 C |
| 训练选择 | 10 个所有未优化系统均答错的难题；测试为剩余 890 题，所有优化 loop 固定 10 iterations | §3、附录 B |
| 模型 | 被评估模型 Gemini-3-Flash；Optimizer 为 Gemini-3.1-Pro + Antigravity | §3 |
| 指标 | FC = semantic exact entity-set match；Gemini-3-Flash 加 DeepSearchQA grader；2 runs 平均并报 95% CI | §3 |

- 优化变量覆盖 harness code 与配置，prompt-only ablation 只改 system instructions、injected messages 与 function declarations（§3、§4）。
- Evaluator 把长 rollout 结构化后交给 coding agent，是多智能体场景下降低 optimizer context 压力的关键工程接口（§2.1）。
- 失败分类在优化前后共用 taxonomy，用于检查“分数提升”是否伴随 orchestration failure 下降（§4、附录 F）。

## 三、实验与结果

| 系统 | 890 test FC（%，2 runs 平均 ± 95% CI） | 出处 |
|---|---|---|
| Search Agent | 58.35 ± 2.29 | Table 1（§3） |
| Search + Other Tools（SPOT） | 68.69 ± 2.16 | Table 1（§3） |
| Orchestrator w/ SPOT subagents（未优化） | 67.27 ± 2.18 | Table 1（§3） |
| SPOT + full harness optimization | 65.54 ± 2.21 | Table 1（§3） |
| Multi-agent + full harness optimization | 71.88 ± 2.09 | Table 1（§3） |
| Multi-agent + prompt-only optimization | 64.62 ± 2.22 | Table 1（§3） |

| 维度 | 结果 |
|---|---|
| 主收益 | full optimized multi-agent 比未优化 multi-agent +4.61pp，比最佳 single-agent +3.19pp（§3） |
| 反例 | single-agent 优化后 −3.15pp；prompt-only 比未优化 multi-agent −2.65pp（§3） |
| 工作量变化 | orchestrator steps 6.3 vs 4.3；subagents 14.0 vs 10.9；单 subagent steps 17.9 vs 13.9；每问 250 vs 152 subagent steps、236 vs 141 subagent tool calls（§4，图 1） |
| prompt-only 轨迹 | 7.7 subagents、20.6 steps、19.6 tool calls；46% 触 30-step limit（未优化 19%、full 35%）；总 steps 158 vs 152（§4） |
| 改动类型 | 多为 system instructions、function declarations、error messages 与 tool-use 说明；唯一架构改动是新增 `download_file`；最佳跃升来自 download tool 改进与更严格 final-answer formatting（§4、附录 G） |
| 失败分析 | 手工检查 11 条翻转 trajectories，9 题由错变对、2 题退化；7 类失败为 Bad Orchestration、Ineffective Tool Usage、Retrieval Scope Drift、Criterion Mismatch、Tool Output Misreading、Retrieval Dependency Errors、Final Answer Composition（§4、附录 F） |
| 评测成本 | 890×2 单次 test 评测：未优化约 $7.3K、full 约 $12.9K、prompt-only 约 $9.5K；10 题 train 评测分别 $104 与 $213（附录 E） |

核验索引（证据层：arXiv HTML 正文与附录转文本 `/tmp/paper2.txt`；机构归属为 arXiv TeX 源）：

| 数字或断言 | grep 模式 | 原文行号与互证 |
|---|---|---|
| Table 1 六个 FC 值 | `58.35`, `68.69`, `67.27`, `65.54`, `71.88`, `64.62` | /tmp/paper2.txt:50–60；表题、表格与 §3 Results 段互证 |
| +4.61pp、+3.19pp、−3.15pp、−2.65pp | `4.61%`, `3.19%`, `3.15%`, `2.65%` | /tmp/paper2.txt:39、66；摘要/引言与正文互证 |
| 250 vs 152、236 vs 141、46%/19%/35% | `250`, `152`, `236`, `141`, `46%` | /tmp/paper2.txt:73；正文与图 1 说明互证 |
| compute-matched 留作未来工作 | `compute-matched`, `additional compute` | /tmp/paper2.txt:73、89；§4 与结论互证 |
| 10 题训练、890 题测试、2 runs | `10 challenging`, `890`, `two runs` | /tmp/paper2.txt:49、64；设置段与评测段互证 |
| 作者机构 | `Tel Aviv University`, `Google Research` | /tmp/src15754/neurips_2026.tex:97–107；TeX 源与 HTML author block 互证 |

## 四、与 AI agent 工程实践的关系

- rollout-to-markdown 是把多智能体执行痕迹转成可优化底物的实用设计：统一 orchestrator 与 subagent 的事件顺序，保留 thought、工具调用与输出（基于证据的推测）。
- accuracy history 加 rollback 给自动优化提供基本安全网；生产 harness 变更应绑定版本、评测分数与回退点（基于证据的推测）。
- 失败 taxonomy 与分数并列看：本论文的 orchestration failure 在优化后大体保留，说明总分上升会掩盖多智能体协作层的结构性问题（基于证据的推测）。
- 允许工具与 schema 变更优于只改 prompt：prompt-only 总工作量近似未优化但分数更低，full optimization 的跃升主要来自 `download_file` 与答案格式约束（基于证据的推测）。
- 成本口径必须在 harness 优化报告中前置：单次 890×2 评测从约 $7.3K 到约 $12.9K，任何“自动优化很便宜”的叙事都要对应到实际 token 与工具调用账单（基于证据的推测）。

## 五、局限

- 最强批评：+4.61pp 的归因混入额外推理算力与工具变更，实验证据支持“端到端分数提升”，尚不足以把增益单独归为更好的 orchestration 或 harness design。
- 反驳存活检查：“这条批评若成立，论文会承认吗？”会：§4 明写 full optimization 让系统做更多工作，并写明 compute-matched comparison 留作未来工作；含附录 grep（`compute-matched`、`additional compute`、`fixed compute`、`250`、`152`、`236`、`141`）已核对，附录 B/E 只补充模型、benchmark、iterations 与成本范围，未提供该对照。
- 跨设计检查：Table 1 的 prompt-only ablation 与 §4 轨迹统计已读完。prompt-only 总 subagent steps 158 接近未优化 152 且分数更低，削弱“纯靠步数增加”的单一解释；但 full optimized 仍有 250 vs 152 steps、236 vs 141 tool calls，并新增工具，故归因仍混在一起。
- 存活判决：保留为作者自陈的残留限定，表述为“harness 优化在该设置下有效，但增益来源未分离”；稻草人版本“harness 优化毫无效果”被 Table 1 排除。

## 六、个人体会

- 这篇论文最值得借鉴的是把多智能体 harness 当作可编辑软件，而非只当作 prompt 集合；Evaluator/Optimizer 分离也让每轮变更有可追踪的评测依据。
- 对 AI agent 工程实践的启发是先把轨迹做成结构化、可 grep、可 diff 的 artifact，再讨论自动修复；没有这一层，coding agent 只能凭自然语言印象改配置。
- 对 AI agent 工程实践的启发还包括在优化目标里显式加入 compute budget 与结构变更正则，否则 optimizer 会倾向表面 prompt 改写、更长轨迹或新增工具。
- 个人判断：结论“orchestration failures 大体保留”比分数提升更有长期价值；它为多智能体研究划出下一道门槛，即让优化器改动 delegation 与 inter-agent information passing，而非继续堆叠工具说明。
