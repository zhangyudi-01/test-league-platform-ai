# MOD-06-01-01 比赛列表原文需求单元映射

## 定位

本文件保存 `MOD-06-01-01 比赛列表` 需求原文到语义完整原文单元（`RSU-ID`）的无损映射，不改写需求原文，不提前生成测试点、测试方案或测试用例。

## 引用入口

| 资源 ID | 可点击文件 | 定位用途 |
|---|---|---|
| SRC-MOD | [当前模块需求](../00-module-requirement-pack.md) | 比赛列表全部需求原文（第 15 轮 PRD 第 1737～1824 行） |
| SRC-GLOBAL | [项目全局上下文](../../../../../global/project-context.md) | 权威优先级、状态机与测试规范 |
| SRC-PRD15 | [第 15 轮冲刺 PRD](../../../../../global/source-materials/current-requirement/竞猜赛事运营系统需求PRD文档-15轮冲刺.md) | 通用规则、相邻子模块与权限性能条款定位 |
| SRC-API-BACKEND | [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json) | `/s-match` 与 `/s-match/attention` 接口契约 |
| SRC-API-BFF | [data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json) | BFF 代理契约对照 |
| SRC-DB-LIVE | [实时数据库查询入口](../../../../../tools/db_schema/db_inspect.py) | 实库表结构、索引与字典核验证据（2026-12-15） |
| SRC-CODE-CTRL | [SMatchController](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/monitor/SMatchController.java) | 接口入口与参数校验 |
| SRC-CODE-SVC | [SMatchService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/SMatchService.java) | 主列表与需关注比赛聚合实现 |
| SRC-CODE-REPO | [SMatchRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SMatchRepository.java) | 主列表与未开奖查询 SQL |
| SRC-CODE-EVENT-REPO | [SEventRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SEventRepository.java) | 事件计数与行标色事件 SQL |
| SRC-CODE-REMARK-REPO | [MMatchRemarkRepository](../../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/MMatchRemarkRepository.java) | 监控备注（`remark_type=3`）查询 |
| SRC-CODE-STATUS | [SMatchStatus](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/SMatchStatus.java) | 复合状态与开奖状态集合 |
| SRC-CODE-DRAFT-SVC | [BDBatchMatchupDraftService](../../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/schedule/BDBatchMatchupDraftService.java) | 球队名称、外链与排序补充查询 |
| SRC-CODE-BFF-PROXY | [ProxyController](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java) | BFF 代理路由注册 |
| SRC-CODE-BFF-PERM | [PermissionMetadataService](../../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/service/auth/PermissionMetadataService.java) | BFF 权限绑定规则 |
| SRC-OLD-LIST-TEST | [既有监控列表测试脚本](../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/test_get_monitoring_list.py) | `/data-backend/s-match` 既有动态预期与断言参考 |
| SRC-OLD-LIVE-TEST | [既有比赛进程测试脚本](../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/test_get_match_live.py) | `/data-backend/s-match/live` 既有脚本参考 |
| SRC-OLD-CONFTEST | [既有监控测试 Fixture](../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/conftest.py) | 独立奖期赛程造数与清理参考 |
| SRC-AUTO-LIST-ANALYSIS | [历史列表数据准备分析 V2](../../../../../global/source-materials/automation-contracts/data-bff/match-monitoring/legacy-match-list/查询结果数据准备需求分析V2.md) | 历史数据准备分析参考 |
| SRC-PROTO-MAIN | [比赛列表主界面原型](../assets/a8c4814d-9129-4a19-9147-c2f6cdd453c7.png) | 主列表视觉定位参考 |
| SRC-PROTO-ATTENTION | [需关注比赛弹窗原型](../assets/d5f4fcf7-c839-4d43-9ca4-c723d4a1e1f5.png) | 需关注比赛弹窗视觉定位参考 |
| CTX | [模块 Context Pack](./01-context-pack.md) | 模块背景、能力、详细逻辑和边界 |
| Q-INDEX | [问题确认清单](./03-clarification-questions.md) | 问题、答案和状态 |
| FC-INDEX | [Context Cards](./context-cards/README.md) | 可复用功能与契约卡片索引 |
| FC-001 | [北单监控主列表聚合与展示链路](./context-cards/FC-001-北单监控主列表聚合与展示链路.md) | 主列表聚合、三态、live、五类计数、标色与筛选 |
| FC-002 | [关注比赛统计与提示弹窗链路](./context-cards/FC-002-关注比赛统计与提示弹窗链路.md) | 第 15 轮 PBL658 关注比赛统计与弹窗链路 |
| FC-003 | [既有监控接口测试基线与进程衔接参考](./context-cards/FC-003-既有监控接口测试基线与进程衔接参考.md) | 既有自动化基线与复用边界 |
| DC-INDEX | [Data Closures](./data-closures/README.md) | 最小业务数据闭包索引 |
| DC-001 | [北单监控主列表聚合数据闭包](./data-closures/DC-001-北单监控主列表聚合数据闭包.md) | 主列表查询与派生字段数据闭包 |
| DC-002 | [需关注比赛统计数据闭包](./data-closures/DC-002-需关注比赛统计数据闭包.md) | 需关注比赛统计数据闭包 |

## 当前模块原文单元

### 原文结构与拆分决策

| 来源范围 | 语义角色 | 拆分处理 | 对应 RSU | 判定理由 |
|---|---|---|---|---|
| SRC-MOD > 章节标题与 PBL 索引 | structural-container | not-rsu | 无 | 章节标题与 `PBL658` 元数据标记不构成独立业务契约。 |
| SRC-MOD > 原型（主列表） | visual-placeholder | not-rsu | 无 | 主列表原型图片本身无文本规则，作为功能验证视觉参考。 |
| SRC-MOD > 业务规则 1 | structural-container | not-rsu | 无 | `1. 查询条件包括：` 仅引出后续 6 个独立查询控件。 |
| SRC-MOD > 业务规则 1.1 | independent-contract | one-rsu | RSU-001 | 奖期下拉控件包含选项内容、排序及用户记忆默认值完整契约。 |
| SRC-MOD > 业务规则 1.2 | independent-contract | one-rsu | RSU-002 | 自动刷新下拉控件包含选项、默认值及刷新保留勾选规则。 |
| SRC-MOD > 业务规则 1.3 | independent-contract | one-rsu | RSU-003 | 运动项目控件包含多选与默认全选规则。 |
| SRC-MOD > 业务规则 1.4 | independent-contract | one-rsu | RSU-004 | 编号范围控件包含输入限制、位数上限、默认值及同值边界规则。 |
| SRC-MOD > 业务规则 1.5 | independent-contract | one-rsu | RSU-005 | 开赛时间控件包含精度、默认值及选日期后的默认时分秒补全规则。 |
| SRC-MOD > 业务规则 1.6 | independent-contract | one-rsu | RSU-006 | 游戏筛选控件包含选项枚举、来源及默认全选规则。 |
| SRC-MOD > 业务规则 2、2.7～2.12 | composite-contract | one-rsu | RSU-007 | 列表范围、排序分页及基础标识时间列（编号、运动项目、赛事级别、赛事简称、轮次、开赛时间）共同组成主列表基础行契约。 |
| SRC-MOD > 业务规则 2.13 | composite-contract | one-rsu | RSU-008 | 主客队全称名称回退、外链样式及未审核/已审核/已确认三态顺序子项共同组成不可分割契约。 |
| SRC-MOD > 业务规则 2.14 | independent-contract | one-rsu | RSU-009 | 主客队排名来源、空值不显示及与主客队顺序对齐构成独立契约。 |
| SRC-MOD > 业务规则 2.15 | composite-contract | one-rsu | RSU-010 | 比赛状态/开奖状态映射与足球比赛中贝泰直播时钟 4 条子规则共同构成状态展示契约。 |
| SRC-MOD > 业务规则 2.16 | independent-contract | one-rsu | RSU-011 | 半场/全场比分三级优先级、空值占位与顺序规则构成独立契约。 |
| SRC-MOD > 业务规则 2.17 | independent-contract | one-rsu | RSU-012 | 赛果状态按未确认/已确认区分当前用户与全员显示构成独立契约。 |
| SRC-MOD > 业务规则 2.19～2.23 | composite-contract | one-rsu | RSU-013 | 告警、变更、预警、事件、备注五类监控计数列共同构成主列表计数聚合展示与超链接样式契约。 |
| SRC-MOD > 业务规则 2.25 | unresolved | pending | 无 | PRD 规则 2 排序与规则 22 已删除置顶但 2.25 未加删除线，主列表原型与后端亦无该字段，需待 `Q-002` 确认是否已废弃。 |
| SRC-MOD > 业务规则 4、4.26～4.31 | composite-contract | one-rsu | RSU-014 | 行背景标色的异常事件颜色映射、排除已解除、人工优先系统及主客队不一致绿底构成完整标色契约。 |
| SRC-MOD > 业务规则 5 | independent-contract | one-rsu | RSU-015 | 自动刷新仅更新数据并保留查询、筛选与滚动条位置构成独立契约。 |
| SRC-MOD > 业务规则 6 | independent-contract | one-rsu | RSU-016 | 点击【赛果表区间段】入口弹出计算框构成独立入口契约。 |
| SRC-MOD > 业务规则 7 | independent-contract | one-rsu | RSU-017 | 勾选比赛点击【填写监控记录】弹出填写框构成独立入口契约。 |
| SRC-MOD > 业务规则 8 | independent-contract | one-rsu | RSU-018 | 勾选比赛点击【赛果审核】弹出审核框构成独立入口契约。 |
| SRC-MOD > 业务规则 9 | independent-contract | one-rsu | RSU-019 | 勾选比赛点击【赛果确认】弹出确认框构成独立入口契约。 |
| SRC-MOD > 业务规则 10 | independent-contract | one-rsu | RSU-020 | 勾选比赛点击【批量确认】跳转赛果确认页构成独立入口契约。 |
| SRC-MOD > 业务规则 11 | independent-contract | one-rsu | RSU-021 | 勾选比赛点击【赛果回退】弹出回退框构成独立入口契约。 |
| SRC-MOD > 业务规则 13、13.32～13.40 | composite-contract | one-rsu | RSU-022 | 表头点击触发 9 列组合筛选（含赛事弹窗与各状态/计数枚举）共同构成表头筛选契约。 |
| SRC-MOD > 业务规则 14 | independent-contract | one-rsu | RSU-023 | 点击赛事简称、主队全称、客队全称外链在新标签页打开对应网站构成独立行为契约。 |
| SRC-MOD > 业务规则 15 | independent-contract | one-rsu | RSU-024 | 点击列表中的比赛状态弹出对应比赛进程信息构成独立入口契约。 |
| SRC-MOD > 业务规则 17 | independent-contract | one-rsu | RSU-025 | 点击列表告警超链接在新标签页打开告警管理页并筛选未确认告警构成独立跳转契约。 |
| SRC-MOD > 业务规则 18 | independent-contract | one-rsu | RSU-026 | 点击列表变更超链接在新标签页打开变更管理页并筛选待执行变更构成独立跳转契约。 |
| SRC-MOD > 业务规则 19 | independent-contract | one-rsu | RSU-027 | 点击列表预警超链接在新标签页打开预警管理页并展示对应比赛预警记录构成独立跳转契约。 |
| SRC-MOD > 业务规则 20 | independent-contract | one-rsu | RSU-028 | 点击列表事件超链接在新标签页打开事件管理页并展示对应比赛事件记录构成独立跳转契约。 |
| SRC-MOD > 业务规则 21 | independent-contract | one-rsu | RSU-029 | 点击列表备注超链接弹出备注框构成独立入口契约。 |
| SRC-MOD > 业务规则 23 | structural-container | not-rsu | 无 | `✅关注比赛统计：（15）✅` 仅用于组织第 15 轮增量 PBL658 规则分组。 |
| SRC-MOD > 业务规则 23.41 | independent-contract | one-rsu | RSU-030 | 关注比赛统计触发时机、整奖期未开奖+五类计数任一>0 口径及与列表筛选无关构成独立统计契约。 |
| SRC-MOD > 业务规则 23.42 | independent-contract | one-rsu | RSU-031 | 存在关注比赛时展示「有 {N} 场比赛需关注」按钮、不存在时不展示构成独立显隐契约。 |
| SRC-MOD > 业务规则 23.43 | independent-contract | one-rsu | RSU-032 | 点击关注按钮弹出「{奖期号}期需关注比赛」弹窗及其 12 列内容、排序与显示规则构成独立弹窗展示契约。 |
| SRC-MOD > 业务规则 23.43 原型图 | visual-placeholder | not-rsu | 无 | 需关注比赛弹窗原型截图作为视觉排版与纯文本/外链核对依据（`Q-001`）。 |
| SRC-MOD > 业务规则 23.44～23.47 | composite-contract | one-rsu | RSU-033 | 点击【关闭】置本次会话已读并隐藏按钮、自动刷新不重算、切奖期/刷新页面重置及保留列表状态共同构成完整已读生命周期契约。 |

### RSU 映射

| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |
|---|---|---|---|---|---|---|---|
| RSU-001 | 查询条件包括： | 1. 奖期，通过下拉框选择，包含系统中所有的奖期编号及其开售的游戏，按奖期 ID 倒序排列，默认选中当前用户之前选择的奖期，未选择时默认选中 ID 最大的奖期； | SRC-MOD | 业务规则 1.1 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-002 | 查询条件包括： | 2. 自动刷新，通过下拉框选择，包含：关、5s、10s、30s、1m、5m，默认为关；自动刷新时保留页面勾选的比赛； | SRC-MOD | 业务规则 1.2 | FC-001 | 无 | captured |
| RSU-003 | 查询条件包括： | 3. 运动项目，支持多选，默认选择全部； | SRC-MOD | 业务规则 1.3 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-004 | 查询条件包括： | 4. 编号范围，仅可输入数字，最多可输入4位，默认为空，范围支持输入相同编号； | SRC-MOD | 业务规则 1.4 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-005 | 查询条件包括： | 5. 开赛时间，可选择开始时间和结束时间，显示到分，默认为空，选择日期后默认时间为 00:00:00-23:59:59； | SRC-MOD | 业务规则 1.5 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-006 | 查询条件包括： | 6. 游戏，包含：全部、足球单场、胜负过关、下半场比分，从赛程的开售游戏中查找，默认选择全部。 | SRC-MOD | 业务规则 1.6 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-007 | 无 | 2. 查询结果为对应奖期下所有已开售批次的正式版比赛列表，按~~置顶状态~~、比赛编号正序排列，不分页，具体信息包括：<br>7. 编号，即比赛编号中的流水号，隐藏前几位 0，如“25051-0001-A123456”显示为“1”；<br>8. 运动项目；<br>9. 赛事级别，即比赛所属赛季对应的赛事级别，级别为空时不显示；<br>10. 赛事简称，赛程信息中比赛所属赛季对应的北单简称，为超链接样式（具体规则同赛程草稿）；<br>11. 轮次，赛程信息中的轮次；<br>12. 开赛时间，标准化比赛信息中的开赛时间； | SRC-MOD | 业务规则 2、2.7～2.12 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-008 | 无 | 13. 主队全称、客队全称，标准化比赛信息中的球队，名称显示比赛所属赛季关联的球队北单全称，为空时显示球队全称，为超链接样式（具体规则同赛程草稿）；~~主客队顺序与北单赛程一致；~~<br>赛果未审核时，主客队顺序与标准化比赛信息一致；<br>赛果已审核时，主客队顺序与当前用户审核结果的顺序一致；<br>赛果已确认时，主客队顺序与确认结果的顺序一致； | SRC-MOD | 业务规则 2.13 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-009 | 无 | 14. 主队排名、客队排名，标准比赛信息中的排名，无则不显示；排名顺序与主客队一致； | SRC-MOD | 业务规则 2.14 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-010 | 无 | 15. 比赛状态、开奖状态，根据标准化比赛信息中的比赛状态进行显示，映射关系详见“通用需求”；足球项目，比赛状态为“比赛中”，获取贝泰直播数据（live）中的 match\_clock、stoppage\_clock 和 match\_status 值；<br>4. 获取不到直播数据时，比赛状态显示“比赛中”；<br>5. match\_clock 为空时，比赛状态显示 match\_status 值，match\_status 为空时，显示“比赛中”；<br>6. match\_clock 非空，stoppage\_clock 为空时，若 match\_status 为live、1st\_half、2nd\_half、overtime、1st\_extra、2nd\_extra，则比赛状态显示 match\_clock 值，只显示分钟，示例：10'，否则显示 match\_status 值，match\_status 为空时，显示“比赛中”；<br>7. match\_clock 和 stoppage\_clock 均非空时，则显示 \{match\_clock\}\+\{stoppage\_clock\}，只显示分钟，示例：45'\+1'。 | SRC-MOD | 业务规则 2.15 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-011 | 无 | 16. 半场、全场比分，优先显示已确认的比分，其次为**当前用户**已审核的比分，之后是系统采集的开奖用的比分，无比分时显示“-”；比分顺序与主客队一致； | SRC-MOD | 业务规则 2.16 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-012 | 无 | 17. 赛果状态，未确认时，显示**当前用户**的审核状态，已确认时，所有用户均显示为已确认； | SRC-MOD | 业务规则 2.17 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-013 | 无 | 19. 告警，显示对应比赛未确认状态的告警条数（含比赛异常和数据异常），为超链接样式，条数为 0 时置灰；<br>20. 变更，显示对应比赛待执行~~和执行中~~状态的变更条数，为超链接样式，条数为 0 时置灰；（不含系统自动处理的任务）<br>预警，显示对应比赛的预警条数，为超链接样式，条数为 0 时置灰；<br>22. 事件，显示对应比赛的类型为比赛异常、预警，异常渠道为贝泰、纳米、~~同行~~，且时间节点为开售后的事件条数，为超链接样式，条数为 0 时置灰；<br>23. 备注，显示对应比赛的备注条数，为超链接样式； | SRC-MOD | 业务规则 2.19～2.23 | FC-001、FC-003、DC-001 | 无 | captured |
| RSU-014 | 无 | 4. 当比赛存在以下情况时，将比赛的背景填充为对应颜色：（存在系统事件未被标注的问题，方案待定）<br>存在时间节点为“开售后”、异常类型为“比赛提前”的事件时，填充为红色；<br>27. 存在时间节点为“开售后”、异常类型为“比赛推迟”的事件时，填充为黄色；<br>28. 存在时间节点为“开售后”、异常类型为“比赛延期”、“比赛取消”、“比赛中断”、“比赛腰斩”的事件时，填充为橙色；<br>29. 上述事件均不包含状态为“已解除”的事件；<br>30. 上述事件区分人工添加事件和数据源事件，存在人工添加事件时，按事件更新时间最大的人工添加事件进行填充，否则，按事件更新时间最大的数据源事件进行填充；<br>31. 无上述事件，但列表中主客队~~顺序~~与赛程不一致时，填充为绿色，一致后取消该填充。 | SRC-MOD | 业务规则 4、4.26～4.31 | FC-001、FC-003、DC-001 | Q-003 | captured |
| RSU-015 | 无 | 5. 比赛列表根据设置的自动刷新时长自动更新，只更新列表内的数据，保留之前的查询、筛选结果，及滚动条位置； | SRC-MOD | 业务规则 5 | FC-001 | 无 | captured |
| RSU-016 | 无 | 6. 点击【赛果表区间段】，弹出赛果表计算框，详见后续章节； | SRC-MOD | 业务规则 6 | FC-001 | 无 | captured |
| RSU-017 | 无 | 7. 勾选比赛，点击【填写监控记录】，弹出填写记录框，详见后续章节； | SRC-MOD | 业务规则 7 | FC-001 | 无 | captured |
| RSU-018 | 无 | 8. 勾选比赛，点击【赛果审核】，弹出赛果审核框，详见后续章节； | SRC-MOD | 业务规则 8 | FC-001 | 无 | captured |
| RSU-019 | 无 | 9. 勾选比赛，点击【赛果确认】，弹出赛果确认框，详见后续章节； | SRC-MOD | 业务规则 9 | FC-001 | 无 | captured |
| RSU-020 | 无 | 10. 勾选比赛，点击【批量确认】，跳转赛果确认页，详见后续章节； | SRC-MOD | 业务规则 10 | FC-001 | 无 | captured |
| RSU-021 | 无 | 11. 勾选比赛，点击【赛果回退】，弹出赛果回退框，详见后续章节； | SRC-MOD | 业务规则 11 | FC-001 | 无 | captured |
| RSU-022 | 无 | 13. 点击列表标题的对应项可进行比赛筛选，具体包括：<br>32. “赛事简称”，弹出赛事筛选框，具体规则同**比赛信息管理**；<br>33. “比赛状态”，包含：未开赛、比赛中、完场、推迟、中断、腰斩、取消，默认全选，支持反选；<br>34. “赛果状态”，包含：未审核、已审核、已确认，默认全选；<br>35. “告警”，包含：无告警、有告警，默认全选；<br>36. “变更”，包含：无变更、有变更，默认全选；<br>37. “预警”，包含：无预警、有预警，默认全选；<br>38. “事件”，包含：无事件、有事件，默认全选；<br>39. “备注”，包含：无备注、有备注，默认全选；<br>40. “开奖状态”，包含：未开奖、已开奖，默认全选。 | SRC-MOD | 业务规则 13、13.32～13.40 | FC-001 | 无 | captured |
| RSU-023 | 无 | 14. 点击列表中的赛事简称、主队全称、客队全称的外链，在新标签页打开对应网站~~，同时记录 1 条当前用户对该比赛的监控记录，记录内容为“无变动”~~； | SRC-MOD | 业务规则 14 | FC-001 | 无 | captured |
| RSU-024 | 无 | 15. 点击列表中的比赛状态，弹出对应比赛的进程信息，详见后续章节； | SRC-MOD | 业务规则 15 | FC-001、FC-003 | 无 | captured |
| RSU-025 | 无 | 17. 点击列表中的告警，在新标签页打开“告警管理”页，显示对应比赛未确认状态的告警记录； | SRC-MOD | 业务规则 17 | FC-001 | 无 | captured |
| RSU-026 | 无 | 18. 点击列表中的变更，在新标签页打开“变更管理”页，显示对应比赛待执行~~和执行中~~状态的变更记录； | SRC-MOD | 业务规则 18 | FC-001 | 无 | captured |
| RSU-027 | 无 | 19. 点击列表中的预警，在新标签页打开“预警管理”页，显示对应比赛的预警记录； | SRC-MOD | 业务规则 19 | FC-001 | 无 | captured |
| RSU-028 | 无 | 20. 点击列表中的事件，在新标签页打开“事件管理”页，显示对应比赛的事件记录； | SRC-MOD | 业务规则 20 | FC-001 | 无 | captured |
| RSU-029 | 无 | 21. 点击列表中的备注，弹出备注框，详见后续章节； | SRC-MOD | 业务规则 21 | FC-001 | 无 | captured |
| RSU-030 | ✅关注比赛统计：（15）✅ | 41. ✅用户进入监控列表（含进入、手动刷新页面，切换奖期）时，系统统计当前奖期内 比赛状态为“未开奖”，且告警、变更、预警、事件、备注五类内容中任意一类计数大于 0 的比赛（后文简称为“关注比赛”）；统计范围为当前奖期的全部比赛，与列表的查询、筛选条件无关；五类内容的统计口径与比赛列表中对应列的口径一致；✅ | SRC-MOD | 业务规则 23.41 | FC-002、DC-002 | 无 | captured |
| RSU-031 | ✅关注比赛统计：（15）✅ | 42. ✅存在“关注比赛”时，比赛列表上方展示按钮，文案为“有 \{N\} 场比赛需关注”，N 为关注的比赛场数，按钮样式见原型；不存在关注的比赛时，不展示该按钮；✅ | SRC-MOD | 业务规则 23.42 | FC-002、DC-002 | 无 | captured |
| RSU-032 | ✅关注比赛统计：（15）✅ | 43. ✅点击该按钮，弹出弹窗，标题为“\{奖期号\}期需关注比赛”；弹窗内展示关注的比赛列表，不分页，包括：编号、运动项目、赛事简称、轮次、开赛时间、主队全称、客队全称、告警、变更、预警、事件、备注，各项信息的显示规则与比赛列表一致，按比赛编号正序排列；✅ | SRC-MOD | 业务规则 23.43 | FC-002、DC-002 | Q-001 | captured |
| RSU-033 | ✅关注比赛统计：（15）✅ | 44. ✅点击【关闭】按钮，关闭弹窗并视为已读，按钮隐藏；已读状态仅对当前用户本次进入有效，不做保存；✅<br>✅已读后不再重新统计计算、不再展示按钮；自动刷新不重新统计；✅<br>✅切换奖期、刷新页面时，重新统计计算，存在关注的比赛时重新展示按钮；✅<br>✅关闭弹窗后，保留监控列表的查询、筛选结果，及滚动条位置。✅ | SRC-MOD | 业务规则 23.44～23.47 | FC-002 | 无 | captured |

## 原文来源覆盖检查

| 原文来源范围 | 处理结果 | 对应 RSU/问题 | 说明 |
|---|---|---|---|
| SRC-MOD > 章节标题与 PBL 索引 | not-rsu | 无 | structural-container，仅组织章节标题与 `PBL658` 元数据。 |
| SRC-MOD > 原型（主列表） | not-rsu | 无 | visual-placeholder，作为主列表原型视觉定位，无吸收 RSU。 |
| SRC-MOD > 业务规则 1 | not-rsu | 无 | structural-container，仅引出后续 6 个独立查询控件。 |
| SRC-MOD > 业务规则 1.1 | mapped | RSU-001 | 完整保留奖期查询条件原文。 |
| SRC-MOD > 业务规则 1.2 | mapped | RSU-002 | 完整保留自动刷新查询条件原文。 |
| SRC-MOD > 业务规则 1.3 | mapped | RSU-003 | 完整保留运动项目查询条件原文。 |
| SRC-MOD > 业务规则 1.4 | mapped | RSU-004 | 完整保留编号范围查询条件原文。 |
| SRC-MOD > 业务规则 1.5 | mapped | RSU-005 | 完整保留开赛时间查询条件原文。 |
| SRC-MOD > 业务规则 1.6 | mapped | RSU-006 | 完整保留游戏查询条件原文。 |
| SRC-MOD > 业务规则 2、2.7～2.12 | mapped | RSU-007 | 合并主列表查询范围、排序及基础标识时间列为复合契约。 |
| SRC-MOD > 业务规则 2.13 | mapped | RSU-008 | 合并主客队全称及三态顺序子项为复合契约。 |
| SRC-MOD > 业务规则 2.14 | mapped | RSU-009 | 完整保留主客队排名规则原文。 |
| SRC-MOD > 业务规则 2.15 | mapped | RSU-010 | 合并比赛/开奖状态及贝泰 live 时钟 4 子规则为复合契约。 |
| SRC-MOD > 业务规则 2.16 | mapped | RSU-011 | 完整保留半场、全场比分优先级规则原文。 |
| SRC-MOD > 业务规则 2.17 | mapped | RSU-012 | 完整保留赛果状态规则原文。 |
| SRC-MOD > 业务规则 2.18 | scope-excluded | 无 | 整条加删除线，已废弃的「图」列规则。 |
| SRC-MOD > 业务规则 2.19～2.23 | mapped | RSU-013 | 合并告警、变更、预警、事件、备注五类计数列为复合契约。 |
| SRC-MOD > 业务规则 2.24 | scope-excluded | 无 | 整条加删除线，已废弃的「监控记录」列规则。 |
| SRC-MOD > 业务规则 2.25 | pending | Q-002 | 置顶状态排序与置顶操作已删除，但 2.25 未加删除线且主列表原型与后端无该列，待 `Q-002` 确认。 |
| SRC-MOD > 业务规则 3 | scope-excluded | 无 | 整条加删除线，已废弃的按告警级别填充背景色旧规则。 |
| SRC-MOD > 业务规则 4、4.26～4.31 | mapped | RSU-014 | 合并行背景标色规则及全部子项为复合契约，关联 `Q-003`（需求自带方案待定标注）。 |
| SRC-MOD > 业务规则 5 | mapped | RSU-015 | 完整保留自动刷新状态保留规则原文。 |
| SRC-MOD > 业务规则 6 | mapped | RSU-016 | 完整保留【赛果表区间段】入口规则原文。 |
| SRC-MOD > 业务规则 7 | mapped | RSU-017 | 完整保留【填写监控记录】入口规则原文。 |
| SRC-MOD > 业务规则 8 | mapped | RSU-018 | 完整保留【赛果审核】入口规则原文。 |
| SRC-MOD > 业务规则 9 | mapped | RSU-019 | 完整保留【赛果确认】入口规则原文。 |
| SRC-MOD > 业务规则 10 | mapped | RSU-020 | 完整保留【批量确认】入口规则原文。 |
| SRC-MOD > 业务规则 11 | mapped | RSU-021 | 完整保留【赛果回退】入口规则原文。 |
| SRC-MOD > 业务规则 12 | scope-excluded | 无 | 整条加删除线，已废弃的【上传赛果截图】入口。 |
| SRC-MOD > 业务规则 13、13.32～13.40 | mapped | RSU-022 | 合并表头 9 项筛选规则为复合契约。 |
| SRC-MOD > 业务规则 14 | mapped | RSU-023 | 完整保留外链点击打开新标签页原文（含删除线历史对照）。 |
| SRC-MOD > 业务规则 15 | mapped | RSU-024 | 完整保留点击比赛状态弹出进程信息原文。 |
| SRC-MOD > 业务规则 16 | scope-excluded | 无 | 整条加删除线，已废弃的点击「图」展示截图交互。 |
| SRC-MOD > 业务规则 17 | mapped | RSU-025 | 完整保留点击告警跳转告警管理页原文。 |
| SRC-MOD > 业务规则 18 | mapped | RSU-026 | 完整保留点击变更跳转变更管理页原文。 |
| SRC-MOD > 业务规则 19 | mapped | RSU-027 | 完整保留点击预警跳转预警管理页原文。 |
| SRC-MOD > 业务规则 20 | mapped | RSU-028 | 完整保留点击事件跳转事件管理页原文。 |
| SRC-MOD > 业务规则 21 | mapped | RSU-029 | 完整保留点击备注弹出备注框原文。 |
| SRC-MOD > 业务规则 22 | scope-excluded | 无 | 整条加删除线，已废弃的点击置顶图标交互。 |
| SRC-MOD > 业务规则 23 | not-rsu | 无 | structural-container，组织第 15 轮关注比赛统计子条款。 |
| SRC-MOD > 业务规则 23.41 | mapped | RSU-030 | 完整保留第 15 轮关注比赛统计触发与口径原文。 |
| SRC-MOD > 业务规则 23.42 | mapped | RSU-031 | 完整保留「有 {N} 场比赛需关注」按钮显隐规则原文。 |
| SRC-MOD > 业务规则 23.43 | mapped | RSU-032 | 保留需关注比赛弹窗列表展示规则原文；`Q-001` 已确认弹窗内各项信息按纯文本只读展示，不做外链、点击跳转及超链接置灰交互。 |
| SRC-MOD > 业务规则 23.43 原型图 | not-rsu | 无 | visual-placeholder，作为需关注比赛弹窗视觉对照（`Q-001` 依据之一），无吸收 RSU。 |
| SRC-MOD > 业务规则 23.44～23.47 | mapped | RSU-033 | 合并【关闭】已读、不重算、刷新重置与列表状态保留为复合契约。 |
| SRC-PRD15 > 通用需求 > 列表选择、防抖、状态与开奖映射 | indexed-only | 无 | 全文通用规则已吸纳进 CTX、FC-001、DC-001、DC-002，不重复建 RSU。 |
| SRC-PRD15 > 比赛监控 > 比赛赛程监控 > 后续章节（2）～（11） | indexed-only | 无 | 属于同父模块其他子模块（填写监控记录、赛果审核/确认/批量确认/回退、比赛进程、备注、区间段），本模块仅覆盖列表入口。 |
| SRC-PRD15 > 系统权限与非功能性需求 > 性能需求 | indexed-only | 无 | 权限对齐与 500 场性能要求已记录于 CTX、FC-002 及 Q-INDEX 执行准备项。 |

## 后续使用规则

每次为一个 `RSU-ID` 生成正式测试点时，固定读取：

1. `SRC-GLOBAL` 项目全局上下文全文。
2. `SRC-MOD` 当前模块需求全文。
3. `CTX` 中的模块背景、模块能力、已确认详细逻辑和理解边界。
4. 当前 `RSU-ID` 的完整映射行。

再解析并读取当前 RSU「相关上下文」与「相关问题」中直接声明的 `Q-*`、`FC-*`、`DC-*` 正文。`FC-*`/`DC-*` 内部引用的 OpenAPI、Java 源码、DDL 及既有测试脚本仅作追溯证据索引，不自动递归展开全文；只有确实需要核对实现细节或接口字段时，才按引用定位读取聚焦片段。
