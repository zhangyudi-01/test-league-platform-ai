# 需关注比赛统计列表接口分析

> operation：`GET /s-match/attention` (`getAttentionMatches`) / BFF：`GET /data-backend/s-match/attention`
> 分析状态：ready

## 1. 接口定位与结论摘要

本接口为第 15 轮冲刺新增（PBL658），用于查询指定北单奖期（`gameDrawId`）内全部**已开售正式版且开奖状态为「未开奖」**、且告警/变更/预警/事件/备注五类监控计数任一大于 0 的需关注比赛，返回精简 17 字段列表供列表页顶部统计按钮与「{奖期号}期需关注比赛」弹窗消费。

经用户在本接口分析阶段确认（见 [API-001 Q-001](./clarification-questions.md)），**本接口的数据逻辑严格以既有比赛监控列表查询（`GET /data-backend/s-match` 及自动化底座 [test_get_monitoring_list.py](../../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/test_get_monitoring_list.py) 的 `_get_s_match_base_list` + `_fill_extra_fields` SQL）为底座进行增量派生**：
1. 仅接收 `gameDrawId`（必填），去掉主列表查询条件（运动项目、编号范围、开赛时间、游戏）与表头 9 项筛选，保持按比赛编号流水号去除前导零后的数值正序、不分页返回；
2. 在监控列表底座上叠加两项增量筛选：**`prized = 0`**（`s_match.status_id NOT IN (1206, 1306, 1406, 1506, 1606)`）**AND 五类监控计数任一 `> 0`**（`warningCount / changeCount / preWarningCount / eventCount / remarkCount`）；
3. 输出字段精简拍平为 `SMatchAttentionResponse` 17 个字段（将 `relationsSeason.seasonBdShortName` 与 `relationsSeason.competitionShortNameZh` 上提至顶层，去除比分/排名/live/`seventEntity`/外链 URL 等弹窗不展示字段）；依据模块已确认结论 [Q-001](../../preanalysis/03-clarification-questions.md)，弹窗内所有字段均按**纯文本只读展示，不做外链或点击跳转**。接口纯只读、无写入或操作日志副作用。

---

## 2. 分析范围与依据

### 2.1 接口范围与相邻边界

- **本次分析 operation**：`data-backend` `GET /s-match/attention`（`operationId: getAttentionMatches`），管理端 BFF 暴露为 `GET /data-backend/s-match/attention`。
- **覆盖需求范围**：[RSU 映射](../../preanalysis/02-sentence-test-point-map.md)中的 `RSU-030`（整奖期未开奖 + 五类计数任一 > 0 过滤范围、独立于主列表查询与筛选）及 `RSU-032` 的弹窗数据契约与编号数值正序排序规则。
- **不在本接口范围**：
  - `RSU-031`、`RSU-033` 纯前端交互与状态机（顶部按钮「有 {N} 场比赛需关注」显隐、弹窗【关闭】本地内存已读态、自动刷新不重算、切奖期/手动刷新重置已读、关闭后保留主列表筛选与滚动条位置）；
  - 相邻接口：`GET /data-backend/s-match`（主监控列表）、`GET /data-backend/s-match/live`（比赛进程信息）、`GET /data-backend/bd-game-draw`（奖期下拉列表）、`GET /data-backend/s-match/result-confirm-record`（同级模块赛果确认记录）。

### 2.2 权威依据与参考来源清单

| 来源 | 用途与定位 | 版本/状态 |
|---|---|---|
| [当前模块需求](../../00-module-requirement-pack.md) | 最高权威：业务规则 2.7/2.8/2.10～2.13/2.19～2.23（列表展示与五类计数基准）及 23.41～23.47（✅ PBL658 关注比赛统计✅）、原型截图 `assets/d5f4fcf7-c839-4d43-9ca4-c723d4a1e1f5.png` | 15 轮 PRD 切片 |
| [模块问题清单](../../preanalysis/03-clarification-questions.md) | 最高权威：`Q-001`（`answered`）确认弹窗纯文本只读、不做外链与点击跳转；`Q-002`/`Q-003` 不涉本接口 | 已确认回填 |
| [API-001 问题清单](./clarification-questions.md) | 本接口已确认结论 `Q-001`（以监控列表 SQL 为数据逻辑底座进行增量派生与复用）；当前无待确认问题 | 已闭合 |
| [全局项目上下文](../../../../../../global/project-context.md) | 状态码映射规则（`xxyy` 复合状态与已开奖 5 态 `1206/1306/1406/1506/1606`）、三态审核/确认机制、错误码体系 | 全局基线 |
| [模块 Context Pack](../../preanalysis/01-context-pack.md) & [RSU 映射](../../preanalysis/02-sentence-test-point-map.md) | 五类计数明细口径、`RSU-030～RSU-033` 拆分归属 | `RSU-030`/`032` `captured` |
| [FC-002 关注比赛链路](../../preanalysis/context-cards/FC-002-关注比赛统计与提示弹窗链路.md) & [FC-003 既有基线](../../preanalysis/context-cards/FC-003-既有监控接口测试基线与进程衔接参考.md) | 复用本接口完整功能链路及既有 `test_get_monitoring_list.py` 造数注意事项 | 模块级直接复用 |
| [DC-002 需关注比赛统计数据闭包](../../preanalysis/data-closures/DC-002-需关注比赛统计数据闭包.md) | 复用全部 13 张表角色、Join Predicate、过滤契约、DP-001～DP-006 数据状态与隔离清理边界 | `ready`（直接复用） |
| [data-backend OpenAPI](../../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json) | 传输契约补齐：`#/paths/~1s-match~1attention/get` 与 `SMatchAttentionResponse` 17 字段定义 | 已导出 |
| [data-bff OpenAPI](../../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json) | 核实 BFF 文档同步状态：当前仅含 `/data-backend/s-match` 等路径，尚未同步导出 `/data-backend/s-match/attention` | 文档待同步 |
| [实时数据库核验](../../../../../../tools/db_schema/db_inspect.py) | 实库物理基准（`test2_newgoal` @ `2026-12-15`）：13 张业务表 + `toto_permission` #79 + 字典 `league_sport_id`（15 项）、`s_match_status`（40 项） | `2026-12-15` 实库核验 |
| [既有监控列表测试脚本](../../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/test_get_monitoring_list.py) | **用户确认的数据逻辑底座（监控列表查询底座）**：`_get_s_match_base_list`（L525～L732）与 `_fill_extra_fields`（L905～L1008），本接口在其上做「未开奖 + 五类计数任一 > 0 + 17 字段拍平投影」增量复用，并作为对照当前后端实现偏差的强基线 | 已确认复用底座 |
| [SMatchController](../../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/monitor/SMatchController.java)、[SMatchService](../../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/SMatchService.java)、[SMatchRepository](../../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SMatchRepository.java)、[SEventRepository](../../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SEventRepository.java)、[BDBatchMatchupDraftService](../../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/schedule/BDBatchMatchupDraftService.java)、[SMatchAttentionResponse](../../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/response/SMatchAttentionResponse.java)、[UnifiedExceptionHandler](../../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/UnifiedExceptionHandler.java)、[SMatchStatus](../../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/SMatchStatus.java)、[ProxyController](../../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java)、[PermissionMetadataService](../../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/service/auth/PermissionMetadataService.java) | 实现观察与偏差识别（严格不得作为业务预期权威）：核实参数绑定、SQL 条件、三分支队序逻辑、权限自动挂接与异常处理缺陷 | 仅作实现观察/缺陷识别 |

### 2.3 复用判定结论

- **直接复用模块卡片，不新建 `AFC`/`ADC`**：[FC-002](../../preanalysis/context-cards/FC-002-关注比赛统计与提示弹窗链路.md) 已完整承载本链路上下文，[DC-002](../../preanalysis/data-closures/DC-002-需关注比赛统计数据闭包.md) 已进入 `ready` 状态并覆盖全部 13 张物理表、Join 关系、状态过滤、`DP-001～DP-006` 数据准备/清理契约，本接口无需重复建设 `AFC` 或 `ADC`。

---

## 3. 请求与接口契约

### 3.1 BFF 外部入口与内部 Operation 差异

| 维度 | 管理端外部入口（`data-bff`） | 内部服务入口（`data-backend`） |
|---|---|---|
| HTTP 方法与路径 | `GET /data-backend/s-match/attention` | `GET /s-match/attention` |
| 路由注册与权限对齐 | `ProxyController`（L114、L243、L276 `mirrorRestGet`）已注册透传至 `data-backend`；`PermissionMetadataService`（L27、L62～L66）在加载 `/data-backend/s-match`（GET）权限时自动将 `/data-backend/s-match/attention` 绑定到同一权限点（实库 `toto_permission` ID=`79`，`比赛监控 -> 比赛赛程监控 -> 查询`，`level3="bsjk:bsscjk:query"`） | 无网关鉴权；从 `x-login-user` 解析当前账号。若未携带该请求头，`SMatchService.getAttentionMatches`（L344～L350）安全降级为“未审核”分支，不抛出异常 |
| 网关错误返回 | 未登录返 HTTP 200、`code=1002`；无权限返 HTTP 200、`code=1005` | 不适用 |
| 参数空白裁剪与操作日志 | 遵循网关统一 GET Query 过滤链；`mirrorRestGet` 无 `@OperationLog`，不写入 `toto_operation_record` | 不对参数做额外业务操作日志写入 |

### 3.2 请求参数契约

请求无 Request Body、无路径参数、无分页/排序/过滤参数（与主列表入参隔离）。

| 参数名 | 位置/类型 | OpenAPI 声明 | 业务约束与校验顺序 | 边界说明 |
|---|---|---|---|---|
| `gameDrawId` | `query` / `integer(int32)` | `required: false` | **业务必填**：1. 先校验非空（`null`）；2. 再校验存在于 `bd_game_draw.game_draw_id` | OpenAPI 层虽声明 `required: false`（与 Controller `@RequestParam(required = false)` 一致），但业务上缺失仍会拦截报错；不能从 OpenAPI `required: false` 推断可省略 |

### 3.3 错误返回与结果码契约

| 错误场景 | 触发条件 | HTTP 状态与业务返回 | 契约归属说明 |
|---|---|---|---|
| `gameDrawId` 缺失或空值 | 未传 `gameDrawId` 或传 `?gameDrawId=` | HTTP 200，`code=2`，`message="奖期ID不可为空"`，`data=null` | 既有 `/s-match` 同族校验文案（`validGetSMatch`）与 `data-backend-openapi.json` 一致 |
| 奖期不存在 | `gameDrawId` 在 `bd_game_draw` 中无记录（含 `0`、负数或已删除奖期 ID） | HTTP 200，`code=2`，`message="奖期不存在"`，`data=null` | 业务校验错误 |
| 非整数 / int32 溢出绑定错误 | 传 `?gameDrawId=abc` 或超出 `int32` 范围数值 | 权威通用预期：参数校验错误应返回受控业务 `code=2` | 见 **§7.1 已知实现偏差**：当前 Controller 直接绑定 `Integer`，未经过统一 `BindException` 转换 |
| 登录态失效 / 权限不足 | 未登录或账号无 `bsjk:bsscjk:query` 权限 | BFF 网关统一返回 `code=1002` / `code=1005` | 归属统一鉴权/权限专项，不在本接口展开角色矩阵 |
| 未捕获服务异常 | 数据库/反序列化异常 | HTTP 200，`code=31`，`data=null` | 见 **§7.1**：`identity_data` 非法 JSON 风险 |

---

## 4. 业务规则与数据处理流程

### 4.1 核心数据流转图

```mermaid
flowchart TD
    A["1. 校验 gameDrawId 非空且存在于 bd_game_draw"] --> B["2. 查询奖期下已开售正式版赛程 (bd_batch + bd_batch_matchup + s_match)"]
    B --> C["3. 排除已开奖状态 (status_id NOT IN 1206,1306,1406,1506,1606)"]
    C --> D["4. 计算五类监控计数 (告警/变更/预警/事件/备注)"]
    D --> E["5. 仅保留任一计数大于 0 的需关注比赛"]
    E --> F{"6. 命中集合是否为空"}
    F -- "是" --> G["返回 code=0, data=[]"]
    F -- "否" --> H["7. 按三态赛果规则确定主客队顺序与名称 + 补齐赛季/赛事简称"]
    H --> I["8. 按比赛编号流水号数值升序返回 (不分页)"]
```

### 4.2 逐步骤业务规则说明

1. **奖期存在性校验**：仅接受 `gameDrawId`；若为空或 `bd_game_draw` 中无对应记录，直接返回 `code=2`。
2. **全奖期已开售正式版未开奖范围筛选（RSU-030）**：
   - 范围覆盖指定 `gameDrawId` 下全部 `bd_batch.batch_sale_status = 1` 且需求口径要求为正式版（`bd_batch.is_final_version = 1`，**实现偏差见 §7.1**）的赛程记录（`bd_batch_matchup`），且 `matchup_unique_no IS NOT NULL`、至少隶属于三大游戏之一（`game1200_matchup_no` / `game1270_matchup_no` / `game1260_matchup_no` 任一非空）。
   - **独立于主列表条件**：不接收、不应用主列表的运动项目、编号起止、开赛时间起止、游戏类型及前端表头 9 项筛选条件；同一奖期内多已开售批次自动合并。
   - **未开奖过滤**：关联 `s_match` 后排除所有已开奖状态码——`{1206, 1306, 1406, 1506, 1606}`（对应完场/推迟/中断/腰斩/取消的「已开奖」状态，与字典 `s_match_status` 及《全局上下文》完全一致；其他 35 项状态及未开奖状态均保留）。
3. **五类监控计数口径与关注条件过滤（PRD 2.19～2.23 & 23.41）**：
   - 五类计数与主监控列表严格一致（`warningCount > 0 || changeCount > 0 || preWarningCount > 0 || eventCount > 0 || remarkCount > 0` 即纳入需关注列表）：
     - `warningCount`（告警）：`s_event` 关联 `task`，`source_type = 's_match.match_id'`、`event_type IN (1, 2)`（比赛异常/数据异常）、`confirm_result = 0`（未确认）。
     - `changeCount`（变更）：`s_event` 关联 `task`，`source_type = 's_match.match_id'`、`event_type = 1`、`confirm_result = 1`（已确认）、`task_status = 0`（待执行，废弃「和执行中」），且 `EXISTS (SELECT 1 FROM toto_account ta WHERE ta.account = t.create_account)`（排除系统自动创建任务；账号比对受 `utf8mb4_bin` 区分大小写）。
     - `preWarningCount`（预警）：`s_event` 关联 `task`，`source_type = 's_match.match_id'`、`event_type = 3`。
     - `eventCount`（事件）：**业务口径**为开售后（`事件时间 >= 比赛开售事件时间`）且 `event_type IN (1, 3)`（比赛异常/预警）、异常渠道为贝泰或纳米（`identity_data.sourceName IN ('贝泰', '纳米')`，废弃「同行」）的事件条数。
     - `remarkCount`（备注）：`m_match_remark` 中 `remark_type = 3`（比赛监控备注）的全账号备注总条数。
   - **多类同时命中不重复计数比赛**：单场比赛同时命中多类计数时，只返回 1 条比赛记录（列表总条数 `N` 即弹窗按钮「有 {N} 场比赛需关注」中的 `N`）。
4. **赛事、赛季与三态主客队名称规则（PRD 2.10～2.13 & 23.43）**：
   - **赛事简称**：按 `bd_batch_matchup` 所属赛季 `m_season.bd_short_name` 展示（接口同时返回 `competitionShortNameZh`）。
   - **三态主客队顺序（最高权威为 PRD 2.13）**：
     1. 赛果已确认（`bd_batch_matchup.match_result_status = 1`）：主客队顺序与赛程确认结果（`bd_batch_matchup`）一致；
     2. 赛果未确认且当前用户已审核（`event_match_check.check_type = 2` 且 `create_account = 当前登录账号`）：主客队顺序与当前用户审核结果顺序（`bd_matchup_home_team_id`）一致；
     3. 赛果未确认且当前用户未审核：主客队顺序与标准化比赛信息（`s_match.home_team_id` / `away_team_id`）一致，不暴露其他账号尚未确认的审核方向。
     - **主客队交换前置不变量（实证对齐 `SMatchEntity`、`EventMatchCheckService` 与 `common/monitoring_data.py`）**：业务上仅存在两类主客队不一致场景——① **创建正式赛程时互换主客队**（`bd_batch_matchup.team_reverse = 1` 且 `s_match.bd_matchup_home_team_id` 赋值为赛程主队即 `s_match.away_team_id`）；② **生成正式赛程后数据源发生主客队交换事件**（数据采集服务更新 `s_match.home_team_id` / `away_team_id`，同样导致 `s_match.bd_matchup_home_team_id == s_match.away_team_id == bd_batch_matchup.home_team_id`）。后端据此通过 `s_match.bd_matchup_home_team_id != s_match.home_team_id` 判断是否主客交换；同时监控列表提交赛果审核强制校验 `event_match_check.bd_matchup_home_team_id == bd_batch_matchup.home_team_id`（`EventMatchCheckService` L399）且同一用户对同一比赛仅更新/保留单条赛果审核记录（L291）。
   - **主客队显示名称**：优先取比赛所属正式赛程赛季关联的 `r_season_team.season_bd_team_name`（北单全称），为空时回退展示 `m_team.name_zh`（球队中文全称）。（**相关代码实现偏差见 §7.1 第 2 项**）
5. **排序与编号格式（PRD 2.7 & 23.43）**：
   - 列表不分页，按 `matchup_unique_no` 第二段流水号去除前导零后的**数值**升序排列（如 `...-0005-...` < `...-0012-...` < `...-0256-...`，不能按字典序 `"10" < "2"`）。

### 4.3 与主列表底座 SQL 的增量映射关系

本接口直接复用 [test_get_monitoring_list.py](../../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/test_get_monitoring_list.py) 主列表查询底座（`_get_s_match_base_list` + `_fill_extra_fields`），差异仅体现在以下增量裁剪与筛选投影：

| 底座查询模块 | 主列表底座写法（`test_get_monitoring_list.py`） | 本接口复用 / 增量派生口径 | 依据与复用约束 |
|---|---|---|---|
| 入参与作用域（L585～L730） | `bm.game_draw_id = %s` + `sportIdList` / `matchNo*` / `matchTime*` / `gameType` 动态过滤 | **仅保留 `gameDrawId`**，剥离全部主列表动态查询筛选与前端表头筛选 | PRD 23.41 + API `Q-001` |
| 正式版与开售（L581～L587） | `bb.is_final_version = 1 AND bb.batch_sale_status = 1` + `matchup_unique_no` 与游戏编号非空 | **完全复用** | PRD 2 + 底座 SQL（当前实现缺少 `is_final_version=1` 见 §7.1） |
| 开奖状态筛选（L665～L668） | 计算 `prized`（`1206/1306/1406/1506/1606 -> 1`，否则 `0`）后全部返回 | **新增增量条件**：仅保留 `prized = 0`（`status_id NOT IN (1206, 1306, 1406, 1506, 1606)`） | PRD 23.41 + API `Q-001` |
| 五类计数统计（L735～L1001） | 补齐 `warningCount` / `changeCount` / `preWarningCount` / `eventCount` / `remarkCount` | **完全复用口径，新增过滤**：仅保留 `warningCount + changeCount + preWarningCount + eventCount + remarkCount > 0`（任一 > 0） | PRD 23.41（`eventCount` 开售事件识别见 §7.2） |
| 三态主客队与名称（L528～L608、L682～L690） | `latest_user_check`（`update_time/check_id`）+ `display_home/away_team_id` + `rt.manual_season_id = mb.manual_season_id` | **三态队序完全复用**；球队北单全称经产品确认按监控模块既有口径改用 `s_match.season_id` 查 `r_season_team`（赛事简称仍用 `manual_season_id`，详见 §7.2，不构成偏差；另注意 `r_season_team` 缺失行返回 `null` 与主客队交换前置不变量） | PRD 2.13 + 产品确认 |
| 赛季/赛事字段（L763～L792） | `_query_relations_season` 返回嵌套 `relationsSeason` 对象 | 仅保留并**上提拍平**为顶层 `seasonBdShortName` 与 `competitionShortNameZh` | `SMatchAttentionResponse` + `Q-001` |
| 剔除的底座模块 | `beitaiFootballMatchLiveDTO`、`seventEntity`、排名、半/全场比分、`matchResultStatus`、`prized`、外链 URL、排序权重 | **全部不查询、不返回** | `SMatchAttentionResponse` + 模块 `Q-001` |
| 排序（L731） | `ORDER BY mb.match_no_number` ASC，不分页 | **完全复用** | PRD 2.7 & 23.43 |

---

## 5. 响应字段与结果分支

### 5.1 顶层响应包与列表元素字段（`CommonResult<List<SMatchAttentionResponse>>`）

| 字段路径 | 类型 | 弹窗列映射 | 业务含义与来源表字段 | 空值 / 条件语义 |
|---|---|---|---|---|
| `code` | `integer` | — | 业务状态码：`0` 成功；`2` 参数校验失败；`31` 服务异常；`1002`/`1005` 网关鉴权拦截 | 必返非空 |
| `message` | `string` | — | 状态描述（成功为 `"OK"`） | 必返非空 |
| `data` | `array<object>` \| `null` | 弹窗表格数据源 | 需关注比赛列表；成功无命中时为 `[]`，失败时为 `null` | 成功非空数组，失败为 `null` |
| `data[].matchId` | `integer` | — | 标准化比赛 ID（`s_match.match_id`） | 非空 |
| `data[].matchNo` | `string` | 编号 | `matchup_unique_no` 第二段流水号去前导零后的数字字符串（如 `"5"`） | 非空 |
| `data[].matchupUniqueNo` | `string` | — | 18 位北单比赛唯一编号（`bd_batch_matchup.matchup_unique_no`） | 非空 |
| `data[].sportId` | `integer` | 运动项目 | 运动项目 ID（`s_match.sport_id`），对照实库字典 `league_sport_id` | 非空 |
| `data[].seasonBdShortName` | `string` \| `null` | 赛事简称 | 赛季北单简称（`m_season.bd_short_name`） | 赛季不存在或未维护北单简称时为 `null` |
| `data[].competitionShortNameZh` | `string` \| `null` | — | 赛事中文简称（`m_competition.short_name_zh`） | 对应赛事缺失时为 `null` |
| `data[].bdRound` | `string` | 轮次 | 赛程轮次（`bd_batch_matchup.bd_round`） | 非空 |
| `data[].matchTime` | `string(date-time)` | 开赛时间 | 标准化开赛时间（`s_match.match_time`） | 遵循 `s_match` 可空性，赛程比赛通常非空 |
| `data[].homeSeasonBdTeamName` | `string` \| `null` | 主队全称（首选） | 主队在北单赛季的北单全称（`r_season_team.season_bd_team_name`） | 未配置赛季球队关系时为 `null` |
| `data[].awaySeasonBdTeamName` | `string` \| `null` | 客队全称（首选） | 客队在北单赛季的北单全称（`r_season_team.season_bd_team_name`） | 未配置赛季球队关系时为 `null` |
| `data[].homeTeamNameZh` | `string` \| `null` | 主队全称（回退） | 主队中文全称（`m_team.name_zh`） | 当 `homeSeasonBdTeamName` 为空时由前端展示 |
| `data[].awayTeamNameZh` | `string` \| `null` | 客队全称（回退） | 客队中文全称（`m_team.name_zh`） | 当 `awaySeasonBdTeamName` 为空时由前端展示 |
| `data[].warningCount` | `integer` | 告警 | 未确认告警数量（含比赛异常与数据异常） | 无则 `0`（纯文本显示 `0`，不置灰不跳转） |
| `data[].changeCount` | `integer` | 变更 | 待执行人工变更数量 | 无则 `0`（纯文本显示 `0`） |
| `data[].preWarningCount` | `integer` | 预警 | 预警任务数量 | 无则 `0`（纯文本显示 `0`） |
| `data[].eventCount` | `integer` | 事件 | 开售后贝泰/纳米结果或预警事件数量 | 无则 `0`（纯文本显示 `0`） |
| `data[].remarkCount` | `integer` | 备注 | 比赛监控备注数量（`remark_type=3`） | 无则 `0`（纯文本显示 `0`） |

> 口径确认：按模块 [Q-001](../../preanalysis/03-clarification-questions.md)，`SMatchAttentionResponse` 刻意不返回 `competitionLevel`、官网/媒体外链 URL 及主客队排名字段；弹窗内赛事简称、主客队全称与 5 类计数均按纯文本只读展示。

### 5.2 结果分支清单

1. **成功有数据**：HTTP 200，`code=0`，`data=[...]`（元素按 `matchNo` 整数值升序排列，长度等于需关注比赛数 `N`）。
2. **成功空结果（按钮隐藏场景）**：奖期内无已开售正式版比赛、全部在售比赛均已开奖、或所有未开奖比赛的 5 类监控计数全为 `0` 时，均返回 HTTP 200、`code=0`、`data=[]`。
3. **业务参数错误**：`gameDrawId` 为空或不存在时返回 HTTP 200、`code=2`、`data=null`。
4. **网关认证/权限拦截**：BFF 返回 `code=1002`（未登录）或 `code=1005`（无查询权限）。
5. **服务异常**：后端未捕获异常返回 HTTP 200、`code=31`、`data=null`。

---

## 6. 职责边界与副作用

### 6.1 责任划分矩阵

| 责任归属 | 具体范围 | 是否纳入本接口单接口测试 |
|---|---|---|
| 本接口后端契约 | `gameDrawId` 必填与存在性校验；全奖期多批次聚合（独立于主列表筛选）；正式版已开售未开奖过滤；五类监控计数精确计算与任一 `>0` 筛选；三态主客队顺序及名称映射；数值正序不分页排序 | **是** |
| BFF 统一鉴权与权限 | 登录态检查（`code=1002`）与 `PermissionMetadataService` 对 `permission_id=79`（`bsjk:bsscjk:query`）的权限映射拦截（`code=1005`） | **否**（仅记录 URL 与权限点依赖，归属统一鉴权/权限专项与前端权限测试） |
| 前端 UI 与状态机 | 按钮文案「有 {N} 场比赛需关注」渲染及 `N=0` 隐藏；弹窗标题「{奖期号}期需关注比赛」；`sportId` 转运动名称、空赛季队名回退 `teamNameZh`；纯文本只读无外链/无级别圆标/0 值不置灰（`Q-001`）；点击【关闭】本地内存置已读、自动刷新不重算、刷新/切奖期重置、列表条件与滚动条保留 | **否**（归属前端功能测试；接口只负责返回准确的数据源列表） |
| 相邻模块与接口 | 主列表 `GET /data-backend/s-match`（筛选/比分/live/背景色）、进程 `GET /data-backend/s-match/live`、告警/变更/备注写入操作 | 仅通过数据库状态准备/联动验证计数变化，不重测相邻接口校验规则 |

### 6.2 读写副作用与并发语义

- **严格只读、零写副作用**：本接口仅查询 `bd_game_draw`、`bd_batch`、`bd_batch_matchup`、`s_match`、`m_season`、`m_competition`、`r_season_team`、`m_team`、`event_match_check`、`s_event`、`task`、`toto_account`、`m_match_remark`；不修改任何表，不触发 Envers `audit_*` 记录，也不向服务端写入弹窗「已读状态」，不写入 `toto_operation_record` 操作日志。
- **可重复与账号隔离**：只读查询幂等。未确认赛程的主客队顺序严格按当前登录账号（`event_match_check.create_account`）隔离，并发请求互不干扰；五类监控计数与已确认赛程对所有账号一致。

---

## 7. 来源差异、假设与待确认问题

### 7.1 已知实现偏差与潜在缺陷（不得作为预期）

以下事项均来自新实现源码或 SQL 与权威依据（PRD + 用户确认的主列表查询底座 SQL `test_get_monitoring_list.py` + 既定通用设计）的比对，**严禁将偏差表现写成正常业务预期**：

| 偏差项 | 权威预期依据（PRD / 主列表底座 SQL / 既有旧通用设计） | 当前新实现 / OpenAPI 偏差表现 | 测试处理要求 |
|---|---|---|---|
| 1. 未显式过滤 `bd_batch.is_final_version = 1` | PRD 2 & 23.41，以及主列表底座 SQL（`test_get_monitoring_list.py` L586：`AND bb.is_final_version = 1`）与 [DC-002](../../preanalysis/data-closures/DC-002-需关注比赛统计数据闭包.md) `E-001`：仅查询「正式版」已开售比赛 | `SMatchRepository.findUnprizedMatchByGameDrawId`（L360～L373）仅过滤 `bb.batch_sale_status = 1 AND bbm.matchup_unique_no IS NOT NULL`，未写 `bb.is_final_version = 1` | 测试造数应同时包含正式版与非正式版对照组（如历史草稿/未标记 `is_final_version=1` 的异常批次），按权威预期不应返回非正式版，若被错误返回则上报缺陷 |
| 2. 非整数/溢出 `gameDrawId` 参数绑定异常 | 既定通用错误规范：非法参数绑定应由统一异常处理器返回受控 `HTTP 200 + code=2`（对比主列表 `SMatchRequest` 绑定失败触发 `BindException` 由 `UnifiedExceptionHandler` L40 转为 `code=2`） | `SMatchController.getAttentionMatches` 使用独立标量参数 `@RequestParam(required = false) Integer gameDrawId`（L90）；`UnifiedExceptionHandler`（L21～L47）未处理 `MethodArgumentTypeMismatchException`，直接触发 Spring 默认错误响应（HTTP 400 / BFF 转 `code=400`） | 按权威通用预期构造非数字/超 `int32` 用例并识别当前 400 包装缺陷；不把 HTTP 400/BFF `code=400` 写成正常合理预期 |

### 7.2 来源补充、实现观察与未实测假设

- **编辑赛事/赛季后赛事简称与球队北单全称双口径确认（不构成偏差）**：
  - 经产品确认，草稿「编辑赛事」功能系后期新增，比赛赛程监控模块（含主列表 `GET /s-match` 与需关注弹窗 `GET /s-match/attention`）仅将**赛事级别、赛事简称**切换为取正式赛程 `bd_batch_matchup.manual_season_id` / `manual_competition_id`，**主/客队赛季北单全称沿用 `s_match.season_id` 查询 `r_season_team`**（`BDBatchMatchupDraftService.listDraftMatchExpansionByMatchId` 与 `matchInfoByMatchId` 现行行为，暂不改造、不作为接口缺陷）；当 `s_match.season_id` 下无关联记录时返回 `null` 由前端回退 `m_team.name_zh`。测试方案与动态预期 SQL 须按该已确认双口径正向校验。
- **主客队交换与审核不变量确认（不构成偏差）**：
  - 两种合法业务场景（创建正式赛程时互换主客队、`team_reverse=1`；生成正式赛程后数据源主客交换事件）均满足 `s_match.bd_matchup_home_team_id == bd_batch_matchup.home_team_id == s_match.away_team_id`；`SMatchEntity.buildMatchRelationMatchupTeam()` 据此产出交换信息。且 `EventMatchCheckService`（L399、L291）强制审核方向必须与正式赛程一致，同一审核人+比赛仅保留单条记录；因此 `SMatchService.getAttentionMatches`（L388～L405）按 `listDraftMatchExpansionByMatchId` 返回已审核主客序、`matchInfoByMatchId` 返回未审核原始序、`Collectors.toMap(..., (a, b) -> a)` 在上述不变量成立时均为正确行为，造数与测试方案必须满足上述不变量，不得构造脱离赛程私自换向或同人双审核记录的伪场景。
- **复用主列表底座 SQL（`test_get_monitoring_list.py`）时的两项防坑核对点**：
  1. **`r_season_team` 整行缺失时的接口字段差异**：在 `test_get_monitoring_list.py` L601～L608 中，若 `r_season_team` **整行不存在**（`rt1.manual_team_id IS NULL`），主列表 SQL 将 `homeSeasonBdTeamName` 兜底填为 `mt1.name_zh`（而当行存在且 `season_bd_team_name IS NULL` 时返 `None`）；但后端 `BDBatchMatchupDraftService`（L592～L599、L737～L744）与 `SMatchService.getAttentionMatches` 在整行不存在时**均返回 `null`**（由前端按 `homeTeamNameZh` 回退展示）。在复用 `_get_s_match_base_list` 作为本接口动态预期 SQL 时，应将 `homeSeasonBdTeamName` / `awaySeasonBdTeamName` 对齐为直接取 `rt1.season_bd_team_name` / `rt2.season_bd_team_name`（仅在行存在 `season_bd_team_name` 非空时非 `null`，其余场景断言 `null` 且验证 `homeTeamNameZh` / `awayTeamNameZh` 非空供前端兜底）。
  2. **`eventCount` 开售事件定位条件对齐**：`test_get_monitoring_list.py` L971～L976 通过 `se2.event_type = 0 AND se2.reason_title = '比赛状态变更（开售）' AND (identity_data LIKE '%贝泰%' OR '%纳米%')` 查找开售时间；而后端 `SEventRepository.findBySourceIdInAndSaleStatus`（L132/L149）使用 `JSON_UNQUOTE(JSON_EXTRACT(identity_data, '$.eventName')) = '比赛状态变更（开售）'`（且不限开售事件来源、外层按 `event_type IN (1, 3)` + `sourceName` 过滤）。后续复用该底座 SQL 时，**自动化造数必须同时写入 `reason_title = '比赛状态变更（开售）'`、`identity_data.eventName = '比赛状态变更（开售）'` 与来源标识**，避免预期 SQL 与后端 SQL 对不上。
- **其他实现观察**：
  - **`identity_data` 非法 JSON 容错**：`isValidMonitorEventSource`（L472）未捕获 `gson.fromJson` 解析异常，遇非法 JSON 会导致整奖期统计返回 `code=31`；造数默认保持 `identity_data` 为合法 JSON。
- **与底座 SQL 一致的设计约定（确认非偏差）**：
  - **人工变更计数 `toto_account` 过滤口径**：`SEventRepository.findBySourceTypeAndSourceIdInAndTaskStatus`（L46）与 `test_get_monitoring_list.py` L931–L933 完全一致，均为 `EXISTS (SELECT 1 FROM toto_account ta WHERE ta.account = t.create_account)`（不加 `ta.is_deleted = 0`），用于判断任务是否由人工账号创建而非系统自动创建，直接复用底座 SQL 即可。
- **OpenAPI 契约补齐（PRD 未写明细节）**：
  - 接口路径 `/s-match/attention`、响应 DTO `SMatchAttentionResponse`（17 字段结构及 `matchupUniqueNo` 冗余输出）由 [data-backend OpenAPI](../../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json) 补齐。
  - `gameDrawId` 为空返回 `"奖期ID不可为空"`、不存在返回 `"奖期不存在"`，沿用既定 `/s-match` 参数校验提示语（非强推通用 `{字段名称}不能为空` 覆盖既有同 Controller 接口，若后续统一改造提示文案再同步调整）。
- **文档同步待办**：
  - [data-bff OpenAPI](../../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json) 尚未重新导出 `/data-backend/s-match/attention`，但 BFF 路由（`ProxyController`）与权限联动（`PermissionMetadataService`）已在源码实现；正式联调时需核验测试环境 BFF 镜像是否包含该提交并建议研发同步导出 OpenAPI 文档。
- **其他实现观察**：
  - `findUnprizedMatchByGameDrawId` SQL 条件 `sm.status_id NOT IN (:prizedStatusIds)` 在 SQL 层会顺带过滤 `sm.status_id IS NULL`（因 `NULL NOT IN (...)` 为 `UNKNOWN`）；Service 层第 310 行额外做了 `statusId == null` 放行防御，实库中正式版在售比赛 `status_id` 均为非空标准码（如 `1003`、`1103`、`1203` 等）。
  - `SMatchAttentionResponse` OpenAPI schema 未显式声明 `required` 和 `nullable: true`，`seasonBdShortName`、`competitionShortNameZh`、`homeSeasonBdTeamName`、`awaySeasonBdTeamName` 等可空字段序列化时可能返回 `null`（不可盲目套用严格非空 JSON Schema 校验）。
- **待确认问题引用**：本接口当前无待确认问题（见 [API-001 问题清单](./clarification-questions.md)）；模块 `Q-001` 与接口 `Q-001` 均已确认，模块 `Q-002`/`Q-003` 不影响本接口。

---

## 8. 测试方案交接

- **可复用上游产物与底座 SQL**：
  - 数据逻辑与自动化底座：直接复用 [test_get_monitoring_list.py](../../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/test_get_monitoring_list.py)（`_get_s_match_base_list` + `_fill_extra_fields`），去掉主列表查询参数，叠加 `prized == 0`、`any count > 0` 与 17 字段拍平投影（并按 §7.2 修正 `r_season_team` 整行缺失取值及兼顾 `$.eventName` 造数）。
  - 功能链路卡：[FC-002 关注比赛统计与提示弹窗链路](../../preanalysis/context-cards/FC-002-关注比赛统计与提示弹窗链路.md)、[FC-003 既有监控接口测试基线与进程衔接参考](../../preanalysis/context-cards/FC-003-既有监控接口测试基线与进程衔接参考.md)
  - 最小数据闭包：[DC-002 需关注比赛统计数据闭包](../../preanalysis/data-closures/DC-002-需关注比赛统计数据闭包.md)（`ready`，可直接供 `api-test-plan` 与 `api-test-automation-design` 引用）
- **后续测试方案核心覆盖方向**：
  1. **过滤范围与独立性**：`gameDrawId` 必填与不存在校验；多批次聚合；仅未开奖（排除 `1206/1306/1406/1506/1606`）且已开售正式版进入统计；五类计数单一命中、多类组合命中（只返回一条不重复）与全 0/已解除/历史状态/开售前事件排除（无命中返回 `[]`）；全奖期不受主列表运动/编号/时间/游戏及表头筛选限制。
  2. **五类计数精确口径复用验证**：直接复用监控列表底座口径验证告警（未确认 `event_type IN (1,2)`）、变更（`confirm_result=1 & task_status=0` 人工账号，排除系统账号）、预警（`event_type=3`）、事件（开售后贝泰/纳米 `event_type IN (1,3)`）、备注（`remark_type=3`）。
  3. **三态队名与排序**：未审核未确认（含创建正式赛程互换与数据源交换两类场景）/ 已确认互换 / 赛季队名为空回退；编号流水号去前导零后按数值升序排列（`5 < 12 < 100`）；纯文本只读字段边界（模块 `Q-001`）。
  4. **已知实现偏差定向暴露**：务必在测试方案中纳入 §7.1 的 2 项对比 PRD 与通用设计存在偏差的场景——① 非正式版（`is_final_version != 1`）在售赛程；② 非法/溢出 `gameDrawId` 参数绑定响应。编辑赛事/赛季后赛事简称取正式赛程、球队北单全称沿用 `s_match.season_id` 的双口径已由产品确认，纳入正向验证。

分析状态：ready
测试方案就绪：是（主要业务口径、主列表查询底座增量逻辑、模块/接口 `Q-001` 与 `DC-002` 数据路径均已闭合，可直接进入 `api-test-plan` 阶段；`§7.1` 所列已知实现偏差须在测试方案中按权威预期与主列表底座 SQL 保留正向断言以暴露缺陷）。
