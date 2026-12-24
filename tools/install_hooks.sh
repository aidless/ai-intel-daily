#!/usr/bin/env bash
# install_hooks.sh — 用 core.hooksPath 统一入口装提交闸（2026-12-23 改）
#
# 为什么改成 hooksPath：
#   旧版把钩子写进 `.git/hooks/pre-commit`——那里**不进版本库**，且 `.git/hooks` 会被
#   各种工具（GUI 客户端、模板仓库、`git init` 重来）静默覆盖；一旦被覆盖，闸就没了但没人知道。
#   现在钩子本体放仓库里的 `.githooks/pre-commit`（随 clone 走），再用
#   `git config core.hooksPath .githooks` 指过去。
#
# 用法：
#   bash tools/install_hooks.sh             # 安装（含清理旧位置）
#   bash tools/install_hooks.sh --uninstall # 撤销 hooksPath 配置
#   bash tools/install_hooks.sh --selftest  # 端到端反证：真跑 git commit，坏文件必须被拦
set -uo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
HOOKDIR="$ROOT/.githooks"
HOOK="$HOOKDIR/pre-commit"

if [ "${1:-}" = "--uninstall" ]; then
  ( cd "$ROOT" && git config --unset core.hooksPath ) 2>/dev/null
  echo "已撤销 core.hooksPath（钩子文件保留在 .githooks/，需要时重装）"
  exit 0
fi

write_hook() {
  mkdir -p "$HOOKDIR"
  cat > "$HOOK" <<'EOS'
#!/usr/bin/env bash
# 随仓库分发：提交前跑日报格式闸。
# 根目录由钩子自身位置推出（.githooks/ 的父目录），**不写死绝对路径**——
# 否则换台机器 clone 下来就失效，而且会把本机路径带进版本库。
set -uo pipefail
HOOKDIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname -- "$HOOKDIR")"
python3 "$ROOT/tools/lint_daily.py" "$ROOT/daily" || {
  echo "" >&2
  echo "提交被拦：日报格式闸未通过（缺 窗口/披露/来源/数字/未验证清单 之一）。" >&2
  echo "修完再提交；确需绕过用 git commit --no-verify（请在提交信息里写原因）。" >&2
  exit 1
}
EOS
  chmod +x "$HOOK"
}

if [ "${1:-}" = "--selftest" ]; then
  fail=0
  ( cd "$ROOT" && git config core.hooksPath ) | grep -qx ".githooks" \
    || { echo "FAIL core.hooksPath 未指向 .githooks"; fail=1; }
  [ -x "$HOOK" ] || { echo "FAIL $HOOK 不存在或不可执行"; fail=1; }
  grep -q "/home/liuzewen" "$HOOK" && { echo "FAIL 钩子文件里含绝对家目录（会随仓库泄露）"; fail=1; }
  BAD="$ROOT/daily/2026-01-01-AI情报日报.md"
  printf '# 坏样本\n\n只有一句话。\n' > "$BAD"
  # ① 直接跑钩子必须红
  bash "$HOOK" >/dev/null 2>&1 && { echo "FAIL 钩子没拦住坏文件"; fail=1; }
  # ② 端到端反证：删掉旧位置后真跑一次 git commit，仍必须被拦（证明走的是 hooksPath）
  rm -f "$ROOT/.git/hooks/pre-commit"
  ( cd "$ROOT" && git commit -m "selftest: 应当被闸拦住" >/dev/null 2>&1 ) \
    && { echo "FAIL 真跑 git commit 没有被拦（hooksPath 没生效）"; fail=1; }
  # ③ 清理后必须放行
  rm -f "$BAD"
  bash "$HOOK" >/dev/null 2>&1 || { echo "FAIL 清理后钩子仍报错"; fail=1; }
  [ "$fail" -eq 0 ] && echo "PASS 钩子自测 5/5（hooksPath 指向 / 钩子可执行 / 无绝对路径 / 坏文件被拦 / 真提交被拦）"
  exit "$fail"
fi

write_hook
( cd "$ROOT" && git config core.hooksPath .githooks )
rm -f "$ROOT/.git/hooks/pre-commit"
echo "已安装：core.hooksPath=.githooks → $HOOK"
bash "$HOOK" >/dev/null 2>&1 && echo "当前语料全过（钩子已就位）"
