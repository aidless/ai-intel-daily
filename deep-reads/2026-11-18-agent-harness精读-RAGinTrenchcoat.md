# arXiv 精读 · RAG in a Trenchcoat（2611.22179）

- **来源**：https://arxiv.org/abs/2611.22179 — *RAG in a Trenchcoat: When Minimal Memory Is Enough for Agentic Systems, and When It Isn't*（2026-11-16；HTML 全文 + PDF 附录 N 已读）
- **一句话结论**：极简 RAG（Bridge：BM25+向量双通道+RRF+一次 reader 调用）在三个标准记忆基准上追平复杂记忆系统——说明那些基准主要考「检索到了什么」、区分不了架构；但一旦要求**按记忆行动**，设计立刻分化：原子事实抽取（LangMem）赢明示规则，块摘要（Bridge）赢示范模式；Bridge 的规则失败不是检索失败而是**呈现失败**（规则被看到却没执行，改版式即可补上大部分差距）。

## 关键证据与数字
**Bridge 机制**：按自然边界/2000 token 切块 → 抽取器写 XML observation note 并链入最近 W=10 条旧 note → BM25(k1=1.5,b=0.75) + 3072 维余弦双通道各取 60 名 → RRF(k=60) → top-10 块中 r=3 渲染原文其余摘要 → 时间升序 → **一次 reader 调用**。无 graph/supersession/反思/working-memory cache；摄取与查询各 1 次 LLM call（§2、附录 A 表 5）。

| 基准/探针 | 数字 | 出处 |
|---|---|---|
| BEAM 100K | 0.370±0.006 vs LIGHT 0.345；剔除事件排序后 9 能力 0.360±0.007 vs 0.375（CI 内）；**事件排序 0.447 vs 0.075** | §4.1 图 1 |
| LongMemEval-S | 落后 EmergenceMem 1.4 点，95% CI 重叠 | §4.1 图 3 |
| EverMemBench | 胜 MemOS **+5.7**（gpt-4.1-mini）/**+6.3**（gemini-3-flash）点，CI 外；用 gemini-3-flash 落后全上下文 7.1 点，而已发表系统落后 13–20 点 | §4.1 图 2 |
| token | **5–7K reader-prompt token/query**，比全上下文少 17–154× | §4.1 |
| 五探针通过率（Mem0/LangMem/Graphiti/Bridge/Oracle） | RA+ 40/80/70/35/90%；RA- 75/90/65/55/95%；PI-S 46/47/76/81/95%；PI-P 50/55/49/88/84%；DM 55/75/70/40/95% | 表 2 |
| 极端差 | PI-P Bridge 领先 LangMem 33 点；RA+ LangMem 领先 Bridge 45 点（CI 不重叠；20 场景下一题=5 点，作者只解读 ≥15 点） | §4.2 |
| 难度升级 | RA+ Bridge−LangMem −44.4→−28.2→+0.9；PI-P +33.3→+24.6→+19.8 | 表 3 |
| 路由 | 完美路由值 13.6 点（82.8% vs 69.2%），但请求分类准确率仅 49–61%，不高于全猜多数类 60% | §4.3、附录 K |
| **呈现失败定位** | RA+ 中规则块 20/20 被检索到，13 个失败里 12 个规则以原文进入 reader；仅改呈现（规则置顶）**52.6→94.7**，最难档 42.1→78.9；同额外调用的通用摘要 40.0/66.7 | 表 4 |
| 消融 | 五个原语逐项移除集合效应 0–6 点、逐类别 5–30 点；**r=0 时 LongMemEval-S 单会话助手 98.2%→67.9%（−30.2，CI [−42.9,−19.6]）** | 附录 N（HTML 缺，PDF 补） |

**实验设置**：LongMemEval-S（500 题，gpt-4o reader）、BEAM 100K（gpt-4.1-nano）、EverMemBench（gpt-4.1-mini / gemini-3-flash）；探针原始 5 类×20=100 场景，扩展至 247（新领域 87+难度 80）；judge gemini-3.1-pro-preview 跨厂商；三次独立运行 τ=0 均值 + seed-42 上 1000 次 bootstrap CI。

## 可抄要点
1. 任何新记忆架构先过「极简 RAG 基线」，基线配置固定、不随任务调参。
2. 造探针时**让请求不点名依赖的记忆**，并在生成时判定行为约束，而不是问「你记得什么」。
3. judge 与 generator/reader 跨厂商，用别家 grader 复核（一致率 81–86%，方向全保持）。
4. 失败先分层：检索到没？到 reader 没？reader 执行没？本例差距在第三层，**改 prompt 呈现比改存储/召回划算**。

## 局限
- 作者自述：原始 20 场景/探针（一题 5 点，<15 点不解读）、新增领域格仅 4–8 场景；合成语料仅作者抽检；judge 只判约束是否遵守、不判答案整体质量；DM 只跑一次且不在鲁棒性检查内、Oracle 与生成器同模型家族；静态输入输出探针而非带工具长时 agent。
- 我看到的：标准基准 baseline 数字取自各自论文，prompt/检索预算/chunking 各自为政，只做到 reader 对齐；附录 N 在 HTML 版缺失。
