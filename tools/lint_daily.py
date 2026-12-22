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


def rules_for(name: str) -> dict:
    return RULES_RETRO if "深研" in name else RULES_DAILY


def check_file(p: pathlib.Path) -> list[str]:
    t = p.read_text(encoding="utf-8", errors="ignore")
    miss = [f"{k}({why})" for k, (why, fn) in rules_for(p.name).items() if not fn(t)]
    if not NAME_RE.match(p.name):
        miss.append("name(文件名须以 YYYY-MM-DD- 开头)")
    return miss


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
            print(f"ok   {p.name}")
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
