# API-005 批量匹配竞彩赛事接口分析

> operation：`POST /relations/sporttery/competition` · `matchCompetitions`（管理端 BFF 代理路由：`POST /data-backend/relations/sporttery/competition` · `mirrorRestPost_12`）  
> 分析状态：ready

## 1. 接口定位与结论摘要

本接口为第 13 轮冲刺（`PBL-632 竞彩赛事管理`、`PBL-639 操作日志与系统权限扩展`）全新新增的管理端批量写接口，用于在【基础信息管理 -> 竞彩赛事管理 -> 匹配赛事】（`MOD-11-03-02`）中将 1 条竞彩来源赛事批量关联到 1 至多个同运动项目的标准化赛事（仅新增，不支持解绑或修改已有关系）。

- **输入与输出**：接收 `application/json` 请求体 `SportteryCompetitionMatchRequest`（`sportId`、`sportteryLeagueId`、`manualCompetitionIds`），返回 `CommonResult<SportteryCompetitionMatchResponse>`；成功时 `code=0`、`message="OK"`、`data={mappedCount, relations: [{relationId, manualCompetitionId}]}`（按请求 ID 顺序返回，不含 `version`）。
- **核心业务口径**：
  - **事务与行锁串行化**：在 `READ_COMMITTED` 事务内依次完成入参完整性与去重校验 → 按运动分表 `SELECT ... FOR UPDATE` 悲观锁定来源联赛行 → 校验全部目标标准化赛事存在且与请求 `sportId` 一致 → 校验目标赛事尚未与**当前**竞彩来源赛事建立关系 → 全部通过后批量写入 `r_sporttery_basic_data`（服务端固定写入 `source_type=4`，不接受客户端指定）。
  - **严格整批原子性**：单批内任一目标不存在、运动项目不匹配或已与当前来源匹配，均拒绝整个批次并回滚事务，**不得部分写入**；已有关系冲突按请求 `manualCompetitionIds` 顺序报告首个冲突（`"{赛事简称}已匹配"`，简称缺失/空白时实现回退目标 ID）。
  - **单来源冲突隔离**：同一标准化赛事已关联到**其他**竞彩来源赛事（或其他 `source_type`）不构成冲突，仍允许与当前竞彩赛事建立关联。
  - **双层审计与不修改边界**：本接口仅新增 `r_sporttery_basic_data`（含 Spring Data JPA 填充的 `create_account`/`update_account`/`create_time`/`update_time`），并按全平台既有已测 `@Audited` 通用设计与实库已建表预期同步向 `audit_r_sporttery_basic_data` 写入新增修订（`revtype=0`）；同时经 BFF `@OperationLog` 对每次通过 `#149` 鉴权进入代理的请求（含成功、业务失败及 0 字节空请求体、框架失败）均按整批向 `toto_operation_record` 写入 1 条日志（`operation_module="基础信息管理"`、`operation_type="竞彩赛事匹配"`、`operation_code="jcxxgl:jcssgl:match"`，`operation_key1/2/3` 为 `NULL`）；严禁修改来源联赛 `update_time`、`m_competition` 匹配状态、`r_basic_data` 或赛程/标准比赛表。
  - **⚠ 已知实现偏差提示**：现行代码存在 4 项已知实现偏差（空请求体切面 NPE 漏记日志、实体私自禁用 Envers、实库缺联合唯一键且未捕获完整性异常、精确 `application/json` 畸形 JSON 过滤层直抛 500），详见 §7.1.1，均不得作为正常预期。

---

## 2. 分析范围与依据

### 2.1 接口范围与调用边界

- **外部调用路径**：管理端前端及接口测试通过 `data-bff` 调用 `POST /data-backend/relations/sporttery/competition`（`ProxyController.mirrorRestPost`，`data-bff-openapi.json` 中 `operationId: mirrorRestPost_12`）。
- **内部服务 operation**：`data-bff` 剥离 `/data-backend` 前缀后转发至 `data-backend` 的 `POST /relations/sporttery/competition`（`SportteryCompetitionController.matchCompetitions`，`data-backend-openapi.json` 中 `operationId: matchCompetitions`）。
- **认证与权限上下文**：
  - 外部请求由统一网关层校验管理端登录 Session（`code=1002`）与菜单角色权限 `#149`（`jcxxgl:jcssgl:match`，基础信息管理 → 竞彩赛事管理 → 匹配），该权限 `toto_permission.urls` 仅绑定 `POST /data-backend/relations/sporttery/competition`（无权返 `code=1005`）；仅具 `#148` 查询权限不可调用本接口，仅具 `#149` 也不授予读权限。本接口业务代码不包含数据级权限或账号/中心隔离校验。
  - 鉴权通过后，BFF 注入内部请求头 `x-login-user` 转发至 `data-backend`，仅用于 `AuditorAwareService` 填充 `r_sporttery_basic_data.create_account` / `update_account`（直连后端无头时回退 `systemUser`），以及 BFF `OperationLogAspect` 写入 `toto_operation_record` 操作账号与角色快照。本产物不抄录任何凭据、Cookie、Token 或个人账号标识。
- **上下游及本次不分析的邻接接口**：
  - 上游查询与写后验证：`GET /data-backend/sporttery/competition`（[API-001](../API-001-get-competition-list/interface-analysis.md)，写后 `matchStatus` 变为 `1`、`updateTime` 不变）、`GET /data-backend/relations/sporttery/competition/candidates`（[API-002](../API-002-get-competition-candidates/interface-analysis.md)，写后新增项变为 `matchStatus=1` 且置顶）。
  - 同页只读预览：`GET /data-backend/relations/sporttery/competition/source-matches`（[API-003](../API-003-get-source-match-preview/interface-analysis.md)）、`GET /data-backend/relations/sporttery/competition/match-preview`（[API-004](../API-004-get-standard-match-preview/interface-analysis.md)），写前后均不受本接口修改。
  - 下游消费：`data-computation` 竞彩比赛预处理读取 `r_sporttery_basic_data`（`source_type=4`）；操作日志查询页 `GET /operation/record`（`MOD-13`）读取 `toto_operation_record`。
  - 兄弟模块非本接口范围：竞彩球队匹配 `POST /data-backend/relations/sporttery/team`（PBL-633，单选且双向唯一约束，不适用）；传统赛事匹配 `POST /data-backend/dimension/relations/competition`（写 `r_basic_data` 并回写 `m_competition` 供应商状态，仅作查重分支设计对照）。

### 2.2 证据来源表

> 下表严格区分业务需求真值、接口/数据库契约、历史对照与静态实现观察；Java 源码仅用于核验当前实现现状与识别差异，不作为业务需求依据。

| 来源类型 | 来源文件与具体定位 | 本次用途与版本/状态 |
|---|---|---|
| 当前模块需求 | [父模块需求包](../../preanalysis/00-module-requirement-pack.md)（L61～L75）；[匹配赛事原文](../../MOD-11-03-02-匹配赛事/00-module-requirement-pack.md)（L33～L47，对应第 13 轮 PRD L5594～L5608）；[RSU-013～RSU-018、RSU-023、RSU-024](../../preanalysis/02-sentence-test-point-map.md)（L128～L138、L143～L144） | 确定确认后校验（“{赛事简称}已匹配”）、写入留页刷新、3s 防抖归属、权限 `#149` 与操作日志要求 |
| 当前 PRD 全文与 PBL | [第 13 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L61～L63 3s 防抖、L5594～L5608、L5888～L5896 & L5970 操作日志、L6285～L6287 权限）；[适用共享条款](../../preanalysis/evidence/第13轮PRD-适用共享条款.md)；[第 13 轮 PBL](../../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv)（`PBL-632`/`PBL-639`） | 确定操作日志模块/类型/结果记录口径与权限边界；第 15 轮 PRD 同名章节无可见行为变更 |
| 模块与跨模块已确认结论 | [模块 Context Pack](../../preanalysis/01-context-pack.md)（L105～L106、L118）；[模块问题清单](../../preanalysis/03-clarification-questions.md)（`Q-001`/`Q-002`/`Q-007`/`Q-008`/`Q-011` answered、`Q-004`/`Q-009` out-of-scope、`Q-003` pending）；[MOD-13 操作日志分析](../../../../MOD-13-操作日志/01-迭代深度分析报告.md)（L59、L68～L82）；[MOD-15 系统权限分析](../../../../MOD-15-系统权限/01-迭代深度分析报告.md)（L163～L166、L224） | 锁定来源物理删除拒绝（`Q-001`）、`m_competition` 无软删（`Q-002`）、`r_sporttery_basic_data` 实库无联合唯一键（`Q-007`）、3s 防抖属 UI 确认提交层（`Q-011`）、`toto_operation_record` 字段口径与 `#149` 实库状态 |
| 既有旧通用设计与历史对照 | [传统赛事匹配与防抖参考](../../preanalysis/evidence/既有赛事匹配与按钮防抖参考.md)（L5～L14）；[第 12 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-12轮冲刺.md)；既有已测 `@Audited` 通用实体与异常转码参照（[BaseAuditEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/auth/BaseAuditEntity.java) L34、[RBasicDataEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/RBasicDataEntity.java) L17、[RTeamDataEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/RTeamDataEntity.java) L17、[SportteryMatchRemarkEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/SportteryMatchRemarkEntity.java) L21、[SportteryTeamService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/sporttery/SportteryTeamService.java) L300） | 对照传统匹配区分入参重复与已有关系重复、单项/多项验证思路（不继承传统数据源标签、`m_competition` 回写或清理谓词）；印证全平台既有关系/核心实体一致开启 `@Audited` 审计与 `DataIntegrityViolationException` 转为 `code=2` 业务冲突的旧通用设计（模块无 `reference-analysis/` 目录） |
| 接口契约（OpenAPI & 设计 & 错误码） | [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`#/paths/~1relations~1sporttery~1competition/post`、`SportteryCompetitionMatchRequest`、`SportteryCompetitionMatchResponse`、`RelationItem`、`CommonResultSportteryCompetitionMatchResponse`）；[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`#/paths/~1data-backend~1relations~1sporttery~1competition/post`）；[竞彩管理详细设计](../../../../../global/source-materials/api-docs/竞彩管理详细设计文档.md)（§4、§5.1、§6.1、§6.2）；[Vegas2.0 错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)（L25～L36、L113、L116） | 确定请求体与响应体结构、`READ_COMMITTED` 事务、固定 `source_type=4`、冲突顺序与通用错误码（含 `400 Bad Request` 及并发唯一键冲突转为“已匹配”业务错误） |
| 数据库设计、DDL 与实库核验 | [第 13 轮数据库设计与权限变更](../../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md)（L988～L1000、L1069～L1084、L1146 `#149`）；[DDL 快照 2026-10-26](../../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql)（`r_sporttery_basic_data` L3074、`audit_r_sporttery_basic_data` L441、`toto_operation_record` L3974、`m_competition` L551、`sporttery_football_league` L4949、`sporttery_basketball_league` L3460）；[实库结构探查工具](../../../../../tools/db_schema/db_inspect.py)（2026-12-02 核验 `test2_newgoal`）；[追溯矩阵](../../../../../global/source-materials/analysis-docs/竞猜赛事运营系统-表模块接口追溯矩阵.md)（L167） | 实库确认 `audit_r_sporttery_basic_data`（含 `rev`/`revtype`）已建表、`r_sporttery_basic_data` 含 `version` 默认 0 但仅有主键 `relation_id` 无物理联合唯一键（`Q-007`）、来源联赛表已补齐 `select_sort_order` 与 `toto_operation_record` 结构，识别追溯矩阵笔误 |
| 实现观察（仅现状核验，`babc2a910`） | [SportteryCompetitionController](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/sporttery/SportteryCompetitionController.java)（L138～L142）；[SportteryCompetitionService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/sporttery/SportteryCompetitionService.java)（L286～L342、L391～L432、L452～L475、L542～L546）；[SportteryCompetitionMatchRequest](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/sporttery/SportteryCompetitionMatchRequest.java)；[SportteryCompetitionMatchResponse](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/sporttery/SportteryCompetitionMatchResponse.java)；[RSportteryBasicDataEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/RSportteryBasicDataEntity.java)；[BaseAuditEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/auth/BaseAuditEntity.java)；[AuditorAwareService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/audit/AuditorAwareService.java)；[RSportteryBasicDataRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/RSportteryBasicDataRepository.java)（L23～L24）；[SportteryFootballLeagueRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SportteryFootballLeagueRepository.java)（L18～L20）；[SportteryBasketballLeagueRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SportteryBasketballLeagueRepository.java)（L18～L20）；[ProxyController](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java)（L65、L289、L296、L341～L344、L406～L451）；[TrimRequestWrapper](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/filter/TrimRequestWrapper.java)（L92～L133）；[OperationTypeEnum](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/OperationTypeEnum.java)（L97）；[OperationModuleEnum](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/OperationModuleEnum.java)（L19）；[OperationLogAspect](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/aop/OperationLogAspect.java)（L86～L179、L221～L238）；[OperationRecordTypeService](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/service/OperationRecordTypeService.java)（L58～L80）；[AuditService](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/service/AuditService.java)（L56～L63）；[DataBackendApiService](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/DataBackendApiService.java)（L249～L255）；[OperationRecordController](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/auth/OperationRecordController.java)（L42～L45）；[OperationRecordsService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/audit/OperationRecordsService.java)（L53、L74～L120、L181、L194～L235）；[AbstractOperationRecord](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/audit/AbstractOperationRecord.java)（L15）；[TotoOperationRecordEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/auth/TotoOperationRecordEntity.java)（L12～L111）；[CommonConfigBeans](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/config/CommonConfigBeans.java)（L134～L158、L213～L275） | 核实无 `@Valid` 手动校验顺序、来源悲观锁、冲突回退与事务回滚、`@AuditOverride(isAudited=false)` 禁用 Envers、`OperationTypeEnum.JCXXGL_JCSSGL_MATCH` 埋点、BFF 切面空体 NPE、后端日志落库全列语义与异常封装 |

### 2.3 复用与接口专属辅助产物

- **复用模块级 Context Card**：[FC-002 批量匹配和权限日志](../../preanalysis/context-cards/FC-002-批量匹配和权限日志.md) 已覆盖写入前校验、防抖归属、传统匹配对照与权限日志上下文，不新建 `AFC`。
- **复用模块级 Data Closure**：[DC-005 批量写入及审计边界](../../preanalysis/data-closures/DC-005-批量写入及审计边界.md)（状态 `test-point-ready`）已覆盖来源行锁、`r_sporttery_basic_data` 写入与 `m_competition` 校验主路径。
- **新增接口专属 Data Closure**：[ADC-001 批量匹配操作日志写入路径](./data-closures/ADC-001-批量匹配操作日志写入路径.md)（登记于 [API Data Closures 索引](./data-closures/README.md)），用于补齐 `DC-005` 中仅提及“另见 PBL-639 日志入口”而未展开的 BFF `@OperationLog` → `toto_operation_record` 物理字段断言契约、`r_sporttery_basic_data` 审计账号回退及严格非修改表清单。
- **接口问题清单**：[API-005 问题确认清单](./clarification-questions.md)（当前无接口专属待确认问题）。

---

## 3. 请求与接口契约

### 3.1 外部 BFF 路由与内部 Operation 差异

| 维度 | 管理端外部入口（`data-bff`） | 内部服务入口（`data-backend`） |
|---|---|---|
| HTTP 方法与路径 | `POST /data-backend/relations/sporttery/competition` | `POST /relations/sporttery/competition` |
| 网关认证与权限 | 校验管理端登录 Session（`code=1002`）与权限 `#149`（`jcxxgl:jcssgl:match`，`code=1005`）；通过后注入 `x-login-user` | 无网关鉴权；`AuditorAwareService` 读 `x-login-user` 填充 `create_account`/`update_account`，直连无头时回退 `systemUser` |
| JSON 过滤与解析 | 预期对非法/畸形 JSON 统一返回 `code=400`；`TrimRequestWrapper`（L93～L133）在 `Content-Type` 精确等于 `application/json` 且请求体非空时，对 `JsonObject` 字符串属性执行 ASCII `trim()`（不裁剪 `JsonArray` 内字符串元素）。⚠ **现行代码存在偏差**：精确 `application/json` 下畸形 JSON 会在过滤层直抛 `JsonSyntaxException` 返 HTTP 500 且跳过日志，纯空白体被 Gson 转为 `"null"` 走 `code=2`，均不得作为正常预期，详见 §7.1.1 | Spring Jackson 反序列化；未开启 `FAIL_ON_UNKNOWN_PROPERTIES`，额外未知字段（如客户端私传 `sourceType`、`createAccount`、`version`）会被静默忽略；非空体配非 JSON `Content-Type`（如 `text/plain`）触发 `HttpMediaTypeNotSupportedException`（HTTP 415） |
| 框架 4xx/5xx 封装 | `CommonConfigBeans` 拦截下游非 2xx（含 400/415/500）抛 `APIClientInvokeException`，`ProxyController` 统一转为 **HTTP 200**、`{code: 400/415/500, message: "...\non \"data-bff\" invoke ...", data: null}` | 直接返回 HTTP 400/415/500、`{code: 400/415/500, message, data: null}` |
| 操作日志 | `ProxyController.mirrorRestPost` 标注 `@OperationLog`：按 PBL-639 需求与 `MOD-13` 已确认口径，通过 `#149` 鉴权进入代理的所有写请求（含成功、`code=2` 业务失败（含 0 字节空请求体）与 `400`/`415` 框架失败）均预期经后端 `OperationRecordsService` 写 1 条 `toto_operation_record`（含 `rdc_id`/`rdc_name`，`operation_key1/2/3` 为 `NULL`）；网关鉴权拦截（`1002`/`1005`）未进入代理，不写日志。⚠ **现行代码存在偏差**：0 字节空请求体触发 `OperationLogAspect.isFilterObject(null)` L222 抛 NPE 不写日志，详见 §7.1.1 | 不写 `toto_operation_record` |

### 3.2 请求体字段契约

请求体为 `application/json` 对象 `SportteryCompetitionMatchRequest`（Controller 标注 `@RequestBody(required = false)` 且无 `@Valid`，缺失请求体或传 JSON `null` 交由 Service 返回 `code=2`“请求体不能为空”）。

| 字段名 | OpenAPI 类型 | 必填 / null / 默认值 | 业务含义与边界约束 |
|---|---|---|---|
| `sportId` | `integer(int32)` | **必填**，不可为 `null`，无默认值 | 运动项目 ID，仅允许 `1`（足球）、`2`（篮球）；其他整数（含公共枚举 `LeagueSport` 其他项目）报 `code=2`；非整数/溢出触发框架反序列化 `400` |
| `sportteryLeagueId` | `integer(int64)` | **必填**，不可为 `null`，无默认值 | 竞彩来源赛事 ID，须为正数（`> 0`）且存在于对应运动来源联赛表；`<= 0` 或不存在（含物理删除 `Q-001`）报 `code=2` |
| `manualCompetitionIds` | `array<integer(int32)>` | **必填**，不可为 `null` 或空数组 `[]`，无默认值 | 本次待新增关联的标准化赛事 ID 列表：元素不可含 `null`、须全部 `> 0`、不可有重复 ID、全部须存在于 `m_competition` 且 `sport_id == sportId`、且均未与当前竞彩来源赛事关联。无代码硬编码最大批量上限（受数据库与请求体上限约束） |

- **客户端不可控字段**：服务端固定写入 `source_type = 4`（`RelationDataSourceType.SPORTTERY`），`create_account`/`update_account` 由服务端会话上下文注入；客户端即使在 JSON 中伪造 `sourceType`、`createAccount`、`updateAccount`、`version` 等多余键，也会被 Jackson 静默忽略。

### 3.3 校验顺序与错误响应矩阵

`SportteryCompetitionService.matchCompetitions`（L289～L321）在 `@Transactional(isolation = Isolation.READ_COMMITTED)` 内按以下**固定顺序**执行校验，任一环节失败即显式标记事务 `setRollbackOnly()` 并返回 `code=2`：

1. **框架媒体类型与反序列化层**：
   - 非空体配非 JSON `Content-Type`（如 `text/plain`）触发 `HttpMediaTypeNotSupportedException`（后端 HTTP `415` → BFF 转为 HTTP `200` `code=415`，记 1 条失败日志）。
   - 畸形 JSON、纯空白体或字段类型不匹配（如 `sportId: "abc"`、`manualCompetitionIds: "1"`、`manualCompetitionIds: [1.5]` 或整型溢出）按 PRD L54、`Vegas2.0接口错误码.md` L34 与既有 BFF 代理契约预期触发框架绑定/反序列化错误（后端 HTTP `400` → BFF 转为 HTTP `200` `code=400`，并记 1 条失败日志；⚠ 现行 BFF `TrimRequestWrapper` 在精确 `Content-Type: application/json` 下的 HTTP 500/改写 `"null"` 偏差见 §7.1.1）。
2. **纯内存入参校验（不查库、不加锁）**：
   1. `request == null` → `"请求体不能为空"`
   2. `sportId == null` → `"sportId 不能为空"`；`sportId` 非 `1`/`2` → `"sportId 仅支持 1（足球）或 2（篮球）"`
   3. `sportteryLeagueId == null || <= 0` → `"sportteryLeagueId 必须为正数"`
   4. `manualCompetitionIds == null || isEmpty()` → `"manualCompetitionIds 不能为空"`
   5. `manualCompetitionIds` 含 `null` 元素 → `"manualCompetitionIds 不能包含 null"`
   6. `manualCompetitionIds` 含 `<= 0` 元素 → `"manualCompetitionIds 必须为正数"`
   7. `manualCompetitionIds` 含重复 ID → `"manualCompetitionIds 不能包含重复 ID"`
3. **来源加锁与数据库校验**：
   1. `lockSourceLeague(sportId, sportteryLeagueId)`（`FOR UPDATE` 锁来源联赛行）→ 不存在报 `"竞彩赛事不存在"`
   2. `competitionRepository.findAllById(manualCompetitionIds)` → 命中数不等于入参数量报 `"包含不存在的标准化赛事"`
   3. 按**请求顺序**遍历 `manualCompetitionIds` 校验 `target.sportId == request.sportId` → 首个不匹配报 `"标准化赛事 {competitionId} 的运动项目不匹配"`
   4. 查当前来源已有关系 `findBySourceTypeAndSportIdAndSportteryLeagueIdAndManualCompetitionIdIn(4, sportId, sportteryLeagueId, manualCompetitionIds)`，按**请求顺序**遍历 `manualCompetitionIds` → 首个冲突报 `"{conflictName}已匹配"`（`shortNameZh` 非空白取简称，否则回退 `competitionId` 字符串）

| 类别 | 触发条件 | HTTP 状态（BFF / 直连） | 业务 `code` | `message`（预期基线口径） | `data` | 依据性质 |
|---|---|---|---|---|---|---|
| 网关认证/权限 | 未登录/失效；或缺少 `#149`（`jcxxgl:jcssgl:match`）权限 | 200 / 不适用 | `1002` / `1005` | `检测到长时间未进行操作，登录失效，请重新登录` / `无访问权限` | `null` | 错误码文档 + BFF 实码（归属统一鉴权专项） |
| 框架反序列化错误 | 畸形 JSON、纯空白体、JSON 字段类型不匹配、非数组或整型溢出 | 200（BFF 转换）/ 400 | `400` | Jackson 反序列化错误（经 BFF 附调用链后缀）（⚠ 精确 `application/json` 下现行 BFF 过滤层误抛 HTTP 500 或将纯空白改写为 `"null"`，属已知实现偏差，详见 §7.1.1） | `null` | PRD L54 + 错误码文档 L34 + BFF 代理契约 |
| 框架媒体类型错误 | 非空请求体携带不支持的 `Content-Type`（如 `text/plain`） | 200（BFF 转换）/ 415 | `415` | `HttpMediaTypeNotSupportedException` 消息（经 BFF 附调用链后缀） | `null` | Spring MVC + `CommonConfigBeans`/`ProxyController` 实码 |
| 业务校验 | 请求体为空（0 字节）或 JSON `null` | 200 / 200 | `2` | `请求体不能为空`（按操作日志需求预期记 1 条失败日志；⚠ 现行 0 字节空体因 BFF 切面 NPE 零落日志属已知实现偏差，详见 §7.1.1） | `null` | OpenAPI `code=2` + PRD L5888～L5896 & MOD-13 |
| 业务校验 | `sportId` 为 `null` | 200 / 200 | `2` | `sportId 不能为空` | `null` | OpenAPI + Service 实码 |
| 业务校验 | `sportId` 非 `1`/`2` | 200 / 200 | `2` | `sportId 仅支持 1（足球）或 2（篮球）` | `null` | OpenAPI + Service 实码 |
| 业务校验 | `sportteryLeagueId` 为 `null` 或 `<= 0` | 200 / 200 | `2` | `sportteryLeagueId 必须为正数` | `null` | OpenAPI + Service 实码 |
| 业务校验 | `manualCompetitionIds` 为 `null` 或 `[]` | 200 / 200 | `2` | `manualCompetitionIds 不能为空` | `null` | OpenAPI + Service 实码 |
| 业务校验 | `manualCompetitionIds` 含 `null` 元素 | 200 / 200 | `2` | `manualCompetitionIds 不能包含 null` | `null` | OpenAPI + Service 实码 |
| 业务校验 | `manualCompetitionIds` 含 `<= 0` 元素 | 200 / 200 | `2` | `manualCompetitionIds 必须为正数` | `null` | OpenAPI + Service 实码 |
| 业务校验 | `manualCompetitionIds` 含重复 ID | 200 / 200 | `2` | `manualCompetitionIds 不能包含重复 ID` | `null` | OpenAPI + Service 实码 |
| 业务校验 | 指定运动来源联赛不存在（含物理删除） | 200 / 200 | `2` | `竞彩赛事不存在` | `null` | `Q-001` + Service 实码 |
| 业务校验 | 任一目标 `manualCompetitionId` 在 `m_competition` 不存在 | 200 / 200 | `2` | `包含不存在的标准化赛事` | `null` | OpenAPI + Service 实码 |
| 业务校验 | 任一目标 `m_competition.sport_id != sportId`（按请求顺序首项） | 200 / 200 | `2` | `标准化赛事 {competitionId} 的运动项目不匹配` | `null` | OpenAPI + Service 实码 |
| 业务校验 | 任一目标已与**当前**竞彩来源赛事匹配（按请求顺序首项，含并发唯一键冲突） | 200 / 200 | `2` | `{赛事简称或competitionId}已匹配` | `null` | PRD L5604 + 详细设计 §6.2 + OpenAPI |
| 服务异常 | 未预期的底层系统/数据库故障（如 DB 连接中断、行锁等待超时） | 200 / 200 | `31` | `服务异常\n<异常信息>`（⚠ 若触发并发唯一键冲突应返 `code=2`，现行代码未捕获 `DataIntegrityViolationException` 风险见 §7.1.1） | `null` | OpenAPI `code=31` + 错误码文档 L30 |
| 服务调用失败 | BFF 转发至 `data-backend` 发生 I/O 故障 | 200 / 不适用 | `32` | `服务调用失败\n...` | `null` | 错误码文档 + BFF 实码 |

---

## 4. 业务规则与数据处理流程

### 4.1 端到端处理流程图

```mermaid
flowchart TD
    A["客户端 POST /data-backend/relations/sporttery/competition"] --> B["BFF 统一鉴权 (#149)"]
    B --> C["ProxyController (@OperationLog) 转发 POST /relations/sporttery/competition (+ x-login-user)"]
    C --> D{"媒体类型与 JSON 反序列化通过?"}
    D -- "否" --> E1["后端 HTTP 400/415 → BFF 转为 HTTP 200 code=400/415"]
    D -- "是" --> F["开启 READ_COMMITTED 事务"]
    F --> G{"入参非空 / sportId / leagueId / manualCompetitionIds 完整无重正数?"}
    G -- "否" --> E2["标记回滚, 返回 code=2, data=null"]
    G -- "是" --> H["SELECT ... FROM 足球或篮球来源联赛表 WHERE league_id=? FOR UPDATE"]
    H --> I{"来源联赛存在?"}
    I -- "否" --> E2
    I -- "是" --> J["批量查 m_competition: 全部存在且 sport_id == request.sportId?"]
    J -- "否" --> E2
    J -- "是" --> K["查 r_sporttery_basic_data (source_type=4, sport_id, sporttery_league_id, IN ids)"]
    K --> L{"按请求顺序存在已匹配目标?"}
    L -- "是" --> E3["标记回滚, 返回 code=2 (简称或ID + 已匹配), data=null"]
    L -- "否" --> M["批量写入 r_sporttery_basic_data (source_type=4) 并预期同步写入 audit_r_sporttery_basic_data"]
    M --> N["按请求 ID 顺序返回 code=0, data(mappedCount/relations)"]
    E1 --> O["BFF OperationLogAspect 写 toto_operation_record (预期记录失败日志)"]
    E2 --> O
    E3 --> O
    N --> P["BFF OperationLogAspect 写 toto_operation_record (result=成功)"]
```

### 4.2 事务、并发锁、查重与审计规则

1. **行锁串行化与事务隔离**：
   - `matchCompetitions` 使用 `@Transactional(isolation = Isolation.READ_COMMITTED)`。
   - 通过 `findByLeagueIdForUpdate(leagueId)`（`@Lock(LockModeType.PESSIMISTIC_WRITE)`）锁定目标运动来源联赛单行，使针对同一 `(sportId, sportteryLeagueId)` 的并发写请求依次执行：先提交事务写入关系并释放锁，后获取锁的事务在 `READ_COMMITTED` 下读取到已提交关系并触发 `"{赛事简称}已匹配"` 拒绝。
   - 不同 `sportteryLeagueId` 或不同 `sportId`（足球/篮球不同表）之间不互相阻塞。
2. **多对多关系模型与查重边界**：
   - 关系业务四元组为 `(source_type=4, sport_id, sporttery_league_id, manual_competition_id)`：
     - 同一竞彩来源赛事可分批或单批关联**多个**不同的同运动标准化赛事；
     - 同一标准化赛事可被**多个**不同的同运动竞彩来源赛事关联（不会互相阻塞，严格区别于竞彩球队 PBL-633 的单选/占用规则）；
     - `r_sporttery_basic_data` 中其他 `source_type`（非 4）或另一 `sport_id` 下的同号 `sporttery_league_id` 均不触发冲突。
   - **冲突报告顺序**：若单批传入 `[A, B, C]`，其中 `B`、`C` 均已与当前来源匹配而 `A` 未匹配，服务按请求顺序首先命中 `B` 并返回 `"{B.shortNameZh}已匹配"`，整批回滚，`A` 也不会被写入。
3. **落库字段与审计分层**：
   - `r_sporttery_basic_data` 写入字段：自增 `relation_id`、`source_type=4`、`sport_id`、`sporttery_league_id`、`manual_competition_id`、`create_account`、`update_account`、`create_time`、`update_time`；物理表 `version` 列保留 DB 默认 `0`。
   - **Envers 审计预期（既有已测旧通用设计）**：按全平台既有已测关系与核心实体 `@Audited` 通用设计（`BaseAuditEntity`、`RBasicDataEntity`、`RTeamDataEntity` 及同批 `SportteryMatchRemarkEntity` 等）、第 13 轮数据库设计与 `2026-12-02` 实库已建 `audit_r_sporttery_basic_data` 表（含 `rev`/`revtype`），新增关系提交时预期同步向 `audit_r_sporttery_basic_data`（及 `revinfo`）写入新增修订记录（`revtype=0`）。⚠ **现行实体偏差**：`RSportteryBasicDataEntity`（L25）私自标注 `@AuditOverride(forClass = BaseAuditEntity.class, isAudited = false)` 禁用 Envers，属已知实现偏差（不得作为预期），详见 §7.1.1。
   - **BFF 操作日志（`toto_operation_record`）**：`OperationTypeEnum.JCXXGL_JCSSGL_MATCH` 已登记（`/data-backend/relations/sporttery/competition` + `POST`），经 BFF `OperationLogAspect` → `AuditService.saveOperationRecord` → 后端 `OperationRecordsService.saveOperationRecord` 落库。按 PBL-639（PRD L5888～L5896 & L5970）与既有已测 `MOD-13` 操作日志设计，每次通过 `#149` 鉴权进入代理的请求（含成功、`code=2` 业务失败（含 0 字节空请求体）及 `400`/`415` 框架失败）均预期按批产生 **1 条**操作记录（不按 `manualCompetitionIds` 长度拆分）：`operation_module="基础信息管理"`、`operation_type="竞彩赛事匹配"`、`operation_code="jcxxgl:jcssgl:match"`，后端补全 `account`/`account_user`/`rdc_id`/`rdc_name`/`operation_role_id`/`operation_role_name`；`code=0` 记 `result="成功"`（`error_detail=NULL`），非 `0` 记 `result="失败"` 且 `error_detail=message`（超 2000 字符截断）；因未在 `AbstractOperationRecord` 注册业务解析器，**`operation_key1`/`operation_key2`/`operation_key3` 实码恒为 `NULL`**（实现观察）。`AuditService.saveOperationRecord` 捕获日志持久化异常不反影响业务返回。⚠ **现行切面缺陷**：0 字节空请求体（`body == null`）会触发 `OperationLogAspect.isFilterObject(null)` L222 抛 NPE 导致不写日志，属已知实现偏差（不得作为预期），详见 §7.1.1。详细字段契约见 [ADC-001](./data-closures/ADC-001-批量匹配操作日志写入路径.md)。
4. **字典表 `toto_dict` 核对**：
   - 本接口无枚举中文文案返回字段；`sportId` 对应 `toto_dict` `dict_key='league_sport_id'`（限定子集 `1/2`）；`source_type=4` 与 `result`（成功/失败）在本地文档未见专用 `toto_dict` `dict_key`。

---

## 5. 响应字段与结果分支

### 5.1 响应结构（`CommonResult<SportteryCompetitionMatchResponse>`）

| 层级与字段 | OpenAPI 类型 | 业务含义与来源映射 | nullable / 条件语义 |
|---|---|---|---|
| `code` | `integer(int32)` | `0` 成功；`2` 参数/业务校验失败；`400`/`415` 框架反序列化或媒体类型错误；`31`/`32`/`500` 未预期服务异常；`1002`/`1005` 网关拦截 | 非空 |
| `message` | `string` | 成功固定 `"OK"`；失败为具体业务校验文案或系统错误信息 | 非空 |
| `data` | `SportteryCompetitionMatchResponse` | 本次批量新增结果对象 | 成功时必为非空对象；失败时为 `null` |
| `data.mappedCount` | `integer(int32)` | 本次新增关系条数，恒等于 `request.manualCompetitionIds.size()` 且等于 `data.relations.size()` | 成功时非空正整数（`>= 1`） |
| `data.relations` | `array<RelationItem>` | 本次新增关系明细数组，**严格保持与请求 `manualCompetitionIds` 一致的顺序** | 成功时非空数组（长度 `>= 1`） |
| `data.relations[].relationId` | `integer(int64)` | 新插入 `r_sporttery_basic_data.relation_id` 数据库自增主键 | 非空正整数 |
| `data.relations[].manualCompetitionId` | `integer(int32)` | 对应本次提交的标准化赛事 ID | 非空正整数 |

> **显式不含字段**：响应明细不包含 `version`、`sourceType`、`sportId`、`sportteryLeagueId` 或审计时间字段。

### 5.2 结果分支

1. **成功分支（单条或批量）**：HTTP 200，`code=0`，`message="OK"`，`data={"mappedCount": N, "relations": [{"relationId": ..., "manualCompetitionId": ...}, ...]}`；`r_sporttery_basic_data` 新增恰好 `N` 条 `source_type=4` 记录；按旧通用设计预期同步写入 `N` 条 `audit_r_sporttery_basic_data`（`revtype=0`）修订；经 BFF 调用时 `toto_operation_record` 新增 1 条 `result="成功"` 记录（⚠ 现行实体禁用 Envers 偏差见 §7.1.1）。
2. **业务校验失败分支（入参非法 / 空体 / 来源或目标不存在 / 跨运动 / 已与当前来源匹配）**：HTTP 200，`code=2`，`message="<见第3.3节具体文案>"`，`data=null`；`r_sporttery_basic_data` 零写入（整批回滚，原有关系不变）；经 BFF 调用且通过 `#149` 鉴权时，`toto_operation_record` 预期新增 1 条 `result="失败"` 记录（⚠ 0 字节空请求体触发现行切面 NPE 零落日志，属已知缺陷见 §7.1.1）。
3. **框架反序列化/媒体类型错误 / 未预期服务异常分支**：见第 3.3 节错误响应矩阵；无关系写入；经 BFF 进入代理的 `400`/`415`/`31`/`32` 预期记 1 条失败日志（⚠ 精确 `application/json` 畸形 JSON 在现行 BFF 过滤层直抛 500 不写日志，属已知偏差见 §7.1.1）。
4. **无成功空集合分支**：`manualCompetitionIds` 为空数组时被业务校验拒绝（`code=2`），不存在 `mappedCount=0` 的成功返回。

---

## 6. 职责边界与副作用

### 6.1 职责划分

| 归属层 | 职责范围 | 是否属本接口单接口测试重点 |
|---|---|---|
| 本接口（后端 + BFF 代理契约） | JSON 反序列化、全套入参校验与入参去重、来源行锁与存在性校验、目标存在与同运动校验、当前来源查重与首冲突报错、整批原子写入/回滚、按输入序返回明细、非目标表不变性与 BFF 操作日志记录 | **是** |
| 统一网关鉴权 / 权限层 | 登录态拦截（`code=1002`）与 `#149 jcxxgl:jcssgl:match` 菜单/URL 权限拦截（`code=1005`，与 `#148` 读权限隔离） | **否**（归属统一鉴权与 `MOD-15` 权限专项测试，不作为单接口业务规则展开） |
| 前端 UI / 交互层 | 多选复选框与已匹配项锁定不可取消勾选（`RSU-013`）、未勾选新项时【匹配】按钮不可点（`RSU-013`）、勾选计数（`Q-003`）、点击【匹配】弹出确认框“是否确认与以下赛事进行匹配：{赛事简称}、{赛事简称}？”与取消不发请求（`RSU-014`）、**确认提交按钮 3s 防抖**（`RSU-018`/`Q-011`，3 秒内连点仅发一次 POST）、成功后刷新候选并停留同页（`RSU-016`）、点击【返回】回原列表不修改关系（`RSU-017`）、页面 2 秒性能指标（`Q-009`） | **否**（归属前端功能/性能测试；不得用接口二次请求报“已匹配”替代前端 3s 防抖验收） |
| 相邻接口 | 列表查询（`API-001`）、候选查询（`API-002`）、双侧预览（`API-003`/`API-004`）、操作日志查询（`GET /operation/record`） | 仅用于写后交叉验证状态刷新、非修改隔离与日志落库 |

### 6.2 读写副作用矩阵与重复调用语义

| 物理表 | 副作用类型 | 说明 |
|---|---|---|
| `r_sporttery_basic_data` | **写（仅 INSERT）** | 成功时新增 `N` 条 `source_type=4` 关系；任一校验失败整批回滚零写入 |
| `toto_operation_record` | **写（BFF AOP → 后端 INSERT）** | 经 BFF 且通过 `#149` 鉴权进入代理时，每次请求（含成功、`code=2` 业务失败（含空请求体）与 `400`/`415` 框架失败）均预期记录 1 条（`基础信息管理` / `竞彩赛事匹配` / `jcxxgl:jcssgl:match`，`operation_key1/2/3=NULL`）；仅鉴权拦截（`1002`/`1005`）未进代理不写日志（⚠ 现行代码 0 字节空体切面 NPE 漏写日志、精确 `application/json` 畸形 JSON 过滤层 500 属已知偏差，见 §7.1.1） |
| `sporttery_football_league` / `sporttery_basketball_league` | **仅加行锁（无写）** | 事务内 `SELECT ... FOR UPDATE`，不修改任何列（尤其 `update_time` 必须不变） |
| `audit_r_sporttery_basic_data` / `revinfo` | **写（预期 Envers 自动审计，revtype=0）** | 按既有已测全平台关系实体 `@Audited` 旧通用设计、第 13 轮数据库设计与实库已建表，新增关系预期同步写入 `revtype=0` 审计修订（⚠ 现行实体 `isAudited=false` 禁用审计属已知实现偏差，见 §7.1.1） |
| `m_competition`、`r_basic_data`、`s_match`、`sporttery_*_match` | **无副作用** | 不回写 `m_competition` 匹配状态列，不写传统关系表，不建立比赛级映射 |

- **重复调用语义**：**非幂等**。首次提交 `[C1, C2]` 成功后，再次提交相同 `[C1, C2]` 或包含任一已匹配项的 `[C3, C1]` 均会触发当前来源查重失败（`code=2`，`"{简称}已匹配"`），不产生重复关系行。

---

## 7. 来源差异、假设与待确认问题

### 7.1.1 已知实现偏差与潜在缺陷（不得作为预期）

> 遇冲突一律以**当前需求与既有已测旧通用设计**为准，不得用本次新开发代码、新局部设计或缺失数据库约束洗白需求/旧通用设计；测试方案与自动化脚本须按第 2 列断言以暴露以下问题：

| 场景/维度 | 需求/旧通用设计预期（测试断言准绳） | 现行代码现状（`babc2a910` / 实库） | 偏差性质与处置 |
|---|---|---|---|
| **0 字节空请求体操作日志** | PBL-639（PRD L5888～L5896 & L5970）与 `MOD-13` 已确认口径要求通过鉴权进入 BFF 代理的非查询写请求无论成功或业务失败均须写 1 条 `toto_operation_record`（含空体返 `code=2` `"请求体不能为空"` 记 `result="失败"`） | `OperationLogAspect.setRequestValue`（L174）未判空直接传 `joinPoint.getArgs()[0]` 至 `isFilterObject(o)`（L222 `o.getClass()`），**0 字节空体抛 `NullPointerException` 被切面吞掉，导致 `toto_operation_record` 零写入**（而 JSON `null` `body="null"` 会写日志） | **确定代码 Bug**：自动化与测试方案须断言 0 字节空请求体亦记 1 条失败日志，实测零写入时提报缺陷 |
| **Envers 审计表 `audit_r_sporttery_basic_data` 与 `version`** | 全平台既有已测关系与核心实体（`BaseAuditEntity`、`RBasicDataEntity`、`RTeamDataEntity`、`SportteryMatchRemarkEntity` 等）统一开启 `@Audited`；第 13 轮 DB 设计、`project-context.md` §3.2、追溯矩阵与 `2026-12-02` 实库均已建 `audit_r_sporttery_basic_data` 与 `version` 列 → 预期写入同步生成 `revtype=0` 审计修订 | 新开发实体 `RSportteryBasicDataEntity`（L25）私自写 `@AuditOverride(forClass = BaseAuditEntity.class, isAudited = false)` 禁用 Envers 且未映射 `version`（OpenAPI 亦被同步写成“不包含版本字段”） | **实现与旧通用设计/DB 设计严重偏差**：不得将 `isAudited=false` 当正常预期；须按既有 `@Audited` 机制断言新增 `audit_r_sporttery_basic_data` 修订（`revtype=0`），实测零增量提报缺陷 |
| **物理联合唯一键与并发冲突错误码** | PRD L5604 与详细设计 §6.2 要求唯一键/并发冲突返回 `code=2`（`"{赛事简称}已匹配"`）并回滚事务（对标已测同批实现 `SportteryTeamService` L300 捕获 `DataIntegrityViolationException` 转 `code=2`） | ① `2026-12-02` 实库核验 `r_sporttery_basic_data` 仅有主键 `relation_id`，缺失 `(source_type, sport_id, sporttery_league_id, manual_competition_id)` 物理联合唯一索引（`Q-007`）；② 源码 `matchCompetitions` 未捕获 `DataIntegrityViolationException`，一旦运行库补全唯一索引或跨写入口并发冲突会落入 `catch (Exception)` 误报 **`code=31`** | **库约束缺失 + 异常处理偏差**：并发重复提交须按 `code=2`（`"{简称}已匹配"`）断言；实库缺唯一索引或并发返 `code=31` 均应作为缺陷/漏建索引提报 |
| **精确 `application/json` 畸形 JSON 与纯空白体** | PRD L54、`Vegas2.0接口错误码.md` L34 与既有已测 BFF 代理契约预期畸形 JSON / 纯空白体经 BFF 返回 HTTP 200 **`code=400`**，且进入代理失败亦留痕 | BFF `TrimRequestWrapper`（L93～L104）仅在精确 `Content-Type: application/json`（不含 `;charset=UTF-8`）时用 Gson 预解析：① 畸形 JSON 直抛未捕获 `JsonSyntaxException` 由 BFF `/error` 返 **HTTP 500**（`code=500`）且跳过 `@OperationLog`；② 纯空白体被 `JsonParser.parseString` 转为 `"null"` 走 `code=2` `"请求体不能为空"`（带 `;charset=UTF-8` 才走后端 `code=400`） | **BFF 过滤层实现偏差**：非合法 JSON 输入须统一按 `code=400` + 记录失败日志预期断言；精确 `application/json` 实测抛 HTTP 500 或纯空白转 `code=2` 应提报 BFF 过滤层缺陷 |

### 7.1.2 来源补充、实现观察与环境前提

| 维度 | 事实/依据 | 差异或风险说明 | 对测试的影响 |
|---|---|---|---|
| **追溯矩阵 `relation_status` 笔误** | `r_sporttery_basic_data` 实库与 Entity 均无 `relation_status` 列 | 追溯矩阵 L167/L213 误写 `relation_status 0/1` | 以实库表结构与第 13 轮 DB 设计为准，不存在 `relation_status` 字段 |
| **简称缺失时的冲突文案回退（实现观察）** | PRD L5604 写“提示‘{赛事简称}已匹配’” | `m_competition.short_name_zh` 实库为 `NOT NULL`；若存在空串/纯空白脏数据，源码 L318 回退使用 `competitionId` 拼出 `"{id}已匹配"` | 正常非空简称严格按 PRD 断言 `"{shortNameZh}已匹配"`；空白简称回退仅为源码兜底实现观察 |
| **来源表 `select_sort_order` 列实库核验** | `lockSourceLeague` 调用 `findByLeagueIdForUpdate` 查来源联赛实体 | 2026-10-26 DDL 快照曾无该列；2026-12-02 实库核验确认 `sporttery_football_league` / `sporttery_basketball_league` 均已补齐 `select_sort_order` 列 | 该快照漂移风险已实库核验消除，加锁查询无缺列风险 |
| **操作日志 `operation_key1/2/3` 为空与后端补全列（实现观察）** | `TotoOperationRecordEntity` L76～L92 注释称 `operation_key1/2` 默认为入参/出参 | `OperationRecordsService` L90～L98 仅对 `AbstractOperationRecord` 注册的黑名单 URL 填充 `operation_key1..3`，本路径未注册故三列实码恒为 `NULL`；`rdc_id`/`rdc_name`/`account`/`account_user`/`operation_role_*` 均由后端补全，`error_detail` 超 2000 字截断 | 下游在 `toto_operation_record` 定位日志时应按 `operation_code`/`account`/`operation_time` 关联（不依赖 `operation_key1/2/3`）；本观察属物理表查询定位说明，不升格为业务需求要求 `key1..3` 必须为空 |
| **`TrimRequestWrapper` 数组字符串不裁剪（实现观察）** | `TrimRequestWrapper.processJson` L114～L133 对 `JsonObject` 字符串属性执行 ASCII `trim()` | 合法 `JsonObject` 顶层字段字符串化数字 `{"sportId":" 1 "}` 会被裁剪，但 `JsonArray` 内部字符串元素 `"manualCompetitionIds":[" 101 "]` 不被裁剪 | 属于 BFF 过滤器局部实现行为观察，不把空格容错当需求契约 |
| **标准赛事“未删除”边界（已收敛 `Q-002`）** | `matchCompetitions` L302 以 `m_competition` 存在且 `sport_id` 匹配判定目标合法性 | `m_competition` 无软删除或失效字段，传统【删除赛事】在 PRD L4802 已划除；现存同运动标准行即合法目标 | `RSU-015`/`DC-005` 与本接口测试方案均无业务失效缺口 |
| **角色权限默认未绑定（环境前提）** | `MOD-15` 实库核验 L213/L224 显示 `#149` 已入库 `toto_permission`，但 2026-10-27 尚未分配给任何角色 | BFF `CustomAuthorizationManager` 默认拒绝且权限元数据启动/首次加载缓存 | 自动化执行前须确认测试账号角色已绑定 `#149` 并重新登录（`Q-008` 已解答，属执行准备项） |

### 7.2 待确认问题

- **本接口专属待确认问题**：当前无待确认问题，详见 [API-005 问题确认清单](./clarification-questions.md)。
- **引用的模块级问题**（不重复登记，均不阻塞本接口测试方案）：
  - [模块 Q-001](../../preanalysis/03-clarification-questions.md)（`answered`）：已物理删除的来源赛事提交匹配返回 `code=2`“竞彩赛事不存在”。
  - [模块 Q-002](../../preanalysis/03-clarification-questions.md)（`answered`）：已核对收敛 `m_competition` 无额外业务失效字段。
  - [模块 Q-008](../../preanalysis/03-clarification-questions.md)（`answered`）：权限 `#149` 与操作日志契约已闭合，账号绑定与落库样本留待执行准备阶段核验。
  - [模块 Q-011](../../preanalysis/03-clarification-questions.md)（`answered`）：3 秒防抖归属前端确认提交按钮，不用后端查重替代。
  - [模块 Q-007](../../preanalysis/03-clarification-questions.md)（`answered`）：2026-12-02 实库核验确认 `r_sporttery_basic_data` 缺失联合唯一索引；并发按 `code=2` 预期断言，缺索引问题记为 §7.1.1 偏差。
  - [模块 Q-003](../../preanalysis/03-clarification-questions.md)（`pending`，仅 UI 候选区计数）、[Q-004](../../preanalysis/03-clarification-questions.md) / [Q-009](../../preanalysis/03-clarification-questions.md)（`out-of-scope`）：均不阻塞本接口测试方案。

---

## 8. 测试方案交接

- **可交接的核心行为基线**：请求体与字段校验（空体/`null` 报 `code=2`、畸形 JSON/类型错误报 `code=400`、非 JSON 媒体类型报 `code=415`、`sportId` 1/2 及非法值、`sportteryLeagueId` 正数/不存在/物理删除/跨运动同 ID 隔离、`manualCompetitionIds` 空/含 `null`/含 `<=0`/含重复 ID、多余未知字段静默忽略且服务端强制 `source_type=4`）→ 目标合法性校验（含不存在标准赛事、含跨运动标准赛事按请求顺序报首项）→ 当前来源查重（单条/多条混入已匹配项按请求顺序报首个 `"{简称}已匹配"`、**整批回滚零部分写入**、允许匹配已被其他竞彩来源关联的标准赛事）→ 单项与多项成功写入（落库 `r_sporttery_basic_data` 四元组与审计账号时间、按旧通用设计预期同步写入 `audit_r_sporttery_basic_data` `revtype=0` 修订、响应 `mappedCount` 与 `relations` 顺序严格对齐输入、重复提交触发已匹配拒绝）→ 并发同源串行化（预期返 `code=2` 并回滚，批准隔离环境验证）→ 写后副作用与隔离（`API-001` `matchStatus=1` 且 `updateTime` 不变、`API-002` 新项 `matchStatus=1` 置顶、`m_competition`/`r_basic_data` 无改动）→ BFF 操作日志（`toto_operation_record` 对通过 `#149` 鉴权进入代理的所有成功及失败请求（含 0 字节空请求体与 `400`/`415`）均预期按批记 1 条，`基础信息管理`/`竞彩赛事匹配`/`jcxxgl:jcssgl:match`）。
- **⚠ 已知实现偏差提示**：本接口存在 §7.1.1 所列 **4 项现行代码/库结构偏差**（① 0 字节空请求体切面 NPE 漏记日志；② `RSportteryBasicDataEntity` 私自禁用 Envers 导致 `audit_r_sporttery_basic_data` 零写入；③ 实库 `r_sporttery_basic_data` 缺联合唯一索引且源码未捕获 `DataIntegrityViolationException` 返 `code=31`；④ 精确 `application/json` 畸形 JSON 过滤层直抛 500 且跳过日志），下游测试方案与自动化脚本**须坚持按需求与既有已测旧通用设计断言正确预期以暴露缺陷，严禁迁就代码现状篡改预期**。
- **可复用卡片与闭包**：[RSU-015、RSU-016、RSU-023、RSU-024](../../preanalysis/02-sentence-test-point-map.md)、[FC-002](../../preanalysis/context-cards/FC-002-批量匹配和权限日志.md)、[DC-005](../../preanalysis/data-closures/DC-005-批量写入及审计边界.md)（`test-point-ready`）、[ADC-001](./data-closures/ADC-001-批量匹配操作日志写入路径.md)（`test-point-ready`）。
- **测试归属**：统一登录态（`1002`）与 `#149` 菜单/URL 权限拦截（`1005`）归统一鉴权/权限专项；勾选锁定、无新选禁用、确认弹窗、取消不发请求、3s 防抖、写后刷新候选留页与返回列表归前端功能测试。

分析状态：ready  
测试方案就绪：是，本接口的入参校验、来源行锁、目标与当前来源查重、整批原子写入回滚、Envers 审计、非修改隔离及 BFF 操作日志预期口径均已按需求与旧通用设计明确，足以进入测试方案阶段（已知 4 项实现偏差见 §7.1.1）。
