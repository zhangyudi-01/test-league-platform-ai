# MOD-07-02 告警管理原文需求单元映射

## 定位

本文件保存 `MOD-07-02 告警管理`（涵盖 6 个子模块）“需求原文到原文单元”的无损映射，不是正式测试点、测试方案或测试用例。

- `RSU-ID` 表示 Requirement Source Unit，即原文需求单元；全模块统一连续编号 `RSU-001`～`RSU-027`，并在 `### RSU 映射` 下按 6 个子模块 `#### <子模块目录名>` 独立分组，支持下游全量或按单个子模块（`--submodule`）精准消费。
- 先按语义完整契约拆分；来源编号、子规则或条款只是边界线索，不按标点、换行或最小编号项机械断句。
- `原文内容` 保持来源可见文字，多行复合契约仅使用 `<br>` 拼接，不改写成断言，不提前生成测试点。
- `父级条件（原文）` 只放理解当前单元所需的最小条件/触发/状态/范围；可独立观察的父级动作或结果均已完整出现在对应父级 RSU 的 `原文内容` 中。
- 人工确认使用 `Q-ID`，功能链路和契约使用 `FC-ID`，数据闭包使用 `DC-ID`，不伪装成需求原文。

## 引用入口

| 资源 ID | 可点击文件 | 定位用途 |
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
| SRC-PBL13 | [第十三轮 PBL 需求列表](../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv) | PBL-638 与 PBL-639 验收标准 |
| SRC-SPEC-MARK | [需求包标记符号说明](../../../../global/source-materials/必读-需求包标记符号说明.md) | ✅/⭐/删除线生效优先级规范 |
| SRC-UPSTREAM-MON | [填写监控记录-新增异常函数](../../../../global/source-materials/automation-contracts/data-bff/match-monitoring/legacy-match-list/event-behavior/填写监控记录-新增异常函数.md) | 上游人工新增异常 `s_event.identity_data` 契约 |
| SRC-API-BACKEND | [data-backend OpenAPI](../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json) | 后端告警、核实、确认、备注、修改详情接口契约 |
| SRC-API-BFF | [data-bff OpenAPI](../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json) | BFF `/data-backend/*` 代理契约 |
| SRC-DB-SCHEMA | [最新实库 DDL](../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql) | 物理表结构、主键与索引证据 |
| SRC-DB13 | [第十三轮数据库设计与权限变更](../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md) | 权限 `#147 ycgl:gjgl:update` 定义 |
| SRC-CODE-MON-CTRL | [MonitorController](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/monitor/MonitorController.java) | `/monitor`、`/monitor/remark`、`/monitor/attribution-desc` 控制器 |
| SRC-CODE-CHK-CTRL | [EventMatchCheckController](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/monitor/EventMatchCheckController.java) | `/event-match-check`、`/event-match-check/check-source-id`、`/event-match-check/event/confirm` 控制器 |
| SRC-CODE-MON-QRY | [MonitorQueryService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MonitorQueryService.java) | 告警列表装配与排序、更新时间优先级 |
| SRC-CODE-MON-SVC | [MonitorService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MonitorService.java) | 备注与异常详情修改服务 |
| SRC-CODE-CHK-SVC | [EventMatchCheckService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/EventMatchCheckService.java) | 告警核实查询与提交校验 |
| SRC-CODE-CFM-SVC | [EventCheckService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/EventCheckService.java) | 异常确认校验与 `s_match`/批次审核联动 |
| SRC-CODE-EVT-SVC | [MatchEventService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MatchEventService.java) | 比赛变动前/后组装与主客队比分对齐 |
| SRC-CODE-TASK-REPO | [TaskRepository](../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/TaskRepository.java) | 告警列表原生 SQL 与悲观行锁 |
| SRC-CODE-PROXY | [ProxyController](../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java) | BFF 代理与操作日志切面 |
| SRC-CODE-OPLOG | [OperationTypeEnum](../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/OperationTypeEnum.java) | 异常管理操作日志枚举 |
| CTX | [模块 Context Pack](./01-context-pack.md) | 模块背景、能力、详细逻辑和边界 |
| Q-INDEX | [问题确认清单](./03-clarification-questions.md) | 问题、答案和状态 |
| FC-INDEX | [Context Cards](./context-cards/README.md) | 可复用局部上下文索引 |
| FC-001 | [FC-001 告警列表查询与聚合链路](./context-cards/FC-001-告警列表查询与聚合链路.md) | 列表查询、排序、官媒外链与按钮规则 |
| FC-002 | [FC-002 比赛详情变动前后展示链路](./context-cards/FC-002-比赛详情变动前后展示链路.md) | 跨 5 个子模块共享的比赛变动前后展示规则 |
| FC-003 | [FC-003 告警核实与异常确认联动链路](./context-cards/FC-003-告警核实与异常确认联动链路.md) | 核实幂等、确认门禁与下游联动规则 |
| FC-004 | [FC-004 备注与异常详情修改契约](./context-cards/FC-004-备注与异常详情修改契约.md) | 备注与第 13 轮 PBL-638 异常详情修改契约 |
| DC-INDEX | [Data Closures](./data-closures/README.md) | 数据闭包索引和状态 |
| DC-001 | [DC-001 告警列表与详情聚合数据闭包](./data-closures/DC-001-告警列表与详情聚合数据闭包.md) | 列表与详情只读聚合数据路径 |
| DC-002 | [DC-002 告警核实读写数据闭包](./data-closures/DC-002-告警核实读写数据闭包.md) | 告警核实读写数据路径 |
| DC-003 | [DC-003 异常确认与标准化比赛变更联动数据闭包](./data-closures/DC-003-异常确认与标准化比赛变更联动数据闭包.md) | 异常确认与跨表联动数据路径 |
| DC-004 | [DC-004 备注与异常详情修改数据闭包](./data-closures/DC-004-备注与异常详情修改数据闭包.md) | 备注与异常详情修改数据路径 |

## 当前模块原文单元

### 原文结构与拆分决策

本表先于 RSU 映射建立。它必须覆盖当前范围内的每个来源结构范围，明确该范围是独立契约、复合契约、字段碎片、结构容器、视觉占位符还是未决范围。`one-rsu` 恰好对应一个完整 RSU；`not-rsu` 不表示遗漏，而表示该来源范围不单独创建 RSU；字段碎片应在“对应 RSU”中写出吸收它的复合 RSU，纯容器或视觉占位符没有吸收 RSU 时写 `无`。建立 RSU 后反查所有父级条件：含动作、状态变化、跳转、提示、展示等可观察行为的完整父级文字，不能只存在于父级条件列。

| 来源范围 | 语义角色 | 拆分处理 | 对应 RSU | 判定理由 |
|---|---|---|---|---|
| SRC-MOD > 6个子模块章节标题与PBL索引 | structural-container | not-rsu | 无 | 章节标题与 PBL 索引属于文档导航和迭代元数据，本身不是独立可观察业务行为。 |
| SRC-MOD > 5张原型图片（告警列表/核实/确认/详情/备注） | visual-placeholder | not-rsu | 无 | 原型图片为视觉参考资料，不单独创建 RSU；5 张原图已完整查看并将上下半区字段与空值口径回填至 `Q-002`、`CTX`、`FC-002`。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 1 | composite-contract | one-rsu | RSU-001 | 6 项查询条件（告警类型、异常类型、核实状态、确认状态、告警时间、比赛编号）共同定义告警列表检索契约。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 2（总述与 2.1～2.5） | composite-contract | one-rsu | RSU-002 | 人工告警范围、双口径动态排序、分页与基础身份列（告警时间/告警类型/异常类型/比赛编号/运动项目）共同构成列表主契约。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 2.6～2.8 | composite-contract | one-rsu | RSU-003 | 赛事简称超链、开赛时间、主客队全称超链及北单赛程主客顺序共同定义列表赛程与官媒外链展示契约。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 2.9～2.10 | composite-contract | one-rsu | RSU-004 | 当前用户核实状态与全局确认状态共同定义列表状态列及多用户隔离口径。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 2.11 | independent-contract | one-rsu | RSU-005 | 更新时间的三级优先级取值规则（确认时间 > 本人核实时间 > 记录更新时间）是独立派生字段契约。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 3 | independent-contract | one-rsu | RSU-006 | 点击【详情】弹出详情框为独立行级交互入口。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 4 | independent-contract | one-rsu | RSU-007 | 未确认状态下【核实】【确认】按钮可用及弹窗入口为独立状态门禁契约。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 5 | independent-contract | one-rsu | RSU-008 | 已确认、已解除状态下【备注】与第 13 轮新增 `✅【修改】✅` 按钮可用及入口为独立状态门禁契约。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 6 | independent-contract | one-rsu | RSU-009 | 点击【重置】仅重置查询条件为默认值且不刷新查询结果为独立交互契约。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 1 | independent-contract | one-rsu | RSU-010 | 点击列表核实弹出核实界面及仅实现比赛异常的范围限定构成独立入口契约。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 2（总述与 2.1） | composite-contract | one-rsu | RSU-011 | 比赛详情变动前底板信息（赛程字段、状态固定“-”、变动前比分与主客顺序）共同构成变动前展示契约。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 2.2 | composite-contract | one-rsu | RSU-012 | 比赛详情变动后事件字段覆盖、未记录字段回退及状态/时间/比分突出显示共同构成变动后展示契约。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 3～4 | composite-contract | one-rsu | RSU-013 | 核实结果选项与复核渠道下拉选项及默认状态共同构成核实表单输入契约。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 5（删除线截图上传） | structural-container | not-rsu | 无 | 整条规则已带删除线（`~~点击截图...~~`），按 `SRC-SPEC-MARK` 为已废弃历史内容，不单独建 RSU。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 6～7 | composite-contract | one-rsu | RSU-014 | 点击提交保存核实并更新当前用户已核实状态，与点击返回关闭弹窗不更新数据，共同构成提交/取消生命周期。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 8 | independent-contract | one-rsu | RSU-015 | 已核实状态再次进入时回显历史核实信息并支持重新编辑更新为独立契约（残留截图文案见 `Q-004`）。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 9 | independent-contract | one-rsu | RSU-016 | 告警为已确认状态时禁止编辑和提交核实信息为独立终态拦截契约（已解除拦截口径见 `Q-004`）。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 1 | composite-contract | one-rsu | RSU-017 | 点击确认入口、无人核实拦截提示、异常详情可编辑（≤300 字）及比赛详情/主客比分顺序共同构成确认页准入与详情契约。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 2 | composite-contract | one-rsu | RSU-018 | 各用户核实信息列表字段、核实时间/ID 倒序排序及核实结果不一致突出显示共同构成核实汇总契约。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 3～4 | composite-contract | one-rsu | RSU-019 | 处理方法选项（确认为比赛异常/解除告警）与确认为比赛异常时异常原因级联必填规则共同构成确认决策输入契约。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 5（总述与 5.1） | composite-contract | one-rsu | RSU-020 | 点击确认保存确认信息、更新告警为已确认或已解除以及已确认推送至变更管理共同构成确认落库与流转契约。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 5.2 | composite-contract | one-rsu | RSU-021 | 已确认时按异常类型（提前/推迟/延期/中断/取消/赛果争议）回写标准化比赛开赛时间或状态的完整矩阵构成独立联动契约。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 6 | independent-contract | one-rsu | RSU-022 | 点击返回关闭确认弹窗且不更新数据为独立取消契约。 |
| SRC-MOD > MOD-07-02-04-告警详情 > 业务规则 1 | composite-contract | one-rsu | RSU-023 | 告警详情比赛异常范围、比赛详情复用、非终态下半区为空及异常原因“一级-二级”分隔共同构成详情展示契约。 |
| SRC-MOD > MOD-07-02-04-告警详情 > 业务规则 2（删除线查看大图） | structural-container | not-rsu | 无 | 整条规则已带删除线（`~~点击图片，展示大图。~~`），按 `SRC-SPEC-MARK` 为已废弃历史内容，不单独建 RSU。 |
| SRC-MOD > MOD-07-02-05-备注 > 业务规则 1 | independent-contract | one-rsu | RSU-024 | 点击列表备注弹出备注框且信息复用告警详情为独立入口与展示契约。 |
| SRC-MOD > MOD-07-02-05-备注 > 业务规则 2～4 | composite-contract | one-rsu | RSU-025 | 备注可编辑（≤300 字符）、点击保存更新并刷新、点击取消关闭不更新共同构成备注编辑生命周期。 |
| SRC-MOD > MOD-07-02-06-修改详情 > 业务规则 1 | independent-contract | one-rsu | RSU-026 | 点击列表【修改】弹出修改详情框且信息复用告警详情为第 13 轮 PBL-638 独立入口与展示契约。 |
| SRC-MOD > MOD-07-02-06-修改详情 > 业务规则 2～4 | composite-contract | one-rsu | RSU-027 | 异常详情可编辑（≤300 字符）、点击保存更新并刷新、点击取消关闭不更新共同构成第 13 轮 PBL-638 修改详情生命周期。 |

### RSU 映射

#### MOD-07-02-01-告警列表

| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |
|---|---|---|---|---|---|---|---|
| RSU-001 | 无 | 1. 查询条件包括：<br>1. 告警类型，通过下拉框选择，包含，全部、比赛异常、数据异常，默认为全部；<br>2. 异常类型，通过下拉框选择，包含，全部、比赛提前、比赛推迟、比赛延期、比赛中断、比赛腰斩、比赛取消、球队变更、赛果争议，默认为全部；<br>3. 核实状态，通过下拉框选择，包含，未核实、已核实，默认全选；<br>4. 确认状态，通过下拉框选择，包含，未确认、已确认、已解除，~~支持多选~~，默认全选；<br>5. 告警时间，可选择时间范围，默认为空；<br>6. 比赛编号，支持模糊查询，忽略英文大小写，默认为空。 | SRC-MOD | MOD-07-02-01-告警列表 > 业务规则 1 | FC-001、DC-001 | Q-003 | captured |
| RSU-002 | 无 | 2. 查询结果为符合查询条件的告警列表（仅人工添加的告警），默认按告警时间倒序、开赛时间正序排列，查询条件确认状态选择已确认、已解除时，按确认时间倒序、开赛时间正序排列（与变更模块统一），支持分页，包含以下信息：<br>1. 告警时间；<br>2. 告警类型；<br>3. 异常类型，无数据时显示“-”；<br>4. 比赛编号，无数据时显示“-”；<br>5. 运动项目； | SRC-MOD | MOD-07-02-01-告警列表 > 业务规则 2（总述与 2.1～2.5） | FC-001、DC-001 | Q-001、Q-003 | captured |
| RSU-003 | 查询结果为符合查询条件的告警列表（仅人工添加的告警） | 6. 赛事简称，赛程信息中比赛所属赛季对应的北单简称，为超链接样式（具体规则同赛程草稿）；<br>7. 开赛时间，赛程信息中的开赛时间；<br>8. 主队全称、客队全称，赛程信息中比赛所属赛季关联的球队北单全称，为超链接样式（具体规则同赛程草稿）；主客队顺序与北单赛程一致； | SRC-MOD | MOD-07-02-01-告警列表 > 业务规则 2.6～2.8 | FC-001、DC-001 | 无 | captured |
| RSU-004 | 查询结果为符合查询条件的告警列表（仅人工添加的告警） | 9. 核实状态，显示**当前用户**的核实状态；<br>10. 确认状态，所有用户均显示对应状态； | SRC-MOD | MOD-07-02-01-告警列表 > 业务规则 2.9～2.10 | FC-001、DC-001 | Q-010 | captured |
| RSU-005 | 查询结果为符合查询条件的告警列表（仅人工添加的告警） | 11. 更新时间，优先显示异常确认的时间，其次为当前用户异常核实的时间，然后是当前记录的更新时间。 | SRC-MOD | MOD-07-02-01-告警列表 > 业务规则 2.11 | FC-001、DC-001 | 无 | captured |
| RSU-006 | 无 | 3. 点击【详情】，弹出详情框，详见后续章节； | SRC-MOD | MOD-07-02-01-告警列表 > 业务规则 3 | FC-001、FC-002、DC-001 | Q-002 | captured |
| RSU-007 | 无 | 4. 未确认状态时，【核实】、【确认】按钮可用，点击时弹出对应的操作框，详见后续章节； | SRC-MOD | MOD-07-02-01-告警列表 > 业务规则 4 | FC-001、FC-003、DC-002、DC-003 | Q-010 | captured |
| RSU-008 | 无 | 5. 已确认、已解除时，【备注】、✅【修改】✅按钮可用，点击时弹出备注框，详见后续章节。 | SRC-MOD | MOD-07-02-01-告警列表 > 业务规则 5 | FC-001、FC-004、DC-004 | Q-008、Q-009、Q-010 | captured |
| RSU-009 | 无 | 6. 点击【重置】按钮，则将查询条件重置为默认值，不刷新查询结果。 | SRC-MOD | MOD-07-02-01-告警列表 > 业务规则 6 | FC-001 | 无 | captured |

#### MOD-07-02-02-告警核实

| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |
|---|---|---|---|---|---|---|---|
| RSU-010 | 无 | 1. 点击列表中的核实，弹窗显示核实界面，包含该比赛的告警详情；（仅实现告警类型为比赛异常） | SRC-MOD | MOD-07-02-02-告警核实 > 业务规则 1 | FC-002、FC-003、DC-001、DC-002 | Q-002 | captured |
| RSU-011 | 无 | 2. 比赛详情显示变动前后的信息<br>变动前信息，~~为产生告警前的比赛信息；~~<br>比赛编号、运动项目、赛事简称、开赛时间、主客队显示赛程信息；主客队顺序与赛程一致；<br>比赛状态显示“-”；<br>比分显示事件的变动前比分字段，无则显示“-”；比分顺序与主客队一致； | SRC-MOD | MOD-07-02-02-告警核实 > 业务规则 2（总述与 2.1） | FC-002、DC-001 | 无 | captured |
| RSU-012 | 2. 比赛详情显示变动前后的信息 | 2. 变动后信息，根据产生告警的事件，获取事件相关的字段，事件未记录的字段取变动前信息；~~比赛方变更事件主客队顺序与事件记录一致~~，其他事件主客队顺序与赛程一致；<br>~~比赛方变更，突出显示球队；~~<br>比赛状态变更，突出显示比赛状态；<br>开赛时间变更，突出显示开赛时间；<br>比分变更，突出显示比分；比分顺序与主客队一致； | SRC-MOD | MOD-07-02-02-告警核实 > 业务规则 2.2 | FC-002、DC-001 | 无 | captured |
| RSU-013 | 无 | 3. 核实结果可选择：确有变动、无变动；默认未选中；<br>4. 复核渠道，通过下拉框选择，包括：请选择、联赛官网、当地媒体、俱乐部官网、官方社交媒体，默认为请选择； | SRC-MOD | MOD-07-02-02-告警核实 > 业务规则 3～4 | FC-003、DC-002 | Q-005 | captured |
| RSU-014 | 无 | 6. 点击提交后，保存核实信息，更新**当前用户**对应比赛为已核实；<br>7. 点击返回，关闭弹窗，不更新数据； | SRC-MOD | MOD-07-02-02-告警核实 > 业务规则 6～7 | FC-003、DC-002 | Q-005、Q-010 | captured |
| RSU-015 | 无 | 8. 若比赛为已核实状态，核实结果、复核渠道、截图则显示之前的核实信息；可编辑和更新核实信息； | SRC-MOD | MOD-07-02-02-告警核实 > 业务规则 8 | FC-003、DC-002 | Q-004 | captured |
| RSU-016 | 无 | 9. 当前告警为“已确认”状态时，不可编辑和提交核实信息。 | SRC-MOD | MOD-07-02-02-告警核实 > 业务规则 9 | FC-003、DC-002 | Q-004 | captured |

#### MOD-07-02-03-异常确认

| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |
|---|---|---|---|---|---|---|---|
| RSU-017 | 无 | 1. 点击列表中的确认，弹窗显示确认界面，比赛详情显示规则同告警核实章节；（仅实现告警类型为比赛异常）<br>告警无人核实时，提示“请先进行告警核实，再进行异常确认”，不显示确认界面；<br>异常详情可编辑，支持汉字、字母、数字和字符，长度小于等于 300 个字符数;<br>主客队顺序与北单赛程一致；比分顺序与主客队一致。 | SRC-MOD | MOD-07-02-03-异常确认 > 业务规则 1 | FC-002、FC-003、DC-001、DC-003 | Q-006 | captured |
| RSU-018 | 无 | 2. 系统展示对应比赛各用户的核实信息，按核实时间倒序，核实记录 ID 倒序排列，包括：<br>1. 核实结果，不一致时突出显示；<br>2. 复核渠道；<br>3. 核实人员；<br>4. 核实时间；<br>5. ~~截图~~。 | SRC-MOD | MOD-07-02-03-异常确认 > 业务规则 2 | FC-003、DC-002、DC-003 | Q-010 | captured |
| RSU-019 | 无 | 3. 处理方法可选择：确认为比赛异常、解除告警，默认不选中；<br>4. 处理方法选中“确认为比赛异常”时，须输入异常原因；<br>1. 异常原因，通过级联下拉框选择，~~包括：请选择、天气、球员、球迷、裁判、伤病、健康、交通、政治、战争、其它、赛程、比赛设施、未知，~~默认为请选择，具体内容及排序见[《竞猜赛事运营系统需求PRD文档》](https://alidocs.dingtalk.com/i/nodes/l6Pm2Db8Dag2Yp5OC7GLn35qWxLq0Ee4?utm_scene=team_space&iframeQuery=anchorId%3Duu_mnzvnlj9xgeun19eoia)； | SRC-MOD | MOD-07-02-03-异常确认 > 业务规则 3～4 | FC-003、DC-003 | Q-006、Q-007 | captured |
| RSU-020 | 无 | 5. 点击确认后，保存确认信息，根据处理方法更新告警为已确认或已解除；<br>1. 已确认时，推送比赛异常信息至变更管理，详见变更管理章节； | SRC-MOD | MOD-07-02-03-异常确认 > 业务规则 5（总述与 5.1） | FC-003、DC-003 | Q-006、Q-010 | captured |
| RSU-021 | 5. 点击确认后，保存确认信息，根据处理方法更新告警为已确认或已解除； | 2. 已确认时，根据异常类型更新标准化比赛的相应信息；<br>1. 比赛提前，更新开赛时间；<br>2. 比赛推迟，若为开赛时间变更事件则更新开赛时间，若为比赛状态变更事件则更新比赛状态为推迟；<br>3. 比赛延期，若为开赛时间变更事件则更新开赛时间、并更新比赛状态为推迟，若为比赛状态变更事件则更新比赛状态为推迟；<br>4. 比赛中断、~~比赛腰斩~~、比赛取消，分别更新比赛状态为中断、~~腰斩~~、取消；<br>5. ~~球队变更~~、赛果争议，不更新。 | SRC-MOD | MOD-07-02-03-异常确认 > 业务规则 5.2 | FC-003、DC-003 | Q-007 | captured |
| RSU-022 | 无 | 6. 点击返回，关闭弹窗，不更新数据。 | SRC-MOD | MOD-07-02-03-异常确认 > 业务规则 6 | FC-003 | 无 | captured |

#### MOD-07-02-04-告警详情

| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |
|---|---|---|---|---|---|---|---|
| RSU-023 | 无 | 1. 告警详情信息如上图所示（仅实现告警类型为比赛异常）<br>比赛详情显示规则同告警核实章节；<br>确认状态非已确认、已解除时，下半区的内容显示空；<br>异常原因，一级原因和二级原因通过“-”分隔。 | SRC-MOD | MOD-07-02-04-告警详情 > 业务规则 1 | FC-002、DC-001 | Q-002 | captured |

#### MOD-07-02-05-备注

| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |
|---|---|---|---|---|---|---|---|
| RSU-024 | 无 | 1. 点击列表中的备注，弹出备注框，包含的信息同告警详情； | SRC-MOD | MOD-07-02-05-备注 > 业务规则 1 | FC-002、FC-004、DC-001、DC-004 | Q-002、Q-008 | captured |
| RSU-025 | 无 | 2. 可编辑备注信息，最多可输入300 字符；<br>3. 点击【保存】，更新备注信息，关闭弹窗并刷新页面；<br>4. 点击【取消】，关闭弹窗，不更新数据。 | SRC-MOD | MOD-07-02-05-备注 > 业务规则 2～4 | FC-004、DC-004 | Q-008、Q-010 | captured |

#### MOD-07-02-06-修改详情

| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |
|---|---|---|---|---|---|---|---|
| RSU-026 | 无 | 1. 点击列表中的【修改】，弹出修改详情框，包含的信息同告警详情； | SRC-MOD | MOD-07-02-06-修改详情 > 业务规则 1 | FC-002、FC-004、DC-001、DC-004 | Q-002、Q-009 | captured |
| RSU-027 | 无 | 2. 异常详情可编辑，支持汉字、字母、数字和字符，长度小于等于 300 个字符数；<br>3. 点击【保存】，更新异常详情，关闭弹窗并刷新页面；<br>4. 点击【取消】，关闭弹窗，不更新数据。✅ | SRC-MOD | MOD-07-02-06-修改详情 > 业务规则 2～4 | FC-004、DC-004 | Q-009、Q-010 | captured |

## 原文来源覆盖检查

本表只检查原始资料是否已映射、待补充或明确排除，用于防遗漏复核；不保存人工结论和验证步骤，也不作为单个 RSU 的直接输入。

与拆分决策表使用完全相同的 `SRC-ID > 语义范围` 对账：`one-rsu -> mapped`、`not-rsu -> not-rsu`、`pending -> pending|pending-context`；RSU 引用必须一致，`pending` 必须关联未关闭的 `Q-ID`。

| 原文来源范围 | 处理结果 | 对应 RSU/问题 | 说明 |
|---|---|---|---|
| SRC-MOD > 6个子模块章节标题与PBL索引 | not-rsu | 无 | 章节标题与 PBL 元数据不构成独立业务行为。 |
| SRC-MOD > 5张原型图片（告警列表/核实/确认/详情/备注） | not-rsu | 无 | 原型图片为视觉参考占位符，已完成查看并回填至 `Q-002`。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 1 | mapped | RSU-001 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 2（总述与 2.1～2.5） | mapped | RSU-002 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 2.6～2.8 | mapped | RSU-003 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 2.9～2.10 | mapped | RSU-004 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 2.11 | mapped | RSU-005 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 3 | mapped | RSU-006 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 4 | mapped | RSU-007 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 5 | mapped | RSU-008 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-01-告警列表 > 业务规则 6 | mapped | RSU-009 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 1 | mapped | RSU-010 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 2（总述与 2.1） | mapped | RSU-011 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 2.2 | mapped | RSU-012 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 3～4 | mapped | RSU-013 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 5（删除线截图上传） | not-rsu | 无 | 删除线已废弃条款，按 `SRC-SPEC-MARK` 不生效。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 6～7 | mapped | RSU-014 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 8 | mapped | RSU-015 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-02-告警核实 > 业务规则 9 | mapped | RSU-016 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 1 | mapped | RSU-017 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 2 | mapped | RSU-018 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 3～4 | mapped | RSU-019 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 5（总述与 5.1） | mapped | RSU-020 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 5.2 | mapped | RSU-021 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-03-异常确认 > 业务规则 6 | mapped | RSU-022 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-04-告警详情 > 业务规则 1 | mapped | RSU-023 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-04-告警详情 > 业务规则 2（删除线查看大图） | not-rsu | 无 | 删除线已废弃条款，按 `SRC-SPEC-MARK` 不生效。 |
| SRC-MOD > MOD-07-02-05-备注 > 业务规则 1 | mapped | RSU-024 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-05-备注 > 业务规则 2～4 | mapped | RSU-025 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-06-修改详情 > 业务规则 1 | mapped | RSU-026 | 已按对应 RSU 保留完整原文和语义范围。 |
| SRC-MOD > MOD-07-02-06-修改详情 > 业务规则 2～4 | mapped | RSU-027 | 已按对应 RSU 保留完整原文和语义范围。 |

## 后续使用规则

每次固定读取：

1. `SRC-GLOBAL` 项目全局上下文全文。
2. `SRC-MOD` 当前模块需求全文。
3. `CTX` 中的模块背景、能力、已确认详细逻辑和理解边界。
4. 当前 `RSU-ID` 的完整映射行（按子模块范围执行时，仅加载目标 `#### <子模块>` 分组下的 RSU）。

再解析并读取当前 RSU 显式声明的 Q、FC、DC、来源片段、附件、API、数据库、配置、环境和必要跨 RSU 映射。FC/DC 卡内引用入口和依据资源只作为追溯证据保留路径、用途和正文哈希，不自动展开全文或继承其他 RSU 的动态依赖；确需来源正文时，将聚焦资源 ID 直接加入当前 RSU 的“相关上下文”。
