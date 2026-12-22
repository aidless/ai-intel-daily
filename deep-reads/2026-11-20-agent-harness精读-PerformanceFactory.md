# 精读 · OpenAI Performance Factory（Codex 驱动的性能调查闭环）

- **来源**：https://openai.com/index/how-openai-performance-factory-keeps-chatgpt-fast/ — *How OpenAI's Performance Factory keeps ChatGPT fast*（OpenAI 官方工程博客，2026-11-19；作者 Okay Zed、Cyrus Forbes；正文 25,036 字符已全文读完）
- **一句话结论**：把「性能事故调查」做成**状态机 + 派发循环 + 云端 Codex + 事件订阅**四件套后，三个月跑出 **1,700+ 次调查、600+ 例根因定位**（≈17 次/天），但**人工复核 100 条根因建议只有 70% 判准确**、修复合入仍 100% 靠人——这篇的真正价值不是「agent 能查性能」，而是它公开了**质量门怎么摆**（对抗复核、去泄题的 incident 回放、交接质量 backtest、把重复失败转成 self-repair）。

## 关键证据与数字

| 数字 | 含义 | 出处 |
|---|---|---|
| **1,700+** 次调查、**600+** 例根因定位、just over three months | 体量与墙钟；1700/100 天 ≈ **17 次/天**（此比值是我按三个月推算，原文未直接给日均） | 正文开篇 |
| **70%** 准确 / **30%** 需细化或未坐实因果 | 人工复核 **100** 条根因建议的判分 | "How we check the work" 段 |
| **30+** | Codex 之前团队累积的性能工具数（tooling 底座，不是 agent 产出） | 同上 |
| 状态 4 个：needs investigation → root caused → fix proposed → resolved | task service 里 `config.toml` 定义的状态与允许转移 | "The task service" 段 |
| UI 阶段 6 个：Detected / Find root cause / Propose fix / Review & deploy / Verify recovery / Resolved | 面向工程师的展示粒度（比状态机细，便于人挑插入点） | 同上 |

**四件套（机制层）**：
1. **task service**：`config.toml` 声明状态、允许的状态转移、以及**哪些步骤必须有人**；每个状态的作业指导写成 Markdown prompt（`work/implementing.md`、`work/reviewing.md` 等）——即「流程是配置 + 文档，不是代码」。
2. **dispatch loop**：轮询处于 ready 状态的任务，为每个任务拉起一次 Codex turn（turn 之间不保留对话，状态全在 task 上）。
3. **云端 Codex**：以**服务身份**运行、权限可 scope；可读代码库、指标、日志、trace、CPU profile、memory snapshot——这是「agent 能自己取证」的前提。
4. **subscriptions**：PR 评论、CI 失败、部署完成等事件唤醒 agent，**不空转轮询**。

**质量门（本文最可抄的部分）**：
- **对抗复核**：根因建议由**另一个独立 Codex session** 尝试反证。原文案例：agent 把图片下载失败归因到图片服务，reviewer 发现「负责定位文件的内部服务已恢复、而图片请求仍失败」→ 重新开案。这是「用反证代替自评」的落地形态。
- **调查质量 eval**：把历史 incident 回放成用例，并**主动剥离泄题细节**——禁止 agent 使用 saved memories、读 incident writeup、看 previous runs；事后还要**检查 transcript 是否被剧透**。评分拆成「何时开始 / 影响多大 / 哪些请求受影响」三问，且**时间判对与归因判对分开计分**（避免「时间蒙对但归因错」拿满分）。
- **交接质量 eval**：用已保存的 task 快照做 backtest，由**独立 grader** 判断「不熟悉这套系统的工程师能否看懂、图表是否保留、下一步是否有证据支撑」——把「写给人的结论」也变成可回归的产物。
- **修复比找根因更难**：agent 提 PR、工程师 review merge；提案常「过复杂或引入新问题」，因此对 **fix 也加了对抗复核**；正在建「agent 提案 vs 工程师最终合入」的差异 eval + 合成性能测试让 agent 自查。

**self-repair 闭环**：每日跑一个 agent 扫最近 run 的 message/log 找 tool failure 与 access error；**同一工具错误阻塞多个调查时自动开 task 修**；合入后用 eval 验证 agent 能否越过原阻塞点。这是「把 agent 的失败变成 agent 的任务」的完整回路。

**下一步（原文自述）**：无告警的主动发现（比对 CPU/memory profile 批次、heap dump、跨 release 的 trace）、把已知信号编码成常规 workflow（例：service rightsizing skill 查过度副本）、探索**低风险改动无人在环**上线。

## 可抄要点
1. **流程写成配置 + Markdown，不写进代码**：状态、允许转移、「哪步必须有人」三者进 `config.toml`；每个状态的作业指导是独立 md 文件——改流程不改调度器。
2. **turn 之间不保留对话，状态全外置到 task**：每次 dispatch 都是冷启动读 task，天然支持重试、换模型、换人接续。
3. **事件订阅取代空转**：PR 评论 / CI 失败 / 部署完成唤醒 agent，把「等待」的成本压到零。
4. **根因必须过对抗复核**：让独立 session 去**反证**，而不是让同一个 session 自评；复核结论要能「重新开案」。
5. **eval 要防泄题**：禁用 saved memory / incident writeup / previous runs，并且在 eval 后检查 transcript 是否被剧透——否则回放测试只会测出「它读过答案」。
6. **把「时间对」和「归因对」分开打分**：合成一个分数会让两类错误互相掩盖。
7. **交接物也是产物**：图表保不保留、下一步有无证据支撑，交给独立 grader 判，别靠作者自觉。
8. **重复失败 → self-repair task**：扫日志找「同一工具错误阻塞多个调查」，自动开 task，修完用 eval 验证阻塞点是否真被越过。
9. **保护工程师注意力**：关联重复 incident、按估计影响排序，是这套系统明确的设计目标之一。

## 局限
- **没有成本数字**：全篇不给单次调查的 token/美元成本，也不给端到端时延；1,700 次调查的总开销无法从文中复算。
- **没有误报率**：600+ 根因里 30% 需细化/未坐实，但「开案了多少、其中多少是误报」未披露；因此无法判断这套系统的**告警信噪比**。
- **70% 的样本口径是「人工复核的 100 条」**，非随机抽样说明未给，不能直接当总体准确率引用。
- **修复合入 0 自动化**：所谓「agent 修 bug」止步于提 PR；「低风险改动无人在环」仍写在 next steps，不是已实现能力。
- **组织前提不可移植**：服务身份、scope 权限、指标/trace/profile 的统一可读，是 OpenAI 内部基础设施的函数；搬到没有统一可观测性的团队，四件套只能落地前两件。
- 自述体文章，无对照实验：无法判断「1,700 次调查」相对人工基线省了多少人时。
