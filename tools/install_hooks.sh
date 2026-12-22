#!/usr/bin/env bash
# install_hooks.sh — 装本地 pre-commit 钩子：提交前跑日报格式闸
#
# 为什么需要它：GitHub Actions 在本账号的私有仓库上因账单未启用
# （2026-12-22 实测报 "recent account payments have failed or your spending limit needs to be increased"），
# 所以 CI 目前不生效。本地钩子是等价的兜底：同样的判据、同样的 exit 码，只是跑在你机器上。
#
# 用法：
#   bash tools/install_hooks.sh            # 安装
#   bash tools/install_hooks.sh --uninstall
#   bash tools/install_hooks.sh --selftest # 验证钩子能拦（改坏一个文件 → 必须非零退出）
set -uo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
HOOK="$ROOT/.git/hooks/pre-commit"

if [ "${1:-}" = "--uninstall" ]; then
  rm -f "$HOOK" && echo "已卸载 $HOOK" && exit 0
fi

if [ "${1:-}" = "--selftest" ]; then
  [ -x "$HOOK" ] || { echo "FAIL 钩子未安装，先跑 bash tools/install_hooks.sh"; exit 1; }
  T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
  # 反证：临时把一个坏文件放进 daily/，钩子必须非零退出
  printf '# 坏样本\n\n只有一句话。\n' > "$ROOT/daily/2026-01-01-AI情报日报.md"
  if bash "$HOOK" >/dev/null 2>&1; then
    rm -f "$ROOT/daily/2026-01-01-AI情报日报.md"
    echo "FAIL 钩子没有拦住坏文件（装饰）"; exit 1
  fi
  rm -f "$ROOT/daily/2026-01-01-AI情报日报.md"
  bash "$HOOK" >/dev/null 2>&1 || { echo "FAIL 清理后钩子仍然报错"; exit 1; }
  echo "PASS 钩子自测 2/2（坏文件拦下 / 清理后放行）"
  exit 0
fi

mkdir -p "$ROOT/.git/hooks"
cat > "$HOOK" <<EOS
#!/usr/bin/env bash
# 由 tools/install_hooks.sh 生成：提交前跑日报格式闸（仓库绝对路径在安装时烤进来，
# 因为本仓库可能嵌套在别的仓库里，git rev-parse --show-toplevel 会解析到外层）
set -uo pipefail
ROOT="$ROOT"
python3 "\$ROOT/tools/lint_daily.py" "\$ROOT/daily" || {
  echo "" >&2
  echo "提交被拦：日报格式闸未通过（缺 窗口/披露/来源/数字 之一）。" >&2
  echo "修完再提交；确需绕过用 git commit --no-verify（请在提交信息里写原因）。" >&2
  exit 1
}
EOS
chmod +x "$HOOK"
echo "已安装 $HOOK"
bash "$HOOK" >/dev/null 2>&1 && echo "当前语料全过（钩子已就位）"
