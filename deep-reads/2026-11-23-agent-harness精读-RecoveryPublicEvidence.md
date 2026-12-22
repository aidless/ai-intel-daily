# 恢复机制"存在 ≠ 生效"：50 个 agent harness/runtime 的公开证据审计

> 来源：arXiv:2611.27090v1（cs.SE / cs.AI / cs.MA），Kaviru Hapuarachchi，**2026-11-20T04:05:35 UTC** 提交
> 链接：https://arxiv.org/abs/2611.27090 ｜ 全文：https://arxiv.org/html/2611.27090v1
> 精读日期：2026-11-23（abs 页核验 id/题/时间；HTML 全文实读 §II–§V）
> 梯队：第一梯队——用公开事件记录校正 agent 可靠性的核心假设，直接影响 checkpoint/rollback 的测试预算分配

**一句话结论**：作者预先冻结协议、双盲编码并复核 50 个系统后发现：恢复机制几乎"人人都有、人人用过"（11/12 runtime、25/26 harness 至少一份真实使用报告），但 **128 份真实使用报告里只有 19 份完全恢复、54 份部分恢复、45 份失败、10 份不明**；checkpoint/resume 在 27 份里只成功 1 次、rollback 在 15 份里只成功 1 次，而 traced log 是最有效的（25 份中 7 份恢复、0 份彻底失败）——**外部副作用的补偿保证，没有任何 harness 提供**。

---

## 一句话背景

coding agent 删错文件、长任务崩溃时，用户依赖 resume / undo / approval / log；研究 runtime 则承诺 saga 补偿、事务回滚。本文问的是：公开证据里这些机制到底有没有真的把一次运行救回来？

## 关键证据与数字

### 抽样与编码（§II，全文实读）

- 三层样本：**12 个持久化 agent runtime（S1）+ 26 个 coding-agent harness（S2）+ 12 个 research runtime（S3）= 50 个系统**；8 类恢复机制 M1–M8（checkpoint/resume、retry/timeout、rollback/undo、compensation、validation gate、human approval、sandbox、trace logs）。
- 证据等级：E1（benchmark）→ E4（sustained use）→ E5；机制等级 L1（找到文档）→ L4（真实运行中使用）。协议**在数据收集前冻结**；两轮盲编码 + 按 codebook 裁决 + 对存档快照再验证；作者复核全部最终标签。
- 证据等级分布（表 I）：S1/S2 有 **27 个系统达 E3+**，其中仅 **7 个达 E4**（Hermes Agent、n8n、OpenClaw、OpenHands、GitHub Copilot coding agent、OpenCode、Pi），**无一个达 E5**；S3 中 **11/12 仅 E1**（只在 benchmark 上评估，找不到任何运行报告）。严格口径（要求运营者/独立来源）下 E3+ 从 27 掉到 20，但 7 个 E4 全部保留。

### 真实使用结果（§III-B，全文实读）

| 机制 | 真实使用(L4)报告数（38 个 S1/S2 系统） | 完全恢复 / 部分 / 失败（128 份报告） |
|---|---|---|
| M1 checkpoint/resume | **27** | 27 份中 **1 完全恢复**、13 部分、13 失败（典型：删掉陈旧锁才能续、续了但配置丢了） |
| M8 trace logs | **25** | 25 份中 **7 完全恢复、0 彻底失败**（持久 transcript/事件日志让人工能诊断修复） |
| M6 human approval | **22** | 7 恢复 / 9 失败（既有拦住失控循环的，也有被绕过或 "allow always" 授权了破坏性操作） |
| M2 retry/timeout | **20** | 见总体分布 |
| M3 rollback/undo | **15** | 15 份中 **1 完全恢复**；失败案例还丢过用户工作（Aider、Kilo Code） |
| M7 sandbox | **12** | 见总体分布 |
| M5 validation gate | **7** | 见总体分布 |
| M4 compensation | **0** | 38 个实践系统中只有 2 个达到 ≥L1，且**无一个在真实运行中使用** |

- 总体：**128 份 L4 报告 = 19 完全恢复 + 54 部分 + 45 失败 + 10 不明**；98/128 的 L4 标签只来自 GitHub issue（报告偏差：issue 通常在出事时才写）。作者明确警告**这不是失败率**，而是"公开记录里被行使的恢复几乎都是事故记录"。
- 研究 vs 实践错位（表 II）：12 个 S3 系统共记录 **56 条恢复保证，其中 12 条有形式化定义或证明，但没有一条有高于 L3 的证据**；S3 把评估集中在 rollback / validation / compensation，而实践侧几乎都实现了 sandbox 与 approval（各 37/38）却极少有测量数据（L3 在 S1/S2 几乎为空）。
- 最大缺口：**补偿外部副作用**——3 个 research runtime 在 benchmark 上评估（L3）、6 个至少有文档，而 38 个 harness/runtime 中仅 2 个有 M4 文档，真实使用 **0 例**。

### 作者建议（§IV，全文实读）

- 研究者：影响力路径是"进入现有 harness + 留下运营者报告"，而非再刷一个 benchmark。
- harness 建设者：resume 与 rollback 是用户最依赖、也最常被报告失败的机制，**应获得 validation gate / sandbox 同等的测试强度**。
- 评测者：公开 issue tracker 的事故记录可用作现场证据源，但有偏。

## 可抄要点（工程落地）

1. **把"有 checkpoint"从可靠性清单里降级**：验收标准不是"实现了 resume"，而是"在带陈旧锁/配置漂移/部分写入的场景下能恢复到状态一致"——本文的数字说明这正是失败集中区。
2. **优先投入 trace log**：它是 8 类机制里公开记录最好的（7/25 完全恢复、0 彻底失败）；把 transcript/event log 做成可诊断、可回放的一等产物。
3. **approval 要防"allow always"**：中断失控循环的同一个机制也会授权破坏性操作；对高风险操作禁止全局放行。
4. **外部副作用必须自己记账**：业界 0 例补偿保证——发邮件/推 PR/写数据库这类不可逆副作用，harness 层不要宣称能自动回滚，要在应用层设计幂等与对账。
5. **引用本文数字时带上口径**："128 份公开报告"是事故偏倚的公开记录，不是统计抽样出的失败率；用来做优先级排序，不用来估概率。

## 局限 / 未验证

- 报告偏差：GitHub issues 过度代表失败，成功恢复可能不被写下来；作者明确禁止把 45/128 当失败率。
- 两轮编码与裁决由 LLM agent 完成，κ 是**模型—模型**一致性而非人类评分者间一致性；Pass B 证据搜得更浅（中位 24 vs 34 条 evidence）；作者事后逐条复核，但没有独立人类第二编码者。
- 严格口径下 6/7 的 E4 只靠**单一运营者**的自述，这是 RQ1 最弱环节。
- 搜索有边界，"未标注"仅代表"公开渠道没找到"；2 个 S3 系统只能按摘要编码，2 个无发布代码。
- 作者自陈是其中一个 S3 runtime（RAC）的共同作者（只用公开源编码、排除了私有仓库）；harness 每周都在变，标签绑定在截止日期的存档快照上。
