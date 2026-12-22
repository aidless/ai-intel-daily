# 《Inside the Codex sandbox》精读

> 来源：OpenAI 官方工程博客（2026-11-18，Engineering 栏）
> 链接：https://openai.com/index/inside-the-codex-sandbox/
> 精读日期：2026-11-19（原文经 r.jina.ai 渲染实读，全文 33,209 字符）
> 梯队：第一梯队（agent harness 沙箱的一手实现细节，直接决定 agent 在用户机器上执行代码的边界、可靠性与攻击面）

**一句话结论**：Codex 把 sandbox 做成 harness 的一层「permission profile + 显式 filesystem/network 边界」原语，而不是把 agent 搬进 VM/容器——因为用户的笔记本本身就是定制开发环境（Docker 会破坏 iOS 工具链/模拟器类工作流）；代价是默认 `:workspace` profile 下仍留有「向 gitignore 的本地包注入代码、编辑器保存时触发逃逸」的残余风险，且 stdio MCP server 默认不被沙箱化（要显式 `codex sandbox --permission-profile` 包裹）。

---

## 一句话背景
agentic harness（Codex，开源在 github.com/openai/codex）要在用户真实环境里执行模型给的命令。安全做法有两派：搬进 VM/容器（干净但破坏本地工具链），或在原地加边界（保留环境但边界要自己写对）。OpenAI 选了后者，并在 11-18 把三平台（macOS Seatbelt、Linux bubblewrap+seccomp、Windows MXC）的实现与配置语义公开——这是目前少见的、把「agent 沙箱」讲到 syscall 与原语级别的官方文档。

## 关键证据与数字
> 来源：https://openai.com/index/inside-the-codex-sandbox/（2026-11-18）。以下均为原文事实，可点开链接 Ctrl+F 复核。

- **默认 `:workspace` profile**：workspace 内可写，但 `.git` 与 `.codex` 只读（防改 `config.toml` / git hooks）；读权限宽泛（受 OS 权限约束，代价是机器别处的 API key 配置文件可能可读）；**网络默认禁用**（挡外传，也挡依赖下载）。
- **官方自述残余风险**：agent 可向 `node_modules/prettier` 之类本地包注入恶意代码——`git status` 看不到（被 gitignore），编辑器保存时触发执行，从而逃出 sandbox。
- **统一 sandbox API**：接受 command + permission profile；有限网络时调用方须提供 network proxy。子进程继承父 sandbox 约束，覆盖**整个进程树**（含比原进程活得更久的后代）。
- **harness 用法**：shell tool `exec_command` 默认走 `subprocess.Popen()`，沙箱化后换成 `spawn_command_under_sandbox()`；模型可为单条命令请求 `use_default` / `with_additional_permissions`（沙箱内扩权）/ `require_escalated`（沙箱外执行），harness 依用户偏好裁决（弹窗或 auto-review）后把 permission_profile + network_proxy 传给 `perform_exec_command_with_sandboxing()`。同一套基础设施也用于本地文件读写，并通过 `codex sandbox` 命令开放给外部工具。
- **配置语义**：permission profile 在 `config.toml` 的 `[permissions]` 下定义，可 `extends` 内置 `:workspace`；filesystem 条目 `read`/`write`/`deny` 三态；`:workspace_roots` 表定义相对工作区根的规则（CLI 默认 cwd 为唯一根，ChatGPT 桌面端用项目源码目录）。网络三选项：**全禁**（`:workspace` 默认）/ **全放**（`:danger-full-access` 默认）/ **走 proxy 按域名规则**（精确名与通配符，显式 deny 优先）。分层配置递归合并表、数组整体替换；管理员用 `requirements.toml` 的 managed requirements（如 `allowed_permission_profiles`），云侧要求优先于 `/etc/codex/requirements.toml`；条目为 false 或缺席则 profile 不可用。
- **MCP 沙箱化（重点）**：stdio MCP server 启动命令**默认不被 Codex 沙箱化**（无法可靠推断它需要哪些文件/网络）。解法：定义 profile（如 `memory-mcp`），用 `codex sandbox --permission-profile memory-mcp` 包住原 `npx` 命令；先预建数据目录、预填 npm 缓存（`npx --offline`），再在无网络 profile 下启动，写权限限于 npm 缓存与 server 数据目录。
- **network proxy**：`codex-network-proxy` crate（github openai/codex `codex-rs/network-proxy`），可当 standalone CLI；默认同时起 HTTP + SOCKS5，地址经 `HTTP_PROXY/HTTPS_PROXY/ALL_PROXY` 及应用专用变量（如 `PIP_PROXY`）注入；守程序不认环境变量时直连会被 OS 沙箱挡。未匹配 allow/deny 的请求可挂起交 harness 审批。**先判允许再解析 DNS**（防 hostname 编码外泄）；宽通配或可访问 DNS 服务仍可 DNS 外带。
- **macOS**：Seatbelt，`/usr/bin/sandbox-exec` + SBPL（Scheme），base profile `(deny default)`；注入规则只放行到本机 loopback 指定端口；SBPL 支持 `(param)` 占位符由 `-Dkey=value` 填；`man sandbox-exec` 明示 DEPRECATED 但 Chrome/Chromium 仍用，官方计划继续用。
- **Linux**：`bubblewrap`(bwrap) + `seccomp-bpf`，内部 helper `codex-linux-sandbox` 两段式——先 bwrap 建 mount namespace 文件系统视图，再 `--apply-seccomp-then-exec`。Codex 自带 bwrap 副本但优选 PATH 上兼容版本（部分发行版默认关 user namespace 但给系统 bwrap 开例外）。bwrap flag：`--bind`(可写)/`--ro-bind`(只读)/`--perms 000 --tmpfs DIR --remount-ro DIR`(拒)/`--perms 000 --ro-bind-data FD FILE`(拒单文件)；另有 `--unshare-ipc`/`--unshare-pid`。deny glob 启动前展开成具体路径，运行中新增匹配路径不自动生效。禁网用 seccomp 挡 `connect(2)`/`bind(2)` 等；走 proxy 时放行 IP socket 但默认挡独立 Unix domain socket；seccomp 用 `seccompiler` crate 动态编译 BPF 到 launcher，设 `no_new_privs` 防 setuid 提权。
- **proxy 联网机制**：sandbox 内 loopback TCP listener + Unix socket pair 控制通道把 listener FD 交给 sandbox 外 fork 的 host bridge 进程，FD handoff 让沙箱内连接被外部进程 relay 到 proxy，**不暴露 host 网络命名空间**。
- **Windows**：正从旧 sandbox 迁到 Microsoft MXC（Microsoft eXecution Container, github.com/microsoft/mxc）+ native process isolation。迁移动因：旧方案需 admin、ACL 检查/设置慢、主机上残留持久状态（ACL/防火墙规则/sandbox 用户/控制面文件）。MXC JSON schema + mxc-sdk。固定设置：允许注册表读、保留 PowerShell 启动所需 Win32k/desktop；禁剪贴板、输入注入、desktop/系统设置控制、禁 MXC 回退去改主机 FS 权限。drive-root 只读 grant 递归、可写 grant 不递归（展开到现有直接子项）；更具体路径覆盖祖先 grant；别名/软链按更严者（deny>read-only>read-write）；deny glob 启动前展开。

## 可抄要点（工程实践）
1. **沙箱是 harness 的抽象层，不是环境**：`spawn_command_under_sandbox()` 换掉 `Popen()`，把「在哪跑」变成可传参的 permission profile。要做到「同一命令在不同边界下跑」而不用换执行器，就把 profile 当参数而不是当部署形态。
2. **默认收紧，按命令请求扩权**：`use_default` / `with_additional_permissions` / `require_escalated` 三态 + 用户裁决，比「整机全放」或「整机全禁」都可运维。deny 优先、祖先 grant 被更具体路径覆盖、软链取更严——这几条是权限合并的正确语义，抄到自己的权限系统里。
3. **MCP server 是最大盲区**：stdio MCP 默认不沙箱化 = agent 通过这些 server 拿到不受约束的执行面。正确做法是包一层 `codex sandbox --permission-profile <name>`，并先把缓存/目录预置好（离线装包），再在无网络 profile 下启动。
4. **网络用「先判后解析」的 proxy**：先按域名规则判允许再解析 DNS，能防 hostname 编码外带；FD handoff 让沙箱内连接被外部 relay，避免把 host 网络命名空间直接暴露给沙箱进程。这套「listener FD 交给外部 bridge」的做法可复用到任何需要「沙箱内发起、沙箱外连网」的场景。
5. **残余风险要写进文档而不是藏起来**：官方主动点名「gitignore 的本地包注入 + 编辑器保存触发逃逸」——这类风险在「原地沙箱」方案里真实存在，做同类产品时要在威胁模型里列出，并用「保存即执行」的钩子扫描兜底。

## 局限
- 这是厂商工程博客，讲的是自家实现；三平台细节完整度高，但**没有给出逃逸测试的量化结果**（如红队覆盖了多少种逃逸路径）。
- 「Docker 会破坏 iOS 工具链」是官方论断，未给可复现对照；对不需要本地工具链的场景，VM/容器方案在隔离强度上仍可能更优。
- Windows 迁移正在进行中（MXC 替换旧 sandbox），旧方案的残留状态清理是否彻底、MXC 回退面是否真被禁，需以实际版本行为为准。
- 文中未量化 network proxy 的吞吐/延迟开销，也未给「按域名规则」在大规模依赖拉取下的命中率。
