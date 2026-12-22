---
title: "精读：HarnessWorld——用世界模型预测 harness 编辑效果，评分执行 -60%、GPU 小时 -44%"
source_arxiv: "2612.15249"
source_url: "https://arxiv.org/abs/2612.15249"
published: 2026-12-09
read_date: 2026-12-11
verification: "一手：arXiv HTML 全文已读（2026-12-11）。数字取自摘要、§4.2 与附录 B；实验为两个文本 agent benchmark，非生产流量。"
---

# 精读：HarnessWorld——用世界模型预测 harness 编辑效果，评分执行 -60%、GPU 小时 -44%

## 来源

arXiv 2612.15249v1，2026-12-09，cs.AI / cs.CL / cs.LG。作者：Jiakang Yu 等（论文致谢注明部分工作在南科大完成）。

论文回答 harness 递归自进化（RSI）的成本问题：**每轮提出多个 harness 编辑，若每个候选都真跑一遍任务，成本随候选数 × 任务数 × 轮数爆炸；能不能先用世界模型预测「这个编辑会让 agent 怎么变、分数怎么变」，只真评最有希望的一条？**

## 链接

- 摘要页：https://arxiv.org/abs/2612.15249
- HTML 全文：https://arxiv.org/html/2612.15249v1

## 一句话结论

**把 harness 编辑建模为状态转移、用世界模型联合预测 agent 行为与任务分数，并做多步 lookahead，只对最高分路径的第一步做真实评测，就能在 AppWorld/ScienceWorld 上用 -62.5%/-60% 的评分执行、-44.2%/-42.9% 的 GPU 小时拿到比全量评测更高的最终分——harness 自进化第一次有了可算的成本账。**

## 关键证据与数字

**方法（§3）**
- 状态 = 当前 harness + 行为描述；动作 = 候选编辑；世界模型预测「执行这个编辑后 agent 的行为与任务分数」。
- 多步 lookahead：从当前状态提出后续编辑，沿路径预测分数，按加权平均排序；只对最高分路径的第一个编辑做真实任务评测。
- Online 学习：接受和拒绝的编辑都产生真实转移，用这些转移更新世界模型的 LoRA（backbone 冻结）。
- 设置：Qwen3.8-27B；2×NVIDIA L40；BF16；262,144 token 上下文；thinking mode 关闭；T=10 轮、每轮 ≤4 候选；AppWorld lookahead D=4、ScienceWorld D=3。

**主结果（§4.2）**
| 指标 | 初始 harness | HarnessWorld | 对照 |
|---|---|---|---|
| AppWorld overall TGC | 33.0% | **63.6%** | Full Evaluation 61.9% |
| AppWorld held-out TGC | — | **71.1%** | 单步世界模型 57.0% |
| ScienceWorld Mean Final Score | 38.0 | **49.5** | — |
| AppWorld 评分执行 | — | **3,234**（8,634 → -62.5%） | 8,634 |
| AppWorld GPU 小时 | — | **90.7**（162.6 → -44.2%） | 162.6 |
| ScienceWorld 评分执行 | — | **3,960** | — |
| ScienceWorld GPU 小时 | — | **30.7**（-42.9%） | — |

- 对比「每轮最多真评一个候选」的基线：Online WM（Single-Step）AppWorld overall TGC 55.8%，HarnessWorld 63.6%；held-out 57.0% vs 71.1%。
- 消融：把 behavior state 从世界模型输入或输出中移除，都会降低 AppWorld 最终 TGC——说明「预测 agent 行为」不是可选项，是分数预测的中介。
- 作者自陈下一步：测更深 lookahead 是否真的改变「选中的第一个编辑」，以及带来的收益是否值得额外 GPU。

## 可抄要点

- **先算 RSI 的成本结构**：总成本 ≈ 轮数 × 候选数 × 每候选真评任务数 × 单任务成本。世界模型省的是「每候选真评任务数」，不是模型调用本身；候选越多、任务越贵，收益越大。
- **编辑效果要拆成「行为变化」与「分数变化」两层预测**：只预测分数容易过拟合到 benchmark；论文的 behavior state 消融证明行为描述是有效中介。
- **接受和拒绝的编辑都是训练数据**：不要只留「成功」的编辑；拒绝的编辑告诉世界模型「这条路不通」，能减少重复探索。
- **只真评最高分路径的第一步**：这是成本下降的关键；但要求世界模型能排序，且第一步之后还能在线修正。
- **held-out 分数单独报**：HarnessWorld 在 held-in 上高于 Full Evaluation、held-out 上略低；只看 overall 会掩盖过拟合。
- **对自建 harness 的判据**：如果你在做「自动改 harness」的循环，先记录每次编辑的真实转移（编辑 diff、行为摘要、任务分数、接受/拒绝），没有这份日志就无法训练世界模型，也无法回测。

## 局限

- 只在 AppWorld、ScienceWorld 两个文本 agent benchmark 上验证；GUI、代码仓库、长程工具调用等分布未覆盖。
- backbone 固定为 Qwen3.8-27B、2×L40；换模型/换硬件后 GPU 小时与预测精度要重测。
- held-out 分数略低于 Full Evaluation（作者也承认），说明世界模型仍有分布偏移；overall 更高部分来自 held-in。
- 编辑空间是论文定义的候选编辑，不是任意代码 diff；真实 harness 的编辑空间更大、更难预测。
- 更深 lookahead 的收益未测；D=4/3 是当前设置，不能外推「越深越好」。
- GPU 小时口径包含真实评测与模型调用，但不同实现的工程效率差异很大；跨团队不可直接比较绝对值。
