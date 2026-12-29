# 竞彩赛程预览查询接口测试方案

> 接口：`GET /data-backend/relations/sporttery/competition/source-matches`（`mirrorRestGet_14`）  
> 内部 operation：`GET /relations/sporttery/competition/source-matches`，`listSourceMatches_1`（Java 方法 `listSourceMatches`）  
> API-ID：`API-003`  
> 方案状态：`ready`（待用户审阅确认）  
> 执行状态：尚未执行

## 一、测试类型

单接口只读查询与契约测试，覆盖参数与来源存在性校验、足球/篮球双分表隔离、上海时区前后双段独立 Top 5 时间窗口与合并排序、合法无赛程空数组区分、非过滤属性全分区、主客队名回退真值表与缺失容错、`if_change` 不翻转、`int64` 精度、框架类型绑定 `400` 及重复调用只读无副作用；网关级未登录拦截（`code=1002`）与菜单角色权限 `#148`（`jcxxgl:jcssgl:query`，`code=1005`）统一收敛至鉴权/权限专项测试与前端功能测试，不作为本单接口业务测试点展开；不生成独立 SQL、Excel、测试代码或自动化实施方案。

## 二、依据与范围

- [API-003 接口分析](./interface-analysis.md)、[API-003 问题确认清单](./clarification-questions.md)：分析状态 `ready`、测试方案就绪为“是”，当前无接口专属待确认问题；已锁定输入参数、来源存在性校验、`Asia/Shanghai` 双段 Top 5 窗口、队名回退与空数组口径。
- [父模块需求包](../../preanalysis/00-module-requirement-pack.md)（L45）、[匹配赛事需求包](../../MOD-11-03-02-匹配赛事/00-module-requirement-pack.md)（L17）、[原文需求单元映射 RSU-008](../../preanalysis/02-sentence-test-point-map.md)（L124）、[第 13 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L54 数据类型 `400`、L5549 足球/篮球范围、L5578 前后各 5 场赛程与顺序、L5970 操作日志边界、L6285～L6287 系统权限）及 [第 13 轮 PBL](../../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv)（`PBL-632`/`PBL-639`）：确定当前赛事相关赛程范围、窗口数量、排序与权限日志分工。
- [模块 Context Pack](../../preanalysis/01-context-pack.md)、[模块问题清单](../../preanalysis/03-clarification-questions.md)（`Q-001` 用户确认物理删除来源拒绝、`Q-005` 双段窗口语义闭合、`Q-008` 权限 `#148` 与只读无日志闭合、`Q-004`/`Q-009` 超出接口范围；`Q-003`/`Q-010` 仅涉及候选区，不影响本接口）、[匹配页原型记录](../../preanalysis/evidence/原型-匹配赛事.md)及[传统赛事匹配参考](../../preanalysis/evidence/既有赛事匹配与按钮防抖参考.md)（仅对照传统双段预览差异，不沿用贝泰复赛时间、`<= now` 归前段或无联赛返空列表口径）。
- [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`/paths/~1relations~1sporttery~1competition~1source-matches/get`、`listSourceMatches_1`、`CommonResultListSportterySourceMatchPreviewItem`、`SportterySourceMatchPreviewItem`）、[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`/paths/~1data-backend~1relations~1sporttery~1competition~1source-matches/get`、`mirrorRestGet_14`）、[竞彩管理详细设计](../../../../../global/source-materials/api-docs/竞彩管理详细设计文档.md)（§4、§5.1、§6.1、§6.2、§7.2、§8.2）及 [Vegas2.0 接口错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)（L25～L36、L113、L116）：补齐传输结构、上海时区单截点、`int64` 类型与错误码契约。
- 复用模块级 [FC-003 双预览和比赛状态](../../preanalysis/context-cards/FC-003-双预览和比赛状态.md)、[DC-003 竞彩赛程预览](../../preanalysis/data-closures/DC-003-竞彩赛程预览.md)（`test-point-ready`），配合[第 13 轮数据库设计与权限变更](../../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md)（L1145）、[DDL 快照 2026-10-26](../../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql) 与 [MOD-15 系统权限分析](../../../../MOD-15-系统权限/01-迭代深度分析报告.md)（L161、L223）：明确来源六表角色、连接谓词与权限边界。
- 历史对照：[第 12 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-12轮冲刺.md)：确认第 12 轮无本接口，为第 13 轮全新接口，无历史同接口方案需承接。
- 工程可观察性与框架能力参考（仅判断观察与实现，不定义业务预期）：[测试代码知识图谱](../../../../../../test-league-platform/docs/测试工程/测试代码知识图谱.md)（第 3～6、10 节）、[测试脚本开发规范](../../../../../../test-league-platform/docs/测试工程/测试脚本开发规范.md)（第 5～10 节）、[代码编写规则](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)（第 2.1、3、4 节），以及 [common/api.py](../../../../../../test-league-platform/common/api.py)、[apis/_data_bff.py](../../../../../../test-league-platform/apis/_data_bff.py)、[sporttery_match_monitoring/conftest.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/conftest.py)、[test_get_sporttery_match_monitor.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_monitor.py) 与 [test_matchup_realtime_nami_get.py](../../../../../../test-league-platform/testsuites/data-bff/matchup/test_matchup_realtime_nami_get.py)。

### 公共前提与判定

1. **认证上下文**：均使用已登录且具备 `#148`（`jcxxgl:jcssgl:query`）权限的测试账号，经管理端 BFF 发起 `GET /data-backend/relations/sporttery/competition/source-matches` 请求；方案与测试点不记录任何账号密码、Cookie 或 Token。
2. **样本隔离**：所有涉及数据库的场景均使用独占隔离的 `league_id`/`match_id`/`team_id` 样本，不依赖也不破坏环境存量采集数据或共享主数据；测试结束后按登记样本键精确清理。
3. **成功共同预期**：HTTP `200`、`code=0`、`message="OK"`、`data` 为 `SportterySourceMatchPreviewItem` 数组（0～10 条，无符合条件赛程时为 `[]` 而非 `null`，无顶层分页 `meta` 包装）；每条记录恰含 6 个字段（`matchId`、`matchNo`、`leagueName`、`matchTime`、`homeTeamName`、`awayTeamName`），其中 `matchTime` 按平台既有通用设计序列化为 `"yyyy-MM-dd HH:mm:ss"`。
4. **业务校验失败共同预期**：HTTP `200`、`code=2`、`data=null`、`message` 非空；因 PRD 与 OpenAPI 未锁定具体英文参数名提示文案与多参数校验先后顺序，正式断言严格区分已确认错误码 `code=2` 与未定义精确文案（源码实现观察归入第四节，不写入正式断言）。
5. **参数类型绑定错误共同预期**：2026-12-21 测试环境全局 `MethodArgumentTypeMismatchException` 统一处理后，非合法整数、小数或整型溢出触发 HTTP `200`、`{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`（与旧 PRD L54 表格及未同步本地源码返回的裸 `400` 不同）。
6. **独立核对原则**：涉及数据库的场景（备注标注 `DC-003`）在后续自动化设计阶段通过独立 SQL 按 `DC-003` 路径核对窗口集合、字段映射与排序，不复制实现代码作为唯一判据。

## 三、测试内容

### 预期目标

验证 `GET /data-backend/relations/sporttery/competition/source-matches` 严格执行运动项目双分表路由与来源存在性校验、捕获 `Asia/Shanghai` 单一时间截点并分别截取前后各最多 5 场（不互相借额、`match_time == now` 归后段、同刻按 `match_id` 方向决胜、排除 `match_time IS NULL`）后按 `matchTime ASC, matchId ASC` 合并返回、准确区分合法无赛程空数组与来源不存在错误、保持独立于销售状态/业务日/`s_match`/匹配关系、完成主客队名全称优先/简称兜底/缺失容错及 `if_change` 不翻转、`int64` 无截断、拦截缺失/非法/溢出参数并保持重复调用只读零副作用。

| 序号 | 测试项 | 测试点 | 备注 |
| --- | --- | --- | --- |
| 1 | 双段窗口与合并排序 | **【足球前后均超 5 场截断与跨段反序 ID 升序合并】** 准备足球独占联赛（`sporttery_football_league`）下 7 场过去赛程（`match_time < now`）与 7 场未来赛程（`match_time >= now`），且构造过去赛程 `match_id` 大于未来赛程 `match_id` 的跨段反序样本；请求 `GET /data-backend/relations/sporttery/competition/source-matches?sportId=1&sportteryLeagueId=<L_fb>` → HTTP `200`、`code=0`、`message="OK"`、无分页 `meta`，`data` 恰返回 10 条（过去最近 5 场 + 未来最早 5 场），严格按 `matchTime ASC, matchId ASC` 排列，每条恰含 6 字段（`matchId`/`matchNo`/`leagueName`/`matchTime`/`homeTeamName`/`awayTeamName`），`matchTime` 格式为 `"yyyy-MM-dd HH:mm:ss"`、`matchId` 为竞彩官方 ID。 | RSU-008、Q-005、OpenAPI、FC-003、DC-003；跨段反序构造 |
| 2 | 双段窗口与合并排序 | **【篮球前后均超 5 场截断与跨段反序 ID 升序合并】** 对称准备篮球独占联赛（`sporttery_basketball_league`/`match`/`team`）下 7 场过去赛程与 7 场未来赛程，且构造跨段反序 `match_id`；请求 `sportId=2&sportteryLeagueId=<L_bb>` → 恰返回 10 条（过去最近 5 场 + 未来最早 5 场），严格按 `matchTime ASC, matchId ASC` 排列，6 字段全部准确映射自篮球来源表。 | RSU-008、Q-005、OpenAPI、FC-003、DC-003；足球/篮球对偶分支对称覆盖 |
| 3 | 单侧不足不借额 | **【前段不足 5 场、后段超 5 场不借额（足球）】** 准备足球独占联赛含 2 场过去赛程（`< now`）与 8 场未来赛程（`>= now`）；请求 `sportId=1` 与该 `sportteryLeagueId` → `data` 恰返回 `2 + 5 = 7` 条（全部 2 场过去 + 最早 5 场未来），不借用前段剩余 3 场额度多返未来赛程，按 `matchTime ASC, matchId ASC` 排列。 | RSU-008、Q-005、OpenAPI、DC-003 |
| 4 | 单侧不足不借额 | **【前段超 5 场、后段不足 5 场不借额（篮球）】** 准备篮球独占联赛含 8 场过去赛程（`< now`）与 2 场未来赛程（`>= now`）；请求 `sportId=2` 与该 `sportteryLeagueId` → `data` 恰返回 `5 + 2 = 7` 条（最近 5 场过去 + 全部 2 场未来），不借用后段剩余额度多返过去赛程，按 `matchTime ASC, matchId ASC` 排列。 | RSU-008、Q-005、OpenAPI、DC-003；对称覆盖 |
| 5 | 单侧为空边界 | **【仅有过去赛程或仅有未来赛程各至多 5 场】** 分别准备两个独占来源联赛：① 足球联赛仅含 6 场过去赛程（0 场未来）；② 篮球联赛仅含 6 场未来赛程（0 场过去）；分别以对应 `sportId` 与 `sportteryLeagueId` 请求 → ① 恰返回过去最近 5 场；② 恰返回未来最早 5 场，均不跨段补足至 10 场，且各自按 `matchTime ASC, matchId ASC` 排列。 | RSU-008、Q-005、OpenAPI、DC-003 |
| 6 | 时区截点校验 | **【`Asia/Shanghai`（UTC+8）8 小时时差窗前后段归属】** 准备足球独占联赛，在距当前上海时间 `now_shanghai` 前 1～4 小时（晚于 `now_utc`、早于 `now_shanghai`）放置 6 场赛程，在 `now_shanghai` 后 1～4 小时放置 6 场赛程；请求 `sportId=1` 与该 `sportteryLeagueId` → 前 1～4 小时内 6 场全部落入过去段并截选最近 5 场，后 1～4 小时内 6 场全部落入后段并截选最早 5 场，共返回 10 条（验证截点使用 `Asia/Shanghai` 而非 UTC）。 | Q-005、OpenAPI、FC-003、DC-003；时钟环境前提见第四节 |
| 7 | 截点相等边界 | **【`match_time == now` 归入后段且不重复入窗】** 准备来源联赛在 `< now` 存在 6 场、`== now` 存在 1 场（记为 `M_now`）、`> now` 存在 5 场；于上海时刻 `now` 发起查询 → 返回 10 条，包含 `< now` 最近 5 场、`M_now` 及 `> now` 最早 4 场；`M_now` 归入后段并占用后段 5 场配额（不计入前段，结果中仅出现 1 次且排在全部 `< now` 赛程之后）。 | Q-005、OpenAPI、FC-003、DC-003；精确截点适配说明见第四节 |
| 8 | 同刻截选与合并排序 | **【足球前后段截断点同 `match_time` 的 ID 决胜与最终升序】** 准备足球独占联赛：① 过去段含 3 场较近赛程 + 同最早入窗时刻 `T_p` 的 4 场赛程（`match_id` 为 `101`/`202`/`303`/`404`）；② 未来段含 3 场较近赛程 + 同最晚入窗时刻 `T_f` 的 4 场赛程（`match_id` 为 `501`/`602`/`703`/`804`）；请求 `sportId=1` → 过去段 `T_p` 截选保留较大 `match_id` 的 `303`、`404`（淘汰 `101`、`202`），未来段 `T_f` 截选保留较小 `match_id` 的 `501`、`602`（淘汰 `703`、`804`）；最终 10 条按 `matchTime ASC, matchId ASC` 排列，`T_p` 处顺序为 `[303, 404]`、`T_f` 处顺序为 `[501, 602]`。 | Q-005、OpenAPI、DC-003；截断决胜与合并反转校验 |
| 9 | 同刻截选与合并排序 | **【篮球前后段截断点同 `match_time` 的 ID 决胜与最终升序】** 对称在篮球独占联赛构造过去段截断点同刻 4 选 2（留大 `match_id`）与未来段截断点同刻 4 选 2（留小 `match_id`）；请求 `sportId=2` → 截选集合与最终 `matchTime ASC, matchId ASC` 排序顺序与足球完全对称一致。 | Q-005、OpenAPI、DC-003；足球/篮球对称覆盖 |
| 10 | 空开赛时间排除 | **【混合存在 `match_time IS NULL` 赛程时仅排除空时间行】** 足球与篮球各准备 1 个独占联赛，每个联赛含 2 场过去、2 场未来及 2 场 `match_time IS NULL` 的赛程；分别以对应 `sportId` 与 `sportteryLeagueId` 请求 → 均返回 `code=0`、`data` 仅含 4 条非空时间赛程（按 `matchTime ASC, matchId ASC`），`match_time IS NULL` 记录不进入预览且不报错。 | OpenAPI、FC-003、DC-003 |
| 11 | 无赛程数据 | **【足球合法来源赛事无赛程返回空数组】** 在 `sporttery_football_league` 准备合法独占联赛 `L_empty_fb`，`sporttery_football_match` 无该 `league_id` 的任何记录；请求 `sportId=1&sportteryLeagueId=<L_empty_fb>` → HTTP `200`、`code=0`、`message="OK"`、`data=[]`（严格为空数组而非 `null`，区别于来源不存在 `code=2`）。 | OpenAPI、Q-001、DC-003 |
| 12 | 无赛程数据 | **【篮球合法来源赛事无赛程返回空数组】** 在 `sporttery_basketball_league` 准备合法独占联赛 `L_empty_bb`，`sporttery_basketball_match` 无该 `league_id` 的任何记录；请求 `sportId=2&sportteryLeagueId=<L_empty_bb>` → HTTP `200`、`code=0`、`message="OK"`、`data=[]`。 | OpenAPI、Q-001、DC-003；对称覆盖 |
| 13 | 无赛程数据 | **【合法来源赛事全部赛程 `match_time IS NULL` 返回空数组】** 足球与篮球各准备 1 个独占联赛，其下均存在 2 条 `match_time IS NULL` 的赛程且无非空时间赛程；分别请求 → 均返回 HTTP `200`、`code=0`、`message="OK"`、`data=[]`（不报 `code=31` 且不返回空时间记录）。 | OpenAPI、DC-003 |
| 14 | 非过滤属性全分区 | **【全量 `sell_status` 状态族与 `business_date` 不过滤】** 在足球与篮球独占联赛窗口内分别准备覆盖 `sell_status` 全取值（`0` 待开售、`1` 在售/已开售、`2` 暂停/停售、`3` 已停售/已开奖、`4` 已开奖、`NULL`）及不同 `business_date`（历史日期、当日、未来日期、`NULL`）的赛程（单联赛每侧 ≤ 5 场）；分别请求 → 上述全部赛程均正常返回，不因销售状态或业务日被过滤。 | RSU-008、OpenAPI、FC-003、DC-003；状态全分区展开 |
| 15 | 来源域与标准域隔离 | **【独立于 `s_match_id`（含已替换标准比赛）及 `r_sporttery_basic_data` 匹配状态】** 准备已匹配（存在 `r_sporttery_basic_data` 记录）与未匹配（无关系记录）的来源联赛，下挂窗口赛程分别覆盖 `s_match_id IS NULL`、`s_match_id` 指向正常 `s_match`（与官方 `match_id` 数值不同）及 `s_match_id` 指向 `replace_id IS NOT NULL` 的已替换 `s_match`；分别请求 → 所有赛程均正常返回（不套用标准预览的 `replace_id` 过滤，不依赖匹配关系），且 `data[].matchId` 始终等于 `sporttery_*_match.match_id` 而非 `s_match.match_id`。 | FC-003、DC-003、API-003 |
| 16 | 查询范围隔离 | **【同运动不同联赛与 `league_id IS NULL` 赛程隔离】** 在足球与篮球中各准备两个独占联赛 `L_A`、`L_B` 各自的窗口赛程，并准备 1 条 `league_id IS NULL` 的赛程；分别查询 `L_A` → 仅返回 `L_A` 的赛程，不混入 `L_B` 或 `league_id IS NULL` 的记录。 | RSU-008、DC-003 |
| 17 | 查询范围隔离 | **【相同数值 `league_id` 与 `team_id` 跨运动双分表严格隔离】** 在足球与篮球联赛表分别准备相同数值主键 `league_id = X`（不同 `league_name`）、在足球与篮球球队表准备相同数值主键 `team_id = H`/`A`（不同队名），并在两张赛程表下各挂可区分的窗口赛程；分别请求 `(sportId=1, X)` 与 `(sportId=2, X)` → `sportId=1` 仅返回足球简称、足球赛程与足球队名，`sportId=2` 仅返回篮球简称、篮球赛程与篮球队名，互不串表。 | 竞彩管理详细设计 §5.1、FC-003、DC-003 |
| 18 | 足球队名回退真值表 | **【足球主客队名全称优先、空/`""`/纯空格回退简称及双空返 `null`】** 准备足球独占联赛下 4 场窗口赛程覆盖主客队名真值组合：① 主客队 `team_full_name` 与 `team_name` 均非空（含中文/英文/数字/符号）；② 主队 `team_full_name=NULL`、`team_name` 有效，客队 `team_full_name=""`、`team_name` 有效；③ 主队 `team_full_name="   "`（纯 ASCII 空白）、`team_name` 有效，客队 `team_full_name` 有效、`team_name=""`；④ 主队全称/简称均 `NULL`，客队全称 `""` 且简称 `"   "`；请求 `sportId=1` → ① 返回各自 `team_full_name` 原文；②③ 全称 `NULL`/`""`/纯空格侧回退 `team_name`，全称有效侧返回 `team_full_name`；④ 双空侧均返回 `null` 且赛程行保留。 | OpenAPI、竞彩管理详细设计 §8.2、FC-003、DC-003；合成回退字段真值表与空串边界 |
| 19 | 篮球队名回退真值表 | **【篮球主客队名全称优先、空/`""`/纯空格回退简称及双空返 `null`】** 对称在篮球来源表构造上述 4 组主客队名真值组合；请求 `sportId=2` → 主客队全称优先、全称 `NULL`/`""`/纯空格回退简称、双空返回 `null` 且保留赛程行，与足球完全对称一致。 | OpenAPI、竞彩管理详细设计 §8.2、FC-003、DC-003；足球/篮球对称覆盖 |
| 20 | 球队关联缺失容错 | **【主/客 `team_id` 为 `NULL`、同运动缺队记录或仅存异运动队表时返回 `null` 且不丢赛程】** 在足球与篮球独占联赛下各准备 3 场窗口赛程：① `home_team_id IS NULL`、`away_team_id` 有效；② `home_team_id` 有效、`away_team_id` 指向同运动球队表不存在但**异运动球队表存在**的 `team_id`；③ `home_team_id` 与 `away_team_id` 均不存在于同运动球队表；分别请求 → 3 场赛程全部保留返回，有效侧返回对应队名，缺失或仅存异运动队表的一侧严格返回 `null`（不跨运动取队名、不丢赛程、不报 `code=31`）。 | OpenAPI、FC-003、DC-003 |
| 21 | 主客方向不变性 | **【`if_change` 为 `0`/`1`/`NULL` 时主客队名不翻转】** 在足球与篮球独占联赛下各准备 3 场窗口赛程，分别设 `if_change=0`、`if_change=1`、`if_change IS NULL`，且主客队名称明显可区分；分别请求 → 3 场赛程的 `homeTeamName` 始终对应 `home_team_id`、`awayTeamName` 始终对应 `away_team_id`，不因 `if_change=1` 互换主客队名。 | API-003、DC-003 |
| 22 | 可空字段映射 | **【`leagueName` 为 `NULL` 不回退全称与 `matchNo` 为 `NULL` 容错】** 在足球与篮球各准备 1 个独占联赛，设 `league_name IS NULL` 且 `league_full_name="某竞彩联赛完整全称"`，其下准备 2 场窗口赛程（1 场 `match_no="周二301"`，1 场 `match_no IS NULL`）；分别请求 → 两场均正常返回，`leagueName` 均为 `null`（不回退 `league_full_name`），`matchNo` 分别为 `"周二301"` 与 `null`。 | OpenAPI、API-003、DC-003 |
| 23 | 长整型 ID 精度 | **【超 `int32` 上限的合法 `int64` `sportteryLeagueId` 与 `matchId` 无截断】** 准备来源联赛 `league_id > 2147483647`（合法正 `int64`）及下挂窗口赛程 `match_id > 2147483647`（覆盖 `sportId=1`/`2`）；以该大 `int64` `sportteryLeagueId` 发起请求 → 返回 HTTP `200`、`code=0`，响应 `data[].matchId` 完整保留原始 64 位整数值，无溢出或截断。 | OpenAPI、竞彩管理详细设计 §5.1、DC-003 |
| 24 | 来源存在性校验 | **【足球与篮球不存在的来源赛事 ID 拒绝查询】** 选取足球联赛表不存在的正整数 `L_missing_fb` 与篮球联赛表不存在的正整数 `L_missing_bb`（且对应赛程表无赛程）；分别请求 `(sportId=1, L_missing_fb)` 与 `(sportId=2, L_missing_bb)` → 均返回 HTTP `200`、`code=2`、`data=null`（`message` 非空），不按成功空数组 `data=[]` 返回。 | Q-001、OpenAPI、DC-003 |
| 25 | 来源存在性校验 | **【物理删除的来源赛事存在残留赛程或残留关系时仍拒绝查询】** 分别在足球与篮球中准备不在 `sporttery_*_league` 表的正整数 `L_deleted`（模拟来源联赛物理删除），但在 `sporttery_*_match` 保留该 `league_id` 的窗口赛程且在 `r_sporttery_basic_data` 保留残留关系；分别请求 `(1, L_deleted)` 与 `(2, L_deleted)` → 均返回 HTTP `200`、`code=2`、`data=null`（`message` 非空），不泄露残留赛程、不返回 `data=[]`。 | Q-001、FC-003、DC-003 |
| 26 | 来源存在性校验 | **【双向跨运动 `sportId` 与 `sportteryLeagueId` 错配拒绝查询】** 准备仅存在于 `sporttery_football_league` 的 `L_fb_only`（及足球赛程）与仅存在于 `sporttery_basketball_league` 的 `L_bb_only`（及篮球赛程）；① 请求 `sportId=2&sportteryLeagueId=<L_fb_only>`；② 请求 `sportId=1&sportteryLeagueId=<L_bb_only>` → 两次均返回 HTTP `200`、`code=2`、`data=null`（`message` 非空），不跨表读取异运动数据。 | 竞彩管理详细设计 §5.1、Q-001、DC-003；双向错配对称覆盖 |
| 27 | 必填参数校验 | **【`sportId` 缺失或空字符串 `""`】** 配合有效正整数 `sportteryLeagueId`，分别：① 省略 `sportId` 参数；② 传入空串 `sportId=` → 均返回 HTTP `200`、`code=2`、`data=null`（`message` 非空）。 | OpenAPI、API-003 §3.2/§3.3；错误码与未定义文案分开断言 |
| 28 | 必填参数校验 | **【`sportteryLeagueId` 缺失或空字符串 `""`】** 配合有效 `sportId=1`（及 `sportId=2`），分别：① 省略 `sportteryLeagueId` 参数；② 传入空串 `sportteryLeagueId=` → 均返回 HTTP `200`、`code=2`、`data=null`（`message` 非空）。 | OpenAPI、API-003 §3.2/§3.3；错误码与未定义文案分开断言 |
| 29 | 必填参数校验 | **【双必填参数同时省略】** 发送不含任何 query 参数的 `GET /data-backend/relations/sporttery/competition/source-matches` → 返回 HTTP `200`、`code=2`、`data=null`（`message` 非空；不预设两参数报错优先级）。 | OpenAPI、API-003 §3.3 |
| 30 | 参数取值范围校验 | **【`sportId` 为公共枚举中本接口排除的运动项目】** 配合有效正整数 `sportteryLeagueId`，分别传入 `toto_dict` `league_sport_id` 中本接口排除的运动 ID（`6` 网球、`13` 橄榄球、`14` 冰球） → 均返回 HTTP `200`、`code=2`、`data=null`（`message` 非空）。 | PRD L5549、OpenAPI、竞彩管理详细设计 §4；区分公共枚举与允许子集 |
| 31 | 参数取值范围校验 | **【`sportId` 为非正或未定义整数】** 配合有效正整数 `sportteryLeagueId`，分别传入 `sportId=0`、`sportId=-1`、`sportId=3` → 均返回 HTTP `200`、`code=2`、`data=null`（`message` 非空）。 | PRD L5549、OpenAPI、API-003 §3.2 |
| 32 | 参数取值范围校验 | **【`sportteryLeagueId` 为 `0` 或负数】** 配合有效 `sportId=1`（及 `sportId=2`），分别传入 `sportteryLeagueId=0`、`sportteryLeagueId=-1` → 均返回 HTTP `200`、`code=2`、`data=null`（`message` 非空）。 | OpenAPI、API-003 §3.2 |
| 33 | 参数类型与溢出校验 | **【`sportId` 非整数字符串、小数或 `int32` 溢出】** 配合有效正整数 `sportteryLeagueId`，分别传入 `sportId="abc"`、`sportId="1.5"`、`sportId=2147483648`（超出 `int32` 上限） → 触发统一参数类型校验拦截，返回 HTTP `200`、`{"code": 2, "message": "参数格式不正确: sportId", "data": null}`。 | 2026-12-21 全局 `MethodArgumentTypeMismatchException` 实测统一口径（旧 PRD L54 为 `400`） |
| 34 | 参数类型与溢出校验 | **【`sportteryLeagueId` 非整数字符串、小数或 `int64` 溢出】** 配合有效 `sportId=1`，分别传入 `sportteryLeagueId="abc"`、`sportteryLeagueId="100.5"`、`sportteryLeagueId=9223372036854775808`（超出 `int64` 上限） → 触发统一参数类型校验拦截，返回 HTTP `200`、`{"code": 2, "message": "参数格式不正确: sportteryLeagueId", "data": null}`。 | 2026-12-21 全局 `MethodArgumentTypeMismatchException` 实测统一口径（旧 PRD L54 为 `400`） |
| 35 | 重复调用与只读性 | **【连续查询结果一致且零写库/零操作日志】** 准备开赛时间远离当前时刻 `now`（避免两次调用间隔恰有赛程跨过截点）的足球与篮球独占联赛样本；连续两次以相同参数调用本接口，并对比请求前后 6 张竞彩来源表、`r_sporttery_basic_data`、`s_match` 与 `toto_operation_record` → 两次返回 `data` 内容与顺序完全一致，上述业务表无任何增删改，且 `toto_operation_record` 不新增操作日志。 | 竞彩管理详细设计 §7.2、Q-008、PRD L5970、API-003 §6.2、DC-003 |

### 需求覆盖与职责边界

| 需求来源 | 覆盖去向 | 说明 |
| --- | --- | --- |
| `RSU-008`（匹配赛事规则 2：当前赛事前后各 5 场竞彩赛程，按开赛时间顺序排列） | 接口测试点：序号 1～23、35；前端表格展示列（赛事简称、开赛时间、主队全称、客队全称）、日期显示样式与空赛程/空队名占位样式：前端功能测试（`Q-005`） | 接口提供结构化赛程预览列表；UI 时间格式化与缺值占位文本归前端功能测试。 |
| `Q-001`（物理删除来源赛事拒绝策略） | 接口测试点：序号 24～26；已打开失效匹配页的前端提示与跳转交互：前端功能测试 | `Q-001` 明确不推断前端对已打开失效页面的处理方式。 |
| `PBL-632` / `PRD L54` / `PRD L5549` & OpenAPI 传输契约 | 运动项目子集限制、必填/正数校验与 `400` 类型绑定错误：序号 27～34；`int64` 精度与可空字段：序号 22～23 | 仅覆盖本接口契约，不套用公共枚举全部运动项目。 |
| `PBL-639` / `RSU-019` / `RSU-022` / `RSU-023` / `RSU-024`（PRD L6285～L6287 权限 `#148` 与 L5970 操作日志） | 只读不写操作日志：序号 35；网关未登录（`1002`）与 `#148` 角色权限拦截（`1005`）：统一鉴权/权限专项测试（`MOD-15`）；菜单与入口显隐：前端功能测试 | 常规业务单接口默认不重复展开 `1002`/`1005` 网关级拦截。 |
| `Q-004` / `RSU-020`（`Q-009`） | 进入匹配页与候选并行加载时机、匹配成功后左侧是否重拉：前端功能测试；非复杂页面 ≤2s 响应指标：非功能/性能专项测试 | 本接口为纯后端只读查询，不负责页面生命周期或性能压测。 |
| 相邻接口隔离（`API-001` / `API-002` / `API-004` / `API-005` 及 `PBL-633` 竞彩球队赛程预览） | 分别归属各自接口方案 | 不假定本接口与 `API-004` 共用同一时刻截点或场次一一对应。 |

## 四、差异与工程适配

### 1. 已知实现偏差说明与未纳入正式测试表的实现观察

- **已知实现偏差核对结论**：经逐项对照第 13 轮 PRD、模块用户确认（`Q-001`/`Q-005`/`Q-008`）、平台既有通用设计与 OpenAPI，**本接口当前静态实现未发现违背需求或既有通用设计的实现偏差**。`matchTime` 在 OpenAPI 标注 `format: date-time` 而实际按 `"yyyy-MM-dd HH:mm:ss"` 输出属平台 `CommonConfigBeans` 既有通用设计，已在公共前提明确按 `"yyyy-MM-dd HH:mm:ss"` 断言。
- **未纳入正式测试表的实现观察（不得升级为确定预期）**：
  1. **业务错误提示文案与多参数校验顺序**：OpenAPI 仅定义返回 `code=2`，PRD 未约定英文参数名提示文案及多参数同时非法时的先后顺序。当前源码观察顺序为 `sportId` → `sportteryLeagueId` → 来源存在性，观察文案为 `"sportId 不能为空"`、`"sportId 仅支持 1（足球）或 2（篮球）"`、`"sportteryLeagueId 必须为正数"`、`"竞彩赛事不存在"`（后者见 `Q-001` 记录），不作为正式失败判据。
  2. **队名 Unicode 空白细分与不裁剪行为**：源码 `firstNonBlank` 对非空白队名不做首尾空白裁剪，且 Java `String.isBlank()` 将全角空格 `\u3000` 判为空白而将不间断空格 `\u00A0` 判为非空白，属纯源码实现细节。
  3. **`leagueName` 空串/纯空白透传差异**：`leagueName` 直接返回 `league.getLeagueName()`，不经过 `firstNonBlank`；若库内 `league_name` 为 `""` 或 `"   "`，当前源码会原样返回而非转 `null`，正式表仅对契约明确的正常值与 `NULL` 建断言。
  4. **BFF `TrimRequestWrapper` 对 GET 参数空格的处理观察**：非精确 `Content-Type: application/json` 时仅裁剪同名参数 `values[0]` 的首尾 ASCII 空格（纯空白如 `?sportId=%20%20` 转为 `sportId=` 由后端绑为 `null` 报 `code=2`，前后空格如 `?sportId=%201%20` 裁剪为 `1`）；携带精确 `Content-Type: application/json` 发 GET 或传重复键时的差异属过滤器实现观察。
  5. **实库列宽差异与时钟环境假设**：2026-12-02 实库核验确认来源赛程/联赛缺列风险已消除（`Q-007`），但来源球队表 `team_name`/`team_full_name` 仍为 `varchar(50)`/`varchar(100)`（小于实体 `@Column(length=128)`），造数须遵守实库列宽；测试环境应用服务与 MySQL 时钟均对齐 `Asia/Shanghai` 尚属未实测假设（`Q-005`），待执行准备阶段核验。

### 2. 现有测试框架适配评估

- **常规查询、双分表与动态预期核对（序号 1～5、8～26）**：API 可观察；现有测试框架已直接支持（`DataBff` 经 `common/api.py` 发 GET、`DB_CONN` 独立构造动态预期并用 `json_tools.diff` 比对），可沿用 `data/init/<模块>基础数据.xlsx` + `conftest.py` 四段式 `package` 级 fixture + 单用例 generator 差异造数/精确清理模式，由后续自动化设计按 `代码编写规则.md` §2.1 决策闭包组织与独占 ID 段。
- **时区与精确截点边界（序号 6、7）**：API 可观察；序号 6 可借助相对 `now_shanghai` 前后 1～4 小时动态时间样本直接由现有框架实现；序号 7（`match_time == now`）因框架无法直接冻结远端服务端毫秒时钟，需由自动化设计阶段评估目标环境时钟一致性及受控时钟/秒级探针实现方案，若无受控时钟注入能力须在自动化设计中登记环境限制而非删点或改写预期。
- **缺参、空串与空请求参数（序号 27～29）**：API 可观察；现有框架 `common/api.py` L163 对空 dict `{}` 不附加 query string 可直接覆盖序号 29，但 Excel 参数 Sheet 若含全空行需在最右侧补无表头编号列规避 `Excel.__get_data` 空行截断；空串参数（`sportId=""`、`sportteryLeagueId=""`）需在 generator 中显式保留键值为 `""` 传给 `httpx` `params=`。
- **统一参数类型绑定错误 `code=2`（序号 33～34）**：API 可观察；2026-12-21 测试环境已将 `@RequestParam` `MethodArgumentTypeMismatchException` 统一封装为 HTTP `200`、`{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`，已在 Excel 中静态固化完整预期 JSON。
- **重复调用与只读副作用核对（序号 35）**：API 可观察；现有框架已直接支持，可参考 `test_get_sporttery_match_monitor.py`（L130～L142）在 `yield` 前后快照来源 6 表、`r_sporttery_basic_data`、`s_match` 与 `toto_operation_record`，并用 `data_bff.session.get` 校验二次响应完全一致（样本须远离当前时刻以避免跨秒滑窗）。

**交付状态**：`ready`（模式：单接口测试方案；范围：`API-003` `GET /data-backend/relations/sporttery/competition/source-matches` 全量业务与契约测试点共 35 条；无阻塞问题；尚未进入自动化设计、未生成 SQL/Excel/脚本，亦未执行，请审阅确认）。
