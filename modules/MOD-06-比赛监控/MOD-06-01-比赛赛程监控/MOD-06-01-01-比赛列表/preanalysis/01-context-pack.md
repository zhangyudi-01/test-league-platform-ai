# MOD-06-01-01 比赛列表 Context Pack

## 目标

建立 `MOD-06-01-01 比赛列表` 模块在测试点生成前的模块逻辑基线与上下文契约。本文件沉淀第 15 轮冲刺需求背景、监控主列表聚合与第 15 轮新增「需关注比赛统计（PBL658）」业务链路、既有 `match_monitoring` 接口自动化基线复用边界及实现/数据库实时核验事实，不改写需求原文，不生成正式测试点或测试用例。

## 资源索引

| 资源 ID | 可点击文件 | 用途 |
|---|---|---|
| SRC-MOD | [当前模块需求](../00-module-requirement-pack.md) | 比赛列表全部需求原文（第 15 轮 PRD 第 1737～1824 行） |
| SRC-GLOBAL | [项目全局上下文](../../../../../global/project-context.md) | 系统背景、四层数据模型、错误码、北单编辑赛事/赛季及主客互换审核不变量（§2.3、§7.5、§7.6）与测试规范 |
| SRC-PRD15 | [第 15 轮冲刺 PRD](../../../../../global/source-materials/current-requirement/竞猜赛事运营系统需求PRD文档-15轮冲刺.md) | 全文通读、通用需求、权限及相邻监控子章节定位 |
| SRC-API-BACKEND | [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json) | `/s-match`、`/s-match/attention`、`/s-match/live` 契约 |
| SRC-API-BFF | [data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json) | BFF 代理路径文档状态核对（待同步观察） |
| SRC-DB-LIVE | [实时数据库查询入口](../../../../../tools/db_schema/db_inspect.py) | 实库 `test2_newgoal` 表结构、索引与字典核验（2026-12-15） |
| SRC-CODE-CTRL | [SMatchController](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/monitor/SMatchController.java) | `/s-match`、`/s-match/attention`、`/s-match/live` 入口 |
| SRC-CODE-SVC | [SMatchService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/SMatchService.java) | 监控主列表、需关注比赛、五类计数、三态比分与 live 组装 |
| SRC-CODE-REPO | [SMatchRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SMatchRepository.java) | 主列表 SQL、未开奖比赛 SQL 与编号排序 |
| SRC-CODE-EVENT-REPO | [SEventRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SEventRepository.java) | 告警/变更/预警/事件计数与行标色事件 SQL |
| SRC-CODE-REMARK-REPO | [MMatchRemarkRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/MMatchRemarkRepository.java) | 监控备注（`remark_type=3`）查询入口 |
| SRC-CODE-STATUS | [SMatchStatus](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/SMatchStatus.java) | 40 项复合状态、基础状态映射与 `BD_PRIZED_STATUS_SET` |
| SRC-CODE-DRAFT-SVC | [BDBatchMatchupDraftService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/schedule/BDBatchMatchupDraftService.java) | 主客队名称、官网外链与原始/互换队名补充查询 |
| SRC-CODE-BFF-PROXY | [ProxyController](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java) | `/data-backend/s-match*` BFF 透传路由注册 |
| SRC-CODE-BFF-PERM | [PermissionMetadataService](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/service/auth/PermissionMetadataService.java) | `/data-backend/s-match/attention` 对齐主监控查询权限规则 |
| SRC-OLD-LIST-TEST | [既有监控列表测试脚本](../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/test_get_monitoring_list.py) | `/data-backend/s-match` 既有动态 SQL 预期与测试用例参考 |
| SRC-OLD-LIVE-TEST | [既有比赛进程测试脚本](../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/test_get_match_live.py) | `/data-backend/s-match/live` 既有进程测试脚本参考 |
| SRC-OLD-CONFTEST | [既有监控测试 Fixture](../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/conftest.py) | 独立奖期赛程造数与 `delete_bd_game_draw_data` 清理模式 |
| SRC-AUTO-LIST-ANALYSIS | [历史列表数据准备分析 V2](../../../../../global/source-materials/automation-contracts/data-bff/match-monitoring/legacy-match-list/查询结果数据准备需求分析V2.md) | 历史列表字段来源与边界分析（仅供演进对比） |
| SRC-PROTO-MAIN | [比赛列表主界面原型](../assets/a8c4814d-9129-4a19-9147-c2f6cdd453c7.png) | 主列表布局、关注按钮、表头筛选、工具栏按钮与标色示例 |
| SRC-PROTO-ATTENTION | [需关注比赛弹窗原型](../assets/d5f4fcf7-c839-4d43-9ca4-c723d4a1e1f5.png) | `25011期需关注比赛` 弹窗 12 列与【关闭】按钮 |
| CTX | [本 Context Pack](./01-context-pack.md) | 模块背景、能力、详细逻辑和边界 |
| RSU-INDEX | [原文需求单元映射](./02-sentence-test-point-map.md) | 原文单元和后续输入 |
| Q-INDEX | [问题确认清单](./03-clarification-questions.md) | 问题、答案和状态 |
| FC-INDEX | [Context Cards](./context-cards/README.md) | 可复用功能链路与契约卡片索引 |
| FC-001 | [北单监控主列表聚合与展示链路](./context-cards/FC-001-北单监控主列表聚合与展示链路.md) | 主列表查询、三态队序/比分、live 时钟、五类计数、标色与筛选链路 |
| FC-002 | [关注比赛统计与提示弹窗链路](./context-cards/FC-002-关注比赛统计与提示弹窗链路.md) | 第 15 轮 PBL658 关注比赛统计、弹窗展示与本地已读状态机 |
| FC-003 | [既有监控接口测试基线与进程衔接参考](./context-cards/FC-003-既有监控接口测试基线与进程衔接参考.md) | 既有自动化覆盖盘点、造数/清理模式与待补覆盖边界 |
| DC-INDEX | [Data Closures](./data-closures/README.md) | 最小业务数据路径索引与状态 |
| DC-001 | [北单监控主列表聚合数据闭包](./data-closures/DC-001-北单监控主列表聚合数据闭包.md) | `GET /data-backend/s-match` 主列表与派生字段数据闭包 |
| DC-002 | [需关注比赛统计数据闭包](./data-closures/DC-002-需关注比赛统计数据闭包.md) | `GET /data-backend/s-match/attention` 未开奖与五类计数数据闭包 |

## 当前阶段边界

### In Scope

- 第 15 轮增量功能（`✅` PBL658）：进入/手动刷新/切换奖期时的需关注比赛统计（`GET /data-backend/s-match/attention`）、未开奖且五类计数任一大于 0 口径、「有 {N} 场比赛需关注」按钮显隐、「{奖期号}期需关注比赛」弹窗展示与【关闭】本地已读及状态保留规则。
- 沿用的北单监控主列表查询条件（奖期默认与排列、自动刷新、运动项目多选、4 位数字编号范围、开赛时间分/秒默认补全、游戏筛选）与列表展示（编号去前导零正序不分页、赛事级别/简称外链、轮次、开赛时间、三态主客队顺序与外链、主客队排名、比赛状态与足球贝泰 live 时钟、三态半全场比分、赛果状态、五类计数列及 0 值置灰、开奖状态）。
- 沿用的行背景标色规则（开售后比赛提前红/推迟黄/延期取消中断腰斩橙、排除已解除、`data-computation` 与人工添加事件优先级、无事件时主客队与赛程不一致标绿）。
- 列表表头 9 项筛选（赛事简称、比赛状态、赛果状态、告警、变更、预警、事件、备注、开奖状态）、自动刷新保留筛选与滚动条位置、工具栏 6 个入口按钮与行内点击入口跳转。
- 既有自动化测试基线（`test_get_monitoring_list.py`、`test_get_match_live.py`、`conftest.py`）的复用边界梳理，以及对新增 `/s-match/attention` 接口的契约分析。

### Out of Scope

- 模块原文中已加删除线废弃的规则：图/上传赛果截图/查看截图（2.18、12、16）、监控记录列与点击外链自动记“无变动”监控记录（2.24、14 划线部分）、按告警级别填色旧规则（3）、置顶排序（2 划线部分）与点击置顶图标（22）、变更列“执行中”（2.20、18 划线部分）、事件列“同行”（2.22 划线部分）。
- 同父模块后续子章节的弹窗/子页面内部详细业务流程：`MOD-06-01` 下的 `(2) 填写监控记录`、`(3) 赛果审核`、`(4) 赛果确认`、`(5) 批量确认`、`(6) 赛果回退`、`(9) 比赛进程信息`（`/s-match/live` 详细进程解析）、`(10) 备注`、`(11) 赛果表区间段`；本模块仅覆盖列表触发按钮/点击状态进入这些流程的入口契约。
- 行内点击告警/变更/预警/事件超链接后在新标签页打开的目标管理页面内部规则（属 `MOD-07-异常管理` 与 `MOD-08-变更管理`）。
- 500 场比赛性能压测执行细节（已归入 `Q-INDEX` 执行准备项）与前端源码静态分析（当前仓库 `apps/league-ui` 未检出代码）。

## 资料优先级

1. **当前模块需求原文与原型**：`SRC-MOD`（含 `✅` 第 15 轮增量与 `~~删除线~~` 废弃项）及 `SRC-PROTO-MAIN`、`SRC-PROTO-ATTENTION`。
2. **第 15 轮需求全文共享规则**：`SRC-PRD15` 中的「通用需求」（列表页选择数量、校验失败提示、3s 防抖、比赛状态/开奖状态映射）、「系统权限」与「性能需求」。
3. **测试工程全局规范**：`SRC-GLOBAL`（断言四大合法依据、⭐ > ✅ > 删除线优先级、推断隔离到待确认清单、`ui + api + db + audit` 四层核验）。
4. **当前接口与实时数据库契约**：`SRC-API-BACKEND`、`SRC-DB-LIVE`（`2026-12-15` 实库元数据与字典）及后端/BFF 真实代码（`SRC-CODE-*`）。注：代码仅作实现映射与实现观察来源，当代码与 PRD/通用设计冲突时，不得以代码推翻需求。
5. **既有自动化脚本与历史分析**：`SRC-OLD-LIST-TEST`、`SRC-OLD-LIVE-TEST`、`SRC-OLD-CONFTEST`、`SRC-AUTO-LIST-ANALYSIS`，仅作造数模式、动态 SQL 预期与接口覆盖边界参考。

## 模块在需求全文中的背景与定位

全文读取记录：SRC-PRD15，已读第 1～4014 行（全文完整通读，含截断段补读）及两张模块原型图（SRC-PROTO-MAIN、SRC-PROTO-ATTENTION），缺口：无。

`MOD-06-01-01 比赛列表` 位于第 15 轮 PRD「比赛监控 > 比赛赛程监控 > （1）比赛列表（15）」，是北单业务开售期内的核心运营监控工作台。上游承接 `MOD-05-北单赛程管理` 已生成正式版并推进为「已开售」（`bd_batch.batch_sale_status = 1`）的赛程，下游串联人工监控记录、赛果双人审核与确认/批量确认/回退、告警/变更/预警/事件管理跳转、比赛进程查看、监控备注与赛果表区间段计算。第 15 轮冲刺（PBL658「监控列表提示」）在既有列表基础上新增「需关注比赛」独立统计入口与已读提示弹窗，帮助监控人员在进入或切换奖期时第一时间感知当前奖期未开奖且存在告警/变更/预警/事件/备注的比赛。

## 模块目标与能力

1. **奖期与多维度监控查询（沿用）**：按奖期（默认记住用户上次选择，否则取 `game_draw_id` 最大值）、运动项目多选、4 位数字编号范围、开赛时间范围及游戏类型查询对应奖期下全部已开售正式版赛程，按编号数值正序不分页展示。
2. **多源融合状态与三态主客队/比分视图（沿用）**：主客队名称、排名、半全场比分随「赛果未审核 -> 当前用户已审核 -> 赛果已确认」三态切换来源与顺序；足球比赛中状态实时融合贝泰直播时钟；比赛状态按标准化状态码映射至 8 种比赛状态与 2 种开奖状态。
3. **五类监控风险聚合与异常行标色（沿用）**：聚合未确认告警、待执行人工变更、预警、开售后贝泰/纳米异常预警事件、`remark_type=3` 监控备注 5 类计数，并按「开售后未解除异常事件（人工优先于系统采集）> 主客队与赛程不一致绿底」规则渲染行背景色。
4. **表头组合筛选、自动刷新与子流程调度（沿用）**：支持 9 列独立/组合表头筛选、定时自动刷新保持勾选/筛选/滚动条状态，以及工具栏 6 大操作与行内外链/弹窗/跨页跳转。
5. **需关注比赛统计与已读提醒（15 轮新增 `✅` PBL658）**：进入列表、手动刷新或切换奖期时统计当前奖期整期未开奖且五类计数任一大于 0 的比赛，通过「有 {N} 场比赛需关注」按钮与「{奖期号}期需关注比赛」弹窗集中提示，并以当前会话内存态实现关闭即已读、切换奖期/刷新页面重置的交互闭环。

## 已确认的详细逻辑

### 主链路

```text
[链路 1：监控主列表查询与聚合（沿用）]
进入/切换奖期/查询
  -> GET /data-backend/s-match（必传 gameDrawId，可选 sportIdList/matchNoStartNumber/matchNoEndNumber/matchStartTime/matchEndTime/gameType）
  -> 校验奖期存在 -> 查询 bd_game_draw + bd_batch(batch_sale_status=1) + bd_batch_matchup(matchup_unique_no IS NOT NULL) + s_match
  -> 批量补齐：m_season/m_competition/r_season_team/m_team（名称与外链）、五类计数（s_event/task/toto_account/m_match_remark）、
     event_match_check(当前用户最新 check_type=2)、标色事件（s_event JOIN task confirm_result!=2）、足球 beitai_football_match_live
  -> 前端按三态队序/比分规则、live 时钟规则、标色规则与 9 项表头筛选渲染列表（不分页，按编号数值正序）

[链路 2：需关注比赛统计与提示弹窗（15 轮新增 ✅ PBL658）]
进入列表 / 手动刷新页面 / 切换奖期
  -> GET /data-backend/s-match/attention（仅传 gameDrawId，独立于主列表查询与表头筛选条件）
  -> 校验奖期存在 -> 查询该奖期全部在售（1200/1270/1260 任一非空）且未开奖（sm.status_id NOT IN {1206,1306,1406,1506,1606}）比赛
  -> 复用 countMatchMonitorMetrics(matchIds) -> 过滤 warningCount/changeCount/preWarningCount/eventCount/remarkCount 任一 > 0 的比赛
  -> 补齐赛季/赛事名称与三态对齐主客队名称 -> 返回 SMatchAttentionResponse[]
  -> 若 N > 0 且当前进入未标已读，列表上方显示「有 {N} 场比赛需关注」按钮 -> 点击弹出「{奖期号}期需关注比赛」弹窗
  -> 点击【关闭】关闭弹窗，标记本次进入已读并隐藏按钮（保留列表查询/筛选/滚动条位置；自动刷新不重算，切换奖期/刷新页面重算）

[链路 3：列表交互与跨模块入口（沿用）]
勾选比赛 -> 工具栏【填写监控记录】/【赛果审核】/【赛果确认】/【批量确认】/【赛果回退】/【赛果表区间段】-> 进入对应子弹窗或页面
点击行内字段 -> 赛事/主客队外链开新页 | 比赛状态弹出进程弹窗(/s-match/live) | 告警/变更/预警/事件开新页 | 备注弹出备注框
```

### 逻辑说明

1. **查询条件与奖期下拉**：
   - 前端奖期下拉框展示全部奖期编号及其开售游戏，按 `game_draw_id` 倒序排列，默认选中用户上次选择，未选时取 `game_draw_id` 最大值（后端由 `BDGameDrawController` 提供奖期列表，`/s-match` 接收 `gameDrawId`）。
   - `gameType` 参数映射（`SMatchService.buildRequest`）：不传时置 `game1200=1, game1270=1, game1260=1`；传 `1200/1270/1260` 时仅对应位置 `1` 其余置 `0`，在 SQL 中按 `bbm.game1200_matchup_no` / `game1270_matchup_no` / `game1260_matchup_no` 非空过滤。
   - 编号范围支持最多 4 位数字且起止可相等；开赛时间精确到分，选择日期默认 `00:00:00-23:59:59`。
   - **实现观察（奖期 ID 校验与批次条件）**：`SMatchController.getSMatch` 仅校验 `gameDrawId` 非空及存在于 `bd_game_draw`（否则返回 `code=2`）；`SMatchRepository.findMatchByGameDrawId` 过滤 `bb.batch_sale_status = 1 AND bbm.matchup_unique_no IS NOT NULL`，未额外写 `bb.is_final_version = 1`（正常业务中只有已生成正式版才会有 `matchup_unique_no` 且可开售）。
2. **主列表字段来源与三态主客队/排名/比分规则**：
   - **编号**：提取 `matchup_unique_no` 第二段流水号并去除前导零（如 `25051-0001-A123456` -> `1`），按整数升序排列，不分页。
   - **赛事、轮次、开赛时间**：赛事级别、赛事简称（赛季 `bd_short_name`）与轮次取自正式赛程（`bd_batch_matchup` + `m_season` + `m_competition`），赛事级别为空时不显示；开赛时间按需求「标准化的比赛开赛时间」取 `s_match.match_time`（与主列表原型一致，区分于旧测试中的过时注释）。
   - **三态主客队顺序、排名与比分优先级（`SMatchService.getScore`）**：
     - 状态 1（赛果已确认 `bd_batch_matchup.match_result_status = 1`）：主客队取 `bd_batch_matchup` 顺序，比分取 `bd_batch_matchup`；若 `s_match.home_team_id` 与 `s_match.bd_matchup_home_team_id` 不一致则交换 `s_match` 的主客排名；
     - 状态 2（未确认但当前用户已审核 `event_match_check.check_type = 2`）：比分取当前用户最新一条审核记录 `change_info`；若 `event_match_check.bd_matchup_home_team_id` 非空且不等于 `s_match.home_team_id`，则主客队 ID 与排名同步对调；
     - 状态 3（未确认且当前用户未审核）：主客队、排名、半/全场比分均取 `s_match` 原值；无比分前端显示 `-`（接口为 `null`）。
     - **主客互换与审核方向不变量（`SRC-GLOBAL §7.6`）**：创建正式赛程时主动互换主客队（`team_reverse=1`）或生成正式赛程后数据源推送主客队交换事件，两类合法场景均恒满足 `s_match.bd_matchup_home_team_id == bd_batch_matchup.home_team_id == s_match.away_team_id`；且赛果审核记录 `event_match_check.bd_matchup_home_team_id`（`check_type=2`）强制必须与 `bd_batch_matchup.home_team_id` 一致、同账号同比赛仅维护单条记录。
   - **球队与赛事展示名称及外链（含 `SRC-GLOBAL §7.5` 编辑赛事/赛季口径）**：草稿页【编辑赛事】可调整赛事/赛季（同赛事改赛季年，或跨赛事同时改赛事与赛季；修改仅固化到 `bd_batch_matchup.manual_competition_id` / `manual_season_id`，不回写 `s_match`），生成正式赛程前强校验主/客队已在 `r_season_team` 完成 `manual_season_id` 关联。按产品已确认的监控模块既有口径：监控主列表与需关注弹窗的「赛事级别」「赛事简称」取正式赛程 `manual_competition_id` / `manual_season_id`，而「主/客队赛季北单全称」沿用 `s_match.season_id` 关联 `r_season_team`（`season_bd_team_name` 为空或原赛季无关联时返回 `null`，前端回退显示 `m_team.name_zh`）；主列表中赛事简称与主客队按基础信息配置的官网/媒体链接渲染为超链接，无链接时普通文本不可点击。
3. **比赛状态、开奖状态与足球贝泰 live 时钟**：
   - `matchBaseStatus` 取 `s_match.status_id` 百位整除值（`1000` 未开赛、`1100` 比赛中、`1200` 完场、`1300` 推迟、`1400` 中断、`1500` 腰斩、`1600` 取消、`1700` 待定）；`prized` 在 `status_id ∈ {1206, 1306, 1406, 1506, 1606}` 时为 `1`（已开奖），其余为 `0`（未开奖）。
   - 足球（`sportId = 1`）且 `matchBaseStatus = 1100`（比赛中）时读取 `beitai_football_match_live`：无 live 数据显示「比赛中」；`match_clock` 为空显示 `match_status`（为空则显示「比赛中」）；`match_clock` 非空且 `stoppage_clock` 为空时，若 `match_status` 为 `live/1st_half/2nd_half/overtime/1st_extra/2nd_extra` 则显示 `{match_clock}'`，否则显示 `match_status`（为空显示「比赛中」）；两者均非空显示 `{match_clock}'+{stoppage_clock}'`（只显示分钟）。
4. **五类监控计数精确口径（`SMatchService.countMatchMonitorMetrics` 供主列表与关注列表复用）**：
   - `warningCount`（告警）：`s_event INNER JOIN task`，`source_type = 's_match.match_id'`、`event_type IN (1, 2)`、`confirm_result = 0`。
   - `changeCount`（变更）：`s_event INNER JOIN task`，`source_type = 's_match.match_id'`、`event_type = 1`、`confirm_result = 1`、`task_status = 0`（待执行），且 `EXISTS (SELECT 1 FROM toto_account ta WHERE ta.account = t.create_account)`（排除系统自动创建任务）。
   - `preWarningCount`（预警）：`s_event INNER JOIN task`，`source_type = 's_match.match_id'`、`event_type = 3`。
   - `eventCount`（事件）：业务口径为统计该比赛开售后（`事件时间 >= 比赛开售事件时间`）且事件类型为结果（`event_type=1`）或信息（`event_type=3`）、来源为贝泰/纳米（`identity_data.sourceName IN ('贝泰', '纳米')`）的事件数；**实现观察**：后端 `SEventRepository` 当前按 `JSON_EXTRACT(identity_data, '$.eventName') = '比赛状态变更（开售）'` 定位开售事件且未在开售事件子查询中限定 `sourceName`，而既有测试脚本 `test_get_monitoring_list.py` 曾按 `reason_title = '比赛状态变更（开售）'` 写入/查询并加来源过滤；测试造数需兼顾 `$.eventName` 识别机制，不得以代码实现覆盖 PRD「开售后」业务定义。
   - `remarkCount`（备注）：`m_match_remark` 中 `remark_type = 3` 的条数。
5. **行背景标色规则（`SEventRepository.findBySourceIdInAndSaleStatusAndConfirmResult` + `SMatchService.buildEvent`）**：
   - 取开售后（`es.sale_status = 2`）、关联 `task.confirm_result != 2`（排除已解除）、`event_type IN (1, 3)` 且 `identity_data.taskType` 属于「比赛提前/比赛推迟/比赛延期/比赛取消/比赛中断/比赛腰斩」的事件；
   - 存在 `create_account != 'data-computation'` 的人工添加事件时，取其中 `update_time` 最大者；否则取 `data-computation` 事件中 `update_time` 最大者。
   - 颜色映射：比赛提前→红；比赛推迟→黄；比赛延期/取消/中断/腰斩→橙；无上述事件时，若列表中主客队与赛程不一致→绿（一致后取消）。
   - **实现观察**：由于 `SEventRepository` 使用 `INNER JOIN task`，没有对应 `task` 记录的纯系统事件不会进入 `seventEntity`（对应 PRD 4 自身标注「存在系统事件未被标注的问题，方案待定」，记入 `Q-003`）。
6. **需关注比赛统计与已读弹窗（15 轮新增 `✅` PBL658）**：
   - **前端触发与已读状态机（需求与 `Q-001` 已确认）**：进入监控列表、手动刷新页面、切换奖期时重新调用统计并重置已读标记；`N > 0` 时展示「有 {N} 场比赛需关注」按钮，`N = 0` 时隐藏；点击按钮弹出「{奖期号}期需关注比赛」弹窗（12 列不分页，按编号数值升序排列）；已由 `Q-001` 确认为**纯文本只读展示，不做外链、点击跳转或超链接置灰**；点击【关闭】关闭弹窗并置本地内存已读态为 `true`，隐藏按钮，不持久化到服务端，并保留主列表查询/筛选结果与滚动条位置；自动刷新不触发重算，也不重显已读按钮。
   - **独立于主列表条件**：统计范围为当前奖期全部未开奖（开奖状态非已开奖）且已开售的正式版比赛，不受主列表查询条件（运动项目/编号范围/时间/游戏）和表头 9 项筛选的影响。
   - **接口契约与权限对齐（基于需求补齐实现定位，非反向替代需求）**：后端接口 `GET /data-backend/s-match/attention` 入参仅 `gameDrawId`（必填），状态过滤映射为 `sm.status_id NOT IN (1206, 1306, 1406, 1506, 1606)`、复用 `countMatchMonitorMetrics` 过滤任一计数 `> 0` 的比赛并补齐 `seasonBdShortName`、`competitionShortNameZh` 与主客队名称；BFF `ProxyController` 已注册代理转发，`PermissionMetadataService` 已将其对齐至 `比赛监控 -> 比赛赛程监控 -> 查询` 权限点。
7. **实现观察（不作为需求断言，供测试定位与潜在缺陷暴露）**：
   - `SMatchRepository.findMatchByGameDrawId` 未显式写 `bb.is_final_version = 1`（依赖 `bb.batch_sale_status = 1 AND bbm.matchup_unique_no IS NOT NULL`）；按需求「正式版比赛」前提，造数与验证均须保持 `bb.is_final_version = 1`。
   - 依 `SRC-GLOBAL §7.5` 已确认的监控模块既有口径：`SMatchService.buildMatch` 与 `getAttentionMatches` 复用的两条球队名称查询分支——`listDraftMatchExpansionByMatchId`（已审核/已确认）与 `matchInfoByMatchId`（未审核）——内部均按 `s_match.season_id` 查询 `r_season_team`，而赛事级别与赛事简称取正式赛程 `bd_batch_matchup.manual_season_id` / `manual_competition_id`；产品确认暂不改造、不构成缺陷，测试按该双口径正向核验。
   - 依 `SRC-GLOBAL §7.6` 已确认的真实业务不变量，`getAttentionMatches` 第 389～405 行在「已审核未确认（复用 `draftExpansionMap`，读 `s_match.bd_matchup_home_team_id`）」与「未审核未确认（读 `uncheckedMatchInfoMap` 原始序）」分支，在 `s_match.bd_matchup_home_team_id == bd_batch_matchup.home_team_id` 且 `event_match_check.bd_matchup_home_team_id == bd_batch_matchup.home_team_id` 成立时行为正确，不构成缺陷；测试造数必须严守该不变量。
   - `data-bff-openapi.json` 尚未重新导出 `/data-backend/s-match/attention` 路径（但 `ProxyController.java` 与 `PermissionMetadataService.java` 已实际实现）。
   - `SMatchService.getMatchResultConfirmRecord` 属同级模块「赛果确认记录」，不在本模块范围。

## 已确认的理解边界

- 本模块所有断言遵循《必读-测试点编写规范.md》四大合法依据与《必读-需求包标记符号说明.md》（`⭐ > ✅ > 删除线`）；业务规则均以 PRD 与用户确认结论为权威，后端代码仅用于接口字段/状态码定位与实现观察记录。
- 业务规则 2.18、2.24、3、12、14 划线部分、16、22 以及 2 划线「置顶状态」、2.20/18 划线「和执行中」、2.22 划线「同行」均为废弃规则，不生成正向测试点。
- `Q-001` 已由用户确认为「纯文本只读，不做跳转」，需关注比赛弹窗中赛事简称、主客队全称及五类计数列按纯文本只读、无外链/跳转/置灰设计断言。
- `apps/league-ui` 前端仓库本地未检出，前端纯交互行为（自动刷新保持滚动条、表头筛选弹窗交互、按钮 3s 防抖、弹窗关闭保留列表状态）依托需求原文与原型定义测试点，在测试执行阶段于部署环境实测验证。
- 业务规则 2.25「置顶」列暂定待确认（`Q-002`），业务规则 4「存在系统事件未被标注的问题，方案待定」暂维持现状（`Q-003`），后续需求确认后再增量调整。

## 接口与数据库契约边界

- **主接口契约**：`GET /data-backend/s-match`（沿用，既有 `test_get_monitoring_list.py` 已实现自动化覆盖）与 `GET /data-backend/s-match/attention`（第 15 轮新增，已实现于 `SMatchController`/`SMatchService`、`ProxyController`、`PermissionMetadataService`，待补自动化覆盖）。
- **关联入口接口契约**：点击列表「比赛状态」调用 `GET /data-backend/s-match/live`（详细规则属后续章节 `(9) 比赛进程信息`）；奖期下拉列表依赖 `GET /data-backend/bd-game-draw`；页面/列表权限受 `toto_permission` 控制。
- **数据库契约**：测试库 `test2_newgoal`（MySQL 8.0，`utf8mb4_bin` 区分大小写，全库无物理外键），已通过 `SRC-DB-LIVE` 于 `2026-12-15` 核验全部 14 张关联表结构与索引及字典 `league_sport_id`。主列表与需关注统计均为只读聚合查询，测试造数与清理需遵循 `DC-001`、`DC-002` 独立奖期隔离策略。

## 原文、上下文和验证信息的边界

| 信息类型 | 保存位置 | 示例 |
|---|---|---|
| 需求原文 | 00-module-requirement-pack.md | 查询条件 1.1～1.6、关注比赛统计 23.41～23.47 |
| 模块逻辑与基线 | 01-context-pack.md | 三条主链路、五类计数口径、15 轮增量边界与实现观察 |
| 原文拆分与 RSU 映射 | 02-sentence-test-point-map.md | RSU-001～RSU-033、拆分决策表与来源覆盖检查 |
| 澄清问题与执行准备 | 03-clarification-questions.md | Q-001～Q-003、执行准备项（性能与环境验证） |
| 功能与复用链路卡片 | context-cards/ | FC-001（主列表）、FC-002（关注弹窗）、FC-003（既有自动化基线） |
| 最小业务数据闭包 | data-closures/ | DC-001（主列表聚合）、DC-002（需关注比赛统计） |

## 后续测试点生成输入规则

### 固定输入

每次为单个 `RSU-ID` 生成测试点时，必须先固定读取：

1. `SRC-GLOBAL` 项目全局上下文全文。
2. `SRC-MOD` 当前模块需求全文。
3. `CTX` 中的模块背景、模块能力、已确认详细逻辑和理解边界。
4. 当前 `RSU-ID` 的完整映射行。

### 动态输入

再按当前 `RSU-ID` 的「相关上下文」与「相关问题」解析读取：

- 声明的 `FC-ID`（`FC-001`、`FC-002`、`FC-003`）实际内容；
- 声明的 `DC-ID`（`DC-001`、`DC-002`）实际内容（涉及数据库查询/状态/排序/计数的 RSU 必读）；
- 声明的 `Q-ID`（`Q-001`、`Q-003`）当前状态与待确认处理约束；
- 卡片内引用的 OpenAPI、Java 代码与既有测试脚本仅作证据追溯索引，仅当当前 RSU 明确需要验证接口契约或底层 SQL 口径差异时按定位读取。

## 当前缺口

- `Q-002`（`pending`）：业务规则 2.25「置顶，显示当前用户的置顶状态」是否随规则 2/22 删除线一并废弃（用户反馈先暂定，待后续确认）。
- `Q-003`（`deferred`）：业务规则 4「存在系统事件未被标注的问题，方案待定」（用户反馈维持现状，待需求明确方案后再调整）。
- 工程与环境待办：`data-bff-openapi.json` 尚未同步导出 `/data-backend/s-match/attention`；既有自动化套件尚未补充 `GET /data-backend/s-match/attention` 用例；前端功能交互待测试环境部署后实测。
