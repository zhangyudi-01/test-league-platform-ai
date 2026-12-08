# MOD-07-02 告警管理 Context Pack

## 目标

为 `MOD-07-02 告警管理`（包含 `MOD-07-02-01-告警列表`、`MOD-07-02-02-告警核实`、`MOD-07-02-03-异常确认`、`MOD-07-02-04-告警详情`、`MOD-07-02-05-备注`、`MOD-07-02-06-修改详情` 6 个子模块）提供统一的业务背景、全链路已确认逻辑、实码/数据库/接口契约基线与理解边界，支持后续既可对整个告警管理模块、也可通过子模块范围（`--submodule`）针对任一子模块独立生成测试点。

后续逐 `RSU-ID` 生成测试点时，`SRC-GLOBAL` 全文、`SRC-MOD` 全文、本文件中的模块逻辑基线和当前 `RSU-ID` 映射行是固定输入。

## 资源索引

| 资源 ID | 可点击文件 | 用途 |
|---|---|---|
| SRC-MOD | [当前模块需求](./00-module-requirement-pack.md) | 告警管理 6 个子模块汇聚需求原文 |
| SRC-SUB-01 | [MOD-07-02-01-告警列表 需求包](../MOD-07-02-01-告警列表/00-module-requirement-pack.md) | 子模块（1）告警列表原始拆分输入 |
| SRC-SUB-02 | [MOD-07-02-02-告警核实 需求包](../MOD-07-02-02-告警核实/00-module-requirement-pack.md) | 子模块（2）告警核实原始拆分输入 |
| SRC-SUB-03 | [MOD-07-02-03-异常确认 需求包](../MOD-07-02-03-异常确认/00-module-requirement-pack.md) | 子模块（3）异常确认原始拆分输入 |
| SRC-SUB-04 | [MOD-07-02-04-告警详情 需求包](../MOD-07-02-04-告警详情/00-module-requirement-pack.md) | 子模块（4）告警详情原始拆分输入 |
| SRC-SUB-05 | [MOD-07-02-05-备注 需求包](../MOD-07-02-05-备注/00-module-requirement-pack.md) | 子模块（5）备注原始拆分输入 |
| SRC-SUB-06 | [MOD-07-02-06-修改详情 需求包](../MOD-07-02-06-修改详情/00-module-requirement-pack.md) | 子模块（6）修改详情原始拆分输入 |
| SRC-GLOBAL | [项目全局上下文](../../../../global/project-context.md) | 项目定位、范围、术语与权威顺序 |
| SRC-PRD13 | [第十三轮需求 PRD 全文](../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md) | 通用需求、异常原因表、赛程草稿超链、上下游联动、操作日志与系统权限 |
| SRC-PBL13 | [第十三轮 PBL 需求列表](../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv) | PBL-638（异常详情修改）与 PBL-639（权限与操作日志扩展）验收标准 |
| SRC-SPEC-MARK | [需求包标记符号说明](../../../../global/source-materials/必读-需求包标记符号说明.md) | ✅/⭐/删除线生效优先级规范 |
| SRC-SPEC-TP | [测试点编写规范](../../../../global/source-materials/必读-测试点编写规范.md) | 四类合法断言依据与待确认红线 |
| SRC-UPSTREAM-MON | [填写监控记录-新增异常函数](../../../../global/source-materials/automation-contracts/data-bff/match-monitoring/legacy-match-list/event-behavior/填写监控记录-新增异常函数.md) | 上游人工新增异常创建 `s_event`/`task` 与 `identity_data` 结构契约 |
| SRC-API-BACKEND | [data-backend OpenAPI](../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json) | 告警查询、核实、确认、备注、异常详情修改后端接口契约 |
| SRC-API-BFF | [data-bff OpenAPI](../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json) | BFF `/data-backend/*` 代理接口契约 |
| SRC-DB-SCHEMA | [最新实库 DDL](../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql) | `task`、`s_event`、`event_match_check`、`s_match`、`bd_batch_matchup`、`bd_batch_matchup_draw_review` 等表结构与索引 |
| SRC-DB13 | [第十三轮数据库设计与权限变更](../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md) | 权限 `#147 ycgl:gjgl:update` 定义与 `task` 变更说明 |
| SRC-ENV-DB | [测试库连接配置](../../../../global/source-materials/database-docs/database.toml) | 测试数据库连接配置入口（不拷贝敏感凭证） |
| SRC-ENV-SETTINGS | [测试环境配置](../../../../../test-league-platform/settings.py) | 测试环境与服务地址配置入口（不拷贝敏感凭证） |
| SRC-TRACE-MATRIX | [表模块接口追溯矩阵](../../../../global/source-materials/analysis-docs/竞猜赛事运营系统-表模块接口追溯矩阵.md) | 异常管理与变更管理表/接口/权限追溯关系 |
| SRC-CODE-MON-CTRL | [MonitorController](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/monitor/MonitorController.java) | `/monitor`、`/monitor/remark`、`/monitor/attribution-desc` 接口入口 |
| SRC-CODE-CHK-CTRL | [EventMatchCheckController](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/monitor/EventMatchCheckController.java) | `/event-match-check`、`/event-match-check/check-source-id`、`/event-match-check/event/confirm` 接口入口 |
| SRC-CODE-MON-QRY | [MonitorQueryService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MonitorQueryService.java) | 告警列表装配、当前用户核实状态、更新时间优先级、赛程与官媒外链组装 |
| SRC-CODE-MON-SVC | [MonitorService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MonitorService.java) | 监控记录新增异常、告警备注更新、异常详情更新（悲观锁与状态校验） |
| SRC-CODE-CHK-SVC | [EventMatchCheckService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/EventMatchCheckService.java) | 告警核实查询与创建/更新校验（含已确认/已解除拦截） |
| SRC-CODE-CFM-SVC | [EventCheckService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/EventCheckService.java) | 异常确认校验、异常原因解析、`task`/`s_match` 回写及赛果批次审核重置 |
| SRC-CODE-EVT-SVC | [MatchEventService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MatchEventService.java) | 比赛详情变动前/变动后信息装配与主客队调换比分对齐 |
| SRC-CODE-TASK-REPO | [TaskRepository](../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/TaskRepository.java) | 告警列表原生 SQL、人工创建过滤、核实状态过滤、动态排序与行锁查询 |
| SRC-CODE-PROXY | [ProxyController](../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java) | BFF 路由透传与 `@OperationLog` 切面入口 |
| SRC-CODE-OPLOG | [OperationTypeEnum](../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/OperationTypeEnum.java) | 异常管理操作日志枚举定义 |
| CTX | [模块 Context Pack](./01-context-pack.md) | 模块背景、能力、详细逻辑和边界 |
| RSU-INDEX | [原文需求单元映射](./02-sentence-test-point-map.md) | 按 6 个子模块分组的 RSU 映射与来源覆盖对账 |
| Q-INDEX | [问题确认清单](./03-clarification-questions.md) | 待确认问题、执行准备项与回填规则 |
| FC-INDEX | [Context Cards](./context-cards/README.md) | 可复用局部上下文索引 |
| FC-001 | [FC-001 告警列表查询与聚合链路](./context-cards/FC-001-告警列表查询与聚合链路.md) | 列表过滤、动态排序、更新时间优先级、官媒超链与权限按钮 |
| FC-002 | [FC-002 比赛详情变动前后展示链路](./context-cards/FC-002-比赛详情变动前后展示链路.md) | 核实/确认/详情/备注/修改详情共享的比赛变动前后展示规则 |
| FC-003 | [FC-003 告警核实与异常确认联动链路](./context-cards/FC-003-告警核实与异常确认联动链路.md) | 核实读写、异常确认门禁、`s_match`/变更管理/赛果批次审核联动 |
| FC-004 | [FC-004 备注与异常详情修改契约](./context-cards/FC-004-备注与异常详情修改契约.md) | 告警备注与第 13 轮 PBL-638 异常详情修改接口、锁、权限与日志契约 |
| DC-INDEX | [Data Closures](./data-closures/README.md) | 数据闭包索引和状态 |
| DC-001 | [DC-001 告警列表与详情聚合数据闭包](./data-closures/DC-001-告警列表与详情聚合数据闭包.md) | 列表查询、详情与比赛变动前后只读聚合路径 |
| DC-002 | [DC-002 告警核实读写数据闭包](./data-closures/DC-002-告警核实读写数据闭包.md) | 当前用户核实记录读写与终态拦截路径 |
| DC-003 | [DC-003 异常确认与标准化比赛变更联动数据闭包](./data-closures/DC-003-异常确认与标准化比赛变更联动数据闭包.md) | 确认写库、`s_match` 回写、变更可见性与赛果批次审核重置路径 |
| DC-004 | [DC-004 备注与异常详情修改数据闭包](./data-closures/DC-004-备注与异常详情修改数据闭包.md) | `task.task_remark`、`task.attribution_desc` 写库、权限与日志路径 |

## 当前阶段边界

### In Scope

- `MOD-07-02 告警管理` 全部 6 个子模块的功能需求与接口/数据契约预分析：
  1. `MOD-07-02-01-告警列表`（含第 13 轮 PBL-638 新增 `✅【修改】✅` 按钮入口）。
  2. `MOD-07-02-02-告警核实`。
  3. `MOD-07-02-03-异常确认`（含确认后对 `s_match`、变更管理及赛果批次审核状态的联动影响）。
  4. `MOD-07-02-04-告警详情`。
  5. `MOD-07-02-05-备注`。
  6. `MOD-07-02-06-修改详情`（第 13 轮 PBL-638 新增功能及 PBL-639 权限/操作日志扩展）。
- 跨子模块共享链路、通用需求规则、数据库读写闭包与 PRD/实码差异识别。

### Out of Scope

- 不生成正式测试点、测试方案、测试用例、测试 Excel 或 pytest 脚本。
- 不覆盖同级模块 `MOD-07-01 事件管理`、`MOD-07-03 预警管理`、上游 `比赛赛程监控-填写监控记录` 的完整内部规则，以及下游 `变更管理-异常变更` 的具体变更处理操作/导出规则（仅保留与告警管理直接交界的联动契约）。
- 需求原文已用删除线划掉的历史内容（确认状态多选、核实/确认/详情截图上传与查看大图、比赛方变更主客队顺序及高亮、异常确认更新 `s_match` 中的比赛腰斩与球队变更）按 `SRC-SPEC-MARK` 视为不生效，仅作历史对照。
- 告警类型为“数据异常”的核实/确认/详情实现（PRD 明文注明“仅实现告警类型为比赛异常”）。

## 资料优先级

1. 当前模块需求 `SRC-MOD`（与 `SRC-SUB-01`～`SRC-SUB-06` 字节级一致，遵循 `SRC-SPEC-MARK` 中 `⭐ > ✅ > 删除线不生效` 原则）。
2. 本次人工确认结论 `Q-INDEX`（待确认问题确认回填后生效）。
3. 当前需求全文 `SRC-PRD13` 中的通用需求与共享章节（校验失败提示、3s 防抖、比赛状态映射、异常原因级联表、赛程草稿官媒外链、操作日志、系统权限、变更管理与赛果批次联动）及 `SRC-PBL13`。
4. 上游自动化与业务契约 `SRC-UPSTREAM-MON`。
5. 当前 OpenAPI（`SRC-API-BACKEND`、`SRC-API-BFF`）、数据库设计/实库 DDL（`SRC-DB-SCHEMA`、`SRC-DB13`）、追溯矩阵（`SRC-TRACE-MATRIX`）与后端源码（`SRC-CODE-*`）。
6. 项目全局上下文 `SRC-GLOBAL`。

## 模块在需求全文中的背景与定位

- `MOD-07-02 告警管理` 位于 `SRC-PRD13` 的 `## 异常管理 > ### 告警管理`（L3506～L3723），承接上游 `比赛监控 > 比赛赛程监控`（L2884、L2897～L2956）人工填写监控记录“新增异常”生成的比赛异常事件与告警任务（`s_event` + `task`，并在新增异常时将提交人核实状态置为已核实），对人工告警完成多用户交叉核实、主管异常确认或解除告警、以及终态后的备注与第 13 轮新增异常详情修正；确认为比赛异常后直接流转至下游 `## 变更管理 > ### 异常变更`（L3796～L4157），同时回写标准化比赛 `s_match` 并重置关联赛果批次审核状态（L4433），并纳入 `## 操作日志`（L5980～L5983）与 `## 系统权限`（L6194、L6211、L6277）。
- 来源读取：已完成 `SRC-PRD13` 全文 L1～L6328（6328/6328 行，无跳读与截断遗漏）、`SRC-PBL13` 全文（L1～L61）、`SRC-SUB-01`～`SRC-SUB-06` 全文及其中 5 张原图（告警列表/告警核实/异常确认/告警详情/备注）与用户提供的 3 张现网下拉截图查看、`SRC-GLOBAL` 全文、`SRC-UPSTREAM-MON` 全文，以及告警管理相关 OpenAPI、实库 DDL 与核心 Java 实现代码核验；无未读来源缺口。

## 模块目标与能力

1. **人工告警集中检索与状态跟踪（告警列表）**：仅展示人工添加的告警记录，支持按告警类型、异常类型、当前用户核实状态、全局确认状态、告警时间范围、比赛编号模糊查询与重置；支持按确认状态动态切换排序规则、分页浏览、官媒超链跳转及按确认状态控制操作按钮可用性。
2. **多用户独立核实与重编（告警核实）**：面向未确认的比赛异常告警，展示比赛变动前后信息，支持各用户独立录入/修改核实结果与复核渠道并回显个人历史核实信息，告警进入终态后禁止继续编辑或提交。
3. **基于核实前提的异常确认与下游联动（异常确认）**：拦截无人核实的告警；展示全部核实人员的核实记录（按核实时间倒序、记录 ID 倒序，结果不一致突出显示），允许编辑异常详情（≤300 字），执行“确认为比赛异常”（必填一级-二级级联异常原因）或“解除告警”；确认后同步更新 `task`、`s_match`、推送至异常变更列表并重置相关赛果批次审核状态。
4. **告警全量信息查看与终态补充维护（告警详情 / 备注 / 修改详情）**：支持任意状态下查看告警详情（未确认时下半区为空）；在已确认或已解除终态下，支持补充/更新任务备注（≤300 字）以及第 13 轮 PBL-638 新增的异常详情修正（≤300 字，带并发锁与状态门禁）。

## 已确认的详细逻辑

### 主链路

```text
比赛赛程监控·填写监控记录(新增异常)
  └─ POST /data-backend/monitor -> 写入 s_event(source_type='s_match.match_id', event_type=1) + task(confirm_result=0, task_status=0) [+ 提交人核实态]
        │
        ▼
告警列表 GET /data-backend/monitor
  ├─ 仅人工添加告警: EXISTS (toto_account.account = task.create_account)
  ├─ 排序: confirmResult in (1,2) -> confirm_time DESC, match_time ASC; 否则 -> create_time DESC, match_time ASC
  ├─ 行内操作: 【详情】(任意状态) | 未确认 -> 【核实】【确认】 | 已确认/已解除 -> 【备注】【修改】(PBL-638)
  │
  ├─► 告警核实 (GET /event-match-check/check-source-id + POST /event-match-check)
  │     └─ 按 (check_source_id=event_id, create_account=当前用户, check_type=1) 幂等新增/更新 event_match_check(check_status=1)
  │        已确认/已解除拦截: "当前事件已确认，不可再核实"
  │
  ├─► 异常确认 (POST /event-match-check/event/confirm)
  │     ├─ 前置门禁: 至少 1 条 event_match_check(check_type=1)，否则提示 "请先进行告警核实，再进行异常确认"
  │     ├─ 幂等门禁: confirm_result in (1,2) 拒绝 "任务已确认，请勿重复确认"
  │     ├─ 确认为比赛异常 (confirmResult=1): 校验异常原因(11大类/22小类)与异常详情(<=300字)
  │     │     -> 更新 task(confirm_result=1, confirm_time, confirm_account, attribution_title, attribution_desc)
  │     │     -> 按异常类型更新 s_match(match_time / status_id)
  │     │     -> 重置关联赛果批次审核状态 bd_batch_matchup_draw_review.review_status=0
  │     │     -> 已开售比赛自动在 变更管理-异常变更 列表可见(task_status=0 待执行)
  │     └─ 解除告警 (confirmResult=2): 更新 task(confirm_result=2, task_status=3 已取消)，不更新 s_match，不进入异常变更
  │
  ├─► 告警详情 (复用列表/核实详情 DTO)
  │     └─ 上半区展示比赛变动前后与告警/核实信息；confirm_result=0 时下半区为空；异常原因按 "一级原因-二级原因" 展示
  │
  ├─► 备注 (POST /data-backend/monitor/remark)
  │     └─ 更新 task.task_remark (<=300 字符)
  │
  └─► 修改详情 (PBL-638, POST /data-backend/monitor/attribution-desc, 权限 #147 ycgl:gjgl:update)
        └─ FOR UPDATE 锁行校验 confirm_result in (1,2) + 非纯空白(含全角空白) + <=300 字符 -> 仅更新 task.attribution_desc
```

### 逻辑说明

1. **告警列表过滤与排序规则（已结合 `Q-001`、`Q-003` 确认）**：
   - 仅返回人工添加且已关联 `bd_batch_matchup` 的告警（`s_event.source_type = 's_match.match_id'` 且 `task.create_account` 存在于 `toto_account`）；无比赛编号的历史场景已确认不再出现，无需覆盖。
   - 核实状态（全部/未核实/已核实）与确认状态（全部/未确认/已确认/已解除）均为单选下拉框，默认选中“全部”（接口传 `null`）。
   - 比赛编号模糊查询忽略英文大小写（SQL 两侧 `LOWER(...) LIKE CONCAT('%', LOWER(:matchupUniqueNo), '%')`）。
   - 告警时间范围按 `task.create_time >= startTime AND task.create_time <= endTime` 闭区间过滤。
   - 默认排序（含“全部”与“未确认”）为 `task.create_time DESC, match_time ASC`；当查询条件确认状态选择“已确认（1）”或“已解除（2）”时，切换为 `task.confirm_time DESC, match_time ASC`（与变更管理一致）。
2. **列表展示字段与共享通用规则（已从 `SRC-PRD13` 自解）**：
   - 赛事简称、主队全称、客队全称分别取自北单赛程关联赛季的 `m_season.bd_short_name` 与 `r_season_team.season_bd_team_name`（主客队顺序与 `bd_batch_matchup` 一致）。
   - 超链接规则同赛程草稿（`SRC-PRD13` L1061～L1069）：赛事简称点击展开下拉菜单，展示 `m_season.official_web`（官方网站）及已配置的 `media_web_name_1..3` / `media_web_1..3`（媒体网站），均未配置时为普通文本不可点击；主客队全称点击在新标签页打开 `m_team.official_web`，未配置时为普通文本不可点击。
   - 核实状态显示**当前登录用户**是否对该 `event_id` 存在 `event_match_check(check_type=1)` 记录（0 未核实 / 1 已核实）；确认状态（0 未确认 / 1 已确认 / 2 已解除）全局一致。
   - 更新时间按三级优先级展示：`task.confirm_time` > 当前用户 `event_match_check.check_time` > `task.update_time`。
   - 按钮状态与入口：任意状态可点击【详情】；未确认时【核实】【确认】可用；已确认/已解除时【备注】【修改】可用（注：PRD 告警列表规则 5 写“点击时弹出备注框”系插入 `✅【修改】✅` 时的文字笔误，结合子模块（6）修改详情及 PBL-638 验收标准，点击【备注】弹出备注框、点击【修改】弹出修改详情框）。
   - 通用交互规则（`SRC-PRD13` L49～L63）：所有涉及修改数据的提交/保存按钮统一设 3s 防抖；参数校验失败返回业务错误码（HTTP 400 或 `CommonResult.code=2`）。
3. **比赛详情变动前/变动后规则（核实/确认/详情/备注/修改详情共享）**：
   - `MatchEventService.generateEventMatchError` 生成 2 条 `EventMatchErrorDTO`：`title="变动前"` 与 `title="变动后"`。
   - 变动前：比赛编号、运动项目、赛事简称、开赛时间、主客队全称取北单赛程信息（主客队顺序与北单赛程一致）；比赛状态固定为 `"-"`；比分取 `s_event.identity_data` 中的 `beforeChange*Score*`（仅比分变更型赛果争议有值，无则为空/前端显示 `"-"`）。
   - 变动后：以变动前为底板，仅覆盖 `s_event.identity_data` 中记录的变动字段并突出显示：开赛时间变更（比赛提前，及开赛时间变更型的比赛推迟/延期）覆盖 `afterChangeMatchTime`；比赛状态变更（比赛状态变更型的比赛推迟/延期、比赛中断、比赛取消、完场转其他状态的赛果争议）覆盖 `afterChangeStatus`；比分变更（赛果争议）覆盖 `afterChange*Score*`。当 `s_match` 与北单赛程主客队相反（`matchRelationMatchupTeam != null`）时，前后比分同步交换以与北单主客队顺序一致。
4. **告警核实规则（已结合 `Q-004`、`Q-005` 确认）**：
   - 仅实现告警类型为“比赛异常”（`event_type=1`）；截图功能已彻底废弃，规则 8 中残留的“截图”文案不纳入测试。
   - 核实结果选项：确有变动（`checkResult=1`）、无变动（`checkResult=2`），默认未选中；前端复核渠道单选下拉固定限制 4 项：联赛官网、当地媒体、俱乐部官网、官方社交媒体（默认请选择）。
   - 提交后按 `(check_source_id=event_id, create_account=当前用户, check_type=1)` 幂等创建或覆盖更新 `event_match_check`（`check_status=1`、`check_time=now`），不影响其他用户的核实记录；告警已确认或已解除时统一拦截提示“当前事件已确认，不可再核实”。
   - 已核实再次进入核实弹窗时回显当前用户历史核实结果与复核渠道，未确认前允许反复修改；返回则关闭弹窗不写库。
5. **异常确认与联动规则（已结合 `Q-006`、`Q-007` 确认）**：
   - 进入/提交确认前校验该 `event_id` 至少存在 1 条 `event_match_check(check_type=1)` 记录，否则拦截并提示“请先进行告警核实，再进行异常确认”。
   - 展示所有用户的核实记录，按 `check_time DESC, check_id DESC` 排序；多条记录的核实结果不一致时，核实结果列突出显示。
   - 异常详情可编辑，≤300 字符；处理方法默认不选中，可选“确认为比赛异常（`confirmResult=1`）”或“解除告警（`confirmResult=2`）”。
   - 选择“确认为比赛异常”时必填级联异常原因，完整 11 个一级原因及 22 个二级原因与排序已从 `SRC-PRD13` L93～L118（并与 `ExceptionCauseEnum` / `ExceptionCauseDetailEnum` 一致）确认：`天气`（天气原因/恶劣天气）、`球员`（球员健康原因/球员罢赛）、`球迷`（球迷骚乱/球迷健康原因/球迷看台医疗原因）、`裁判`（裁判原因/裁判健康原因）、`伤病`（主队健康原因/客队健康原因/紧急医疗原因）、`交通`（交通原因）、`战争`（战争原因）、`其它`（故/安全原因）、`赛程`（赛程调整）、`比赛设施`（球场积水/球场积雪/球场设施原因/球场损坏）、`政治`（政治原因），入库与展示以 `一级原因-二级原因` 拼接；前端级联下拉保障父子合法配对，后端分别校验一二级枚举并兼容历史单一级原因（`Q-007` 已确认）。
   - 确认为比赛异常后：① `task.confirm_result=1` 并记录 `confirm_time`/`confirm_account`/`attribution_title`/`attribution_desc`，因异常变更模块共享 `task` 表，已开售比赛自动出现在变更管理-异常变更列表（状态为待执行 `task_status=0`）；② 根据异常类型回写 `s_match`（比赛提前→更新 `match_time`；比赛推迟→开赛时间变更更新 `match_time`，比赛状态变更更新状态为推迟；比赛延期→开赛时间变更同时更新 `match_time` 并更新状态为推迟，比赛状态变更更新状态为推迟；比赛中断/取消→分别更新状态为中断/取消；赛果争议→不更新 `s_match`；且上游事件规则已将状态变更型 `afterChangeStatus` 拼装为复合状态描述，故各类状态更新均保留赛程复合阶段码，如 `1303`/`1403`/`1603`，`Q-007` 已确认）；③ 调用 `batchMatchupDrawReviewService.resetBatchReviewStatusByMatchId` 将包含该比赛的所有赛果批次审核状态（`bd_batch_matchup_draw_review.review_status`）重置为 `0`（未审核）。
   - 解除告警后：允许请求传 `attributionDesc: ""` 且不传 `attributionTitle`，更新 `task.confirm_result=2`、`task.task_status=3`（已取消），不更新 `s_match`，不进入变更管理，不重置赛果批次审核状态。
6. **告警详情、备注与第 13 轮修改详情（PBL-638，已结合 `Q-002`、`Q-008` 确认）**：
   - 告警详情：上半区（分隔线以上）展示告警基础信息（告警类型、异常类型、告警渠道、告警时间、异常详情）、比赛详情表（变动前/变动后 9 列，同告警核实）及核实情况表（核实结果、复核渠道、核实人员、核实时间，不含已废弃截图）；下半区（分隔线以下）在 `confirm_result=0`（未确认）时为空，在已确认/已解除时展示异常原因（`一级原因-二级原因`）、确认状态、确认人员、确认时间、备注；已解除状态下空异常原因前端显空，空或空字符串异常详情前端显 `"-"`。
   - 备注：在已确认/已解除告警上弹出，信息同告警详情，可编辑备注 ≤300 字符，点击【保存】调用 `POST /data-backend/monitor/remark` 更新 `task.task_remark` 并关闭弹窗刷新页面；点击【取消】关闭弹窗不更新；因该接口同时复用于预警管理备注，后端仅校验 `taskId` 存在与长度 ≤300 字符、允许传空清空且不校验 `confirm_result`（前端按钮控制终态入口，`Q-008` 已确认）。
   - 修改详情（PBL-638）：在已确认/已解除告警上点击【修改】弹出，信息同告警详情，可编辑异常详情 ≤300 字符；点击【保存】调用 `POST /data-backend/monitor/attribution-desc`，后端通过 `SELECT ... FOR UPDATE` 锁定 `task` 记录，校验 `taskId` 非空、`attributionDesc` 非纯空白（含 ASCII 与 Unicode 全角空白）且长度 ≤300、`confirm_result IN (1, 2)`，仅更新 `task.attribution_desc`（不修改 `s_event.identity_data`、确认时间、异常原因或备注），关闭弹窗并刷新页面；变更管理侧读取 `task.attribution_desc` 也将同步体现最新文本。
7. **权限与操作日志（`SRC-PRD13` L5980～L5983、L6194、L6211、L6277；PBL-639，已结合 `Q-009`、`Q-010` 确认）**：
   - 系统权限功能点：`异常管理 > 告警管理` 包含 `查询；核实；确认；备注；✅修改✅`；未开启模块任何权限时整个菜单隐藏。
   - 权限验证分工：功能测试中以文字清晰描述前置用户权限（如“具备/不具备告警管理-修改权限的用户”、“具备告警核实权限的用户 A/B”、“具备异常确认权限的用户”）验证按钮展示与交互控制；API 类接口自动化技能不重复覆盖权限校验。
   - 操作日志：监控备注（`/data-backend/monitor/remark`）、告警核实（`/data-backend/event-match-check`）、异常确认（`/data-backend/event-match-check/event/confirm`）已在 `OperationTypeEnum` 定义；修改详情按 PRD L5983 预期校验 `异常管理 - 修改详情`（备注：现行 `OperationTypeEnum` 尚未补录 `/data-backend/monitor/attribution-desc`，实测若退化写入 `POST`+URI 直接按缺陷反馈）。

## 已确认的理解边界

- 告警管理只处理**人工添加**的比赛异常告警（由监控记录新增异常产生，创建账号在 `toto_account` 中）；系统自动采集事件（贝泰/纳米）仅在事件管理中可见，不进入告警管理列表。
- 告警列表中的“确认状态 ~~支持多选~~”、告警核实中的“~~点击截图...~~”、异常确认中的“~~截图~~”“~~比赛腰斩~~”“~~球队变更~~”、告警详情中的“~~点击图片，展示大图~~”均带删除线，按 `SRC-SPEC-MARK` 不作为生效需求断言。
- 比赛详情变动前后展示中，`s_match` 当前实时状态不作为“变动前比赛状态”展示，变动前状态固定显示 `"-"`。
- 实码与 PRD 存在差异或原型外链图片细节不可见时，不自行脑补或以代码覆盖 PRD，全部显式登记在 `03-clarification-questions.md`（`Q-001`～`Q-010`）。

## 告警管理接口与数据契约边界

- **只读与写入接口分层**：告警列表与详情聚合统一通过 `GET /data-backend/monitor`（及核实页单条 `GET /data-backend/event-match-check/check-source-id`）；4 类写操作分别为告警核实（`POST /data-backend/event-match-check`，`checkType=1`）、异常确认（`POST /data-backend/event-match-check/event/confirm`）、告警备注（`POST /data-backend/monitor/remark`）、修改详情（`POST /data-backend/monitor/attribution-desc`）。
- **表所有权与副作用边界**：告警核实仅写 `event_match_check`；异常确认写 `task`（含 `audit_task`），并在确认为比赛异常时联动写 `s_match` 与 `bd_batch_matchup_draw_review`；备注仅写 `task.task_remark`；修改详情仅写 `task.attribution_desc`（含悲观行锁与 `audit_task`）。任何告警管理写操作都不直接写 `task_operation_record`（该表由下游变更管理-新建处理写入）。
- **前端与后端校验边界**：按钮置灰/隐藏、默认回显、弹窗关闭刷新、核实不一致标色、变动字段高亮、官媒超链下拉属 UI/交互契约；空值/长度/枚举/状态门禁/并发锁/跨表联动属后端接口与数据库契约。

## 原文、上下文和验证信息的边界

| 信息类型 | 保存位置 | 示例 |
|---|---|---|
| 需求原文单元 | `02-sentence-test-point-map.md` | 按 6 个子模块分组的 `RSU-001`～`RSU-027` 原文映射 |
| 人工确认或范围结论 | `03-clarification-questions.md` | `Q-001`～`Q-010`（PRD/实码差异、原型明细、权限与日志缺口） |
| 功能链路或既有契约 | `context-cards/` | `FC-001`～`FC-004`（列表聚合、比赛变动前后、核实确认联动、备注与修改详情） |
| 数据闭包 | `data-closures/` | `DC-001`～`DC-004`（表角色、连接/过滤、数据状态、查询和清理契约） |
| 执行环境准备 | `03-clarification-questions.md` | 测试环境地址、监控组长/监控组员/赛程组多角色账号、权限 `#147` 入库确认 |

## 后续测试点生成输入规则

### 固定输入

1. `SRC-GLOBAL` 项目全局上下文全文。
2. `SRC-MOD` 当前模块需求全文。
3. `CTX` 中的模块背景、能力、已确认详细逻辑和理解边界。
4. 当前 `RSU-ID` 的完整映射行。

### 动态输入

1. 当前来源定位指向的实际内容（支持 `--submodule MOD-07-02-0X-...` 仅加载目标子模块范围内的 RSU 及对应依赖）。
2. 相关 `Q-ID` 的答案和状态。
3. 相关 `FC-ID` 和 `DC-ID` 的实际内容。
4. FC/DC 卡必须写全测试点阶段所需语义；卡内引用的 schema、SQL、API、代码或人工确认默认只作为追溯证据，由下游记录路径、用途和正文哈希。
5. 当前 RSU 需要的附件、配置、环境和跨 RSU 依赖。

只有当前 RSU 显式声明的资源加载正文；确需证据原文时，将聚焦资源 ID 直接写入 RSU 的“相关上下文”，不能依赖下游递归展开整份附件。

## 当前缺口

- 无（`Q-001`～`Q-010` 已全部人工确认并回填关闭，全部 6 个子模块的业务口径、原图明细、现行实码契约及环境配置入口均已就绪，`DC-001`～`DC-004` 均已升级为 `ready`；第 13 轮新增修改详情的 `OperationTypeEnum` 操作日志实码缺口已明确按 PRD L5983 预期作为实测必验断言，若未补齐直接提单）。
