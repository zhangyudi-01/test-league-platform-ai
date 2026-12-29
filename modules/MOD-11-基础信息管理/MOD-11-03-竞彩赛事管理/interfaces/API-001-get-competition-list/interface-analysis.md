# API-001 竞彩赛事列表查询接口分析

> operation：`GET /sporttery/competition` · `listCompetitions`（管理端 BFF 代理路由：`GET /data-backend/sporttery/competition` · `mirrorRestGet_26`）  
> 分析状态：ready

## 1. 接口定位与结论摘要

本接口为第 13 轮冲刺（`PBL-632 竞彩赛事管理`）全新新增的管理端只读分页查询接口，用于支撑【基础信息管理 -> 竞彩赛事管理 -> 赛事列表】（`MOD-11-03-01`）的多条件检索与分页展示，同时通过可选参数 `sportteryLeagueId` 兼顾【匹配赛事】页顶部当前竞彩赛事摘要（`RSU-007`）的单条查询。

- **输入与输出**：接收 6 个可选 query 参数（`sportId`、`sportteryLeagueId`、`matchStatus`、`queryString`、`page`、`size`），返回 `CommonResultPageable<SportteryCompetitionPageItem>`（`{code, message, data: SportteryCompetitionPageItem[], meta: {totalPages, totalElements}}`）。
- **核心业务口径**：
  - **运动隔离与全量合并**：`sportId` 仅允许 `1`（足球）、`2`（篮球）或省略（查询两项并合并排序分页）；传入 `sportteryLeagueId` 时必须同时提供合法 `sportId` 且 ID 为正数。
  - **物理删除与来源主体**：按模块已确认结论 `Q-001`，竞彩来源赛事采用物理删除；列表严格以 `sporttery_football_league`、`sporttery_basketball_league` 现存行为主，不存在的来源不会因 `r_sporttery_basic_data` 残留关系而出现，也不补出摘要。
  - **匹配状态与模糊筛选**：`matchStatus` 按 `(source_type=4, sport_id, sporttery_league_id)` 在 `r_sporttery_basic_data` 中是否存在至少一条关系判定（存在为 `1` 已匹配，否则 `0` 未匹配），多条关系不扩增列表行；`queryString` 去除首尾空白后对来源 `league_name`、`league_full_name` 做忽略英文大小写的字面包含匹配（OR）。
  - **排序与分页**：统一按来源 `update_time` 倒序（`null` 置后），相同时按 `sportteryLeagueId` 倒序、`sportId` 升序（2026-12-18 需求排序优化）；采用 1-based 分页（默认 `page=1`、`size=10`，`size` 范围 `1～100`）；越界页码返回 `code=0`、`data=[]` 并保留筛选后的真实 `meta.totalElements` / `meta.totalPages`。
- **字典复用与关键观察**：`sportId` → `sportName` 在系统字典表 `toto_dict` 中存在 `dict_key='league_sport_id'`（实现当前硬编码 `"足球"`/`"篮球"`）；`updateTime` 实际按项目 Jackson 统一格式 `yyyy-MM-dd HH:mm:ss` 序列化而非 ISO-8601 `T` 格式；实体 `select_sort_order` 列曾相对 2026-10-26 DDL 快照存在漂移，已于 2026-12-02 通过 `tools/db_schema/db_inspect.py` 实库核验确认 `sporttery_football_league` / `sporttery_basketball_league` 均已补齐 `select_sort_order` 列。

---

## 2. 分析范围与依据

### 2.1 接口范围与调用边界

- **外部调用路径**：管理端前端及接口测试通过 `data-bff` 调用 `GET /data-backend/sporttery/competition`（`ProxyController.mirrorRestGet`，`data-bff-openapi.json` 中 `operationId: mirrorRestGet_26`）。
- **内部服务 operation**：`data-bff` 剥离 `/data-backend` 前缀并转发查询串至 `data-backend` 的 `GET /sporttery/competition`（`SportteryCompetitionController.listCompetitions`，`data-backend-openapi.json` 中 `operationId: listCompetitions`）。
- **认证与权限上下文**：
  - 外部请求由统一网关层校验管理端登录 Session（未登录/失效返 `code=1002`）及菜单角色 URL 权限：需具备权限 `#148`（`jcxxgl:jcssgl:query`，基础信息管理 → 竞彩赛事管理 → 查询），该权限 `toto_permission.urls` 绑定 `GET /data-backend/sporttery/competition` 等 4 个 GET 接口（无权返 `code=1005`）。本接口业务代码不包含数据级权限或账号/中心隔离校验。
  - `ProxyController.mirrorRestGet` 未标注 `@OperationLog`，本接口不写入 `toto_operation_record`。
  - 本产物不抄录任何 Cookie、Session、Token、密码或个人账号标识。
- **上下游及本次不分析的邻接接口**：
  - 上游数据写入：`data-collection` 的竞彩足球/篮球受注赛程采集接口（`POST /sporttery/football/schedule`、`POST /sporttery/basketball/schedule`）维护来源联赛表；本模块写接口 `POST /data-backend/relations/sporttery/competition`（[API-005](../API-005-create-competition-relations/interface-analysis.md)）写入 `r_sporttery_basic_data` 后，会改变本接口返回的 `matchStatus`（但不修改来源联赛 `update_time`）。
  - 同模块其他只读接口（另行独立分析）：`GET /data-backend/relations/sporttery/competition/candidates`（[API-002](../API-002-get-competition-candidates/interface-analysis.md)）、`GET /data-backend/relations/sporttery/competition/source-matches`（[API-003](../API-003-get-source-match-preview/interface-analysis.md)）、`GET /data-backend/relations/sporttery/competition/match-preview`（[API-004](../API-004-get-standard-match-preview/interface-analysis.md)）。
  - 兄弟模块非本接口范围：竞彩球队列表 `GET /data-backend/sporttery/team`（PBL-633）、传统标准化赛事列表 `GET /data-backend/m-competition`。

### 2.2 证据来源表

> 下表严格区分业务需求真值、接口/数据库契约、历史对照与静态实现观察；Java 源码仅用于核验当前实现现状与识别差异，不作为业务需求依据。

| 来源类型 | 来源文件与具体定位 | 本次用途与版本/状态 |
|---|---|---|
| 当前模块需求 | [父模块需求包](../../preanalysis/00-module-requirement-pack.md)（L1～L27、L43）；[赛事列表原文](../../MOD-11-03-01-赛事列表/00-module-requirement-pack.md)（L1～L27，对应第 13 轮 PRD L5534～L5561）；[RSU-001～RSU-007](../../preanalysis/02-sentence-test-point-map.md)（L111～L122） | 确定 3 项筛选条件、默认值、模糊忽略大小写口径、未删除约束、更新时间倒序、分页、重置/跳转边界及当前赛事摘要字段 |
| 当前 PRD 全文与 PBL | [第 13 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L54 类型错误、L5532～L5576、L6285～L6287 权限、L6328 性能）；[第 13 轮 PBL](../../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv)（`PBL-632`/`PBL-639`）；[适用共享条款](../../preanalysis/evidence/第13轮PRD-适用共享条款.md) | 确定权限边界与通用规则；第 15 轮 PRD 同名章节 L3397～L3448 已在预分析比对无可见行为变更，不升版 |
| 模块已确认结论 | [模块 Context Pack](../../preanalysis/01-context-pack.md)（L102、L116～L118）；[模块问题清单](../../preanalysis/03-clarification-questions.md)（`Q-001`/`Q-002`/`Q-008` answered、`Q-004`/`Q-009` out-of-scope）；[赛事列表原型记录](../../preanalysis/evidence/原型-赛事列表.md) | 锁定 `Q-001` 来源物理删除口径，排除原型“羽毛球”样例，界定 UI 交互边界 |
| 接口契约（OpenAPI & 设计 & 错误码） | [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`#/paths/~1sporttery~1competition/get`、`CommonResultPageableSportteryCompetitionPageItem`、`SportteryCompetitionPageItem`）；[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`#/paths/~1data-backend~1sporttery~1competition/get`）；[竞彩管理详细设计](../../../../../global/source-materials/api-docs/竞彩管理详细设计文档.md)（§4、§5.1、§6.1、§6.2）；[Vegas2.0 错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)（L25～L36、L113、L116） | 确定 6 个参数类型/约束、分页响应与 `meta` 结构、错误码 `0`/`2`/`31`/`32`/`400`/`500`/`1002`/`1005` 及 BFF 空格过滤声明 |
| 数据库设计、DDL 与实库核验 | [第 13 轮数据库设计与权限变更](../../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md)（L988～L1000、L1145 `#148`）；[DDL 快照 2026-10-26](../../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql)（`sporttery_football_league` L4949、`sporttery_basketball_league` L3460、`r_sporttery_basic_data` L3074、`toto_dict` L1439、`toto_permission` L4452）；[实库结构探查工具](../../../../../tools/db_schema/db_inspect.py)（2026-12-02 核验 `test2_newgoal` 表结构与 `toto_dict`）；[MOD-15 系统权限分析](../../../../MOD-15-系统权限/01-迭代深度分析报告.md)（L157～L162、L223）；[追溯矩阵](../../../../../global/source-materials/analysis-docs/竞猜赛事运营系统-表模块接口追溯矩阵.md)（L166） | 实库核实来源联赛表已补齐 `select_sort_order`、无删除列、字典表 `toto_dict` `league_sport_id` 15 项映射及 `#148` URL 绑定 |
| 历史对照 | [第 12 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-12轮冲刺.md)；[项目全局上下文](../../../../../global/project-context.md)（§2.2、§3.2、§5.2） | 确认第 12 轮无竞彩赛事管理，本接口为第 13 轮全新接口（模块无 `reference-analysis/` 目录） |
| 实现观察（仅现状核验，`babc2a910`） | [SportteryCompetitionController](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/sporttery/SportteryCompetitionController.java)（L53～L62）；[SportteryCompetitionService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/sporttery/SportteryCompetitionService.java)（L109～L161、L381～L386、L452～L489）；[SportteryCompetitionPageItem](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/sporttery/SportteryCompetitionPageItem.java)；[CommonResultPageable](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/CommonResultPageable.java)；[RSportteryBasicDataRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/RSportteryBasicDataRepository.java)（L19～L20）；[SportteryFootballLeagueEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/SportteryFootballLeagueEntity.java)；[SportteryBasketballLeagueEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/SportteryBasketballLeagueEntity.java)；[LeagueSport](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/LeagueSport.java)；[TotoDictConstant](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/constant/TotoDictConstant.java)；[UnifiedExceptionHandler](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/UnifiedExceptionHandler.java)；[CommonConfigBeans](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/config/CommonConfigBeans.java)（L79～L158、L213～L275）；[ProxyController](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java)（L61、L208、L272～L276、L406～L451）；[TrimRequestWrapper](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/filter/TrimRequestWrapper.java)（L38～L66、L135～L158） | 核实参数校验顺序、内存筛选排序分页逻辑、`String.strip()` 与 BFF query trim 行为、日期序列化与异常封装 |

### 2.3 复用与接口专属辅助产物

- **复用模块级 Context Card**：[FC-001 候选联动和页面状态](../../preanalysis/context-cards/FC-001-候选联动和页面状态.md) 已覆盖主列表筛选/默认/匹配页摘要上下文，不新建接口级 `AFC`。
- **复用模块级 Data Closure**：[DC-001 赛事列表与来源匹配状态](../../preanalysis/data-closures/DC-001-数据闭包.md)（状态 `test-point-ready`）已完整覆盖 `sporttery_football_league` / `sporttery_basketball_league` 到 `r_sporttery_basic_data` 的表角色、连接谓词、隔离边界、数据画像与清理策略，直接复用，不新建重复的 `ADC`。
- **接口问题清单**：[API-001 问题确认清单](./clarification-questions.md)（当前无接口专属待确认问题）。

---

## 3. 请求与接口契约

### 3.1 外部 BFF 路由与内部 Operation 差异

| 维度 | 管理端外部入口（`data-bff`） | 内部服务入口（`data-backend`） |
|---|---|---|
| HTTP 方法与路径 | `GET /data-backend/sporttery/competition` | `GET /sporttery/competition` |
| 网关认证与权限 | 校验管理端登录 Session（`code=1002`）与权限 `#148`（`jcxxgl:jcssgl:query`，`code=1005`） | 无网关鉴权与账号读取；业务不消费 `x-login-user` |
| Query 空格处理 | `TrimRequestWrapper`（非精确 `Content-Type: application/json` 时）仅对每个 query 参数数组的首元素 `values[0]` 做 Java `String.trim()`（ASCII `<= \u0020`）；纯空白参数在 `buildQueryString()` 仍重建为 `key=` 转发给后端；同名参数重复传值时（如 `?queryString=%20A%20&queryString=%20B%20`）仅首元素去空白且 Spring MVC 对字符串按逗号拼接、对整型报 `400`；若客户端带精确 `Content-Type: application/json` 则跳过 query trim | 数值型 `@RequestParam` 空串 `""` 由 Spring MVC 绑定为 `null`；`queryString` 由 `normalize()` 执行 Java `String.strip()`（同时裁剪 ASCII 空白与全角空格 `\u3000`，不裁剪 `\u00A0`） |
| 框架 4xx/5xx 封装 | `CommonConfigBeans` 捕获下游非 2xx 抛 `APIClientInvokeException`，`ProxyController` 统一转为 **HTTP 200**、`{code: 400/500, message: "...\non \"data-bff\" invoke ...", data: null}`（无 `meta`） | 直接返回 Spring Boot `DefaultErrorAttributes`（HTTP 400/500，`{code: 400/500, message, data: null}`，无 `meta`） |
| 操作日志 | `mirrorRestGet` 无 `@OperationLog`，不写 `toto_operation_record` | 不写 `toto_operation_record` |

### 3.2 查询参数契约

全部 6 个参数位于 `query`，OpenAPI 均标注 `required: false`，Controller 均为 `@RequestParam(required = false)`。

| 参数名 | OpenAPI 类型 | 必填 / 默认 / null / 空串语义 | 业务含义与允许取值 | 边界与实现观察 |
|---|---|---|---|---|
| `sportId` | `integer(int32)` | 选填（但传入 `sportteryLeagueId` 时**必填**）；缺失或 `sportId=` 绑定为 `null`（查全部：足球 + 篮球） | 运动项目 ID：`1` 足球、`2` 篮球。对应 PRD 下拉「全部/足球/篮球」 | 非 `1`/`2` 的整数（如 `0`、`-1`、`3`、`8` 羽毛球等公共 `LeagueSport` 其他枚举值）一律拒绝，返回 `code=2`；非整数或 int32 溢出触发框架 `MethodArgumentTypeMismatchException`（`code=400`） |
| `sportteryLeagueId` | `integer(int64)` | 选填；缺失或空串为 `null`（不按 ID 过滤） | 竞彩来源赛事 ID，用于定位单条来源赛事（含匹配页顶部当前赛事摘要 `RSU-007`） | 传入时须同时提供合法 `sportId` 且值 `> 0`；`<= 0`（如 `0`、`-1`）报 `code=2`；合法但表内不存在时返回空列表 `data=[]`、`meta={totalPages:0, totalElements:0}`，不报错 |
| `matchStatus` | `integer(int32)` | 选填；缺失或空串为 `null`（全部，不过滤） | 当前竞彩赛事匹配状态：`0` 未匹配、`1` 已匹配。对应 PRD 下拉「全部/未匹配/已匹配」 | 非 `0`/`1` 的整数（如 `-1`、`2`）返回 `code=2`；非整数触发框架 `400` |
| `queryString` | `string` | 选填；缺失、`""` 或去除首尾空白后为空时**不筛选** | 赛事名称关键词，从来源 `league_name`（简称）与 `league_full_name`（全称）模糊包含匹配（OR），忽略英文大小写 | 无最小字符宽度限制（与候选接口 `API-002` 不同）；后端在 Java 内存使用 `String.contains` 匹配，SQL 通配符 `%`/`_`/`!` 均按普通字面字符匹配；不截断长度；注意 `\u00A0` 不被 `String.strip()` 清除，作为普通字符参与包含匹配 |
| `page` | `integer(int32)` | 选填；缺失或空串默认 `1` | 1-based 页码（第 1 页起） | `< 1`（如 `0`、`-1`）返回 `code=2`；大于 `totalPages`（含 `Integer.MAX_VALUE`）不越界也不报错，返回 `code=0`、`data=[]` 及真实 `meta`；非整数触发框架 `400` |
| `size` | `integer(int32)` | 选填；缺失或空串默认 `10` | 每页条数，允许范围 `1～100` | `< 1` 或 `> 100`（如 `0`、`-1`、`101`）返回 `code=2`；非整数触发框架 `400` |

- **跨字段约束**：当 `sportteryLeagueId != null` 时，`sportId` 不得为空（因为足球、篮球来源表独立且 ID 域隔离）。若同时传了非法 `sportId` 与 `sportteryLeagueId`，实现先校验 `sportId` 合法性。
- **额外未知 query 参数**：Spring MVC 忽略未绑定的 query 参数。

### 3.3 校验顺序与错误响应矩阵

OpenAPI 仅在 description 中声明“参数或业务校验失败返回错误码 2；未预期服务异常返回错误码 31”，未单独建错误响应 schema。以下分层列出框架绑定错误与服务业务校验错误（PRD 与 OpenAPI 未规定多参数同时非法时的报错优先级，以下顺序源自 `SportteryCompetitionService.listCompetitions` L112～L127 实现观察）：

1. **框架参数绑定层**：任一整型参数传非数字、浮点或数值溢出（如 `sportId=abc`、`page=1.5`、`sportteryLeagueId=99999999999999999999`）触发 Spring `MethodArgumentTypeMismatchException`（不被 `UnifiedExceptionHandler` 捕获）。
2. **Service 业务校验层**（依次执行，遇错即返回 `code=2`）：
   1. `validateOptionalSport(sportId)`
   2. 若 `sportteryLeagueId != null`：`validateRequiredSport(sportId)` → `validateLeagueId(sportteryLeagueId)`
   3. `matchStatus` 范围校验（仅 `0`/`1`）
   4. `page >= 1`
   5. `1 <= size <= 100`

| 类别 | 触发条件 | HTTP 状态（BFF / 直连） | 业务 `code` | `message`（契约/实码口径） | `data` / `meta` | 依据性质 |
|---|---|---|---|---|---|---|
| 网关认证/权限 | 未登录/失效；或缺少权限 `#148`（`jcxxgl:jcssgl:query`） | 200 / 不适用 | `1002` / `1005` | `检测到长时间未进行操作，登录失效，请重新登录` / `无访问权限` | `data: null`（无 `meta`） | 错误码文档 + BFF 实码（归属统一鉴权专项） |
| 框架绑定错误 | `sportId`/`sportteryLeagueId`/`matchStatus`/`page`/`size` 非合法整数或溢出 | 200（BFF 转换）/ 400 | `400` | Spring 类型转换错误消息（经 BFF 追加 `\non "data-bff" invoke "..."`） | `data: null`（无 `meta`） | PRD L54 + `CommonConfigBeans`/`ProxyController` 实码 |
| 业务校验 | `sportId` 非 `null` 且非 `1`/`2` | 200 / 200 | `2` | `sportId 仅支持 1（足球）或 2（篮球）` | `data: null`, `meta: null` | OpenAPI `code=2` + Service 实码 |
| 业务校验 | 传入 `sportteryLeagueId` 但 `sportId` 为空 | 200 / 200 | `2` | `sportId 不能为空` | `data: null`, `meta: null` | OpenAPI + Service 实码 |
| 业务校验 | 传入 `sportteryLeagueId <= 0` | 200 / 200 | `2` | `sportteryLeagueId 必须为正数` | `data: null`, `meta: null` | OpenAPI + Service 实码 |
| 业务校验 | `matchStatus` 非 `null` 且非 `0`/`1` | 200 / 200 | `2` | `matchStatus 仅支持 0 或 1` | `data: null`, `meta: null` | OpenAPI + Service 实码 |
| 业务校验 | `page < 1` | 200 / 200 | `2` | `page 不能小于 1` | `data: null`, `meta: null` | OpenAPI + Service 实码 |
| 业务校验 | `size < 1` 或 `size > 100` | 200 / 200 | `2` | `size 必须在 1 到 100 之间` | `data: null`, `meta: null` | OpenAPI + Service 实码 |
| 服务异常 | 后端查库或处理异常（如 DB 故障、实体列与库结构不匹配） | 200 / 200 | `31` | `服务异常\n<异常信息>` | `data: null`, `meta: null` | OpenAPI `code=31` + `CommonResultPageable.error` 实码 |
| 服务调用失败 | BFF 转发至 `data-backend` 发生 I/O/连接故障 | 200 / 不适用 | `32` | `服务调用失败\n...` | `data: null`（无 `meta`） | 错误码文档 + BFF 实码 |

---

## 4. 业务规则与数据处理流程

### 4.1 端到端处理流程图

```mermaid
flowchart TD
    A["客户端 GET /data-backend/sporttery/competition"] --> B["BFF 统一鉴权 (#148) + TrimRequestWrapper"]
    B --> C["ProxyController 转发 GET /sporttery/competition"]
    C --> D{"Spring Query 参数绑定通过?"}
    D -- "否" --> E1["后端 HTTP 400 → BFF 转为 HTTP 200 code=400"]
    D -- "是" --> F{"Service 参数校验 (sportId/leagueId/matchStatus/page/size)?"}
    F -- "否" --> E2["返回 HTTP 200 code=2, data=null, meta=null"]
    F -- "是" --> G["normalize(queryString) 去首尾空白"]
    G --> H{"按 sportId 路由分支"}
    H -- "null 或 1" --> H1["读取 sporttery_football_league 现存行 + 查 r_sporttery_basic_data(source_type=4, sport_id=1)"]
    H -- "null 或 2" --> H2["读取 sporttery_basketball_league 现存行 + 查 r_sporttery_basic_data(source_type=4, sport_id=2)"]
    H1 --> I["过滤 leagueId / 简称或全称忽略大小写包含 / matchStatus"]
    H2 --> I
    I --> J["合并结果并排序: updateTime DESC(null置后), sportteryLeagueId DESC, sportId ASC"]
    J --> K["计算 totalElements/totalPages 并按 (page, size) 切片"]
    K --> L["返回 HTTP 200 code=0, data=当前页列表, meta(totalPages/totalElements)"]
```

### 4.2 运动项目路由与数据源分支表

| 请求 `sportId` | 读取来源主表 | 关系表查询谓词（`r_sporttery_basic_data`） | 响应 `sportId` / `sportName` |
|---|---|---|---|
| `null`（全部） | `sporttery_football_league` **与** `sporttery_basketball_league` 分别读取后合并 | 分别按 `source_type=4 AND sport_id=1` 与 `source_type=4 AND sport_id=2` 批量查现存 `league_id` 集合 | 足球行：`1` / `"足球"`；篮球行：`2` / `"篮球"` |
| `1`（足球） | 仅 `sporttery_football_league` | `source_type=4 AND sport_id=1 AND sporttery_league_id IN (...)` | `1` / `"足球"` |
| `2`（篮球） | 仅 `sporttery_basketball_league` | `source_type=4 AND sport_id=2 AND sporttery_league_id IN (...)` | `2` / `"篮球"` |

### 4.3 核心数据路径与边界规则

1. **物理删除与残留关系隔离（已确认 `Q-001`）**：
   - 来源表 `sporttery_football_league`、`sporttery_basketball_league` 均无软删除字段，来源赛事删除为物理删除。
   - 查询严格以来源表**现存行**驱动，先读来源联赛再回查关系存在性；即使 `r_sporttery_basic_data` 存在指向已删 `sporttery_league_id` 的残留关系，也不会补出列表行或单条摘要。
2. **匹配状态派生与防扩增**：
   - 关系存在性严格限定 `source_type = 4` 且与当前分支 `sport_id` 一致；同号跨运动（足球 `league_id=100` vs 篮球 `league_id=100`）以及其他 `source_type`（1/2/3）均互不干扰。
   - 一条竞彩来源赛事可多选匹配多个标准化赛事，通过 `Set<Long> matchedLeagueIds` 去重判定存在性，因此多条关系只使 `matchStatus = 1`，**不会**导致列表出现重复行或 `totalElements` 虚增。
   - **实现观察（孤立关系边界）**：`findMatchedLeagueIds` 仅查询 `r_sporttery_basic_data`，不关联校验 `m_competition` 中对应 `manual_competition_id` 是否仍存在。若人工脏库导致存在指向缺失标准赛事的孤立关系，本接口仍返回 `matchStatus = 1`，而候选接口 `API-002` 回读不到该标准赛事（关联模块 `Q-002`，已收敛为实现观察）。
3. **名称筛选与大小写边界**：
   - 名称筛选为 `league_name` OR `league_full_name` 子串包含，忽略英文大小写（`Locale.ROOT`）；任一列为 `null` 不抛异常，仅检查非空列。
   - 筛选与 `sportId`、`sportteryLeagueId`、`matchStatus` 均为逻辑 `AND` 合取。
   - `queryString` 经 `String.strip()` 后为空字符串时不施加名称过滤（包含全角空格 `\u3000` 组成的纯空白）；但 Java `String.strip()` 不去除不间断空格 `\u00A0`。
   - 因筛选在 Java 内存执行 `String.contains`，SQL 通配符 `%`、`_`、`!` 不会产生通配扩展。
4. **排序、时间精度与分页边界**：
   - 排序键：`updateTime DESC`（`Comparator.nullsLast(Comparator.reverseOrder())`）→ `sportteryLeagueId DESC` → `sportId ASC`（2026-12-18 需求排序优化：原 PRD 仅规定“按更新时间倒序排列”，现明确更新时间为第一键、`league_id` 倒序为第二键、运动项目正序为第三键；`1-based` 分页默认 `page=1`、`size=10`、`size 1～100` 等按 OpenAPI 补齐，`null` 置后属实现观察）。
   - `updateTime` 来自来源联赛表 `sporttery_*_league.update_time`（MySQL `datetime` 秒级精度，北京时间写入）；执行匹配写接口 `API-005` 只写 `r_sporttery_basic_data`，**不会**更新来源联赛 `update_time`。
   - `totalElements` 为筛选后合并全集条数，`totalPages = total == 0 ? 0 : ceil(total / size)`；页码越界（`startOffset >= total`）返回空数组 `[]` 且 `meta` 保持真实总数与总页数。
5. **字典表 `toto_dict` 核对**：
   - 2026-12-02 通过 `tools/db_schema/db_inspect.py dict league_sport_id` 实库核验确认，`toto_dict` 存在 `dict_key = 'league_sport_id'`（15 项，含 `1=足球`、`2=篮球`；对应 `TotoDictConstant.LEAGUE_SPORT_ID`，为后端 `BDBatchService`/`RSeasonTeamService` 实际使用的运动项目字典键，而 `TotoDictConstant.SPORT_ID` 未在查询逻辑中使用）。当前 Service 代码直接硬编码 `"足球"` / `"篮球"`，未查字典表；下游自动化设计可优先从 `toto_dict`（`dict_key='league_sport_id'`，限定 `1/2`）获取权威映射，避免硬编码。
   - `matchStatus`（`0` 未匹配 / `1` 已匹配）与 `source_type=4` 在本地文档中未见对应 `toto_dict` 专用 `dict_key`。

---

## 5. 响应字段与结果分支

### 5.1 响应结构（`CommonResultPageable<SportteryCompetitionPageItem>`）

| 层级与字段 | OpenAPI 类型 | 业务含义与来源映射 | nullable / 条件语义 |
|---|---|---|---|
| `code` | `integer(int32)` | `0` 成功；`2` 参数/业务校验失败；`400` 框架参数绑定失败；`31`/`32`/`500` 服务异常；`1002`/`1005` 网关认证/权限拦截 | 非空 |
| `message` | `string` | 成功固定 `"OK"`；失败为错误文案或“错误描述 + `\n` + 系统/调用链信息” | 非空 |
| `data` | `array<SportteryCompetitionPageItem>` | 当前页竞彩赛事列表 | 成功时必为数组（无数据或页越界时为 `[]`）；错误时为 `null` |
| `meta` | `object` | 分页元数据，成功时包含 `totalPages`（`int`）与 `totalElements`（`long`） | 成功时必为对象（空结果时 `{totalPages: 0, totalElements: 0}`）；Service 错误时为 `null`；框架 400 / BFF 错误时不含 `meta` 键 |
| `data[].sportId` | `integer(int32)` | 运动项目 ID：`1` 足球、`2` 篮球 | 非空 |
| `data[].sportName` | `string` | 运动项目中文名：`"足球"` 或 `"篮球"` | 非空 |
| `data[].sportteryLeagueId` | `integer(int64)` | 来源联赛主键 `sporttery_*_league.league_id` | 非空 |
| `data[].leagueName` | `string` | 来源联赛简称 `sporttery_*_league.league_name` | 可空（`null` 显式序列化，不转 `""`） |
| `data[].leagueFullName` | `string` | 来源联赛全称 `sporttery_*_league.league_full_name` | 可空（`null` 显式序列化，不转 `""`） |
| `data[].matchStatus` | `integer(int32)` | 当前来源赛事匹配状态：`0` 未匹配、`1` 已匹配（接口仅返数值，不返中文文案） | 非空 |
| `data[].updateTime` | `string(date-time)` | 来源联赛更新时间 `sporttery_*_league.update_time`；**实际 JSON 格式为 `"yyyy-MM-dd HH:mm:ss"`**（`CommonConfigBeans` 统一配置） | DDL 为 `NOT NULL`；若脏数据为 `null` 则序列化为 `null` 且排序置后 |

### 5.2 结果分支

1. **成功有结果**：HTTP 200，`code=0`，`message="OK"`，`data=[...]`（1～`size` 条），`meta={"totalPages": >=1, "totalElements": >=1}`。
2. **成功空结果（筛选无命中 / 指定 `sportteryLeagueId` 不存在）**：HTTP 200，`code=0`，`message="OK"`，`data=[]`，`meta={"totalPages": 0, "totalElements": 0}`。注意：指定不存在的 `sportteryLeagueId` 返回空数组而非报错，也不能被解释为“未匹配”。
3. **成功空页（页码超出总页数）**：HTTP 200，`code=0`，`message="OK"`，`data=[]`，`meta={"totalPages": T, "totalElements": N}`（其中 `T >= 1`、`N >= 1`）。
4. **业务校验失败**：HTTP 200，`code=2`，`message="<具体校验文案>"`，`data=null`，`meta=null`。
5. **框架绑定错误 / 服务异常**：见第 3.3 节错误响应矩阵；注意框架 400 与 BFF `APIClientInvokeException` 转换后的响应为 `CommonResult` 形态，不含 `meta` 键。

---

## 6. 职责边界与副作用

### 6.1 职责划分

| 归属层 | 职责范围 | 是否属本接口单接口测试重点 |
|---|---|---|
| 本接口（后端 + BFF 代理契约） | 参数校验与跨字段约束、足球/篮球双表路由合并、来源物理删除可见性、关系存在性去重判定、忽略大小写模糊筛选、多级稳定排序、1-based 分页与 `meta` 计算 | **是** |
| 统一网关鉴权 / 权限层 | 登录态拦截（`code=1002`）与 `#148 jcxxgl:jcssgl:query` 菜单/URL 权限拦截（`toto_permission.urls` → `code=1005`） | **否**（归属统一鉴权与 `MOD-15` 权限专项测试，不作为单接口业务规则展开） |
| 前端 UI / 交互层 | 下拉框默认选项与文案映射（0→未匹配、1→已匹配）、【重置】仅重置表单不触发查询（`RSU-005`）、点击【匹配】跳转匹配页与传参（`RSU-006`）、返回后保留原查询结果（`RSU-017`）、首次进入是否自动查询（`Q-004`）、非复杂页面 2 秒性能指标（`Q-009`） | **否**（归属前端功能/性能测试） |
| 相邻接口 | 匹配页候选（`API-002`）、竞彩赛程预览（`API-003`）、标准比赛预览（`API-004`）、批量匹配写入（`API-005`） | 仅在验证 `API-005` 写入后本接口 `matchStatus` 刷新与 `updateTime` 不变时做交叉核验 |

### 6.2 读写副作用与重复调用

- **纯只读无副作用**：仅读取 `sporttery_football_league`、`sporttery_basketball_league` 与 `r_sporttery_basic_data`，不写业务表、不写 Envers 审计表、不写 `toto_operation_record`。
- **重复调用语义**：天然幂等（在无并发采集或匹配写入时，重复请求返回一致结果）。

---

## 7. 来源差异、假设与待确认问题

### 7.1 来源差异、实现风险与未实测假设

| 维度 | 事实/依据 | 差异或风险说明 | 对测试的影响 |
|---|---|---|---|
| PRD 原型 vs PRD 正文 | PRD L5549 限定「全部、足球、篮球」；原型图含“羽毛球”样例 | 公共枚举 `LeagueSport` 含羽毛球（`8`）等 15 项，但本接口严格拒绝非 `1`/`2` 的 `sportId` | 必须以 PRD 正文为准，测试传 `sportId=8` 等公共枚举值应返回 `code=2` |
| OpenAPI vs 实际日期格式 | OpenAPI `SportteryCompetitionPageItem.updateTime` 标 `format: date-time` | `CommonConfigBeans` 配置 Jackson 序列化为 `"yyyy-MM-dd HH:mm:ss"`（空格分隔、无时区） | 断言时间格式以实际后端统一格式 `yyyy-MM-dd HH:mm:ss` 为准，不机械套用 RFC 3339 `T`/`Z` 校验 |
| OpenAPI 可空建模 vs 实际序列化 | OpenAPI 3.1 `SportteryCompetitionPageItem` 未声明 `required` 与 `null` 类型，仅在 DTO 注释标“可空” | Jackson 默认显式输出 `"leagueName": null`、`"leagueFullName": null` | 按业务可空语义断言显式 `null`，不将 `null` 混同为 `""` 或缺键 |
| 权限码文档笔误 | 13 轮数据库设计 L1145 与 `MOD-15` 实库核验均为 `#148 jcxxgl:jcssgl:query` | 追溯矩阵 L166 笔误写为 `jcxxgl:jcssgl:get` | 以实库及 DB 设计 `jcxxgl:jcssgl:query` 为准；另据 `MOD-15` L213，截至 2026-10-27 该权限尚未默认绑定到任何角色，环境准备须确认角色已授权且重登生效 |
| 实体列 vs 实库结构核验（实现观察） | `SportteryFootballLeagueEntity` / `SportteryBasketballLeagueEntity` 映射了 `select_sort_order` 列 | 2026-10-26 DDL 快照曾无 `select_sort_order` 列；2026-12-02 通过 `tools/db_schema/db_inspect.py` 实库核验确认 `test2_newgoal` 两张来源联赛表均已补齐 `select_sort_order` 列 | 原快照漂移风险已实库核验消除 |
| 全表内存筛选分页（实现观察） | `listCompetitions` 对来源联赛表执行 `findAll()` 后在内存过滤、排序、切片 | 当数据量较小时无异常，但接口未下推 SQL 条件与分页 | 属非功能/架构观察，不改变功能预期 |
| 孤立关系对 `matchStatus` 的影响 | `listCompetitions` 仅查 `r_sporttery_basic_data` 存在性 | 若人工脏关系指向已不存在的标准赛事，列表仍标 `matchStatus=1`，但候选接口 `API-002` 不展示该标准赛事 | 仅作实现观察（`Q-002` 已收敛）；正常有效关系无此分歧 |
| 未实测假设 | 本次为静态文档与源码 `babc2a910` 分析 | 未直连运行接口实测 HTTP 响应与 BFF `TrimRequestWrapper` 空白 query 转发（`sporttery_*_league` 缺 `select_sort_order` 疑点已于 2026-12-02 实库核验消除） | 留待后续自动化设计/执行阶段验证 HTTP 行为 |
| 排序规则需求变更 vs 本地源码滞后（2026-12-18） | 2026-12-18 需求将同时间次级排序优化为 `updateTime DESC -> sportteryLeagueId DESC -> sportId ASC` | 本地后端 `SportteryCompetitionService.listCompetitions` L145 仍为 `updateTime DESC -> sportId ASC -> sportteryLeagueId ASC`（`babc2a910`） | 自动化 Oracle 与用例严格按最新需求排序规则断言；联调回归前须确认后端同步合入排序改造 |

### 7.2 待确认问题

- **本接口专属待确认问题**：当前无待确认问题，详见 [API-001 问题确认清单](./clarification-questions.md)。
- **引用的模块级问题**（不重复登记，且均不阻塞本接口测试方案）：
  - [模块 Q-001](../../preanalysis/03-clarification-questions.md)（`answered`）：已确认竞彩来源赛事物理删除。
  - [模块 Q-002](../../preanalysis/03-clarification-questions.md)（`answered`）：已核对收敛：`m_competition` 无软删除或失效字段，孤立脏关系差异仅作实现观察。
  - [模块 Q-008](../../preanalysis/03-clarification-questions.md)（`answered`）：权限 `#148` 契约已闭合，测试账号绑定与重登留待执行准备阶段核验。
  - [模块 Q-004](../../preanalysis/03-clarification-questions.md) / [Q-009](../../preanalysis/03-clarification-questions.md)（`out-of-scope`）：首次自动查/辅助页面微交互已转执行准备，非复杂页面 2 秒响应归全平台通用非功能兜底，均不阻塞本接口契约。

---

## 8. 测试方案交接

- **可交接的核心行为基线**：参数校验与跨字段规则（`sportId` 1/2/空与非 1/2 公共枚举拒绝、`sportteryLeagueId` 依赖 `sportId` 且正数、`matchStatus` 0/1、`page >= 1`、`size` 1～100、框架 400 类型错误）→ 双运动合并与单运动隔离（含足球/篮球同 `league_id` 隔离）→ 匹配状态判定（无关系/单关系/多关系不扩增行、非 `source_type=4` 隔离、物理删除来源不因残留关系出现）→ 简称/全称 OR 模糊匹配（忽略英文大小写、首尾空白裁剪、SQL 通配符字面处理、无最小宽度限制）→ 排序稳定性（`updateTime DESC`、`null` 置后、`sportteryLeagueId DESC`、`sportId ASC`）→ 1-based 分页、`meta` 总数/总页数与越界空页 → 与 `API-005` 写后刷新状态且不改 `updateTime` 的联动。
- **可复用卡片与闭包**：[RSU-001～RSU-004、RSU-007](../../preanalysis/02-sentence-test-point-map.md)、[FC-001](../../preanalysis/context-cards/FC-001-候选联动和页面状态.md)、[DC-001](../../preanalysis/data-closures/DC-001-数据闭包.md)（`test-point-ready`）。
- **字典与资料缺口提示**：`sportName` 下游优先核对复用 `toto_dict`（`dict_key='league_sport_id'`，可用 `tools/db_schema/db_inspect.py dict league_sport_id` 核验）；`sporttery_*_league` 的 `select_sort_order` 列已于 2026-12-02 实库核验补齐（原 10-26 快照滞后），自动化阶段主要核验 `#148` 角色授权。
- **测试归属**：统一登录态（`1002`）与 `#148` URL 权限拦截（`1005`）归统一鉴权/权限专项；【重置】不刷新、行内【匹配】跳转与返回列表状态保留归前端功能测试。

分析状态：ready  
测试方案就绪：是，本接口全部核心查询、筛选、物理删除可见性、排序与分页业务口径均已明确，足以进入测试方案阶段。
