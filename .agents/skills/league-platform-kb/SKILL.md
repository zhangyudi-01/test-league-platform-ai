---
name: league-platform-kb
description: Browse, search, and inspect background colors of 《赛事服务大平台文档库》 online with zero persistence, and fetch user-specified DingTalk wiki documents directly into `global/source-materials/<subdir>` with deterministic background-color ✅/⭐ marking and cross-version mark carrying via `tools/dingtalk_wiki/wiki.ps1`.
---

# 《赛事服务大平台文档库》按需抓取与底色标注 (`league-platform-kb`)

使用 `.\tools\dingtalk_wiki\wiki.ps1` 访问钉钉知识库 **《赛事服务大平台文档库》**（`workspaceId: oqvGpl1AOlD1eGDy`）。

## 约束

- **不创建 `global/kb/`**，不擅自全量同步整个知识库。
- 仅在用户明确指定目标文件/节点、颜色规则与存放位置后，才执行 `fetch` 下载到 `global/source-materials/` 下的对应子目录（如 `current-requirement/`、`api-docs/`、`database-docs/` 等）；更新 `current-requirement/` 前按 `必读-需求文档版本管理规则.md` 先归档旧版到 `history-requirements/`。
- **双信号识别本轮变更**：判断当前冲刺变更范围时，不能只看背景色，必须同时核对 **线上背景色（`--mark-bg`）** 与 **冲刺轮次标注（如 `（16）`/`(16)`/`（十六）`，通过 `--sprint <轮次>` 交叉稽核）**；检查 `sprintAudit.unmarkedSprintSections` / `unmarkedBodyLines`（发现标了轮次但漏涂底色的内容）和 `sprintAudit.colorOnlySections`（复核仅有底色而无轮次标注的章节，排除误涂底色或确认未标轮次的权限表等）。
- 颜色框选优先由脚本按线上实时背景色确定性完成；**默认不启用 `--carry-marks`**（避免把线上已清除底色的往期需求重新标上 `✅`），仅当用户明确要求保留旧版手工 `✅` 时才传入 `--carry-marks`。
- `fetch` 导出 `adoc` 时默认自动在临时签名过期前把正文图片并发下载到 `--dest` 下的 `assets/` 目录并改写为本地相对路径（`assets/<uuid>.png`），确保人机均可永久离线读取图片。

## 常用操作

1. **查看目录（0 下载）**：`.\tools\dingtalk_wiki\wiki.ps1 probe [--folder-id <dirNodeId>]`
2. **在线搜索节点（0 下载）**：`.\tools\dingtalk_wiki\wiki.ps1 search "<关键词>"`
3. **扫色 + 轮次标注双信号核对（0 落盘）**：
   `.\tools\dingtalk_wiki\wiki.ps1 inspect-colors --node-id <nodeId> [--sprint <轮次>] [--mark-bg "#E4EDDB=✅"]`
4. **按指定背景色拉取并标注 + 轮次稽核（可选继承旧版 ✅）**：
   `.\tools\dingtalk_wiki\wiki.ps1 fetch --node-id <nodeId> --dest global/source-materials/current-requirement --output-name "<文件名>.md" --mark-bg "#E4EDDB=✅" [--mark-bg "#FCEFF3=⭐"] [--sprint <轮次>] [--carry-marks "<旧版PRD路径>"] --no-media`
