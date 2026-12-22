# 《EvoX: Rethinking the Agent Harness as a Runtime Policy》精读

> 来源：arXiv:2611.15006，v1，2026-11-11 提交（abs 页验号：号-题一致）；本轮已取全文 PDF（15 页）逐节核对
> 作者：Haoyang Zhang, Qumeng Sun, Xiao Zhang, Xiang Liu, Zhidong Fan, Junjie Wang（Infinite Evolution Lab, EvoMap）
> 链接：https://arxiv.org/abs/2611.15006
> 精读日期：2026-11-17
> 梯队：第一梯队（直接改 agent harness 架构认知的一手论文）

**一句话结论**：把 harness 从「模型外围的提示工程」升格为「运行时策略（Operational Policy）」，与模型的 Semantic Policy 并列，用确定性运行时控制（动作落地、执行连续性、结果锚定）补模型决策到执行成功的缝隙；691 个共同 task-model 对上 56.2% 最高成功率、均高出其余五 harness 约 3.0pt，但按模型拆分从 −1.3pt 到 +10.7pt 不等——**harness 增益是模型耦合的，换模型必须重调重测**。

---

## 关键证据与数字（全文 PDF 逐节核对，可复算）

### 1. Operational Policy 的形式化（§3.2，原文公式）
- 模型 = Semantic Policy πθ，harness = Operational Policy H = (Γ, Δ)：Γ 是给模型的 guidance，Δ 是确定性运行时控制。每步：
  `g_t = Γ(h_t, s_t)`；`c_t = Ctx(x, h_t, g_t, T_t)`；`u_t ~ πθ(· | c_t)`；`(â_t, d_t) = Δ(u_t, s_t, T_t)`。
  Δ 产出可执行动作 â_t 与 disposition d_t（允许执行/返回诊断/终止），工具反馈或运行时诊断回写 h_{t+1}, s_{t+1}。**不是额外训练一个策略网络**。
- 混合控制的分工：Γ 塑造模型如何响应反馈；Δ 做工具校验、有界接口纠正、重复错误检测，可直接拒绝不兼容操作或掐断无效循环，无需模型再决策。

### 2. 三个机制（§3.3，全文细节）
- **Action Realization**：tool-call detection → schema validation → argument normalization；识别格式损坏的结构化调用或非标准文本形式表达的工具意图；可恢复时做**有界**归一化，否则拒绝/退回模型纠正，不任意重解释。
- **Execution Continuity**：失败后 Γ 引导模型诊断并改动作；Δ 监控重复错误模式、必要时触发 circuit breaker；上下文管理 + **自动 compaction** 防上下文耗尽。平衡「可纠正就继续」与「无效重复就停」。
- **Outcome Grounding**：Γ 引导模型区分「想做的动作」与「已完成的操作」，按观察到的工具结果报告。**注意：主要靠给模型的指令，不是独立正确性验证器**；论文明确说报告本身不被当作完成证明。

### 3. 评测设置（§4–5.1）
- **Contrast** 公平契约分三类条件：locked（锁定）/ shared（共享）/ harness-native（原生保留）。各 harness 保留自己的 system prompt、工具接口、上下文管理、执行循环与恢复策略——不统一压扁，否则测的是被阉割版。
- 5 benchmarks：Aider Polyglot、GAIA、Harbor Index、SWE-Live、Terminal-Bench 2.1；6 模型：Opus 5、Sonnet 5、GPT-6 Astra、GLM-5.3、Kimi K3、DeepSeek V4 Flash；6 harness：EvoX、Pi、Claude Code、Hermes、Prime Agent、Codex。
- EvoX 配置：v1.1.0-pre.93，non-interactive 模式，**memory / evolution / extensions 全部关闭**（注意：系统本身支持长期记忆与 GEP 经验进化，关闭是为了只测基线 harness）。
- 主比较口径：691 个**六个 harness 均有有效评分**的共同 task-model 对；无效 trial 与确认的答案泄漏被排除。成功 = benchmark 自带 verifier 的二元结果；超时后 verifier 通过也记失败。

### 4. 结果数字（§5.2–5.6，Figure 3/4、Table 1/2、Figure 5）
- 总体成功率：EvoX **56.2%** > Pi 55.9 > Claude Code 55.3 > Hermes 54.4 > Prime 50.4 > Codex 49.6；其余五个均值 53.1%，EvoX 高出约 3.0pt。
- 按模型（EvoX 相对其余五 harness 均值的 Δpp）：GLM-5.3 **+10.7**（EvoX 57.8%）、Kimi K3 **+7.9**（61.3%）；Opus 5 +0.4、GPT-6 Astra +0.5；Sonnet 5 **−1.3**、DeepSeek V4 Flash **−0.6**。一方亲和：Claude Code 在 Opus 5 上 74.8%、Codex 在 GPT-6 Astra 上 80.2% 均为各自最佳——**没有跨所有模型通吃**。
- 按任务（Table 1，EvoX vs Δpp）：Aider Polyglot 64.7 (+4.0)、GAIA 86.7 (+3.0)、Harbor Index 27.3 (+0.8)、SWE-Live 48.4 (+5.4)、Terminal-Bench 2.1 57.3 (+1.5)。EvoX 只在 Aider/GAIA 榜首；Harbor 最佳是 Claude Code 31.5、SWE-Live 是 Pi/Claude Code 49.2、Terminal-Bench 是 Pi 60.7。
- 终止行为（Table 2，691 对）：EvoX 正常完成率 73.4%（其余均值 73.3%，几乎相同），但**正常完成后的 verifier 成功率 73.6% vs 其余均值 68.3%**——增益不是靠「更常收工」，是靠「收工时更常真的做对」。EvoX 明细：373 pass / 134 fail / 117 exit / 49 TO-F / 4 TO-P / 12 Cap-P / 2 Cap-F。
- 轨迹证据：复核 22 条 EvoX 成功轨迹；其中 15 条是「EvoX 成功且至少 4 个对手失败」的配对，8 条显示更深入的执行锚定验证；如 cancel-async-tasks（GLM-5.3）用子进程真实 SIGINT 复现重复取消、capstone-2743 用 GDB 定位越界并用约 23 万种 encoding 差分验证。
- 敏感性（Figure 5）：逐个排除单个模型后 EvoX 优势**始终为正**，但排除 GLM-5.3 掉 1.5pt、排除 Kimi K3 掉 1.1pt；反例：排除 Sonnet 5 让 Pi/Claude Code 各掉 1.9/1.8pt，排除 GPT-6 Astra 让 Codex 掉 1.5pt。

## 可抄要点（工程实践）
1. **Harness 三层职责切分**：动作落地（schema 校验+有界纠正+拒绝兜底）、执行连续性（重复错误检测+熔断器+自动 compaction）、结果锚定（报告须引工具观察）。与本工作区「verifier 门/证据落盘」纪律同构。
2. **评 harness 别阉割被测对象**：保留各自原生 prompt/工具/循环，公平性靠显式契约（locked/shared/native）+ provider-bound 请求审计 + 证据裁决，而不是靠统一 prompt。
3. **换模型重调 harness**：+10.7 vs −1.3 的跨度说明重试策略、熔断阈值、落地规则是模型耦合参数；换模型后基线归零重测，别照搬另一模型上的最优配置。
4. **把「完成率」和「完成后的正确率」拆成两列**：73.4 与 73.6/68.3 这组数字说明只看 termination rate 会误判 harness 质量；评测表至少要有这两列。
5. **别把 Outcome Grounding 当 verifier**：论文里它只是给模型的 guidance；要硬保证完成声明可信，仍要自建独立验证器（这正是 Contrast 的 verifier 层在做的事）。
6. **报配置版本**：v1.1.0-pre.93 + 关闭记忆/进化/扩展；任何 harness 对比都要把被测配置钉到能复现的版本与开关状态。

## 局限
- Technical report（15 页），非同行评审；作者同时是被评测 harness 的实现方，Contrast 是其自建框架。
- 数字是 691 个「共同有效对」上的口径，排除无效 trial 与确认泄漏后的生存者集合；每 benchmark 的 n 未在正文表格逐项列出。
- 56.2% 与 Pi 55.9% 差距极小，全文无显著性检验（无 p 值/置信区间/bootstrap）、无成本/延迟/token 对比——「最高数值」不等于统计显著或更省。
- 轨迹证据只有 22 条复核样本、其中 8 条支撑「更深入验证」的定性结论，不能外推为因果机制。
- 增益仅在关闭记忆/进化/扩展的基线配置上成立；开启这些可选能力后的效果本文未测。
