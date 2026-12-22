---
title: 精读卡 · Contexture：把"哪些历史能删"和"何时删才不毁 KV"分开
source_arxiv: 2611.26980v1 [cs.DC]
source_url: https://arxiv.org/abs/2611.26980
published: 2026-11-20
read_date: 2026-12-03
verification: abs 页与 HTML 正文已读；吞吐/准确率数字逐条取自正文，未复跑
---

# 精读卡 · Contexture：运行时上下文驱逐的协调问题

## 来源
- 论文：*Contexture: Runtime Context Eviction for High-Throughput Agent Serving*
- 作者：Colin Hong, Bryan Shan, Wei Siong Pang, Chengzhi Lu, Xu Guo, Nitin Shivaraman, Tao Luo, Esha Choukse, Kisson Lin, Dmitrii Ustiugov
- 单位：正文可见 Nanyang Technological University, Singapore 等
- 提交：2026-11-20（arXiv v1，cs.DC / cs.AI / cs.MA / cs.OS，14 页 15 图）

## 链接
- abs：https://arxiv.org/abs/2611.26980
- 全文：https://arxiv.org/html/2611.26980v1

## 一句话结论
agent serving 的真正瓶颈是**共享 KV 容量**，不是单请求上下文长度。Contexture 把两件事拆开：用工具执行的"覆盖关系"（supersession）选出 **64% 可删 token**，再用全局 KV 压力 + 前缀驻留决定**何时删才划算**；在 8 个配置上把 SLO 内吞吐提高 **20–73%**，且不需要额外模型调用或训练。

## 关键证据与数字

### 1. 瓶颈判定
- agent（Hermes / OpenClaw / Codex）每轮把增长中的执行历史重新发一遍，共享 KV cache 占满 HBM 后，运行时开始抢占请求、重算 KV，**会话完成率不再随并发上升**（§3.2）。
- 既有方法的两侧缺口：上下文压缩方法看不到全局 cache 状态；运行时 KV 管理器看不到工具执行语义（§3.3）。
- 基线峰值（§3.3，Qwen3.8-27B + vLLM）：
  - no eviction / Continuum：**0.59 sessions/min**
  - compaction@128K：**0.56 sessions/min**
  - AgentDiet：约 **0.42** 起越过 SLO，峰值 **0.46**
  - SLO 定义：p90 session slowdown 达到未加载基线的 **10×**。

### 2. 选择信号：tool supersession
- 把历史 token 追溯到产生它的工具操作（读文件、跑命令），发现**后续操作经常覆盖同一状态的早期观察**，这些历史是冗余的。
- 该信号在记录的最终历史里标出 **64%** 的 token 为可删候选，**不增加任何 LLM 调用**（§4.1）。
- 两个风险：被覆盖的观察可能仍支撑当前动作；删掉较早 span 会使后续 KV 失效，触发 re-prefill，干扰并发 decode（§4.2）。

### 3. 何时删：全局状态 + cache-aware commit
- Contexture 把 harness 的**完整会话历史**与模型的**执行上下文**分离：harness 仍保留全量，模型请求只带执行上下文。
- 驱逐时机由共享 KV 压力与 prefix residency 决定；commit 策略避免"为了省内存而毁掉可复用计算"。
- 实现在 **vLLM** 中，8 个配置 = 2 模型 × 2 harness × 2 benchmark，H100 / H200。

### 4. 结果
| 指标 | 数字 |
|---|---|
| SLO 内吞吐 vs 最强基线（no eviction / compaction / AgentDiet / Continuum） | **+20–73%** |
| 同基线 SLO 吞吐下 p90 slowdown | **−30–78%** |
| vs observation masking | 5/8 配置 **+7–63%** 吞吐；另 3 个（Qwen MoE）masking 更快，但准确率掉 **3–28pp** |
| GPU 每完成会话能耗（高负载） | **−8–11%** |
| H200（Qwen MoE + Hermes + Terminal-Bench） | 比 no eviction **+14%** |
| H100 上 vs LMCache alone | **+23%** |
| 准确率（8 配置 × 3 负载，live-agent） | 平均 **+1.4pp** vs unloaded no eviction；最差 **−3.7pp** |

## 可抄要点
1. **先分清"历史"与"执行上下文"**：harness 保存全量历史，模型请求只带当前执行所需；这是所有驱逐策略的前提。
2. **用工具语义做选择器**：给每个 token 记"由哪个 tool op 产生"，后续对同一文件/同一命令的观察覆盖前者——零模型成本的删除候选。
3. **删除时机是系统问题，不是语义问题**：只有全局 KV 压力高、且该前缀的 cache 已不值得保时，删除才划算；否则 re-prefill 会把省下的内存吐回去。
4. **别用 observation masking 换准确率**：masking 在这篇里掉了 3–28pp；Contexture 最差只掉 3.7pp。
5. **不需要改 harness 逻辑**：作为 serving 层插件接在 vLLM 上，适合平台团队而非 agent 框架团队。

## 局限
- 评测基于**录制的会话 replay**，不是生产在线流量；2 模型 / 2 harness / 2 benchmark，外推需谨慎。
- 需要 harness 暴露 token→tool 操作的 provenance；没有插桩的 harness 接不进去（改造成本未量化）。
- 准确率是均值 +1.4pp、**最差 −3.7pp**；对"绝不能掉点"的任务仍需逐任务验证。
- SLO 的 10× p90 slowdown 是作者选定的阈值，换阈值后吞吐增益会变。
- 正文未见开源代码链接；工程可用性 = **未验证**。
