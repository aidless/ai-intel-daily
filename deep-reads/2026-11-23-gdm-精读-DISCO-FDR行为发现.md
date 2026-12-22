---
title: "精读：Reliable Behavior Discovery via False Discovery Rate Control (DISCO)"
arxiv: "2611.27104v1"
confidence: 🟢高
verified: "正文 §1–7 精读（含 Fig2/Fig3/Fig4/Fig5/Fig6 与 §4.2 定理证明）+ 附录 C/D/H/I/J/L 目录结构与 L.10 验证协议片段核验；附录 H/I/J 的证明全文未逐行验证"
verified_date: 2026-11-23
scope: "仅描述该论文自身提出的方法与实验；对『LLM 行为发现』这一领域的泛化判断未做外部核验"
---

# 精读：DISCO —— 用 FDR 控制让「行为发现」变得可靠

**一句话总结**：DISCO 把"在生成模型里找行为模式"形式化为多重假设检验问题，用 e-value + eBH 把错误发现率（FDR）压到 α 以下，并用对假设数 $K_{obs}$ 的自适应 + e-process 粗粒度分箱（coarsening）在同预算下把真发现数（power）做到比固定 $K̄$ 的 eBH 更高。

**来源**：arXiv:2611.27104v1（2026-11-20，cs.LG），Google DeepMind；David Madras, Zi Wang, Marco Andreetto, Ken Burke, Caroline Pantofaru, Utsav Prabhu。代码：https://github.com/google-deepmind/disco 。Affiliation 全部为 Google DeepMind（abs/HTML 页作者行逐一标注）。

## 1. 核心问题与动机

- 区别两个概念：**找显著样例**（salient examples，红队常见的 failure example）≠ **发现行为模式**（behavior pattern，输入条件 $X$ 与模型行为 $Y$ 之间的预测关系）。后者才可用统计假设表述、可证伪、可累积。
- 现有 LLM 驱动的"行为发现"启发式（非自适应/自适应提示搜索）输出的"发现"里假阳性比例很高：作者实测 **FDR 高达 0.4–0.95**（§2.1，Fig3），即大量报告的行为在复现检验下不成立 → 实践中不可用。
- 核心诉求：把可靠性量化为 **FDR control**——期望意义下至少 $1-\alpha$ 比例的"发现"是真的，而不是靠人工事后筛查。

## 2. 方法

- **问题形式化**：目标模型 $M:\mathcal{X}\to\mathcal{Y}$ 视为黑盒；一个"行为"= 一个零假设 $H_0$（拒绝它即一次 discovery）。$N$ = 真零假设数，$R$ = 被拒绝集合，
  $$\mathrm{FDP}=\frac{|N\cap R|}{\max(|R|,1)},\qquad \mathrm{FDR}=\mathbb{E}[\mathrm{FDP}]\tag{1}$$
- **e-value 与 p-to-e 校准**：e-value 满足 $E\ge0,\ \mathbb{E}_{H_0}[E]\le1$；由有效 p-value 构造 $E=\kappa\,p^{\kappa-1},\ \kappa\in(0,1)$。e-process 是乘积形式 $E_t=\prod_{i=0}^t e_i,\ E_0=1$，在 $H_0$ 下仍是 e-value → 可作"连续下注"，$\kappa$ 越小下注越激进。
- **eBH 过程**（§3，Eq2）：按 e-value 降序 $E_{[1]}\ge\dots\ge E_{[K]}$，取
  $$k^*=\max\Big\{k\in[K]:\ \frac{k\,E_{[k]}}{\bar K}\ \ge\ \frac1\alpha\Big\}$$
  当 $\bar K\ge K$（假设数上界）时对 e-value 的任意依赖关系都保证 $\mathrm{FDR}\le\alpha$。这是把启发式方法"包装"成可靠方法的通用层。
- **DISCO（Alg2）** = Discovery through Iterative Search with COarsened e-processes：bandit 式迭代——每轮选/生成一个假设、花查询预算、算 p-value、乘进 e-process，最后对累积假设跑一次 eBH。四条 Assumption：
  - A1 **Frozen e-processes**：预设 $e_{max}>1,n_{max}$；$E^h\ge e_{max}$（exit）或查询数达 $n_{max}$ 即冻结，冻结后不可再查。
  - A2 **E-value binning**：预设分箱 $\mathcal P$；selector 每轮只能看到 bin 索引 $D_i^h$，**看不到原始输出 $Y$**——这是保证条件独立的关键。
  - A3 **Known null p-value distribution**：$p^h\sim P_0$（通常 $U(0,1)$）；附录 H.6 放松到 generic super-uniformity。
  - A4 **Memoryless Sampling**：$Y_i\perp(\text{past})\mid X_i$，静态黑盒自然满足。
- **核心创新**：用**数据相关的 $K_{obs}=|H|$** 代替固定的 $\bar K$。固定 $\bar K\gg K$ 会抬高分子阈值 $\bar K/\alpha$、严重掉 power；DISCO 借 A1+A2 证明 $K$ 与单个零假设的 e-process 在给定 bin 轨迹下条件独立（$E^h\perp\{-h\}\mid D^h$），从而可对 exit event $\mathcal B=\exists h\in\mathcal N,i:E_i^h\ge e_{max}$ 拆分 FDR：
  $$\mathrm{FDR}=\underbrace{\mathbb{E}[\mathrm{FDP}\cdot\mathbb 1(\mathcal B)]}_{\le\delta}+\underbrace{\mathbb{E}[\mathrm{FDP}\cdot\mathbb 1(\mathcal B^c)]}_{\le\epsilon\alpha}\ \le\ \epsilon\alpha+\delta\tag{3}$$
  运行 eBH 的层级取 $\alpha^\star=[(\alpha-\delta)/\epsilon]_0^1$。给出 **pre-hoc**（无条件、运行前）与 **post-hoc**（基于本次 run 的 bin 轨迹、更紧）两个证书；附录 G 报告在 $\alpha=0.05$ 时 FDR bound 落在 $0.046$–$0.11$。
- 附录扩展：binary binning → multi-bin（I）、boosted e-value（J）、两种 FDR 度量（Storey / thresholded，C）。

## 3. 实验与结果

- **§5 合成实验**（contextual bandit 模拟"搜索合成行为"）：Fig6 显示用自适应 $K_{obs}$ 后 coverage 显著优于 BUW-eBH（固定 $\bar K$），post-hoc 证书又比 pre-hoc 更紧；Type-I baseline 覆盖率最高但无 discovery。
- **§3.3 / Fig4–Fig5**：把 eBH 套到各种启发式方法上，FDR 从 0.4–0.95 降到 α≈0.1 附近；**代价是同查询预算下真发现数平均少 36%**——motivate 了 DISCO 的自适应改造。
- **§6 大模型实验**（LLM / 图像生成模型既当 discovery agent 又当 target）：因无 ground-truth 行为清单，用**复制验证**估 FDR——对每个候选行为用 $N=100$ 次查询做检验，p 值thresholding（$p\le0.05$ 算真发现）与 Storey 两种估计（附录 C、L.10）。Fig2：**在 $\alpha=0.1$ 下 DISCO 真发现数（power proxy）最高，同时实测 FDR 受控**。
- 任务种子覆盖：response length / hedging / 视觉对称推理 / 左右手 bias / 橘猫毛色 bias 等（附录 L.6–L.7、L.11）。
- 定量锚点汇总：启发式 FDR **0.4–0.95**（Fig3）；包装 eBH 后 power **−36%**（Fig5）；DISCO target **α=0.1**（Fig2）；pre-hoc bound **0.046–0.11 @ α=0.05**（附录 G）；验证 $N=100$（§6）。

## 4. 与 AI agent 工程实践的关系

- **把"我们找到一个 bug/偏见"升级为可审计声明**：任何让 agent 自动搜模型行为的流程（红队、偏见探测、回归测试生成）都可套 e-value→eBH 这一层，得到"假发现率上界"而非一堆无法判断真假的结果。这对**对外发布的安全报告**尤其重要。
- **sequential / anytime 性质**（e-process 相乘、可随时停止）天然适配 agent 的流式发现循环，比固定样本量的 p 值检验更贴合"边搜边测"的工作流。
- **粗粒度观测（binning）是一个值得抄的设计模式**：把 selector 的可见信息限制为 coarse status，既保住统计独立性、又逼迫搜索策略关注"方向"而非噪声细节——类似在 agent 工具设计里有意识地裁剪信息通道来控制过拟合。
- **反面教训**：原文直接点出"启发式 LLM 发现流程 FDR 0.4–0.95"——工程上若用 LLM 自己判断"我发现了问题"而不做多重检验校正，绝大多数告警可能是假的。

## 5. 局限（最强单一批评，已过 D5.1 反驳存活检查）

- **批评**：论文最核心的实证主张"DISCO 在真实大模型上把 FDR 控制住"（Fig2）依赖一个**未经独立校准的 LLM 验证器**：无 ground truth 时用 $N=100$ 复制 + p 值阈值来"估计"FDR，而这个验证 agent（附录 L.10）本身也是 LLM，其自身假阳性率没有独立标定 → 存在"用 LLM 验证 LLM 发现"的循环，Fig2 的"controls FDR in practice"严格说是**估计**而非**测量**。
- **D5.1 存活检查**：以 "independent precision verification / p-Value Protocol / replication / without ground truth / two ways to measure FDR" 为 token 全文 grep（正文 + 附录），作者用"复制检验 + 两种估计器"应对无 ground truth，并在附录 C 讨论两估计器偏差方向；但**没有任何一处独立校准 verifier 自身的错误率**。作者的自述 caveat 是"hypothesis may not generalize beyond a specific prompt setup"（§6），并未回应上述循环。→ 批评存活，构成本文最强单一弱点。
- 其它（次要）：A4 memoryless 假设排除有状态/对话式目标（作者称静态黑盒满足，论文范围内部分回应）；power 用"真发现数"作 proxy 而真效应通常无法枚举（作者明确说明并接受该 proxy）；FDR 保证针对预先固定的假设类 $\mathbb H$ 与验证协议，换 prompt 设置的迁移留作 future work。

## 6. 个人体会

- 这是把**经典统计学（e-values / FDR / sequential testing）嫁接到 LLM 评估**的范例：当"发现"能被写成假设，可靠性就可被数学化，而不是靠人工感觉。这种"把一个软问题形式化到可证伪"的做法本身比 DISCO 的具体算法更值得学。
- 最妙的一手是 $K_{obs}$ 自适应：不是去调阈值，而是发现"固定假设数上界"才是 power 的真正瓶颈，并用条件独立性把这个问题从统计层面消解掉。
- 最需要警惕的也是它暴露的元问题：**当评估者与被评估者都是 LLM，所谓"客观指标"可能只是另一层模型判断**。工程落地时，独立校准（人工金标子集、跨模型复核）不能省——否则 FDR 数字再漂亮也只是在自证。
