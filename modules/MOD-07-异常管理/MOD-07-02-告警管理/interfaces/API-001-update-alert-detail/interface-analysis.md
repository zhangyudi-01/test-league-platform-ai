# API-001 修改告警异常详情接口分析

> operation：`POST /monitor/attribution-desc` · `updateMonitorAttributionDesc`（管理端 BFF 代理路由：`POST /data-backend/monitor/attribution-desc` · `mirrorRestPost_9`）  
> 分析状态：ready

## 1. 接口定位与结论摘要

本接口为第 13 轮冲刺（`PBL-638`、`PBL-639`）新增的管理端写接口，用于在【异常管理 -> 告警管理】列表中对确认状态为**已确认（`confirm_result=1`）或已解除（`confirm_result=2`）**的告警修改异常详情，以修正告警描述中的偏差。

- **输入与输出**：接收 `application/json` 请求体（必填 `taskId` 与 `attributionDesc`），返回 `CommonResultObject`；成功为 `code=0`、`message="OK"`、`data=null`，不返回实体对象。
- **核心业务口径**：仅允许已确认或已解除状态的任务执行修改，未确认等其他状态拒绝；`attributionDesc` 必填、不可为空串或纯空白字符（含半角/全角/Unicode 空白）、支持汉字/字母/数字/字符且长度 ≤ 300 字符。
- **持久化与隔离**：在数据库事务内通过 `SELECT ... FOR UPDATE` 行锁读取目标 `task` 记录，仅更新 `task.attribution_desc` 及审计列（`update_time`、`update_account`），自动追加 `audit_task` 版本；不修改 `s_event.identity_data`、`task.attribution_title`、`task.task_remark`、`task.confirm_time`、`task.confirm_account`、`task.task_status` 或 `s_match` 等其他表字段。修改后告警列表/详情及下游变更管理读取同一 `task.attribution_desc` 字段同步体现最新文本。
- **已知跨层风险与模块问题引用**：BFF 存在仅在精确 `Content-Type: application/json` 下生效的 `TrimFilter` 前后空格裁剪，且后端按 UTF-16 代码单元计数（影响 4 字节 Emoji 边界）；权限 `#147`（`ycgl:gjgl:update`）实库入库状态及 `OperationTypeEnum` 操作日志枚举缺失已归口模块 [Q-009](../../preanalysis/03-clarification-questions.md)，环境与账号配置归口模块 [Q-010](../../preanalysis/03-clarification-questions.md)，经用户评估不阻塞本接口测试方案与脚本编写。

---

## 2. 分析范围与依据

### 2.1 接口范围与调用边界

- **外部调用路径**：管理端前端及自动化测试通过 `data-bff` 调用 `POST /data-backend/monitor/attribution-desc`（对应 `ProxyController.mirrorRestPost`，`data-bff-openapi.json` 中 `operationId: mirrorRestPost_9`）。
- **内部服务 operation**：`data-bff` 剥离 `/data-backend` 前缀后转发至 `data-backend` 的 `POST /monitor/attribution-desc`（对应 `MonitorController.updateMonitorAttributionDesc`，`data-backend-openapi.json` 中 `operationId: updateMonitorAttributionDesc`）。
- **认证与权限上下文**：
  - 外部请求需已登录的管理端 Redis Session Cookie（未登录/会话失效由 BFF 拦截），且当前账号所绑角色需具备权限 `#147`（`ycgl:gjgl:update`，绑定 `POST /data-backend/monitor/attribution-desc`）。
  - BFF 鉴权通过后，由 `RestTemplateHeaderConfig` 将当前登录用户信息编码写入内部请求头 `x-login-user` 转发至 `data-backend`（本产物不记录任何凭据、Token 或个人账号标识）。
- **上下游及本次不分析的邻接接口**：
  - 上游写入：`POST /data-backend/monitor`（新增人工异常创建 `s_event` + `task`）、`POST /data-backend/event-match-check`（告警核实）、`POST /data-backend/event-match-check/event/confirm`（异常确认/解除告警）。
  - 同级只读：`GET /data-backend/monitor`（告警列表及弹窗详情回显，供本接口验证写入结果）。
  - 同级终态写入：`POST /data-backend/monitor/remark`（修改 `task.task_remark`）。
  - 下游消费：变更管理-异常变更查询与导出变更单（`GET /report/change_matchup/6`），读取 `task.attribution_desc`。

### 2.2 证据来源表

> 下表严格区分业务规则依据、接口/数据库契约、历史参考与实现观察；Java 源码仅用于核验当前实现路径、发现差异与风险，不作为业务需求真值。

| 来源类型 | 来源文件与具体定位 | 本次用途与版本/状态 |
|---|---|---|
| 当前模块需求 | [MOD-07-02-06-修改详情 需求包](../../MOD-07-02-06-修改详情/00-module-requirement-pack.md)（L1～L17）；[MOD-07-02-01-告警列表 需求包](../../MOD-07-02-01-告警列表/00-module-requirement-pack.md)（业务规则 5）；[RSU-008/026/027](../../preanalysis/02-sentence-test-point-map.md) | 确定【修改】入口条件（已确认/已解除）、异常详情字符类型与 ≤300 长度要求、保存/取消职责边界 |
| 当前 PRD 全文与 PBL | [第 13 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L49～L63 通用校验与 3s 防抖、L3563 列表按钮、L3706～L3723 修改详情、L3921 & L4020 变更管理消费、L5983 操作日志、L6194/L6211/L6277 系统权限）；[第 13 轮 PBL](../../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv)（L52～L57 `PBL-638`/`PBL-639`） | 确定通用校验失败文案规范、防抖规则、下游变更管理引用、操作日志 `异常管理-修改详情` 与权限功能点 |
| 模块与跨模块已确认结论 | [MOD-07-02 问题清单](../../preanalysis/03-clarification-questions.md)（`Q-002`、`Q-006`、`Q-009`、`Q-010`）；[MOD-13 操作日志分析](../../../../MOD-13-操作日志/01-迭代深度分析报告.md)（L11、L62、L142～L168）；[MOD-15 系统权限分析](../../../../MOD-15-系统权限/01-迭代深度分析报告.md)（L55、L70～L71、L132～L147、L222） | 锁定已解除空异常详情初始态（`Q-006`）、入口按钮定位、业务失败记入操作日志、`#147` 实库状态与模块级待确认归口（`Q-009`/`Q-010`） |
| 接口契约（OpenAPI & 错误码） | [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`/paths/~1monitor~1attribution-desc/post`、`#/components/schemas/MonitorAttributionDescRequest`、`#/components/schemas/CommonResultObject`）；[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`/paths/~1data-backend~1monitor~1attribution-desc/post`）；[Vegas2.0 接口错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)（L25～L36、L113、L116） | 确定路径、方法、请求/响应 JSON 结构、通用错误码（`0`/`2`/`31`/`32`/`400`/`500`/`1002`/`1005`）及 BFF 前后空格过滤声明 |
| 数据库设计与 DDL 快照 | [第 13 轮数据库设计与权限变更](../../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md)（L1143 `#147 ycgl:gjgl:update`）；[实库 DDL 快照](../../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql)（`task` L706～L726、`s_event` L2385～L2400、`audit_task` L3238～L3260、`toto_operation_record` L3974～L3994、`toto_permission` L4452～L4465）；[追溯矩阵](../../../../../global/source-materials/analysis-docs/竞猜赛事运营系统-表模块接口追溯矩阵.md)（L109、L254） | 核实列类型/字符集/长度（`task.attribution_desc varchar(1000) utf8mb4_bin`）、主键、审计表、权限表与操作日志表结构；快照非运行库实测 |
| 历史对照 | [第 12 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-12轮冲刺.md)（L3351～L3547 告警管理） | 确认第 12 轮无“修改详情”子模块与【修改】按钮，本接口为第 13 轮全新增量功能（模块无 `reference-analysis/` 目录） |
| 实现观察（仅现状核验） | [MonitorController](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/monitor/MonitorController.java)（L91～L100）；[MonitorAttributionDescRequest](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/monitor/MonitorAttributionDescRequest.java)（L11～L20）；[MonitorService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MonitorService.java)（L109～L145）；[TaskRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/TaskRepository.java)（L21～L23）；[TaskEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/TaskEntity.java)（L16～L102）；[BaseAuditEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/auth/BaseAuditEntity.java)；[AuditorAwareService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/audit/AuditorAwareService.java)；[UnifiedExceptionHandler](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/UnifiedExceptionHandler.java)；[ValidatorConfiguration](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/config/ValidatorConfiguration.java)；[MonitorQueryService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MonitorQueryService.java)（L213～L230）；[ProxyController](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java)（L119/L170/L289～L344/L406～L451）；[TrimRequestWrapper](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/filter/TrimRequestWrapper.java)（L38～L133）；[DefaultSecurityConfig](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/service/auth/DefaultSecurityConfig.java)；[CustomAuthorizationManager](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/service/auth/CustomAuthorizationManager.java)；[PermissionMetadataService](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/service/auth/PermissionMetadataService.java)；[OperationLogAspect](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/aop/OperationLogAspect.java)；[OperationRecordTypeService](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/service/OperationRecordTypeService.java)；[OperationTypeEnum](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/OperationTypeEnum.java)；[CommonConfigBeans](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/config/CommonConfigBeans.java)（L134～L158、L213～L275）；[单测集](../../../../../../../apps/league-platform/data-backend/src/test/java/com/league/backend/service/monitor/MonitorAttributionDescServiceTest.java) | 核实 BFF 过滤/鉴权/日志/异常转换、Bean Validation `failFast`、悲观行锁、Unicode 空白判空、UTF-16 长度计数与列修改边界 |

### 2.3 复用与接口专属辅助产物

- **复用模块级 Context Card**：[FC-004 备注与异常详情修改契约](../../preanalysis/context-cards/FC-004-备注与异常详情修改契约.md) 已覆盖本接口上下文，不另建 `AFC`。
- **复用模块级 Data Closure**：[DC-004 备注与异常详情修改数据闭包](../../preanalysis/data-closures/DC-004-备注与异常详情修改数据闭包.md)（主写入路径）与 [DC-001 告警列表与详情聚合数据闭包](../../preanalysis/data-closures/DC-001-告警列表与详情聚合数据闭包.md)（`GET /monitor` 只读回显路径）。
- **新增接口专属 Data Closure**：[ADC-001 异常详情修改读写与审计数据路径](./data-closures/ADC-001-异常详情修改读写与审计数据路径.md)，用于补齐 `DC-004` 中混排备注与修改详情所缺少的本接口单表写列边界、`s_event` 不变性、`confirm_result`/`task_status` 扩展状态集、权限多表缓存链路与操作日志降级落库事实。

---

## 3. 请求与接口契约

### 3.1 外部 BFF 路由与内部 Operation 差异

| 维度 | 管理端外部入口（`data-bff`） | 内部服务入口（`data-backend`） |
|---|---|---|
| HTTP 方法与路径 | `POST /data-backend/monitor/attribution-desc` | `POST /monitor/attribution-desc` |
| 认证与权限 | 校验管理端登录 Session，并经 `CustomAuthorizationManager` 校验 `#147 ycgl:gjgl:update`（默认拒绝） | 不做独立登录/权限拦截；仅通过 `AuditorAwareService` 解析 `x-login-user` 填充 `update_account`（缺失时回退 `systemUser`） |
| 前后空格过滤 | `data-bff-openapi.json` 明示过滤器处理前后空格。实现观察：`TrimRequestWrapper` **仅当 `Content-Type` 忽略大小写精确等于 `application/json` 时**，以 Gson 解析请求体并对字符串字段执行 Java `String.trim()`（仅去 `<= \u0020` ASCII 空白，不去 `\u00A0`/`\u3000`）；带 `; charset=UTF-8` 时不裁剪 | 不裁剪首尾空格，原样校验并落库 |
| 下游 4xx/5xx 封装 | `CommonConfigBeans` 拦截后端非 2xx 并抛 `APIClientInvokeException`，`ProxyController` 捕获后统一以 **HTTP 200** 返回 `{code: 400/500, message: "...\non \"data-bff\" invoke ...", data: null}` | 直接返回 Spring Boot `DefaultErrorAttributes`（HTTP 400/500，`{code: 400/500, message, data: null}`） |
| 操作日志 | `ProxyController.mirrorRestPost` 挂 `@OperationLog`，成功与业务失败均记录 `toto_operation_record`（鉴权失败不进入方法，不记录） | 不写 `toto_operation_record` |

### 3.2 请求体字段契约

请求体为 `application/json` 对象（`required: true`），对应 `MonitorAttributionDescRequest`。

| 字段 | OpenAPI 类型与约束 | 必填 / null / 默认值 | 业务语义与边界约束 |
|---|---|---|---|
| `taskId` | `integer` (`int32`)，`required` | 必填，不可为 `null`，无默认值 | 告警对应的 `task.task_id` 主键；须存在于 `task` 表且该任务 `confirm_result IN (1, 2)`。非整数/字符串/超出 `int32` 范围在反序列化阶段失败。 |
| `attributionDesc` | `string`，`required`，`minLength: 0`，`maxLength: 300` | 必填，不可为 `null`、空串 `""` 或纯空白字符，无默认值 | 修改后的异常详情文本。需求允许汉字、字母、数字和字符（含标点与换行），长度 ≤ 300 字符。注：OpenAPI `minLength: 0` 系 SpringDoc 从 `@Size(max=300)` 默认下限导出，并非允许空串；DTO `@NotBlank` 与 Service 判空均禁止空/纯空白（含 `\u00A0`、`\u3000`）。 |

- **额外未知字段**：OpenAPI 未声明 `additionalProperties: false`；`data-backend` 未开启 Jackson `FAIL_ON_UNKNOWN_PROPERTIES`，传入未定义字段（如尝试篡改 `confirmResult`、`taskRemark`、`attributionTitle`）会被静默忽略，仅绑定 `taskId` 和 `attributionDesc`。
- **与 `MOD-07-02-03` 解除告警的空值差异**：根据模块 [Q-006](../../preanalysis/03-clarification-questions.md)，异常确认选择“解除告警（`confirmResult=2`）”时允许保存 `attributionDesc: ""`；但通过本接口修改详情时，无论原值为空还是非空，新提交的 `attributionDesc` 均**不可为空或纯空白**。

### 3.3 校验顺序与错误响应矩阵

需求与 OpenAPI 均未规定多字段同时非法时的优先级；`data-backend` 开启了 Hibernate Validator `failFast(true)`（`ValidatorConfiguration` L17），触发 Bean Validation 时返回命中的首条违规消息（多约束同时失败时顺序未定）。完整链路分层顺序如下（实现观察）：

1. **BFF 认证与权限层**：未登录/会话超时 → `1002`；无 `#147` 权限（或实库/内存缓存未配置 `#147`） → `1005`。
2. **BFF 过滤层**：`Content-Type` 精确为 `application/json` 且请求体非空时，`TrimRequestWrapper` 使用 Gson 解析并对字符串字段执行 `.trim()`（非法 JSON 语法会在此层抛 `JsonSyntaxException`）。
3. **框架反序列化层**：缺失请求体、空 body、非法 JSON、字段类型不匹配（如 `taskId: "abc"`、`taskId: 1.5` 或超出 `int32`）触发 `HttpMessageNotReadableException`（`data-backend` 返回 HTTP 400；经 BFF 转换为 HTTP 200、`code=400`）。
4. **DTO 注解校验层（`@Valid` + `UnifiedExceptionHandler`）**：校验 `taskId != null`（`@NotNull`）、`attributionDesc` 非 null 且 `trim()` 后非空（`@NotBlank`，不识别 `\u00A0`/`\u3000`）、`attributionDesc.length() <= 300`（`@Size(max=300)`）；任一失败返回 HTTP 200、`code=2`。
5. **Service 业务校验层（`MonitorService.updateMonitorAttributionDesc`）**：按固定顺序依次校验 `request/taskId == null` → `isBlankAttributionDesc`（补充拦截 `\u00A0`、`\u3000` 等 Unicode 空白）→ `attributionDesc.length() > 300` → `findByTaskIdForUpdate(taskId)` 存在性 → `confirm_result IN (1, 2)` 状态门禁。

> OpenAPI `POST /monitor/attribution-desc` 未单独声明 `errorCode` 清单或错误 response schema；下表按“认证/授权、框架绑定、业务校验、服务异常”四类拆分，分别标注契约依据与源码观察。

| 类别 | 触发条件 | HTTP 状态（BFF / 直连） | 业务 `code` | `message`（契约/实码口径） | `data` | 依据性质 |
|---|---|---|---|---|---|---|
| 认证错误 | 未登录、无 Session 或 Session 超时 | 200 / 不适用 | `1002` | `检测到长时间未进行操作，登录失效，请重新登录` | `null` | 错误码文档 + BFF 实码 |
| 权限错误 | 已登录账号无 `#147 ycgl:gjgl:update` 权限，或 BFF 权限缓存未加载 `#147` | 200 / 不适用 | `1005` | `无访问权限` | `null` | 错误码文档 + BFF 实码 |
| 框架绑定错误 | 请求体缺失、非 JSON、JSON 类型不匹配（如 `taskId` 非整数或 int32 溢出） | 200（实码转换）/ 400（PRD L54 & 后端实码） | `400` | 后端为反序列化错误信息；经 BFF 附带调用链后缀；注：`Content-Type: application/json` 畸形 JSON 可能在 `TrimRequestWrapper` 抛 500（未实测） | `null` | PRD L54 + 实码观察（未实测） |
| 业务校验 | `taskId` 缺失或为 `null` | 200 / 200 | `2` | `任务ID不能为空` | `null` | PRD L53 + DTO/Service 实码 |
| 业务校验 | `attributionDesc` 缺失、`null`、空串 `""`、纯 ASCII 空白（空格/`\t`/`\n`/`\r`）或纯 Unicode 空白（`\u00A0`、`\u3000` 等） | 200 / 200 | `2` | `异常详情不能为空` | `null` | PRD L53 + DTO/Service 实码 |
| 业务校验 | `attributionDesc` 长度超过 300（实码按 Java `String.length()` UTF-16 代码单元判断；经 BFF 精确 `application/json` 时在 `.trim()` 后判断） | 200 / 200 | `2` | `异常详情不可超过 300 个字符数` | `null` | PRD L56 & L3712 + DTO/Service 实码 |
| 业务校验 | `taskId` 在 `task` 表中不存在（含 `0`、负数或已删除/未创建 ID） | 200 / 200 | `2` | `任务ID为{taskId}的信息不存在` | `null` | Service 实码（对齐 `/monitor/remark` 契约） |
| 业务校验 | 目标 `task.confirm_result` 非 `1`（已确认）且非 `2`（已解除），例如 `0`（未确认）、`null` 或其他非法值 | 200 / 200 | `2` | `当前确认状态不允许修改异常详情` | `null` | PRD L3563 & OpenAPI summary + Service 实码 |
| 服务异常 | 后端事务内数据库异常/行锁等待超时等被捕获异常 | 200 / 200 | `31` | `服务异常\n<异常信息>` | `null` | 错误码文档 + Service 实码 |
| 服务异常 | BFF 转发至 `data-backend` 发生 I/O 或连接故障 | 200 / 不适用 | `32` | `服务调用失败\n...` | `null` | 错误码文档 + BFF 实码 |
| 服务异常 | 后端事务提交阶段未捕获异常（如 flush 异常） | 200（实码转换）/ 500 | `500` | 系统错误信息 | `null` | 错误码文档 + 实码观察 |

---

## 4. 业务规则与数据处理流程

### 4.1 端到端处理流程图

```mermaid
flowchart TD
    A["客户端 POST /data-backend/monitor/attribution-desc"] --> B{"BFF Session 已登录?"}
    B -- "否" --> E1["返回 code=1002 登录失效"]
    B -- "是" --> C{"具备 #147 ycgl:gjgl:update 权限?"}
    C -- "否 / 缓存无 #147" --> E2["返回 code=1005 无访问权限 (不写操作日志)"]
    C -- "是" --> D["BFF TrimFilter (仅精确 application/json 时 trim 字符串)"]
    D --> F["ProxyController 透传至 data-backend POST /monitor/attribution-desc (+ x-login-user)"]
    F --> G{"JSON 反序列化 & @Valid 通过?"}
    G -- "反序列化失败" --> E3["后端 HTTP 400 -> BFF 转为 HTTP 200 code=400"]
    G -- "@Valid 失败" --> E4["UnifiedExceptionHandler 返回 code=2"]
    G -- "通过" --> H{"Service 校验: taskId非空 / 非Unicode纯空白 / length≤300?"}
    H -- "否" --> E5["返回 code=2 (不查库)"]
    H -- "是" --> I["事务内 SELECT ... FROM task WHERE task_id=? FOR UPDATE"]
    I --> J{"任务存在?"}
    J -- "否" --> E6["返回 code=2 任务ID不存在"]
    J -- "是" --> K{"confirm_result IN (1, 2)?"}
    K -- "否 (0 / NULL / 其他)" --> E7["返回 code=2 当前确认状态不允许修改异常详情"]
    K -- "是" --> L["仅更新 task.attribution_desc (+ JPA update_time/update_account) & Envers audit_task"]
    L --> M["返回 HTTP 200 code=0, message=OK, data=null"]
    E3 --> N["BFF @OperationLog 写入 toto_operation_record (result=失败)"]
    E4 --> N
    E5 --> N
    E6 --> N
    E7 --> N
    M --> O["BFF @OperationLog 写入 toto_operation_record (result=成功)"]
```

### 4.2 状态门禁与业务分支表

| `task.confirm_result` | 含义 | 允许修改详情 | 典型 `task.task_status` 及说明 |
|---|---|---|---|
| `0` | 未确认 | **拒绝**（`code=2`：“当前确认状态不允许修改异常详情”） | 通常 `0`（待执行）；数据库原值不变 |
| `1` | 已确认 | **允许** | `0`（待执行）、`1`（执行中）、`2`（已完成）、`3`（已取消）、`4`（失败）均允许修改；实码不限制 `task_status` |
| `2` | 已解除 | **允许** | 通常 `3`（已取消）；即使原 `attribution_desc` 为 `""` 或 `NULL`（见模块 `Q-006`），提交非空合法文本后可正常更新，但仍不可提交空串/纯空白 |
| `NULL` 或其他非 `1`/`2` 值 | 异常/脏状态 | **拒绝**（`code=2`：“当前确认状态不允许修改异常详情”） | 实码按 `Objects.equals(..., 1)` 且 `Objects.equals(..., 2)` 白名单判定，非 1/2 均拒绝 |

### 4.3 数据路径、锁与边界规则

1. **单表行锁读取与单列更新**：
   - `MonitorService.updateMonitorAttributionDesc` 声明 `@Transactional`，调用 `TaskRepository.findByTaskIdForUpdate(taskId)`（`@Lock(LockModeType.PESSIMISTIC_WRITE)`），在 InnoDB 上生成 `SELECT ... FROM task WHERE task_id = ? FOR UPDATE`，仅按主键 `task_id` 定位 `task` 行，**写入时不关联 `s_event`、`s_match`、`bd_batch_matchup` 或 `toto_account`**。
   - 参数/空白/长度校验均位于 `findByTaskIdForUpdate` 之前，非法文本不会触发数据库查询或加锁。
   - 物理列 `task.attribution_desc` 为 `varchar(1000) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL`（DDL 快照 L717），可完整容纳 300 字符以内的任意 `utf8mb4` 文本（含 4 字节字符及大小写/空白敏感二进制比对），不会在合法 300 字符范围内触发列截断。
2. **字段修改与不变性边界**：
   - **允许变化字段**：`task.attribution_desc`、`task.update_time`（`@LastModifiedDate` + DB `ON UPDATE CURRENT_TIMESTAMP`）、`task.update_account`（`@LastModifiedBy`，经 `AuditorAwareService` 取请求头 `x-login-user` 的 `account`，直连无头时回退 `systemUser`）。
   - **必须保持不变字段**：`task.event_id`、`task.task_name`、`task.task_type`、`task.task_role`、`task.confirm_result`、`task.confirm_time`、`task.confirm_account`、`task.task_status`、`task.attribution_title`、`task.task_remark`、`task.task_detail`、`task.create_account`、`task.create_time`，以及关联 `s_event.identity_data`（特别是其中初始录入的 `monitorDescription`）、`s_match`、`event_match_check`、`bd_batch_matchup_draw_review`、`task_operation_record`。
3. **字符集、空白与换行边界**：
   - 允许汉字、英文字母、数字、标点、特殊符号（如 `<>&"'%\;`、JSON/SQL 敏感字符）及内部空格/换行符（`\n`、`\r\n`），支持全文原样存储并在下游变更管理支持换行展示（PRD L4020）。
   - 纯空白判定（`isBlankAttributionDesc`）：使用 `codePoints().allMatch(cp -> Character.isWhitespace(cp) || Character.isSpaceChar(cp))`，拒绝半角空格 `' '`、`\t`、`\n`、`\r`、不间断空格 `\u00A0`、全角空格 `\u3000` 等任意空白组合。
   - 含首尾空格的有效文本（如 `"  修正内容  "`）：经 BFF 且 `Content-Type` 精确为 `application/json` 时，`TrimRequestWrapper` 会先去除首尾 ASCII 空白（`<= \u0020`），再进入校验与落库；若首尾为全角空格 `\u3000` 或携带 `Content-Type: application/json; charset=UTF-8`，则不会裁剪并原样计长落库。
4. **重复提交、并发与回显一致性**：
   - **多次修改与重复提交**：允许对同一已确认/已解除告警多次修改详情，后次合法值覆盖前次值；提交与当前库值完全相同的合法文本时，接口返回成功 `code=0`，但相同文本是否必然推进 `update_time` 或新增 `audit_task` 版本取决于 Hibernate 脏检查与审计监听器实际行为，合同未规定，不做未实测的强制断言。
   - **并发写**：多请求同时修改同一 `taskId` 或与确认写事务并发时，由 `FOR UPDATE` 行锁串行化，最终以最后提交事务的文本为准；若锁等待超时，返回 `code=31`。
   - **列表与下游回显**：
     - `GET /data-backend/monitor` 返回的 `EventTaskDTO.taskEntity.attributionDesc` 直接来自 `task.attribution_desc`，修改后即时可见。
     - `GET /data-backend/monitor` 的列表派生列 `updateTime` 遵循 `task.confirm_time > 当前用户 check_time > task.update_time`（`MonitorQueryService` L217～L227）；正常已确认/已解除告警均已有 `confirm_time != null`，因此修改异常详情后 `task.update_time` 虽更新，但列表对外展示的 `updateTime` 仍保持 `confirm_time` 不变。
     - 变更管理-异常变更详情与导出变更单（PRD L3921、L4020）直接消费 `task.attribution_desc`，修改后同步体现最新内容。

---

## 5. 响应字段与结果分支

### 5.1 响应结构（`CommonResultObject`）

| 字段 | 类型 | 含义与取值 | nullable / 条件语义 |
|---|---|---|---|
| `code` | `integer` (`int32`) | 业务状态码：`0` 成功；`2` 参数/业务校验失败；`1002` 未登录/会话过期；`1005` 无访问权限；`400` 框架参数绑定失败；`31`/`32`/`500` 服务异常 | 非空 |
| `message` | `string` | 状态说明：成功固定为 `"OK"`；失败为具体业务错误文案或“错误描述 + 换行 + 系统/调用链信息” | 非空 |
| `data` | `any` | 本接口无返回载荷，成功与失败均固定为 `null`（不会返回更新后的 `TaskEntity` 或空数组 `[]`） | 恒为 `null` |

### 5.2 结果分支

1. **成功分支**：HTTP 200，`{"code": 0, "message": "OK", "data": null}`；数据库 `task.attribution_desc` 已更新为最新文本，`audit_task` 追加版本记录（若内容有变更）。
2. **业务校验失败分支**：HTTP 200，`{"code": 2, "message": "<见第3.3节具体文案>", "data": null}`；数据库 `task` 与关联表均无任何变更。
3. **认证/权限拒绝分支（BFF）**：HTTP 200，`code=1002` 或 `code=1005`，`data=null`；请求未进入 `ProxyController` 与 `data-backend`，无库写入且无操作日志。
4. **框架绑定/格式错误分支**：直连 `data-backend` 返回 HTTP 400（`code=400`、`data=null`）；经 BFF 转发后被 `ProxyController` 转为 HTTP 200、`code=400`、`data=null`；若 `Content-Type: application/json` 且请求体 JSON 语法破损，`TrimRequestWrapper` 会在过滤阶段抛异常（具体状态码与报文以运行环境实测为准）。
5. **服务异常分支**：HTTP 200（经 BFF），`code=31` / `32` / `500`，`data=null`；事务回滚或未落库。
6. **无成功空集合分支**：本接口为单任务更新操作，不存在空数组 `[]` 返回形态。

---

## 6. 职责边界与副作用

### 6.1 职责划分

| 归属层 | 职责范围 | 是否属本接口测试断言 |
|---|---|---|
| 本接口（后端 + BFF 契约） | 登录态与 `#147` 接口鉴权；`taskId`/`attributionDesc` 校验；`confirm_result IN (1,2)` 状态门禁；行锁单列更新 `task.attribution_desc`；审计与操作日志触发 | **是** |
| 前端 UI / 交互层 | 告警列表按确认状态与 `#147` 权限控制【修改】按钮显隐/置灰；弹窗上半区/下半区字段复用告警详情；输入框字符计数器与编辑体验；【保存】3s 防抖（PRD L63）；保存后关闭弹窗并刷新列表；【取消】关闭弹窗不发请求 | **否**（归属功能/UI 层，不通过接口响应声称验证） |
| 相邻接口与跨模块 | 告警查询回显（`GET /data-backend/monitor`）、告警备注（`POST /data-backend/monitor/remark`）、异常确认（`POST /data-backend/event-match-check/event/confirm`）、变更单导出（`GET /report/change_matchup/6`）、操作日志查询页与角色权限配置页（`MOD-13`/`MOD-15`） | 仅在核验本接口读写可见性与审计落库时作为交叉验证，不重复测试相邻接口内部逻辑 |

### 6.2 读写副作用矩阵

| 物理表 | 副作用类型 | 说明 |
|---|---|---|
| `task` | **写（仅目标单行单列 + 审计列）** | 更新 `attribution_desc` 及 `update_time`/`update_account`；其余业务列严禁变化 |
| `audit_task` | **写（自动审计）** | `TaskEntity` 标注 `@Audited`，更新提交时 Hibernate Envers 自动写入修改版本快照（`revtype=1`） |
| `toto_operation_record` | **写（BFF AOP 审计）** | 经 BFF 且通过鉴权时，`OperationLogAspect` 对成功（`result='成功'`）与业务失败（`result='失败'`、`error_detail=message`）均写入记录；未登录/无权限被拦截时不写日志；枚举缺失导致的字段偏差见第 7 节 |
| `s_event`、`s_match`、`event_match_check`、`task_operation_record`、`bd_batch_matchup_draw_review` | **无副作用** | 本接口不修改上述任何表（特别确认不回写 `s_event.identity_data.monitorDescription`） |

---

## 7. 来源差异、假设与待确认问题

### 7.1 来源差异与实现风险清单

1. **OpenAPI 契约建模不完整（契约差异）**：
   - `data-backend-openapi.json` 的 `/monitor/attribution-desc` 仅给出简短 summary/description，未像 `/monitor/remark` 那样在 description 列出 `errorCode` 明细，也未建模独立错误响应 schema；`attributionDesc` 虽标注 `minLength: 0`（SpringDoc 从 `@Size(max=300)` 默认值生成），但实际通过 `required` + `@NotBlank` + Service 判空禁止空串和纯空白。
2. **BFF `TrimRequestWrapper` 仅精确匹配 `Content-Type: application/json` 且与直连后端存在空格处理分歧（契约与实现差异）**：
   - `data-bff-openapi.json` 声明过滤器对请求参数做前后空格处理；源码确认 `TrimRequestWrapper` 使用 `equalsIgnoreCase("application/json")` 判定，导致：
     - 发送 `Content-Type: application/json` 时，首尾 ASCII 空白被静默裁剪（如 `" " + "a"*300 + " "` 原始 302 字符会被裁成 300 字符通过校验并落库去空格后的值）；
     - 发送 `Content-Type: application/json; charset=UTF-8` 或直连 `data-backend` 时，首尾空白**不会**被裁剪（同输入以 302 > 300 失败；`"  有效  "` 原样含空格落库）；
     - 全角空格 `\u3000` 与不间断空格 `\u00A0` 均不受 `String.trim()` 影响，首尾携带时原样计长落库，纯空白时由 Service 拦截。
   - 测试方案与自动化设计须明确请求头 `Content-Type` 约定，并避免将“是否自动裁剪首尾空格”混同为无条件需求预期。
3. **补充平面字符（Emoji）计数口径差异风险（实现观察）**：
   - PRD L3712 仅要求“长度小于等于 300 个字符数”，未定义 4 字节补充平面字符的计数单位。后端 `@Size(max=300)`、`MonitorService` `length() > 300` 及单测均按 Java UTF-16 代码单元计数（1 个 4 字节 Emoji 计 2 单位，与前端标准 JS `String.length` 一致），对常用汉字/字母/数字/符号无歧义，但与用户感知字符（字素簇）存在差异风险（参考同仓 `MOD-06-03 API-005` 历史经验），后续测试点中须区分 BMP 常规边界与补充平面字符风险点。
4. **后端未限定 `s_event.event_type`、`task.create_account` 与 `task.task_status`（实现观察）**：
   - 需求位于告警管理（人工添加的比赛异常告警），但 `MonitorService` 仅按 `taskId` 查 `task` 并校验 `confirm_result IN (1, 2)`，不检查 `s_event.event_type`（比赛异常/数据异常/预警）、`task.create_account`（人工/系统）及 `task.task_status`（0～4）。正常业务链仅人工已确认/已解除告警具备 `confirm_result IN (1, 2)`，但直调接口对任意满足 `confirm_result IN (1, 2)` 的 `task` 行均允许修改。
5. **权限 `#147` 实库状态、默认拒绝与 BFF 一次性内存缓存（关联模块 `Q-009`）**：
   - 数据库设计文档 L1143 定义了 `#147 ycgl:gjgl:update`（绑定 `POST /data-backend/monitor/attribution-desc`），但实库快照 `202610261418.sql` 尚未入库；由于 BFF `CustomAuthorizationManager` 采用默认拒绝原则且 `PermissionMetadataService` 首次请求一次性加载后不热刷新，若运行环境尚未执行 `#147` SQL、未重启 BFF 或未授权给测试角色，所有经 BFF 调用均会返回 `code=1005`。
6. **操作日志枚举缺失与路由重复登记（关联模块 `Q-009`）**：
   - PRD L5983 与 `MOD-13` 已确认口径要求落库 `operation_module="异常管理"`、`operation_type="修改详情"`（成功与业务失败均记录）；但 `OperationTypeEnum` 尚未新增 `/data-backend/monitor/attribution-desc`，导致 `OperationRecordTypeService`（L75～L79）不会报错但会降级写入 `operation_module="POST"`、`operation_type="/data-backend/monitor/attribution-desc"`、`operation_code=NULL`。测试断言须坚持需求口径，若实测为降级值应作为缺陷提报。另 `ProxyController`（L119/L170、L313/L338）重复登记该路由 2 次，Spring 路由集去重不影响运行，属冗余代码。
7. **当前未实测假设**：
   - 尚未在运行测试环境实测接口与数据库：含 `Content-Type: application/json` 下畸形 JSON 触发 `TrimRequestWrapper` 异常的实际响应、相同内容重复提交时 `update_time` 与 `audit_task` 的实际变化、并发行锁超时实际返回，以及测试环境 `#147` 权限与多角色账号就绪情况（详见模块 `Q-009`、`Q-010`）。

### 7.2 待确认问题

- **本接口专属待确认问题**：当前无待确认问题，详见 [接口问题确认清单](./clarification-questions.md)。
- **引用的模块级待确认问题**（不重复登记，用户已评估不阻塞 `MOD-07-02-06` 接口脚本编写）：
  - [模块 Q-009](../../preanalysis/03-clarification-questions.md)：测试环境 `#147 ycgl:gjgl:update` 入库/默认角色分配策略及 `OperationTypeEnum` 补齐计划。
  - [模块 Q-010](../../preanalysis/03-clarification-questions.md)：测试环境地址、直连库方式与多角色测试账号配置。

---

## 8. 测试方案交接

- **可交接的核心行为基线**：认证/权限门禁（登录态与 `#147`）→ 参数完整性与类型校验 → 非空与全/半角及 Unicode 纯空白拦截 → 300 字符长度边界（含中/英/数/符号/换行、300 与 301 分界及 BFF `Content-Type` 去空格差异观察）→ 任务不存在拦截 → 确认状态门禁（`confirm_result=1/2` 允许，覆盖已解除原值为空串及多 `task_status`；`confirm_result=0`/`NULL`/非法值拒绝）→ 单列写入与非目标字段/`s_event` 不变性 → 多次覆盖更新与并发锁一致性 → `GET /monitor` 回显（含 `updateTime` 仍取 `confirm_time`）与下游变更管理一致性 → `audit_task` 与 `toto_operation_record` 审计验证。
- **可复用卡片与闭包**：[RSU-008/026/027](../../preanalysis/02-sentence-test-point-map.md)、[FC-004](../../preanalysis/context-cards/FC-004-备注与异常详情修改契约.md)、[DC-004](../../preanalysis/data-closures/DC-004-备注与异常详情修改数据闭包.md)、[DC-001](../../preanalysis/data-closures/DC-001-告警列表与详情聚合数据闭包.md)、[ADC-001](./data-closures/ADC-001-异常详情修改读写与审计数据路径.md)。
- **测试归属与后续注意**：按钮显隐/置灰、弹窗渲染、3s 防抖与取消不请求归 UI 功能测试；接口层聚焦 BFF/后端契约、数据落库与不变性、并发与审计。具体造数脚本、环境配置与精确清理逻辑交由 `api-test-automation-design` 完成。

分析状态：ready  
测试方案就绪：是，核心业务契约、参数与状态门禁、行锁写入边界及审计路径均已明确，可进入单接口测试方案设计；模块级 `Q-009`/`Q-010`（`#147` 实库状态、操作日志枚举落库及环境账号）在后续测试执行与验证阶段核实并如实报告。
