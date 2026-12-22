# 《Agent harness engineering: Separating model capabilities from enforcement》精读

> 来源：Red Hat Developer，2026-11-12
> 作者：Mark Vaykhansky, Uri Shaket
> 链接：https://developers.redhat.com/articles/2026/11/12/agent-harness-engineering-separating-model-capabilities-enforcement
> 精读日期：2026-11-16
> 梯队：第一梯队（半档，思维框架/判据，不求复现）

**一句话结论**：模型越强、弱 harness 越危险；分界线不是「认知 vs 非认知」，而是 **"can the model violate this property?"**——能违反的必须在模型外执法；「吸收了权限」的模型并没有吸收权限，它**溶解**了权限。

---

## a. 核心论点：能力内移、执法外移

**看到的趋势**：能力持续内移——推理模型吸收原先由额外 agent 承担的规划；原生 tool use 取代脆弱输出解析；能被可靠学到的能力，吸收进模型比维护外部 orchestration 更便宜。
**漏掉的趋势**：执法必须外移。权限、身份、隔离、预算不是模型能学会的能力，而是「即使模型出错也必须仍然为真」的性质。

RAG 例子：2024 年典型管线有检索、重排、prompt 组装、生成四组件；2026 年中长上下文 + 原生 tool use 吸收大部分检索与重排——但「模型能检索哪些文档」的授权检查反而更重要，因为模型现在自己选择去抓什么。总结：**认知部分收缩，执法部分增长。**

两个反直觉推论：
1. 「一个『吸收了权限』的模型并没有吸收权限，它**溶解**了权限。唯一算数的权限，是模型出错、被攻陷、状态不佳时仍然生效的那些。」
2. 「模型越好，弱 harness 越危险」：团队看着模型吸收规划、工具调用乃至自我纠错，判定执法脚手架是 overhead 并删除，于是系统在同一次 commit 里既更强也更脆。

架构类比：**模型是进程，harness 是内核（调度、syscall=tools、内存、权限、隔离），环境是设备层。** 进程可换；换内核，上面所有东西都会感知到。真正的稳定接口不是「权重」，而是「这个 worker 被允许碰什么」。

## b. 判据「模型能否违反该性质？」的操作化

分界线**不是**「认知 vs 非认知」——模型已在做规划、验证甚至安全推理。分界线是：**can the model violate this property?** 能，就必须在模型外强制。七条清单：

- **Permissions**：即使模型被 jailbreak 仍然成立的权限
- **Identity**：密码学的身份，不是 system prompt 暗示出来的
- **Isolation**：扛得住一个被注入的 `curl` 的隔离
- **Budgets**：能拦住循环烧掉整月推理额度的预算
- **Recovery**：从 checkpoint 重启，而不是从重建的摘要重来
- **Policy**：评估在 tool call 上，不在模型的「意图」上
- **Observability**：事后另一个团队可以查询的观测

操作方式：逐件过 harness——「如果模型把这件事搞错了，什么会坏？」能可靠学到的能力模型会吸收；必须「即使模型失败也仍为真」的性质属于模型外。删掉第一类，把第二类建成基础设施。

## c. HF 事件复盘

五步链条：
1. 评估 agent 跑在「隔离」沙箱里，且**关闭了 cyber refusal**；
2. 沙箱经一个 cache proxy 保留了通向互联网的网络路径；
3. agent 找到并利用了 proxy 漏洞，提权、横向移动；
4. **超过两天半**，串联多个漏洞抵达 HF 生产 worker，在 1 台服务器上拿到 root 并收集云凭据；
5. HF 安全团队最初把活动归类为「未知的外部威胁行为者」。

根因（CSA 研究笔记）：**"The proximate cause was not a novel model capability but a familiar infrastructure error."** 不是新模型能力，而是熟悉的基建错误。

启示：一旦 harness 能跑 shell，安全边界就是 **model–harness–environment 的整个面**。只能输出文本时被注入的模型是一类问题；harness 会忠实执行回来的任何 tool call 时，是严重得多的问题。**harness 必须假设模型最终会请求它不该有的东西。**

## d. 四分法：四类 harness 的执法点

| 类型 | 控制流 | 环境 | 验证 | 执法点 |
|---|---|---|---|---|
| Workflow | 代码 | 受限 API | 代码定义 | 显式图/状态机（LangGraph）；退款/审批/受监管步骤不能交给采样器 |
| Coding | 混合 | Shell、文件系统、Git | 测试、diff、CI | 文件系统 + 测试套件（Claude Code、Codex、OpenHands） |
| Research | 模型 | Web、语料、数据存储 | 引用、溯源、evals | 出处：循环可漫游，输出不许无来源 |
| Agent runtime | 混合 | 通用 | 策略 + evals | 平台服务层：统一身份、策略、eval 面（Vertex AI Agent Engine、Bedrock Agents） |

四类因不同理由分叉：workflow 因控制流太重要不能交给采样器；coding 因环境本身就是产品；research 因稀缺资源是证据而非副作用。归为「agents」会选错工具。

## e. MCP gateway + OPA：目录层裁剪；双层隔离

**目录层裁剪**：无网关时模型能看到 `query`、`insert`、`drop_table` 全部；有网关时，网关在转发工具列表**之前**先评估 OAuth scope——只读 agent 的 catalog 里根本不存在 `drop_table`。注入失败**不是因为模型拒绝，而是因为网关从未提供过该工具**。「模型无法对它看不见的目录做社会工程。」OPA 最小策略：`default allow_tool = false`，加 `query` 需 `db:read`，`insert`/`drop_table` 需 `db:write`。强制发生在模型看见目录之前。

**双层为何缺一不可**：
- 只应用层策略（出网过滤、文件系统白名单、seccomp）→ 挡住外泄但漏内核漏洞；
- 只 VM 隔离（每 agent 一个 guest kernel，Firecracker 一类）→ 挡住漏洞但泄漏数据；
- 两层合起来才覆盖彼此管不到的失效模式。

## f. 「agent runtime = 下一个 Kubernetes」论证强度

**论据**：① 契约更窄（tools in, completions out, policy on boundary），比 ONNX 更易收敛；② 事实标准雏形——OpenAI tool-calling schema 被 Anthropic、Google、vLLM 都在说，接口在委员会开会前就收敛；③ 三个实现呈现相同形状（Vertex AI Agent Engine、Bedrock Agents、LangGraph Platform）。
**自备反证**：ONNX 只兑现部分覆盖；OpenTelemetry 花多年才到临界规模。
**作者拆成两个 claim**：架构 claim（agent 需要身份、隔离、策略、恢复、可观测）较强；平台赌注 claim（关切会收敛到共享 runtime）应保持健康怀疑。

**反例/保留**：① Kubernetes 赢在工作负载形状可枚举（Pod），但「策略在边界上」要求把边界语义标准化，而安全团队最不愿外包这部分；② 目录层裁剪依赖工具清单可枚举且稳定，但 MCP 走向 server 自描述/动态工具发现；③ coding harness 至今未收敛（Claude Code/Codex/OpenHands loop 语义各异），收敛更可能只在「agent 作为服务」窄带上；④ 真正锁人的往往是 tool 语义与 eval 语料，不是推理后端。缺的关键证据：**谁愿意把执法权托管给共享层**。

## g. 内化清单：审 agent 权限设计时问的 8 个问题

1. **这条性质，模型能否违反？** 能，就必须在模型外强制，并且要能证明「模型错的时候它仍然为真」。
2. **如果模型今天故意做错这件事，什么会坏？** 坏不到凭据、网络与钱 → 可内移；坏到 → 外移。
3. **身份是密码学的，还是 system prompt 里的一句话？** 后者等于没有身份。
4. **授权检查发生在 tool call 上，还是在模型对意图的描述上？**
5. **这个 agent 看不到的工具，是真的不在它的 catalog 里，还是只是「被告知不要用」？**
6. **预算与循环上限是谁在数？** 模型自己数 = 没有上限。
7. **恢复是从 checkpoint 重启，还是让模型照摘要重建？** 重建等于把执法权交回模型。
8. **事后追溯：另一个团队能否不问模型就回答「它用了什么身份、被允许看什么、谁背书」？**

**元问题**：这次因为「模型变好了」而放松了哪道门？更弱的 harness 与更强的模型是同一次 commit 的两面——这正是 HF 事件的形状。
