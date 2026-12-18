# 需关注比赛统计列表接口测试方案

> 接口：`GET /data-backend/s-match/attention`  
> 内部 operation：`GET /s-match/attention`，`getAttentionMatches`  
> API-ID：`API-001`  
> 方案状态：`ready`（待用户审阅确认）  
> 执行状态：尚未执行

## 一、测试类型

单接口查询与契约测试。以用户确认的既有比赛监控列表查询底座（`GET /data-backend/s-match` 及 [test_get_monitoring_list.py](../../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/test_get_monitoring_list.py)）为基础，覆盖全奖期多批次多运动聚合、正式版与已开售过滤、未开奖状态全分区过滤、五类监控计数过滤与精确口径复用、三态主客队顺序与跨账号隔离、赛季北单全称回退、17 字段精简拍平契约、数值升序不分页排序以及 `gameDrawId` 参数校验。

按测试收敛规范：
- 网关级未登录拦截（`code=1002`）与菜单角色权限拦截（`toto_permission` `#79`，`bsjk:bsscjk:query` -> `code=1005`）统一收敛至鉴权/权限专项测试与前端功能测试，不在本单接口重复展开；
- 常规无状态纯查询不编写“连续两次相同 GET 请求返回一致且零写入”样板用例（由每条用例独立数据库核对与双轮串行回归保障）；
- `@RequestParam` 不额外编写无关未知 query 参数（如 `unknownParam=123`）用例。
- 本阶段不生成独立 SQL、Excel、pytest 脚本或自动化实施方案。

## 二、依据与范围

- [API-001 接口分析](./interface-analysis.md)、[API-001 问题清单](./clarification-questions.md)：分析状态 `ready`、测试方案就绪为“是”；接口 `Q-001`（`answered`）确认本接口以既有监控列表查询 SQL（`_get_s_match_base_list` + `_fill_extra_fields`）为数据逻辑底座，叠加 `prized = 0`、五类计数任一 `> 0` 与 17 字段拍平投影；识别出 3 项须暴露的已知实现偏差（`§7.1 #1～#3`）。
- [当前模块需求包](../../00-module-requirement-pack.md)、[RSU-030～RSU-033](../../preanalysis/02-sentence-test-point-map.md)：业务规则 2.7/2.8/2.10～2.13/2.19～2.23（基础列表与五类计数规则）及第 15 轮增量 23.41～23.47（`✅ PBL658 关注比赛统计 ✅`）。
- [模块问题清单](../../preanalysis/03-clarification-questions.md)：`Q-001`（`answered`）确认弹窗字段全部按纯文本只读展示，不做外链、点击跳转及 0 值置灰；`Q-002`（主列表置顶列）、`Q-003`（主列表行背景标色系统事件）均不涉本接口。
- 复用模块级 [FC-002 关注比赛链路](../../preanalysis/context-cards/FC-002-关注比赛统计与提示弹窗链路.md)、[FC-003 既有基线参考](../../preanalysis/context-cards/FC-003-既有监控接口测试基线与进程衔接参考.md) 与 [DC-002 需关注比赛统计数据闭包](../../preanalysis/data-closures/DC-002-需关注比赛统计数据闭包.md)（`ready`）：覆盖全部 13 张只读物理表关系、Join 契约、状态分区及独立奖期清理边界。
- [data-backend OpenAPI](../../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`#/paths/~1s-match~1attention/get`、`SMatchAttentionResponse`）与 [data-bff OpenAPI](../../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)：补齐 17 字段结构及沿用 `/s-match` 的校验文案，并记录 BFF OpenAPI 路径同步待办。
- 测试工程参考：[test_get_monitoring_list.py](../../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/test_get_monitoring_list.py)、[match_monitoring/conftest.py](../../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/conftest.py)、[测试代码知识图谱](../../../../../../../test-league-platform/docs/测试工程/测试代码知识图谱.md)、[测试脚本开发规范](../../../../../../../test-league-platform/docs/测试工程/测试脚本开发规范.md) 及 [代码编写规则](../../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)（仅核实可观察性与框架能力，不作为业务预期权威）。

### 公共前提与判定

1. 除明确测试跨账号审核隔离（切换账号 `A`/`B`/`C`）外，均通过管理端 BFF 使用具备 `GET /data-backend/s-match`（自动联动 `/s-match/attention`）查询权限的默认测试账号发起 `GET /data-backend/s-match/attention` 请求。
2. 所有场景均在独立生成的测试奖期（`game_draw_id`）内造数验证并隔离清理，不依赖测试环境共享存量数据；构造开售后窗口事件时，`add_match_on_sale_event` 同步保证标准 `reason_title = '比赛状态变更（开售）'`、`identity_data.eventName = '比赛状态变更（开售）'` 及来源字段完整。
3. 成功共同预期：HTTP `200`、`code=0`、`message="OK"`、`data` 为 `SMatchAttentionResponse` 数组（无命中时为 `[]`，非 `null`）；`matchTime` 格式为 `"yyyy-MM-dd HH:mm:ss"`；列表元素仅含 17 个契约字段（不含外链 URL、赛事级别、主客排名及比分字段）。
4. 独立预期基线：遵循接口分析 `§4.3` 与 `§7.2`，基于监控列表底座 SQL（`test_get_monitoring_list.py` `_get_s_match_base_list` + `_fill_extra_fields`）施加 `prized = 0`、五类计数任一 `> 0` 与 17 字段拍平投影，其中 `r_season_team` 整行缺失时 `homeSeasonBdTeamName` / `awaySeasonBdTeamName` 对齐后端返回 `null`（由前端按 `*TeamNameZh` 回退）。
5. 严格按权威优先级设计断言：对 `interface-analysis.md §7.1 #1～#3` 所列 3 项已知实现偏差，测试点预期仍严格遵循 PRD 与主列表底座 SQL，并在 `备注` 中标明用于暴露缺陷。

## 三、测试内容

### 预期目标

验证 `GET /data-backend/s-match/attention` 严格按指定 `gameDrawId` 聚合全奖期已开售正式版未开奖比赛（独立于主列表与表头筛选条件）、精确排除全部 5 类已开奖状态并保留全部未开奖阶段、准确计算并按五类监控计数任一大于 0 筛选、按三态赛果规则及跨账号隔离呈现主客队顺序与赛季名称回退、按编号数值升序不分页返回精简 17 字段契约、准确拦截非法 `gameDrawId` 入参，并定向暴露已知实现偏差。

| 序号 | 测试项 | 测试点 | 备注 |
| --- | --- | --- | --- |
| 1 | 奖期与赛程准入范围 | 【全奖期多批次多运动聚合与跨奖期隔离】在独立测试奖期准备 2 个已开售正式版批次（包含足球 `1`、篮球 `2` 及其他运动如冰球 `14`/网球 `6`）各含未开奖需关注比赛，并在另一对照奖期也准备需关注比赛；仅传目标 `gameDrawId` 调用 `GET /data-backend/s-match/attention` → 仅返回目标奖期两批次合并后的全部需关注比赛，不混入对照奖期记录，且不因未传主列表运动/编号/时间/游戏参数而漏返任何运动或批次。 | RSU-030、API-001 Q-001、DC-002 |
| 2 | 奖期与赛程准入范围 | 【三大北单游戏独立命中与无效编号排除】同奖期未开奖已开售正式版中分别准备仅开售单场（`game1200_matchup_no` 非空）、仅开售胜负过关（`game1270_matchup_no` 非空）、仅开售下半场比分（`game1260_matchup_no` 非空）的需关注比赛，另准备三游戏场次号全 `NULL` 与 `matchup_unique_no IS NULL` 的对照赛程（均挂监控备注） → 仅三大游戏各对应比赛返回，无游戏场次号或 `matchup_unique_no` 为空的赛程均被排除。 | RSU-030、FC-002、DC-002 |
| 3 | 奖期与赛程准入范围 | 【未开售批次排除】同一奖期内准备 `batch_sale_status=1` 的已开售正式版批次与 `batch_sale_status=0` 的未开售正式版批次（各自比赛均未开奖且挂有未确认告警及监控备注） → 仅返回已开售批次的需关注比赛，未开售批次比赛全部排除。 | RSU-030、DC-002 |
| 4 | 奖期与赛程准入范围 | 【非正式版批次排除（偏差暴露）】同一奖期内准备 `is_final_version=1` 正式版批次与 `is_final_version=0` 非正式版批次（两者均设 `batch_sale_status=1`、具备有效 `matchup_unique_no` 及未开奖备注） → 仅返回 `is_final_version=1` 的正式版比赛，`is_final_version=0` 非正式版比赛不返回。 | RSU-030、PRD 2/23.41、底座 SQL L586、DC-002；对应 `§7.1 #1` 已知实现偏差，预期运行可暴露该缺陷 |
| 5 | 奖期与赛程准入范围 | 【空结果场景：奖期无已开售比赛或全部在售比赛均已开奖】分别准备 ① 仅含 `batch_sale_status=0` 未开售比赛的奖期；② 所有已开售正式版比赛均处于已开奖状态（如 `1206`/`1606`，且挂载 >0 告警和备注）的奖期 → 两次调用均返回 HTTP `200`、`code=0`、`message="OK"`、`data=[]`（非 `null`）。 | RSU-030、RSU-031、OpenAPI、DC-002 |
| 6 | 奖期与赛程准入范围 | 【空结果场景：存在未开奖比赛但五类计数全为 0】独立奖期下准备多场未开奖已开售正式版比赛，但告警、变更、预警、事件、备注五类监控计数均为 `0`（不挂有效事件或备注） → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=[]`（非 `null`）。 | RSU-030、RSU-031、DC-002 |
| 7 | 开奖状态过滤 | 【全部 5 类已开奖状态精确排除】同一奖期准备 5 场分别处于 `1206`（完场已开奖）、`1306`（推迟已开奖）、`1406`（中断已开奖）、`1506`（腰斩已开奖）、`1606`（取消已开奖）的已开售正式版比赛（每场均挂未确认告警与监控备注），并准备 1 场 `1203`（完场已开售）对照比赛 → 5 场已开奖比赛全部被排除，`data` 仅返回 `1203` 对照比赛。 | RSU-030、PRD 2.15、全局上下文、DC-002 |
| 8 | 开奖状态过滤 | 【未开奖已开售阶段全 8 类比赛态保留】同一奖期准备分别处于 `1003`（未开赛已开售）、`1103`（比赛中已开售）、`1203`（完场已开售）、`1303`（推迟已开售）、`1403`（中断已开售）、`1503`（腰斩已开售）、`1603`（取消已开售）及 `1700`（待定）共 8 场正式版比赛（每场均挂 1 条监控备注） → 全部 8 场均属未开奖，全部返回且 `len(data)=8`。 | RSU-030、字典 `s_match_status`、DC-002 |
| 9 | 开奖状态过滤 | 【赛果已提交未开奖全 5 态保留】同一奖期准备分别处于 `1205`（完场赛果已提交）、`1305`（推迟赛果已提交）、`1405`（中断赛果已提交）、`1505`（腰斩赛果已提交）、`1605`（取消赛果已提交）共 5 场已开售正式版比赛（每场均挂 1 条监控备注） → 赛果已提交尚未开奖的 5 场比赛全部进入需关注列表，`len(data)=5`。 | RSU-030、字典 `s_match_status`、DC-002 |
| 10 | 五类监控计数过滤 | 【五类单一命中与多类组合命中不重复返回】同一奖期准备 6 场未开奖在售比赛：第 1～5 场分别仅命中告警/变更/预警/事件/备注各 1 条（其余 4 类为 0），第 6 场同时命中五类计数均 `>= 1` → 返回恰含这 6 条记录的数组（第 6 场只返回 1 次、不重复计数），每场 5 个计数字段精确等于各自构造条数、未命中项严格为 `0`。 | RSU-030、RSU-031、DC-002 |
| 11 | 告警计数口径 | 【未确认比赛异常/数据异常计入与非目标态排除】同奖期准备 1 场有效未开奖比赛挂载 `event_type=1, confirm_result=0` 与 `event_type=2, confirm_result=0`（`source_type='s_match.match_id'`）各 1 条；另准备 4 场无其他计数的对照比赛分别挂载：① `confirm_result=1`（人工已确认无待执行变更）与 `confirm_result=2`（已解除）；② `event_type=0`（无异常）；③ `source_type != 's_match.match_id'`；④ 仅写 `s_event` 无 `task` → 有效场进入列表且 `warningCount=2`，4 场对照比赛 `warningCount=0` 且均不进入列表。 | RSU-030、PRD 2.19、底座 SQL L740～L752、DC-002 |
| 12 | 变更计数口径 | 【待执行人工变更计入与系统自动任务/非待执行态排除】同奖期有效未开奖比赛挂载 `event_type=1, confirm_result=1, task_status=0`（`source_type='s_match.match_id'`）且 `task.create_account` 存在于 `toto_account` 的人工任务 2 条；另准备 4 场无其他计数的对照比赛分别挂载：① `task_status=1`（执行中，PRD 删除线废弃）、`2`（已完成）、`3`（已取消）、`4`（已作废）；② 系统自动任务（`create_account='data-computation'` 不在 `toto_account`）；③ `event_type=2, confirm_result=1, task_status=0`；④ `confirm_result=2` → 有效场进入列表且 `changeCount=2`，4 场对照比赛均不进入列表。 | RSU-030、PRD 2.20、底座 SQL L923～L936、DC-002 |
| 13 | 预警计数口径 | 【预警任务 `event_type=3` 计入与非比赛来源/无任务排除】同奖期有效未开奖比赛挂载 `event_type=3, source_type='s_match.match_id'` 且关联 `task`（覆盖 `confirm_result=0/1/2`）共 3 条；另准备 2 场无其他计数的对照比赛分别挂载无 `task` 的 `s_event(event_type=3)` 与 `source_type != 's_match.match_id'` 的预警任务 → 有效场进入列表且 `preWarningCount=3`，2 场对照比赛均不进入列表。 | RSU-030、PRD 2.21、底座 SQL L941～L949、DC-002 |
| 14 | 事件计数口径 | 【开售后（含同秒边界）贝泰/纳米结果与预警事件计入】同奖期有效未开奖比赛写入标准开售事件（时间 `T0`），再分别写入 `create_time = T0` 的贝泰比赛异常事件（`event_type=1, sourceName='贝泰'`）与 `create_time > T0` 的纳米预警事件（`event_type=3, sourceName='纳米'`） → 有效场进入列表且 `eventCount=2`。 | RSU-030、PRD 2.22、底座 SQL L965～L987、FC-003、DC-002 |
| 15 | 事件计数口径 | 【开售前/无开售事件/非贝泰纳米渠道（含废弃同行）/非目标类型排除】同奖期准备 4 场无其他计数的未开奖对照比赛：① 有开售事件 `T0`，但贝泰 `event_type=1` 事件 `create_time < T0`；② 无任何开售事件，仅存在贝泰 `event_type=1`；③ 开售后（`> T0`）但 `sourceName='同行'`（PRD 删除线废弃）或 `'联赛官网'`；④ 开售后贝泰事件但 `event_type=0` 或 `2` → 4 场均 `eventCount=0` 且全部不进入关注列表。 | RSU-030、PRD 2.22、底座 SQL L965～L987、DC-002 |
| 16 | 备注计数口径 | 【监控备注跨账号汇总与非监控备注排除】同奖期有效未开奖比赛由 2 名不同用户各写入 1 条 `m_match_remark(remark_type=3)`；对照比赛仅写入 `remark_type=1`（赛程备注）与 `remark_type=2`（让球备注） → 有效场进入列表且 `remarkCount=2`，对照场均不进入列表。 | RSU-030、PRD 2.23、底座 SQL L954～L959、DC-002 |
| 17 | 计数聚合隔离 | 【非关注比赛与已开奖比赛计数不串扰】同奖期准备 A 场（未开奖，1 条告警 + 1 条备注）、B 场（未开奖，0 计数）、C 场（已开奖 `1206`，2 条告警 + 3 条备注） → 仅返回 A 场且 `warningCount=1, remarkCount=1, changeCount=0, preWarningCount=0, eventCount=0`，B、C 场计数不累加到 A 场。 | RSU-030、FC-002、DC-002 |
| 18 | 三态主客队顺序 | 【未确认且当前用户未审核：按 `s_match` 原始顺序且隔离他人审核】未确认需关注比赛因数据源主客交换（`s_match.home_team_id` 为原客队、`away_team_id` 为原主队、`s_match.bd_matchup_home_team_id == bd_batch_matchup.home_team_id`），且账号 B 已按赛程序写入 `event_match_check(check_type=2)` 审核记录；使用未审核账号 A 登录查询 → 返回该比赛的 `homeSeasonBdTeamName`/`awaySeasonBdTeamName` 与 `homeTeamNameZh`/`awayTeamNameZh` 按 `s_match` 当前主客序输出，不泄露账号 B 未确认审核方向。 | RSU-032、PRD 2.13.1/23.43、底座 SQL L567～L580、DC-002 |
| 19 | 三态主客队顺序 | 【未确认且当前用户已审核（场景2：数据源主客队交换后审核）：双账号独立视图】接上数据源交换场景（生成正式赛程后数据源更新导致 `s_match` 与 `bd_batch_matchup` 相反且 `s_match.bd_matchup_home_team_id == bm.home_team_id`），由账号 A 按赛程主队写入 `check_type=2` 审核记录，账号 C 未审核；分别以账号 A 与账号 C 登录查询 → 账号 A 返回正式赛程（即审核后）主客顺序，账号 C 仍返回 `s_match` 当前主客顺序。 | RSU-032、PRD 2.13.2/23.43、底座 SQL L567～L580、DC-002 |
| 20 | 三态主客队顺序 | 【未确认且当前用户已审核（场景1：创建正式赛程互换主客队）：双账号独立视图】创建正式赛程时将比赛主客队互换（`bd_batch_matchup` 主客与 `s_match` 相反、`team_reverse=1`，且 `s_match.bd_matchup_home_team_id == bm.home_team_id == s_match.away_team_id`），仅账号 A 按赛程互换后的主队完成 `check_type=2` 审核，账号 C 未审核；分别以账号 A 与账号 C 登录查询 → 账号 A 返回正式赛程互换后主客顺序，账号 C 仍返回 `s_match` 原始主客顺序。 | RSU-032、PRD 2.13.2/23.43、底座 SQL L567～L580、DC-002 |
| 21 | 三态主客队顺序 | 【赛果已确认：按 `bd_batch_matchup` 确认顺序且全员一致】需关注比赛已完成赛果确认（`bd_batch_matchup.match_result_status=1` 且 `bd_batch_matchup` 主客队与 `s_match` 相反、`s_match.bd_matchup_home_team_id == bm.home_team_id`）；分别以参与审核的账号 A 与未审核的账号 C 登录查询 → 两账号返回主客队名称完全一致，均严格对齐 `bd_batch_matchup` 确认后的主客顺序。 | RSU-032、PRD 2.13.3/23.43、底座 SQL L568～L574、DC-002 |
| 22 | 球队名称映射与回退 | 【赛季北单全称完整、单侧为空/无关联及双侧为空真值表】准备 3 场未开奖需关注比赛（均使 `r_season_team.season_bd_team_name != m_team.name_zh`）：① 主客均有 `season_bd_team_name`；② 主队 `season_bd_team_name` 为 `NULL`（或无 `r_season_team` 关联行）、客队有值；③ 主客均无 `season_bd_team_name` → ① 双侧 `*SeasonBdTeamName` 返回赛季北单全称且 `*TeamNameZh` 返回中文全称；② 主队 `homeSeasonBdTeamName=null`、`homeTeamNameZh=主队中文全称`，客队两字段均非空；③ 双侧 `*SeasonBdTeamName=null` 且 `*TeamNameZh` 返回各自中文全称（供前端直接回退显示）。 | RSU-032、PRD 2.13/23.43、FC-002、DC-002；真值表含接口分析 `§7.2` 对齐口径 |
| 23 | 球队名称映射与回退 | 【编辑赛事/赛季后双口径映射：赛事简称取正式赛程、球队北单全称取 `s_match.season_id`】覆盖草稿【编辑赛事】后两种真实业务形态及后端双路径：① 同赛事仅改赛季年 + 未审核未确认 + 新旧赛季均有不同 `r_season_team.season_bd_team_name`（覆盖未审核分支）；② 跨赛事同时改赛事与赛季（`manual_competition_id != s_match.competition_id` 且 `manual_season_id != s_match.season_id`）+ 仅新赛季关联 `r_season_team`、旧赛季无记录 + 同奖期含当前账号已审核未确认与已确认（叠加创建正式赛程主客互换 `team_reverse=1`） → 查询列表时，`competitionShortNameZh` 与 `seasonBdShortName` 取正式赛程 `manual_competition_id`/`manual_season_id`，而 `*SeasonBdTeamName` 按产品确认的监控模块既有口径取 `s_match.season_id`（场景 ① 返回原赛季北单全称，场景 ② 原赛季无关联返回 `null` 并保留按最终主客顺序展示的 `*TeamNameZh`）。 | RSU-032、PRD 2.10/2.13、产品确认口径、DC-002、全局上下文 §7.5 |
| 24 | 响应字段契约 | 【17 字段精确来源映射与纯文本无外链结构边界】准备 1 场需关注比赛，使其 `s_match.match_time != bd_batch_matchup.match_time`、`bd_batch_matchup.bd_round != s_match.match_round`、`m_season.bd_short_name != m_competition.short_name_zh`、且 `m_season`/`m_team`/`s_match` 配置有 `competition_level`、`official_web`、`media_web_*` 与 `home/away_position` → 验证返回对象精确包含 17 个契约字段：`matchId`、`matchNo`（`matchup_unique_no` 第二段去前导零字符串）、`matchupUniqueNo`、`sportId`、`seasonBdShortName`（取 `m_season.bd_short_name`）、`competitionShortNameZh`（取 `m_competition.short_name_zh`）、`bdRound`（取 `bd_batch_matchup.bd_round`）、`matchTime`（取 `s_match.match_time`）、4 个队名及 5 个计数字段；且响应对象不包含 `competitionLevel`、外链 URL、主客排名及比分字段。 | RSU-032、OpenAPI、模块 `Q-001`、DC-002 |
| 25 | 响应字段契约 | 【赛季北单简称或赛事关联缺失的空值容错】同奖期准备 2 场未开奖需关注比赛：场 1 对应 `m_season.bd_short_name=NULL`，场 2 的 `manual_competition_id` 指向缺失 `m_competition` 记录 → 接口正常返回 HTTP `200`、`code=0`，场 1 `seasonBdShortName=null`、场 2 `competitionShortNameZh=null`，其余字段均正常返回且不报 `code=31`。 | OpenAPI、API-001 第 5.1/7.2 节、DC-002 |
| 26 | 排序与不分页 | 【跨批次跨运动编号数值全局升序与全量不分页】独立奖期下跨 2 个已开售正式版批次准备 > 20 场（如 25 场）覆盖足球/篮球的需关注比赛，刻意使批次 2 包含小编号流水号（`0002`、`0009`）而批次 1 包含大编号流水号（`0010`、`0100`） → 返回全部 25 场记录不分页截断，按编号整数值全局升序排列（`2 < 9 < 10 < 100`，非字典序 `"10" < "2"` 且非按批次先 1 后 2 拼接），且对应 `matchNo` 为去除前导零的字符串 `"2"`、`"9"`、`"10"`、`"100"`。 | RSU-032、PRD 2.7/23.43、DC-002 |
| 27 | 参数校验 | 【`gameDrawId` 缺失与空串拦截】分别不传 `gameDrawId` 与传 `?gameDrawId=`（空串）调用 `GET /data-backend/s-match/attention` → 均返回 HTTP `200`、`code=2`、`message="奖期ID不可为空"`、`data=null`。 | RSU-030、OpenAPI、API-001 第 3.3 节 |
| 28 | 参数校验 | 【`gameDrawId` 不存在（含 `0` 与负数）拦截】分别传不存在的正整数（如 `99999999`）、`0`、`-1` 作为 `gameDrawId` 调用 `GET /data-backend/s-match/attention` → 均返回 HTTP `200`、`code=2`、`message="奖期不存在"`、`data=null`。 | RSU-030、OpenAPI、API-001 第 3.3 节、DC-002 |
| 29 | 参数校验 | 【`gameDrawId` 非整数或 `int32` 溢出拦截（偏差暴露）】分别传 `gameDrawId="abc"` 与 `gameDrawId="2147483648"` 调用 `GET /data-backend/s-match/attention` → 按既定通用参数绑定错误规范预期返回 HTTP `200`、`code=2`、`data=null`（不返回列表数据）。 | 既定通用错误规范、API-001 §3.3；对应 `§7.1 #2` 已知实现偏差，预期运行可暴露 400 包装缺陷 |

### 需求覆盖与职责边界

| 需求来源 | 覆盖去向 | 说明 |
|---|---|---|
| `RSU-030`（23.41：全奖期未开奖 + 五类计数任一 > 0 + 与列表筛选无关） | 序号 1～17、27～28 完整覆盖后端数据统计范围、独立性、已开奖排除、五类计数口径及入参校验 | 页面初次进入/手动刷新页面/切换奖期时触发调用的时机归前端功能测试 |
| `RSU-031`（23.42：按钮「有 {N} 场比赛需关注」显隐及文案） | 序号 5～6（空数组对应隐藏）、序号 10/26（返回 `N` 条）提供数据条数基础 | 按钮文案模板「有 {N} 场比赛需关注」、样式及 DOM 显隐归前端功能测试 |
| `RSU-032`（23.43：弹窗 12 列数据与编号正序，结合 `Q-001` 纯文本只读） | 序号 18～26 完整覆盖三态队序（含创建赛程互换与数据源交换两类场景）、队名回退、17 字段（含 12 列数据及不返外链/级别/排名）及数值正序不分页 | 弹窗标题「{奖期号}期需关注比赛」、`sportId` 转运动名称、0 值黑色纯文本样式及无跳转交互归前端功能测试 |
| `RSU-033`（23.44～23.47：关闭弹窗已读、仅本地有效、自动刷新不重算、列表筛选与滚动条保留） | 纯前端内存状态机与 UI 交互，不在接口层发生写库或状态保持请求，全部归前端功能测试 | 与接口分析 §2.1、§6.1 边界完全一致 |
| 模块 `Q-001`、`Q-002`、`Q-003`；接口 `Q-001` | 模块 `Q-001`（纯文本只读）与接口 `Q-001`（以主列表底座 SQL 增量派生）已融入序号 1～29；模块 `Q-002`/`Q-003` 属主列表置顶列与标色规则，不涉本接口 | 无未决阻断问题 |
| 权限联动（`toto_permission` `#79`，`bsjk:bsscjk:query`） | 网关未登录（`code=1002`）与角色权限拦截（`code=1005`）归属统一鉴权/权限专项测试与前端功能测试 | `PermissionMetadataService` 已将 `/data-backend/s-match/attention` 绑定到主列表查询权限点 |

## 四、差异与工程适配

### 1. 已知实现偏差与未纳入正式断言的观察说明

- **已转为缺陷暴露型测试点的 2 项实现偏差**（详见 [接口分析 §7.1](./interface-analysis.md#L198-L207)）：
  - 序号 `4`（`§7.1 #1`）：`SMatchRepository.findUnprizedMatchByGameDrawId` 未显式过滤 `bb.is_final_version = 1`；
  - 序号 `29`（`§7.1 #2`）：`@RequestParam Integer gameDrawId` 触发 `MethodArgumentTypeMismatchException` 未被 `UnifiedExceptionHandler` 转为 `code=2` 而返回 HTTP 400 / BFF `code=400`。
- **未纳入正式断言表的工程观察（供自动化设计参考）**：
  - `r_season_team` 整行缺失时，主列表旧脚本 `_get_s_match_base_list` L601～L608 会将 `*SeasonBdTeamName` 兜底成 `m_team.name_zh`，而后端实际与“行存在但 `season_bd_team_name IS NULL`”一致返回 `null`（前端按 `*TeamNameZh` 回退）。序号 22 预期已按此实际接口结构对齐，自动化设计封装公共动态预期 SQL 时须单独对齐该列，不可直接复制返 `name_zh` 的分支。
  - 构造主客队互换与审核测试数据时，必须满足不变量 `s_match.bd_matchup_home_team_id == bd_batch_matchup.home_team_id` 且 `event_match_check.bd_matchup_home_team_id == bd_batch_matchup.home_team_id`（同人同比赛仅单条审核记录）。
  - `identity_data` 含非法 JSON 时 `isValidMonitorEventSource` 会触发 `code=31`、以及 `s_match.status_id IS NULL` 在 SQL 层被排除：仅作构造合法基线数据的避坑提醒，不设正向业务断言。
  - `data-bff-openapi.json` 尚未重新导出 `/data-backend/s-match/attention` 路径；执行前须确认目标环境 BFF 已部署包含 `ProxyController` 与 `PermissionMetadataService` S658 提交的版本。

### 2. 现有测试框架适配评估

- **序号 1～17、21～28（单账号全奖期过滤、五类计数与排序）**：API 可观察；现有框架已完全支持——`DataBff` 可直接发起 GET `/data-backend/s-match/attention`；`common/draw.py`、`common/monitoring_data.py` 与 `common/source_events.py` 可构造独立奖期、多批次、已开奖/未开奖状态、五类事件/备注及三态审核确认数据；可直接在 `testsuites/data-bff/match_monitoring/` 复用或扩展 `conftest.py` 独立奖期 fixture 与基于 `test_get_monitoring_list.py` 底座 SQL 派生的动态预期 helper。
- **序号 18～21（多登录账号 `A`/`B`/`C` 审核队序隔离）**：API 可观察；现有框架 `DataBff.login`（`apis/_data_bff.py`）与 Excel `用户名`/`密码` 列已支持单用例内切换账号与 TOTP 登录；自动化设计阶段需确认测试环境可用的多个具备 `bsjk:bsscjk:query` 权限的隔离账号（或在 `prepare_account` 体系准备并保证用例 `finally` 切回默认账号）。
- **序号 29（非整数/溢出 `gameDrawId` 偏差暴露）**：API 可观察；因后端现行实现可能返回 HTTP 400 或经 BFF 转封装的 `code=400`（而非预期 `code=2`），自动化设计阶段需核实 `DataBff.test()` 对非 `200`/非 `code=2` 错误码的断言流程，确保用例实测能够准确失败上报该缺陷而非异常跳过。

---

交付状态：`ready`（模式：单接口测试方案；范围：`API-001` `GET /data-backend/s-match/attention` 共 29 条工程级接口测试点；无阻塞问题）。
