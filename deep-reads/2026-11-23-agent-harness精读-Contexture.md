# Contexture：把上下文驱逐下沉到 serving runtime

> 来源：arXiv:2611.26980v1（cs.DC / cs.AI / cs.MA），Colin Hong 等，**2026-11-20T01:55:52 UTC** 提交
> 链接：https://arxiv.org/abs/2611.26980 ｜ 全文：https://arxiv.org/html/2611.26980v1
> 精读日期：2026-11-23（abs 页核验 id/题/提交时间；HTML 全文实读，但抓取被截断在 241,840 / 350,176 字节）
> 梯队：第一梯队——直接改变 agent serving 的架构边界与容量规划口径

**一句话结论**：_context reduction 不该只发生在 harness 的 prompt 里_——Contexture 把「工具操作的语义取代关系」与「全局 KV 池压力/前缀驻留状态」结合，在 serving runtime 中把 harness 完整历史与模型执行上下文分离；末轮历史 **64%** 的 token 被判为可移除，8 组配置下 SLO 内吞吐比最强基线高 **20–73%**、每会话 GPU 能耗最多降 **11%**，在线实验平均准确率 **+1.4pp**（最差 −3.7pp），而 observation masking 掉 **3–28pp**。

---

## 一句话背景

长程 agent（Hermes / OpenClaw / Codex）反复重发越来越长的执行历史，把共享 HBM 里的 KV cache 吃满；现有上下文压缩缺全局缓存视图，现有 KV 管理缺工具执行语义。作者两者合一，在 vLLM 请求路径里做「harness- 与 model-agnostic」的运行时驱逐，不改 harness 逻辑、不改模型、不训练、不加模型调用。

## 关键证据与数字

### 实验设置（§6.1，全文实读）

| 维度 | 设置 |
|---|---|
| 基准 | Terminal-Bench 2.1（TB2.1）+ SWE-Atlas-QnA；任务 p90 上下文 **100K–228K tokens** |
| Harness | Hermes v2026.10.11、OpenClaw v2026.7.1（均不修改） |
| 模型 / GPU | dense Qwen3.8-27B @ H200；MoE Qwen3.6-35B-A3B @ H100；均 FP8 + vLLM 0.26；KV 池 = **6–7 个满 262K-token 上下文** |
| 配置数 | 2 模型 × 2 harness × 2 benchmark = **8** |
| 默认参数 | KV 压力阈值 **80%**、re-prefill 上限 **6**、grace window **2 轮** |
| 基线 | 不驱逐；harness 默认压缩（Hermes 到输入容量 75%/172K 触发，OpenClaw 仅溢出触发；平均只覆盖 16% / 7% 会话）；tuned 压缩；observation masking（仅保留最近 10 个工具输出）；AgentDiet（反射调用）；Continuum（工具 <2s 时保留 KV 2s）；LMCache |

### 机制（§5，全文实读）

- `Session Tracker` 异步追踪 token 到其来源工具操作：后续操作取代先前输出及其轮次 → 标记 removal candidates；只有首请求或历史变过的请求才等待追踪，**不在关键路径上**。
- `Policy Actuator` 结合共享 KV 池占用与候选的 cached-prefix residency 决定 commit 还是 defer：无压力时持有（保住缓存计算），有压力时在 re-prefill 上限内提交。
- `Context Filter` 只删已 commit 的 span 后再进调度；harness 侧保留完整历史。**零额外模型调用、零训练**。

### 结果（摘要 + §6.2.1 全文，其余为摘要级）

| 指标 | 数值与口径 |
|---|---|
| 可移除比例 | 末轮历史 token **64%** 为 removal candidates【摘要】 |
| 轻载尾延迟 | p90 slowdown 保持在无驱逐的 **10%** 内；对比压缩 **1.4–2.5×**、AgentDiet **≥2×**、masking 最高 **1.24×**（§6.2.1） |
| SLO 内吞吐 | 在 10× p90 slowdown 限处，8/8 配置比最强基线（不含 masking）多完成 **20–73%** 会话；masking 可达的配置里比其高 **7–63%**（5/8）（§6.2.1 + 摘要） |
| masking 的反例 | 剩 3 个 Qwen MoE 配置里 masking 吞吐高 **6–25%**，但任务准确率低 **9–28pp**（§6.2.1） |
| 能耗 | 每完成会话 GPU 能耗最多降 **11%**【摘要，图未逐点核对】 |
| LMCache | H100 上 SLO 内吞吐再高 **23%**【摘要】 |
| 在线 agent | 相对无驱逐空载：平均准确率 **+1.4pp**，最差 **−3.7pp**；同条件 masking **−3 至 −28pp**【摘要】 |
| 反直觉 | AgentDiet 的反射调用让空载会话时长变为 1.5×（Qwen）/中位 1.7–6×（MoE），在 3 个 Qwen 负载上吞吐比无驱逐低 21–28%；Continuum 与无驱逐相差 ≤6%（§6.2.1） |

## 可抄要点（工程落地）

1. **分层**：harness 保留完整对话历史（审计/回放），serving runtime 只裁剪模型真正执行的 prompt；两者不必是同一份字节。
2. **驱逐要同时看语义和缓存状态**：「这条工具输出已被后续操作取代」只给候选，是否真删还要看 KV 池压力与前缀是否驻留——否则白白牺牲已缓存计算，re-prefill 干扰并发 decode。
3. **别只用上下文长度触发压缩**：默认压缩只覆盖 7–16% 会话，触发太晚；KV 压力是更直接的容量信号。
4. **observation masking 不是免费的**：吞吐可能赢，但准确率掉 9–28pp；把它当默认策略前必须跑任务级回归。
5. **容量规划口径**：共享 KV 容量（池相当于 6–7 个满上下文）先于 HBM 总量成为 agent 吞吐约束；能耗预算可按「每完成会话 kJ」而非「每 token」计。

## 局限 / 未验证

- 核心数字为作者自报，未独立复现；abs 页未给出公开代码链接（已在本机 abs HTML 中检索 `github.com`，无结果）。
- HTML 全文抓取在 241,840 / 350,176 字节处超时截断；能耗、在线实验、LMCache 对比如精度来自摘要，图表未逐点核对。
- 模型（Qwen3.8-27B / Qwen3.6-35B-A3B）、harness 版本、benchmark 均为论文设定，与本机 DSH 栈不同；迁移收益未验证。
- 压力阈值 80% / re-prefill 上限 6 / grace 2 轮只做了该论文里的敏感性实验，其他负载未验证。
