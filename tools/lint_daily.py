#!/usr/bin/env python3
"""lint_daily.py — 日报格式闸（CI 用）：每期必须能回答「窗口 / 披露 / 来源 / 数字」

为什么要这道闸：38 期日报里 36.5% 的「未验证」标注没写清失败原因（见
`scripts/daily_unverified_census.py` 的普查），说明**披露字段靠自觉就一定会烂**。
本闸把「最低可核」写成可执行判据，缺一项即 exit 1。

两类文档，两套判据：
  · 日报（文件名不含「深研」）：h1 / window / disclose / source / number 五项全过
  · 深研（文件名含「深研」）：h1 / conclusion / number 三项全过（复盘稿本来就没有一手来源链接）

用法：
  python3 tools/lint_daily.py            # 默认扫 daily/
  python3 tools/lint_daily.py daily
  python3 tools/lint_daily.py --selftest

退出码：0=全过；1=有文件不合规（逐条点名）；2=目录为空/不可读（NOT_ASSESSED，不等于通过）。
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

RULES_DAILY = {
    "h1": ("有一级标题", lambda t: bool(re.search(r"^#\s+\S", t, re.M))),
    "window": ("写明时间窗口", lambda t: ("窗口" in t) or ("window:" in t)),
    "disclose": ("披露未验证/边界", lambda t: any(k in t for k in ("verification", "未验证", "缺证", "窗口与边界"))),
    "source": ("至少一条来源链接", lambda t: bool(re.search(r"https?://", t))),
    "number": ("至少一个可复算数字", lambda t: bool(re.search(r"\d[\d,]*\s*%|\d{1,3}(,\d{3})+|\d+\.\d+", t))),
}
RULES_RETRO = {
    "h1": ("有一级标题", lambda t: bool(re.search(r"^#\s+\S", t, re.M))),
    "conclusion": ("有结论段", lambda t: "结论" in t),
    "number": ("至少一个可复算数字", lambda t: bool(re.search(r"\d[\d,]*\s*%|\d{1,3}(,\d{3})+|\d+\.\d+", t))),
}
NAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")

# ── 披露原因闸（2026-12-23 起对新期强制）───────────────────────────────
# 依据：38 期普查显示 36.5% 的「未验证」标注没写失败原因，不可归因 = 无法决定修哪条通道。
# 只对 CUTOFF 当天及以后的日报强制；旧期记 warn，不改变 exit code（历史不改写）。
CUTOFF = "2026-12-24"
DISCLOSE_RE = re.compile(r"(?:^|[\s\-*|])(?:未验证|缺证|抓取失败|未取到)[：:（(\s]")
REASON_KW = [
    r"HTTP\s*\d{3}", r"超时", r"timeout", r"JS", r"登录", r"付费", r"渲染",
    r"二手", r"转述", r"转载", r"二级", r"自报", r"未复现", r"仅标题", r"未读",
    r"摘要级", r"图像", r"图表", r"快照",
]


SEC_HEAD_RE = re.compile(r"^#{1,4}\s*.*未验证清单", re.M)


def section_ok(text: str) -> bool:
    """「未验证清单」小节：要么写「无」，要么是一张至少三列的表（未验证项 | 原因类别 | 说明）。"""
    m = SEC_HEAD_RE.search(text)
    if not m:
        return False
    body = text[m.end():]
    nxt = re.search(r"^#{1,4}\s", body, re.M)
    body = body[:nxt.start()] if nxt else body
    if re.search(r"^\s*无[。.]?\s*$", body, re.M):
        return True
    for line in body.splitlines():
        if line.count("|") >= 3 and ("原因" in line or "类别" in line):
            return True
    return False


def _date_of(name: str) -> str | None:
    m = re.match(r"(\d{4}-\d{2}-\d{2})", name)
    return m.group(1) if m else None


def reason_violations(text: str) -> list[int]:
    """返回「披露了但没写原因」的行号（1-based）。"""
    bad = []
    for i, line in enumerate(text.splitlines(), 1):
        if not DISCLOSE_RE.search(line):
            continue
        if any(re.search(k, line) for k in REASON_KW):
            continue
        bad.append(i)
    return bad


def rules_for(name: str) -> dict:
    return RULES_RETRO if "深研" in name else RULES_DAILY


def check_file(p: pathlib.Path) -> list[str]:
    t = p.read_text(encoding="utf-8", errors="ignore")
    miss = [f"{k}({why})" for k, (why, fn) in rules_for(p.name).items() if not fn(t)]
    if not NAME_RE.match(p.name):
        miss.append("name(文件名须以 YYYY-MM-DD- 开头)")
    d = _date_of(p.name)
    if "深研" not in p.name and d and d >= CUTOFF:
        bad = reason_violations(t)
        if bad:
            miss.append(f"reason(披露须写原因，第 {','.join(map(str, bad[:3]))} 行只写了「未验证」)")
        if not section_ok(t):
            miss.append("section(缺「未验证清单」小节：要么三列表，要么写「无」)")
    return miss


def warn_only(p: pathlib.Path) -> list[int]:
    """旧期的披露原因问题：只提醒，不判红（历史不改写）。"""
    d = _date_of(p.name)
    if "深研" in p.name or not d or d >= CUTOFF:
        return []
    return reason_violations(p.read_text(encoding="utf-8", errors="ignore"))


def run(d: pathlib.Path) -> int:
    files = sorted(p for p in d.glob("*.md"))
    if not files:
        print(f"NOT_ASSESSED：{d} 下没有 .md（不等于通过）", file=sys.stderr)
        return 2
    bad = 0
    for p in files:
        miss = check_file(p)
        if miss:
            bad += 1
            print(f"FAIL {p.name}: 缺 {'、'.join(miss)}")
        else:
            w = warn_only(p)
            print(f"ok   {p.name}" + (f"  ⚠ {len(w)} 处披露未写原因（旧期，仅提醒）" if w else ""))
    print(f"\n{len(files) - bad}/{len(files)} 期合规，{bad} 期不合规")
    return 0 if bad == 0 else 1


def selftest() -> int:
    import tempfile

    fails, n = [], 0

    def ck(name, cond):
        nonlocal n
        n += 1
        print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            fails.append(name)

    d = pathlib.Path(tempfile.mkdtemp(prefix="lint-st-"))
    good = d / "2026-01-01-AI情报日报.md"
    good.write_text("# t\n\n> 窗口：24h\n\n- 未验证：无\n- 来源 https://a.b\n- 分数 12.5%\n", encoding="utf-8")
    ck("正例：五要素齐全的日报通过", check_file(good) == [])

    nosrc = d / "2026-01-02-AI情报日报.md"
    nosrc.write_text("# t\n\n> 窗口：24h\n\n- 未验证：无\n- 分数 12.5%\n", encoding="utf-8")
    ck("反例：缺来源链接被点名", check_file(nosrc) == ["source(至少一条来源链接)"])

    noname = d / "AI情报日报-无日期.md"
    noname.write_text(good.read_text(encoding="utf-8"), encoding="utf-8")
    ck("反例：文件名缺日期被点名", any("name(" in m for m in check_file(noname)))

    retro = d / "2026-01-03-深研-流程复盘.md"
    retro.write_text("# t\n\n## 结论\n\n命中率 0.81\n", encoding="utf-8")
    ck("深研：没有来源链接也通过", check_file(retro) == [])

    retro_bad = d / "2026-01-04-深研-无结论.md"
    retro_bad.write_text("# t\n\n只有数字 0.81\n", encoding="utf-8")
    ck("反例：深研缺结论被点名", "conclusion(有结论段)" in check_file(retro_bad))

    # 反证：把规则表清空 → 同一批文件全过（证明拦的是规则，不是文件名）
    saved = dict(RULES_DAILY), dict(RULES_RETRO)
    RULES_DAILY.clear()
    RULES_RETRO.clear()
    ck("反证：清空规则后漏放", check_file(nosrc) == [] or check_file(nosrc) == ["name(文件名须以 YYYY-MM-DD- 开头)"])
    RULES_DAILY.update(saved[0])
    RULES_RETRO.update(saved[1])
    ck("恢复规则后重新拦", check_file(nosrc) == ["source(至少一条来源链接)"])

    # ── 披露原因闸（2026-12-23）──
    bare = d / "2026-12-30-AI情报日报.md"
    bare.write_text("# t\n\n> 窗口：24h\n\n- 未验证：Meta 直连失败\n- 来源 https://a.b\n- 分数 12.5%\n", encoding="utf-8")
    ck("新期披露不写原因 → 判红", any("reason(" in m for m in check_file(bare)))
    bare.write_text("# t\n\n> 窗口：24h\n\n- 未验证：Meta 直连失败（HTTP 000）\n- 来源 https://a.b\n- 分数 12.5%\n\n## 四、未验证清单\n\n无\n", encoding="utf-8")
    ck("新期披露写了原因 → 放行", check_file(bare) == [])
    old = d / "2026-01-05-AI情报日报.md"
    old.write_text("# t\n\n> 窗口：24h\n\n- 未验证：Meta 直连失败\n- 来源 https://a.b\n- 分数 12.5%\n", encoding="utf-8")
    ck("旧期同样问题只记 warn 不判红", check_file(old) == [] and len(warn_only(old)) == 1)
    saved_cut = globals()["CUTOFF"]
    globals()["CUTOFF"] = "2099-01-01"
    ck("反证：cutoff 推到未来后新期样本不再判红", not any("reason(" in m for m in check_file(bare)))
    globals()["CUTOFF"] = saved_cut
    # 恢复后必须真的重新拦：把原因删掉再验一次（不能只看「没报错」）
    bare.write_text("# t\n\n> 窗口：24h\n\n- 未验证：Meta 直连失败\n- 来源 https://a.b\n- 分数 12.5%\n", encoding="utf-8")
    ck("恢复 cutoff 后重新判红", any("reason(" in m for m in check_file(bare)))

    # ── 未验证清单小节（2026-12-23）──
    no_sec = d / "2026-12-31-AI情报日报.md"
    no_sec.write_text("# t\n\n> 窗口：24h\n\n- 未验证：Meta 直连失败（HTTP 000）\n- 来源 https://a.b\n- 分数 12.5%\n", encoding="utf-8")
    ck("新期缺「未验证清单」小节 → 判红", any("section(" in m for m in check_file(no_sec)))
    no_sec.write_text("# t\n\n> 窗口：24h\n\n- 未验证：Meta 直连失败（HTTP 000）\n- 来源 https://a.b\n- 分数 12.5%\n\n## 四、未验证清单\n\n无\n", encoding="utf-8")
    ck("小节写「无」→ 放行", check_file(no_sec) == [])
    no_sec.write_text("# t\n\n> 窗口：24h\n\n- 未验证：Meta 直连失败（HTTP 000）\n- 来源 https://a.b\n- 分数 12.5%\n\n## 四、未验证清单\n\n| 未验证项 | 原因类别 | 说明 |\n|---|---|---|\n| Meta | 抓取失败(HTTP 000) | 缺证 |\n", encoding="utf-8")
    ck("三列表 → 放行", check_file(no_sec) == [])
    no_sec.write_text("# t\n\n> 窗口：24h\n\n- 未验证：Meta 直连失败（HTTP 000）\n- 来源 https://a.b\n- 分数 12.5%\n\n## 四、未验证清单\n\n| Meta | 只有两列 |\n|---|---|\n", encoding="utf-8")
    ck("反例：小节存在但表不足三列 → 判红", any("section(" in m for m in check_file(no_sec)))

    print(f"自报：PASS {n - len(fails)}/{n} ({n} checks)")
    return 0 if not fails else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", nargs="?", default="daily")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    d = pathlib.Path(a.dir)
    if not d.is_dir():
        print(f"NOT_ASSESSED：目录不存在 {d}", file=sys.stderr)
        return 2
    return run(d)


if __name__ == "__main__":
    sys.exit(main())
