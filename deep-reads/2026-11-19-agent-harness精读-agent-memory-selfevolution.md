# 《How Much Should an Agent Remember?》+《Feedback-Free Self-Evolution Reshapes Agent Skills》精读

> 来源：两篇 2026-11-19 同日提交的 arXiv 一手论文（均 cs.AI / IAAI）
> 链接：https://arxiv.org/abs/2611.26361 ｜ https://arxiv.org/abs/2611.25534
> 精读日期：2026-11-19（两篇 abs 页均逐字验号：号-题-日期一致；摘要全文实读）
> 梯队：第一梯队（agent memory 与 skill 自演化，直接改变「记忆该存多少 / 技能能不能让模型自己改」的工程做法）

**一句话结论**：两篇论文从两个方向回答同一工程问题——**「让 agent 自己维护记忆/技能」到底该不该做、做多少**。2611.26361 的结论是「正确记忆量是模型的属性，不是记忆的」（强模型加 guideline 持续涨，弱模型反而要**少而精选**）；2611.25534 的结论更硬：「无反馈的自演化会让技能**变差**」——30 轮改写后 SkillsBench 平均掉 **15 分**，因为改写把技能拉向模型自己的先验、先丢掉模型写不出来的那部分专家知识。

---

## 一句话背景
2026 年的 agent 工程里，「self-distilled memory」和「让模型自己重写 skill」是两个高热度但缺乏部署态证据的方向。前者把 agent 历史轨迹蒸馏成 lesson → guideline；后者让模型在没有任何任务反馈的情况下反复重写专家写的 skill。两篇都在**部署态/受控实验**下量了收益与反效果，而不是 bench 上的理想口径。

## 关键证据与数字

### 论文一：2611.26361（IBM，部署于 CUGA / watsonx Orchestrate，开源 altk-evolve）
> 来源：https://arxiv.org/abs/2611.26361（2026-11-19，cs.AI，Accepted to IAAI）。以下数字逐字出自摘要。

- **pipeline**：从 agent 自己的轨迹里挖 **1–3 条 lesson/episode**，再 consolidate 成更少的 **guideline**（每条记录合并了多少 lesson）；推理时给全部 guideline 或一个精选子集。
- **主仪器**：AppWorld benchmark，模型基线任务完成率跨 **40–92%**。
- **核心发现（原文原句意译）**：「the right amount of memory is a property of the model, not the memory」——**强模型**随 guideline 增加**持续涨**；**弱模型**用全集不如用**小精选子集**。
- **DeepSeek-V3.2**：用**全 191 条** guideline，任务完成 **+9.5 分**、场景完成 **+16.1 分**。
- **gpt-oss-120b**：基线 **39.9%** 任务完成；用**全 199 条**到 **51.2%**，但用**约 29 条精选子集**到 **55.4%**（两次运行均值）——即弱模型上「少而精」比「全」高 **4.2 分**。
- **报告的失败模式**：① 一条高支持度 guideline **反而帮倒忙**；② consolidate 时 **provenance 被静默丢掉**；③ 一个被吞掉的 API error 让**每个任务都失败却产出看似合理的日志**；④ 一个 baseline confound 差点导出与前方法的误导性对比。

### 论文二：2611.25534（How Feedback-Free Self-Evolution Reshapes Agent Skills）
> 来源：https://arxiv.org/abs/2611.25534（2026-11-19，cs.AI）。仓库 github.com/LitaoGuo/How-Self-Evolution-Reshapes-Skills。

- **实验设计**：让模型在**没有任务、没有 run、没有 judgment** 的情况下，一轮又一轮重写专家写的 skill，再用重写后的 skill 跑 agent。
- **主结果**：技能**失去价值而非改进**——每个被测模型在**每个** benchmark 上表现都更差，30 轮后在 **SkillsBench 平均掉 15 分**。
- **机制**：用模型「仅凭 topic 写出的 skill」作先验对照，发现改写**把 skill 拉向这个先验**，并且**最先丢掉先验之外的知识**；把这些知识**放回去**能恢复大部分丢失的 pass rate——即「专家 skill 的价值，主要在于模型自己写不出来的那部分」。
- **解法 SkillDiff**：**就地标记**这部分知识（不改 skill 文本），在**无反馈**条件下把 SkillsBench pass rate **平均 +4.8 分**。

## 可抄要点（工程实践）
1. **记忆量按模型定制，不要一套 guideline 打天下**：强模型可以吃全集（DeepSeek-V3.2 +9.5/+16.1），弱模型要**精选子集**（gpt-oss-120b 29 条 55.4% > 199 条 51.2%）。上线前先在自己的模型上量「全集 vs 子集」的交叉点。
2. **consolidate 必须保留 provenance**：2611.26361 明确点名「provenance silently dropped during consolidation」是真实踩坑——合并 lesson 时要记录「这条 guideline 来自哪些 lesson」，否则无法回溯坏 guideline。
3. **别让模型无反馈重写 skill**：2611.25534 证明这是负收益（-15 分/30 轮）。要改 skill，要么带任务反馈，要么用 SkillDiff 式的「标记而非改写」。
4. **把「模型写不出来的知识」当资产保护**：skill 的价值 = 模型先验之外的专家知识。做 skill 版本管理时，优先 diff 出「被改写掉的、模型本来不会写的段落」，这些是资产不是噪音。
5. **警惕「看似合理的日志」**：被吞掉的 API error 让每个任务失败却输出 plausible log——agent 的失败要能从日志里**一眼看出是失败**，而不是靠人去猜。

## 局限
- 2611.26361 的样本是 AppWorld 单基准 + 若干模型；「记忆量随模型变化」的结论在更长任务、更多工具域上是否成立未验。
- 2611.25534 的 -15 分是 **30 轮**无反馈改写的平均结果；轮数、改写粒度、skill 类型（procedural vs declarative）对衰减曲线的影响原文未全展开。
- SkillDiff 的 +4.8 分是「无反馈 + 不改文本」的增益，能否叠加在有反馈的自演化之上、是否引入新的过拟合，需读全文实验节确认。
- 两篇均为 2026-11-19 新提交（v1），尚无同行评审后的复现记录。
