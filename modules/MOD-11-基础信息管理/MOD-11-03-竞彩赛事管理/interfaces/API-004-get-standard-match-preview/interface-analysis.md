# API-004 标准化赛事比赛预览查询接口分析

> operation：`GET /relations/sporttery/competition/match-preview` · `listStandardMatches`（管理端 BFF 代理路由：`GET /data-backend/relations/sporttery/competition/match-preview` · `mirrorRestGet_16`）  
> 分析状态：ready

## 1. 接口定位与结论摘要

本接口为第 13 轮冲刺（`PBL-632 竞彩赛事管理`）全新新增的管理端只读预览接口，用于支撑【基础信息管理 -> 竞彩赛事管理 -> 匹配赛事】（`MOD-11-03-02`）右下方「相关比赛」区域：当运营人员点击候选区任一标准化赛事行时，加载该标准化赛事在当前时间前后各最多 5 场标准化比赛信息以供核对。

- **输入与输出**：接收 2 个必填 query 参数（`sportId`、`manualCompetitionId`），不分页，返回 `CommonResult<List<SportteryStandardMatchPreviewItem>>`（最多 10 条，无符合条件比赛时返回 `data: []`）。
- **核心业务口径**：
  - **目标赛事存在且运动一致**：先校验 `sportId`（仅 `1` 足球、`2` 篮球）与 `manualCompetitionId`（正 `int32`），再校验 `m_competition` 中存在该赛事且 `m_competition.sport_id == sportId`（否则统一返回 `code=2`“标准化赛事不存在或运动项目不匹配”）；**不**以存在 `r_sporttery_basic_data` 匹配关系为前提。
  - **前后双段 Top 5 未置换窗口**：请求开始捕获一次 `Asia/Shanghai` 当前时刻 `now`；在 `s_match` 中限定 `sport_id = :sportId AND competition_id = :manualCompetitionId AND replace_id IS NULL`，前段取 `match_time < now` 最近最多 5 场（`match_time DESC, match_id DESC`），后段取 `match_time >= now` 最早最多 5 场（`match_time ASC, match_id ASC`）；双侧独立截断不互相借额，`match_time == now` 归后段，`match_time IS NULL` 不入窗；合并后按 `matchTime ASC, matchId ASC` 升序返回。
  - **球队名称与赛事简称**：赛事简称取 `m_competition.short_name_zh`；主客队名按 `s_match.home_team_id` / `away_team_id` 批量回填 `m_team.name_zh`（无简称回退，球队缺失返回 `null` 且不丢比赛行）。
  - **比赛状态分层与字典表复用**：接口返回原始复合状态码 `matchStatusId`（`s_match.status_id`）及 `SMatchStatus` 40 项**复合状态文案** `matchStatusName`（如 `"比赛中(赛程已提交)"`），空或未识别状态码回退 `"未知状态"`；PRD 要求的 8 态一级比赛状态（如 `"完场"` 而非原型 `"完赛"`）归前端展示映射。数据库字典表 `toto_dict` 已存在 `dict_key='s_match_status'`（40 项），下游自动化设计可优先核对并复用该字典。

---

## 2. 分析范围与依据

### 2.1 接口范围与调用边界

- **外部调用路径**：管理端前端及接口测试通过 `data-bff` 调用 `GET /data-backend/relations/sporttery/competition/match-preview`（`ProxyController.mirrorRestGet`，`data-bff-openapi.json` 中 `operationId: mirrorRestGet_16`）。
- **内部服务 operation**：`data-bff` 剥离 `/data-backend` 前缀转发至 `data-backend` 的 `GET /relations/sporttery/competition/match-preview`（`SportteryCompetitionController.listStandardMatches`，`data-backend-openapi.json` 中 `operationId: listStandardMatches`）。
- **认证与权限上下文**：
  - 外部请求由统一网关层校验管理端登录 Session（`code=1002`）与菜单角色权限 `#148`（`jcxxgl:jcssgl:query`，`toto_permission.urls` 绑定本 GET 路径，无权返 `code=1005`）。本接口业务代码无数据级权限或账号/中心隔离校验。
  - `ProxyController.mirrorRestGet` 无 `@OperationLog`，本接口不写 `toto_operation_record`。
  - 本产物不记录任何 Cookie、Session、Token、密码或个人账号标识。
- **上下游及本次不分析的邻接接口**：
  - 前序联动接口：候选查询 `GET /data-backend/relations/sporttery/competition/candidates`（[API-002](../API-002-get-competition-candidates/interface-analysis.md)）提供点击行的 `competitionId` 与 `sportId`。
  - 同页对侧预览接口：竞彩赛程预览 `GET /data-backend/relations/sporttery/competition/source-matches`（[API-003](../API-003-get-source-match-preview/interface-analysis.md)，完全独立的数据域与独立截点）。
  - 同页其他接口：竞彩赛事列表 `GET /data-backend/sporttery/competition`（[API-001](../API-001-get-competition-list/interface-analysis.md)）、批量匹配 `POST /data-backend/relations/sporttery/competition`（[API-005](../API-005-create-competition-relations/interface-analysis.md)）。
  - 兄弟模块非本接口范围：竞彩球队标准比赛预览 `GET /data-backend/relations/sporttery/team/match-preview`（PBL-633，按主客队 ID 查询且源码注记**包含**已替换比赛，切勿与本接口混淆！）。

### 2.2 证据来源表

> 下表严格区分业务需求真值、接口/数据库契约、历史对照与静态实现观察；Java 源码仅用于核验当前实现现状与识别差异，不作为业务需求依据。

| 来源类型 | 来源文件与具体定位 | 本次用途与版本/状态 |
|---|---|---|
| 当前模块需求 | [父模块需求包](../../preanalysis/00-module-requirement-pack.md)（L59）；[匹配赛事原文](../../MOD-11-03-02-匹配赛事/00-module-requirement-pack.md)（L31，对应第 13 轮 PRD L5592）；[RSU-012、RSU-021](../../preanalysis/02-sentence-test-point-map.md)（L127、L141） | 确定点击候选行联动预览标准比赛前后各 5 场、开赛时间正序及比赛状态一级映射要求 |
| 当前 PRD 全文与附件 | [第 13 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L65～L76 比赛状态映射表、L5592、L6285～L6287 权限）；[适用共享条款](../../preanalysis/evidence/第13轮PRD-适用共享条款.md)（L28～L41）；[数据模型设计](../../../../../global/source-materials/current-requirement/attachments/赛事服务大平台数据模型设计.md)（L625）；[第 13 轮 PBL](../../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv)（`PBL-632`/`PBL-639`） | 确定 40 项复合状态到 8 态一级比赛状态的映射口径及不引入入稿/开售/开奖三列 |
| 模块已确认结论 | [模块 Context Pack](../../preanalysis/01-context-pack.md)（L104、L115～L116）；[模块问题清单](../../preanalysis/03-clarification-questions.md)（`Q-002`/`Q-005`/`Q-006`/`Q-008` answered、`Q-004`/`Q-009` out-of-scope）；[匹配页原型记录](../../preanalysis/evidence/原型-匹配赛事.md) | 区分接口复合状态/“未知状态”与 UI 一级状态，明确 `replace_id IS NULL` 现行取数口径，排除原型“完赛”文案 |
| 接口契约（OpenAPI & 设计 & 错误码） | [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`#/paths/~1relations~1sporttery~1competition~1match-preview/get`、`CommonResultListSportteryStandardMatchPreviewItem`、`SportteryStandardMatchPreviewItem`）；[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`#/paths/~1data-backend~1relations~1sporttery~1competition~1match-preview/get`）；[竞彩管理详细设计](../../../../../global/source-materials/api-docs/竞彩管理详细设计文档.md)（§4、§5.1、§6.1、§6.2）；[Vegas2.0 错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)（L25～L36、L113、L116） | 确定路径、参数、`replaceId IS NULL` 契约、上海时区双段 Top 5、“未知状态”回退与响应 schema |
| 数据库设计、DDL 与实库核验 | [第 13 轮数据库设计与权限变更](../../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md)（L1145 `#148`）；[DDL 快照 2026-10-26](../../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql)（`m_competition` L551、`s_match` L1823、`m_team` L2097、`toto_dict` L1439）；[实库结构探查工具](../../../../../tools/db_schema/db_inspect.py)（2026-12-02 核验 `test2_newgoal` 表结构与 `toto_dict`）；[系统 ER 图](../../../../../global/source-materials/analysis-docs/竞猜赛事运营系统-ER图.md)（L84、L236）；[全局分析报告](../../../../../global/source-materials/analysis-docs/竞猜赛事运营系统整体架构与业务逻辑深度分析报告-完整版.md)（L64、L437）；[MOD-15 系统权限分析](../../../../MOD-15-系统权限/01-迭代深度分析报告.md)（L162、L223） | 实库核实 `m_competition`、`s_match`、`m_team` 字段/可空性/索引（`ind_match_time`/`ind_replace_id`），并实库核验 `toto_dict` `s_match_status`（40 项，含 `1600` 半角）与 `league_sport_id` |
| 历史对照 | [第 12 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-12轮冲刺.md) | 确认第 12 轮无本接口，为第 13 轮全新接口（模块无 `reference-analysis/` 目录） |
| 实现观察（仅现状核验，`babc2a910`） | [SportteryCompetitionController](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/sporttery/SportteryCompetitionController.java)（L117～L122）；[SportteryCompetitionService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/sporttery/SportteryCompetitionService.java)（L248～L275、L371～L376、L452～L466、L517～L537）；[SportteryStandardMatchPreviewItem](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/sporttery/SportteryStandardMatchPreviewItem.java)；[SMatchRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SMatchRepository.java)（L194～L200）；[SMatchStatus](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/SMatchStatus.java)（L23～L87）；[SMatchEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/SMatchEntity.java)；[MTeamEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/MTeamEntity.java)；[CommonConfigBeans](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/config/CommonConfigBeans.java)（L79～L158、L213～L275）；[ProxyController](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java)（L64、L211、L406～L451） | 核实参数校验、赛事与运动匹配校验、两段未置换 Top 5 查询、`m_team.name_zh` 无回退读取、`SMatchStatus.fromId` 映射与“未知状态”回退 |

### 2.3 复用与接口专属辅助产物

- **复用模块级 Context Card**：[FC-003 双预览和比赛状态](../../preanalysis/context-cards/FC-003-双预览和比赛状态.md) 已覆盖双预览与状态分层上下文，不新建 `AFC`。
- **复用模块级 Data Closure**：[DC-004 标准化比赛预览](../../preanalysis/data-closures/DC-004-标准化比赛预览.md)（状态 `test-point-ready`）已完整覆盖 `m_competition` → `s_match`（`replace_id IS NULL`）→ `m_team` 的表角色、连接谓词、状态画像与清理策略，直接复用，不新建重复的 `ADC`。
- **接口问题清单**：[API-004 问题确认清单](./clarification-questions.md)（当前无接口专属待确认问题）。

---

## 3. 请求与接口契约

### 3.1 外部 BFF 路由与内部 Operation 差异

| 维度 | 管理端外部入口（`data-bff`） | 内部服务入口（`data-backend`） |
|---|---|---|
| HTTP 方法与路径 | `GET /data-backend/relations/sporttery/competition/match-preview` | `GET /relations/sporttery/competition/match-preview` |
| 网关认证与权限 | 校验管理端登录 Session（`code=1002`）与权限 `#148`（`jcxxgl:jcssgl:query`，`code=1005`） | 无网关鉴权；不读取 `x-login-user` |
| Query 空格处理 | 非精确 `Content-Type: application/json` 时，`TrimRequestWrapper` 对 `values[0]` 去 ASCII 空格（纯空白重建为 `key=`） | 数值型 `@RequestParam` 收到空串 `""` 绑定为 `null`，由 Service 报 `code=2` |
| 框架 4xx/5xx 封装 | `ProxyController` 将下游 400/500 转为 **HTTP 200**、`{code: 400/500, message: "...\non \"data-bff\" invoke ...", data: null}` | 直接返回 HTTP 400/500、`{code: 400/500, message, data: null}` |
| 操作日志 | 不写 `toto_operation_record` | 不写 `toto_operation_record` |

### 3.2 查询参数契约

2 个参数位于 `query`；OpenAPI 导出 `required: false`（因 `@RequestParam(required = false)`），但契约明确均为**业务必填**，缺失时由 Service 返回 `code=2`。

| 参数名 | OpenAPI 类型 | 必填 / null / 空串语义 | 业务含义与允许取值 | 边界与实现观察 |
|---|---|---|---|---|
| `sportId` | `integer(int32)` | **业务必填**；缺失或 `sportId=` 为 `null` → `code=2` | 运动项目 ID，仅支持 `1`（足球）、`2`（篮球） | 非 `1`/`2` 的整数（含公共枚举 `LeagueSport` 其他项目）报 `code=2`；非整数或溢出触发框架 `400` |
| `manualCompetitionId` | `integer(int32)` | **业务必填**；缺失或空串为 `null` → `code=2` | 标准化赛事主键 `m_competition.competition_id`，须为正数且存在、且其 `sport_id == sportId` | `<= 0` 报 `code=2`“manualCompetitionId 必须为正数”；赛事不存在或属于其他运动项目均报 `code=2`“标准化赛事不存在或运动项目不匹配”；合法但无比赛返回 `code=0`、`data=[]`；非整数或 int32 溢出触发框架 `400` |

### 3.3 校验顺序与错误响应矩阵

校验顺序（仅源码实现观察，`SportteryCompetitionService.listStandardMatches` L252～L257；PRD 与 OpenAPI 未规定多参数同时非法时的报错顺序）：框架整型类型绑定 → `validateRequiredSport(sportId)` → `manualCompetitionId == null || <= 0` → `m_competition` 存在且 `sportId` 一致性校验。

| 类别 | 触发条件 | HTTP 状态（BFF / 直连） | 业务 `code` | `message`（契约/实码口径） | `data` | 依据性质 |
|---|---|---|---|---|---|---|
| 网关认证/权限 | 未登录/失效；或缺少 `#148`（`jcxxgl:jcssgl:query`）权限 | 200 / 不适用 | `1002` / `1005` | `检测到长时间未进行操作，登录失效，请重新登录` / `无访问权限` | `null` | 错误码文档 + BFF 实码（归属统一鉴权专项） |
| 框架绑定错误 | `sportId` 或 `manualCompetitionId` 非合法 `int32` 或溢出 | 200（BFF 转换）/ 400 | `400` | Spring 类型转换错误消息（经 BFF 附调用链后缀） | `null` | PRD L54 + `CommonConfigBeans`/`ProxyController` 实码 |
| 业务校验 | `sportId` 缺失或空串 | 200 / 200 | `2` | `sportId 不能为空` | `null` | OpenAPI `code=2` + Service 实码 |
| 业务校验 | `sportId` 非 `1`/`2` | 200 / 200 | `2` | `sportId 仅支持 1（足球）或 2（篮球）` | `null` | OpenAPI + Service 实码 |
| 业务校验 | `manualCompetitionId` 缺失、空串或 `<= 0` | 200 / 200 | `2` | `manualCompetitionId 必须为正数` | `null` | OpenAPI + Service 实码 |
| 业务校验 | `manualCompetitionId` 在 `m_competition` 不存在，或存在但 `m_competition.sport_id != sportId` | 200 / 200 | `2` | `标准化赛事不存在或运动项目不匹配` | `null` | OpenAPI + Service 实码 |
| 服务异常 | 后端查库或处理异常 | 200 / 200 | `31` | `服务异常\n<异常信息>` | `null` | OpenAPI `code=31` + `CommonResult.error` 实码 |
| 服务调用失败 | BFF 转发至 `data-backend` I/O 故障 | 200 / 不适用 | `32` | `服务调用失败\n...` | `null` | 错误码文档 + BFF 实码 |

---

## 4. 业务规则与数据处理流程

### 4.1 端到端处理流程图

```mermaid
flowchart TD
    A["客户端 GET /data-backend/relations/sporttery/competition/match-preview"] --> B["BFF 统一鉴权 (#148) + TrimRequestWrapper"]
    B --> C["ProxyController 转发 GET /relations/sporttery/competition/match-preview"]
    C --> D["请求开始捕获单次截点 now = LocalDateTime.now(Asia/Shanghai)"]
    D --> E{"参数绑定 & Service 校验 (sportId/manualCompetitionId/标准赛事存在且同运动)?"}
    E -- "绑定失败" --> E1["后端 HTTP 400 → BFF 转为 HTTP 200 code=400"]
    E -- "业务校验失败" --> E2["返回 HTTP 200 code=2, data=null"]
    E -- "通过" --> F["查 s_match (sport_id, competition_id, replace_id IS NULL): 前段(早于 now Top5) + 后段(不早于 now Top5)"]
    F --> G["收集非空 home/awayTeamId 批量查 m_team (空集合跳过查库)"]
    G --> H["组装 DTO: 赛事简称取 m_competition.short_name_zh, 队名取 m_team.name_zh, 状态经 SMatchStatus 映射"]
    H --> I["合并重排: matchTime ASC, matchId ASC"]
    I --> J["返回 HTTP 200 code=0, data=预览列表 (0~10条)"]
```

### 4.2 时间窗口、置换过滤与字段组装规则

1. **单次截点与双段未置换 Top 5**：
   - 请求入口调用 `LocalDateTime.now(ZoneId.of("Asia/Shanghai"))` 捕获单次截点 `now`。
   - **前段（过去）**：`WHERE sport_id = :sportId AND competition_id = :manualCompetitionId AND replace_id IS NULL AND match_time < :now ORDER BY match_time DESC, match_id DESC LIMIT 5`。
   - **后段（当前及未来）**：`WHERE sport_id = :sportId AND competition_id = :manualCompetitionId AND replace_id IS NULL AND match_time >= :now ORDER BY match_time ASC, match_id ASC LIMIT 5`。
   - **核心边界**（PRD 未写明时间截点、置换过滤与同刻排序等细节，以下按 OpenAPI 传输契约补齐）：
     - `replace_id IS NOT NULL` 的已被替换旧比赛严格排除，不占用 Top 5 额度；
     - `match_time == now` 归入后段；`match_time IS NULL` 排除；
     - 前后两侧独立限额 5 场，一侧不足不向另一侧借额；最多返回 10 场；
     - 合并后统一按 `matchTime ASC, matchId ASC` 升序排列；
     - 不按 `status_id`、`r_sporttery_basic_data` 或北单开售/入稿标志过滤（未匹配候选亦可正常预览）。
2. **标准球队与标准赛事字段回填**：
   - `competitionShortNameZh`：直接取已校验的 `MCompetitionEntity.getShortNameZh()`。
   - `homeTeamNameZh` / `awayTeamNameZh`：由 `findManualTeams` 批量查询 `m_team` 后直接取 `team.getNameZh()`（**不**回退 `short_name_zh` 或 `name_en`；当 `home_team_id`/`away_team_id` 为 `null` 或 `m_team` 缺失时返回 `null`，不丢弃该比赛行；`m_team.sport_id` 不作二次过滤及 `""` 原样透传属源码实现观察）。注意：尽管 `SMatchEntity` 的 `@PostLoad buildMatchRelationMatchupTeam()`（L227～L257）在 `bd_matchup_home_team_id != home_team_id` 时会计算瞬态主客交换对象，但本接口（L263～L265）**不消费 `bd_matchup_home_team_id` 或 `matchRelationMatchupTeam`**，始终按 `s_match.home_team_id` / `away_team_id` 原始顺序回填主客队名。
   - `matchStage`、`matchGroup`、`matchRound`：直接映射 `s_match` 对应三列，原样透传（可空）。
3. **比赛状态映射与 `toto_dict` 核对**：
   - 接口实现调用 `SMatchStatus.fromId(statusId).map(SMatchStatus::getDescription).orElse("未知状态")`（`statusId == null` 时亦返回 `"未知状态"`）。
   - **40 项复合状态与一级状态分层**：

| `matchStatusId` 分段（`s_match.status_id`） | 接口返回 `matchStatusName`（复合状态文案，共 40 项） | 对应 PRD L67～L76 页面一级状态（前端映射） |
|---|---|---|
| `1000`～`1003` | `未开赛(未入稿)` / `未开赛(已入稿)` / `未开赛(赛程已提交)` / `未开赛(已开售)` | `未开赛` |
| `1100`～`1103` | `比赛中(未入稿)` / `比赛中(已入稿)` / `比赛中(赛程已提交)` / `比赛中(已开售)` | `比赛中` |
| `1200`～`1203`、`1205`、`1206` | `完场(未入稿)` / `完场(已入稿)` / `完场(赛程已提交)` / `完场(已开售)` / `完场(赛果已提交)` / `完场(已开奖)` | `完场`（非原型“完赛”） |
| `1300`～`1303`、`1305`、`1306` | `推迟(...)` 6 项 | `推迟` |
| `1400`～`1403`、`1405`、`1406` | `中断(...)` 6 项 | `中断` |
| `1500`～`1503`、`1505`、`1506` | `腰斩(...)` 6 项 | `腰斩` |
| `1600`～`1603`、`1605`、`1606` | `取消(...)` 6 项 | `取消` |
| `1700` | `待定` | `待定` |
| `null` 或非上述 40 项编码 | `未知状态` | 40 项标准状态为固定字典，API 固定回退 `"未知状态"`（`Q-006` 已收敛） |

   - **字典表 `toto_dict` 核对**：系统字典表 `toto_dict` 已存在 `dict_key = 's_match_status'`（40 项复合状态）及 `dict_key = 'league_sport_id'`（运动项目）。后端当前从 Java 枚举 `SMatchStatus` 读取 `description`；2026-12-02 通过 `tools/db_schema/db_inspect.py dict s_match_status` 实库核验确认 `toto_dict` 中 `1600` 为半角 `"取消(未入稿)"`，与 Java `SMatchStatus` 40 项描述完全一致，下游测试设计与自动化脚本可直接复用 `toto_dict`（`dict_key='s_match_status'`），避免在测试脚本中硬编码全部 40 条文案。

---

## 5. 响应字段与结果分支

### 5.1 响应结构（`CommonResult<List<SportteryStandardMatchPreviewItem>>`）

| 层级与字段 | OpenAPI 类型 | 业务含义与来源映射 | nullable / 条件语义 |
|---|---|---|---|
| `code` | `integer(int32)` | `0` 成功；`2` 参数/业务校验失败；`400` 框架绑定失败；`31`/`32`/`500` 服务异常；`1002`/`1005` 网关拦截 | 非空 |
| `message` | `string` | 成功固定 `"OK"`；失败为错误提示或系统信息 | 非空 |
| `data` | `array<SportteryStandardMatchPreviewItem>` | 标准化比赛预览列表（0～10 条） | 成功时必为数组（无比赛时为 `[]`）；失败时为 `null` |
| `data[].matchId` | `integer(int32)` | 标准化比赛主键 `s_match.match_id`（`int32`，非竞彩 `int64` ID） | 非空 |
| `data[].competitionShortNameZh` | `string` | 标准化赛事中文简称 `m_competition.short_name_zh` | 可空 |
| `data[].matchStage` | `string` | 比赛阶段 `s_match.match_stage` | 可空 |
| `data[].matchGroup` | `string` | 比赛分组 `s_match.match_group` | 可空 |
| `data[].matchRound` | `string` | 比赛轮次 `s_match.match_round` | 可空 |
| `data[].matchTime` | `string(date-time)` | 开赛时间 `s_match.match_time`；**实际 JSON 格式为 `"yyyy-MM-dd HH:mm:ss"`** | 窗内记录必非空（`match_time IS NULL` 已被排除） |
| `data[].homeTeamNameZh` | `string` | 主队中文全称 `m_team.name_zh`（按 `s_match.home_team_id` 关联） | 可空（ID 空或球队行缺失时为 `null`） |
| `data[].awayTeamNameZh` | `string` | 客队中文全称 `m_team.name_zh`（按 `s_match.away_team_id` 关联） | 可空（ID 空或球队行缺失时为 `null`） |
| `data[].matchStatusId` | `integer(int32)` | 标准化比赛原始复合状态码 `s_match.status_id` | 可空 |
| `data[].matchStatusName` | `string` | 复合状态中文描述（40 项）或兜底 `"未知状态"` | 非空（`matchStatusId` 为 `null` 或未识别时固定返回 `"未知状态"`） |

### 5.2 结果分支

1. **成功有结果**：HTTP 200，`code=0`，`message="OK"`，`data=[...]`（1～10 条，按 `matchTime ASC, matchId ASC` 排列）。
2. **成功空结果**：HTTP 200，`code=0`，`message="OK"`，`data=[]`——触发条件为：标准赛事合法且同运动，但 `s_match` 中无该赛事未置换有效时间比赛（例如全部比赛 `replace_id IS NOT NULL` 或 `match_time IS NULL` 或本就无比赛）。
3. **业务校验失败**：HTTP 200，`code=2`，`message="<见第3.3节文案>"`，`data=null`。
4. **框架绑定错误 / 服务异常**：见第 3.3 节错误响应矩阵。

---

## 6. 职责边界与副作用

### 6.1 职责划分

| 归属层 | 职责范围 | 是否属本接口单接口测试重点 |
|---|---|---|
| 本接口（后端 + BFF 代理契约） | 参数与标准赛事存在/运动一致性校验、上海时区单截点前后双段 Top 5 窗口、`replace_id IS NULL` 过滤、`s_match.sport_id` 隔离、`m_team.name_zh` 回填与缺失容错、40 项 `SMatchStatus` 复合状态与“未知状态”映射、合并升序 | **是** |
| 统一网关鉴权 / 权限层 | 登录态拦截（`code=1002`）与 `#148 jcxxgl:jcssgl:query` 菜单/URL 权限拦截（`code=1005`） | **否**（归属统一鉴权与 `MOD-15` 权限专项测试） |
| 前端 UI / 交互层 | 点击候选行高亮且不触发勾选（`RSU-012`）、初始进入页面是否默认高亮并请求预览（`Q-004`）、将复合状态映射展示为 8 态一级比赛状态（`RSU-021`，含“完场”而非原型“完赛”）、空或未知状态及缺失字段的页面占位展示（`Q-005`/`Q-006`）、非复杂页面 2 秒性能（`Q-009`） | **否**（归属前端功能/性能测试） |
| 相邻接口 | 竞彩赛程预览（`API-003`）、候选查询（`API-002`）、批量匹配（`API-005`） | 不假定与 `API-003` 共享截点或存在 `s_match_id` 对应关系 |

### 6.2 读写副作用与重复调用

- **纯只读无副作用**：仅读取 `m_competition`、`s_match`、`m_team`，不写业务表、审计表或操作日志。
- **重复调用语义**：只读无副作用；每次请求独立捕获 `Asia/Shanghai` 当前时刻，若比赛开赛时间跨越请求间隔则窗口自然滑动。

---

## 7. 来源差异、假设与待确认问题

### 7.1 来源差异、实现风险与未实测假设

| 维度 | 事实/依据 | 差异或风险说明 | 对测试的影响 |
|---|---|---|---|
| **复合状态 vs 页面一级状态（分层契约）** | PRD L67～L76 与数据模型 L625 要求页面显示 8 态一级状态（“完场”非原型“完赛”） | 本接口实际返回 `matchStatusId`（原始 `status_id`）及 `matchStatusName`（40 项复合状态描述或“未知状态”） | 单接口层按 40 项 `SMatchStatus` 复合描述 + `"未知状态"` 断言；8 态一级展示归 UI 层核对（`Q-006`） |
| **`replace_id IS NULL` 过滤与时间截点口径（按 OpenAPI 补齐）** | OpenAPI 与 `SMatchRepository` L195～L200 明确只取 `replace_id IS NULL` 的未置换比赛，并约定 `Asia/Shanghai` 截点与同刻 `matchId` 排序 | PRD L5592 未写出“排除已替换比赛”及截点细节；另注意兄弟模块竞彩球队预览 `SMatchRepository.findTeamMatchesBefore/From` L202～L228 **包含**已替换比赛 | PRD 未写明细节按本接口 OpenAPI 契约补齐，并结合 `Q-006` 断言排除 `replace_id IS NOT NULL`（不推广至左侧竞彩赛程或球队预览） |
| **`1600` 括号全/半角实库核验** | `SMatchStatus.CANCELLED` L29 为半角 `"取消(未入稿)"` | 历史 DDL 快照 `s_match.status_id` 注释 L1838 写全角 `1600取消（未入稿）`，但 **2026-12-02 通过 `tools/db_schema/db_inspect.py dict s_match_status` 实库核验确认：`test2_newgoal` `toto_dict` 实库 `1600` 为半角 `"取消(未入稿)"`** | 实库字典与 Java `SMatchStatus` 40 项描述完全一致，下游可直接复用 `toto_dict`（`dict_key='s_match_status'`），无全/半角分歧 |
| **日期序列化格式** | OpenAPI `matchTime` 标 `format: date-time` | `CommonConfigBeans` 实际按 `"yyyy-MM-dd HH:mm:ss"` 输出 | 断言以 `"yyyy-MM-dd HH:mm:ss"` 为准 |
| **主客队不按 `bd_matchup_home_team_id` 翻转** | `SMatchEntity` L227～L257 在 `bd_matchup_home_team_id != home_team_id` 时构建瞬态交换对象（告警列表等模块使用） | `listStandardMatches` L263～L265 直接取 `s_match.home_team_id` / `away_team_id`，不执行主客翻转 | 下游 SQL oracle 须直接关联原始 `home_team_id`/`away_team_id`，不可套用其他模块的 `bd_matchup_home_team_id` 交换逻辑 |
| **队名空值策略与 `API-003` 不同** | 本接口直接取 `m_team.name_zh`（无简称回退）；`""` 原样透传及不校验 `m_team.sport_id` 属实现观察 | `API-003` 取 `firstNonBlank(team_full_name, team_name)`（有回退且纯空白转 `null`） | 不可将 `API-003` 的队名回退逻辑套用到本接口 |
| **标准赛事“未删除”边界（已收敛 `Q-002`）** | `listStandardMatches` 按 `findById` + `sportId` 判定标准赛事合法性 | `m_competition` 无软删除或业务失效字段，传统【删除赛事】在 PRD L4802 已划除；现存同运动标准行即合法目标 | `RSU-012`/`DC-004` 与本接口测试方案均无业务失效缺口 |
| **未实测假设** | 静态代码 `babc2a910` 分析（`toto_dict` 已于 2026-12-02 实库核验） | 尚未实测运行环境接口 HTTP 响应与服务器时钟对齐（`Q-005` 已转执行准备） | 自动化阶段在目标环境实测核对 HTTP 行为与时钟 |

### 7.2 待确认问题

- **本接口专属待确认问题**：当前无待确认问题，详见 [API-004 问题确认清单](./clarification-questions.md)。
- **引用的模块级问题**（不重复登记，均不阻塞本接口测试方案）：
  - [模块 Q-002](../../preanalysis/03-clarification-questions.md)（`answered`）：已核对收敛 `m_competition` 无额外业务失效信号。
  - [模块 Q-005](../../preanalysis/03-clarification-questions.md) / [Q-006](../../preanalysis/03-clarification-questions.md) / [Q-008](../../preanalysis/03-clarification-questions.md)（`answered`）：窗口、置换过滤、40 项状态与 API 兜底“未知状态”、权限 `#148` 均已闭合；环境时钟、边界样本与 UI 空值占位见执行准备项。
  - [模块 Q-004](../../preanalysis/03-clarification-questions.md) / [Q-009](../../preanalysis/03-clarification-questions.md)（`out-of-scope`）：均不改变本接口契约。

---

## 8. 测试方案交接

- **可交接的核心行为基线**：参数与目标赛事校验（`sportId` 1/2 及非法值、`manualCompetitionId` 正数/不存在/运动不匹配统一报“标准化赛事不存在或运动项目不匹配”、框架 400）→ 不依赖已有匹配关系即可预览 → `s_match` 双段独立 Top 5 窗口（排除 `replace_id IS NOT NULL`、排除 `match_time IS NULL`、按 `sport_id + competition_id` 隔离、`match_time == now` 归后段、单侧不足不借额、同刻前段 `match_id DESC` / 后段 `match_id ASC` 截选后再按 `matchTime ASC, matchId ASC` 合并）→ 赛事简称与阶段/分组/轮次透传、`m_team.name_zh` 回填与球队缺失容错 → `matchStatusId` + 40 项 `SMatchStatus` 复合状态描述（直接复用 2026-12-02 实库核验一致的 `toto_dict` `dict_key='s_match_status'`）及 `null`/未识别状态码回退 `"未知状态"` → 合法无比赛返回 `data: []`。
- **可复用卡片与闭包**：[RSU-012、RSU-021](../../preanalysis/02-sentence-test-point-map.md)、[FC-003](../../preanalysis/context-cards/FC-003-双预览和比赛状态.md)、[DC-004](../../preanalysis/data-closures/DC-004-标准化比赛预览.md)（`test-point-ready`）。
- **测试归属**：统一登录态（`1002`）与 `#148` URL 权限（`1005`）归统一鉴权/权限专项；点击行高亮、8 态一级比赛状态展示转换与空/未知状态 UI 占位归前端功能测试。

分析状态：ready  
测试方案就绪：是，本接口的参数校验、未置换双段 Top 5 窗口、球队与状态映射及空结果业务口径均已明确，足以进入测试方案阶段。
