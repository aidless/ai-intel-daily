# 《Done, But Still Working: Anytime Evaluation of When Coding Agents Should Stop》精读（全文版）

> 来源：arXiv:2611.22901（cs.AI），提交 2026-11-17 06:xx UTC
> 作者：Zerui Yang, Quan Xue, Miaomiao Dong, Chaorui Zhang, Xuanyu Zheng, Xiyuan Wang, Haolin Ruan, Xueyan Niu, Guangcheng Song, Weixi Zhang, Wei Han 等
> 链接：https://arxiv.org/abs/2611.22901 ｜ HTML v1 全文已读（非 PDF 兜底）
> 精读日期：2026-11-18（摘要版 → 全文版，结论有修正，见「修正」节）
> 梯队：第一梯队（直接改变「什么时候停」的成本/可靠性做法）

**一句话结论**：coding agent 在自测通过后继续工作的价值完全取决于 (模型 × scaffold)——首次 self-test 通过处的事后节省从 **<1% 到 57%**（SWE-agent 57%、mini 25%）；「同一补丁通过两次即停」在预注册复制中省 **22.8%**、质量 **−1.0 点**，但**非劣性检验未确立**——省钱的规则成立，质量安全的规则不成立。

---

## 方法（全文级）
1. **anytime evaluation**：沙箱里从 base commit 重放记录命令，每条命令后记工作树 patch π_k；每个非空 patch 用隐藏测试（FAIL_TO_PASS/PASS_TO_PASS，SWE-bench 4.1.0 解析器）打分并与累计成本对齐。**隐藏测试结果从不进入 agent 输入**（§2 "Scoring every prefix"）。
2. **精确性条件**：stop-and-select 策略 (τ,σ) 在命令 τ 停、提交 π_σ；U(τ,σ)=λQ(π_σ)−cost_τ(c,p)。Proposition 1：若记录保留全部观测/patch 状态/token 计数，且停止前不改 agent/环境，则 prefix-measurable 策略可在同一批录制 run 上精确评估、无需重跑；改 prompt/问 agent/微调必须重跑（§2）。
3. **成本口径**：cost_k(c,p)=Σ(P_t−H_t)+cΣH_t+pΣO_t，c∈{0.1,1}、p=4；缓存信用 H_t=min(P̂_t,P_{t−1}) 只给「本 run 前一条请求本可提供」的部分，避免把并发 run 的缓存命中算进来（附录 C）。
4. **规则集**：self-test = 非空 patch 下跑 runtests.py/bin/test/pytest/unittest 且无 failure；first pass / j-th pass（twice passed = 同一 patch 连续两次通过）/ last pass；基线含 step cap、patch 稳定 k 步、学习型策略（§2、附录 B）。
5. **后见上界**：O_pass 只从通过的 self-test 中选最早隐藏测试通过者；O_any 在所有命令中选；capture = 规则拾取上界的比例。质量变化精确分解 **ΔQ=−r·u·δ**（r=触发率、u=停止后 patch 再变比例、δ=每次变更净修复）——只有 δ 需要隐藏测试（式 3）。
6. **stop distillation**：把 prefix-only 规则（twice passed）蒸进 agent：在 τ_ℓ 监督固定提交 + 在较早前缀自蒸馏原回复；标签只来自 agent 自己的测试输出；LoRA rank 16、2 epochs、>32K 前缀丢弃（§4.5、附录 N）。

## 实验设置
- SWE-bench Verified；Django 3.0–5.0 + SymPy 自建环境（gold 在 304 题中 293 通过）；另 7 仓库（pytest/Sphinx/xarray/pylint/requests/seaborn/Flask）43 环境（gold 106 题中 78 通过）；只留 gold 通过任务。
- 主 scaffold mini-SWE-agent 2.4.6（官方 prompt/loop，250 步，temp 0.7、top-p 0.8、thinking 关闭，vLLM prefix caching，独立 Linux namespace、无网络、每命令 60s 超时）；对照 SWE-agent 1.1.0（193 题×2）。
- 四个 run 集：derivation 178×2×2=712；fresh 115×2=230；new repos 78×2=156；new runs 386（预注册复制用）；合计约 6,000 runs、8 开源模型（Qwen3.6-27B 主 / Qwen3-Coder-30B-A3B / Qwen3.8-27B / Qwen3.5-9B / Gemma-4-26B-A4B / Gemma-4-31B-it / GLM-4.7-Flash / DeepSeek-V4-Flash）、2 scaffold。
- 门槛：成本变化 95% CI 上界 ≤−10%、质量变化 CI 下界 ≥−2 点；2,000 次任务级 bootstrap，同任务 runs 先平均。

## 关键数字（全文）

| 数字 | 含义 | 出处 |
|---|---|---|
| <1%–57%；SWE-agent 57%、mini 25%、Qwen3.8/DeepSeek 17–19%、Qwen3.5-9B 8% | 首次 self-test 通过处的事后节省 | 摘要 / §4.3 Fig 4 |
| **22.8% @ −1.0 点** | twice-passed 在 386 新 run 预注册复制（非劣未确立） | Table 2 / §4.3 |
| +0.7/−17.5%；−1.7/−23.1%；−1.3/−17.6% | twice passed：derivation 712 / fresh 230 / new repos 156 | Table 2 |
| −3.9/−31.1%；−1.8/−30.5% | first pass（fresh / new runs）——省更多但质量最差 | Table 2 |
| 最多 +0.4 点、0% 省钱 | last pass（早前 +1.3 点是 D 口径把末态 patch 误判为空） | §4.3 / 附录 R |
| 18 条命令 / 42% 该 run 成本 / 27% 总成本；mini 80–87% 再次提交原 patch | 首次通过后继续工作 | §4.1 |
| 60% / 90%；DeepSeek 41%、Qwen3.8 46%、其余 ≤6% | 见首次 self-test 通过的 run 占比（mini / SWE-agent） | §4.1 |
| 4,009/4,012 | 重放或在线快照与记录终态 patch 一致（**仅终态**） | §4.2 |
| 0.40 vs 2.68 点、factor 45.6（mini）；1.28 vs 2.58、4.0（SWE-agent） | 配对离线 vs 独立在线的标准误与等效任务数 | Table 1 |
| 56 vs 1,184 题 | 80% 功效检出 2 点所需任务数 | 附录 O |
| 73–90%；39 点来自 patch 已正确即停、36 点来自放弃 30% 永不成功的 run | O_any 可省成本及分解（mini） | §4.3 |
| −2.8 vs −0.3 点；δ=0.08/0.07、u=40%/10%、93 vs 51 步、12–16 vs 4–9 次测试 | 分解解释 scaffold 差异（SWE-agent vs mini） | §4.4 Fig 5 |
| δ=−0.18/−0.20 → 停止反提升 +0.9/+1.7 点 | DeepSeek：后续改动净破坏 | §4.4 |
| 8.4%；6–7%/439；61–72%；14.0% vs 20.8% | 直接提示「测试通过就提交」省 8.4%；被问时说 SUBMIT 仅 6–7%；继续时 patch 其实已过隐藏测试 61–72%；外部 judge 省 14.0%/−0.5 点 vs twice-passed 20.8% | §4.5 / 附录 H |
| 215 stop + 896 continue；27.9%@−0.6（78 新仓库）、27.6%@+2.5（178 Django/SymPy）；六 seed 30.0%@−1.2；Qwen3.8 43.2%@+0.2；SWE-agent 56.9%@−3.2 | stop distillation 各口径 | §4.5 / 附录 N |
| +9.0%；2.2%；−14.6 点 | 普通微调成本 +9%；随机早停标签 resolved 2.2%；错时标签 −14.6 点 | 附录 N |
| 13–21% 省 / 8–16 点掉（75 分位 turn cap）；带当前 patch 提交也掉 ≤4.3 点 | turn cap 稀释 | 附录 F |
| 33.2%（c=1）vs 3.5%（c=0.1）；停止+选择单独 21.8% | 停止+masking 的缓存价格依赖 | 附录 G |
| 52% 首个通过测试覆盖隐藏测试模块、其中 72% 真过；25–34% 通过 run 其实 patch 错、仅 2–6% 后来变对 | self-test 是弱信号 | 附录 M |
| 约 30% | 规则触发时隐藏测试仍失败 | §7 Limitations |

## 消融/失效模式
- **规则对照**：first pass 省 24–31% 但最多掉 3.9 点；twice passed 折中；last pass 几乎无质量损失也无省钱；j-th pass 选到第 4 次通过则省得太少。
- **提示/问询/裁判**：改 prompt 只省 8.4%；agent 被问时 6–7% 说提交（继续时 61–72% 已对）；外部裁判省 14.0% 但 −0.5 点未过质量门——**均不如纯计数规则**。
- **标签消融**：随机早停 2.2%；错时标签 −14.6 点；隐藏测试 advantage 无法从前缀模仿。
- **跨 agent 失效**：Qwen3-Coder/Gemma 几乎不跑可识别测试→规则不触发；GLM 触发 3%、省 2.4%；DeepSeek 停反而涨点。
- **口径反转**：D→D′ 把 7 点低估修正；历史 D 诊断不与 D′ 结果代数合并。

## 可抄要点
1. 把「停止」做成可测策略层：记录每步 patch + 隐藏测试 + 步级成本，才能算继续工作的边际价值。
2. 先量再定规则：用 anytime 回放对自家 (模型, scaffold) 标定节省区间；别人的 23% 只是他们那对的读数。
3. 「通过两次即停」作低成本默认可先试——**但报出去时必须同时报质量变化与是否过非劣门**；本文点估计 −1.0 点在 2 点边际内、非劣未确立。
4. 部署前先量缓存价格 c：c=1 时停止+masking 省 33.2%，c=0.1 时只 3.5%。
5. 规则触发率取决于 agent 是否会跑可识别测试（本文约 30% 触发时隐藏测试仍失败；Qwen3-Coder/Gemma 几乎不触发）——没有 self-test 习惯的 scaffold 上这套规则无效。

## 局限
- 作者自述：8 个本地开源模型（4 个 Qwen）、有界预算、部分关 thinking，未验证前沿 API agent；任务限于有可执行环境且 gold 本地通过的仓库；测试命令识别会漏自定义脚本；≈30% 触发时隐藏测试仍失败；Proposition 1 依赖完整记录，终态匹配 ≠ 中间态匹配；成本只含推理 token，不含沙箱算力/墙钟；未证端到端延迟收益。
- 我看到的：预注册是内部带日期记录而非公开注册；真正的预注册复制仅 386 runs（"约 6,000" 含大量 derivation/描述性 runs）；4,009/4,012 只校验终态；**主质量判据实际未通过**（省 23% 但非劣未确立）；DeepSeek 是唯一「停反而涨点」的反例，恰说明规则非通用。

## 修正（相对摘要版笔记）
- 原写「同一补丁通过两次即停，在预注册复现里省 23%」→ 更正为「省 22.8%、质量 −1.0 点，**非劣性检验未确立**」（全文 Table 2 / §4.3）；原文的 23% 是摘要约数。
- 原写「预注册的对照里该规则仍成立」→ 更正为「成本判据成立（−22.8% 过 −10% 门），质量判据未确立」（§2 判据、Table 2 读数）。
- 新增：缓存价格 c 决定结论（33.2% vs 3.5%，附录 G）；self-test 通过是弱信号（约 30% 隐藏测试仍失败，§7 Limitations）。
