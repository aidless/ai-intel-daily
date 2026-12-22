# 《Advancing computer-use agents for healthcare teams》精读

> 来源：OpenAI 官方博客，2026-11-16
> 作者：OpenAI（署名 OpenAI）
> 链接：https://openai.com/index/advancing-computer-use-for-healthcare-teams/
> 精读日期：2026-11-17
> 梯队：第一梯队（computer-use agent 从 demo 走向受监管行业的一次完整披露：安全数字 + 审计结构 + 开源套件）

**一句话结论**：OpenAI 第一次给 computer-use agent 在真实高危行业（医疗）给出可复算的安全/成本数字（99% 临床安全、$0.085/任务），并把「可治理性」做成一等公民（审批、审计日志、人审闭环、开源 Agent Kit）——这套结构对所有要把 computer-use 落进生产的人是直接模板。

---

## 关键证据与数字（可复算）
- **临床安全**：GPT-6 Astra 跑 clinicians 的 EHR inbox 任务（任务形态由 physician 输入塑造）。reviewer 检查模型动作+产出的 notes/orders/患者消息：**325 个复核任务中 99% 评为安全**（判据：不准确/遗漏/动作是否可能致患者伤害）。
- **有用性**：physicians 5 分制打分，**646 次评估中 93% 选 very/extremely helpful**。
- **行政流成本**：Stanford 独立基准 [HealthAdminBench](https://som-shahlab.github.io/health-admin-bench-website/)（prior auth/申诉/器械订单）：Astra 94.3% rubric 分；GPT-6 Luna 91.8% 但**每任务 $0.085（比 Astra 便宜 98%）**。两者均 max reasoning effort。
- **示例任务**（儿童布洛芬剂量）：模型读访视记录+影像，产出「未发送的家长回复草稿 + 未签署的文档 note」——**两个「未」是设计**：草稿不直接发给患者、note 不直接签署，全部等人审。
- **生产案例数字**：CVS Health 一个 production workflow 一个周末清掉数月积压的文档发送；另一个流程每天处理数万次 consults 的系统步骤。Cigna 从概念到部署 <8 周（此前 case manager 要跨 10+ 个系统收集上下文）。

## 可抄要点（工程实践）
1. **Computer-use 落地的标配四件套**（多家做法收敛）：
   - 审批流：高风险动作（提交/发送/下单）前 agent 停下等人确认（Ambience：record 模糊时停下问 clinician，批准后才 submit）；
   - 审计：截图 + 动作记录逐步留痕（CVS 用它验证应用状态）；
   - 权限收敛：限定 agent 能碰的应用/环境，只给任务所需最小集；
   - 数据边界：明示「生产数据不训练基础模型」+ HIPAA 走 BAA。
2. **「未发送草稿 + 未签署 note」模式**：agent 产出一律以 draft/unsigned 状态落库，把「生效」这一步留给有执照的人——是高危行业 agent 的通用交互契约。
3. **成本分层读法**：同基准上贵模型 +2.5pt（94.3 vs 91.8），便宜模型 -98% 成本；高吞吐行政流用便宜模型 + max reasoning effort 是当前性价比点。
4. **开源件**：CVS 的 [cua-agent-kit](https://github.com/cvs-health/cua-agent-kit)（OpenAI Agents SDK 构建）把「验证检查+人审」打包成可复用流程，值得拉下来看结构。

## 局限
- 325/646 的评估样本量与 reviewer 构成、任务难度分布未披露原文细节（链接未给评估协议全文）。
- HealthAdminBench 是 Stanford 做的，但 OpenAI 自选模型档位与 effort，公平性口径以 OpenAI 披露为准。
- 「99% safe」的判据是 reviewer 主评（可能致伤害与否），不是硬性事故率；无失败案例分型。
- Astra/Luna 的模型卡、定价页未随文披露（未验证）。
