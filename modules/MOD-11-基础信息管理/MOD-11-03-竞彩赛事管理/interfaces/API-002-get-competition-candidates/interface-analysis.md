# API-002 标准化赛事候选查询接口分析

> operation：`GET /relations/sporttery/competition/candidates` · `listCandidates`（管理端 BFF 代理路由：`GET /data-backend/relations/sporttery/competition/candidates` · `mirrorRestGet_52`）  
> 分析状态：ready（模块 `Q-002` 已核对收敛为 `answered`，候选并集、参数与字符宽度校验、去重与排序口径均已完备）

## 1. 接口定位与结论摘要

本接口为第 13 轮冲刺（`PBL-632 竞彩赛事管理`）全新新增的管理端只读接口，服务于【基础信息管理 -> 竞彩赛事管理 -> 匹配赛事】（`MOD-11-03-02`）右侧匹配区域的标准化赛事检索，返回当前竞彩来源赛事已关联的标准化赛事与按关键词命中的同运动标准化赛事的去重并集。

- **输入与输出**：接收 3 个必填 query 参数（`sportId`、`sportteryLeagueId`、`queryString`），不分页，返回 `CommonResult<List<SportteryCompetitionCandidateItem>>`（字段均投影自标准化赛事主表 `m_competition` 并附带相对于当前竞彩赛事的 `matchStatus`）。
- **核心业务口径**：
  - **路径权威性**：《竞彩管理详细设计文档》§6.1 曾写为 `/relations/sporttery/competition/manual-competitions`，但 OpenAPI、后端 Controller、BFF 代理路由与权限表 `#148` 均统一为 `/relations/sporttery/competition/candidates`，以实际契约 `/candidates` 为准。
  - **关键词必填与字符宽度门禁**：先校验运动项目（`1`/`2`）、来源赛事 ID 正数且存在于对应运动分表，再对 `queryString` 去除首尾空白；为空按 PRD L53/L5582 通用必填规则与既有已测老接口通用设计预期报 `code=2` **“赛事名称不能为空”**（⚠ 现行代码及由其 Javadoc 导出的 OpenAPI 返回 `输入框不可为空`，属已知实现偏差，详见 §7.1.1）；累计字符宽度 `< 2`（汉字 `[\u4E00-\u9FA5]` 与全角 `0xFF01～0xFF5E` 计 2，其他 UTF-16 字符计 1）在 PRD 未写明文案时按 OpenAPI 契约补齐为 `code=2`“输入框不可少于 2 个字符宽度”。
  - **并集、去重与隔离**：合并「当前来源已有关系（`source_type=4, sport_id, sporttery_league_id`）」与「当前运动项目 `m_competition` 中 `short_name_zh` / `name_zh` / `name_en` 忽略英文大小写字面包含命中的记录」，按 `competition_id` 去重；已有关系即使不命中关键词也必须返回且标 `matchStatus=1`；已被**其他**竞彩赛事关联的标准化赛事仍标记 `matchStatus=0`。
  - **排序与不分页**：按 `matchStatus` 降序（已匹配置顶）、`shortNameZh` 升序（`null` 置后）、`competitionId` 升序返回全部候选，不分页；无已有可读关系且无名称命中时返回 `code=0`、`data=[]`。
- **标准赛事有效性与脏数据边界（已收敛 `Q-002`）**：PRD L5586、详细设计 §6.2 与写接口 `matchCompetitions` L308 均强制候选与关联限定当前运动项目，且 `m_competition` DDL/实体无软删除或失效字段、传统【删除赛事】已在 PRD L4802 划除，故现存标准行即有效候选、标准行缺失时旧关系不返回（`DC-002` 已转为 `test-point-ready`、`RSU-010` 已解锁为 `captured`）。`listCandidates` L197 `findAllById` 未做二次 `sportId` 过滤仅属后端针对人工脏库数据的防御性实现观察，不阻断本接口测试方案。

---

## 2. 分析范围与依据

### 2.1 接口范围与调用边界

- **外部调用路径**：管理端前端及接口测试通过 `data-bff` 调用 `GET /data-backend/relations/sporttery/competition/candidates`（`ProxyController.mirrorRestGet`，`data-bff-openapi.json` 中 `operationId: mirrorRestGet_52`）。
- **内部服务 operation**：`data-bff` 剥离 `/data-backend` 前缀转发至 `data-backend` 的 `GET /relations/sporttery/competition/candidates`（`SportteryCompetitionController.listCandidates`，`data-backend-openapi.json` 中 `operationId: listCandidates`）。
- **认证与权限上下文**：
  - 外部请求由统一网关层校验管理端登录 Session（`code=1002`）与菜单角色权限 `#148`（`jcxxgl:jcssgl:query`，`toto_permission.urls` 绑定本 GET 路径，无权返 `code=1005`）。本接口业务代码无数据级权限或账号/中心隔离校验。
  - `ProxyController.mirrorRestGet` 无 `@OperationLog`，本接口不写入 `toto_operation_record`。
  - 本产物不记录任何 Cookie、Session、Token、密码或个人账号标识。
- **上下游及本次不分析的邻接接口**：
  - 前序入口：`GET /data-backend/sporttery/competition`（[API-001](../API-001-get-competition-list/interface-analysis.md)）获取来源赛事清单与默认赛事简称。
  - 同页并发/联动只读接口：`GET /data-backend/relations/sporttery/competition/source-matches`（[API-003](../API-003-get-source-match-preview/interface-analysis.md)）、`GET /data-backend/relations/sporttery/competition/match-preview`（[API-004](../API-004-get-standard-match-preview/interface-analysis.md)）。
  - 写入与写后刷新：`POST /data-backend/relations/sporttery/competition`（[API-005](../API-005-create-competition-relations/interface-analysis.md)）新增关系后，重新调用本接口应体现新关系 `matchStatus=1` 并置顶。
  - 兄弟模块非本接口范围：竞彩球队候选 `GET /data-backend/relations/sporttery/team/manual-teams`（PBL-633，含“已被其他竞彩球队占用”逻辑，**不适用于本接口**）；传统标准赛事分页查询 `GET /data-backend/m-competition`。

### 2.2 证据来源表

> 下表严格区分业务需求真值、接口/数据库契约、历史对照与静态实现观察；Java 源码仅用于核验当前实现现状与识别差异，不作为业务需求依据。

| 来源类型 | 来源文件与具体定位 | 本次用途与版本/状态 |
|---|---|---|
| 当前模块需求 | [父模块需求包](../../preanalysis/00-module-requirement-pack.md)（L47～L57）；[匹配赛事原文](../../MOD-11-03-02-匹配赛事/00-module-requirement-pack.md)（L19～L29，对应第 13 轮 PRD L5580～L5590）；[RSU-009、RSU-010、RSU-011、RSU-025](../../preanalysis/02-sentence-test-point-map.md)（L124～L126、L145） | 确定匹配区名称输入范围/必填/2 字符宽度、候选并集（已匹配 ∪ 同运动未删除命中）、排序、不分页、标准化字段来源与通用必填文案 |
| 当前 PRD 全文与 PBL | [第 13 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L53 通用必填提示、L4802 传统赛事删除已划除、L5580～L5590、L6285～L6287 权限）；[适用共享条款](../../preanalysis/evidence/第13轮PRD-适用共享条款.md)（L12～L18）；[第 13 轮 PBL](../../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv)（`PBL-632`/`PBL-639`） | 核对必填提示与“未删除”背景；第 15 轮 PRD 同名章节对比无可见行为变更 |
| 模块已确认结论与未决问题 | [模块 Context Pack](../../preanalysis/01-context-pack.md)（L103、L117）；[模块问题清单](../../preanalysis/03-clarification-questions.md)（`Q-001`/`Q-002`/`Q-008` answered、`Q-004`/`Q-009` out-of-scope、`Q-010` deferred、`Q-003` pending） | 确认来源物理删除拒绝策略（`Q-001`）、收敛标准赛事无软删及脏数据防御观察口径（`Q-002`）及 API/UI 必填提示分层（`Q-010`） |
| 接口契约（OpenAPI & 设计 & 错误码） | [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`#/paths/~1relations~1sporttery~1competition~1candidates/get`、`CommonResultListSportteryCompetitionCandidateItem`、`SportteryCompetitionCandidateItem`）；[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`#/paths/~1data-backend~1relations~1sporttery~1competition~1candidates/get`）；[竞彩管理详细设计](../../../../../global/source-materials/api-docs/竞彩管理详细设计文档.md)（§6.1 路径差异、§6.2 候选并集与锁定规则）；[Vegas2.0 错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)（L25～L36、L113、L116） | 用于补齐 PRD 未写明之路径、字段 schema、宽度不足提示文案“输入框不可少于 2 个字符宽度”及错误码；其中 Javadoc OpenAPI 写“输入框不可为空”与 PRD 冲突，不覆盖需求 |
| 数据库设计、DDL 与实库核验 | [第 13 轮数据库设计与权限变更](../../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md)（L988～L1000、L1145 `#148`）；[DDL 快照 2026-10-26](../../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql)（`m_competition` L551、`r_sporttery_basic_data` L3074、`sporttery_football_league` L4949、`sporttery_basketball_league` L3460）；[实库结构探查工具](../../../../../tools/db_schema/db_inspect.py)（2026-12-02 核验 `test2_newgoal`）；[MOD-15 系统权限分析](../../../../MOD-15-系统权限/01-迭代深度分析报告.md)（L160、L223） | 实库核验 `m_competition` 字符集 `utf8mb4_bin`、列可空性、无软删除列及 `sporttery_*_league` 已补齐 `select_sort_order` |
| 既有旧通用设计与历史对照 | [第 12 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-12轮冲刺.md)；[项目全局上下文](../../../../../global/project-context.md)（§3.2、§3.3）；既有已测模块接口通用必填口径（[MCompetitionController](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/MCompetitionController.java) L120～L160、[RSeasonTeamService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/schedule/RSeasonTeamService.java) L423～L426） | 确认第 12 轮无本接口，区分竞彩球队占用规则（模块无 `reference-analysis/`）；印证既有已测老接口一致遵守 `{字段名称}不能为空` 通用必填规范 |
| 实现观察（仅现状核验，`babc2a910`） | [SportteryCompetitionController](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/sporttery/SportteryCompetitionController.java)（L80～L86）；[SportteryCompetitionService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/sporttery/SportteryCompetitionService.java)（L174～L210、L437～L496）；[SportteryCompetitionCandidateItem](../../../../../../../apps/league-platform/apiclient/src/main/java/com/league/client/sporttery/SportteryCompetitionCandidateItem.java)；[MCompetitionRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/MCompetitionRepository.java)（L44～L55）；[RSportteryBasicDataRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/RSportteryBasicDataRepository.java)（L12～L16）；[Utils](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/Utils.java)（L549～L577）；[ProxyController](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java)（L62、L209、L406～L451）；[TrimRequestWrapper](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/filter/TrimRequestWrapper.java)（L38～L66、L135～L158）；[CommonConfigBeans](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/config/CommonConfigBeans.java)（L134～L158、L213～L275） | 核实校验先后顺序、`Utils.calculateWidth` 逐字符规则、JPQL `ESCAPE '!'` 转义、`findAllById` 无二次运动过滤与内存排序比较器 |

### 2.3 复用与接口专属辅助产物

- **复用模块级 Context Card**：[FC-001 候选联动和页面状态](../../preanalysis/context-cards/FC-001-候选联动和页面状态.md) 已覆盖候选查询与页面状态上下文，不新建 `AFC`。
- **复用模块级 Data Closure**：[DC-002 候选并集与标准赛事投影](../../preanalysis/data-closures/DC-002-候选并集与标准赛事投影.md)（当前状态 `test-point-ready`，`Q-002` 已核对收敛）已完整覆盖 `sporttery_*_league`、`r_sporttery_basic_data`、`m_competition` 三表角色、连接谓词与过滤边界，直接复用，不新建重复的 `ADC`。
- **接口问题清单**：[API-002 问题确认清单](./clarification-questions.md)（无接口专属待确认问题，模块 `Q-002` 已收敛解除阻塞）。

---

## 3. 请求与接口契约

### 3.1 外部 BFF 路由与内部 Operation 差异

| 维度 | 管理端外部入口（`data-bff`） | 内部服务入口（`data-backend`） |
|---|---|---|
| HTTP 方法与路径 | `GET /data-backend/relations/sporttery/competition/candidates` | `GET /relations/sporttery/competition/candidates` |
| 网关认证与权限 | 校验管理端登录 Session（`code=1002`）与权限 `#148`（`jcxxgl:jcssgl:query`，`code=1005`） | 无网关鉴权；不读取 `x-login-user` |
| Query 空格处理 | 非精确 `Content-Type: application/json` 时，`TrimRequestWrapper` 仅对 `values[0]` 执行 Java `String.trim()`（ASCII `<= \u0020`），纯空白会以 `key=` 转发；不裁剪全角空格 `\u3000` 或 `\u00A0`；同名参数重复传值时（如 `?queryString=%20A%20&queryString=%20B%20`）仅首元素裁剪且 Spring MVC 对字符串按逗号拼接、对整型报 `400` | `normalize(queryString)` 执行 Java `String.strip()`（裁剪 ASCII 空白与 `\u3000`，**不裁剪 `\u00A0`**）；数值参数空串 `""` 由 Spring MVC 绑定为 `null` 后交由 Service 报 `code=2` |
| 框架 4xx/5xx 封装 | `ProxyController` 将下游 400/500 转为 **HTTP 200**、`{code: 400/500, message: "...\non \"data-bff\" invoke ...", data: null}` | 直接返回 HTTP 400/500、`{code: 400/500, message, data: null}` |
| 操作日志 | 不写 `toto_operation_record` | 不写 `toto_operation_record` |

### 3.2 查询参数契约

3 个参数位于 `query`。注意 OpenAPI 虽将参数元属性导出为 `required: false`（因 Controller 写 `@RequestParam(required = false)`），但业务契约与 OpenAPI description 明确三者均为**业务必填**，缺失时由 Service 统一返回 `code=2`（而非 Spring 400 `MissingServletRequestParameterException`）。

| 参数名 | OpenAPI 类型 | 必填 / null / 空串语义 | 业务含义与允许取值 | 边界与实现观察 |
|---|---|---|---|---|
| `sportId` | `integer(int32)` | **业务必填**；缺失或 `sportId=` 绑定为 `null` → `code=2` | 运动项目 ID，仅支持 `1`（足球）、`2`（篮球） | 非 `1`/`2` 的整数（含公共枚举 `LeagueSport` 其他值）报 `code=2`；非整数或溢出触发框架 `400` |
| `sportteryLeagueId` | `integer(int64)` | **业务必填**；缺失或空串为 `null` → `code=2` | 当前竞彩来源赛事 ID，须为正数且在对应运动来源联赛表存在 | `<= 0` 报 `code=2`“sportteryLeagueId 必须为正数”；不存在（含已物理删除 `Q-001` 或错用另一运动的 ID）报 `code=2`“竞彩赛事不存在”；非整数触发框架 `400` |
| `queryString` | `string` | **业务必填**；缺失、`""` 或 `strip()` 后为空 → 预期 `code=2`**“赛事名称不能为空”**（⚠ 现行代码及 Javadoc OpenAPI 返回 `输入框不可为空`，属已知实现偏差，详见 §7.1.1） | 标准化赛事名称检索关键词，去除首尾空白后累计字符宽度 `>= 2` | 经 `normalize()` 去除首尾空白后再由 `Utils.calculateWidth()` 计宽；宽度 `< 2` 按 OpenAPI 契约补齐报 `code=2`“输入框不可少于 2 个字符宽度”。注意：1 个常规汉字或 1 个全角字符（`0xFF01～0xFF5E`）计 2 可通过；1 个半角字母/数字/标点或 1 个中文句号 `。`（`\u3002`）计 1 被拒绝；2 个半角字符或 1 个 4 字节 Emoji（2 个 UTF-16 `char`）计 2 可通过；SQL 通配符 `%`/`_`/`!` 按普通字面匹配（以上细粒度字符计宽与标点边界属源码实现观察，见 §7.1.2） |

### 3.3 校验顺序与错误响应矩阵

`SportteryCompetitionService.listCandidates`（L176～L186）按以下执行顺序实现校验（注：PRD 与 OpenAPI 均未规定多参数同时非法时的校验优先级，以下顺序仅为源码实现观察；同时传不存在的 `sportteryLeagueId` 与空 `queryString` 时，实现先报“竞彩赛事不存在”而非空关键词提示）：

1. 框架参数类型绑定（`sportId` / `sportteryLeagueId` 非整数或溢出 → `MethodArgumentTypeMismatchException`，`code=400`）
2. `validateRequiredSport(sportId)`
3. `validateLeagueId(sportteryLeagueId)`
4. `findSourceLeague(sportId, sportteryLeagueId)`（查来源分表存在性）
5. `normalize(queryString).isEmpty()`（判空）
6. `Utils.calculateWidth(keyword) < 2`（判字符宽度）

| 类别 | 触发条件 | HTTP 状态（BFF / 直连） | 业务 `code` | `message`（预期基线口径） | `data` | 依据性质 |
|---|---|---|---|---|---|---|
| 网关认证/权限 | 未登录/失效；或缺少 `#148`（`jcxxgl:jcssgl:query`）权限 | 200 / 不适用 | `1002` / `1005` | `检测到长时间未进行操作，登录失效，请重新登录` / `无访问权限` | `null` | 错误码文档 + BFF 实码（归属统一鉴权专项） |
| 框架绑定错误 | `sportId` 或 `sportteryLeagueId` 非整数或溢出 | 200（BFF 转换）/ 400 | `400` | Spring 类型转换错误消息（经 BFF 附调用链后缀） | `null` | PRD L54 + `CommonConfigBeans`/`ProxyController` 实码 |
| 业务校验 | `sportId` 缺失或空串 | 200 / 200 | `2` | `sportId 不能为空` | `null` | OpenAPI `code=2` + Service 实码（PRD 未指定） |
| 业务校验 | `sportId` 非 `1`/`2` | 200 / 200 | `2` | `sportId 仅支持 1（足球）或 2（篮球）` | `null` | OpenAPI + Service 实码（PRD 未指定） |
| 业务校验 | `sportteryLeagueId` 缺失、空串或 `<= 0` | 200 / 200 | `2` | `sportteryLeagueId 必须为正数` | `null` | OpenAPI + Service 实码（PRD 未指定） |
| 业务校验 | 指定 `sportId` 对应来源分表中不存在 `sportteryLeagueId` | 200 / 200 | `2` | `竞彩赛事不存在` | `null` | `Q-001` + Service 实码（PRD 未指定） |
| 业务校验 | `queryString` 缺失、`""` 或经去首尾空白后为空（含空格/`\t`/`\n`/`\u3000`） | 200 / 200 | `2` | **`赛事名称不能为空`**（⚠ 现行代码及 Javadoc OpenAPI 误返 `输入框不可为空`，属已知实现偏差，详见 §7.1.1） | `null` | **PRD L53/L5582 通用必填规则 + 既有已测老接口通用设计** |
| 业务校验 | `queryString` 去首尾空白后累计字符宽度 `< 2` | 200 / 200 | `2` | `输入框不可少于 2 个字符宽度` | `null` | PRD L5582 规则 + OpenAPI 契约补齐（PRD 未写明文案） |
| 服务异常 | 后端查库或处理异常 | 200 / 200 | `31` | `服务异常\n<异常信息>` | `null` | OpenAPI `code=31` + `CommonResult.error` 实码 |
| 服务调用失败 | BFF 转发至 `data-backend` I/O 故障 | 200 / 不适用 | `32` | `服务调用失败\n...` | `null` | 错误码文档 + BFF 实码 |

---

## 4. 业务规则与数据处理流程

### 4.1 端到端处理流程图

```mermaid
flowchart TD
    A["客户端 GET /data-backend/relations/sporttery/competition/candidates"] --> B["BFF 统一鉴权 (#148) + TrimRequestWrapper"]
    B --> C["ProxyController 转发 GET /relations/sporttery/competition/candidates"]
    C --> D{"Spring Query 绑定与 Service 校验 (sportId/leagueId/来源存在/非空/宽度不小于2)?"}
    D -- "绑定失败" --> E1["后端 HTTP 400 → BFF 转为 HTTP 200 code=400"]
    D -- "业务校验失败" --> E2["返回 HTTP 200 code=2, data=null"]
    D -- "通过" --> F["查当前来源已有关系 r_sporttery_basic_data (source_type=4, sport_id, sporttery_league_id)"]
    F --> G["按 sportId + LOWER(shortNameZh/nameZh/nameEn) LIKE ESCAPE '!' 查 m_competition"]
    G --> H["按 competitionId 构建 Map 并集: 放入名称命中项 + 按已有关系 ID findAllById 回补"]
    H --> I["映射 DTO 并计算 matchStatus (在当前关系集合中=1, 否则=0)"]
    I --> J["排序: matchStatus DESC, shortNameZh ASC(null置后), competitionId ASC"]
    J --> K["返回 HTTP 200 code=0, data=候选列表 (不分页)"]
```

### 4.2 关键词宽度计算与通配符规则（`Utils.calculateWidth` + `escapeLikeKeyword`）

| 字符类别 | 代表样例 | `normalize` (`String.strip()`) 处理 | `Utils.calculateWidth` 计宽 | LIKE 匹配处理 |
|---|---|---|---|---|
| 常用汉字（`\u4E00～\u9FA5`） | `中`、`英` | 保留 | **2**（单字即满足 `>= 2`） | 转小写（无变化）按字面子串匹配 |
| 全角 ASCII 变体（`\uFF01～\uFF5E`） | `Ａ`、`１`、`（`、`！` | 保留 | **2**（单字即满足 `>= 2`） | `LOWER()` 按 MySQL/Java 小写规则包含匹配 |
| 半角字母/数字/符号 | `a`、`1`、`%`、`_`、`!`、`\` | 保留 | **1**（单字符被拒绝，至少 2 个） | `toLowerCase(Locale.ROOT)`；`!`→`!!`、`%`→`!%`、`_`→`!_` 配合 `ESCAPE '!'` 字面匹配（MySQL 指定 `ESCAPE '!'` 后反斜杠 `\` 亦不再作默认转义符，按字面匹配） |
| 区间外中文标点（如 `\u3001`/`\u3002`/`\u300A`） | `、`、`。`、`《` | 保留 | **1**（未落在 `4E00～9FA5` 与 `FF01～FF5E`，单字符被拒绝） | 字面匹配 |
| ASCII 空白与全角空格 `\u3000` | `' '`、`\t`、`\n`、`\u3000` | **首尾裁剪**；中间保留并计宽 1 | 首尾被裁不计宽；内部每字符计 1 | 首尾裁净后为空预期报“赛事名称不能为空”（⚠ 现行代码误报“输入框不可为空”，见 §7.1.1） |
| 不间断空格 `\u00A0`（实现风险） | `\u00A0` | **不被 `String.strip()` 裁剪** | 每字符计 1（两个 `\u00A0` 计 2 可通过校验） | 传入 SQL LIKE 匹配含 `\u00A0` 的名称 |
| 4 字节补充平面字符（Emoji 等） | `⚽`（BMP 计 1）vs `🏆`（代理对 2 `char`） | 保留 | 按 UTF-16 `char` 遍历，代理对计 **2** | 字面匹配 |

### 4.3 并集组装、隔离与排序规则

1. **名称命中分支（`MCompetitionRepository.findSportteryCandidatesByName`）**：
   - 条件：`c.sportId = :sportId AND (LOWER(c.shortNameZh) LIKE CONCAT('%', :keyword, '%') ESCAPE '!' OR LOWER(c.nameZh) LIKE CONCAT('%', :keyword, '%') ESCAPE '!' OR LOWER(c.nameEn) LIKE CONCAT('%', :keyword, '%') ESCAPE '!')`。
   - 受 `m_competition` 排序规则 `utf8mb4_bin` 约束，JPQL 通过对列与入参同做 `LOWER(...)` 实现**忽略英文大小写**模糊检索；`name_en` 可为空，空列不命中但其他非空列命中仍可返回。
   - 仅返回与当前 `sportId` 相同的标准化赛事；**不**按 `bd_betting_flag`、`collect_match_flag`、`nami_id_match_status`、`beitai_id_match_status` 或黑名单过滤。
2. **当前已有关系回补分支（`RSportteryBasicDataRepository.findForPreprocessing` + `competitionRepository.findAllById`）**：
   - 先查 `r_sporttery_basic_data` 中 `source_type = 4 AND sport_id = :sportId AND sporttery_league_id = :sportteryLeagueId` 的全部 `manual_competition_id`。
   - 再用 `competitionRepository.findAllById(currentCompetitionIds)` 回读标准赛事实体并放入同一个以 `competitionId` 为键的 `Map`：
     - **即使不命中 `queryString`**，当前已匹配的标准赛事也必须保留在结果中且 `matchStatus = 1`；
     - **同时命中名称与已有关系**时，按 `competitionId` 去重只出现一次且 `matchStatus = 1`；
     - **仅命中名称、未与当前来源关联**（哪怕已与**其他**竞彩赛事关联）的记录，`matchStatus = 0`；
     - **实现观察（脏数据防御边界，`Q-002` 已收敛）**：若旧关系指向不存在的 `manual_competition_id`，`findAllById` 查不到即静默不显示；若人工脏数据导致旧关系指向了**不同 `sport_id`** 的 `m_competition`，代码未做二次 `item.getSportId() == sportId` 过滤，属于后端防御性实现观察，不阻断正常业务预期（见第 7.1 节）。
3. **最终排序（不分页）**：
   - 尽管 `findSportteryCandidatesByName` SQL 中已有排序，但合并两分支后 Service 在内存统一重排：
     1. `matchStatus` 降序（`1` 已匹配排在 `0` 可匹配之前）；
     2. `shortNameZh` 升序（`Comparator.nullsLast(Comparator.naturalOrder())`——按 Java UTF-16 码点字典序，非中文拼音排序；`null` 置后，但空串 `""` 排在非空字符串之前）；
     3. `competitionId` 升序。
4. **字典表 `toto_dict` 核对**：
   - `sportId` 对应 `toto_dict` `dict_key='league_sport_id'`（本接口只返回数字 `sportId`，不返回中文名，且仅允许 `1`/`2`）。
   - `matchStatus`（`0` 可匹配 / `1` 已关联）在本地文档未见 `toto_dict` 专用 `dict_key`。

---

## 5. 响应字段与结果分支

### 5.1 响应结构（`CommonResult<List<SportteryCompetitionCandidateItem>>`）

| 层级与字段 | OpenAPI 类型 | 业务含义与来源映射 | nullable / 条件语义 |
|---|---|---|---|
| `code` | `integer(int32)` | `0` 成功；`2` 业务/参数校验失败；`400` 框架绑定错误；`31`/`32`/`500` 服务异常；`1002`/`1005` 网关拦截 | 非空 |
| `message` | `string` | 成功固定 `"OK"`；失败为具体提示或系统错误信息 | 非空 |
| `data` | `array<SportteryCompetitionCandidateItem>` | 不分页的标准赛事候选数组 | 成功时必为数组（无候选为 `[]`）；失败时为 `null` |
| `data[].competitionId` | `integer(int32)` | 标准化赛事主键 `m_competition.competition_id` | 非空 |
| `data[].sportId` | `integer(int32)` | 标准化赛事所属运动项目 `m_competition.sport_id` | 非空（正常数据与入参 `sportId` 一致；脏数据防御观察见第 7.1 节） |
| `data[].shortNameZh` | `string` | 标准化赛事中文简称 `m_competition.short_name_zh`（不取来源 `league_name`） | DDL 为 `NOT NULL`；DTO 注释可空，若为 `null` 显式输出且排序置后 |
| `data[].nameZh` | `string` | 标准化赛事中文全称 `m_competition.name_zh`（不取来源 `league_full_name`） | DDL 为 `NOT NULL`；DTO 注释可空 |
| `data[].nameEn` | `string` | 标准化赛事英文名称 `m_competition.name_en` | 可空（无英文名时显式输出 `null`） |
| `data[].matchStatus` | `integer(int32)` | 与**当前**竞彩来源赛事的关联状态：`1` 已关联、`0` 可匹配 | 非空 |

### 5.2 结果分支

1. **成功有结果**：HTTP 200，`code=0`，`message="OK"`，`data=[...]`（含已匹配项与名称命中项并集，无分页 `meta` 字段）。
2. **成功空结果**：HTTP 200，`code=0`，`message="OK"`，`data=[]`——触发条件为：来源合法、关键词合法（宽度 `>= 2`）、当前来源无可读已有关系、且同运动 `m_competition` 中无名称命中。**不得**与关键词校验失败（`code=2`）混同。
3. **业务校验失败**：HTTP 200，`code=2`，`message="<见第3.3节文案>"`，`data=null`。
4. **框架绑定错误 / 服务异常**：见第 3.3 节错误响应矩阵。

---

## 6. 职责边界与副作用

### 6.1 职责划分

| 归属层 | 职责范围 | 是否属本接口单接口测试重点 |
|---|---|---|
| 本接口（后端 + BFF 代理契约） | 参数与来源存在性校验、关键词去空白与宽度校验、SQL LIKE 忽略大小写与通配符转义、当前已有关系与名称命中的去重并集、单来源 `matchStatus` 隔离、标准化字段投影、不分页排序 | **是** |
| 统一网关鉴权 / 权限层 | 登录态拦截（`code=1002`）与 `#148 jcxxgl:jcssgl:query` 菜单/URL 权限拦截（`code=1005`） | **否**（归属统一鉴权与 `MOD-15` 权限专项测试） |
| 前端 UI / 交互层 | 初始默认填入当前竞彩赛事简称、点击【重置】恢复默认简称但不刷新候选（`RSU-011`）、空值本地必填校验文案“赛事名称不能为空”（`RSU-025`/`Q-010`）、行点击高亮联动标准预览（`RSU-012`）、多选勾选与已匹配项不可取消勾选（`RSU-013`）、勾选计数（`Q-003`）、确认弹窗（`RSU-014`）与 2 秒性能指标（`Q-009`） | **否**（归属前端功能/性能测试） |
| 相邻接口 | 来源列表/摘要（`API-001`）、竞彩赛程预览（`API-003`）、标准化比赛预览（`API-004`）、批量匹配写入（`API-005`） | 仅在验证 `API-005` 写后重新调用本接口刷新 `matchStatus=1` 并置顶时交叉核验 |

### 6.2 读写副作用与重复调用

- **纯只读无副作用**：仅读取来源联赛表、`r_sporttery_basic_data`、`m_competition`，不修改任何业务表、不写审计表、不写操作日志。
- **重复调用语义**：天然幂等。

---

## 7. 来源差异、假设与待确认问题

### 7.1.1 已知实现偏差与潜在缺陷（不得作为预期）

> 遇冲突一律以**当前需求与既有已测旧通用设计**为准，不得用本次新开发代码或其 Javadoc 导出的 OpenAPI 覆盖需求预期；测试方案与自动化脚本须按第 2 列断言以暴露以下问题：

| 场景/维度 | 需求/旧通用设计预期（测试断言准绳） | 现行代码现状（`babc2a910`） | 偏差性质与处置 |
|---|---|---|---|
| **空关键词必填提示文案** | PRD L53 通用必填提示明确为 `{字段名称}不能为空`，PRD L5582 字段名为 `赛事名称`，既有已测老接口（如 `MCompetitionController`、`RSeasonTeamService`）均遵循 `{字段名称}不能为空` 规范 → 预期返回 `code=2`、**`message="赛事名称不能为空"`** | `SportteryCompetitionService.listCandidates`（L182）及其 Javadoc 导出的 OpenAPI 写成了 **`"输入框不可为空"`** | **实现偏差 / 缺陷风险**：按 PRD 与旧通用设计断言 `"赛事名称不能为空"`，实测若返 `"输入框不可为空"` 应提报缺陷；同时提醒前端勿直接透传错误接口文案（`Q-010`） |

### 7.1.2 来源补充、实现观察与未实测假设

| 维度 | 事实/依据 | 差异或风险说明 | 对测试的影响 |
|---|---|---|---|
| **接口路径差异（已核实）** | OpenAPI、Controller、`ProxyController`、`toto_permission #148` 均为 `/relations/sporttery/competition/candidates` | 《竞彩管理详细设计文档》§6.1 曾写为 `/relations/sporttery/competition/manual-competitions` | PRD 未指定路径，按实际 OpenAPI 契约 `/candidates` 补齐；`/manual-competitions` 不存在 |
| **标准赛事“未删除”与脏数据防御观察（已收敛 `Q-002`）** | PRD L5586 写“未删除的当前运动项目下赛事列表”；`m_competition` 无软删除/失效字段且 PRD L4802 已划除传统赛事删除入口 | 正常写入强制校同运动；已有关系按 `findAllById` 回查，缺失实体不显示且**无二次 `sportId` 过滤**（仅人工脏库数据可能触发） | 按现存同运动 `m_competition` 行及已有有效关系构建测试基线；`findAllById` 缺二次运动过滤仅记为实现观察，不阻塞正常测试方案 |
| **宽度不足提示文案（按 OpenAPI 补齐）** | PRD L5582 规定“不少于 2 个字符宽度”但未写出具体提示文案 | OpenAPI 与实现均为 `code=2`、`message="输入框不可少于 2 个字符宽度"` | PRD 与旧通用设计未规定具体文案，按 OpenAPI 传输契约补齐 |
| **多参数校验先后顺序（实现观察）** | PRD 与 OpenAPI 均未规定多错误并存时的报错优先级 | `listCandidates` 源码先查 `findSourceLeague` 再验 `queryString`，故来源不存在且关键词为空时实现先报“竞彩赛事不存在” | 仅为静态实现观察，不将源码执行顺序升格为需求契约 |
| **排序细节（实现观察，非需求/契约）** | PRD L5586 仅规定“按匹配状态和简称顺序排列，已匹配状态排序靠前”；OpenAPI 仅写“按 matchStatus 降序、简称升序、赛事 ID 升序；简称为空的记录排在非空简称之后” | 源码在内存采用 Java UTF-16 `String.naturalOrder()`（非中文拼音序）排序 `shortNameZh`，`null` 置后但 `""` 置前，再用 `competitionId` 升序决胜 | 需求与 OpenAPI 均未约定中文拼音或 UTF-16 码点序；此处仅记录源码实际排序规则作为实现观察，不将纯源码细节升格为需求预期 |
| **Unicode 空白与极端宽字符边界（实现观察）** | PRD L5582 仅规定“不少于 2 个字符宽度”；OpenAPI 描述汉字/全角计 2、其他计 1 | 源码用 `String.strip()`（不清除 `\u00A0` NBSP），`Utils.calculateWidth` 仅对 `[\u4E00-\u9FA5]` 与 `0xFF01～0xFF5E` 计 2（中文句号/顿号等区间外标点计 1；4 字节 Emoji 代理对计 2） | 常规中/英/数字/全角宽字符边界按 OpenAPI 契约验证；`\u00A0`/区间外标点/Emoji 仅作源码实现观察 |
| **来源表 `select_sort_order` 列实库核验** | `findSourceLeague` 调用来源联赛 Repository `findById` | 2026-10-26 DDL 快照曾缺 `select_sort_order` 列；2026-12-02 通过 `tools/db_schema/db_inspect.py` 实库核验确认 `sporttery_football_league` / `sporttery_basketball_league` 均已补齐该列 | 该快照漂移风险已实库核验消除 |

### 7.2 待确认问题

- **本接口专属待确认问题**：当前无待确认问题，详见 [API-002 问题确认清单](./clarification-questions.md)。
- **引用的模块级相关问题**（不重复登记，均不阻塞本接口测试方案）：
  - [模块 Q-001](../../preanalysis/03-clarification-questions.md)（`answered`）：来源物理删除时本接口拒绝并返回“竞彩赛事不存在”。
  - [模块 Q-002](../../preanalysis/03-clarification-questions.md)（`answered`）：已核对收敛：`m_competition` 无软删除或失效字段，正常候选与写入均限定当前运动；`findAllById` 缺二次运动过滤仅为脏数据实现观察。
  - [模块 Q-010](../../preanalysis/03-clarification-questions.md)（`deferred`）：默认带入短简称时的前端首进处理及前端本地拦截实测观察（后端空值预期已明确为“赛事名称不能为空”）。
  - [模块 Q-003](../../preanalysis/03-clarification-questions.md)（`pending`）：仅涉及 UI 候选区选中计数；[Q-008](../../preanalysis/03-clarification-questions.md)（`answered`）、[Q-004](../../preanalysis/03-clarification-questions.md) / [Q-009](../../preanalysis/03-clarification-questions.md)（`out-of-scope`）：均不阻塞本接口后端契约。

---

## 8. 测试方案交接

- **可交接的核心行为基线**：参数与来源存在性校验（`sportId` 1/2、`sportteryLeagueId` 正数且存在、跨运动同 ID 隔离、框架 400）→ 关键词去首尾空白与宽度校验（空/纯空白按 PRD 与旧通用设计预期报 **“赛事名称不能为空”**、宽 1 按 OpenAPI 补齐报“输入框不可少于 2 个字符宽度”、1 汉字/1 全角/2 半角通过）→ 名称检索（`short_name_zh`/`name_zh`/`name_en` 三字段 OR、忽略英文大小写、SQL 通配符 `%`/`_`/`!` 字面匹配、仅限同运动）→ 并集与去重（已有关系不命中关键词仍返回、交集只返回一次、仅命中返回 `matchStatus=0`、被其他竞彩来源匹配仍为 `matchStatus=0`）→ 字段严格投影自 `m_competition` → 排序（`matchStatus DESC`、`shortNameZh ASC` `null` 置后、`competitionId ASC`）与不分页 → 无命中且无已有关系返回空数组 `[]`。
- **已知实现偏差提示**：现行后端及 Javadoc OpenAPI 对空/纯空白关键词返回 `"输入框不可为空"`（见 §7.1.1），下游测试方案与自动化脚本须坚持按 `"赛事名称不能为空"` 断言以暴露缺陷，严禁迁就代码现状；另源码 UTF-16 码点排序、多错校验先后顺序与 `\u00A0` 边界仅为实现观察，不升格为需求契约。
- **可复用卡片与闭包**：[RSU-009、RSU-010（`captured`）、RSU-025](../../preanalysis/02-sentence-test-point-map.md)、[FC-001](../../preanalysis/context-cards/FC-001-候选联动和页面状态.md)、[DC-002](../../preanalysis/data-closures/DC-002-候选并集与标准赛事投影.md)（`test-point-ready`）。
- **测试归属**：统一登录态（`1002`）与 `#148` URL 权限（`1005`）归统一鉴权/权限专项；默认简称回填、重置不刷新、本地“赛事名称不能为空”提示、勾选锁定与计数归前端功能测试。

分析状态：ready  
测试方案就绪：是，本接口的参数与来源校验、关键词去空白与宽度校验、并集去重、排序、空结果及无阻塞边界均已明确，足以进入测试方案阶段。
