#!/usr/bin/env python3
"""daily_unverified_census.py — 日报「未验证项」普查：按失败原因分类计数

背景（2026-12-23）：38 期日报里散落着 400+ 处「未验证 / 未取到 / 抓取失败」标注，
但没人统计过**到底哪一类失败占大头**——不知道占比就没法决定该修哪条采集通道。
本脚本把每处标注抽成一条 clause，按失败原因分桶计数，输出「哪类原因 / 哪几期最脏」。

判定是**关键词优先级的单遍分类**（不是 NLP），所以：
  · 同一 clause 只进一个桶（先命中先归，桶顺序 = BUCKETS 顺序）；
  · 命中不到具体原因、只有「未验证」字样的，归 `纯声明`（这类无法归因，单列出来提醒别自欺）。

用法：
  python3 scripts/daily_unverified_census.py                    # 默认扫 notes/ 下全部日报
  python3 scripts/daily_unverified_census.py --dir notes --json out.json
  python3 scripts/daily_unverified_census.py --selftest

退出码：0=正常产出；1=自测失败；2=目录不可读（NOT_ASSESSED，不等于「没有问题」）。
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DAILY_RE = re.compile(r"AI情报日报|AI日报")

# 分桶顺序即优先级：越具体的失败通道越靠前，泛化的「未验证」压到最后。
BUCKETS: list[tuple[str, list[str]]] = [
    ("连接失败(HTTP 000/挂断)", [r"HTTP\s*000", r"连接失败", r"挂断", r"HTTP\s*408", r"0\s*字节", r"reset"]),
    ("超时", [r"超时", r"timeout", r"timed out"]),
    ("登录/付费墙", [r"需要登录", r"需登录", r"付费墙", r"paywall", r"仅订阅", r"login required"]),
    ("JS渲染/接口未公开", [r"JS\s*渲染", r"前端渲染", r"动态加载", r"接口未公开", r"/api\b.*404", r"单页应用", r"客户端渲染"]),
    ("X/社媒不可达", [r"x\.com", r"twitter", r"推文", r"X（Twitter）", r"X\s*上"]),
    ("二手转述", [r"二手", r"二级报道", r"二线报道", r"转述", r"转载", r"搜索(引擎)?快照", r"据.*报道"]),
    ("图像/无法复算", [r"图像", r"图表为图", r"未取到可复算", r"未复算", r"未下载", r"PDF.*未"]),
    ("仅标题/未读全文/摘要级", [r"仅标题", r"只读了", r"未读", r"标题级", r"摘要级", r"只读摘要", r"未取全文", r"listing"]),
    ("抓取失败-其他", [r"抓取失败", r"打不开", r"未取得", r"未取到原文", r"未取到", r"未取", r"截断", r"无法访问", r"不可达", r"HTTP\s*20[23]"]),
    ("自报/未独立复现", [r"自报", r"未独立复现", r"未复现", r"未逐条复核", r"未复核"]),
    ("纯声明(无可归因)", [r"未验证", r"缺证", r"未确认", r"待核", r"未核对"]),
]

# 只在这几个标记词附近才抽取 clause，避免把正文里的「未验证提交」这类专有名词当成标注。
TRIGGER = re.compile(r"未验证|未取|未能取|抓取失败|超时|不可达|需要登录|JS\s*渲染|二手|未复算|缺证|未确认|未读|仅标题|HTTP\s*000")
CLAUSE_MAX = 200


def classify(clause: str) -> str:
    low = clause.lower()
    for name, pats in BUCKETS:
        if any(re.search(p, clause, re.I) or (p.lower() in low and re.search(p, clause, re.I)) for p in pats):
            return name
    return "UNCLASSIFIED"


def extract(text: str) -> list[str]:
    """按句/行切 clause：先按换行，再按中文句号与分号切，保留含触发词的片段。"""
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith(("```", "|")) and not TRIGGER.search(s):
            continue
        for part in re.split(r"[。；;]", s):
            part = part.strip()
            if not part or not TRIGGER.search(part):
                continue
            out.append(part[:CLAUSE_MAX])
    # 同一条目在多处复述（开头 verification 字段 + 正文）只计一次
    seen, uniq = set(), []
    for c in out:
        k = re.sub(r"\W+", "", c)[:80]
        if k in seen:
            continue
        seen.add(k)
        uniq.append(c)
    return uniq


def census(paths: list[pathlib.Path]) -> dict:
    per_report, buckets, examples = {}, collections.Counter(), collections.defaultdict(list)
    for p in paths:
        text = p.read_text(encoding="utf-8", errors="ignore")
        clauses = extract(text)
        counts = collections.Counter(classify(c) for c in clauses)
        for k, v in counts.items():
            buckets[k] += v
            if len(examples[k]) < 3:
                examples[k].extend([c for c in clauses if classify(c) == k][:3 - len(examples[k])])
        per_report[p.name[:10]] = {"total": len(clauses), "by_bucket": dict(counts),
                                  "has_section": bool(re.search(r"^#+\s*.*未验证清单", text, re.M))}
    return {"reports": len(paths), "clauses": sum(buckets.values()),
            "buckets": dict(buckets.most_common()), "per_report": per_report,
            "examples": {k: v for k, v in examples.items()},
            "consolidated_section": sum(1 for v in per_report.values() if v["has_section"])}


def report(rep: dict, stream=sys.stdout) -> None:
    total = rep["clauses"] or 1
    print(f"日报 {rep['reports']} 期，未验证 clause {rep['clauses']} 条；"
          f"其中 {rep['consolidated_section']} 期设有「未验证清单」集中披露节", file=stream)
    print("按失败原因（占比 = 该类 / 全部 clause）：", file=stream)
    for k, v in rep["buckets"].items():
        print(f"  {k:<24} {v:>4}  {v / total:6.1%}", file=stream)
    dirty = sorted(rep["per_report"].items(), key=lambda kv: -kv[1]["total"])[:5]
    print("最脏的 5 期：", file=stream)
    for d, v in dirty:
        top = max(v["by_bucket"].items(), key=lambda kv: kv[1])[0] if v["by_bucket"] else "—"
        print(f"  {d}  共 {v['total']:>3} 条，最多的是「{top}」", file=stream)


def selftest() -> int:
    import contextlib
    import io
    import tempfile

    fails, n = [], 0

    def ck(name, cond):
        nonlocal n
        n += 1
        print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            fails.append(name)

    d = pathlib.Path(tempfile.mkdtemp(prefix="census-st-"))
    f = d / "2026-01-01-AI日报.md"
    f.write_text(
        "# t\n\n- 未验证：Meta 直连失败（HTTP 000），两站无新发布属缺证\n"
        "- Kimi 的分数为图像，未取到可复算分数\n"
        "- 这条只有结论：未验证\n"
        "- X 上出现指控，本报告未取原帖\n"
        "- 正常内容，不该被计入。\n", encoding="utf-8")
    rep = census([f])
    b = rep["buckets"]
    ck("连接失败被单独分桶", b.get("连接失败(HTTP 000/挂断)", 0) >= 1)
    ck("图像/无法复算被分桶", b.get("图像/无法复算", 0) >= 1)
    ck("只有「未验证」的归纯声明", b.get("纯声明(无可归因)", 0) >= 1)
    ck("社媒归 X 桶", b.get("X/社媒不可达", 0) >= 1)
    ck("无触发词的行不计入", rep["clauses"] == 4)

    # 反证：把「HTTP 000」换掉 → 该 clause 必须落到别的桶，而不是仍算连接失败
    g = d / "2026-01-02-AI日报.md"
    g.write_text("- 未验证：Meta 站点打不开，两站无新发布\n", encoding="utf-8")
    rep2 = census([g])
    ck("反证：换掉关键词后不再归连接失败桶",
       rep2["buckets"].get("连接失败(HTTP 000/挂断)", 0) == 0 and rep2["clauses"] == 1)

    # 反证：classify 恒返回「纯声明」→ 具体桶全空（证明分桶不是装饰）
    saved = globals()["classify"]
    globals()["classify"] = lambda _c: "纯声明(无可归因)"
    rep3 = census([f])
    ck("反证：分桶退化成单桶时具体桶为空", rep3["buckets"].get("图像/无法复算", 0) == 0)
    globals()["classify"] = saved
    ck("恢复后具体桶回来", census([f])["buckets"].get("图像/无法复算", 0) >= 1)

    # 棘轮：阈值卡在纯声明占比上（含双向反证）
    ck("阈值宽松时放行", main(["--dir", str(d), "--max-bare", "0.99"]) == 0)
    ck("阈值收紧后判红", main(["--dir", str(d), "--max-bare", "0.01"]) == 1)
    ck("反证：不给阈值时不判红（阈值不是恒红）", main(["--dir", str(d)]) == 0)

    # 目录不可读 → NOT_ASSESSED，不冒充「零问题」
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        rc = main(["--dir", str(d / "nope")])
    ck("目录不存在记 exit2 而不是 0", rc == 2 and "NOT_ASSESSED" in buf.getvalue())

    print(f"自报：PASS {n - len(fails)}/{n} ({n} checks)")
    return 0 if not fails else 1


def _default_dir() -> str:
    for cand in ("notes", "daily"):
        p = ROOT / cand
        if p.is_dir():
            return str(p)
    return str(ROOT / "notes")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=_default_dir())
    ap.add_argument("--max-bare", type=float, default=None,
                    help="纯声明占比上限（棘轮）；超过即 exit 1 并点名最脏的期")
    ap.add_argument("--json")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)

    if a.selftest:
        return selftest()

    d = pathlib.Path(a.dir)
    if not d.is_dir():
        print(f"NOT_ASSESSED：目录不可读 {d}", file=sys.stderr)
        return 2
    paths = sorted(p for p in d.iterdir() if p.is_file() and DAILY_RE.search(p.name) and p.suffix == ".md")
    if not paths:
        print(f"NOT_ASSESSED：{d} 下没找到日报", file=sys.stderr)
        return 2
    rep = census(paths)
    report(rep)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.max_bare is not None:
        bare = rep["buckets"].get("纯声明(无可归因)", 0)
        ratio = bare / (rep["clauses"] or 1)
        if ratio > a.max_bare:
            worst = sorted(rep["per_report"].items(),
                           key=lambda kv: -kv[1]["by_bucket"].get("纯声明(无可归因)", 0))[:5]
            print(f"FAIL 纯声明占比 {ratio:.1%} > 上限 {a.max_bare:.0%}（{bare}/{rep['clauses']}）；"
                  f"最该补原因的期：" + "、".join(f"{d}({v['by_bucket'].get('纯声明(无可归因)', 0)})"
                                          for d, v in worst), file=sys.stderr)
            return 1
        print(f"PASS 纯声明占比 {ratio:.1%} ≤ 上限 {a.max_bare:.0%}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
