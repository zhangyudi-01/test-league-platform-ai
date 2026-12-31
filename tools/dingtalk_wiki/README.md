# 钉钉知识库按需抓取与底色标注工具（《赛事服务大平台文档库》）

复用 `event-content-assistant` 的 `dws` 封装与文档导出逻辑，对接钉钉知识库 **《赛事服务大平台文档库》**（`workspaceId: oqvGpl1AOlD1eGDy`）。

- **不做全量同步**，不新建 `global/kb/` 目录；
- 支持 **在线浏览/搜索/扫色（0 落盘）**；
- 支持下载 Markdown 时按指定背景色自动用 `✅...✅` / `⭐...⭐` 框选，并可从旧版 PRD 继承历史 `✅` 标记，同时清理钉钉导出的无意义 `<span>` 标签。

## 常用命令

均从 `test-league-platform-ai` 根目录运行（仅依赖 Python 标准库，无需虚拟环境）：

```powershell
# 1. 在线探针（0 下载）：查看顶层目录与最新动态
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\dingtalk_wiki\wiki.ps1 probe

# 查看指定子目录（0 下载）
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\dingtalk_wiki\wiki.ps1 probe --folder-id 4lgGw3P8vPnODE4ZSqqkX6zzV5daZ90D

# 2. 在线搜索文档（0 下载）
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\dingtalk_wiki\wiki.ps1 search "PRD"

# 3. 扫描文档中出现的所有背景色值，并可按冲刺轮次（如 16）双信号交叉核对（0 落盘）
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\dingtalk_wiki\wiki.ps1 inspect-colors --node-id l6Pm2Db8Dag2Yp5OC7GLn35qWxLq0Ee4 --sprint 16 --mark-bg "#E4EDDB=✅" --mark-bg "#FCEFF3=⭐"

# 4. 下载并按背景色自动加 ✅/⭐，同时输出冲刺轮次双信号稽核报告（支持多色映射 + 可选继承旧版 ✅）
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\dingtalk_wiki\wiki.ps1 fetch `
  --node-id l6Pm2Db8Dag2Yp5OC7GLn35qWxLq0Ee4 `
  --dest global/source-materials/current-requirement `
  --output-name "竞猜赛事运营系统需求PRD文档-16轮冲刺.md" `
  --mark-bg "#E4EDDB=✅" `
  --mark-bg "#FCEFF3=⭐" `
  --sprint 16 `
  --no-media
```

## 参数说明（`inspect-colors` / `fetch`）

- `--mark-bg "<颜色>=<符号>"`：可重复传入，兼容 `#RRGGBB`、`rgb(...)`；省略 `=<符号>` 时默认用 `✅`（如 `--mark-bg "#E4EDDB=✅" --mark-bg "#FCEFF3=⭐"`）。自动合并相邻同色片段、跳过删除线 `~~...~~` 废弃项，并剥离冗余 `<span>` 标签。
- `--sprint <轮次>`：可选，兼容阿拉伯数字与中文轮次（如 `16`、`十六`、`第16轮`、`第十六轮`）。交叉核对正文/标题中的轮次标注（如 `（16）`/`(16)`/`（十六）`）与背景色/`✅`/`⭐`，输出 `sprintAudit`：`unmarkedSprintSections` 与 `unmarkedBodyLines` 用于捕获“标了轮次但漏涂底色”的章节/条目，`colorOnlySections` 用于复核“仅有底色而无轮次标注”的章节（区分误涂底色与未标轮次的权限表等）。
- `--carry-marks <旧版MD路径>`：将旧版需求中的 `✅`/`⭐` 标记按标题路径与文本对齐继承到新版，已由颜色规则覆盖的自动去重；若存在无法唯一匹配的条目，在返回 JSON 的 `carryReport.unmatched` 中明列，交给 AI/人工复核。
- **默认自动本地化正文图片**：`adoc` 导出时会自动在临时签名过期前并发下载正文内所有远程图片到 `--dest` 下的 `assets/` 目录（可通过 `--assets-subdir` 调整，或 `--no-localize-images` 关闭），并将 Markdown 图片链接改写为永久可用的本地相对路径 `assets/<uuid>.png`（同文件名自动复用不重复下载）。

## 登录态续签

当返回 `auth_expired` 时执行：

```powershell
$env:DWS_CONFIG_DIR = 'D:\Tools\dws\config'
dws auth login
```
