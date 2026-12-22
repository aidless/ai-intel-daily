---
title: "精读：MKA — Evaluating Multimodal Knowledge Agents on end-to-end professional tasks"
arxiv: "2611.25228v1"
confidence: 🟢高
verified: "HTML 正文 §1–7 全文精读（含 §3.3 人类一致性、§4.2 Table3/Table4、§4.3 Table5 视觉消融、§6 Limitations）+ abs 页 affiliation；附录 B case study 经正文引用核对"
verified_date: 2026-11-23
scope: "仅描述该论文自身的基准构建与实验结果；『agent 在真实职场的经济性』等外部推断未核验"
---

# 精读：MKA —— 让 agent 交付真正的专业工作成果

**一句话总结**：MKA 用 200 个跨 10 个经济部门、需读多格式专业文件并产出二进制交付物的端到端任务 + 一个与人类专家 96.2% 一致的 agentic autorater，测出前沿多模态模型在"常规回归题"上都 >95%、但在"进阶题"上最高只有 56.6%，且原生视觉感知同时决定交付质量与 token 效率（模型间 token 用量差 16×）。

**来源**：arXiv:2611.25228v1（2026-11-18，cs.AI），Google DeepMind（全部作者）；co-first：Anima Singh（research & eval lead）、Suhas Yogin（dataset & release lead）、Weicheng Kuo（early data & task design）；corresponding 含 Jean-Baptiste Alayrac 等。Affiliation 见 abs 页。

## 1. 核心问题与动机

- 现有 agent benchmark 要么只测**静态多模态感知**（单轮、预选图片、选择/短答），要么只测**工具调用**（代码/网页），且多用精确匹配或偏好对比打分；缺少"真实知识工作"的评测：跨 PDF/扫描件/表格/幻灯片读多文件、做专业判断、产出可打开的交付物（PPT/XLSX/DOCX/PDF）。
- 现有 benchmark 的关键信号大多能用 Python/OCR 文本抽取拿到 → **视觉是否 load-bearing 说不清**。作者要造一个"视觉真的重要、交付物要验证"的基准。
- 核心问题：前沿多模态 agent 在端到端专业任务上到底做到什么水平？视觉感知对质量和成本各有多大贡献？不同模型的质量/成本如何权衡？

## 2. 方法

- **任务集**：200 任务 / 10 部门（每部门 20）/ 83 职业；每任务 2–45 个输入文件（共 1459，mean 7.30，median 6.0）；专家构建每任务花 3–8 小时。输入格式：PDF 43.0%(628)、图片扫描 22.9%(334)、表格 10.9%(159)、Word 10.2%(149)、JSON 6.0%(88)、PPT 3.5%(51)、CSV/TSV 3.4%(50)。交付物：**176 任务(88%)需独立文件**，24(12%)文本回答；格式 PDF 22.5% / Word 21% / PPT 17% / XLSX 16% / Text 15% / Image 4.5% / HTML 4%。
- **Rubric**：14,284 条二元判据（mean 71.4，median 68.5，range 20–150）；权重 $w_{ij}\in\{1..5\}$（分布 21.6/26.2/26.1/21.4/4.7%）；primary 94.5% / secondary 5.5%；29.5%(4217) 条有依赖形成 DAG；99.6%(14229) 条有 golden justification。
- **Harness**：Stirrup v0.2.1（Artificial Analysis 开源）；上限 250 turns、1M token 上下文、8h wall clock、约 70% 任务触发 compaction、末 20 turn 警告。sandbox：4 vCPU、128MB base RAM（burst 16GB）、python:3.13-slim-trixie、有网络、预装 LibreOffice/Tesseract/pymupdf/weasyprint。4 个工具：`code_exec`（300s 超时）、`view_image`、`web_search`（180s）、`finish`。
- **Agentic Autorater**：同为 Stirrup agent，用 GPT-6 Luna 作 judge（刻意选 Google 家族外；GPT-6 Astra 排名最后 → 无同族偏好的直接证据）；不看输入文件（rubric 自包含）；能渲染页面并运行代码检查文件内部（公式）。
- **评分**：$\mathrm{WSR}=\dfrac{\sum_{ij} w_{ij}s_{ij}}{\sum_{ij}w_{ij}}$（Eq2），不做 primary/DAG gating。climb/regression 切分：regression = 由 4 个 panel 模型（Gemini 3.8/3.6 Flash、Claude Sonnet 5.5、GPT-6.1 Sol）中全部 ≥2/3 通过的判据（6396 条/180 任务），climb = 其余（7888 条/200 任务）；**Climb-WSR 为 headline 指标**。

## 3. 实验与结果

- **人类一致性**（§3.3，50 任务 / 9 verticals / 3 专家 / 盲评 / 仅高权重 3–5）：$A^{HA}=96.2\%$ [94.7,97.6]，人类上限 $A^{HH}=99.8\%$，即达到人类一致性的 96.4%；加权 Cohen $\kappa=0.911$ [0.873,0.943]；task 级 Pearson $r=0.966$、Spearman $\rho=0.931$；错误率 3.8%（false pass 2.4% / false fail 1.4%）；99.7% 判据三评审一致。
- **Table3 交付质量**（% task-level mean ± 95CI，Climb / Overall / Regression）：Claude Fable 5.2 **56.56±3.63 / 73.26±2.45 / 95.71±1.68**；Gemini 4 Carbon 54.34±3.24 / 71.89±2.15 / 96.36±0.91；Claude Opus 5.5 53.01±3.54 / 70.98±2.46 / 95.81±1.32；GPT-6 Astra 50.24±3.25 / 69.34±2.10 / 95.17±1.07。前三在 Climb-WSR 上**统计不可分**（Fable vs Carbon +2.22pp CI[−0.94,+5.49]；Carbon vs Opus +1.33pp CI[−1.70,+4.41]）；均显著优于 Astra（Carbon vs Astra +4.10pp CI[+1.00,+7.11]）。Regression 全套 >95%。
- **Table4 单任务效率**：Fable 40.48M 总 token / 378.9k 输出 / 128.8 turns / 83.2 min / \$35.28；Carbon 7.05M / 129.5k / 46.6 / 29.2 / **\$5.63**；Opus 19.96M / 208.8k / 91.4 / 33.8 / \$10.29；Astra 2.43M / 42.0k / 29.0 / 18.5 / \$6.03。**Fable 用 5.74× 总 token、6.26× API 成本，换来统计不显著的 +2.22pp**；93.7–97.7% 输入 token 走 cache。
- **§4.3 / Table5 视觉消融**（Gemini 4 Carbon，固定 250 turns，w/o − w/ `view_image`）：MKA Climb-WSR **−5.94pp**[−7.39,−4.49]、Overall −4.58pp[−5.51,−3.65]、Reg −1.96pp；token 1.85× input / 1.40× output / 1.28× turns。对照 GDPval 同消融 Overall **+0.08pp（ns）**、0.89× input → 视觉在 GDPval 不 load-bearing。无图工具时 agent 退化到 ASCII art / Braille / OpenCV workaround；附录 B：干净图纸部分恢复但 1.8–4.6× token，照片/医学影像彻底失败、Climb-WSR 降 34–72pp（尽管 1.8–5.8× 算力）。
- 结论锚点：top Climb-WSR 仅 **56.6%**（进阶题 headroom 大）；模型间总 token **16×** 差距（2.43M→40.48M）。

## 4. 与 AI agent 工程实践的关系

- **交付物评测范式**：把"做没做对"变成 rubric 二元判据加权和，且 judge 能渲染文件、跑代码查内部——这是可复用的"开放式产物自动评分"模板（对比只测短字符串 exact-match 的 benchmark）。
- **climb/regression 切分**是很实用的工程视角：把"模型群已经会的基础题"（regression）与"还有区分度的难题"（climb）分开报，避免被 95%+ 的整体分迷惑；做内部模型选型时也该这样切。
- **质量-成本曲线是决策关键**：Fable 6.26× 成本换 +2.22pp（不显著）→ 说明"最强模型"往往不是最优选择，选型必须带 token/$ 一起看。这正是 agent 落地的现实约束。
- **视觉工具是 load-bearing 的证据**：去掉 `view_image` 掉 5.94pp 且 token 涨 — 提醒在文档/多模态 agent 里，视觉通道不是可省成本；且"用 OCR/代码绕过视觉"在真实照片/影像上会灾难性失败。
- **autorater 选型**：刻意用非同族模型当 judge 以规避自评偏袒，是构建评测管线时的具体防偏见操作。

## 5. 局限（最强单一批评，已过 D5.1 反驳存活检查）

- **批评**：headline 指标 Climb-WSR 的可信度受限于 **judge 一致性证据与评分范围不匹配**。96.2% 的人类一致性只在 **50 任务、仅高权重(3–5)判据、平衡 pass/fail** 上测得（§3.3、§6），但 Climb-WSR 聚合的是**全部 14,284 条**（含 5.5% secondary 与大量低权重格式检查）；把高权重子集的一致性外推到全量评分缺证据。更关键：**每模型每任务只跑 1 次、单次 autorater pass**，95CI 只含 task sampling 不含 run-to-run agent/grader 方差 → 前三名"统计不可分"（+2.22pp CI 跨 0）有可能部分是评分噪声而非真实质量差，误差条被系统性低估。
- **D5.1 存活检查**：以 "single autorater pass / run-to-run / grader variance / multiple autorater / two judges / repeat" 为 token 全文 grep（正文全文），作者在 §6 Limitations **明确承认**这两点（"CI capture task sampling but not run-to-run agent or grader variance"、"may not transfer exactly to low-weight formatting checks"），但全文无多 judge 交叉、无重复评分来量化 grader 方差的量级。**承认局限 ≠ 反驳批评**：这恰说明误差条的口径问题真实存在且未解决 → 批评存活，为本文最强单一弱点。
- 其它（次要）：视觉消融只在 Gemini 4 Carbon 上做；sandbox 有网可能让 agent 在线检索替代视觉；climb/regression panel 含两个更早 Gemini 模型（split 反映该 panel 已解范围）；API 成本按写作时 list price 会变（均为作者自述）。

## 6. 个人体会

- MKA 最重要的贡献不是分数，而是**把"知识工作 agent"的评测做实了**：真实多文件、二进制交付、可验证 rubric、与人对齐的 judge——这套方法论价值远超某个模型拿第一。
- 最值得记住的数字对比是 **56.6% vs >95%**：进阶能力远未解决，而市场叙事常常把"基础题满分"包装成"已能干专业活"。climb/regression 分离是戳破这类叙事的有效工具。
- "去掉视觉掉 5.94pp 但 token 涨 1.85×"与"照片/影像彻底失败降 34–72pp"告诉我：多模态 agent 里感知能力和成本是耦合的，且 OCR 绕路只在结构化图形上勉强有效——工程上要么给强视觉通道，要么承认这类任务做不了。
- 但也要对 judge 保持警惕：一个 96.2% 一致的自动评分器很诱人，可当它同时决定排名、且误差条不含它自身的方差时，"统计不可分"的结论就该打个问号。评测器本身也需要被评测。
