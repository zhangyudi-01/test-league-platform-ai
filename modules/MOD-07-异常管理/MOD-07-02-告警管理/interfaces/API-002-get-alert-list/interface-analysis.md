# API-002 告警列表查询接口分析

> operation：`GET /monitor` · `listEventTask`（管理端 BFF 代理路由：`GET /data-backend/monitor` · `mirrorRestGet_3`）  
> 分析状态：ready

## 1. 接口定位与结论摘要

本接口为管理端核心只读分页查询接口，支撑【异常管理 -> 告警管理 -> 告警列表】（`MOD-07-02-01`）的多条件检索、动态排序、分页浏览及行级详情数据聚合，并同时在后端复用于【预警管理】、【变更管理 -> 异常变更】与【比赛赛程监控 -> 填写监控记录】的列表回显。

- **输入与输出**：接收查询参数（告警列表使用 `eventTypeList`、`taskType`、`checkStatus`、`confirmResult`、`startTime`、`endTime`、`matchupUniqueNo` 及 `page`/`size`，另兼容变更管理复用参数 `drawNo`、`changeType`、`taskStatus`），返回 `CommonResultPageable<EventTaskDTO>`（`{code, message, data: EventTaskDTO[], meta: {totalPages, totalElements}}`）。
- **核心业务口径**：
  - **仅人工告警**：仅返回 `s_event.source_type = 's_match.match_id'` 且创建人 `task.create_account` 存在于 `toto_account`、且已关联 `bd_batch_matchup` 正式赛程的记录（模块 `Q-001` 已确认无“无比赛编号”历史场景）；告警管理范围由 `eventTypeList` 限定为比赛异常（`1`）和/或数据异常（`2`）。
  - **多条件过滤与单选语义**：告警类型、异常类型、核实状态、确认状态均为单选下拉默认“全部”（`Q-003`）；告警时间按 `task.create_time` 闭区间过滤；比赛编号按 `bd_batch_matchup.matchup_unique_no` 忽略英文大小写模糊匹配；核实状态按**当前登录账号**隔离判断。
  - **双口径动态排序**：`confirmResult` 为 `1`（已确认）或 `2`（已解除）时按 `task.confirm_time DESC, match_time ASC` 排序；`confirmResult` 为 `0`（未确认）或 `null`（全部）时按 `task.create_time DESC, match_time ASC` 排序；采用 1-based 分页（`page=1` 为首页，默认 `size=10`）。
  - **聚合装配与派生规则**：单次查询同时返回告警/事件实体、赛程与官媒外链、当前用户核实状态、全部用户核实明细（`check_time DESC, check_id DESC`）、变更处理记录及 `[变动前, 变动后]` 比赛对比列表；列表 `updateTime` 严格执行三级优先级（`task.confirm_time` > 当前用户 `event_match_check.check_time` > `task.update_time`）。
- **第 13 轮迭代影响与关键风险**：相较第 12 轮，后端 `GET /monitor` 查询实现无新增改动；第 13 轮 `PBL-638` 仅在列表前端操作列（已确认/已解除态）新增 `✅【修改】✅` 按钮，修改保存后本接口回显最新 `taskEntity.attributionDesc` 且不改变已有 `confirm_time` 的列表 `updateTime`。实现审查发现多处高价值边界与潜在缺陷风险（如主查询与 `countQuery` 缺少 `bd_batch_matchup` 内连接导致总数偏差、`checkStatus` 子查询缺 `check_type=1` 且非法值退化为全量、BFF `TrimRequestWrapper` 对空白/多值 query 的处理偏差、脏数据导致整页 `code=31` 等），均已列明于第 7 节供测试方案重点覆盖。

---

## 2. 分析范围与依据

### 2.1 接口范围与调用边界

- **外部调用路径**：管理端前端及自动化测试通过 `data-bff` 调用 `GET /data-backend/monitor`（`ProxyController.mirrorRestGet`，`data-bff-openapi.json` 中 `operationId: mirrorRestGet_3`）。
- **内部服务 operation**：`data-bff` 剥离 `/data-backend` 前缀并转发查询串至 `data-backend` 的 `GET /monitor`（`MonitorController.listEventTask`，`data-backend-openapi.json` 中 `operationId: listEventTask`）。
- **认证与权限上下文**：
  - 外部请求需已登录的管理端 Redis Session Cookie（未登录/会话失效由 BFF 统一拦截返回 `code=1002`），并经 `CustomAuthorizationManager` 校验当前账号角色是否具备绑定 `GET /data-backend/monitor` 的功能权限（如告警管理-查询、预警管理-查询、异常变更-查询等，无权返回 `code=1005`；具体 `toto_permission` 权限 ID/码以运行库配置为准，详见第 7.1 节）。
  - BFF 鉴权通过后注入内部请求头 `x-login-user` 转发至 `data-backend`；`MonitorQueryService.listEventTask` 通过 `UserService.getMangerLoginUser()` 解析当前登录账号 `account`，用于**业务级当前用户核实状态筛选与核实时间装配**（本产物不抄录任何凭据、Token 或账号密码）。
  - `ProxyController.mirrorRestGet` 未标注 `@OperationLog`，因此本接口调用不写入 `toto_operation_record`。
- **上下游及本次不分析的邻接接口**：
  - 上游写入：`POST /data-backend/monitor`（比赛赛程监控-填写监控记录新增人工异常，创建 `s_event` + `task` 并置提交人已核实）。
  - 同模块写/读接口（不在本次分析范围内）：
    - `GET /data-backend/event-match-check/check-source-id` 与 `POST /data-backend/event-match-check`（`MOD-07-02-02` 告警核实）；
    - `POST /data-backend/event-match-check/event/confirm`（`MOD-07-02-03` 异常确认与解除告警）；
    - `POST /data-backend/monitor/remark`（`MOD-07-02-05` 告警/预警备注）；
    - `POST /data-backend/monitor/attribution-desc`（`MOD-07-02-06` 修改详情，已完成分析见 [API-001](../API-001-update-alert-detail/interface-analysis.md)）。
  - 共享本接口的其他业务入口：预警管理列表（`eventTypeList=[3]`）、变更管理-异常变更列表（附加 `drawNo`/`changeType`/`taskStatus`）；本分析以 `MOD-07-02-01` 告警列表为主视角，同时完整还原接口全部查询参数与返回字段契约。

### 2.2 证据来源表

> 下表严格区分业务规则依据、接口/数据库契约、历史参考与实现观察；Java 源码仅用于核验当前实现路径、识别差异与风险，不作为业务需求真值。

| 来源类型 | 来源文件与具体定位 | 本次用途与版本/状态 |
|---|---|---|
| 当前模块需求 | [MOD-07-02-01-告警列表 需求包](../../MOD-07-02-01-告警列表/00-module-requirement-pack.md)（L1～L60）；[RSU-001～RSU-009](../../preanalysis/02-sentence-test-point-map.md)（L98～L111） | 确定 6 项查询条件、人工告警范围、双口径动态排序、分页、11 列展示字段、当前用户核实状态隔离、三级优先级更新时间、按钮可用性与【重置】交互边界 |
| 当前 PRD 全文与 PBL | [第 13 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L49～L63 通用校验/防抖、L1061～L1069 赛程草稿官媒外链、L3508～L3565 告警列表、L5980～L5983 操作日志、L6265～L6278 系统权限）；[第 13 轮 PBL](../../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv)（`PBL-638`/`PBL-639`） | 确定官媒超链规则、类型错误 400 通用原则、告警管理权限功能点及第 13 轮增量按钮定位 |
| 模块已确认结论 | [MOD-07-02 Context Pack](../../preanalysis/01-context-pack.md)；[MOD-07-02 问题清单](../../preanalysis/03-clarification-questions.md)（`Q-001`、`Q-002`、`Q-003`、`Q-008`、`Q-009`、`Q-010`，均 `answered`）；[第 13 轮功能残余分析](../../functional-test/01-迭代深度分析报告.md)（L34～L37、L72、L88～L91） | 锁定无“无比赛编号”历史场景（`Q-001`）、核实/确认状态为单选默认“全部”（`Q-003`）、弹窗上下半区及已解除空值展示（`Q-002`）、列表【修改】按钮显隐及 `updateTime` 保持 `confirm_time` |
| 上游契约 | [填写监控记录-新增异常函数](../../../../../global/source-materials/automation-contracts/data-bff/match-monitoring/legacy-match-list/event-behavior/填写监控记录-新增异常函数.md)（L49～L120） | 核实人工新增异常写入 `s_event.identity_data` 的 JSON 键结构（`sourceName`/`eventName`/`afterChangeMatchTime`/`afterChangeStatus`/四比分等）与提交人默认已核实链路 |
| 接口契约（OpenAPI & 错误码） | [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`/paths/~1monitor/get`、`#/components/schemas/CommonResultPageableEventTaskDTO` 及关联 14 个 Schema）；[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`/paths/~1data-backend~1monitor/get`）；[Vegas2.0 接口错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)（L25～L36、L113、L116） | 确定请求参数名/类型、分页与响应结构、通用错误码（`0`/`2`/`31`/`32`/`400`/`500`/`1002`/`1005`）及 OpenAPI 文档过时偏差 |
| 数据库 DDL 与追溯矩阵 | [实库 DDL 快照](../../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql)（`task` L706、`s_event` L2385、`toto_account` L1606、`s_match` L1823、`bd_batch_matchup` L2504、`m_season` L261、`m_team` L2097、`r_season_team` L2137、`event_match_check` L3548、`task_operation_record` L3887、`bd_game_draw` L3524）；[追溯矩阵](../../../../../global/source-materials/analysis-docs/竞猜赛事运营系统-表模块接口追溯矩阵.md)（L86、L106～L117） | 核实 11 张相关表字段、可空性、索引（确认 `event_match_check` 无唯一键、`task.event_id` 非唯一键）、`utf8mb4_bin` 排序规则与 `datetime` 秒级精度；注：快照无 `toto_permission` 数据行 |
| 历史对照 | [第 12 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-12轮冲刺.md)（L11～L12 修订记录、L3353～L3407 告警列表） | 确认第 12 轮与第 13 轮查询/排序/字段规则完全一致，仅第 13 轮规则 5 新增 `✅【修改】✅` 按钮（模块无 `reference-analysis/` 目录） |
| 实现观察（仅现状核验） | [MonitorController](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/monitor/MonitorController.java)（L102～L152）；[MonitorQueryService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MonitorQueryService.java)（L86～L395、L435～L464）；[TaskRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/TaskRepository.java)（L25～L130）；[MatchEventService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MatchEventService.java)（L24～L205）；[EventTaskRequest](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/monitor/EventTaskRequest.java)；[EventTaskDTO](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/monitor/EventTaskDTO.java)；[EventMatchDTO](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/monitor/EventMatchDTO.java)；[EventMatchErrorDTO](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/monitor/EventMatchErrorDTO.java)；[CommonResultPageable](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/CommonResultPageable.java)；[TaskEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/TaskEntity.java)；[SEventEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/SEventEntity.java)；[SMatchEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/SMatchEntity.java)（L227～L250）；[EventMatchCheckEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/monitor/EventMatchCheckEntity.java)；[TaskOperationRecordEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/monitor/TaskOperationRecordEntity.java)；[EventTypeEnum](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/EventTypeEnum.java)；[TaskTypeEnum](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/TaskTypeEnum.java)；[CheckStatusEnum](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/CheckStatusEnum.java)；[ConfirmResultEnum](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/ConfirmResultEnum.java)；[SMatchStatus](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/SMatchStatus.java)（L468～L470）；[UserService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/auth/UserService.java)（L100～L120）；[UnifiedExceptionHandler](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/UnifiedExceptionHandler.java)（L40～L47）；[CommonConfigBeans](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/config/CommonConfigBeans.java)（L79～L158、L213～L275）；[Utils](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/Utils.java)（L44～L100）；[application.yaml](../../../../../../../apps/league-platform/data-backend/src/main/resources/application.yaml)（L24～L27）；[ProxyController](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java)（L117、L242、L272～L276、L406～L451）；[TrimRequestWrapper](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/filter/TrimRequestWrapper.java)（L38～L158）；[CustomAuthorizationManager](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/service/auth/CustomAuthorizationManager.java) | 核实原生 SQL、countQuery、1-based 分页配置、时间格式绑定、BFF query trim 机制、`BindException` 处理、关联聚合与异常降级路径 |

### 2.3 历史演进与复用确认

- **沿用行为**：相较第 12 轮 PRD（L3353～L3407），告警列表全部 6 项查询条件、人工告警范围、双口径动态排序、分页、11 列字段展示、官媒外链、当前用户核实状态隔离与三级优先级更新时间完全沿用。
- **已废弃/不再适用项**：PRD 中带删除线的“确认状态 ~~支持多选~~”已废弃（`Q-003` 确认核实/确认状态均为单选默认“全部”）；PRD 规则 2.4“比赛编号，无数据时显示‘-’”经 `Q-001` 确认系历史遗留场景，当前业务不存在未关联 `bd_batch_matchup` 的人工告警，不作为正常业务预期。
- **第 13 轮增量**：仅在规则 5 新增 `✅【修改】✅` 按钮（UI 操作列，不改变本 GET 接口请求/响应 schema），对应写入接口 `API-001` 修改后的 `task.attribution_desc` 在本接口 `taskEntity.attributionDesc` 中实时回显。

### 2.4 复用与接口专属辅助产物

- **复用模块级 Context Card**：[FC-001 告警列表查询与聚合链路](../../preanalysis/context-cards/FC-001-告警列表查询与聚合链路.md)、[FC-002 比赛详情变动前后展示链路](../../preanalysis/context-cards/FC-002-比赛详情变动前后展示链路.md) 已覆盖业务链路，不另建 `AFC`。
- **复用模块级 Data Closure**：[DC-001 告警列表与详情聚合数据闭包](../../preanalysis/data-closures/DC-001-告警列表与详情聚合数据闭包.md)。
- **新增接口专属 Data Closure**：[ADC-001 告警列表多表聚合与过滤排序数据路径](./data-closures/ADC-001-告警列表多表聚合与过滤排序数据路径.md)，用于补齐 `DC-001` 未覆盖的 `GET /monitor` 专属数据细节（`bd_game_draw` 关联、`task_operation_record` 双关联键、主查询与 `countQuery` 连接分歧、`event_match_check` 缺少 `check_type=1` 与无唯一键事实、`CommonResultPageable` 顶层 `data`/`meta` 纠偏、`s_match.bd_matchup_home_team_id` 反向判定、`utf8mb4_bin` 大小写敏感矩阵及空值 NPE 风险）。

---

## 3. 请求与接口契约

### 3.1 外部 BFF 路由与内部 Operation 差异

| 维度 | 管理端外部入口（`data-bff`） | 内部服务入口（`data-backend`） |
|---|---|---|
| HTTP 方法与路径 | `GET /data-backend/monitor` | `GET /monitor` |
| 认证与登录态 | 校验管理端登录 Session（未登录/失效返 `code=1002`）及 `toto_permission.urls` 权限（无权返 `code=1005`）；通过后注入 `x-login-user` 请求头 | 不做网关鉴权；`MonitorQueryService` L88～L91 校验 `x-login-user` 解析结果，缺失或解码失败时返回 HTTP 200、`code=2`、`message="请先登录"`、`data=null`、`meta=null` |
| Query 参数空格过滤 | `data-bff-openapi.json` 声明过滤器做前后空格处理。**实现观察（`TrimRequestWrapper` L43～L66、L135～L158）**：当 `Content-Type` 缺失或非精确 `application/json` 时，仅对每个参数名数组的**首个元素 `values[0]`** 执行 Java `String.trim()`（ASCII `<= \u0020`），若重复传同一 key（如 `?eventTypeList=%201%20&eventTypeList=%202%20`）后续元素不裁剪；更关键的是，当参数值为纯空白时虽在 `this.params` 置 `null`，但 `buildQueryString()` 读取 `super.getParameterMap()`（与原数组共享引用），导致空白参数仍被重建为 `key=`（空串）转发给 `data-backend`；若客户端发 GET 时携带 `Content-Type: application/json`，则完全跳过 query trim | 不做前后空格裁剪，原样绑定 query 参数（全项目未注册 `StringTrimmerEditor`） |
| 下游 4xx/5xx 封装 | `CommonConfigBeans` 拦截非 2xx 抛 `APIClientInvokeException`，`ProxyController` 转为 **HTTP 200**、`{code: 400/500, message: "...\non \"data-bff\" invoke ...", data: null}` | 直接返回 Spring Boot `DefaultErrorAttributes`（HTTP 400/500，`{code, message, data: null}`）；注：`BindException` 由 `UnifiedExceptionHandler` 拦截直接返 HTTP 200、`code=2` |
| 操作日志 | `mirrorRestGet` 无 `@OperationLog`，**不写 `toto_operation_record`** | 不写 `toto_operation_record` |

### 3.2 查询参数契约

所有参数均位于 `query`，且在 OpenAPI 中均声明为 `required: false`、`EventTaskRequest` 无任何 Bean Validation 注解。时间参数反序列化格式由 `CommonConfigBeans.webMvcConfigurer()`（L126～L129）注册为 `Utils.UNIFIED_DATETIME_PATTERN_DESERIALIZE = "yyyy-MM-dd['T'][ ]HH:mm:ss"`（同时支持空格分隔 `yyyy-MM-dd HH:mm:ss` 与 ISO `T` 分隔 `yyyy-MM-ddTHH:mm:ss`，不支持仅日期 `yyyy-MM-dd` 或带毫秒/时区后缀）。

#### A. 告警列表核心查询参数（`MOD-07-02-01`）

| 参数名 | OpenAPI 类型 | 必填 / 默认 / 空串语义 | 业务含义与允许取值 | 边界与实现观察 |
|---|---|---|---|---|
| `eventTypeList` | `array<integer(int32)>`（逗号分隔 `1,2` 或重复键 `eventTypeList=1&eventTypeList=2`） | 选填；缺失或 `eventTypeList=`（空串）绑定为 `null`（**SQL 不过滤 `event_type`**） | 事件/告警类型：`0` 无异常、`1` 比赛异常、`2` 数据异常、`3` 预警。告警列表下拉对应：全部→`[1,2]`、比赛异常→`[1]`、数据异常→`[2]` | **跨模块注意**：不传时 SQL 返回含预警（`3`）与无异常（`0`）在内的全部人工任务；传不存在整数（如 `99`）返回空结果；传非整数（如 `abc`）触发 `BindException`（`code=2`）。重复元素（如 `1,1`）SQL `IN (1,1)` 去重无副作用 |
| `taskType` | `string` | 选填；缺失为 `null`（不过滤）；**传空串 `taskType=` 或经 BFF 传纯空白时绑定为 `""`，SQL 精确匹配 `t.task_type = ''` 返回空结果** | 异常类型精确匹配。PRD 定义 8 项：`比赛提前`、`比赛推迟`、`比赛延期`、`比赛中断`、`比赛腰斩`、`比赛取消`、`球队变更`、`赛果争议`（另 `TaskTypeEnum` 含 `预警`/`数据异常`/`无`） | 受 `utf8mb4_bin` 影响**区分大小写与空格**；OpenAPI 注释遗漏“比赛延期”，实际 SQL 按原字符串精确相等匹配，传非法字符串（如 `"不存在"`）返回空结果不报错 |
| `checkStatus` | `integer(int32)` | 选填；缺失或 `checkStatus=` 为 `null`（全部，不过滤） | 当前登录用户的核实状态：`0` 未核实、`1` 已核实（`Q-003` 确认单选下拉默认全部） | `0` 查当前账号无核实记录、`1` 查当前账号存在 `check_status=1` 记录；**传其他整数（如 `-1`/`2`/`99`）时 SQL `ELSE TRUE` 静默退化为不过滤（返回全部）**；传非整数触发 `BindException`（`code=2`） |
| `confirmResult` | `integer(int32)` | 选填；缺失或 `confirmResult=` 为 `null`（全部，不过滤） | 全局确认状态：`0` 未确认、`1` 已确认、`2` 已解除（`Q-003` 确认单选下拉默认全部） | **同时驱动排序切换**：`1`/`2` 切换为 `confirm_time DESC, match_time ASC`；`0`/`null` 为 `create_time DESC, match_time ASC`。传非法整数（如 `3`）正常查空；传非整数触发 `BindException`（`code=2`） |
| `startTime` | `string(date-time)` | 选填；缺失或 `startTime=` 为 `null`（不限起始时间） | 告警时间起始（对应 `task.create_time >= :startTime`，闭区间包含边界秒） | 仅接受 `yyyy-MM-dd HH:mm:ss` 或 `yyyy-MM-ddTHH:mm:ss`（无时区，按数据库存储的北京时间比对）；格式错误（如仅 `yyyy-MM-dd`、非法日期 `2026-02-30`、带 `.000`/`Z`）触发 `BindException`（`code=2`） |
| `endTime` | `string(date-time)` | 选填；缺失或 `endTime=` 为 `null`（不限截止时间） | 告警时间截止（对应 `task.create_time <= :endTime`，闭区间包含边界秒） | 可单独传 `startTime` 或单独传 `endTime`；当 `startTime > endTime` 时后端不做时间先后校验，直接查询返回成功空结果；当 `startTime == endTime` 时精确命中该秒告警 |
| `matchupUniqueNo` | `string` | 选填；缺失、`""` 或经 BFF 传纯空白均经 `MonitorQueryService` L94 `Utils.isEmpty` 转为 `null`（不过滤） | 比赛唯一编号（`bd_batch_matchup.matchup_unique_no`），前后通配模糊查询，**忽略英文大小写** | 一场比赛对应多条 `bd_batch_matchup` 时命中任意一条即返回该告警（且返回该比赛全量编号）；未对 SQL LIKE 通配符 `%`/`_`/`\` 转义（传 `%` 匹配所有非空编号）；直连后端传纯空格 `"   "` 不会被 `Utils.isEmpty` 置空（`Utils.isEmpty` 仅判 `null`/空串，须结合 BFF trim 差异观察） |

#### B. 分页与排序参数（`@PageableDefault Pageable`）

| 参数名 | OpenAPI 类型 | 默认值与索引规则 | 边界与实现观察 |
|---|---|---|---|
| `page` | `integer` | `application.yaml` L27 开启 `one-indexed-parameters: true`：**1-based 页码，`page=1` 为第 1 页**；省略、`page=0`、负数或非数字（如 `page=abc`）由 Spring Data 回退为第 1 页（内部 0 页） | 超出总页数（如 `page > totalPages`）时返回 `code=0`、`data=[]`，`meta.totalElements`/`totalPages` 仍返回真实统计值 |
| `size` | `integer` | 默认 `10`（`@PageableDefault` 默认值）；配置 `max-page-size: 9999999` | `size <= 0` 或非数字由 Spring Data 回退为默认 `10`；大于 `9999999` 截断为 `9999999` |
| `sort` | `array<string>` | 选填，告警列表业务不使用 | **高风险实现观察**：`TaskRepository.findWithEventTaskMatch` 原生 SQL 已硬编码 `ORDER BY CASE ...`，客户端若传入 `sort` 参数，Spring Data JPA 可能在原生 SQL 后追加排序片段导致 SQL 语法错误返回 `code=31`（未实测） |

#### C. 同接口复用的变更管理参数（告警列表默认不传）

| 参数名 | OpenAPI 类型 | 必填 / 空串语义 | 业务含义与边界观察 |
|---|---|---|---|
| `drawNo` | `string` | 选填；`""` 传给 SQL 变成 `LIKE '%%'`（匹配所有存在非空 `draw_no` 的赛程） | 奖期编号模糊匹配（`bd_batch_matchup` JOIN `bd_game_draw` 匹配 `bgd.draw_no LIKE CONCAT('%', :drawNo, '%')`），受 `utf8mb4_bin` 约束区分大小写 |
| `changeType` | `string` | 选填；`""` 传给 SQL 精确匹配 `tor.change_type = ''` 返回空 | 变更处理类型精确匹配（`EXISTS task_operation_record tor WHERE tor.task_id = t.task_id AND tor.change_type = :changeType`），枚举如 `调整停售时间`、`开奖延后`、`退票`、`争议赛果`、`按实际结果开奖`、`记录在案` |
| `taskStatus` | `integer(int32)` | 选填；缺失或空串为 `null` | 任务状态精确匹配（`task.task_status`：`0` 待执行、`1` 执行中、`2` 已完成、`3` 已取消、`4` 失败）；传非整数触发 `BindException`（`code=2`） |

### 3.3 校验与错误响应矩阵

> OpenAPI `GET /monitor` 仅在 description 中列出 `- 31: 服务异常`，未单独声明错误响应 schema。下表按“认证/权限、参数绑定、登录上下文、服务异常”四类分层汇总。

| 类别 | 触发条件 | HTTP 状态（BFF / 直连） | 业务 `code` | `message`（契约/实码口径） | `data` / `meta` | 依据性质 |
|---|---|---|---|---|---|---|
| 认证错误（统一网关） | 未登录、无 Session 或 Session 过期 | 200 / 不适用 | `1002` | `检测到长时间未进行操作，登录失效，请重新登录` | `data: null`（无 `meta`） | 错误码文档 + BFF 实码（归属统一鉴权专项） |
| 权限错误（统一网关） | 已登录账号无绑定 `GET /data-backend/monitor` 的任一功能权限 | 200 / 不适用 | `1005` | `无访问权限` | `data: null`（无 `meta`） | 错误码文档 + BFF 实码（归属统一鉴权专项） |
| 登录头缺失（仅直连后端） | 直连 `data-backend` 且未传或畸形 `x-login-user` 请求头 | 不适用 / 200 | `2` | `请先登录` | `data: null`, `meta: null` | `MonitorQueryService` L89～L91 实码 |
| 参数绑定错误 | 整型参数传非整数/溢出（`eventTypeList`、`checkStatus`、`confirmResult`、`taskStatus`），或 `startTime`/`endTime` 格式不符合 `yyyy-MM-dd['T'][ ]HH:mm:ss` | 200 / 200 | `2` | Spring `BindException` 绑定错误文案（经 `UnifiedExceptionHandler` L40～L47 拼接默认消息） | `data: null`（**不含 `meta` 键**，因 `UnifiedExceptionHandler` 返回 `CommonResult`） | PRD L54 + `UnifiedExceptionHandler` 实码 |
| 服务异常（后端捕获） | 查询执行或聚合装配阶段任意异常（如 SQL 故障、`bd_batch_matchup.matchup_unique_no IS NULL` 排序 NPE、`s_match.status_id` 非法、`change_info` 反序列化失败等） | 200 / 200 | `31` | `服务异常`（注：`MonitorQueryService` L124 调用 `CommonResultPageable.error(ResultEnum.SERVICE_EXCEPTION)`，**不附带异常堆栈文本**） | `data: null`, `meta: null` | OpenAPI `errorCode: 31` + `MonitorQueryService` L122～L125 实码 |
| 服务调用失败（BFF） | BFF 转发至 `data-backend` 发生网络/连接/超时 I/O 异常 | 200 / 不适用 | `32` | `服务调用失败\n...` | `data: null`（无 `meta`） | 错误码文档 + `CommonConfigBeans` / `ProxyController` 实码 |
| 未捕获系统异常 | 框架层或 BFF 内部未捕获异常 | 200（BFF 转换）/ 500 | `500` | 系统错误信息 | `data: null` | 错误码文档 + 实码观察 |

---

## 4. 业务规则与数据处理流程

### 4.1 端到端处理流程图

```mermaid
flowchart TD
    A["客户端 GET /data-backend/monitor"] --> B{"BFF Session 与 URL 权限校验"}
    B -- "未登录" --> E1["返回 code=1002"]
    B -- "无权限" --> E2["返回 code=1005"]
    B -- "通过" --> C["BFF TrimRequestWrapper (非JSON请求 trim 首值并重建 query)"]
    C --> D["ProxyController 透传 GET /monitor (+ x-login-user)"]
    D --> F{"Spring 参数绑定 (EventTaskRequest + Pageable)"}
    F -- "BindException" --> E3["UnifiedExceptionHandler 返回 code=2 (CommonResult)"]
    F -- "通过" --> G{"x-login-user 解析 LoginUser?"}
    G -- "缺失/异常" --> E4["返回 code=2 请先登录"]
    G -- "成功取得 account" --> H["TaskRepository.findWithEventTaskMatch 分页主查询 + countQuery"]
    H --> I{"当前页 task 列表为空?"}
    I -- "是" --> J["返回 code=0, data=[], meta(totalPages/totalElements)"]
    I -- "否" --> K["loadRelatedData 批量查询 s_event/bd_batch_matchup/s_match/m_season/m_team/r_season_team/event_match_check(type=1)/task_operation_record"]
    K --> L["逐条装配: 赛程与官媒外链 -> 当前用户核实态与全员核实表 -> 变更记录 -> 三级 updateTime -> 比赛变动前后 2 元组"]
    L -- "正常" --> M["返回 HTTP 200 code=0, data=EventTaskDTO[], meta"]
    L -- "任一异常" --> E5["catch Exception 返回 code=31 服务异常"]
```

### 4.2 人工告警准入与过滤决策规则

1. **基础准入条件（硬约束）**：
   - `task.event_id = s_event.event_id` 且 `s_event.source_type = 's_match.match_id'`。
   - `s_event.source_id = s_match.match_id`（必须存在有效标准化比赛）。
   - **人工添加隔离**：`EXISTS (SELECT 1 FROM toto_account ta WHERE ta.account = task.create_account)`；系统自动采集事件（如 `create_account = 'data-computation'` 等不在 `toto_account` 的账号）一律排除。注：该判断不检查 `toto_account.account_status` 或 `is_deleted`，已停用/逻辑删除的历史人工账号创建的告警仍可见。
   - **正式赛程关联**：主查询 `INNER JOIN all_matchup_time`（`bd_batch_matchup` 按 `match_id` 分组），仅返回已进入北单正式赛程的比赛告警（模块 `Q-001` 已确认业务上不存在无比赛编号的人工告警；但 `countQuery` 遗漏该内连接，详见第 7.1 节）。

2. **多条件叠加（全部为逻辑 `AND`）**：
   - **告警类型**：`eventTypeList` 非空时 `s_event.event_type IN (:eventTypeList)`；告警列表业务传 `[1,2]`（全部）、`[1]`（比赛异常）、`[2]`（数据异常）。
   - **异常类型**：`taskType` 非空时 `task.task_type = :taskType`（精确匹配，区分大小写）。
   - **确认状态**：`confirmResult` 非空时 `task.confirm_result = :confirmResult`（全局状态，所有登录用户看到一致结果）。
   - **告警时间范围**：`startTime` 非空时 `task.create_time >= :startTime`；`endTime` 非空时 `task.create_time <= :endTime`；两端均闭区间、秒级精度，按北京时间（数据库存储时钟）比对。
   - **比赛编号模糊查询**：`matchupUniqueNo` 非空时，存在任一条关联的 `bd_batch_matchup` 满足 `LOWER(bbm.matchup_unique_no) LIKE CONCAT('%', LOWER(:matchupUniqueNo), '%')` 即命中；若同一 `match_id` 对应多个比赛编号，命中其中一个编号即返回该告警及其完整编号列表。
   - **当前用户核实状态（`checkStatus`）四分支**：

| 请求 `checkStatus` | 业务含义 | 当前 SQL 过滤实现（`TaskRepository` L57～L70） | 多用户隔离与边界说明 |
|---|---|---|---|
| `null`（省略） | 全部 | 不过滤 | 返回当前用户已核实与未核实的全部告警 |
| `1` | 已核实 | `EXISTS (SELECT 1 FROM event_match_check emc WHERE emc.check_source_id = t.event_id AND emc.check_status = 1 AND emc.create_account = :account)` | 严格绑定当前登录 `account`：用户 A 核实后，A 查 `checkStatus=1` 可见、B 查 `checkStatus=1` 不可见；注：SQL 缺 `emc.check_type = 1`（见第 7.1 节） |
| `0` | 未核实 | `NOT EXISTS (SELECT 1 FROM event_match_check emc WHERE emc.check_source_id = t.event_id AND emc.create_account = :account)` | 严格绑定当前登录 `account`；若存在当前用户的 `check_status=0` 脏记录会被 `NOT EXISTS` 排除（既不中 `0` 也不中 `1`） |
| 其他整数（如 `2`/`-1`） | 非法值 | `CASE ... ELSE TRUE END`（**不过滤**） | 实现观察：不报错也不返空，静默等同“全部” |

### 4.3 动态排序与分页规则

| 请求 `confirmResult` | 第一排序键 | 第二排序键 | 边界与说明 |
|---|---|---|---|
| `null`（全部）或 `0`（未确认） | `task.create_time DESC`（告警时间倒序） | `bbm.match_time ASC`（开赛时间正序） | 符合 PRD 规则 2 及 `Q-003` 确认口径 |
| `1`（已确认）或 `2`（已解除） | `task.confirm_time DESC`（确认时间倒序） | `bbm.match_time ASC`（开赛时间正序） | 与变更管理模块统一；若 `confirm_time` 为 `NULL` 在 MySQL `DESC` 排序中排最后 |
| 其他整数（如 `3`） | `NULL`（跳过） | `bbm.match_time ASC` | 正常库无此状态返空；若有脏数据则仅按 `match_time ASC` 排 |

- **时间与排序边界**：
  - `bbm.match_time` 来自 CTE `all_matchup_time` 中的 `any_value(match_time)`（按 `match_id` 分组）；同一场比赛多条 `bd_batch_matchup` 正常开赛时间一致，若脏数据不一致则取值不确定。
  - 排序语句**无第三级稳定决胜键**（如 `task_id DESC`），当多条告警的第一、第二排序键同时相等时，跨页顺序依赖 MySQL 执行计划，可能不稳定。
  - 分页为 1-based（`page=1` 对应 SQL `LIMIT size OFFSET 0`），`totalPages = ceil(totalElements / size)`，`totalElements` 来自独立 `countQuery`。

### 4.4 关联数据聚合与派生字段计算流程

当前页 `TaskEntity` 查出后（若为空列表直接跳过聚合），`MonitorQueryService.loadRelatedData` 按以下顺序批量装配每条 `EventTaskDTO`：

1. **初始化默认结构**（L208～L217）：`matchupUniqueNoList=[]`、`eventMatchErrorList=[]`、`eventMatchCheckEntityList=[]`、`checkStatus=0`（未核实）、`updateTime=task.updateTime`（第三级兜底）、`eventEntity=eventEntityMap.get(task.eventId)`。
2. **赛程、基础主数据与官媒外链装配（`setMatchExpansion`，L311～L395）**：
   - 按 `eventEntity.sourceId` 取全部 `bd_batch_matchup` 记录，将其 `matchup_unique_no` 按自然序升序排列写入 `matchupUniqueNoList`（若含 `null` 元素会抛 NPE）。
   - 取首条 `bd_batch_matchup` 的 `matchId`、`sportId`、`matchTime`、四比分（`home/awayScoreHalf`、`home/awayScore`），并据其 `manualSeasonId`、`homeTeamId`、`awayTeamId` 关联：
     - `m_season`：`seasonBdShortName`（`bd_short_name`）、`officialWeb`、`mediaWebName1..3`、`mediaWeb1..3`；
     - `r_season_team`（按 `manual_season_id + manual_team_id`）：`homeSeasonBdTeamName`、`awaySeasonBdTeamName`（`season_bd_team_name`，主客顺序严格与 `bd_batch_matchup` 一致）；
     - `m_team`：`homeTeamOfficialWeb`、`awayTeamOfficialWeb`（`official_web`）；
     - `s_match`：绑定内部 `@JsonIgnore sMatchEntity`，并通过 `SMatchStatus.fromId(getMatchBaseStatusCode(s_match.status_id))` 生成基础比赛状态描述写入 `eventMatch.statusDesc`（如 `1003` -> `"未开赛(未入稿)"`）。
   - 汇总全部 `bd_batch_matchup` 的非空停售时间去重升序写入 `saleEndTimeList`，并取首个非空的 `game1260SaleEndTime`、`game1200MatchupNo`、`game1260MatchupNo`、`game1270MatchupNo`。
3. **核实记录与当前用户核实状态装配（`setEventCheck`，L274～L308）**：
   - 按 `check_type = 1`（`CheckTypeEnum.EVENT`）批量查询 `event_match_check`：
     - 将该事件**所有用户**的核实记录按 `check_time DESC (nullsLast), check_id DESC (nullsLast)` 排序，写入 `eventMatchCheckEntityList`（供详情/确认弹窗展示）。
     - 按 `eventId + loginUser.account` 查找当前登录用户核实记录：若存在，取首条记录，将 `updateTime` 覆盖为 `checkTime`（第二级优先级）、设置 `checkChannel`，并最终将 `checkStatus` 置为 `1`（`VERIFIED`）；若不存在，保持 `checkStatus=0`、`checkChannel=null`、`updateTime` 仍为 `task.updateTime`。
4. **变更处理记录装配（`setTaskOperationRecord`，L235～L271）**：
   - 按 `event_id` 查询 `task_operation_record`（注意与过滤 `changeType` 时按 `task_id` 关联不同），按 `create_time DESC (nullsLast), operation_record_id DESC (nullsLast)` 排序写入 `taskOperationRecordEntityList`（无记录时为 `[]`）。
   - 若非空，取首条（最新）记录的 `changeType` / `createTime` 写入 `processDesc` / `processDateTime`，并逐条调用 `entity.buildChangeInfo(gson)` 将 `changeInfo` JSON 反序列化至对应字段。
5. **更新时间三级优先级最终裁定（L225～L227）**：
   - 若 `task.confirmTime != null`，将 `updateTime` 最终覆盖为 `task.confirmTime`（第一级优先级）。
   - 完整生效优先级：`task.confirm_time`（已确认/已解除写入） > 当前用户 `event_match_check.check_time` > `task.update_time`。因此已确认/已解除告警后续经 `API-001` 修改异常详情或经 `/monitor/remark` 修改备注导致 `task.update_time` 更新时，列表 `updateTime` 仍稳定保持 `task.confirm_time`。
6. **比赛详情变动前/变动后装配（`MatchEventService.generateEventMatchError`，L47～L204）**：
   - 前置校验：`eventEntity`、`taskEntity`、`taskType`、`identityData` 任一为空，或 `taskType` 不在 8 类映射表中，返回 `[]`。
   - 正常固定返回 2 元组 `[变动前, 变动后]`：
     - `变动前`（`title="变动前"`）：复制 `eventMatch` 赛程底板及 `matchupUniqueNoList`，`statusDesc` 固定 `"-"`，四比分清空为 `null`（仅赛果争议非状态变更型从 `identity_data.beforeChange*Score*` 回填）。
     - `变动后`（`title="变动后"`）：以 `变动前` 为底板，按 `taskType` 与 `identity_data.eventName` 仅覆盖对应变动字段：

| `task.task_type` | `identity_data.eventName` 条件 | `变动后` 覆盖字段（缺失时沿用变动前） | 特殊处理 |
|---|---|---|---|
| `比赛提前` | 任意 | `matchTime` ← `afterChangeMatchTime` | 按 `Utils.parseLocalDateTime` 解析 |
| `比赛推迟` / `比赛延期` | `== "开赛时间变更"` | `matchTime` ← `afterChangeMatchTime` | — |
| `比赛推迟` / `比赛延期` | `!= "开赛时间变更"` | `statusDesc` ← `afterChangeStatus` | — |
| `比赛中断` / `比赛取消` / `比赛腰斩` | 任意 | `statusDesc` ← `afterChangeStatus` | `比赛腰斩` 仅历史兼容 |
| `赛果争议` | `== "比赛状态变更（完场->其他状态）"` | `statusDesc` ← `afterChangeStatus` | 不填充比分 |
| `赛果争议` | 其他（如 `"比分变更"`） | `变动前` 填 `beforeChange*Score*`；`变动后` 填 `afterChange*Score*` | 若 `s_match` 加载时触发主客反向（`bd_matchup_home_team_id != null && home_team_id != null && bd_matchup_home_team_id != home_team_id`），**同步对调变动前与变动后的半场/全场主客比分**以对齐北单主客顺序 |
| `球队变更`（历史兼容） | 任意 | `homeSeasonBdTeamName` ← `afterHomeTeamName`（回退 `homeTeamNameZh`）；`awaySeasonBdTeamName` ← `afterAwayTeamName`（回退 `awayTeamNameZh`） | PRD 已删除线废弃球队变更顺序/高亮规则，仅代码保留兼容 |

---

## 5. 响应字段与结果分支

### 5.1 顶层响应结构（`CommonResultPageable<EventTaskDTO>`）

| 字段 | 类型 | 含义与取值 | nullable / 条件语义 |
|---|---|---|---|
| `code` | `integer(int32)` | `0` 成功；`2` 参数绑定失败或直连缺登录头；`31` 服务异常；`32` BFF 调用失败；`1002` 未登录；`1005` 无权限；`500` 系统异常 | 非空 |
| `message` | `string` | 成功固定 `"OK"`；失败为具体错误描述 | 非空 |
| `data` | `array<EventTaskDTO>` \| `null` | 成功时为当前页告警对象数组（空结果时为 `[]`）；失败时为 `null` | 成功非空数组，失败为 `null` |
| `meta` | `object` \| `null` | 成功时包含 `{ "totalPages": int, "totalElements": long }`；`CommonResultPageable.error` 返回时为 `null`；经 `UnifiedExceptionHandler`/BFF 网关返回 `CommonResult` 时**不返回 `meta` 字段** | 成功非空对象，失败为 `null` 或缺字段 |

> 注：响应分页列表直接位于顶层 `data` 数组，总条数/总页数位于 `meta`，**不存在 `data.content` 嵌套**（纠偏 `DC-001` 第 96 行的旧笔误）。所有 `LocalDateTime` 字段均由 Jackson 序列化为 `"yyyy-MM-dd HH:mm:ss"` 格式字符串（`CommonConfigBeans` L81～L84）。

### 5.2 列表元素 `EventTaskDTO` 核心字段表

| 字段路径 | 类型 | 业务含义与来源映射 | 空值 / 条件语义 |
|---|---|---|---|
| `matchupUniqueNoList` | `array<string>` | 该比赛关联的全部北单比赛唯一编号（`bd_batch_matchup.matchup_unique_no`），自然序升序排列 | 正常非空数组；若赛程缺失为 `[]` |
| `checkStatus` | `integer` | **当前登录用户**核实状态：`0` 未核实、`1` 已核实（来自 `event_match_check(check_type=1)`） | 非空，默认 `0` |
| `checkChannel` | `string` \| `null` | 当前登录用户的复核渠道（如 `联赛官网`/`当地媒体`/`俱乐部官网`/`官方社交媒体`） | 当前用户未核实时为 `null` |
| `updateTime` | `string(datetime)` \| `null` | 列表“更新时间”列：`task.confirm_time` > 当前用户 `check_time` > `task.update_time` | 正常非空；仅当 `confirm_time==null` 且当前用户核实记录 `check_time==null` 时可能为 `null` |
| `processDesc` / `processDateTime` | `string` / `datetime` \| `null` | 最新一条变更记录的 `change_type` 与 `create_time`（变更管理消费） | 无变更记录时为 `null` |
| `taskEntity` | `TaskEntity` | 告警任务主体：含 `taskId`、`eventId`、`taskName`、`taskType`（异常类型）、`taskRole`、`confirmResult`（`0` 未确认/`1` 已确认/`2` 已解除）、`confirmTime`、`confirmAccount`、`taskStatus`、`attributionTitle`（`一级-二级`）、`attributionDesc`（异常详情）、`taskRemark`（备注）、`taskDetail`、`createAccount`、`createTime`（告警时间）、`updateAccount`、`updateTime` | 非空；`@PostLoad` 自动按首个 `"-"` 拆分 `attributionTitle` 填充 `attributionTitleLevel1`、`attributionDescLevel2`（不含 `"-"` 或为 `null` 时二字段为 `null`） |
| `eventEntity` | `SEventEntity` \| `null` | 告警事件主体：含 `id`（`event_id`）、`eventType`（`1` 比赛异常/`2` 数据异常/`3` 预警/`0` 无异常）、`eventLevel`、`identityData`（JSON 字符串，含 `sourceName` 告警渠道、`eventName`、变动前后字段等）、`sourceType`、`sourceId`（`match_id`）、`reasonTitle`、`reasonDesc`、审计列 | `s_event` 缺失时为 `null`；`@Transient confirmResult` 未赋值恒为 `null` |
| `eventMatch` | `EventMatchDTO` \| `null` | 北单赛程与官媒外链聚合：`matchId`、`sportId`（运动项目）、`seasonBdShortName`（赛事简称）、`matchTime`（开赛时间）、`homeSeasonBdTeamName` / `awaySeasonBdTeamName`（主/客队北单全称，按北单赛程主客序）、`officialWeb`、`mediaWebName1..3`、`mediaWeb1..3`、`homeTeamOfficialWeb`、`awayTeamOfficialWeb`、`statusDesc`（基础比赛状态文案）、四比分、`saleEndTimeList`（默认 `[]`）、`game1260SaleEndTime`、`game1200/1260/1270MatchupNo` | 未匹配 `bd_batch_matchup` 时整个对象为 `null`；官媒链接未配置时为 `null` 或 `""`；无对应 `r_season_team` 时队名为 `null` |
| `eventMatchErrorList` | `array<EventMatchErrorDTO>` | 比赛详情变动前后对比列表（`[变动前, 变动后]`，含 `title`、`matchId`、`matchupUniqueNoList`、`sportId`、`seasonBdShortName`、`statusDesc`、`matchTime`、主客队全称、半/全场四比分） | 正常为 2 元素数组；异常类型不在 8 类映射或 `identityData` 为空时返回 `[]`；非比分争议场景四比分为 `null` |
| `eventMatchCheckEntityList` | `array<EventMatchCheckEntity>` | 该事件全部用户的核实记录（`check_type=1`），按 `check_time DESC, check_id DESC` 排序（含 `checkId`、`checkResult`、`checkStatus`、`checkChannel`、`checkTime`、`createAccount` 等） | 无人核实时返回 `[]`（注意：即使当前用户未核实，只要他人已核实，该列表仍非空） |
| `taskOperationRecordEntityList` | `array<TaskOperationRecordEntity>` | 该事件关联的变更处理记录，按 `create_time DESC, operation_record_id DESC` 排序并解析 `changeInfo` 到对应子类对象 | 无变更记录时返回 `[]` |

> 隐藏字段说明：`EventTaskDTO.sMatchEntity` 标注 `@JsonIgnore`，仅用于后端内部组装 `eventMatchErrorList` 时的主客反向判断，**不会出现在响应 JSON 中**。

### 5.3 结果分支

1. **成功有结果**：HTTP 200，`code=0`，`message="OK"`，`data` 为长度 `1..size` 的 `EventTaskDTO` 数组，`meta.totalElements > 0`、`meta.totalPages >= 1`。
2. **成功空结果（无匹配记录）**：HTTP 200，`code=0`，`message="OK"`，`data=[]`，`meta={"totalPages": 0, "totalElements": 0}`（含 `startTime > endTime`、不存在的 `taskType`/`confirmResult`/`eventTypeList`、无命中 `matchupUniqueNo`、空串 `taskType=""` 等场景）。
3. **成功越界页码（有总数但当前页无数据）**：如库中符合条件共 3 条，传 `page=2&size=10`，返回 HTTP 200、`code=0`、`data=[]`、`meta={"totalPages": 1, "totalElements": 3}`。
4. **参数类型/日期格式绑定失败**：HTTP 200、`code=2`、`message=<BindException 绑定错误文案>`、`data=null`（无 `meta` 字段）。
5. **网关认证/权限拒绝（BFF）**：HTTP 200、`code=1002` 或 `1005`、`data=null`（无 `meta` 字段）；直连 `data-backend` 缺登录头返回 HTTP 200、`code=2`、`message="请先登录"`、`data=null`、`meta=null`。
6. **服务异常**：HTTP 200、`code=31`（后端捕获：`message="服务异常"`，`data=null`，`meta=null`）或 `code=32`/`500`（BFF I/O 或系统异常）。

---

## 6. 职责边界与副作用

### 6.1 职责划分

| 归属层 | 职责范围 | 是否属本接口测试断言 |
|---|---|---|
| 本接口（后端业务契约） | 人工告警隔离（`toto_account` + `s_event.source_type`）；多条件过滤（含大小写不敏感编号模糊查、时间闭区间、当前登录账号核实态隔离）；双口径动态排序与 1-based 分页；赛程/官媒外链/核实列表/变更记录/变动前后 2 元组聚合；三级优先级 `updateTime` 计算；参数类型/格式绑定拦截 | **是** |
| 统一鉴权与权限专项（BFF 网关） | 登录态 Cookie 校验（`code=1002`）及 `toto_permission.urls` 菜单/接口权限校验（`code=1005`），对应 PRD L6277 `异常管理 -> 告警管理 -> 查询` 及复用本 URL 的其他模块权限 | **否**（仅记录 URL 与权限依赖，归属统一鉴权/权限专项与前端功能测试，不在单接口业务测试中展开角色矩阵） |
| 前端 UI / 交互层 | 下拉框选项文案与默认显示；异常类型/比赛编号为空时显示 `"-"`；运动项目 ID→中文名称映射；赛事简称点击展开官网/媒体下拉菜单、球队全称点击新标签页打开官网、无链接时呈普通文本；按 `confirmResult` 与角色权限控制操作列【详情】/【核实】/【确认】/【备注】/【修改】按钮显隐与点击弹窗；【重置】按钮恢复默认筛选条件且**不刷新列表**（`RSU-009`）；弹窗渲染与变动字段高亮 | **否**（归属功能/UI 测试，接口仅提供底层数据与外链字段） |
| 相邻写接口 | 新增人工告警（`POST /monitor`）、告警核实（`POST /event-match-check`）、异常确认（`POST /event-match-check/event/confirm`）、告警备注（`POST /monitor/remark`）、修改详情（`POST /monitor/attribution-desc`） | 仅作前置造数或跨接口结果可见性校验，不重复测试写接口自身校验逻辑 |

### 6.2 读写副作用与重复调用语义

- **严格只读、零写副作用**：本接口仅对 `task`、`s_event`、`toto_account`、`s_match`、`bd_batch_matchup`、`bd_game_draw`、`m_season`、`m_team`、`r_season_team`、`event_match_check`、`task_operation_record` 执行只读查询；不修改任何业务表，不触发 Hibernate Envers `audit_*` 审计表，不写入 `toto_operation_record` 操作日志表。
- **幂等与多用户并发语义**：相同数据基线下以同一账号重复调用结果一致（同排序键无决胜键的并列记录除外）；不同登录账号并发调用时，各自按自身 `account` 独立计算 `checkStatus`、`checkChannel`、`updateTime` 及 `checkStatus` 过滤结果，互不串扰。

---

## 7. 来源差异、假设与待确认问题

### 7.1 来源差异与实现风险清单

1. **主查询与 `countQuery` 表连接不一致导致分页总数失真（严重实现差异）**：
   - `TaskRepository.findWithEventTaskMatch` 主查询（L25～L32）执行了 `INNER JOIN all_matchup_time`（要求匹配 `bd_batch_matchup`），但 `countQuery`（L75～L80）**未关联 `bd_batch_matchup`**。
   - **对测试的影响**：虽经模块 `Q-001` 确认正常业务不会出现未关联 `bd_batch_matchup` 的人工告警，但若环境存在此类历史/脏数据，会导致 `meta.totalElements` 偏大、`data` 实际返回条数少于 `size` 甚至空页；测试造数务必保证每条测试告警均关联有效 `bd_batch_matchup`，同时可将此差异作为潜在缺陷/边界风险单独识别。
2. **`checkStatus` SQL 过滤缺失 `check_type = 1`、漏判 `check_status = 0` 且非法值退化为全量（实现观察与潜在缺陷）**：
   - `TaskRepository` L57～L70 的 `event_match_check` 子查询未加 `emc.check_type = 1`（而 `MonitorQueryService` L184 装配时加了 `check_type = 1`），且 `checkStatus=0` 仅判 `NOT EXISTS (... AND create_account = :account)` 而非 `check_status = 0`；此外 `CASE ... ELSE TRUE END` 使传入非 0/1 整数（如 `checkStatus=2` 或 `-1`）时退化为**不过滤核实状态、返回全量**。
   - `MonitorQueryService.setEventCheck` L300～L304 只要命中 `eventId + account` 分组即在 L304 硬编码覆盖 `checkStatus = VERIFIED(1)`（忽略实体原 `checkStatus`），且字符串拼接 `eventId + account` 无分隔符；若命中记录的 `checkTime` 为 `null` 且 `confirmTime` 为 `null`，会将原本兜底的 `task.updateTime` 覆盖为 `null`。
3. **动态排序缺少第三级稳定决胜键及 `sort` 参数冲突风险（实现观察）**：
   - 排序仅含两级（`confirm_time/create_time DESC`, `bbm.match_time ASC`），无 `task_id DESC` 兜底；同时间测试数据易出现分页顺序漂移，造数应错开主/次排序时间或显式验证并列边界。
   - `all_matchup_time` 使用 `any_value(match_time)`，同一 `match_id` 关联多条 `bd_batch_matchup` 时依赖各行 `match_time` 一致。
   - 原生 SQL 已写死 `ORDER BY`，外部若传 `Pageable` 的 `sort` 参数可能引发 SQL 语法异常（`code=31`，未实测）。
4. **`eventTypeList` 未传时跨模块返回预警/无异常记录（契约分工）**：
   - PRD 定义告警列表“告警类型默认全部”仅含比赛异常与数据异常；但 `GET /monitor` 复用于预警与变更模块，不传 `eventTypeList` 时 SQL 不限制 `event_type`，会连同 `event_type=3`（预警）与 `0`（无异常）一并返回。告警列表测试“全部”场景须明确传 `eventTypeList=1,2`，不传则按接口通用全量语义断言。
5. **BFF `TrimRequestWrapper` 对 GET 参数的特殊行为（契约与实现差异）**：
   - 对非 `application/json` 的 GET 请求，仅 trim `values[0]`，重复键的后续值（如 `?eventTypeList=%201%20&eventTypeList=%202%20`）不裁剪；
   - 传纯空白参数（如 `?taskType=%20%20`）时，`buildQueryString()` 仍发出 `?taskType=`（空串），后端因无 `StringTrimmerEditor` 导致 `taskType=""` 精确匹配 `t.task_type = ''` 查出空结果（而 `matchupUniqueNo=""` 被 `Utils.isEmpty` 转为 `null` 查全量，`drawNo=""` 变成 `LIKE '%%'`）；
   - 若客户端带 `Content-Type: application/json` 发起 GET 请求，将跳过 query 参数 trim。
6. **`matchupUniqueNo` 未转义 SQL LIKE 通配符及 `utf8mb4_bin` 大小写规则差异（实现观察）**：
   - `matchupUniqueNo` 经 `LOWER(...)` 忽略英文大小写，但未转义 `%`、`_`、`\`，输入 `%` 会命中所有带非空比赛编号的记录；而 `taskType`、`drawNo`、`changeType` 与账号比对受 `utf8mb4_bin` 约束区分大小写。
7. **异常脏数据触发整页 `code=31` 失败风险（实现观察）**：
   - 当前页任意一条记录存在以下情况时，整个列表请求会被 `listEventTask` L122 catch 并返回 `code=31`（无明细）：① `bd_batch_matchup.matchup_unique_no` 为 `NULL`（L327 `Comparator.naturalOrder()` NPE）；② `s_match.status_id` 非法或 `NULL`（L347 `orElseThrow()`）；③ `task_operation_record.change_type` 非枚举值或 `change_info` 畸形 JSON（L262）；④ `s_event.identity_data` 畸形 JSON 或非法 `afterChangeMatchTime` / 非数字比分（`MatchEventService`）。
8. **OpenAPI 文档多处过时与不精确（契约差异）**：
   - `data-backend-openapi.json` `GET /monitor` description 存在 6 处过时描述：① 排序规则遗漏 `confirmResult=2`（已解除）；② `taskType` 枚举注释遗漏“比赛延期”；③ 误称异常描述/原因/详情取自 `taskEntity.taskDesc` 与 `taskEntity.taskDetail.checkConfirm.*`（实际取 `taskEntity.attributionTitle`/`attributionDesc`）；④ 误称 `eventMatchErrorList.title` 为“变更前/变更后”（实际为 `"变动前"`/`"变动后"`）；⑤ `updateTime` 描述遗漏第三级兜底 `task.updateTime`；⑥ `page` 参数 description 写 1-based 但 schema 导出为 `default: 0, minimum: 0`（实际以 `application.yaml` `one-indexed-parameters: true` 为准）。
9. **模块 `DC-001` 局部偏差与主客反向判断依据**：
   - `DC-001` 第 96 行笔误将空结果写为 `data.content=[]`（实际为顶层 `data=[]` + `meta`）；
   - `MatchEventService` L113 判断主客队反向调换比分依据的是 `s_match.bd_matchup_home_team_id != null && s_match.home_team_id != null && !Objects.equals(bd_matchup_home_team_id, home_team_id)`（`SMatchEntity.@PostLoad`），而非 `bd_batch_matchup.team_reverse`；
   - `DC-001` 第 97 行提示：核库对照 SQL 若仅在 `confirm_result=1` 时取 `confirm_time`，会与实码在已解除态（`confirm_result=2` 且 `confirm_time != null`）同样优先取 `confirm_time` 存在口径差异，断言须以 PRD L3557 与实码一致口径（已确认与已解除有 `confirm_time` 时均取 `confirm_time`）为准。
10. **当前未实测假设与待运行环境核实项**：
    - 实库快照 `202610261418.sql` 不含 `toto_permission` 数据行，`GET /data-backend/monitor` 在测试库绑定的具体 `permission_id` 与 `level3` 权限码集合需在运行库确认（不影响本接口单接口测试方案）；
    - `BindException` 经 BFF 转发后的具体 `message` 格式、`sort` 参数传入原生 SQL 时的实际错误行为、以及带 `Content-Type: application/json` 发起 GET 请求时 `TrimRequestWrapper` 的实际表现尚未在运行环境实测，交由后续自动化实施阶段核验。

### 7.2 待确认问题

- **本接口专属待确认问题**：当前无待确认问题，详见 [接口问题确认清单](./clarification-questions.md)。
- **引用的模块级已确认问题**（均已 `answered`，不重复登记）：
  - [模块 Q-001](../../preanalysis/03-clarification-questions.md)：确认无“无比赛编号”历史场景，主查询按 `bd_batch_matchup` 内连接为准。
  - [模块 Q-002](../../preanalysis/03-clarification-questions.md)：确认弹窗上下半区结构及已解除态空异常原因/空异常详情口径。
  - [模块 Q-003](../../preanalysis/03-clarification-questions.md)：确认核实状态与确认状态为单选下拉默认“全部”，选“全部”按告警时间倒序、开赛时间正序排列。
  - [模块 Q-008 / Q-009 / Q-010](../../preanalysis/03-clarification-questions.md)：确认存量功能口径、API 不重复覆盖菜单权限校验以及环境/数据库配置入口。

---

## 8. 测试方案交接

- **可交接的核心行为基线**：
  1. **准入隔离**：仅返回 `s_event.source_type='s_match.match_id'` 且创建账号存在于 `toto_account` 的人工告警，排除系统自动采集告警与非 `s_match.match_id` 事件；核验 `eventTypeList`（`[1,2]`、`[1]`、`[2]`、不传跨预警/无异常对比）。
  2. **多维度筛选与组合**：异常类型 8 类精确匹配、`checkStatus`（`0`/`1`/`null` 及非法整数退化边界）按当前登录账号隔离、`confirmResult`（`0`/`1`/`2`/`null`）全局一致、`startTime`/`endTime` 秒级闭区间（单侧/双侧/相等/`startTime > endTime`）、`matchupUniqueNo` 忽略大小写模糊查（含一场多编号命中与空串处理），以及多条件组合与复用参数（`drawNo`/`changeType`/`taskStatus`）校验。
  3. **动态排序与分页**：`confirmResult=null/0` 按 `create_time DESC, match_time ASC`、`confirmResult=1/2` 按 `confirm_time DESC, match_time ASC`；1-based 分页（`page=1`、`page=0`/负数回退、跨页、`page > totalPages`、自定义 `size`、`meta.totalElements`/`totalPages` 核对）。
  4. **核心派生与聚合字段**：`updateTime` 三级优先级（确认时间 > 本人核实时间 > 记录更新时间，含修改详情后仍保持 `confirm_time`）；`matchupUniqueNoList` 升序；`eventMatch` 赛程/赛季简称/主客队北单全称及官媒外链字段；`eventMatchCheckEntityList` 全员核实记录按 `check_time DESC, check_id DESC` 排序；`eventMatchErrorList` `[变动前, 变动后]` 分型覆盖及 `s_match` 主客反向比分调序；`taskEntity.attributionTitleLevel1`/`attributionDescLevel2` 拆分及 `sMatchEntity` 不外泄。
  5. **异常与跨层边界**：非法参数类型/日期格式触发 `BindException -> code=2`；直连缺登录头 `code=2`；空结果形态；BFF `TrimRequestWrapper` 对前后空格、纯空白参数与多值参数的影响；主查询与 `countQuery` 差异边界。
- **可复用卡片与闭包**：[RSU-001～009](../../preanalysis/02-sentence-test-point-map.md)、[FC-001](../../preanalysis/context-cards/FC-001-告警列表查询与聚合链路.md)、[FC-002](../../preanalysis/context-cards/FC-002-比赛详情变动前后展示链路.md)、[DC-001](../../preanalysis/data-closures/DC-001-告警列表与详情聚合数据闭包.md)、[ADC-001](./data-closures/ADC-001-告警列表多表聚合与过滤排序数据路径.md)。
- **测试归属提醒**：菜单/接口鉴权（`1002`/`1005`）归统一鉴权专项；按钮显隐、空值显 `"-"`、超链下拉/新标签页跳转、【重置】不刷新与弹窗交互归前端功能测试。本阶段不输出测试点、可执行 SQL oracle、Excel 用例或脚本，均交由 `api-test-plan` 与 `api-test-automation-design` 承接。

分析状态：ready  
测试方案就绪：是，本接口的查询参数、过滤与排序规则、多用户核实态隔离、聚合字段语义及跨层风险均已查明并锁定，可直接进入单接口测试方案设计。
