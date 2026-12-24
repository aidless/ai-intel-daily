# AI 发展与 AI 工程情报日报 · 合集

> 每个 24 小时窗口扫一遍**一手信号**，产出「AI 发展 / AI 工程」两栏日报 + 1–3 篇精读笔记。
> 面向工程实践：只收能改变 agent 架构、成本或可靠性做法的东西，不做泛新闻。

## 这份仓库里有什么

| 产物 | 数量 | 规模 | 覆盖 |
|---|---:|---:|---|
| 情报日报 | **39 期** | 478,737 字 | 2026-11-17 → 2026-12-23（32 个自然日） |
| 精读笔记 | **109 篇** | 502,204 字 | 其中 46 篇是某期日报的配套精读 |
| 一手来源域名 | **88 个** | — | 链接出现最多的：`github.com`, `arxiv.org`, `openai.com`, `blog.google`, `anthropic.com` |

每期日报固定五段：**一句话结论 → 0 窗口与边界 → 一、AI 发展 → 二、AI 工程 → 三、GitHub 有价值项目 → 四、精读笔记索引**。

## 怎么读

- **只想看最新**：`daily/` 里日期最大的那期。
- **按时间翻**：[INDEX.md](INDEX.md)（39 期表格：日期 / 主题 / 字数 / 配套精读数）。
- **找某篇精读**：[DEEP-READS.md](DEEP-READS.md)（109 篇，`✓` 标记是日报配套）。
- **看方法论沉淀**：`daily/` 里标着「深研」的几期（11-26 / 11-30 / 12-02 / 12-03）是对日报生产流程本身的复盘。

## 方法（口径，可核）

1. **一手优先**：官方博客索引与 RSS、arXiv API、GitHub Repos/Releases/Search API、Hacker News Algolia API 直接实取；二手转述必须标「二手」。
2. **数字可复算**：星标、发布时间、页数、token 数都写清快照时间与取数接口，能对着 API 重跑。
3. **未验证必须标注**：抓不到原文的（超时、JS 渲染、需要登录）在日报开头的 `verification` 字段和「窗口与边界」里逐条写明——**缺证不等于已证**。
4. **精读骨架固定**：来源与链接 / 一句话结论 / 关键证据与数字 / 可抄要点 / 局限。

## 精读怎么选

优先选**能改变 agent 架构、成本或可靠性做法的一手材料**：harness 与上下文工程、工具与协议、评测与验证、成本账、事故与安全。论文类优先选有可复算数字、且有反证或边界声明的。

## 目录

```
daily/         39 期日报（文件名 = 日期）
deep-reads/    109 篇精读笔记
tools/         格式闸 lint_daily.py（带 --selftest）
.github/       CI：每次改动都跑自测 + 全量检查
INDEX.md       日报索引
DEEP-READS.md  精读索引
```

## 自动校验（CI）

每次 push/PR 都会跑 `python3 tools/lint_daily.py daily`，每期日报必须同时满足：

| 判据 | 说明 |
|---|---|
| `h1` | 有一级标题 |
| `window` | 写明时间窗口 |
| `disclose` | 披露未验证项 / 缺证 / 边界（抓不到就说抓不到） |
| `source` | 至少一条来源链接 |
| `number` | 至少一个可复算数字 |
| `reason` | **新期（2026-12-24 起）**披露必须写原因：`抓取失败(HTTP 码)` / `超时` / `JS 或登录墙` / `只看了二手` / `自报未复现`；只写「未验证」判红。旧期记 ⚠ 提醒，不改变退出码 |

`深研` 类复盘稿走另一套（`h1` / `conclusion` / `number`）——复盘本来就没有一手来源链接。

模板与「为什么是这几条」见 [TEMPLATE.md](TEMPLATE.md)。

另有一道**普查棘轮**：`python3 tools/unverified_census.py --dir daily --max-bare 0.45` —— 统计每期「未验证」标注的失败原因分布，要求「只写未验证、不写原因」的占比不超过 45%（当前 36.5%）。这个上限是**防恶化**而不是目标值：新期按 `reason` 判据补齐原因后，应逐步下调到 20%。

闸本身带 `--selftest` 与反证（把规则表清空后同一份坏样本会漏放），所以「CI 绿」不等于「闸有效」，两者要分别看。

**当前状态（2026-12-24 实测）**：CI **已跑通**——`lint-daily` 在 `workflow_dispatch` 与 push 上均 `success`
（自测 / 检查全部日报 / 未验证项普查棘轮 三步全绿）。此前 2026-12-22 曾因账号账单失败（`recent account payments
have failed or your spending limit needs to be increased`），账单处理完后自动恢复。

本地还有一层**不依赖 Actions** 的兜底：`core.hooksPath` 指向仓库内的 `.githooks/`，钩子随 clone 分发：

```bash
bash tools/install_hooks.sh            # 安装（设置 core.hooksPath=.githooks）
bash tools/install_hooks.sh --selftest # 端到端反证：删掉旧位置后真跑 git commit，坏文件必须被拦（5/5）
bash tools/install_hooks.sh --uninstall
```

## 说明

内容由本机的 DeepSeek Harness 会话按固定流程生成，从工作区 `notes/` 同步而来；本仓库只放**日报与精读**，不含其他实验与代码。

统计口径：字数 = Markdown 正文字符数（含 front matter），由同步脚本在复制后实测；日期 = 文件名日期。
