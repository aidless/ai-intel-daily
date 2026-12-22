# 《Realized versus Population Reliability: Anytime-Valid Self-Consistency Certification under Correlated Reasoning》精读

> 来源：arXiv:2611.26592v1（stat.ME，2026-11-19 提交；Terence D. Agbeyegbe，CUNY Hunter College 经济系；Toneukarin G. Agbeyegbe，Rutgers 统计系）
> 链接：https://arxiv.org/abs/2611.26592
> 精读日期：2026-11-22（`arxiv.org/html/2611.26592v1` 渲染全文实读；`abs` 页已核对 id–题–日期一致）
> 梯队：第一梯队（改动的是**可靠性证书判的是哪个假设**，直接决定 self-consistency / 投票 gate 能不能上生产）

**一句话结论**：self-consistency 的 anytime-valid e-process 全部建立在「rollout 条件独立」上，而真实推理 rollout 共享采样前缀、跨 prompt 难度异质，**正相关**使有效样本量饱和在 **1/ρ**（实测 ρ̂=0.435/0.480 → n_eff≈2.3/2.1，名义 30 次采样只有约 2 次的信息量，标准误虚高 **3.6 倍**）；相关不只是降低效率，它**改变了被证明的假设**——同一个 e-process 仍 anytime-valid，但只对 realized null（这一次抽到的 belief）有效；把它当 population null（模型平均行为）的证书时，越界概率下界是 **π=P(μ(Z)>0)**，AIME 上实测 **24% 的 prompt 出现单 prompt 越界**，而名义 ε 是 **0.05**。

---

## 一句话背景

Test-time scaling 的核心工程问题是「跑多少次、什么时候停」。主流做法把它统计化成序贯检验：每多一个 rollout 就更新一个 betting e-process，越过阈值就宣称「模型在这题上可靠」，Ville 不等式保证有限样本 Type I 控制。作者问的是：这套证书在被喂进**相关**样本时，究竟还在证明什么。

## 关键证据与数字

> 来源：https://arxiv.org/html/2611.26592v1（2026-11-19）。以下均为原文事实，可打开链接 Ctrl+F 复核；标「折算」的是我按原文数做的算术。

**理论四条（摘要逐条）**
1. 标准 betting e-process **仍** anytime-valid，但只对 **realized null**（抽到的那一个 latent belief μ(z)）。
2. 读作 population-null 证书时，population-null 越界概率 **≥ π = P(μ(Z)>0)**，**不必遵守名义 ε**。
3. **设计效应饱和**：对 within-unit 均值，方差等效样本量 `n_eff → 1/ρ`；**只加 intra-unit rollouts 无法恢复 population validity**。
4. **prompt 级 e-process** 恢复 population 有效性；分配规则在**纯 rollout 预算**下最优是**每 prompt 一次 rollout**；两成本模型下才是 `√((c_p/c_r)(1−ρ)/ρ)`。

**仿真（planted ρ=0.09，population null 为真 θ≤0，π=0.37）**

| 量 | single-unit 证书 | prompt 级补救 |
|---|---|---|
| 回收的 ρ（ICC） | **0.091**（植入 0.091） | — |
| Var(Ȳ_n) 极限 | 0.090 = σ_B²（饱和） | — |
| n_eff 极限 | **≈11 ≈ 1/ρ** | — |
| realized-null Type I | 0.005 | N/A |
| population-null 认证率 | **0.32（趋向 π=0.37）** | **θ=0 处 0.033 ≤ 0.05** |

- 读法：single-unit 证书把 realized null 压到 0.005（远低于 0.05，看起来"很保守很好"），同时在 population null 上以 **0.32** 的速率宣称——**两个数字差 64 倍，而它只报前一个**。

**真实模型（Claude Haiku 4.5，temperature 1，SEED=456，pilot/held-out 切分，cluster bootstrap B=2000）**

| 基准 | ρ̂ (95% CI) | 1/ρ̂ | θ̂ | π̂ | 中位一致率 |
|---|---|---|---|---|---|
| GSM8K 300 prompts × 30 rollouts | **0.435 [0.208, 0.619]** | **2.3** | +0.96 | 0.99 | 1.00 |
| AIME 150 prompts × 30 rollouts | **0.480 [0.405, 0.544]** | **2.1** | **−0.15** | **0.33** | **0.30** |

- 两个基准**骑在边界两侧**：GSM8K 上 θ̂=+0.96（283/300 prompt 全一致、仅 17 个低于 pilot 一致率 0.9，held-out plurality 准确率 **0.97**）→ 差距"存在但休眠"；AIME 上 θ̂=−0.15<0、π̂=0.33 → 落入"能发生过度认证"的区域，held-out plurality 只有 **38%** 与标准答案一致。
- **越界实证**：AIME 上把 single-unit 规则读作 population 证书，**24% 的 prompt 出现单 prompt 越界**；而 ε=0.05 是**对指定 null 的检验界**。prompt 级流程在同样数据上经验认证率 **0.00**（即它不宣称）。
- 按 pilot 一致率分箱，AIME 的 θ 从 **−0.70 扫到 +0.97**（Table 5）→ ρ 是跨 prompt 的平均量，**prompt 内异质**很大。
- 折算：30 次 rollout / n_eff 2.3 → **13 倍虚高**；`SE ∝ 1/√n_eff`，故二项式公式给的标准误比真值**乐观 √(30/2.3)=3.6 倍**（GSM8K 与 AIME 都约 3.6–3.8）。

**方法学（可复用的两个设计）**
- **split-sample leader**：pilot 切片定 leader 与难度，在**不相交**的 held-out rollouts 上打 ±1，去掉「用同批 rollout 选 leader」的 data-adaptive 偏置。
- ρ 用 **one-way ICC** 估，置信区间用 **cluster bootstrap over prompts**（重采样 prompt、重算 ICC、取 2.5/97.5 分位，B=2000）——不是对 rollout 重采样。

## 可抄要点（工程实践）

1. **停止规则必须写明判的是哪一类 null**。判「这一个 prompt 的答案稳不稳」→ realized null，单 prompt 内多次采样合法；判「这个模型平均靠不靠得住」→ population null，必须 prompt 级 e-process。混用就是 AIME 那 24%。
2. **报一致率时同时报 ρ̂ 与 n_eff=1/ρ̂**。只报「30 次采样中 27 次一致 = 90%」而不报 n_eff≈2.3，是把 13 倍虚高的精度当结论。工程上一行体检：`n_eff = 1/ρ̂`，若 n_eff < 5，一致率基本是噪声放大器。
3. **预算分配：纯 rollout 预算下每 prompt 只跑 1 次**。要分辨 prompt 之间的差异只能**加 prompt 数**，加 rollouts 边际收益被 1/ρ 截断。只有在"prompt 比 rollout 贵"的两成本模型下才值得单 prompt 多跑（规则 `√((c_p/c_r)(1−ρ)/ρ)`）。
4. **pilot / held-out 切分要落进 harness**：用一小片 rollout 定"标准答案"，在不相交的 rollout 上计分——否则 leader 与评分同源，一致率自带选择偏置。
5. **方差估计用 prompt 级 cluster bootstrap**（以 prompt 为重采样单位、B=2000），不要用 rollout 级重采样——后者把相关样本当独立，正好复现本论文批判的错误。
6. **对 eval 的直接含义**：`pass@k` / majority-vote 的置信区间若用二项式公式，在 ρ>0 时**系统性偏窄**（本例 3.6 倍）。凡是要写进报告/门禁的"通过率 ±x%"，先测 ρ。

## 局限

- **单一模型、两个基准、一个温度**（Claude Haiku 4.5 / GSM8K + AIME / T=1）。ρ 是模型与采样设置的性质，换模型需重测，不能引用 0.435 当常数。
- **ρ 在 prompt 内有强异质性**（AIME 分箱后 θ 从 −0.70 到 +0.97）；用单一 ρ 做全局预算分配在难基准上会低估尾部 prompt 的风险。
- 作者自己列的边界（§9.2）：**任意序列相关下无保证**、**无 detection guarantee**（该发现的越界不保证被抓到）、**实用影响依赖 regime**。
- 这是 **correctness 结果不是 efficiency 结果**——prompt 级流程更"诚实"但**更少宣称**（AIME 上认证率 0.00），并不提高通过率。
- G1：仿真中 realized-null Type I 0.005 远低于 ε=0.05，作者说这是 anytime-valid 检验的正常保守性、不是 power 不足——但**该说法未在真实数据上做 power 对照**，我未读到。需要"同等预算下 prompt 级 vs single-unit 的 power 曲线"才能判这条。
- G2：24% 是经验读数，样本是 150 个 AIME prompt；换算成"population 超界概率"的置信区间论文未给（我未读到），引用时应带 n=150。
