# 竞彩赛事列表查询接口测试方案

> 接口：`GET /data-backend/sporttery/competition`  
> 内部 operation：`GET /sporttery/competition`，`listCompetitions`  
> API-ID：`API-001`  
> 方案状态：`ready`（待用户审阅确认）  
> 执行状态：尚未执行

## 一、测试类型

单接口查询与契约测试，覆盖足球/篮球双来源分表路由与合并、同 ID 跨运动隔离、来源匹配状态派生与多关系防扩增、物理删除来源与残留关系隔离（`Q-001`）、简称/全称忽略英文大小写模糊筛选与可空/空串边界、单条来源摘要定位（`RSU-007`）、多条件合取筛选与空结果分支、跨运动全局合并排序与稳定次级排序、1-based 分页与 `meta` 计算、7 项响应字段契约、与 `API-005` 批量匹配写后状态联动、参数业务校验与框架绑定错误、只读无副作用及可控服务异常兜底；网关级未登录拦截（`code=1002`）与菜单角色 URL 权限拦截（`#148 jcxxgl:jcssgl:query` → `code=1005`）统一收敛至鉴权/权限专项测试与前端功能测试，不作为本单接口业务测试点展开；不生成独立 SQL、Excel、测试代码或自动化实施方案。

## 二、依据与范围

- [API-001 接口分析](./interface-analysis.md)、[接口问题清单](./clarification-questions.md)：分析状态 `ready`、测试方案就绪为“是”，无接口专属待确认问题。
- [MOD-11-03-01-赛事列表需求包](../../MOD-11-03-01-赛事列表/00-module-requirement-pack.md)、[MOD-11-03-02-匹配赛事需求包](../../MOD-11-03-02-匹配赛事/00-module-requirement-pack.md)、[父模块需求包](../../preanalysis/00-module-requirement-pack.md)、[RSU-001～RSU-007 与共享条款映射](../../preanalysis/02-sentence-test-point-map.md)、[适用共享条款](../../preanalysis/evidence/第13轮PRD-适用共享条款.md)、[第 13 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L54、L5532～L5576、L6285～L6287、L6328）及 [第 13 轮 PBL](../../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv)（`PBL-632`/`PBL-639`）。
- [模块 Context Pack](../../preanalysis/01-context-pack.md)、[模块问题清单](../../preanalysis/03-clarification-questions.md)（`Q-001`/`Q-002`/`Q-007`/`Q-008` `answered`、`Q-004`/`Q-009` `out-of-scope`；`Q-003`/`Q-010` 仅涉匹配页候选区，不阻塞本接口）、[赛事列表原型记录](../../preanalysis/evidence/原型-赛事列表.md)。
- [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`/paths/~1sporttery~1competition/get`、`CommonResultPageableSportteryCompetitionPageItem`、`SportteryCompetitionPageItem`）、[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`/paths/~1data-backend~1sporttery~1competition/get`）、[竞彩管理详细设计](../../../../../global/source-materials/api-docs/竞彩管理详细设计文档.md)（§4、§5.1、§6.1、§6.2）、[Vegas2.0 接口错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)（L25～L36、L113、L116）及 [第 13 轮数据库设计与权限变更](../../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md)（L988～L1000、L1145 `#148`）。
- 复用模块级 [FC-001](../../preanalysis/context-cards/FC-001-候选联动和页面状态.md) 与 [DC-001](../../preanalysis/data-closures/DC-001-数据闭包.md)（`test-point-ready`），并对照邻接写接口 [API-005 接口分析](../API-005-create-competition-relations/interface-analysis.md) 核验写后状态刷新与 `updateTime` 不变边界；2026-12-02 已通过 [实库结构探查工具](../../../../../tools/db_schema/db_inspect.py) 核验 `sporttery_*_league.select_sort_order` 与 `toto_dict` `league_sport_id`。
- 测试工程参考（仅核实 API 可观察性与框架适配，不作业务预期来源）：[测试代码知识图谱](../../../../../../test-league-platform/docs/测试工程/测试代码知识图谱.md)、[测试脚本开发规范](../../../../../../test-league-platform/docs/测试工程/测试脚本开发规范.md)、[代码编写规则](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)、[common/api.py](../../../../../../test-league-platform/common/api.py)、[apis/_data_bff.py](../../../../../../test-league-platform/apis/_data_bff.py)、[test_get_alert_list.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/test_get_alert_list.py)、[test_get_sporttery_match_monitor.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_monitor.py)。

### 公共前提与判定

1. 默认使用已登录且已授予 `#148`（`jcxxgl:jcssgl:query`）权限的测试账号，经管理端 BFF 发起 `GET /data-backend/sporttery/competition`（跨接口写后联动序号 30 需同时具备 `#149 jcxxgl:jcssgl:match`）。
2. 数据隔离与共享表并存原则：本接口无时间范围参数，共享环境 `sporttery_football_league`/`sporttery_basketball_league` 可能已有存量数据。带专属关键词前缀或 `sportId + sportteryLeagueId` 的场景以专属样本圈定精确全集；不传/传空 `queryString` 的场景须通过独立数据库查询结合可控最新 `update_time` 与全量计数核对 `data` 顺序及 `meta`，不得假设来源表仅含本次新造数据。独占测试样本严禁破坏或修改共享存量数据。
3. 成功共同预期：HTTP `200`、`code=0`、`message="OK"`、`data` 为 `SportteryCompetitionPageItem[]`（空结果或越界页为 `[]`，非 `null`）、`meta` 为 `{"totalPages": int, "totalElements": long}`；每条记录精确包含 7 个字段（`sportId`、`sportName`、`sportteryLeagueId`、`leagueName`、`leagueFullName`、`matchStatus`、`updateTime`），不输出实体内部列（如 `leagueColor`、`selectSortOrder`、`createTime`）；`updateTime` 按全平台既有统一格式 `"yyyy-MM-dd HH:mm:ss"`（秒级精度、北京时间）断言；可空字段显式序列化为 `null`，不与 `""` 或缺键混淆。
4. 业务校验失败共同预期（`code=2`）：HTTP `200`、`code=2`、`data=null`、`meta=null`、`message` 非空。因 PRD 与 OpenAPI 仅锁定错误码 `2` 而未限定本接口各参数的具体中文校验文案，正式断言将已确认错误码与未定义文案分开，不把源码现行文案升级为需求契约，亦不预设多参数并存时的校验先后顺序。
5. 参数类型绑定错误共同预期（`code=2`）：2026-12-21 测试环境实测全局 `MethodArgumentTypeMismatchException` 统一处理已将 `@RequestParam` 类型/溢出错误收敛为 HTTP `200`、`{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`（**不含 `meta` 键**，与旧 PRD L54 表格及未同步本地源码返回的裸 `400` 不同）。
6. 涉及数据库数据核对的测试点均在 `备注` 标注 `DC-001`（不依赖数据库的纯参数/异常校验不标注），后续自动化设计须通过独立查询核对，不得照搬实现逻辑作为唯一判据。

## 三、测试内容

### 预期目标

验证 `GET /data-backend/sporttery/competition` 准确执行足球/篮球双来源分表路由与合并、同 ID 跨运动隔离、来源物理删除与残留关系隔离、多关系去重与 `source_type=4` 匹配状态判定、简称/全称忽略英文大小写模糊筛选与空串/可空边界、单条来源摘要定位、多条件合取与空结果、跨运动全局 `updateTime` 倒序、`sportteryLeagueId` 倒序及 `sportId` 升序稳定排序、1-based 分页与 `meta` 计算、7 项响应字段契约、与 `API-005` 写后联动、业务/框架参数拦截、只读幂等零副作用及可控服务异常兜底。

| 序号 | 测试项 | 测试点 | 备注 |
| --- | --- | --- | --- |
| 1 | 运动项目筛选与分表路由 | 【默认查全部运动（足球与篮球合并）】在受控数据基线中准备足球与篮球现存来源联赛各至少 1 条；不传 `sportId` 调用 `GET /data-backend/sporttery/competition`（配合可控专属前缀或独立全表快照核对） → 返回 HTTP `200`、`code=0`、`message="OK"`，结果同时包含足球（`sportId=1, sportName="足球"`）与篮球（`sportId=2, sportName="篮球"`）来源记录，`meta.totalElements` 等于两运动命中之和。 | RSU-001、RSU-004、FC-001、DC-001 |
| 2 | 运动项目筛选与分表路由 | 【仅筛选足球】同一受控基线包含足球与篮球现存来源联赛；传 `sportId=1` 查询 → 仅返回来自 `sporttery_football_league` 的记录（全部满足 `sportId=1, sportName="足球"`），不含任何篮球记录，`meta.totalElements` 与 `meta.totalPages` 仅统计足球命中集。 | RSU-001、RSU-004、DC-001 |
| 3 | 运动项目筛选与分表路由 | 【仅筛选篮球】同一受控基线包含足球与篮球现存来源联赛；传 `sportId=2` 查询 → 仅返回来自 `sporttery_basketball_league` 的记录（全部满足 `sportId=2, sportName="篮球"`），不含任何足球记录，`meta.totalElements` 与 `meta.totalPages` 仅统计篮球命中集。 | RSU-001、RSU-004、DC-001 |
| 4 | 运动项目筛选与分表路由 | 【可选数值 query 参数传空串等价省略】分别或同时传入 `sportId=`、`matchStatus=`、`sportteryLeagueId=`、`page=`、`size=`（空串值）发起请求 → 均按 `null`/默认值处理，返回 `code=0`（不报 `code=2` 或 `code=400`），结果与完全省略这些参数（全运动、全状态、第 1 页、每页 10 条）一致。 | OpenAPI、API-001 §3.2、DC-001 |
| 5 | 运动项目筛选与分表路由 | 【同 ID 跨运动主数据与匹配状态双向隔离】在 `sporttery_football_league` 与 `sporttery_basketball_league` 中均准备相同 `BIGINT` 主键 `league_id=L1`（`> 2147483647`）与 `league_id=L2`（两侧名称与更新时间各异），并在 `r_sporttery_basic_data` 中仅写入 `(source_type=4, sport_id=1, sporttery_league_id=L1)` 与 `(source_type=4, sport_id=2, sporttery_league_id=L2)`；不传 `sportId` 按专属前缀查询 → 返回 4 条独立记录：足球 `L1` 为 `matchStatus=1`、篮球 `L1` 为 `matchStatus=0`，篮球 `L2` 为 `matchStatus=1`、足球 `L2` 为 `matchStatus=0`，各记录名称、更新时间与匹配状态均严格归属各自运动分表，互不串扰。 | RSU-001、RSU-004、DC-001（DP-001）；对偶分支双向对称覆盖 |
| 6 | 匹配状态筛选与关系判定 | 【匹配状态全分区筛选（全部 / 未匹配 / 已匹配）】足球与篮球各准备未匹配（`r_sporttery_basic_data` 无 `source_type=4` 记录）和已匹配（有 1 条 `source_type=4` 记录）联赛，在专属前缀下分别查询：① 不传 `matchStatus` → 返回两运动全部 4 条且 `matchStatus` 准确为 `0` 或 `1`；② 传 `matchStatus=0` → 仅返回足球与篮球未匹配项（全部 `matchStatus=0`）；③ 传 `matchStatus=1` → 仅返回足球与篮球已匹配项（全部 `matchStatus=1`），各自 `meta.totalElements` 精确等于对应子集条数。 | RSU-002、RSU-004、FC-001、DC-001（DP-001） |
| 7 | 匹配状态筛选与关系判定 | 【同一来源关联多个标准赛事不扩增列表行（足球与篮球对称）】在 `r_sporttery_basic_data` 为 1 条足球联赛和 1 条篮球联赛各自写入 3 条不同 `manual_competition_id` 的 `source_type=4` 关系；分别在省略 `matchStatus` 与传 `matchStatus=1` 下查询 → 足球与篮球目标联赛各自仅返回 1 行且 `matchStatus=1`，不出现重复记录，`meta.totalElements` 不按关系条数翻倍。 | RSU-002、RSU-004、详细设计 §6.2、DC-001（DP-001）；双分支对称覆盖 |
| 8 | 匹配状态筛选与关系判定 | 【非竞彩 `source_type!=4` 关系隔离】准备无 `source_type=4` 关系的足球与篮球联赛各 1 条，并在 `r_sporttery_basic_data` 为其 `(sport_id, league_id)` 写入 `source_type=1`、`2`、`3` 的非竞彩干扰记录；在专属前缀下分别省略 `matchStatus`、传 `matchStatus=0` 与 `matchStatus=1` 查询 → 两条联赛均判定为 `matchStatus=0`，在 `matchStatus=0` 中返回、在 `matchStatus=1` 中被排除。 | 详细设计 §4/§5.1、DC-001（DP-001）；非目标枚举隔离 |
| 9 | 物理删除与残留关系隔离 | 【已物理删除来源存在残留关系时不出现在列表（足球与篮球对称）】选取在 `sporttery_football_league` 与 `sporttery_basketball_league` 中物理不存在的隔离 `league_id` 各 1 个，并在 `r_sporttery_basic_data` 中为其保留对应的 `source_type=4` 残留关系；分别在不传 `matchStatus`、`matchStatus=0`、`matchStatus=1` 及指定对应 `sportId` 下查询 → 两条已物理删除的来源 ID 均不出现在响应 `data` 中，亦不计入 `meta.totalElements`。 | RSU-004、Q-001、FC-001、DC-001（DP-003）；双分支对称覆盖 |
| 10 | 物理删除与残留关系隔离 | 【单条摘要查询物理不存在来源（有/无残留关系均返空集）】分别针对 ① 来源表物理不存在但 `r_sporttery_basic_data` 存在 `source_type=4` 残留关系的 `(sportId=1/2, sportteryLeagueId)`，以及 ② 来源表与关系表均不存在的正整数 `(sportId=1/2, sportteryLeagueId)` 调用单条摘要查询 → 均返回 HTTP `200`、`code=0`、`message="OK"`、`data=[]`、`meta={"totalPages": 0, "totalElements": 0}`，不报 `code=2`，不借残留关系补出摘要行，也不伪造 `matchStatus=0` 记录。 | RSU-007、Q-001、FC-001、DC-001（DP-003） |
| 11 | 单条来源摘要查询 | 【`sportId + sportteryLeagueId` 精准定位单条摘要（足球与篮球对称）】在同 ID 跨运动对照基线（足球与篮球共用同一 `BIGINT > 2147483647` 主键但名称/状态/更新时间不同）上，分别调用 `sportId=1&sportteryLeagueId=<id>` 与 `sportId=2&sportteryLeagueId=<id>` → 各自仅返回对应运动的唯一 1 条记录，`meta={"totalPages": 1, "totalElements": 1}`，完整准确返回 `sportId`、`sportName`、`sportteryLeagueId`、`leagueName`、`leagueFullName`、`matchStatus`、`updateTime` 共 7 个字段。 | RSU-007、OpenAPI、FC-001、DC-001；双分支对称覆盖 |
| 12 | 名称模糊筛选 | 【简称单侧命中、全称单侧命中与双侧命中去重（足球与篮球对称）】在足球与篮球表各准备 4 条联赛：A 仅 `league_name` 含关键词、B 仅 `league_full_name` 含关键词、C 两侧均含关键词、D 两侧均不含关键词；传入该关键词 `queryString` 查询 → 足球与篮球各自返回 A、B、C 共 3 条（合集 6 条），其中 C 仅出现 1 次不重复，D 被排除，`meta.totalElements` 与命中条数一致。 | RSU-003、RSU-004、DC-001（DP-002）；双分支对称覆盖 |
| 13 | 名称模糊筛选 | 【忽略英文大小写与单字符无最小宽度限制】准备含混合大小写英文（如简称 `"AbC杯"`、全称 `"Premier League"`）及含唯一单字符标识（宽度 1）的测试联赛；分别传 `queryString="abc"`、`"PREMIER"`、`"pReMiEr"` 及单英文字符 `queryString` → 均返回 `code=0` 且忽略英文大小写准确命中，单字符查询不触发“不少于 2 个字符宽度”拦截。 | RSU-003、OpenAPI、API-001 §3.2、DC-001 |
| 14 | 名称模糊筛选 | 【首尾空白裁剪、保留词内空格与空串/纯空白不过滤】准备名称含词内空格的目标测试联赛（如 `"Auto Premier Cup"`）与对照联赛：① 传首尾含 ASCII 空白的 `queryString="  Auto Premier  "` 与首尾含全角空格的 `queryString="\u3000Auto Premier\u3000"` → 去除首尾空白并保留词内空格，准确命中目标联赛；② 传 `queryString=""`、纯 ASCII 空格 `"   "` 及纯全角空格 `"\u3000\u3000"` → 视作不施加名称过滤，返回结果与省略 `queryString` 一致。 | RSU-003、OpenAPI、API-001 §3.1/§4.3、DC-001 |
| 15 | 名称模糊筛选 | 【SQL 通配符按字面字符包含匹配】准备名称含字面 `%`、`_`、`!` 的测试联赛与不含这些符号的常规联赛；分别传 `queryString="%"`、`queryString="_"`、`queryString="!"` → 每次仅命中名称中字面包含对应字符的联赛，常规联赛不被通配扩展命中；对不存在的符号组合返回 `data=[]`、`meta={"totalPages": 0, "totalElements": 0}`。 | RSU-003、OpenAPI、API-001 §4.3、DC-001 |
| 16 | 名称空值与空串真值表 | 【`leagueName`/`leagueFullName` 单侧 `null`、双侧 `null` 与空串 `""` 真值表】在足球与篮球表分别构造 4 组记录（置最新可控 `update_time` 便于首屏观察）：① `league_name=null` + 非空 `league_full_name`；② 非空 `league_name` + `league_full_name=null`；③ `league_name=null` 且 `league_full_name=null`；④ `league_name=""` + `league_full_name=null` → ① 省略 `queryString` 及按单条 `sportId+sportteryLeagueId` 查询时 4 组均正常返回且显式保留 JSON `null` 与 `""`（不互转、不丢键、不报 `code=31`）；② 传入匹配非空侧的 `queryString` 时仅命中对应行，双 `null` 与空串行安全排除不抛异常。 | OpenAPI、API-001 §4.3/§5.1、DC-001；可空与空串真值表 + 双分支对称 |
| 17 | 多条件组合筛选 | 【运动项目 × 匹配状态四象限合取】在专属前缀下准备足球未匹配、足球已匹配、篮球未匹配、篮球已匹配 4 类记录；分别传 `(sportId=1, matchStatus=0)`、`(1, 1)`、`(2, 0)`、`(2, 1)` 查询 → 每次均仅精确返回同时满足两项条件的对应象限记录，其余 3 象限全部排除，`meta` 与子集条数一致。 | RSU-001、RSU-002、RSU-004、DC-001 |
| 18 | 多条件组合筛选 | 【运动项目、匹配状态与名称两两及三条件 AND 组合】在可控基线中构造多条仅缺少任一条件的对照记录及唯一全满足记录；分别组合 `sportId + queryString`、`matchStatus + queryString` 及 `sportId + matchStatus + queryString` 三条件查询 → 每次均严格按逻辑 `AND` 返回同时命中全部传入条件的交集，任一维度不满足的对照记录均被排除。 | RSU-001～RSU-004、DC-001（DP-002） |
| 19 | 多条件组合筛选 | 【`sportId + sportteryLeagueId` 与 `matchStatus`/`queryString` 合取及失配】准备 1 条已知 `(sportId, sportteryLeagueId)` 的已匹配测试联赛：① 同时传 `matchStatus=1` 与命中名称的 `queryString` → 返回该唯一 1 条记录，`meta={"totalPages": 1, "totalElements": 1}`；② 仅将 `matchStatus` 改为 `0`（失配），或仅将 `queryString` 改为不匹配词 → 均返回 `code=0`、`message="OK"`、`data=[]`、`meta={"totalPages": 0, "totalElements": 0}`。 | RSU-001～RSU-004、RSU-007、OpenAPI、DC-001 |
| 20 | 空结果分支 | 【关键词无命中与多条件交集为空】在存在合法数据的前提下，分别传入不存在的关键词 `queryString="NO_SUCH_LEAGUE_999999"`，以及各单条件均有数据但交集为空的组合（如某专属前缀仅存在未匹配足球却传 `sportId=2` 或 `matchStatus=1`） → 均返回 HTTP `200`、`code=0`、`message="OK"`、`data=[]`（空数组非 `null`）、`meta={"totalPages": 0, "totalElements": 0}`。 | RSU-004、OpenAPI、API-001 §5.2、DC-001 |
| 21 | 全局排序与次级决胜 | 【跨运动合并 `updateTime DESC` 交叉反序全局排序（优先于 `league_id DESC`）】在同一专属前缀下构造 5 条更新时间严格交替且最旧记录含超大 `BIGINT` 主键的记录：`FB0(T0, BIGINT 最大 league_id)`、`FB1(T1)`、`BB1(T2)`、`FB2(T3)`、`BB2(T4)`（满足 `T4 > T3 > T2 > T1 > T0`，且后查询的篮球分支记录时间先于先查询的足球分支）；不传 `sportId` 查询 → 返回顺序严格为 `[BB2, FB2, BB1, FB1, FB0]`，验证双分表合并后严格按 `updateTime DESC` 主排序全局排序（优先于 `sportteryLeagueId DESC`）而非简单拼接。 | RSU-004、需求排序优化、DC-001（DP-002）；归并反序构造 |
| 22 | 全局排序与次级决胜 | 【`updateTime` 相同时 `sportteryLeagueId DESC` 优先于 `sportId ASC`】在同一专属前缀与完全相同 `update_time` 下准备篮球最大 `league_id`（如 `911030126`）、足球中间 `league_id`（如 `911030125`）与篮球最小 `league_id`（如 `911030123`）共 3 条记录；不传 `sportId` 查询 → 返回顺序严格为 `篮球(最大ID) -> 足球(中间ID) -> 篮球(最小ID)`，验证次级键 `sportteryLeagueId DESC` 优先于三级键 `sportId ASC`。 | RSU-004、需求排序优化、API-001 §4.3、DC-001（DP-002） |
| 23 | 全局排序与次级决胜 | 【同运动同 `updateTime` 按 `sportteryLeagueId DESC` 数值倒序稳定排序（足球与篮球对称）】在足球表与篮球表分别构造 3 条 `update_time` 完全相同的专属前缀联赛（覆盖大/小及 `> 2147483647` 的 `BIGINT` 主键且乱序插入）；分别按 `sportId=1` 与 `sportId=2` 查询 → 两运动各自严格按 `sportteryLeagueId` 数值倒序返回（超大 `BIGINT` 居首），不因字符串字典序或 32 位截断错排。 | RSU-004、需求排序优化、API-001 §4.3、DC-001（DP-002）；双分支对称覆盖 |
| 24 | 1-based 分页与元数据 | 【默认分页 `page=1, size=10` 截断与总页数计算】在专属前缀下准备 12 条（跨足球/篮球、更新时间错开）测试联赛，省略 `page` 与 `size` 查询 → 返回全局排序前 10 条（`len(data)=10`），`meta={"totalPages": 2, "totalElements": 12}`。 | RSU-004、OpenAPI、DC-001 |
| 25 | 1-based 分页与元数据 | 【多页连续遍历与非整除末页（先全局排序后切片）】在专属前缀下准备 5 条（跨足球/篮球且更新时间交替）测试联赛，固定 `size=2` 依次请求 `page=1`、`page=2`、`page=3` → 分别返回 2、2、1 条，每页均返回 `meta={"totalPages": 3, "totalElements": 5}`，三页结果顺序拼接与全局排序序列逐项一致、无重复无遗漏。 | RSU-004、OpenAPI、DC-001（DP-002） |
| 26 | 1-based 分页与元数据 | 【总条数恰好整除 `size` 的分页边界】在专属前缀下准备 4 条测试联赛，传 `size=2` 依次请求 `page=1` 与 `page=2` → 每页返回 2 条且 `meta={"totalPages": 2, "totalElements": 4}`，`totalPages` 不多算 1 页。 | OpenAPI、DC-001 |
| 27 | 1-based 分页与元数据 | 【`size` 合法上下边界 `size=1` 与 `size=100`】在专属前缀下准备多条（如 5 条）测试联赛：① 传 `page=1&size=1`、`page=2&size=1` → 每次返回 1 条且 `meta.totalPages == meta.totalElements`；② 传 `page=1&size=100` → 返回 `code=0`、`data` 为全部命中条数（不超过 100）且 `meta.totalPages == ceil(totalElements / 100)`。 | OpenAPI、API-001 §3.2、DC-001 |
| 28 | 1-based 分页与元数据 | 【越界页码与 `int32` 极大页码（保留真实 `meta` 且防偏移溢出）】在专属前缀下准备 5 条测试联赛（`size=2`、`totalPages=3`）：① 传 `page=4&size=2`（紧邻越界） → 返回 `code=0`、`message="OK"`、`data=[]`、`meta={"totalPages": 3, "totalElements": 5}`；② 传 `page=2147483647&size=100` → 不发生整型偏移溢出或 `code=31`，返回 `code=0`、`data=[]`、`meta={"totalPages": 1, "totalElements": 5}`；③ 对空结果集传 `page=2&size=10` → 返回 `code=0`、`data=[]`、`meta={"totalPages": 0, "totalElements": 0}`。 | OpenAPI、API-001 §4.3/§5.2、DC-001 |
| 29 | 响应字段契约与未知参数 | 【7 项字段结构、`BIGINT` 精度、`updateTime` 来源与忽略未知参数】准备含 `BIGINT > 2147483647` 主键且 `sporttery_*_league.update_time` 与关联 `r_sporttery_basic_data.update_time` 不同的已匹配足球/篮球测试联赛，请求附带未定义 query 参数（如 `unknownParam=123`） → 未知参数被忽略返回 `code=0`；每条元素精确包含 7 个字段（不含 `leagueColor`/`selectSortOrder`/`createTime`/`version` 等非契约字段），`sportteryLeagueId` 精确保真无截断，`matchStatus` 为整型 `0`/`1`（非中文文案），`updateTime` 按 `"yyyy-MM-dd HH:mm:ss"` 格式严格等于来源联赛表 `update_time`（不取关系表时间）。 | OpenAPI、API-001 §3.2/§5.1、DC-001 |
| 30 | 跨接口写后联动 | 【`API-005` 批量匹配写入后列表状态刷新且来源 `updateTime` 不变】准备 1 条未匹配足球（或篮球）测试联赛并记录原始 `update_time`；先查本接口确认 `matchStatus=0`，再调用 `POST /data-backend/relations/sporttery/competition`（`API-005`）一次性关联 2 个同运动标准赛事成功后，再次调用本接口（分别按 `sportId+sportteryLeagueId`、按 `matchStatus=1` 与 `matchStatus=0`） → 目标联赛在单条与 `matchStatus=1` 查询中仅返回 1 行且 `matchStatus=1`，在 `matchStatus=0` 中消失，且 `updateTime` 与写入前来源联赛 `update_time` 完全一致。 | RSU-002、RSU-004、API-001 §2.1/§4.3、API-005、DC-001 |
| 31 | 参数业务校验 | 【`sportId` 非法取值与公共枚举排除（含原型“羽毛球”）】分别传 `sportId=0`、`sportId=-1`、`sportId=3`（排球）、`sportId=8`（羽毛球，验证 PRD 正文优先于原型样例）、`sportId=17`（网球团体） → 每次均返回 HTTP `200`、`code=2`、`data=null`、`meta=null`、`message` 非空。 | RSU-001、PRD L5549、OpenAPI、API-001 §3.3/§7.1 |
| 32 | 参数业务校验 | 【传 `sportteryLeagueId` 时缺少 `sportId`】分别省略 `sportId` 或传空串 `sportId=`，同时传合法正整数 `sportteryLeagueId=100` → 均返回 HTTP `200`、`code=2`、`data=null`、`meta=null`、`message` 非空。 | OpenAPI、详细设计 §5.1、API-001 §3.2/§3.3 |
| 33 | 参数业务校验 | 【`sportteryLeagueId` 为 0 或负数（足球与篮球对称）】分别在 `sportId=1` 与 `sportId=2` 下传入 `sportteryLeagueId=0` 与 `sportteryLeagueId=-1` → 均返回 HTTP `200`、`code=2`、`data=null`、`meta=null`、`message` 非空。 | OpenAPI、API-001 §3.2/§3.3 |
| 34 | 参数业务校验 | 【非法 `sportId` 组合 `sportteryLeagueId`】传 `sportId=8&sportteryLeagueId=100` 与 `sportId=0&sportteryLeagueId=-1` → 均返回 HTTP `200`、`code=2`、`data=null`、`meta=null`、`message` 非空（不预设多非法参数报错优先级与文案）。 | OpenAPI、API-001 §3.2/§3.3 |
| 35 | 参数业务校验 | 【`matchStatus` 超出 `0/1` 枚举范围】分别传 `matchStatus=-1`、`matchStatus=2`、`matchStatus=99` → 每次均返回 HTTP `200`、`code=2`、`data=null`、`meta=null`、`message` 非空。 | RSU-002、OpenAPI、API-001 §3.2/§3.3 |
| 36 | 参数业务校验 | 【`page` 小于 1 拒绝】分别传 `page=0` 与 `page=-1` → 每次均返回 HTTP `200`、`code=2`、`data=null`、`meta=null`、`message` 非空（不静默回退至第 1 页）。 | OpenAPI、API-001 §3.2/§3.3 |
| 37 | 参数业务校验 | 【`size` 小于 1 或大于 100 拒绝】分别传 `size=0`、`size=-1`、`size=101` → 每次均返回 HTTP `200`、`code=2`、`data=null`、`meta=null`、`message` 非空。 | OpenAPI、API-001 §3.2/§3.3 |
| 38 | 框架参数类型校验 | 【整型 query 参数非数字、小数或数值溢出】分别向 `sportId`、`matchStatus`、`page`、`size` 传入非整数 `"abc"`、小数 `"1.5"` 或 `int32` 溢出值 `"2147483648"`，以及向 `sportteryLeagueId`（配合合法 `sportId=1`）传入 `"abc"` 或 `int64` 溢出值 `"99999999999999999999"` → 触发统一参数类型校验拦截，返回 HTTP `200`、`{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`（不含 `meta` 键）。 | 2026-12-21 全局 `MethodArgumentTypeMismatchException` 实测统一口径（旧 PRD L54 为 `400`） |
| 39 | 只读幂等与零副作用 | 【重复调用幂等且业务表、审计表与操作日志零写入】在受控基线上连续两次以相同参数调用 `GET /data-backend/sporttery/competition`，比对请求前后 `sporttery_football_league`、`sporttery_basketball_league`、`r_sporttery_basic_data`、`audit_r_sporttery_basic_data` 及 `toto_operation_record` → 两次响应 `data` 与 `meta` 完全一致，上述业务/审计表无任何修改，`toto_operation_record` 不新增操作日志。 | API-001 §6.2、DC-001 |
| 40 | 服务异常兜底 | 【可控后端查询异常返回 `code=31`】仅在具备安全故障注入能力的隔离环境中模拟后端查库/处理异常，发起合法 `GET /data-backend/sporttery/competition` → 返回 HTTP `200`、`code=31`、`data=null`、`meta=null`，`message` 包含 `"服务异常"`（严禁在共享环境停库或破坏表结构制造异常）。 | OpenAPI、Vegas2.0 错误码 L30、API-001 §3.3；适配说明见第四节 |
| 41 | 全局排序与次级决胜 | 【同 `updateTime` 且同 `sportteryLeagueId` 按 `sportId ASC` 三级决胜与跨页稳定切分】在同一专属前缀与完全相同 `update_time` 下准备足球与篮球共用相同 `BIGINT` 主键（如 `3911030103`）与相同常规主键（如 `911030124`）及交错主键共 6 条记录：① 不传 `sportId` 全量查询 → 严格按 `sportteryLeagueId` 数值倒序排列，同 `league_id` 时足球（`sportId=1`）严格排在篮球（`sportId=2`）之前；② 传 `size=4` 依次查询 `page=1` 与 `page=2`（切分边界恰好落在同 `league_id` 的足球与篮球之间） → 第 1 页末尾为足球、第 2 页首位为篮球，两页拼接与全局排序序列一致、无重复无遗漏。 | RSU-004、需求排序优化、DC-001（DP-002）；三级决胜与跨页边界覆盖 |

### 需求覆盖与职责边界

| 需求来源 | 覆盖去向 | 说明 |
| --- | --- | --- |
| `RSU-001`（赛事列表规则 1.1 运动项目：全部/足球/篮球，默认全部） | 接口测试：序号 1～5、17～19、31；下拉控件展示与默认选中“全部”：前端功能测试 | 原型“羽毛球”已按 PRD 正文在序号 31 反向验证排除。 |
| `RSU-002`（赛事列表规则 1.2 匹配状态：全部/未匹配/已匹配，默认全部） | 接口测试：序号 4～8、17～19、30、35；下拉控件、默认“全部”与 `0/1` 到“未匹配/已匹配”文案映射：前端功能测试 | 接口仅返回整型状态 `0`/`1`，中文映射归展示层。 |
| `RSU-003`（赛事列表规则 1.3 赛事名称：默认空，简称/全称模糊查询、忽略英文大小写） | 接口测试：序号 12～16、18～20；输入框默认值与占位提示：前端功能测试 | 与候选区 `RSU-009` 不同，本接口无最小字符宽度限制。 |
| `RSU-004`（赛事列表规则 2 结果集：符合条件且未删除、更新时间倒序、`league_id` 倒序、运动项目正序、支持分页） | 接口测试：序号 1～9、12～30、41；表格列渲染、分页控件与跳页交互：前端功能测试 | 含 `Q-001` 确认的来源物理删除与残留关系隔离及 2026-12-18 需求排序优化。 |
| `RSU-005`（赛事列表规则 3 点击“重置”恢复默认值且不刷新结果） | 纯前端交互：前端功能测试 | 点击【重置】不发起 HTTP 请求，不在 API 层可观察。 |
| `RSU-006`（赛事列表规则 4 点击【匹配】跳转竞彩赛事匹配页面） | 纯前端导航交互：前端功能测试 | 页面跳转与路由传参属于 UI 交互层。 |
| `RSU-007`（匹配页规则 1 当前赛事信息：运动项目、全称、简称、匹配状态） | 接口测试：序号 10～11、19、29～30、32～34；前端取值方式（列表行带入或重查本接口）与页面排版：前端功能测试 | 覆盖本接口以 `sportId+sportteryLeagueId` 定位单条来源摘要及物理缺失返空集契约。 |
| `RSU-017`（匹配页规则 13 点击【返回】回原查询结果列表，不修改匹配信息） | 纯前端状态保留交互：前端功能测试 | 返回列表后原查询条件与结果保持属于前端页面状态职责。 |
| `RSU-019`、`RSU-022`、`RSU-023`（系统权限 `#148 jcxxgl:jcssgl:query`、无权隐藏菜单/功能、越权提示“无访问权限”） | 未登录 `1002` 与 `#148` URL 权限拦截 `1005`：统一鉴权/权限专项测试（`MOD-15`）；菜单与入口显隐：前端功能测试 | 按网关鉴权与权限收敛规范，不在常规业务单接口重复展开。 |
| `RSU-020`（非复杂功能页面响应时间不超过 2s，`Q-009` `out-of-scope`） | 性能/非功能专项测试 | 不纳入单接口功能测试点表。 |
| `RSU-008`～`RSU-016`、`RSU-018`、`RSU-021`、`RSU-024`、`RSU-025`（匹配页双预览、候选查询、勾选/弹窗、批量写入、3s 防抖、操作日志、必填提示） | 分别归属 `API-002`～`API-005` 测试方案与前端功能测试 | 本方案仅在序号 30 核验 `API-005` 写后对本接口 `matchStatus` 与 `updateTime` 的跨接口可见性。 |

## 四、差异与工程适配

### 1. 来源差异、实现观察与未纳入正式断言的风险项

1. **原型图“羽毛球”与 PRD 正文冲突**：PRD L5549 与 OpenAPI 明确限定 `1`（足球）/`2`（篮球），原型图“羽毛球”仅作示意；正式表序号 31 已按 PRD 断言传 `sportId=8` 等公共 `LeagueSport` 枚举值返回 `code=2`。
2. **OpenAPI 日期与可空标注差异**：OpenAPI 3.1 对 `updateTime` 标注 `format: date-time` 且未声明 `required`/`null`；按项目既定 Jackson 全局配置与全平台已测通用约定，本方案按 `"yyyy-MM-dd HH:mm:ss"` 与显式 `null` 序列化断言（见公共前提 3 与序号 16、29）。
3. **BFF `TrimRequestWrapper` 与 `String.strip()` 底层边界观察（未提升为需求断言）**：
   - Java `String.strip()` 不去除不间断空格 `\u00A0`，传入 `queryString` 含 `\u00A0` 时会按字面字符参与包含匹配；
   - 经 BFF 重复传同名 query 参数（如 `?queryString=%20A%20&queryString=%20B%20` 或 `?sportId=1&sportId=2`）时，`TrimRequestWrapper` 仅对首元素 `values[0]` 执行 ASCII `trim()`，下游 Spring MVC 对字符串按逗号拼接、对整型报 `400`；
   - GET 请求若显式携带精确 `Content-Type: application/json` 将跳过 BFF query trim（`queryString` 仍经后端 `String.strip()` 处理，但带首尾空格的数值参数行为依赖下游绑定）。上述细节仅作静态实现观察，不写入正式断言，留待联调或专项核验。
4. **孤立脏关系与异常库值观察**：
   - `listCompetitions` 仅按 `r_sporttery_basic_data` 存在性判定 `matchStatus`，不校验目标 `m_competition` 行是否存在；若人工脏库残留指向缺失标准赛事的关系，本接口返回 `matchStatus=1` 而 `API-002` 不展示该标准赛事（`Q-002` 已核对收敛为实现观察）。
   - `sporttery_*_league.update_time` DDL 为 `NOT NULL`；源码 `Comparator.nullsLast` 将异常 `null` `updateTime` 排序置后，仅作脏数据防御观察，不在正式表中构造违背 `NOT NULL` 约束的样本。
   - `listCompetitions` 对两张来源联赛表执行 `findAll()` 后内存过滤排序分页，属非功能架构观察，不改变功能预期。
5. **错误文案边界与权限文档笔误**：
   - PRD 与 OpenAPI 未对 `API-001` 的 `code=2` 业务错误锁定具体中文文案（源码现行文案见 `interface-analysis.md` §3.3），序号 31～37 仅断言 `code=2`/`data=null`/`meta=null`/非空 `message`，不将源码文案升级为契约。
   - 追溯矩阵 L166 将权限误写为 `jcxxgl:jcssgl:get`，权威权限为 `#148 jcxxgl:jcssgl:query`（13 轮 DB 设计 L1145 与 `MOD-15` 实库核验）；测试环境须确认测试账号角色已绑定 `#148` 且重登生效（`Q-008`）。2026-10-26 DDL 快照缺 `select_sort_order` 漂移已于 2026-12-02 实库核验消除（`Q-007`）。

### 2. 自动化适配说明（区分 API 可观察性与框架实现状态）

- **序号 1～29、31～37、39、41（常规查询、筛选、排序、分页、校验与只读验证）**：API 可观察；现有测试框架（`DataBff` 经 `common/api.py` L165～L166 `httpx` `params=` GET 请求、`DB_CONN` 与 `data/init` 四段式 fixture）已支持。自动化设计阶段需注意三点：① 无 `queryString`/空词查询（序号 1～4、6、14、16）因共享环境存在存量来源联赛，须基于独立 DB 查询组装动态预期，且 `sportName` 优先通过 `LEFT JOIN toto_dict`（`dict_key='league_sport_id'`，限定 `1/2`）获取避免 Python 硬编码；② `common/api.py` L163 存在 `if request_param:` 分支且 Excel 参数表全空行需在最右侧加空表头编号列规避截断，空串参数（序号 4、14、32）需在自动化设计确保保留空串而非弹出键；③ `toto_dict` 映射与来源联赛独占主键段规划在自动化设计阶段定稿。
- **序号 30（`API-005` 批量匹配写后状态联动）**：API 可观察；现有框架支持在 generator `yield` 前通过 `DataBff.request` 调用 `POST /data-backend/relations/sporttery/competition` 并在 `finally` 按自建 `relation_id` 精确清理 `r_sporttery_basic_data`；要求执行账号同时具备 `#148` 与 `#149` 权限，且不对共享主数据执行修改。
- **序号 38（统一参数类型校验 `code=2`）**：API 可观察；2026-12-21 测试环境已将 `@RequestParam` `MethodArgumentTypeMismatchException` 统一封装为 HTTP `200`、`{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`（不含 `meta` 键），已在 Excel 中静态固化完整预期 JSON。
- **序号 40（可控服务异常 `code=31`）**：API 可观察；现有共享测试环境与框架尚无不影响共享库的安全故障注入 helper（严禁停库或破坏共享表结构）；保留测试点，由自动化设计阶段评估是否在独立隔离环境实现或登记执行阻塞，不得删点或转功能测试。

### 3. 未决项与环境前置

- 接口专属待确认问题：无（见 [clarification-questions.md](./clarification-questions.md)）。
- 模块级问题影响：`Q-001`、`Q-002`、`Q-007`、`Q-008` 已闭合；`Q-004`、`Q-009` 已收敛为 `out-of-scope`；仅余 `Q-003`（候选区勾选计数）与 `Q-010`（匹配区简称空值/短词首进页行为）均属匹配页候选区，不涉及亦不阻塞 `API-001`。
- 留待后续自动化执行准备的静态假设：目标环境 HTTP 实测响应、BFF 空白 query 转发实测、测试账号 `#148`/`#149` 角色授权与重登生效，以及序号 40 隔离故障注入可行性。

**交付状态**：`ready`（模式：单接口测试方案；范围：`API-001` `GET /data-backend/sporttery/competition` 全量业务与契约测试点共 41 条；无阻塞问题；已同步 2026-12-18 需求排序优化，请审阅确认）。
