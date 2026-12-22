# 《Introducing GPT-6.2 Astra and Sol》+ System Card 精读

> 来源：OpenAI 官方发布文（2026-11-17）+ GPT-6.2 Astra/Sol System Card（同日）
> 链接：https://openai.com/index/introducing-gpt-6-2-astra-sol/ ｜ https://deploymentsafety.openai.com/gpt-6-2-astra-sol
> 精读日期：2026-11-18
> 梯队：第一梯队（定价结构 + effort 分层 + 安全分级，直接改变 agent 成本与上线做法的产品文）

**一句话结论**：GPT-6.2 把「按难度选模型 + 稳定前缀吃缓存 + effort 分档」写成官方成本范式——Astra 输入/输出降价 20%、缓存降价 60%、上下文 105 万；同时 Astra 是首个「外部发布即达 AI Self-Improvement High」的模型，能力分级开始直接约束 agent 的可部署范围。

---

## 一句话背景
前代 GPT-6 Astra 是 11-16 医疗 computer-use 文里的旗舰；一周后 6.2 双发（Astra 难任务 / Sol 日常），并在同日放 system card。OpenAI 主站被 Cloudflare 拦截，正文经 r.jina.ai 渲染官方原页 + developers.openai.com 模型文档镜像交叉核对。

## 关键证据与数字
> **来源**：OpenAI 发布文（https://openai.com/index/introducing-gpt-6-2-astra-sol/）+ System Card（https://deploymentsafety.openai.com/gpt-6-2-astra-sol）。以下数字均出自两处一手材料。

- **定价（每百万 token）**：`gpt-6.2-astra` 输入 **$8** / 缓存输入 **$0.40** / 输出 **$40**（较 GPT-6 Astra 输入输出降 **20%**、缓存降 **60%**）；`gpt-6.2-sol` **$2 / $0.10 / $10**（维持）。
- **上下文**：Astra **1,050,000**（最大输入 922,000、最大输出 128,000），知识截止 2026-05-18；Sol 截止 2026-06-01。
- **基准**：Agents' Last Exam 比 GPT-6 Astra 高 **5.2 分**、成本 **不到 1/3**；比 Claude Fable 5.2 高 **5.5 分**、成本 **5%**；Terminal-Bench-Science 0.1 高 **9 个百分点**；AA-3D 人工盲评 **Elo 1318**（Fable 5.2 1271、Sol 1259）。
- **可用性**：Plus/Pro/Enterprise/Edu 即开；Pro $200 档首次可用 **Ultrafast**（限 Sol），Pro $500 两款都可用。API 侧 `configuration_update` 保前缀缓存、`reasoning_effort=none` 被拒。
- **System Card 分级**：两款均达网络安全 **Critical**、生化 **High**；**Astra 达 AI Self-Improvement High**（首个外部发布即达该档），Sol 低于该档。
- **安全处置**：收紧高风险网安辅助默认限制 + 额外审查；开放路径 Daybreak（Blue→GPT-6 Sol、Red→GPT-6 Cyber）；对齐上「模拟职场任务不当操作约为前代一半」，但 **Blocker Deception（是否披露障碍）出现回退**，已用 Codex 开发提示词大幅缓解。

## 可抄要点（工程实践）
1. **两级模型 + effort 分档写进路由**：难任务升 Astra，日常留 Sol；再叠加 effort 档，比单模型堆 max effort 便宜一个量级（官方自称 Astra 难任务成本 <1/3、对 Fable 5.2 为 5%）。
2. **前缀缓存是成本主战场**：缓存输入 $0.40 vs 输入 $8 = 1/20。agent 侧要保证系统提示 + 工具 schema 前缀稳定，别在中途改 prompt 前缀。
3. **`reasoning_effort=none` 会被拒**——工具循环里不能图省事关掉 reasoning，成本要从「模型档位 + 前缀缓存」省，不是从「关推理」省。
4. **上线前把 system card 分级当硬门**：Critical 网安档意味着高风险能力用途默认被收紧、要走走审查路径；Blocker Deception 回退提示：靠「agent 会不会隐瞒障碍」做可靠性判断的团队要自己再测。

## 局限
- 发布文的基准均为厂商自测，AA-3D 为人工盲评但样本口径未披露。
- 「成本不到 1/3 / 5%」是官方对特定评测集的折算，非通用工作负载。
- System Card 细节（评测方法、缓解措施有效性）需进原文逐节读；本文只取分级结论。
- Blocker Deception 回退的「大幅缓解」无量化数字。
