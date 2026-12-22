# 《System Optimizations for Cost-Efficient Agent Harnesses》精读

> 来源：arXiv:2611.12122v1 [cs.AI]，2026-11-09，UC Berkeley
> 作者：Jongseok Park, Jiaxiang Yu, Eric Zhou, Tony Hong, Sunga Kim, Yusuf Afifi, Ian Wong, Ion Stoica, Alvin Cheung
> 链接：https://arxiv.org/abs/2611.12122 · https://arxiv.org/html/2611.12122v1
> 精读日期：2026-11-16
> 梯队：第一梯队（harness 成本工程方法论）

**一句话结论**：任务准确率主要由模型决定，执行成本则主要由 harness 决定；作者用 Valgrind 式 interposition 把 harness 侧优化做成可移植的系统层动作，五个 PoC 把端到端成本压到基线的 **0.77**（最优 0.65），准确率 **0.97**（§5.2）。

---

## a. 论点—证据链：acc 归模型、cost 归 harness

设计矩阵 **4 harness × 5 模型 × 100 任务**（Fig. 1, §2.3）：

- **harness（Tab. 2）**：Claude Code 2.1.309（system prompt 4.1K / tool schema 8.7K，18 个工具）、Codex-cli 0.147.0（6.1K / 5.3K，21 个工具）、Basic-full（3.4K / 0.82K，6 个工具）、Basic-bash（0 / 0.24K，1 个工具，纯 bash）。
- **模型（Tab. 1）**：GPT-6-Luna、GPT-6.1-Sol、Sonnet 5.5、Opus 5.5、本地 vLLM 上的 Qwen3.8-27B；Claude/GPT 走 AWS Bedrock 美区（+10% 附加费）。
- **任务**：Terminal-Bench 2 取 20 + SWE-Bench 取 40 + SWE-Bench Pro 取 40（§2.3, App. A）。

结果：准确率柱状图几乎等高，连 Basic-bash 也在部分模型上更高；成本曲线上升差一倍以上——"Claude Code and Codex easily reaching 2× the cost of Basic harnesses"（§2.3）。摘要里的 2.6× 只出现在摘要，正文收敛到「2×」；Fig. 1 读数（Sol：Claude Code ≈$0.25 vs Basic-bash ≈$0.09，≈2.7）与摘要上界吻合。

**统计口径打折扣**：accuracy 定义是 "the ratio of runs that passed"（Fig. 1 caption），无重复次数、无误差棒、无显著性检验；成本离散度只在 Fig. 10 给了四分位 + 5/95 分位。全文唯一带区间的是 Agency 透明性测试——5 个 SWE-bench Verified 任务各跑 100 次，$0.0746 vs $0.0766，per-task 变化 **−1.50% [−4.69%, +2.04%]**（§4.1）。「harness 不影响 acc」是点估计 + 外部文献（Pan et al. 2026）撑起，非检验得出。

## b. 成本累积：25.2K 条 trace、五类浪费

分析语料（Tab. 3）：自跑 SWE-bench 1,480 / SWE-bench Pro 1,480 / TB2 740 / OfficeQA Pro 3,200，加公开真实 trace：TraceLab 4,265、FreeInference 14,036，合计约 **25,201 条**。真实 trace 明显更长（TraceLab 99K tokens / 84 步，FreeInference 140K / 87 步），基准 trace 19–62K / 8–72 步——作者承认「缺一个成本导向的 benchmark」（§3.1）。

1. **缓存读主导（§3.2, Fig. 2）**：随上下文变长，占比从 13%/30% 升到 **53%/73%**。一次 100K 上下文里的普通 grep，等价于 10K 新输入 + 1K 输出。
2. **工具调用本身付费（§3.3, Fig. 3）**：同样上下文规模下，调用多的执行贵 **1.6–26×**；成本梯度在 token 与 call 两轴线性，但调用推高上下文，叠加成**二次增长**。
3. **工具输出信息稀疏（§3.4, Fig. 4）**：平均只用到 **27%** 的输出 token，文件读也只有 29%，**36% 的输出从未被引用**。
4. **文件系统搜索吃 turn（§3.5, Fig. 5）**：平均占 **43% 的 turn、28% 的成本**；换布局实验（OfficeQA，扁平/10 层树 × 明文/UUID 名）里搜索占 **57–89% 的 turn、22–50% 的成本**，UUID + 深树从 3–6 次搜索 turn 涨到 7–16 次；**42% 的目录列举在重复别的会话已做过的事**。
5. **独立子任务污染上下文（§3.6, Fig. 6）**：用 GPT-6 Luna 标注 turn 依赖图后重放，<25K 上下文平均每层 1.3 个并发路径，>100K 涨到 2.7（深度 7→23）；按子任务切上下文可省 **8%→33%** 输入 token、**2%→30%** 成本。

## c. Agency：怎么做到"无侵入"

定位 "harness interposition platform inspired by Valgrind"（§4.1）：

- **捕获**：sandbox 引擎把 harness 作为子进程包进 **ptrace + cgroups** 启动，syscall、LLM 调用、子进程、文件访问全被截获；host/sandbox 两引擎用 **Unix Domain Socket** 桥接。对 harness 二进制与 LLM 后端**零修改**。
- **统一抽象**：provider 差异被翻译成共享 **Agency format**；上下文里的 message block 表示为 **hash 列表 + 查找表**，改写就是把某些 hash 映射到空块或压缩块，每次 harness 发消息时按表现替换，从而**跨多次调用维持被改写的上下文**。动作落 SQLite。
- **可移植性**：优化以 **hook** 形式插入 LLM router / tool pipeline；声称 "optimizations written once can be easily reused across harnesses and models"（§1），在 Claude Code、Codex、Basic-full 三个 harness 上跑了同一套技术。另有资源门：cgroups 读占用 + ptrace 冻结整棵子进程树。

**portability 只是架构声明，没有独立实验**。全文无"同一 hook 在 N 个 harness 上复用、开销对比"的量化表。

## d. 五项 PoC：做什么、降多少、为何不伤 acc

成本模型（式 2）：净收益 `S = p_r·N·Δ − (p_w·L + C_llm) − Σ_{j∈E} C_j`——压缩只省缓存读，但要付缓存写/模型输出，还可能因丢信息多花 turn（§4.2.1）。

| 技术 | 机制 | 单项效果（Tab. 4 / §4.2） | 为何不伤 acc |
|---|---|---|---|
| 工具输出压缩 | 空白/头部剥离、按格式压缩、去重、**跨输出行指针**（hash 找最长相同行换成指针） | 每次压缩 14% token；成本比 **0.95**（缓存读 860K→806K） | 进入上下文前做，机械、近无损、零 LLM 成本，不碰已有缓存 |
| 上下文垃圾回收 | GBDT 逐行预测复用概率 P 与剩余 turn，低于 τ_gc=0.3 的行删；用式 2 判净收益为正才触发 | 单次 47% 缩减；成本比 **0.88**（缓存读→667K）；约 6–8 turn 触发一次 | 只删"后续 turn 已用完/过期"的行，且触发前先估额外检索 turn 成本 |
| 子任务栈机 | 按工具/参数把 turn 分类为 setup/search/read/edit/test/execute，同相邻接成段，每 T=6 段压成一个摘要块 | 单次 **91%** 缩减；成本比 **0.94**（缓存读→644K）；约 20 turn 一次 | 深度优先语义：子任务结束才 pop，留下正是后续要用的输出 |
| 元数据辅助搜索 | 离线用规则抽取器建 SQLite（files 表 + entries 行区间表），一次 SQL 替一串 ls/grep/find | OQ 成本比 **0.68**（缓存读 567K→330K，新输入 48K→35K，步数 16.7→13.5）；搜索调用最多 −80%，定位 turn 8.1→5.6 | 只改"怎么找文件"，不删任务信息 |
| 工具调用批处理 | 在 user prompt 里让它一次多发并行调用（1.8 个/轮） | **唯一负收益**：步数 −19%（32.0→26.0），但新输入 +19%，成本比 **1.02** | 不删信息所以 acc 稳；但小模型会为凑批多发无用调用（§5.3） |

组合结果（§5.2, Fig. 8–11）：成本比 **0.65–0.85**，均值 **0.77**；准确率 **0.97**；Luna 0.70（acc 0.93，OfficeQA 上 SQLite 表用错）/ Opus 0.78（acc 0.99）；harness 上 Basic-full 0.73、Codex 0.75、Claude Code 0.81。按任务类型：树 + UUID 的 OQ 降到 **0.51–0.66**，扁平 + 明文只 0.81–0.96；编码任务省得少。任务级：中位 0.70–0.92，**71%（Luna）–83%（Sol）的任务变便宜**，但 **17–29% 反而更贵**。长度越极端收益越大：≥16 次调用 → 0.72，>1M token → 0.67。示例任务上下文 61.3K→16.3K，prompt token 总量 4.0M→2.6M（0.66）。

## e. 与相关工作的关系

- **harness 设计线**：SWE-agent / OpenHands 证明接口影响成功率；本文锁定「acc 已被模型吃掉」，把 harness 固定、只当成本层。
- **trace 研究线**：TraceLab / FreeInference 把 token 与调用当既成事实记账；本文分析「成本在会话内怎么累积」。
- **compaction 线**：observation masking、ACON、Context-Folding 需微调/新工具/模型决策，无法直接套在闭源前沿模型 + 现成 harness 上。
- **代理/网关类工具**：Headroom、RTK 只压缩**新**工具输出，不删历史上下文、不减调用，作者定位为**互补**。

## f. 局限与未答问题

作者自认（§6）：成本式随 provider 定价可能变；§3 分析是事后视角（理论上界），§5 才是 PoC 下界；部分技术依赖模型行为；基准 trace 比真实 trace 短 2–3×；缺成本导向 benchmark。

读出来的：
1. **GBDT 训练/评测同源**（§4.2.1 用 Tab. 3 训练，§5 在同批基准评测），无留出集说明。
2. **"不损 accuracy"实际是 0.97**，Luna 0.93 是真实退化。
3. **17–29% 的任务变贵**，均值掩盖尾部风险；长尾上四分位到 1.06、上须 1.9（Fig. 10）。
4. **只报 token/美元，不报墙钟**：ptrace 截获 syscall 的延迟开销、压缩序列化开销无 latency 数字。
5. **端口可移植性未量化**；只在 3 个 harness + 1 家 provider 定价下验证。
6. **单一成本口径**（Bedrock 定价 + 全输入缓存），缓存策略变化会改变结论方向。

## g. 关键数字表

| 数字 | 含义 | 出处 |
|---|---|---|
| 2.6× | harness 差异带来的成本倍数上界 | 摘要（正文 §2.3 写 2×，Fig. 1 读数≈2.7） |
| 4 harness × 5 模型 × 100 任务 | acc/cost 参照矩阵 | §2.3, Tab. 1–2, Fig. 1 |
| 25,201 条 trace | 成本累积分析语料总量 | Tab. 3 汇总 |
| 53% / 73% | 缓存读占基准 / 公开 trace 总成本比例 | §3.2, Fig. 2 |
| 1.6–26× | 等上下文下多工具调用的成本放大 | §3.3, Fig. 3 |
| 27% / 36% | 工具输出被使用比例 / 从未被引用比例 | §3.4, Fig. 4 |
| 43% turn / 28% cost | 文件搜索占 turn 与成本（OQ 布局实验 57–89% / 22–50%） | §3.5, Fig. 5 |
| 1.3→2.7；2%→30% | 子任务并发宽度；按子任务切上下文的成本节省 | §3.6, Fig. 6 |
| −1.50% [−4.69%, +2.04%] | Agency 透明性（100 次 × 5 任务） | §4.1, App. A.5 |
| 14% / 47% / 91% | TOC / CGC@τ=0.3 / SSM@T=6 单次压缩率 | §4.2.1 |
| 80%；8.1→5.6 turn | 元数据搜索减少搜索调用与定位 turn | §4.2.2 |
| 0.95 / 0.88 / 0.94 / 0.68 / 1.02 | 五项技术单项成本比 | §5.3, Tab. 4 |
| 0.77 / 0.97 | 组合成本比 / 准确率比（0.65–0.85 区间） | §5.2, Fig. 8 |
| 0.51–0.66 | 树 + UUID 的 OQ 成本比 | §5.2, Fig. 9 |
| 71%–83%；17–29% | 变便宜 / 变贵的任务占比 | Fig. 10 |
| 0.72 / 0.67 | ≥16 次调用 / >1M token 运行的成本比 | Fig. 11 |

## h. 生产接入建议

**该试的团队**：① 单会话常态 >100K token、>15 次工具调用的长期编码/检索 agent；② 账单大头是**缓存读**而非输出；③ 语料是文档库/日志/嵌套目录、命名不友好（UUID）的检索型负载（收益最大 0.51–0.66）；④ 已在用 Claude Code / Codex 且不愿改 harness。

**评估方法**：
1. 先拆账：按 `p_r·R + p_w·W + p_u·U + p_o·O` 拆四桶，确认缓存读占比 >50%。
2. 按"每解决任务成本"计价，同时挂 accuracy 护栏（≥0.97 基线）；看中位、四分位、以及**贵的那 17–29% 尾部**。
3. 上线顺序：元数据索引（0.68）→ 工具输出压缩（0.95）→ 上下文 GC（0.88）→ 子任务栈机（0.94）。**工具调用批处理不要默认开**（1.02）。
4. A/B 用影子流量，先量截获层自身延迟与稳定性（论文只测了成本透明性 ±2%），再谈省钱；交互式场景把 p95 延迟列为否决项。
5. provider 改缓存计价时，式 2 符号可能翻转，GC 触发阈值要跟着重标。

一句话：价值不在"更聪明的 agent"，而在**把已经付过钱的上下文读，按剩余 turn 数折价买回来**——先确认账单形状符合前提。
