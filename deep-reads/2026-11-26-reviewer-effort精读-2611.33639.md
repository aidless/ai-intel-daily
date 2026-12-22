# 精读：AI code reviewer 要多少 effort 才够——没有一个档位是强 gate（arXiv 2611.33639）

> **来源**：How Much Effort Does an AI Code Reviewer Need? Evidence from Claude 5.5 Models on Plausible-but-Wrong Patches（2026-11-25 02:07 UTC，cs.AI/cs.LG）
> **链接**：https://arxiv.org/abs/2611.33639
> **核验**：号-题一致已核（`id_list` HTTP 200，title/published 匹配）；全文 HTML 已抓（`/tmp/full_33639.txt`，99,293 字符）；下列数字在 §4.2 RQ1、Table 3、RQ6 编码节、Threats、Conclusion 逐条命中
> **精读深度**：全文精读（方法 / RQ1–RQ6 结果 / Table 3 成本表 / 效度威胁 / 结论）

## 一句话结论

在 **90 个 plausible-but-wrong 的 Django patch**（strengthened SWE-ABS 判 **55 错、35 对**）上，Claude Opus/Sonnet/Haiku 5.5 三档 effort **没有一档能当强 gate**——false success 从 **.45 到 .78**，最好的一档仍放行 **45%** 的错 patch；真正可用的是**降档换钱**，而且只在 Opus 上成立：**medium 对 high 非劣**（差 **.018**，95% CI **[−.065, .108]**），成本省 **20%**（未达预注册的 30% 门槛）。

## 一句话背景

把 AI code reviewer 当"合并前最后一道闸"是很多 agent 流水线的默认设定，但"reviewer 会不会漏过看起来对、其实错的 patch"（false success）此前没有按 **effort 档位 × 模型档位**做配对测量；同时 effort 越高越贵，所以真正的问题是"**多花的那部分钱买到多少漏检率下降**"。

## 实验设置

| 维度 | 内容 |
|---|---|
| 底板 | **90** 个 agent 写的 Django patch（来自 SWE-bench Verified），strengthened SWE-ABS 判 **55 wrong / 35 correct** |
| 模型/档位 | Claude **Opus 5.5**（**预注册**）、Sonnet 5.5 / Haiku 5.5（**探索性**，数据到齐后同假设复跑）；每模型 **low / medium / high** 三档 effort |
| 每档样本 | **n = 90 reviews per row**（Table 3）；Opus 三档另有 20 次 repeated review 用于测 flip rate |
| 环境 | 每 patch 独立 SWE-bench 容器（image digest 固定），Google Cloud VM；**$4 预算上限 + 60 分钟超时**（无一 review 触顶） |
| 成本 | 总花费约 **$50.69**；每模型 270 reviews 的成本：Opus **$23.30** / Sonnet **$8.77** / Haiku **$1.23** |
| 假设 | H1：high 的 false success 低于 low；H2（主）：medium 的 false success 不超过 high 15pp；H3：medium 每次 review 的几何平均成本至少比 high 低 30% |
| 标签效度 | 标签由书面规则在数据收集后修正（agent 提改、co-author 提改、第一作者裁定），**无独立评分者**；原标签与修正标签下**所有假设判定不变** |

## 关键证据与数字

| 现象 | 数字（可复算） |
|---|---|
| false success：high vs low | Opus **.45 vs .67**；Sonnet **.49 vs .65**；Haiku **.51 vs .78**（差异对 Opus/Haiku 有支持，Sonnet 未达 exact 检验阈值） |
| false alarm（正确 patch 被拒） | **.06 ~ .20**（九种设置）；两种错误**严重不对称**：放行的错 patch 远多于拒掉的对 patch |
| 档位中段 | Opus medium **.47**（26/55），high **.45**（25/55）；Opus **medium→high 几乎无增益**（"low→medium 买到 Opus 大部分增益"） |
| 非劣与成本 | Opus medium 对 high 差 **.018**，95% CI **[−.065, .108]**，便宜 **20%**（H3 预注册 30% **未达**）；Sonnet / Haiku medium 便宜 **39% / 51%** 但**非劣不成立** |
| 谁最准 / 谁最便宜 | 与标签一致性最好的是 Opus medium/high；Haiku high 每次 review 成本约为 Opus medium 的 **8%**，但精度差距"数据无法分辨" |
| 跨设置基准 | 以 Opus medium 为参照，其他模型档位的非劣下界从 **−.51 到 −.23**，**无一达到 15pp 非劣** |
| 近价替代 | Sonnet high 每次 **$0.0470**（Opus medium **$0.0946** 的一半），J 差 **−.047**（未达非劣） |
| effort 的机制 | medium→high：Opus 91%、Sonnet 98%、Haiku 97% 的 patch 产出更多 token，配对中位增量 **693 / 829.5 / 3,445.5** tokens；Haiku 变化最大 |
| 采纳但描述缺陷 | **290** 个"接受了错 patch"的 review 中，**111** 个在反馈里点名了被测试的缺陷、另有**64**个部分点名；**163** 个提到具体功能顾虑却仍 pass、**21** 个只 hedge、**106** 个完全没提 → 失败常在"**判它不重要**"而非"**没看见**" |
| 记忆没帮上忙 | Opus（唯一测 recall 的模型）在"完全记得 fix"的 issue 上，错 patch 被接受得更**频繁**（各 effort 均如此）；探索性关联 |
| 加强测试的挑错率 | SWE-ABS 论文报告其强测试拒掉 top-30 agent 的 **19.78%** 通过 patch；本文按发布 verdict 统计为 **1,162 / 6,973 = 18.6%** |
| 标签敏感性 | 三块被替换的 patch 换回后：Opus 三档 **.673 / .491 / .473**，Sonnet **.655 / .600 / .491**，Haiku **.782 / .636 / .527**，判定不变；把 15 个 malformed verdict 计为 acceptance 亦不改判定 |

## 可抄要点

1. **把 reviewer 定位成"建议器"而不是"闸"**：任何档位都放行 ≥45% 的 plausible-but-wrong patch；要么上游配**可执行验证**（测试/复现），要么下游必须有人。这与同日的 over-edit 论文互补——那里的"剪枝重跑仍绿"才是硬判据。
2. **降档只在 Opus 上可交易**：medium 对 high 非劣 + 便宜 20%；Sonnet/Haiku 省 39%/51% 但非劣不成立。**不要跨模型套用"medium 就够"的结论**。
3. **便宜档不是"更差的 gate"而是"不同用途"**：Haiku high 成本约 Opus medium 的 8%，适合把"明显坏"的 patch 先筛掉；剩下的仍要给强档或人。
4. **"看到了却说没关系"是主要失效模式**（163/290 提到具体顾虑仍 pass）：prompt 里应要求 reviewer **对被测试行为之外的需求显式表态**（"issue 未要求该行为 → 接受"要写出来），否则模型把"测试过严"和"patch 错"混为一谈。
5. **报告口径**：false success **和** false alarm 必须同时报（该文 0.45–0.78 vs 0.06–0.20）；只报"拒掉了多少错 patch"会把"误拒好 patch"藏起来。

## 局限 / 未验证

- **标签不是 ground truth**：SWE-ABS 测试由官方 fix 派生、部分由模型生成；标签修正在看到 verdict **之后**进行（存在 discrepant analysis 偏倚风险，文中称已用"先定规则、双向修正、原标签同结论"缓解）；**无独立评分者**复核。
- **"pass"的定义有限**：prompt 只在功能性问题判 fail（详见 Threats），严格性无法度量。
- **样本与领域**：90 个 Django patch、单一语言与框架；**57% 的 wrong patch（55/90）**由 strengthened 测试判定，其中一部分可能"issue 并未要求该行为"，即 reviewer 的接受**可能站得住**——文中以 RQ4/RQ6 编码部分回应（"多数 false success 落在强测试要求、而 issue 可能未要求的错 patch 上"）。
- **成本口径**：$4/patch 预算与 60 分钟超时未触发，但总花费含 pilot / recall 测试 / 重复 review，**$50.69 不是"每 patch 生产成本"**。
- **模型档位选择是探索性的**：Sonnet/Haiku 的假设在数据到齐后才跑，属事后假设检验（文中明确标注 exploratory）。

## 与本机 agent 工程的关系

本工作区把"code review"当作交付前的一环（AGENTS.md 第 13/22/26 条、各类 report 的 `Ruling`），但没有量化"审阅者漏检率"。该文给出可移植的判据：**先造一个 55 wrong / 35 correct 的小底板**（可用本地失败 patch + 已验证修复构造），再用**配对**方式量 false success / false alarm 两边；结论若显示"每档都 ≥45% 漏检"，那么审查结论必须落成"建议"而非"放行"，且放行判据应来自**可执行验证**（测试、复现、终闸）。与本机 2026-11-25 日报 E1（compaction 授权）合看：**任何"最后一关"的可靠性都要用配对错/对样本量出来，不能靠"我用了最高档"**。
