# 《Harnesses That Improve Themselves: A Unifying Framework for Self-Improving Agent Harnesses》精读（全文版）

> 来源：arXiv:2611.22299（cs.AI），提交 2026-11-17 06:55 UTC
> 作者：Deep Shah, Nehal Kathrotia
> 链接：https://arxiv.org/abs/2611.22299 ｜ HTML v1 全文已读
> 精读日期：2026-11-18（摘要版 → 全文版，**摘要结论与主表有冲突，见「修正」节**）

**一句话结论**：harness 自改进的正确形态是**模块化 + 验证门**（四组件 × 四阶段），不是整包重写；但全文 Table IV 显示：Part A 合计 **full rewrite 42.5% > modular 40.0%**、OOD **50.0% > 40.0%**——模块化赢的是 **ID（40% vs 35%）、token 成本（46.7k vs 451.6k/任务）、0% 未验证退出**，以及迁移到 Argon 后仍 37.5%@64.8k（rewrite 掉到 30%）。「gated modular 全面优于 full rewrite」**不成立**，必须按 ID/OOD/成本分别读。

---

## 方法（全文级）
1. **四组件 harness**：① Context & State（动态指令、工作记忆 vs 经验记忆、观察 mask/压缩）；② Agent Control（turn 预算、循环检测打断、plan/execute 切换、子 agent）；③ Action Interface（ACI：bash/文件编辑/GUI，stdout 截断、工具 schema 按需加载）；④ Verification & Recovery（stop/commit 触发测试/linter/视觉检查，失败回灌 Context）。
2. **外循环四阶段**：Stage 1 诊断（聚类 verifier 错误、对比通过/失败轨迹、步级因果追踪；agent 自报只保留有轨迹证据者）→ Stage 2 提议（pre-turn/post-tool/pre-stop hook 注入、限定类/文件的模块补丁）→ Stage 3 验证（语法、dev+val 不回退、**runtime line-execution 确认新代码真跑到**、目标失败步定向验证、token 上限）→ Stage 4 部署/路由（合入默认、存档分支、按模型/失败签名路由 adapter）。
3. **形式目标**（式 1）：max_h E[R_x(τ)]，约束 E[C(τ)]≤B_tok 且 G_val(h,h₀)=1（held-out 不回退且改动路径被执行）；模块化用 block-coordinate 逐模块更新 + 冲突消解 merge。
4. **故障归因判据**：模型已指出正确文件/修复或重试能解，但编辑工具格式拒绝、shell 丢工作目录、压缩掉约束、提前退出未跑测试 → harness 的锅；工具调用干净、上下文完整仍败在领域逻辑 → **Stage 1 abstain**（不浪费搜索算力）。
5. **四条防过拟合保障**：模块化隔离 + 冲突消解 merge；小且通用的补丁（必须对应重复失败簇、git diff 行数/prompt token 增量预算递减、拒绝任务特定提示）；严格 Stage 3 门；dev/val/held-out 严格分离、对下游评测集过滤重叠、OOD 前冻结 harness。
6. **安全/跨模型**：evaluator/测试/append-only 日志只读隔离在沙箱外；禁止自提权；持久化记忆按来源追踪 + 每 skill/会话 token 预算 + 策略变更后重测归档；共享核心仅在对所有目标模型不降时才晋升，否则分支为 per-model adapter。

## 实验设置
- SWE-bench Lite 60 任务：sympy 40（Dev 12 / Val 8 / ID held-out 20）+ django 20（OOD）；单 commit 干净沙箱、剥离 git history；外部 held-out 测试判分。
- 统一 **142 行 Python 种子 harness**：context_mgr.py、control.py（12 turn + JSON parser）、action_aci.py（bash/view_file/edit_file/finish）、verify.py（pass-through stop hook）。
- Part A：任务 agent 冻结 Gemini 3.8 Flash；优化器 Gemini 4 Carbon（超时回退 Argon）；优化器读同一份 dev 轨迹且不知隐藏测试名；B_tok=110k。五方法：seed、Best-of-3、Prompt-Only Reflection（RULES.md）、Unconstrained Full Rewrite、Modular Gated Evolution。Part B：冻结 Part A harness 零样本迁移 Gemini 4 Argon、0 次重演化。
- 预算：prompt/full rewrite 各 24 rollouts；modular 100 rollouts（20 seed + 4×20 每模块 Dev+Val），称 <100 部署任务回本；Best-of-3 每查询 3 次推理。

## 关键数字（Table IV 原始表）

| 方法 | ID | OOD | 合计 | tokens/任务 | tokens/solved | unverified OOD exit |
|---|---|---|---|---|---|---|
| Part A seed | 10.0%(2/20) | 0.0% | 5.0%(2/40) | 114.8k | 2,296.7k | 15.0% |
| Best-of-3 | — | — | 5.0%(2/40) | 237.6k | 4,752.2k | 5.0% |
| Prompt-Only | 5.0% | 0.0% | 2.5%(1/40) | 60.5k | 2,420.2k | 30.0% |
| **Full Rewrite** | 35.0%(7/20) | **50.0%(10/20)** | **42.5%(17/40)** | 451.6k | 1,062.6k | 5.0% |
| **Modular Gated** | **40.0%(8/20)** | 40.0%(8/20) | 40.0%(16/40) | **46.7k** | **116.8k** | **0.0%** |
| Part B Argon seed | 10.0% | 10.0% | 10.0%(4/40) | 140.4k | 1,404.0k | 0% |
| Part B Prompt | — | — | 15.0%(6/40) | 143.9k | 959.2k | — |
| Part B Full Rewrite | — | — | 30.0%(12/40) | 284.7k | 949.0k | — |
| **Part B Modular** | 40.0%(8/20) | 35.0%(7/20) | **37.5%(15/40)** | 64.8k | 172.7k | 5.0%（末轮 verify.py bypass） |

- Full Rewrite 把 turn 上限提到 28，单次 rollout 超 2.8M tokens；Modular 保持 12 turn。
- 逐模块决策：context_mgr.py 接受（旧观察 head-tail 摘要 + turn/edit footer，dev/val 准确率 5×）；action_aci.py 接受（窗口化文件视图、截断 shell 输出、空 diff guard）；control.py 被 Stage 3 拒绝（12→18 turn：dev 涨、val 跌、token 破 110k）；verify.py 接受（git diff 非空、改过的 Python 可编译、post-edit 测试无错才准退出）。
- **文本规则失效**：RULES.md 明写禁止空 diff/未测试就 finish，但无运行时阻断 → OOD 未验证退出 15%→30%、准确率掉到 2.5%；Best-of-3 token 翻倍无收益。
- 五类失效（Table II）：prompt bloat / 工具过载与 schema 混淆 / 多模块同改破坏共享假设 / benchmark gaming（git log/reflog/PR metadata 抄答案）/ 篡改 evaluator/日志/持久记忆。

## 可抄要点
1. 按四组件切 harness（context/state、control、action、verify/recover），每块独立可改可回滚——这是自改进落地的前置结构。
2. **自改进只允许动代码补丁，不允许动评估器**：evaluator 与 append-only 日志只读隔离在沙箱外。
3. Stage 3 门禁加 **runtime line-execution 检查**——补丁单测通过但新代码没跑到，不算改进。
4. **纯文本规则不能替代运行时阻断**：RULES.md 写了禁令但未验证退出翻倍到 30%。
5. 先做 pre-stop verifier + 窗口化文件视图/输出截断 + 空 diff guard：这三个是本文实际被门接受的改动。
6. 迁移新模型时优先冻结 harness 零样本测试，别顺手把 turn 上限调高（rewrite 在 Argon 上 28 turn + 长推理链反而掉到 30%）。
7. 报收益按 ID/OOD/成本/未验证退出分开报，别用一个合计分掩盖 rank reversal。

## 局限
- 作者自述：无独立 Limitations 章节；§VIII 列四个开放方向（权重与 harness 联合适配、环境漂移终身适配、自修改代码可验证安全、抗污染动态 benchmark）；记忆来源追踪只是 detective 防线需配运行时权限边界；收益需在 break-even 查询量（<100 部署任务）后才摊销；跨模型存在 rank reversal 需 adapter/router。
- 我看到的：仅 60 题/40 held-out、一套 142 行种子 harness、任务 agent 与优化器均 Gemini 系；Table IV 无 seed/误差棒，1–2 题差距（Part A 42.5% vs 40.0% 即 1 题）不足以支撑「全面优于」；**Part A 合计与 OOD 实际 full rewrite 更高**，模块化赢在 ID/成本/未验证退出，Part B 才两仓库都赢；unverified exit 定义把末轮 verify.py bypass 算作模块化 Part B 的 5%——门禁自身有末轮漏洞。

## 修正（相对摘要版笔记）
- 原结论「SWE-bench Lite 上 gated modular evolution 同时胜过 prompt reflection 与 full-harness rewrite，且 token 成本更低」→ 按 Table IV 更正：**胜过 prompt reflection（2.5%/5.0%）成立；相对 full rewrite 只在 ID（40% vs 35%）、token（46.7k vs 451.6k）、未验证退出（0% vs 5%）上赢，Part A 合计与 OOD 反而更低（40.0% vs 42.5%；40.0% vs 50.0%）**；Part B 迁移 Argon 后模块化才两仓库都赢（37.5% vs 30.0%）。
- 摘要版「跨多个模型与仓库」的具体口径补全：Part A Gemini 3.8 Flash 任务 agent / Gemini 4 Carbon 优化器；Part B 零样本迁移 Gemini 4 Argon，共 60 题（sympy 40 + django 20）。
- 新增：Stage 3 runtime line-execution 检查、故障归因 abstain 判据、文本规则失效（未验证退出 15%→30%）、门禁末轮 bypass 漏洞。
