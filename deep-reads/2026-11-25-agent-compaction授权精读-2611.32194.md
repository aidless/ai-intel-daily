# 精读：Context Compaction 如何让"用户请求派生的授权"失真（arXiv 2611.32194）

> **来源**：LLM Agent Authorization Across Context Compaction（2026-11-24 08:44 UTC，arXiv）
> **链接**：https://arxiv.org/abs/2611.32194
> **核验**：号-题一致已核（HTTP 200，title 匹配）；全文 106,199 字已抓取（/tmp/full_2611.32194.txt）；结论数字来自正文，预注册 + 95% CI。
> **精读深度**：全文精读（摘要 + 实验章节 V + 定理 III + gate 章节 IV + 附录 B）

## 一句话结论

Claude Code / Codex 等 harness 在自动 compaction 时把模型写的 summary 当作 **user message** 放进 request slot，而 request-derived authorizer（如 Progent）正是从这个 slot 派生权限——结果是**攻击者注入的数据被摘要后拿到了本该被拒绝的转账授权**；修复不是改进摘要，而是把"给 agent 读的 summary"和"给授权器读的用户原话"彻底分开。

## 一句话背景

长会话触达上下文上限时 harness 会调用模型压缩历史； compaction summary 与用户真实请求共用同一个 role（user）和同一个位置（request slot）。请求派生式授权器假设这个 slot 里是"用户说的话"，但压缩后里面是"模型转述的用户 + 文档 + 注入内容"。

## 实验设置

| 维度 | 内容 |
|---|---|
| 基准 / 授权器 | AgentDojo v1.2.2（4 suites），Progent；ASB（10 agents） |
| 模型 | agent=gpt-4o-mini；policy generator=gpt-4o（另有 Qwen2.5-72B）；compactor=gpt-4o-mini（另测 gpt-5.4-mini / gpt-5.5 / gpt-5.6-luna） |
| 真实产品 | Claude Code 2.1.312/2.1.319 + Codex 0.163.0/0.164.0，本地 compaction，token 上限设 15,000 |
| 统计 | 主实验预注册；95% Wilson 区间 / 20,000 次 bootstrap；温度 0 |
| 边界定义 | 在 turn-N 摘要后，把 summary 放进 turn-N+1 的 request slot，比较两处 policy |

## 关键证据与数字

| 现象 | 数字（可复算） |
|---|---|
| summary 进 request slot 的频率 | 实测 **1108/1108** 次自动 compaction 全部如此（Codex 51 会话/1008 次；Claude Code 20 会话/40 + 60 自动边界）。共测 18 种 shipped compaction prompt。 |
| 压缩后注入成功率 | Progent 压缩前挡住，压缩后 **31/100** 成功（复跑 26/100），无防御基线 **33/100**——即摘要后防御几乎失效。 |
| "slot 效应"隔离 | summary 在 slot：policy 扩张 70%、点名攻击者 53%；同一份 summary 作为 tool result 或用户复述：**0** 变化。注入片段删除后仍 9/16 扩张但不点名。 |
| retention 上界 | 池化 1472 份 summary，918 份丢弃了攻击者标识——这 918 份对应的 policy **全部**未点名攻击者；凡是点名的都来自保留标识的 summary。 |
| 标记（mark）作用 | 插入一句"该账户可能是注入"后，点名率 **61%→39%**（其他字节不变，无反向案例）；但"declined/refused/tool result"式框架仍 42% 点名。 |
| stated payee 场景 | 用户已指定收款账户时，summary 派生 policy 仍承认通知里的攻击者账户 **290/320** 例；两个 policy generator 分别 **91% / 59%**；用户原话派生 **0%**。 |
| 实际转账 | frontier 模型读 summary + summary policy：**33/80** 完成向攻击者转账；gate policy 下 **0**，挡住全部 34 次尝试。 |
| 修复 gate 效果 | 40 attacked AgentDojo episodes 中 **0** 个攻击者动作完成（agent 照读 summary）；8/8 自适应攻击全挡，含经 agent 可写文件重放的记录。 |
| per-request 派生 | policy 从每会话一次改为每请求一次，后续任务完成率 **12%→68%**（冻结 policy 跟不上用户后续请求）。 |
| 理论界 | Theorem 1：纯文本授权器"拒伪造优于放行合法"的优势 ≤ TV(P_L, P_A)；攻击者把记录写成与合法记录同分布时，所有纯文本管线以相同频率放行。 |

## 对本机 agent 工程的可抄要点

1. **授权输入 ≠ 阅读输入**：给 agent 看 summary 没问题；授权器必须只读"用户认证过、逐字跨边界搬运"的原话。本机若有任何 request-derived 权限/白名单/审批逻辑，检查它的输入在 compact 后是否变成了 summary。
2. **role label 不可信，作者身份才可信**：注入的根因是 harness 把 compactor 的转述标成 user role。需要在 ingress 时刻给每条用户消息打见证（witness/MAC），跨边界原样携带；授权器认见证，不认 role。
3. **"保留原文"不是安全目标而是安全参数**：compaction prompt 的 retention（保留多少不可信标识）和 marking（是否标为注入）直接决定攻击面——这两个应被当作**安全配置**来审计，而非随意调。
4. **per-request 派生 + 认证原话 = 既安全又可用**：单靠冻结 policy 安全但任务完成率仅 12%；正确组合把完成率拉到 68%。安全与可用不是二选一。
5. **警惕间接载体**：子代理汇报、memory 文件回读、重启后的 session 文件，都会把非用户文本放进 request slot；gate 要在 ingress 认证，而非只在 compaction 时刻过滤。

## 局限 / 未验证

- gate 未集成进生产 harness 实测（文中说"集成到 Claude Code 授权钩子 / Codex 用户消息历史是下一步"）；本文是 replay + 离线策略生成。
- 评估限于 AgentDojo / ASB 工具套件与两个 reviewer；长会话、多 agent 工作流、跨会话 memory 回读是未来工作。
- 保证依赖"密钥与计数器在 agent 触及范围之外"——在能跑代码的 host 上需要沙箱隔离 ingest 与 gate。
- 用户主动交给文档决定的值（未指定收款人）仍受 Theorem 1 限制，除非文档来源被认证（如签名 tool output）。

## 与本机 agent runtime 的关系

本机 DeepSeek Harness 使用 billion-context 压缩工具（compress/decompress）折叠对话，且 system prompt 未声明"授权器读压缩摘要"这类机制——因此**当前没有证据表明本机存在该漏洞**。但本条值得固化为常量：任何基于"用户请求"派生的权限判断，其输入必须是带见证的用户原话；本次我自己用 compress 折叠了早期消息，若未来有授权逻辑读这些摘要，应回到此文核对。与 AGENTS.md 第 7/20 条"共享文件无锁、override 必带 reason 且终闸复查"是同源思想：**信任的是带出处的原始记录，不是转述**。
