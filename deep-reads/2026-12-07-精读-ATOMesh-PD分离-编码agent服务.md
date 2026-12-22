---
title: "精读：ATOMesh 的 P/D 分离——为什么 coding agent 的服务瓶颈不在算力而在 KV 池"
source_arxiv: ""
source_url: "https://rocm.blogs.amd.com/software-tools-optimization/atomesh-pd-serving/README.html"
published: 2026-12-04
read_date: 2026-12-07
verification: "一手：AMD ROCm 官方工程博客全文已读（web_fetch 2026-12-07）。数字均可在原文复算；AgentX 会话样本来自 SemiAnalysis InferenceX 开源 harness。"
---

# 精读：ATOMesh 的 P/D 分离——为什么 coding agent 的服务瓶颈不在算力而在 KV 池

## 来源

AMD ROCm 工程博客，2026-12-04。作者团队在 ROCm/ATOM 服务栈上跑 SemiAnalysis InferenceX 的 AgentX 工作负载，回答一个具体问题：**同一个推理引擎同时做 prefill 和 decode，为什么在真实 coding agent 流量下会崩。**

## 链接

- 原文：https://rocm.blogs.amd.com/software-tools-optimization/atomesh-pd-serving/README.html
- AgentX benchmark（开源会话回放）：https://github.com/SemiAnalysisAI/agentx-harness
- 服务栈：https://github.com/ROCm/ATOM

## 一句话结论

**coding agent 的请求形状（中位 142K 输入 token、只输出 444 token、大量 KV 被缓存后要跨会话保活）会让"prefill 打断 decode"和"KV 池被逐出"同时发生；把 prefill 与 decode 拆成两个引擎、KV 走 host DRAM 池并做批量转移，是比单纯加 GPU 更有效的做法。**

## 关键证据与数字

**负载形状（AgentX 回放 393 个真实 Claude Code 会话 / 98,827 次模型调用）**
- 中位请求输入 **142K token**；完美前缀缓存命中后只剩约 **1.7K token** 需要重新 prefill。
- 中位输出 **444 token**（输出/输入比 ≈ 1:320）。
- 典型 agent 会话是"长历史 + 短增量"，且历史在轮次间保持不动——这正是前缀缓存的理想形状，但也意味着 KV 块必须**跨请求保活**。

**同引擎三个结构性问题**
1. Prefill 打断 decode：长输入 prefill 的每一步都会挤占 decode 的 KV 带宽和 batch 槽位。
2. 没有单一并行度可以两用：prefill 吃算力、decode 吃 KV 容量与带宽，TP/PP/DCP 的最优点不同。
3. 暂停会话的历史 KV 被逐出：agent 工作流里请求之间有思考/等待间隙，KV 池一旦按 LRU 驱逐，下一轮就要重算 142K。

**ATOMesh 的解法**
- **拆引擎**：prefill 引擎与 decode 引擎分开调度。
- **Prefill 用 CPP**（chunked pipeline parallelism，TP1×PP4）：把长输入切成 chunk 走流水线，避免单卡冒烟。
- **Decode 低载用 TP、超载转 DCP**（decode context parallelism）：MoE 层仍走 TP，其余层按上下文并行切分。
- **KV 溢写到 host DRAM**：用 Mooncake Store 做池，prefill 算完的 KV 不在 HBM 里等 decode。
- **批量转移**：每 token 每层 KV 是 576 字节的小写，合并成 **12 次大写**（对比 8K token × 20 层 = **163,840 次小写**）。
- **Chunked transfer**（分块注入，让 decode 引擎边收边算）：低中载收益明显，峰值时保守。

**结果数字**
| 场景 | 配置 | 指标 |
|---|---|---|
| 吞吐峰值 | 1P1D，c96 | **42.1K total tokens/s/GPU**（p90 KV 池 99% 占用） |
| 交互体验 | 1P3D，c24 | **150 tokens/s/user p90** |
| 单节点 | TP8，c1 | 284 tokens/s/user（无队列时） |
| 1P2D vs 1P1D | c56 | 每用户快 **41%**、每 GPU token 少 **21%** |
| 1P1D 塌陷 | c112 | 39.1K tokens/s，中位 TTFT **2.9s→12.3s**（前缀命中率仍 94–97%，原因是 decode KV 池满） |
| Prefill: TP4 vs CPP | c256 | TP4 中位 TTFT **37.9s**、封顶 29K tok/s；CPP 达 **46.0K tok/s**、中位 TTFT **1.6s**、持 **3.68× KV 块** |
| Decode: TP8 vs TP8×DCP8 | — | TP8 持 53×32K 请求；TP8×DCP8 持 **413** 个，第二遍吞吐 **2.74×** |
| Chunked transfer | c48 | TTFT **−33.2%**，p90 交互 **+19.8%**；c64 有 **0.59%** 请求 KV 交接超时失败，暂 opt-in |

**四条可迁移经验（原文归纳）**
1. Prefill 的优化目标是"省算"而不是"算快"——前缀缓存把 142K 压到 1.7K 后，瓶颈从 FLOPs 转到调度。
2. Decode 的 KV 池要大且均匀，否则峰值时 p99 会突然恶化。
3. 先定 decode 的 KV 需求，再反推 prefill 的并行度；反过来一定错配。
4. P:D 比例必须在并行度策略确定之后再调，否则一个参数掩盖另一个。

## 可抄要点

- **判断你的 agent 服务是否需要 P/D 分离**：先量两个数——(a) 中位输入/输出 token 比（AgentX 是 320:1），(b) 前缀缓存命中率。比 >50:1 且命中率 >90% 时，同引擎一定先撞 KV 池墙。
- **KV 池当一等公民**：把 KV 当"跨请求资产"而不是"请求内临时 buffer"，用 host DRAM 池 + 批量转移替代逐层小写。
- **Chunked transfer 先别开**：低中载有收益，峰值无余量；先跑 c64 级别的压力看超时率，>0.1% 就 opt-in 而不是默认开。
- **TTFT 塌陷的排查顺序**：先看前缀命中率（这里 94–97% 排除了重算），再看 decode KV 池占用（99% ⇒ 是逐出/排队不是计算）。
- **对自建 harness 的启示**：如果你的 agent loop 在轮次间有思考/工具等待，KV 保活时间可能远长于推理引擎默认 TTL；会话历史被逐出后重算 142K 是纯浪费。

## 局限

- 全部数字来自 AMD 自家服务栈 + 单一模型（GLM-5.2/5.3）；换模型/换硬件（尤其非 AMD）结论要重测。
- CPP/DCP 的收益依赖该模型的 attention 结构（DSA 每 query 最多 2048 token 的稀疏注意力），dense attention 模型上 CPP 收益可能不同。
- AgentX 是 393 个会话的回放，不是生产全量流量；真实分布的尾部（超长会话、并发尖峰）可能更糟。
- 原文未给绝对成本（$/1M token），只有相对吞吐；跨厂商性价比不可直接换算。
