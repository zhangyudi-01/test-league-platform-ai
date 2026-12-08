# API-003 竞彩赛程预览查询接口分析

> operation：`GET /relations/sporttery/competition/source-matches` · `listSourceMatches_1`（Java 方法 `listSourceMatches`；管理端 BFF 代理路由：`GET /data-backend/relations/sporttery/competition/source-matches` · `mirrorRestGet_14`）  
> 分析状态：ready

## 1. 接口定位与结论摘要

本接口为第 13 轮冲刺（`PBL-632 竞彩赛事管理`）全新新增的管理端只读预览接口，用于支撑【基础信息管理 -> 竞彩赛事管理 -> 匹配赛事】（`MOD-11-03-02`）左侧「相关赛程」区域，返回当前所选竞彩来源赛事在当前时间前后各最多 5 场的竞彩来源赛程信息，供运营人员对照核验。

- **输入与输出**：接收 2 个必填 query 参数（`sportId`、`sportteryLeagueId`），不分页，返回 `CommonResult<List<SportterySourceMatchPreviewItem>>`（最多 10 条，无符合条件赛程时返回 `data: []`）。
- **核心业务口径**：
  - **严格来源域与运动分表隔离**：先校验 `sportId`（仅 `1` 足球、`2` 篮球）与 `sportteryLeagueId`（正数且存在于对应运动来源联赛表，物理删除后拒绝并报“竞彩赛事不存在”），再路由读取对应运动的来源赛程表（`sporttery_football_match` / `sporttery_basketball_match`）与来源球队表（`sporttery_football_team` / `sporttery_basketball_team`），不关联 `s_match` 或 `r_sporttery_basic_data`。
  - **前后双段 Top 5 时间窗口**：在请求开始时捕获一次 `Asia/Shanghai` 当前时刻 `now`；前段取 `match_time < now` 最近最多 5 场（按 `match_time DESC, match_id DESC`），后段取 `match_time >= now` 最早最多 5 场（按 `match_time ASC, match_id ASC`）；两端独立截断不互相借额，恰好等于 `now` 的赛程归入后段，`match_time IS NULL` 不入窗；两段合并后按 `matchTime ASC, matchId ASC` 返回。
  - **队名回退与容错**：主客队名称按同运动来源球队 ID 批量回填，优先取非空白 `team_full_name`，为空/纯空白时回退非空白 `team_name`，仍空或球队记录缺失时返回 `null`，不丢弃该赛程行；`leagueName` 直接取来源联赛 `league_name`（可空，不回退全称）。
  - **独立于销售状态与标准关联**：不按 `business_date`、`sell_status`、`s_match_id`、`if_change` 或匹配关系过滤；返回的 `matchId` 是竞彩官方 `int64` 比赛 ID，而非标准化 `s_match.match_id`。

---

## 2. 分析范围与依据

### 2.1 接口范围与调用边界

- **外部调用路径**：管理端前端及接口测试通过 `data-bff` 调用 `GET /data-backend/relations/sporttery/competition/source-matches`（`ProxyController.mirrorRestGet`，`data-bff-openapi.json` 中 `operationId: mirrorRestGet_14`）。
- **内部服务 operation**：`data-bff` 剥离 `/data-backend` 前缀转发至 `data-backend` 的 `GET /relations/sporttery/competition/source-matches`（`SportteryCompetitionController.listSourceMatches`，`data-backend-openapi.json` 因与竞彩球队控制器方法同名而导出 `operationId: listSourceMatches_1`）。
- **认证与权限上下文**：
  - 外部请求由统一网关层校验管理端登录 Session（`code=1002`）与菜单角色权限 `#148`（`jcxxgl:jcssgl:query`，`toto_permission.urls` 绑定本 GET 路径，无权返 `code=1005`）。本接口业务代码无数据级权限或账号/中心隔离校验。
  - `ProxyController.mirrorRestGet` 无 `@OperationLog`，本接口不写 `toto_operation_record`。
  - 本产物不记录任何 Cookie、Session、Token、密码或个人账号标识。
- **上下游及本次不分析的邻接接口**：
  - 上游写入：`data-collection` 足球/篮球受注赛程采集写入 `sporttery_*_league`、`sporttery_*_match`、`sporttery_*_team`。
  - 同页邻接只读接口：来源摘要/列表 `GET /data-backend/sporttery/competition`（[API-001](../API-001-get-competition-list/interface-analysis.md)）、标准候选 `GET /data-backend/relations/sporttery/competition/candidates`（[API-002](../API-002-get-competition-candidates/interface-analysis.md)）、标准比赛预览 `GET /data-backend/relations/sporttery/competition/match-preview`（[API-004](../API-004-get-standard-match-preview/interface-analysis.md)，**注意两次预览各自独立捕获时间截点且属不同数据域**）。
  - 同页写入接口：`POST /data-backend/relations/sporttery/competition`（[API-005](../API-005-create-competition-relations/interface-analysis.md)），写入关系不影响本接口预览数据。
  - 兄弟模块非本接口范围：竞彩球队赛程预览 `GET /data-backend/relations/sporttery/team/source-matches`（PBL-633，按主客队 ID 查而非 `league_id`）。

### 2.2 证据来源表

> 下表严格区分业务需求真值、接口/数据库契约、历史对照与静态实现观察；Java 源码仅用于核验当前实现现状与识别差异，不作为业务需求依据。

| 来源类型 | 来源文件与具体定位 | 本次用途与版本/状态 |
|---|---|---|
| 当前模块需求 | [父模块需求包](../../preanalysis/00-module-requirement-pack.md)（L45）；[匹配赛事原文](../../MOD-11-03-02-匹配赛事/00-module-requirement-pack.md)（L17，对应第 13 轮 PRD L5578）；[RSU-008](../../preanalysis/02-sentence-test-point-map.md)（L123） | 确定左侧相关赛程对象、当前时间前后各 5 场窗口与按开赛时间正序排列 |
| 当前 PRD 全文与 PBL | [第 13 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L54 类型错误、L5578、L6285～L6287 权限）；[第 13 轮 PBL](../../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv)（`PBL-632`/`PBL-639`） | 确定需求背景与权限归属；第 15 轮 PRD 同名章节无可见行为变更 |
| 模块已确认结论 | [模块 Context Pack](../../preanalysis/01-context-pack.md)（L103、L116）；[模块问题清单](../../preanalysis/03-clarification-questions.md)（`Q-001`/`Q-005`/`Q-008` answered、`Q-004`/`Q-009` out-of-scope）；[匹配页原型记录](../../preanalysis/evidence/原型-匹配赛事.md) | 锁定 `Q-001` 物理删除来源拒绝策略、双域隔离边界及原型参考列（赛事简称、开赛时间、主队全称、客队全称） |
| 接口契约（OpenAPI & 设计 & 错误码） | [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`#/paths/~1relations~1sporttery~1competition~1source-matches/get`、`CommonResultListSportterySourceMatchPreviewItem`、`SportterySourceMatchPreviewItem`）；[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`#/paths/~1data-backend~1relations~1sporttery~1competition~1source-matches/get`）；[竞彩管理详细设计](../../../../../global/source-materials/api-docs/竞彩管理详细设计文档.md)（§4、§5.1、§6.1、§6.2）；[Vegas2.0 错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)（L25～L36、L113、L116） | 确定路径、参数、上海时区截点、两段 Top 5 语义、响应 schema 与错误码 |
| 数据库设计、DDL 与实库核验 | [第 13 轮数据库设计与权限变更](../../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md)（L1145 `#148`）；[DDL 快照 2026-10-26](../../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql)（`sporttery_football_league` L4949、`sporttery_basketball_league` L3460、`sporttery_football_match` L1656、`sporttery_basketball_match` L2033、`sporttery_football_team` L1422、`sporttery_basketball_team` L1806）；[实库结构探查工具](../../../../../tools/db_schema/db_inspect.py)（2026-12-02 核验 `test2_newgoal` 六张来源表结构）；[MOD-15 系统权限分析](../../../../MOD-15-系统权限/01-迭代深度分析报告.md)（L161、L223） | 实库核实六张来源表的字段类型/补齐列、索引（`idx_league_id`）、无软删除列及 `#148` 绑定 |
| 历史对照 | [第 12 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-12轮冲刺.md) | 确认第 12 轮无本接口，为第 13 轮全新接口（模块无 `reference-analysis/` 目录） |
| 实现观察（仅现状核验，`babc2a910`） | [SportteryCompetitionController](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/sporttery/SportteryCompetitionController.java)（L99～L104）；[SportteryCompetitionService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/sporttery/SportteryCompetitionService.java)（L220～L237、L347～L366、L437～L475、L501～L527）；[SportterySourceMatchPreviewItem](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/sporttery/SportterySourceMatchPreviewItem.java)；[SportteryFootballMatchRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SportteryFootballMatchRepository.java)（L74～L79）；[SportteryBasketballMatchRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SportteryBasketballMatchRepository.java)（L72～L77）；[SportteryFootballMatchEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/SportteryFootballMatchEntity.java)；[SportteryBasketballMatchEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/SportteryBasketballMatchEntity.java)；[SportteryFootballTeamEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/SportteryFootballTeamEntity.java)；[SportteryBasketballTeamEntity](../../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/SportteryBasketballTeamEntity.java)；[CommonConfigBeans](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/config/CommonConfigBeans.java)（L79～L158、L213～L275）；[ProxyController](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java)（L63、L210、L406～L451） | 核实上海时区截点、两段 JPQL 衍生方法、队名 `firstNonBlank` 回退、`leagueName` 透传、合并排序与实体列漂移 |

### 2.3 复用与接口专属辅助产物

- **复用模块级 Context Card**：[FC-003 双预览和比赛状态](../../preanalysis/context-cards/FC-003-双预览和比赛状态.md) 已覆盖双侧预览口径与边界，不新建 `AFC`。
- **复用模块级 Data Closure**：[DC-003 竞彩赛程预览](../../preanalysis/data-closures/DC-003-竞彩赛程预览.md)（状态 `test-point-ready`）已完整覆盖来源联赛 → 来源赛程 → 来源球队的表角色、连接谓词、双段 Top 5 与准备/清理策略，直接复用，不新建重复的 `ADC`。
- **接口问题清单**：[API-003 问题确认清单](./clarification-questions.md)（当前无接口专属待确认问题）。

---

## 3. 请求与接口契约

### 3.1 外部 BFF 路由与内部 Operation 差异

| 维度 | 管理端外部入口（`data-bff`） | 内部服务入口（`data-backend`） |
|---|---|---|
| HTTP 方法与路径 | `GET /data-backend/relations/sporttery/competition/source-matches` | `GET /relations/sporttery/competition/source-matches` |
| 网关认证与权限 | 校验管理端登录 Session（`code=1002`）与权限 `#148`（`jcxxgl:jcssgl:query`，`code=1005`） | 无网关鉴权；不读取 `x-login-user` |
| Query 空格处理 | 非精确 `Content-Type: application/json` 时，`TrimRequestWrapper` 对 `values[0]` 去 ASCII 空格（纯空白重建为 `key=`） | 数值型 `@RequestParam` 收到空串 `""` 绑定为 `null`，由 Service 报 `code=2` |
| 框架 4xx/5xx 封装 | `ProxyController` 将下游 400/500 转为 **HTTP 200**、`{code: 400/500, message: "...\non \"data-bff\" invoke ...", data: null}` | 直接返回 HTTP 400/500、`{code: 400/500, message, data: null}` |
| 操作日志 | 不写 `toto_operation_record` | 不写 `toto_operation_record` |

### 3.2 查询参数契约

2 个参数位于 `query`；OpenAPI 导出为 `required: false`（因 `@RequestParam(required = false)`），但业务与 description 明确均为**业务必填**，缺失由 Service 返回 `code=2`。

| 参数名 | OpenAPI 类型 | 必填 / null / 空串语义 | 业务含义与允许取值 | 边界与实现观察 |
|---|---|---|---|---|
| `sportId` | `integer(int32)` | **业务必填**；缺失或 `sportId=` 为 `null` → `code=2` | 运动项目 ID，仅支持 `1`（足球）、`2`（篮球） | 非 `1`/`2` 的整数（含 `0`、`-1`、公共枚举其他运动）报 `code=2`；非整数或溢出触发框架 `400` |
| `sportteryLeagueId` | `integer(int64)` | **业务必填**；缺失或空串为 `null` → `code=2` | 竞彩来源赛事 ID，须为正数且在对应运动来源联赛表存在 | `<= 0` 报 `code=2`；表内不存在（含已物理删除或传错运动项目）报 `code=2`“竞彩赛事不存在”；存在但无赛程时返回 `code=0`、`data=[]`；非整数触发框架 `400` |

### 3.3 校验顺序与错误响应矩阵

校验顺序（仅源码实现观察，`SportteryCompetitionService.listSourceMatches` L224～L226；PRD 与 OpenAPI 未规定多参数同时非法时的报错优先级）：框架整型类型绑定 → `validateRequiredSport(sportId)` → `validateLeagueId(sportteryLeagueId)` → `findSourceLeague(sportId, sportteryLeagueId)`。

| 类别 | 触发条件 | HTTP 状态（BFF / 直连） | 业务 `code` | `message`（契约/实码口径） | `data` | 依据性质 |
|---|---|---|---|---|---|---|
| 网关认证/权限 | 未登录/失效；或缺少 `#148`（`jcxxgl:jcssgl:query`）权限 | 200 / 不适用 | `1002` / `1005` | `检测到长时间未进行操作，登录失效，请重新登录` / `无访问权限` | `null` | 错误码文档 + BFF 实码（归属统一鉴权专项） |
| 框架绑定错误 | `sportId` 或 `sportteryLeagueId` 非合法整数或溢出 | 200（BFF 转换）/ 400 | `400` | Spring 类型转换错误消息（经 BFF 附调用链后缀） | `null` | PRD L54 + `CommonConfigBeans`/`ProxyController` 实码 |
| 业务校验 | `sportId` 缺失或空串 | 200 / 200 | `2` | `sportId 不能为空` | `null` | OpenAPI `code=2` + Service 实码 |
| 业务校验 | `sportId` 非 `1`/`2` | 200 / 200 | `2` | `sportId 仅支持 1（足球）或 2（篮球）` | `null` | OpenAPI + Service 实码 |
| 业务校验 | `sportteryLeagueId` 缺失、空串或 `<= 0` | 200 / 200 | `2` | `sportteryLeagueId 必须为正数` | `null` | OpenAPI + Service 实码 |
| 业务校验 | 指定运动来源联赛表不存在该 `sportteryLeagueId` | 200 / 200 | `2` | `竞彩赛事不存在` | `null` | `Q-001` + Service 实码 |
| 服务异常 | 后端查库或处理异常（如实体列与库结构不匹配） | 200 / 200 | `31` | `服务异常\n<异常信息>` | `null` | OpenAPI `code=31` + `CommonResult.error` 实码 |
| 服务调用失败 | BFF 转发至 `data-backend` I/O 故障 | 200 / 不适用 | `32` | `服务调用失败\n...` | `null` | 错误码文档 + BFF 实码 |

---

## 4. 业务规则与数据处理流程

### 4.1 端到端处理流程图

```mermaid
flowchart TD
    A["客户端 GET /data-backend/relations/sporttery/competition/source-matches"] --> B["BFF 统一鉴权 (#148) + TrimRequestWrapper"]
    B --> C["ProxyController 转发 GET /relations/sporttery/competition/source-matches"]
    C --> D["请求开始捕获单次截点 now = LocalDateTime.now(Asia/Shanghai)"]
    D --> E{"参数绑定 & Service 校验 (sportId/leagueId/来源联赛存在)?"}
    E -- "绑定失败" --> E1["后端 HTTP 400 → BFF 转为 HTTP 200 code=400"]
    E -- "业务校验失败" --> E2["返回 HTTP 200 code=2, data=null"]
    E -- "通过" --> F{"按 sportId 路由足球/篮球分表"}
    F -- "sportId=1" --> G1["sporttery_football_match: 前段(早于 now Top5) + 后段(不早于 now Top5)"]
    F -- "sportId=2" --> G2["sporttery_basketball_match: 前段(早于 now Top5) + 后段(不早于 now Top5)"]
    G1 --> H1["按非空 home/awayTeamId 批量查 sporttery_football_team"]
    G2 --> H2["按非空 home/awayTeamId 批量查 sporttery_basketball_team"]
    H1 --> I["组装 DTO: leagueName取联赛简称, 队名全称优先/简称兜底"]
    H2 --> I
    I --> J["合并重排: matchTime ASC, matchId ASC"]
    J --> K["返回 HTTP 200 code=0, data=预览列表 (0~10条)"]
```

### 4.2 运动项目路由与表映射

| `sportId` | 来源联赛表（校验存在性 & 取 `leagueName`） | 来源赛程表（双段 Top 5） | 来源球队表（主客队名回填） |
|---|---|---|---|
| `1`（足球） | `sporttery_football_league` | `sporttery_football_match` | `sporttery_football_team` |
| `2`（篮球） | `sporttery_basketball_league` | `sporttery_basketball_match` | `sporttery_basketball_team` |

### 4.3 时间窗口、排序与字段组装规则

1. **单次截点与双段独立限量**（PRD 未写明时间截点、边界归属与同刻次序等细节，按 OpenAPI 传输契约补齐）：
   - 在请求进入方法时调用 `LocalDateTime.now(ZoneId.of("Asia/Shanghai"))` 捕获一次 `now`，前段与后段共用该截点，避免查询耗时跨秒导致重复或遗漏。
   - **前段（过去）**：`WHERE league_id = :leagueId AND match_time < :now ORDER BY match_time DESC, match_id DESC LIMIT 5`（取离当前最近的最多 5 场；同 `match_time` 优先保留 `match_id` 较大的记录）。
   - **后段（当前及未来）**：`WHERE league_id = :leagueId AND match_time >= :now ORDER BY match_time ASC, match_id ASC LIMIT 5`（取离当前最早的最多 5 场；同 `match_time` 优先保留 `match_id` 较小的记录）。
   - **截点归属与不借额**：`match_time == now` 归入后段；若某侧不足 5 场（如前段 1 场、后段 8 场），只返回 `1 + 5 = 6` 场，**不会**将一侧剩余额度借给另一侧。
   - **空时间排除**：SQL `< :now` 与 `>= :now` 自然排除 `match_time IS NULL` 的异常赛程行。
   - **无额外过滤**：不按 `business_date`、`sell_status`、`s_match_id`、`if_change` 或 `r_sporttery_basic_data` 过滤；无论当前来源赛事是否已匹配均可预览。
2. **合并排序**：
   - 两段结果合入同一列表后统一按 `matchTime ASC, matchId ASC` 升序排列，保证跨前/后段整体时间递增、同刻按官方比赛 ID 稳定排序。
3. **主客队名与赛事简称装配**：
   - `homeTeamName` / `awayTeamName`：主客队名全称优先、简称兜底及缺失返回 `null` 按原型/OpenAPI 补齐；源码 `firstNonBlank(team.getTeamFullName(), team.getTeamName())`（L524～L527）对非空白名称**不做首尾去空白裁剪**，且 Java `String.isBlank()` 将 `\u3000` 视为空白而 `\u00A0` 不视为空白，均属纯源码实现观察（非需求/OpenAPI 契约）。主客顺序原样取来源赛程 `home_team_id`/`away_team_id`，**不**受 `if_change` 交换。
   - `leagueName`：直接取 `findSourceLeague` 读到的 `sporttery_*_league.league_name`（无 `firstNonBlank` 回退逻辑，若源列为 `null` 或 `""` 原样返回）。
4. **字典表 `toto_dict` 核对**：
   - 本接口响应不包含状态/类型/项目中文描述映射字段；请求参数 `sportId` 对应 `toto_dict` `dict_key='league_sport_id'`（限定子集 `1/2`）。

---

## 5. 响应字段与结果分支

### 5.1 响应结构（`CommonResult<List<SportterySourceMatchPreviewItem>>`）

| 层级与字段 | OpenAPI 类型 | 业务含义与来源映射 | nullable / 条件语义 |
|---|---|---|---|
| `code` | `integer(int32)` | `0` 成功；`2` 参数/业务校验失败；`400` 框架绑定失败；`31`/`32`/`500` 服务异常；`1002`/`1005` 网关拦截 | 非空 |
| `message` | `string` | 成功固定 `"OK"`；失败为具体错误或系统信息 | 非空 |
| `data` | `array<SportterySourceMatchPreviewItem>` | 竞彩来源赛程预览列表（最多 10 条） | 成功时必为数组（无赛程为 `[]`）；失败时为 `null` |
| `data[].matchId` | `integer(int64)` | 竞彩官方比赛 ID（`sporttery_*_match.match_id`，非 `s_match.match_id`） | 非空 |
| `data[].matchNo` | `string` | 竞彩场次编号（如 `"周二301"`，`sporttery_*_match.match_no`） | 可空 |
| `data[].leagueName` | `string` | 来源赛事简称（`sporttery_*_league.league_name`） | 可空 |
| `data[].matchTime` | `string(date-time)` | 开赛时间（`sporttery_*_match.match_time`）；**实际 JSON 格式为 `"yyyy-MM-dd HH:mm:ss"`** | 窗内记录必非空（`match_time IS NULL` 已被排除） |
| `data[].homeTeamName` | `string` | 主队来源名称（`team_full_name` 优先，为空/纯空白时回退 `team_name`） | 可空（球队缺失或名称均空白时为 `null`） |
| `data[].awayTeamName` | `string` | 客队来源名称（同主队回退口径） | 可空（球队缺失或名称均空白时为 `null`） |

### 5.2 结果分支

1. **成功有结果**：HTTP 200，`code=0`，`message="OK"`，`data=[...]`（1～10 条，按 `matchTime ASC, matchId ASC` 排列）。
2. **成功空结果**：HTTP 200，`code=0`，`message="OK"`，`data=[]`——触发条件为：来源赛事合法存在，但对应赛程表无该 `league_id` 赛程或全部赛程 `match_time IS NULL`。**不得**与来源不存在（`code=2`）混同。
3. **业务校验失败**：HTTP 200，`code=2`，`message="<见第3.3节文案>"`，`data=null`。
4. **框架绑定错误 / 服务异常**：见第 3.3 节错误响应矩阵。

---

## 6. 职责边界与副作用

### 6.1 职责划分

| 归属层 | 职责范围 | 是否属本接口单接口测试重点 |
|---|---|---|
| 本接口（后端 + BFF 代理契约） | `sportId` 与 `sportteryLeagueId` 校验、来源存在性校验、足球/篮球双分表隔离、上海时区单截点前后各 Top 5 窗口（不借额、排除空时间）、同刻 ID 决胜、队名全称优先/简称回退/缺失容错与合并升序 | **是** |
| 统一网关鉴权 / 权限层 | 登录态拦截（`code=1002`）与 `#148 jcxxgl:jcssgl:query` 菜单/URL 权限拦截（`code=1005`） | **否**（归属统一鉴权与 `MOD-15` 权限专项测试） |
| 前端 UI / 交互层 | 进入匹配页时与候选接口并行加载的时机（`Q-004`）、前端时间显示格式、空赛程或空队名的页面占位样式（`Q-005`）、匹配成功后左侧赛程是否重拉、非复杂页面 2 秒性能指标（`Q-009`） | **否**（归属前端功能/性能测试） |
| 相邻接口 | 右侧标准比赛预览（`API-004`）、来源列表（`API-001`）、候选查询（`API-002`）、批量匹配（`API-005`） | 不假定本接口与 `API-004` 共享同一时刻截点或一一对应场次 |

### 6.2 读写副作用与重复调用

- **纯只读无副作用**：仅读取来源联赛、来源赛程、来源球队三类只读表，不写业务表、审计表或操作日志。
- **重复调用语义**：只读无副作用；注意两次请求各自独立捕获 `LocalDateTime.now(Asia/Shanghai)`，当有赛程开赛时间跨越两次请求间隔时，前后段边界可能随系统时钟自然滑动。

---

## 7. 来源差异、假设与待确认问题

### 7.1 来源差异、实现风险与未实测假设

| 维度 | 事实/依据 | 差异或风险说明 | 对测试的影响 |
|---|---|---|---|
| **OpenAPI `operationId` 后缀** | 后端 Java 方法名为 `listSourceMatches` | OpenAPI 因与竞彩球队控制器同名方法冲突而导出 `listSourceMatches_1` | 引用 OpenAPI 时使用精确路径 `/relations/sporttery/competition/source-matches` 与 `listSourceMatches_1`，避免与 `/team/source-matches` 混淆 |
| **日期序列化格式** | OpenAPI `matchTime` 标注 `format: date-time` | `CommonConfigBeans` 实际按 `"yyyy-MM-dd HH:mm:ss"` 输出 | 断言以 `"yyyy-MM-dd HH:mm:ss"` 为准 |
| **实体列 vs 实库结构核验（实现观察）** | `SportteryFootballMatchEntity`/`SportteryBasketballMatchEntity` 映射了 `pool_status`、`match_status`、`match_result_status`；联赛实体映射了 `select_sort_order`；球队实体 `length=128` | 2026-12-02 通过 `tools/db_schema/db_inspect.py` 实库核验：`pool_status`/`match_status`/`match_result_status` 与 `select_sort_order` 均已于 `test2_newgoal` 实库补齐（原 2026-10-26 快照滞后）；仅 `sporttery_football_team`/`sporttery_basketball_team` 仍为 `varchar(50)`/`varchar(100)` 与实体 `@Column(length=128)` 存在长度上限差异 | 赛程/联赛缺列风险已实库核验消除；球队长名边界仅按实库长度 50/100 约束理解 |
| **队名空白处理 vs 联赛简称处理（实现观察）** | `sourceTeamName` 经 `firstNonBlank` 把纯空白转为 `null` 并尝试回退简称 | `leagueName` 直接返回 `league.getLeagueName()`，纯空白或 `""` 不会转 `null`，也不回退 `league_full_name` | 断言 `leagueName` 与 `homeTeamName`/`awayTeamName` 空值行为时按各自实际语义区分 |
| **未实测假设** | 静态代码 `babc2a910` 分析 | 尚未实测运行服务时钟、MySQL 存储时区与 `Asia/Shanghai` 对齐情况（关联 `Q-005`） | 自动化执行阶段在目标环境验证时钟一致性 |

### 7.2 待确认问题

- **本接口专属待确认问题**：当前无待确认问题，详见 [API-003 问题确认清单](./clarification-questions.md)。
- **引用的模块级问题**（不重复登记，均不阻塞本接口测试方案）：
  - [模块 Q-001](../../preanalysis/03-clarification-questions.md)（`answered`）：来源物理删除后本接口拒绝并报“竞彩赛事不存在”。
  - [模块 Q-005](../../preanalysis/03-clarification-questions.md)（`answered`）：双段窗口口径已闭合，部署时钟/边界样本与 UI 空值占位已转入执行准备项。
  - [模块 Q-008](../../preanalysis/03-clarification-questions.md)（`answered`）：权限 `#148` 契约已闭合；[Q-004](../../preanalysis/03-clarification-questions.md) / [Q-009](../../preanalysis/03-clarification-questions.md)（`out-of-scope`）：均不阻塞本接口契约。

---

## 8. 测试方案交接

- **可交接的核心行为基线**：参数与存在性校验（`sportId` 1/2 及非法值、`sportteryLeagueId` 正数/不存在/跨运动同 ID 隔离、框架 400）→ 足球/篮球双表路由隔离 → 双段独立 Top 5 窗口（前后均超 5 场截断至 10 场、单侧不足不借额、`match_time == now` 归后段、同刻前段按 `match_id DESC`/后段按 `match_id ASC` 截选后再统一按 `matchTime ASC, matchId ASC` 合并、`match_time IS NULL` 排除、不按 `sell_status`/`business_date`/关系过滤）→ 队名映射（`team_full_name` 优先、全称空/纯空白回退 `team_name`、双空或球队行缺失返回 `null` 且不丢赛程、不受 `if_change` 翻转）→ 合法无赛程返回 `data: []`。
- **可复用卡片与闭包**：[RSU-008](../../preanalysis/02-sentence-test-point-map.md)、[FC-003](../../preanalysis/context-cards/FC-003-双预览和比赛状态.md)、[DC-003](../../preanalysis/data-closures/DC-003-竞彩赛程预览.md)（`test-point-ready`）。
- **测试归属**：统一登录态（`1002`）与 `#148` URL 权限（`1005`）归统一鉴权/权限专项；进入页面并行加载、前端日期显示样式与空值视觉占位归前端功能测试。

分析状态：ready  
测试方案就绪：是，本接口的来源路由、前后双段 Top 5 时间窗口、队名回退与空结果业务口径均已明确，足以进入测试方案阶段。
