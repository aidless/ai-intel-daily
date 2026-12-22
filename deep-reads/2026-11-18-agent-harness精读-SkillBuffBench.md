# arXiv 精读 · SkillBuffBench（2611.22017）

- **来源**：https://arxiv.org/abs/2611.22017 — *SkillBuffBench: Measuring What Agent Skills Contribute across Harnesses, Models, Skill Access Modes and Memory*（2026-11-16；HTML 全文已读）
- **一句话结论**：这是一篇**评测协议设计论文，当前版本刻意不报结果**（"evaluation is in progress"，living document）；它的价值是把「Skill 有没有用」拆成 none / curated / auto-from-library 三条件，并把记忆与 harness 作为显式交叉因子——「精选 Skill」只是上界，部署态的「从库里自动选对 Skill」成本必须单独计。

## 关键证据与数字
| 数字/设计 | 含义 | 出处 |
|---|---|---|
| 3 Skill 条件 × 2 记忆模式 × 4 harness × 11 模型 × 3 重复 | 全因子配对设计 | §2.1 表 1、§3 表 5 |
| 4 题 / 2 领域 | 材料（SIMS 氧示踪扩散、XRD 物相鉴定与晶胞精修）+ 生物（调控靶点排序、3D 显微球体结构） | §2 |
| Ginkley / Codex / Claude Code / OpenCode | 四个 harness | 表 2 |
| 11 模型 | Claude Fable 5.2、Opus 5.5、Gemini 4 Argon、3.8 Flash、GPT-6 Astra、6.1 Sol、DeepSeek-V4-Pro、Qwen3.8、Kimi K3.1 Pro、GLM-5.3、MiniMax-M3 | 表 5 |
| 推算 3,168 runs（M0=1,584） | **按因子水平重算，非论文报数**（HTML 中公式数字渲染为空） | §2.8 |
| 87 题 / 18 配置 / +16.6pp / 13 题变差 | 前作 SkillsBench 结果，**不是本文结果** | §1 第 173–180 行 |
| 成绩/CI | **本版未取到**：作者明确无结果表 | 摘要第 69–76 行、§1 "Status of this version" |

**协议要点**：
- A 条件（auto）把「选对 Skill」的成本算进去；S 条件（curated）是上界；三条件 task prompt 完全相同且不提任何 Skill；Skill 不得含任务特定输出/路径/常量（§2.3）。
- M0 记忆隔离五规则：新临时工作区、不续 session、不共享历史/缓存/记忆命名空间、关记忆或给新命名空间、只收产物不回写；API 凭据可复用（§2.4）。
- 工具集属于任务而非 harness，所有 harness 映射到同一工具入口；默认禁外网，仅白名单开放任务声明的服务（§2.5）。
- 指标：确定性 verifier 输出 [0,1] 连续分 + 任务阈值；宏平均、绝对/归一化增益、任务级配对 bootstrap 95% CI、pass^k/pass@k、成本/token/轮次/墙钟单列、8 类失败诊断（§2.9–2.11）。

## 可抄要点
1. 三条件 none / curated / auto-from-library 可直接复用到任何「工具/技能/插件是否有用」评测，差值即「发现成本」。
2. 记忆作为显式因子 + 五条隔离规则，是重复 run 独立性存疑时的标准做法。
3. 工具集绑定任务、harness 做等价映射，避免「harness 自带工具多所以显得不需要 Skill」的混淆。
4. 连续 verifier + 配对 bootstrap + pass^k/pass@k + 成本四件套，比单一均值更适合 3 重复的贵实验。

## 局限
- 作者自述：评估进行中、题量滚动增加、Skill 正文因归属不公开；本版无结果、无讨论节。
- 我看到的：只有 4 题，n=4 的任务级 bootstrap 极粗；模型池 "now 11" 随版本变动，跨版本分数不可直接比；3 重复下即便有 CI 也脆弱。
