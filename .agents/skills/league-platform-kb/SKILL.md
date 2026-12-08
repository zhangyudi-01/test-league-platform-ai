---
name: league-platform-kb
description: Browse, search, and inspect background colors of 《赛事服务大平台文档库》 online with zero persistence, and fetch user-specified DingTalk wiki documents directly into `global/source-materials/<subdir>` with deterministic background-color ✅/⭐ marking and cross-version mark carrying via `tools/dingtalk_wiki/wiki.ps1`.
---

# 《赛事服务大平台文档库》按需抓取与底色标注 (`league-platform-kb`)

使用 `.\tools\dingtalk_wiki\wiki.ps1` 访问钉钉知识库 **《赛事服务大平台文档库》**（`workspaceId: oqvGpl1AOlD1eGDy`）。

## 约束

- **不创建 `global/kb/`**，不擅自全量同步整个知识库。
- 仅在用户明确指定目标文件/节点、颜色规则与存放位置后，才执行 `fetch` 下载到 `global/source-materials/` 下的对应子目录（如 `current-requirement/`、`api-docs/`、`database-docs/` 等）；更新 `current-requirement/` 前按 `必读-需求文档版本管理规则.md` 先归档旧版到 `history-requirements/`。
- 颜色框选与旧版 `✅` 继承优先由脚本确定性完成；仅当 `carryReport.unmatchedCount > 0`（文本变动导致无法唯一匹配）时由 AI 介入定位复核。

## 常用操作

1. **查看目录（0 下载）**：`.\tools\dingtalk_wiki\wiki.ps1 probe [--folder-id <dirNodeId>]`
2. **在线搜索节点（0 下载）**：`.\tools\dingtalk_wiki\wiki.ps1 search "<关键词>"`
3. **扫色确认（0 落盘）**：`.\tools\dingtalk_wiki\wiki.ps1 inspect-colors --node-id <nodeId>`
4. **按指定背景色拉取并标注（可选继承旧版 ✅）**：
   `.\tools\dingtalk_wiki\wiki.ps1 fetch --node-id <nodeId> --dest global/source-materials/current-requirement --output-name "<文件名>.md" --mark-bg "#E4EDDB=✅" [--carry-marks "<旧版PRD路径>"] --no-media`
