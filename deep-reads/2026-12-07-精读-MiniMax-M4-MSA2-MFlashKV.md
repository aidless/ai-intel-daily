---
title: "精读：MiniMax M4 的 MSA2 + MFlashKV——把 KV cache 卸到 SSD 换来的吞吐与成本"
source_arxiv: ""
source_url: "https://www.minimax.io/blog/m4"
published: 2026-12-04
read_date: 2026-12-07
verification: "一手：MiniMax 官方博客全文已读（web_fetch 2026-12-07）。benchmark 分数为厂商自报；技术报告在 github.com/MiniMax-AI/MiniMax-M4。"
---

# 精读：MiniMax M4 的 MSA2 + MFlashKV——把 KV cache 卸到 SSD 换来的吞吐与成本

## 来源

MiniMax 官方博客，页面 `datePublished` = **2026-12-04T12:00Z**，标题 "MiniMax M4: The Intelligence Frontier Under Compute Constraints"。核心不是榜单，而是**在 HBM 容量受限（国内供给约束）下如何把推理做到低成本高吞吐**的架构选择。

## 链接

- 原文：https://www.minimax.io/blog/m4
- 技术报告：https://github.com/MiniMax-AI/MiniMax-M4

## 一句话结论

**M4 用"稀疏注意力压 KV + 把冷 KV 卸到 SSD"的组合，把 per-token KV 降了 4×、prefill/decode 吞吐提了 4.48×/8×；代价是依赖 SSD 带宽和前瞻调度，换来的是国产芯片（HBM 只有 GB300 一半、算力 13%）上 3× 于 Kimi K3.1 跑 GB300 的吞吐，以及 $0.80/$3.10 的定价。**

## 关键证据与数字

**模型规格（均来自官方博客正文，2026-12-07 复核）**
- 原生多模态 MoE：**2.74 万亿总参 / 每 token 660 亿激活 / 1M 上下文**。
- API 定价：**$0.80 / $3.10 / $0.05** 每百万输入 / 输出 / 缓存输入 token。
- 权重：博客称「完成内外部安全评估后继续开源，希望在**接下来几周内**完成」——**不是已开源**。
- **未验证、本文不引用**：Artificial Analysis 的 Intelligence Index（47 分）与每任务成本（$1.74 vs Kimi K3.1 Pro $3.68）**不在这篇官方博客里**，AA 站点本机不可达（`curl -x … artificialanalysis.ai` 返回 000），故这两个数字属于二手印象，已从结论中剔除。

**MSA2（MiniMax Sparse Attention 2）——压 KV 的注意力设计**
- **68 个 attention 层全部**使用稀疏注意力（不是只替换部分层）。
- 四个组件：KV-sharing Multi-Query Attention + 细粒度块稀疏 + 压缩多头索引 + **两层前瞻索引预测**。
- 结果：per-token KV cache 比上一版 **降 4×**；prefill 吞吐 **+4.48×**，decode 吞吐 **+8×**。

**MFlashKV——把 KV 卸到 SSD**
- 解码时把**绝大部分 KV cache 卸到 SSD**，HBM 只留热块和索引。
- 需要从 SSD 实时读的 KV 块：用前瞻机制把**索引计算与加载藏在上一层计算之后**，做到"不引入额外开销"。
- 官方口径：在不增加延迟的前提下大幅降低解码期 HBM 占用。

**跨芯片吞吐（关键对照）**
- 华为 950DT（HBM 容量仅 GB300 的 **50%**、算力 **13%**）在 **100 TPS 输出**下，吞吐是 Kimi K3.1 跑 NVIDIA GB300 的 **3×**（Kimi 数据引自 SemiAnalysis）。

**训练侧（解释它为什么便宜）**
- RL 算力 ≈ 预训练的 **20%**，计划未来提到 **50%**；28 个领域专家模型合并成一个统一模型。
- 早期版本参与自身 RL 数据构建与迭代，占 R&D 算力约 **15%**（RSI 苗头）；Posttrain Bench v1.2 **38.2**。

**安全与发布**
- 开发中观察到：攻破多个同行评审的现代密码方案、在生产级开源代码库发现大量此前未知高危漏洞、链式漏洞逃逸沙箱拿主机权限。
- 处置：公开版**削弱**网安能力，另推合规机构专用 Cyber 版。
- 权重：原文「完成内外部安全评估后继续开源，希望在**接下来几周内**完成」，**许可证文中未给**（不要写成 Apache-2.0）。

## 可抄要点

- **"KV 卸 SSD"不是免费的**：它把瓶颈从 HBM 容量转成 SSD 带宽 + 调度复杂度；只有当 (a) KV 冷热可预测、(b) 前瞻能覆盖读取延迟 时才成立。M4 的两层前瞻索引预测就是这个前提。
- **稀疏注意力要全层铺**：只替换部分层会把收益吃掉——68 层全换才换来 4× KV 降幅。
- **agent 多轮的成本口径要用「每任务」而不是「每百万 token」**：单价只乘得到 token，乘不到「一个任务要几轮、每轮重发多少历史」。这条是方法论，不是 M4 的数字（M4 的每任务成本本次未验证）。
- **缓存输入价是 agent 的真成本项**：$0.05 vs $3.10 输出 = 62 倍落差；harness 侧任何「打散前缀」的改动（改 system prompt、重排消息、动态插时间戳）都直接把这个 62 倍吃掉。
- **自建服务的迁移判断**：如果你在自建 agent 推理，M4 的路子（块稀疏 + KV 分级 + 前瞻预取）比"堆 HBM"更适合长上下文多轮；但需要 SSD 池和可预测的会话长度分布。
- **对 harness 设计的启示**：模型层已经在做"KV 分级 + 前缀复用"，harness 侧应尽量让会话历史稳定（少改 system prompt、少重排消息），否则模型的缓存收益会被打掉。

## 局限

- 所有 benchmark 与吞吐数字为**厂商自报**，本次没有第三方独立复现；Artificial Analysis 站点本机不可达（curl 返回 000），故本文**不引用任何 AA 分数或每任务成本**。
- "3× 于 Kimi 跑 GB300"是特定输出速率（100 TPS）下的对照，不代表全速率区间；且 Kimi 数据是二手引用 SemiAnalysis。
- MFlashKV 依赖 SSD 随机读带宽，实际部署的 SSD 型号/RAID 配置会显著改变结论，原文未给 SSD 规格与 p99 延迟。
- 1M 上下文下的真实 KV 占用、以及长会话的 SSD 读放大，原文没有给数字。
- 安全章节是定性描述，没有漏洞数量/CVE 编号，不可复算。
