# arXiv 精读 · Agent 该记多少：自蒸馏记忆的部署教训（2611.26361）

- **来源**：https://arxiv.org/abs/2611.26361 — *How Much Should an Agent Remember? Deployment Lessons from Self-Distilled Memory for LLM Agents*（2026-11-19；cs.AI；IBM；**Accepted IAAI 2027 Oral**；HTML 全文已读）
- **一句话结论**：从 agent 自身轨迹挖 lesson（每 episode 1–3 条）→ 无损合并成 guideline（记录 support 数）→ 推理时给全部或筛选子集，这套管线（开源 `altk-evolve`，已部署 IBM CUGA / watsonx Orchestrate）的**核心发现是「合适的记忆剂量是模型的属性，不是记忆本身的属性」**：强模型（DeepSeek-V3.2）给全部 191 条 guideline 涨 +9.5 TGC / +16.1 SGC，弱模型（gpt-oss-120b）给全部 199 条只到 51.2%、筛到约 29 条反而 55.4%。价值不在方法本身，在七条部署教训（噪声地板、provenance、静默失败等）。

## 关键证据与数字
**管线三阶段**：抽取（train/dev 每条轨迹让 LLM 写 1–3 条祈使式 lesson，成功/失败极性来自 evaluator 的真实结果而非 LLM 自报）→ 无损合并（按 source-task embedding 聚类，只在簇内、且「遵循一条等价于遵循另一条」时才合并，每条 guideline 保留 `support` = 合并了多少条 lesson，输出 support 之和 = 输入 lesson 数）→ 交付（全部或按 support 筛选，经 MCP server 暴露 `get_guidelines` / `get_relevant_guidelines` / `save_trajectory`）。主仪器 AppWorld（每任务权威 pass/fail、分级难度、干净 train/dev/test），模型基线跨度 40%–92%。

| 数字 | 含义 | 出处 |
|---|---|---|
| **+9.5 TGC / +16.1 SGC**（全部 **191** 条 guideline） | DeepSeek-V3.2（中强模型）随 guideline 增加持续变好 | Abstract；Table（结论段） |
| 39.9% → **51.2%**（全部 **199** 条）→ **55.4%**（筛约 **29** 条，两次均值） | gpt-oss-120b（弱模型）全量不如小子集——剂量是模型的属性 | Abstract |
| 147 条 train/dev 轨迹 → 290 条原始 lesson（62 失败 / 228 成功） | DeepSeek-V3.2 的抽取口径；成功经验远多于失败 | §Extraction |
| Table 4：Base CUGA 71.03/54.76/9.63 → Ours(lossless) 72.42/58.93/9.31（TGC/SGC/Steps） | GPT-4.1 on AppWorld，三次均值；TGC +1.39、SGC **+4.17**、步数 −0.32 | 表 4 |
| Table 5：51.7%→55.8%（+4.1）；pass³ 27.5%→32.5%（+5.0）；turns 31.3→30.8 | GPT-4.1 on τ-bench retail（40 任务），sup3 配置仅 12 条 guideline | 表 5 |
| Table 6：No memory 87.8/84.8/33.8/219K → sup3(29) 88.4/83.9/33.8/234K → Lossless(164) **93.2/88.4/33.3/297K**（TGC/SGC/Steps/Tok/task） | GLM-5.3-Flash on AppWorld test_normal，两次均值；无损大剂量涨最多但 token 也最高 | 表 6 |
| 弱模型 +11.3 TGC（全量）/ +15.5（筛选） | 结论段对 gpt-oss-120b 的另一处口径（与摘要 51.2/55.4 对应） | Conclusion |

**部署后重采样的 CUGA benchmark**：修掉写路径 bug 后用 GPT-4.1 / GLM-5.3-Flash 重采（即上表 4/6）。watsonx Orchestrate 一个定性追踪：员工 E-1042 的 HEIC 收据任务在学到 guideline 前重复调用 `submit_expense_claim` 两次（13 步 / 18.53s）；迁移到 E-2048 的 TIFF 收据任务后，先用 `convert_expense_attachment_to_pdf` 再提交一次（10 步 / 11.35s），观测延迟降约 39%（输入不同，仅为描述性、非受控估计）。

**七条 Insight（简）**：① 剂量是模型属性，别假设单调；② 别压缩成整洁 checklist，价值在一次性情境 lesson（长尾）；③ 筛选依赖 provenance，而 provenance 在合并时**两次静默丢失**；④ support 衡量「复现次数」不是「正确性」——一条高 support guideline 反效果；⑤ 先测噪声地板再信小 delta；⑥ 固定 scaffold 上比、报 delta、始终报 token；⑦ 静默失败比建模问题更贵——被吞的 HTTP error 让所有任务失败却产出合理日志、idle 掉连接、write hook never fired。

## 可抄要点
1. **把「记忆剂量」当一等超参逐模型标定**：强模型全量、弱模型筛选；上线前画「guideline 数 → 任务完成」曲线，别默认越多越好。
2. **无损合并 + 交付时筛选**，别默认压缩：把 support 计数与证据极性作为强制不变量（每个下游排序字段都必须是上游的 tested invariant）。
3. **provenance 必须能在合并后存活，否则筛选无从谈起**——把「合并前后 support 之和守恒」写成断言。
4. 无人值守跑记忆前加**正确性或时效性信号**：support 高 ≠ 对，一条被反复推导的 guideline 照样错。
5. **任何小 delta 前先重复跑测噪声地板**；跨记忆系统比较必须固定 scaffold、报 delta、报 token。
6. 对静默失败**断言调用次数与存储增长、fail loudly**（他们的 HTTP error 被吞导致全任务失败但日志看着正常）。
7. 抽取阶段的 lesson 极性取自 evaluator 真实结果，绝不用 LLM 自报——避免自我强化的错误记忆。

## 局限
- 主仪器是 AppWorld 单一 benchmark + 一个内部 CUGA；τ-bench retail 只 40 任务；watsonx 的 39% 延迟下降是单个定性案例、作者自己标注非受控。
- 摘要中 +9.5/+16.1 与结论段 +11.3/+15.5 对 gpt-oss-120b 是不同模型/口径，引用时务必标明是哪个模型与哪套指标，别混。
- 「合适剂量是模型属性」基于 3–4 个模型，未给剂量-能力关系的函数形式或预测方法。
- 高 support guideline 反效果、provenance 丢失等只有案例描述，未量化其频率与平均损害。
