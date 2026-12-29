# 标准化赛事候选查询接口测试方案

> 接口：`GET /data-backend/relations/sporttery/competition/candidates`（BFF 代理路由 `mirrorRestGet_52`）  
> 内部 operation：`GET /relations/sporttery/competition/candidates`，`listCandidates`  
> API-ID：`API-002`（第 13 轮冲刺 `PBL-632 竞彩赛事管理`）  
> 方案状态：`ready`（待用户审阅确认）  
> 执行状态：尚未执行

## 一、测试类型

单接口只读查询与契约测试。围绕竞彩赛事匹配页右侧候选列表检索，覆盖运动项目分表路由（足球 `1` / 篮球 `2` 对称覆盖）、来源联赛存在性与跨运动隔离、关键词必填/首尾空白裁剪/2 字符宽度门禁、三字段模糊检索（`short_name_zh` / `name_zh` / `name_en` 忽略英文大小写、SQL 通配符字面转义、内部空格保留）、当前已有关系与名称命中的去重并集（含单来源隔离、孤立关系静默忽略、非竞彩关系隔离）、标准化赛事字段严格投影、`matchStatus DESC + shortNameZh ASC` 排序与不分页、写后刷新联动、只读无副作用及参数类型绑定/服务异常边界；网关级未登录拦截（`code=1002`）与菜单角色权限 `#148`（`jcxxgl:jcssgl:query` → `code=1005`）收敛至统一鉴权/权限专项测试与前端功能测试，不作为本单接口业务测试点展开；不生成独立 SQL、Excel、测试代码或自动化实施方案。

## 二、依据与范围

- [API-002 接口分析](./interface-analysis.md)与[接口问题清单](./clarification-questions.md)：分析状态 `ready`、测试方案就绪为“是”，当前无接口专属待确认问题；已锁定路径权威性、参数与宽度校验规则、三类集合并集与去重口径、单来源 `matchStatus` 隔离、投影与排序规则，以及空关键词文案已知实现偏差（§7.1.1）。
- [MOD-11-03-02-匹配赛事 需求包](../../MOD-11-03-02-匹配赛事/00-module-requirement-pack.md)、[父模块需求包](../../preanalysis/00-module-requirement-pack.md)、[原文需求单元映射](../../preanalysis/02-sentence-test-point-map.md)（`RSU-009`、`RSU-010`、`RSU-011`、`RSU-016`、`RSU-024`、`RSU-025`）、[第 13 轮 PRD 适用共享条款](../../preanalysis/evidence/第13轮PRD-适用共享条款.md)、[第 13 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L53 通用必填提示、L4802 传统赛事删除已划除、L5580～L5590 匹配区查询与结果、L5970 操作日志、L6285～L6287 系统权限）及 [第 13 轮 PBL](../../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv)（`PBL-632`/`PBL-639`）：确定匹配区名称输入范围、必填与 2 字符宽度要求、候选并集、不分页排序、标准化字段来源、通用必填文案、权限与操作日志边界。
- [模块 Context Pack](../../preanalysis/01-context-pack.md)与[模块问题清单](../../preanalysis/03-clarification-questions.md)（`Q-001`/`Q-002`/`Q-008` `answered`，`Q-004`/`Q-009` `out-of-scope`，`Q-003` `pending`，`Q-010` `deferred`）：确认来源物理删除拒绝策略（`Q-001`）、`m_competition` 无软删/失效列且脏数据缺二次过滤仅为实现观察（`Q-002`）、权限与操作日志边界（`Q-008`）；`Q-003`（候选区勾选计数）与 `Q-010`（前端空值拦截与短默认简称首进页表现）仅涉及前端 UI 交互，不阻塞本接口方案。
- 复用模块级 [FC-001 候选联动和页面状态](../../preanalysis/context-cards/FC-001-候选联动和页面状态.md) 与 [DC-002 候选并集与标准赛事投影](../../preanalysis/data-closures/DC-002-候选并集与标准赛事投影.md)（`test-point-ready`）：明确 `sporttery_football_league` / `sporttery_basketball_league`、`r_sporttery_basic_data`、`m_competition` 三表角色、连接谓词、隔离边界与数据准备/清理原则。
- [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`#/paths/~1relations~1sporttery~1competition~1candidates/get`、`CommonResultListSportteryCompetitionCandidateItem`、`SportteryCompetitionCandidateItem`）、[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`#/paths/~1data-backend~1relations~1sporttery~1competition~1candidates/get`）、[竞彩管理详细设计文档](../../../../../global/source-materials/api-docs/竞彩管理详细设计文档.md)（§6.1～§6.2）、[Vegas2.0 接口错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)、[第 13 轮数据库设计与权限变更](../../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md)及 [DDL 快照 2026-10-26](../../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql)：用于补齐 PRD 未写明之路径、字段 schema、宽度不足提示文案、错误码、字符集 `utf8mb4_bin` 及列可空约束。
- 历史对照与既有参考：[既有赛事匹配与按钮防抖参考](../../preanalysis/evidence/既有赛事匹配与按钮防抖参考.md)、[项目全局上下文](../../../../../global/project-context.md)（§3.2、§3.3）：区分传统贝泰候选取词与占坑逻辑，承接既有已测接口 `{字段名称}不能为空` 通用必填设计。
- 测试工程能力参考（仅用于评估可观察性与框架适配，不作为业务预期来源）：[测试代码知识图谱](../../../../../../test-league-platform/docs/测试工程/测试代码知识图谱.md)、[测试脚本开发规范](../../../../../../test-league-platform/docs/测试工程/测试脚本开发规范.md)、[代码编写规则](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)、[common/api.py](../../../../../../test-league-platform/common/api.py)、[test_beitai_competition_get.py](../../../../../../test-league-platform/testsuites/data-bff/competition/test_beitai_competition_get.py)、[test_get_sporttery_match_monitor.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_monitor.py)及 [test_get_alert_list.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/test_get_alert_list.py)。

### 公共前提与判定

1. **入口与认证**：除另有说明外，均使用已登录且具备 `#148`（`jcxxgl:jcssgl:query`）权限的默认测试账号，经管理端 BFF 发送 `GET /data-backend/relations/sporttery/competition/candidates`（不附加 `Content-Type: application/json`）。
2. **数据隔离**：所有测试场景均使用独立准备且可唯一圈定的足球/篮球来源联赛（`sporttery_football_league` / `sporttery_basketball_league`）、标准化赛事（`m_competition`）及关系（`r_sporttery_basic_data`），通过专属名称前缀或独占 ID 隔离，不依赖测试环境存量数据。
3. **成功共同预期**：HTTP `200`、`code=0`、`message="OK"`、`data` 为 `SportteryCompetitionCandidateItem` 数组（无结果时为 `[]`，非 `null`），顶层仅含 `code`、`message`、`data`（无分页 `meta` 字段）；每项恰含 6 个字段（`competitionId`、`sportId`、`shortNameZh`、`nameZh`、`nameEn`、`matchStatus`）。
4. **错误与权威优先级共同预期**：严格遵循 `当前需求与用户确认 > 经验证的既有旧通用设计 > OpenAPI 补齐契约 > 新开发源码`。
   - 空/纯空白 `queryString` 严格按 PRD L53/L5582 与既有已测老接口通用设计断言 HTTP `200`、`code=2`、**`message="赛事名称不能为空"`**、`data=null`（不迁就现行实码及 Javadoc OpenAPI 误返的偏差文案）；
   - 宽度 `< 2` 按 PRD L5582 规则与 OpenAPI 契约补齐断言 HTTP `200`、`code=2`、`message="输入框不可少于 2 个字符宽度"`、`data=null`；
   - 其余业务参数校验失败（`sportId`、`sportteryLeagueId`、来源不存在）强断言 HTTP `200`、`code=2`、`data=null`、`message` 非空，不将 PRD 与 OpenAPI 均未约定的源码错误文案升格为强契约（源码参考文案见第四节）；
   - 参数类型绑定错误经 2026-12-21 测试环境全局 `MethodArgumentTypeMismatchException` 统一处理后，预期 HTTP `200`、`{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`（与旧 PRD L54 表格及未同步本地源码返回的裸 `400` 不同）。
   - 单条失败测试点仅构造单一错误条件，不依赖未定义的校验优先级。
5. **独立数据核对**：依赖数据库状态的测试点均在 `备注` 标注 `DC-002`，自动化阶段通过独立查询核对并集、状态、投影与排序，不复制被测实现 SQL 作为唯一判据。

## 三、测试内容

### 预期目标

验证 `GET /data-backend/relations/sporttery/competition/candidates` 对足球/篮球双分表路由与跨运动隔离、来源联赛存在性与大整数 ID 支持、关键词必填/首尾空白裁剪/2 字符宽度门禁（含暴露空关键词文案已知实现偏差）、三字段模糊检索（忽略大小写、通配符字面转义、内部空格保留、不过滤无关标志）、当前已有关系与名称命中去重并集（含单来源隔离、非竞彩隔离、孤立关系忽略）、标准化字段严格投影、`matchStatus DESC + shortNameZh ASC` 排序与不分页、写后刷新联动、只读无副作用以及框架绑定/服务异常边界。

| 序号 | 测试项 | 测试点 | 备注 |
| --- | --- | --- | --- |
| 1 | 候选并集与去重（足球） | 【足球三类成员并集与去重】`sportId=1` 来源联赛 `F1` 下准备 3 条足球标准赛事（仅已有关系且不命中词 `C_rel`、已有关系且命中词 `C_both`、仅命中词 `C_name`）；请求 `GET /data-backend/relations/sporttery/competition/candidates` 传 `sportId=1`、`sportteryLeagueId=F1` 与合法 `queryString` → 返回 3 条：`C_rel`（`matchStatus=1`）、`C_both`（按 `competitionId` 去重仅出现 1 次，`matchStatus=1`）、`C_name`（`matchStatus=0`），均 `sportId=1`，无分页 `meta`。 | RSU-010、FC-001、DC-002 |
| 2 | 候选并集与去重（篮球对称） | 【篮球三类成员并集与去重】对称在 `sporttery_basketball_league` 准备来源联赛 `B1` 及 3 条篮球标准赛事（仅已有关系且不命中词 `B_rel`、已有关系且命中词 `B_both`、仅命中词 `B_name`）；传 `sportId=2`、`sportteryLeagueId=B1` 与合法 `queryString` → 返回 3 条：`B_rel`（`matchStatus=1`）、`B_both`（去重仅出现 1 次，`matchStatus=1`）、`B_name`（`matchStatus=0`），均 `sportId=2`。 | RSU-010、FC-001、DC-002；双运动分表对称覆盖 |
| 3 | 候选并集与去重 | 【无已有关系仅名称命中】来源联赛在 `r_sporttery_basic_data` 中无任何当前关联，同运动 `m_competition` 存在 2 条命中合法关键词的标准赛事；分别对足球（`sportId=1`）和篮球（`sportId=2`）调用候选查询 → 各自仅返回命中的 2 条标准赛事，全部 `matchStatus=0`。 | RSU-010、DC-002 |
| 4 | 候选并集与去重 | 【仅有已有关系且关键词零命中】来源联赛已有 2 条 `source_type=4` 关联，传入合法（宽度 `>= 2`）但与任何同运动标准赛事名称均不匹配的 `queryString` → HTTP `200`、`code=0`，仍完整返回该 2 条已有标准赛事且 `matchStatus=1`，不返回空数组 `[]`。 | RSU-010、详细设计 §6.2、FC-001、DC-002；防移植旧贝泰先筛词再取已匹配缺陷 |
| 5 | 候选并集与去重 | 【无已有关系且名称无命中返回空数组】合法存在的足球/篮球来源联赛均无已有关系，传入合法（宽度 `>= 2`）且无同运动名称命中的 `queryString` → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=[]`（空数组，非 `null` 且不报 `code=2`）。 | OpenAPI、DC-002、API-002 §5.2 |
| 6 | 候选并集与去重 | 【int64 范围大来源联赛 ID 正常查询】在足球或篮球来源联赛表准备 `league_id > 2147483647`（超出 `int32` 上限但在 `BIGINT`/`int64` 范围内）的联赛及其关联关系；传入该 `sportteryLeagueId` 与合法关键词查询 → 返回 HTTP `200`、`code=0`，准确命中该来源联赛的已有关系与名称候选，不发生整型截断或绑定错误。 | OpenAPI、DC-002 |
| 7 | 跨运动与来源隔离 | 【名称检索严格隔离跨运动标准赛事】在 `m_competition` 中准备足球（`sport_id=1`）、篮球（`sport_id=2`）及其他公共运动（如网球 `sport_id=6`）各 1 条含相同测试关键词的赛事；分别以 `sportId=1` 与 `sportId=2` 的有效来源联赛查询该关键词 → `sportId=1` 仅返回足球行、`sportId=2` 仅返回篮球行，均不混入异运动与网球赛事。 | RSU-010、DC-002；双运动对称隔离 |
| 8 | 跨运动与来源隔离 | 【跨运动同数值 league_id 来源表与关系隔离】在 `sporttery_football_league` 与 `sporttery_basketball_league` 中准备相同数值 ID `L_same`，分别在 `r_sporttery_basic_data` 中配置 `sport_id=1` 关联足球标准赛事 `C_fb`、`sport_id=2` 关联篮球标准赛事 `C_bb`；分别以 `sportId=1` 和 `sportId=2` 传 `sportteryLeagueId=L_same` 查询 → 足球请求仅 `C_fb` 返回 `matchStatus=1` 且不含 `C_bb`，篮球请求仅 `C_bb` 返回 `matchStatus=1` 且不含 `C_fb`。 | DC-002、API-002 §4.3 |
| 9 | 跨运动与来源隔离 | 【跨运动错用来源联赛 ID 拒绝（双运动对称）】准备仅存在于 `sporttery_football_league` 的 `L_fb_only` 与仅存在于 `sporttery_basketball_league` 的 `L_bb_only`；分别请求 `sportId=2&sportteryLeagueId=L_fb_only` 与 `sportId=1&sportteryLeagueId=L_bb_only`（配合法关键词） → 两次均返回 HTTP `200`、`code=2`、`data=null`、`message` 非空，不跨运动分表查找来源联赛。 | Q-001、详细设计 §5.1、DC-002 |
| 10 | 跨运动与来源隔离 | 【他来源已匹配标准赛事在本来源仍为可匹配（不占用、不泄漏）】同运动存在来源联赛 `L1`、`L2`，`L2` 已在 `r_sporttery_basic_data` 关联标准赛事 `C1`（命中关键词）与 `C2`（不命中关键词），`L1` 均未关联；以 `L1` 查询该关键词 → 返回 `C1` 且 `matchStatus=0`（不被 `L2` 占用或标为 `1`），且不回补 `L2` 独有未命中词的 `C2`。 | RSU-010、详细设计 §6.2、FC-001、DC-002；区别于 PBL-633 球队占用规则 |
| 11 | 跨运动与来源隔离 | 【非竞彩 source_type 及传统 r_basic_data 关系隔离】同一 `sport_id` 与 `sporttery_league_id` 在 `r_sporttery_basic_data` 中存在 `source_type=1`（或 `3`）的非竞彩关系记录指向 `C_other_src`，且传统 `r_basic_data` 存在指向同标准赛事的关联；以该竞彩来源调用候选查询（分别测命中词与不命中词） → 非 `source_type=4` 及 `r_basic_data` 均不计入当前已匹配关系（命中词时 `matchStatus=0`，不命中词时不回补）。 | DC-002、API-002 §4.3 |
| 12 | 跨运动与来源隔离 | 【已有关系指向缺失标准赛事静默忽略】来源联赛在 `r_sporttery_basic_data`（`source_type=4`）有 1 条指向现存同运动 `m_competition`（`C_ok`）的关系与 1 条指向 `m_competition` 中不存在 ID 的孤立关系；传入合法不命中词的 `queryString` → 返回 HTTP `200`、`code=0`，仅包含 `C_ok`（`matchStatus=1`），缺失目标静默排除且不报异常或产生 `null` 元素；若仅存孤立关系且无名称命中则返回 `data=[]`。 | Q-002、FC-001、DC-002 |
| 13 | 名称模糊检索 | 【按标准化中文简称（short_name_zh）模糊匹配】同运动 `m_competition` 准备 3 条赛事（仅 `C1.short_name_zh` 包含目标片段，支持前缀/中间/后缀子串；`C1` 的 `name_zh`/`name_en` 与其余 2 条均不含该片段）；分别以前缀、中间、后缀合法关键词（宽度 `>= 2`）查询 → 每次均仅命中并返回 `C1`。 | RSU-009、RSU-010、DC-002 |
| 14 | 名称模糊检索 | 【按标准化中文全称（name_zh）模糊匹配】同运动 `m_competition` 准备仅 `C2.name_zh` 包含目标子串（`short_name_zh` 与 `name_en` 均不含该子串）的标准赛事及干扰赛事；传入该合法子串查询 → 命中并返回 `C2`，不返回干扰赛事。 | RSU-009、RSU-010、DC-002 |
| 15 | 名称模糊检索 | 【按标准化英文名称（name_en）及中文名内字母忽略大小写匹配】同运动 `m_competition`（`utf8mb4_bin`）准备仅 `name_en` 含混合大小写英文（如 `"Premier Cup"`）的 `C3` 与 `short_name_zh` 含混合大小写字母（如 `"NBA季前"`）的 `C4`；分别传入全小写（`"premier"`、`"nba"`）、全大写（`"PREMIER"`、`"NBA"`）、混合大小写（`"PrEmIeR"`、`"NbA"`）查询 → 均忽略英文大小写准确命中对应赛事。 | RSU-009、DC-002；验证 utf8mb4_bin 下的大小写不敏感 |
| 16 | 名称模糊检索 | 【三名称字段 OR 合并与同记录多字段命中去重】同运动 `m_competition` 准备 4 条赛事：`S1` 仅 `short_name_zh` 命中、`S2` 仅 `name_zh` 命中、`S3` 仅 `name_en` 命中、`S4` 三字段均命中同一合法关键词；传入该关键词查询 → 4 条全部返回，且 `S4` 仅出现 1 次不重复。 | RSU-009、RSU-010、DC-002 |
| 17 | 名称模糊检索 | 【SQL 通配符 %、_、! 按字面匹配不扩散】同运动 `m_competition` 准备名称字面包含 `"K%1"`、`"K_1"`、`"K!1"` 的 3 条赛事以及不含特殊字符的干扰赛事 `"KX1"`、`"KY1"`；分别传 `queryString="K%"`、`"K_"`、`"K!"` 与 `"%%"`、`"__"` 查询 → 每次均仅返回字面包含该子串的对应记录，绝不将 `%`/`_` 作为通配符匹配 `"KX1"`/`"KY1"` 或拉出全表。 | RSU-009、DC-002、API-002 §4.2 |
| 18 | 名称模糊检索 | 【关键词内部空格按字面保留（不拆词展开）】同运动 `m_competition` 准备 `name_en="Super League"`（单空格）、`"SuperLeague"`（无空格）与 `"Super  League"`（双空格）3 条赛事；传 `queryString="Super League"` 查询 → 仅命中 `"Super League"`，不按内部空白切词匹配无空格或双空格记录。 | RSU-009、FC-001、既有参考；区分旧贝泰按空白切词 |
| 19 | 名称模糊检索 | 【不过滤北单竞猜/采集/供应商匹配等附加标志】同运动 `m_competition` 准备均命中测试关键词但分别设置 `bd_betting_flag=0`、`collect_match_flag=0`、`nami_id_match_status=0/1`、`beitai_id_match_status=0/1`、`type=NULL/0/1/2/3` 的标准赛事；传入该关键词查询 → 全部符合条件的现存同运动记录均返回，不因附加标志位被误筛。 | RSU-010、Q-002、DC-002、API-002 §4.3 |
| 20 | 响应字段投影 | 【候选字段严格投影自 m_competition（不取来源联赛或竞彩/足彩简称）】准备来源联赛 `league_name`/`league_full_name` 与其已匹配标准赛事 `m_competition` 的 `short_name_zh`/`name_zh`/`name_en`、`jc_short_name`、`ctzc_short_name` 均各不相同的数据；调用候选查询 → 返回项恰含 `competitionId`、`sportId`、`shortNameZh`、`nameZh`、`nameEn`、`matchStatus` 6 个字段，前三名称严格等于 `m_competition.short_name_zh`/`name_zh`/`name_en`，不借用来源联赛名称或 `jc_short_name`/`ctzc_short_name`。 | RSU-010、OpenAPI、DC-002 |
| 21 | 响应字段投影 | 【可空字段 nameEn 为 NULL 与空串 "" 的区分与容错】同运动 `m_competition` 准备 2 条通过 `short_name_zh`/`name_zh` 命中关键词的标准赛事：`N1` 的 `name_en IS NULL`，`N2` 的 `name_en=""`；调用候选查询 → 返回 HTTP `200`、`code=0`（不因 `name_en IS NULL` 异常），`N1.nameEn` 显式为 `null`，`N2.nameEn` 为 `""`，不相互转换。 | OpenAPI、DC-002、API-002 §5.1 |
| 22 | 排序与不分页 | 【已匹配状态置顶优先于简称升序（交叉反序构造）】同运动准备 4 条候选：已匹配项 `M1`（`short_name_zh="Z_已匹配1"`，不命中关键词）与 `M2`（`short_name_zh="M_已匹配2"`，命中关键词），未匹配项 `U1`（`short_name_zh="A_未匹配1"`，命中关键词）与 `U2`（`short_name_zh="B_未匹配2"`，命中关键词）；查询该关键词 → 返回顺序严格为 `[M2, M1, U1, U2]`（验证 `matchStatus=1` 全部排在 `matchStatus=0` 之前，且不受未匹配项简称字典序更小干扰）。 | RSU-010、OpenAPI、DC-002；交叉反序构造 |
| 23 | 排序与不分页 | 【跨分支合并后同状态分组内按简称全局升序】同运动准备已匹配组内 3 条：仅已有关系 `R1`（`short_name_zh="A_已有1"`）与 `R3`（`short_name_zh="C_已有3"`，均不命中词）以及同时命中词与关系的 `R2`（`short_name_zh="B_已有2"`），另准备未匹配组内 3 条乱序写入的标准赛事（`short_name_zh` 依次为 `"C_可配3"`、`"A_可配1"`、`"B_可配2"`）；查询该关键词 → 已匹配组严格按 `["A_已有1", "B_已有2", "C_已有3"]` 排序，紧接未匹配组严格按 `["A_可配1", "B_可配2", "C_可配3"]` 排序，验证合并后全局重排而非简单拼接。 | RSU-010、OpenAPI、DC-002；归并交叉排序，避开未约定的汉字拼音/UTF-16 序争议 |
| 24 | 排序与不分页 | 【大结果集不分页全量返回】在同运动 `m_competition` 准备超过常规单页上限（如 `105` 条）命中同一专属关键词的标准赛事；调用候选查询 → 返回 HTTP `200`、`code=0`，全部 `105` 条候选完整返回不截断，且响应顶层无 `meta` 分页对象。 | RSU-010、OpenAPI、DC-002 |
| 25 | 关键词必填校验 | 【缺少 queryString 参数拦截】传入有效 `sportId` 与已存在的 `sportteryLeagueId`，请求中省略 `queryString` 参数 → 预期返回 HTTP `200`、`code=2`、**`message="赛事名称不能为空"`**、`data=null`。 | RSU-009、RSU-025、PRD L53/L5582、既有通用设计；对应接口分析 §7.1.1 已知实现偏差，预期运行可暴露该缺陷 |
| 26 | 关键词必填校验 | 【queryString 为空字符串 "" 拦截】传入有效 `sportId` 与已存在的 `sportteryLeagueId`，传 `queryString=""` → 预期返回 HTTP `200`、`code=2`、**`message="赛事名称不能为空"`**、`data=null`。 | RSU-009、RSU-025、PRD L53/L5582、既有通用设计；对应接口分析 §7.1.1 已知实现偏差，预期运行可暴露该缺陷 |
| 27 | 关键词必填校验 | 【queryString 为纯 ASCII 空白或纯全角空格 \u3000 拦截】传入有效 `sportId` 与已存在的 `sportteryLeagueId`，分别传 `queryString="   "`（多个半角空格）、`"\t\n "`（制表符与换行）及 `"\u3000\u3000"`（两个全角空格） → 经去首尾空白后为空，每次均预期返回 HTTP `200`、`code=2`、**`message="赛事名称不能为空"`**、`data=null`。 | RSU-009、RSU-025、PRD L53/L5582、既有通用设计；对应接口分析 §7.1.1 已知实现偏差，预期运行可暴露该缺陷 |
| 28 | 关键词宽度校验 | 【去空白后宽度为 1（单半角字母/数字/符号）拦截】传入有效 `sportId` 与已存在的 `sportteryLeagueId`，分别传 `queryString="a"`、`"1"`、`"%"`（单个半角字符，宽度均为 `1`） → 每次均返回 HTTP `200`、`code=2`、`message="输入框不可少于 2 个字符宽度"`、`data=null`。 | RSU-009、PRD L5582、OpenAPI 契约补齐 |
| 29 | 关键词宽度校验 | 【首尾含 ASCII 空格或全角空格裁剪后仅剩 1 字符宽度拦截】传入有效 `sportId` 与已存在的 `sportteryLeagueId`，分别传 `queryString="  a  "` 与 `queryString="\u3000a\u3000"`（原始长度 `>= 2` 但去首尾空白后宽度仅 `1`） → 每次均返回 HTTP `200`、`code=2`、`message="输入框不可少于 2 个字符宽度"`、`data=null`（验证先裁剪首尾空白再计宽）。 | RSU-009、OpenAPI 契约补齐 |
| 30 | 关键词宽度校验 | 【宽度恰好为 2（1 汉字 / 1 全角字符 / 2 半角字符）允许通过】同运动 `m_competition` 准备分别包含单汉字 `"英"`、单全角字符 `"Ａ"`（`\uFF21`）、双半角字母 `"ab"`、双半角数字 `"12"` 的标准赛事；分别以 `queryString="英"`、`"Ａ"`、`"ab"`、`"12"` 查询 → 均通过宽度门禁，返回 HTTP `200`、`code=0`、`message="OK"` 并包含对应命中赛事。 | RSU-009、OpenAPI 契约补齐、DC-002 |
| 31 | 关键词宽度校验 | 【首尾含 ASCII 空格或全角空格的合法词裁剪后正常匹配】同运动 `m_competition` 准备名称含 `"英超"` 与 `"NBA"`（名称本身无首尾空格）的标准赛事；分别传 `queryString="  英超  "`（首尾 ASCII 空格）与 `queryString="\u3000NBA\u3000"`（首尾全角空格） → 裁剪首尾空白后命中并返回对应标准赛事，HTTP `200`、`code=0`。 | RSU-009、OpenAPI、data-bff OpenAPI、DC-002 |
| 32 | 运动与来源参数校验 | 【sportId 缺失或空串拦截】传入有效 `sportteryLeagueId` 与合法 `queryString`，分别省略 `sportId` 与传 `sportId=""` → 均返回 HTTP `200`、`code=2`、`data=null`、`message` 非空（不触发 Spring 400）。 | OpenAPI、API-002 §3.2/§3.3；未约定精确文案见第四节 |
| 33 | 运动与来源参数校验 | 【sportId 不支持取值（含 0、负数及公共枚举其他运动）拦截】传入有效 `sportteryLeagueId` 与合法 `queryString`，分别传 `sportId=0`、`-1`、`3` 以及公共枚举 `LeagueSport` 中本接口排除的其他运动（`6` 网球、`13` 橄榄球、`14` 冰球） → 每次均返回 HTTP `200`、`code=2`、`data=null`、`message` 非空。 | RSU-010、OpenAPI、API-002 §3.2/§3.3；区分公共枚举与允许集 1/2 |
| 34 | 运动与来源参数校验 | 【sportteryLeagueId 缺失、空串、0 或负数拦截】传入有效 `sportId`（`1` 或 `2`）与合法 `queryString`，分别省略 `sportteryLeagueId`、传 `sportteryLeagueId=""`、`0`、`-1` → 每次均返回 HTTP `200`、`code=2`、`data=null`、`message` 非空。 | OpenAPI、API-002 §3.2/§3.3 |
| 35 | 运动与来源参数校验 | 【来源联赛不存在或已物理删除（含残留关系）双运动对称拦截】分别在足球（`sportId=1`）和篮球（`sportId=2`）传入对应来源联赛表中不存在的正整数 `sportteryLeagueId`（含模拟物理删除后 `r_sporttery_basic_data` 仍残留旧关系的来源 ID）及合法 `queryString` → 两次均返回 HTTP `200`、`code=2`、`data=null`、`message` 非空，不因残留关系返回旧匹配或空数组 `[]`。 | Q-001、FC-001、DC-002、API-002 §3.3；双运动对称覆盖 |
| 36 | 参数类型绑定 | 【sportId / sportteryLeagueId 非整数或溢出触发统一参数格式错误】保持其余参数合法，分别传 `sportId="abc"`、`sportId=2147483648`（`int32` 溢出）、`sportteryLeagueId="abc"`、`sportteryLeagueId=9223372036854775808`（`int64` 溢出） → 触发统一参数类型校验拦截，返回 HTTP `200`、`{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`。 | 2026-12-21 全局 `MethodArgumentTypeMismatchException` 实测统一口径（旧 PRD L54 为 `400`） |
| 37 | 写后刷新联动 | 【新增匹配关系后重查候选体现已匹配并置顶】来源联赛 `L1` 原有未匹配标准赛事 `C_new`（首次查询 `API-002` 返回 `matchStatus=0`）；经 `API-005`（或受控关系写入）为 `L1` 新增关联 `C_new` 后，分别以命中 `C_new` 的关键词与不命中 `C_new` 的另一合法关键词重新调用 `API-002` → 两次响应中 `C_new` 均存在、去重仅出现 1 次、`matchStatus=1` 且排在所有 `matchStatus=0` 候选之前。 | RSU-010、RSU-016、详细设计 §6.2、FC-001、DC-002 |
| 38 | 只读与幂等 | 【重复查询幂等与数据库及操作日志零写入】在受控静态基线上以相同合法参数连续两次调用 `GET /data-backend/relations/sporttery/competition/candidates`，并比对请求前后 `sporttery_football_league` / `sporttery_basketball_league`、`r_sporttery_basic_data`、`m_competition` 及 `toto_operation_record` → 两次返回 JSON（顺序与字段值）完全一致，三类业务表零修改，且 `toto_operation_record` 不新增操作日志。 | RSU-024、API-002 §2.1/§6.2、DC-002 |
| 39 | 服务异常 | 【未预期后端服务异常返回 code=31】仅在隔离环境可安全注入后端查库或服务异常时，以合法参数请求 `GET /data-backend/relations/sporttery/competition/candidates` → 返回 HTTP `200`、`code=31`、`data=null`、`message` 非空；严禁以破坏共享数据库制造异常。 | OpenAPI、Vegas2.0 错误码、API-002 §3.3；执行条件见第四节 |

### 需求覆盖与职责边界

| 需求来源 | 覆盖去向 | 说明 |
| --- | --- | --- |
| `RSU-009`（匹配区赛事名称输入框：默认当前简称、三字段模糊、忽略大小写、必填、不少于 2 字符宽度） | 三字段模糊与大小写：序号 13～18；必填与空白：序号 25～27；宽度门禁：序号 28～31；默认带入当前简称与输入框交互：前端功能测试 | 短默认简称首进页表现与前端本地校验对齐由 `Q-010` 留待前端代码/环境核对，不阻塞本接口方案。 |
| `RSU-010`（候选并集、已匹配置顶与简称升序、不分页、标准化赛事四字段展示） | 双运动并集与去重：序号 1～6；跨运动与关系隔离：序号 7～12；字段投影：序号 20～21；排序与不分页：序号 22～24；过滤标志不误筛：序号 19 | `Q-002` 已核对收敛：`m_competition` 无软删或失效列，正常候选与写入均限定当前运动现存行。 |
| `RSU-011`（点击【重置】恢复默认简称且不刷新查询结果） | 纯前端交互：前端功能测试 | 点击【重置】不发起 HTTP 请求，不在 API 边界可观察。 |
| `RSU-016`（匹配确认通过后写入关系、刷新并停留当前页） | 写后重查候选体现 `matchStatus=1` 置顶：序号 37；批量写入与事务原子性：`API-005`；页面刷新并停留：前端功能测试 | 本接口配合 `API-005` 完成写后状态回显核验。 |
| `RSU-019`、`RSU-022`、`RSU-023`（`#148 jcxxgl:jcssgl:query` 查询权限、无权菜单隐藏、越权提示） | 网关未登录（`code=1002`）与 `#148` URL 权限拦截（`code=1005`）：统一鉴权/权限专项测试（`MOD-15`）；菜单/入口显隐：前端功能测试 | 按测试方案编写规范收敛至统一专项，不在常规业务单接口测试点表展开。 |
| `RSU-020`（非复杂功能页面响应时间不超过 2s） | 非功能/性能专项测试 | `Q-009` 已收敛为全平台通用非功能兜底条款，不阻塞功能与契约测试点。 |
| `RSU-024`（操作日志仅记录【匹配】提交按钮） | 本只读接口不写 `toto_operation_record`：序号 38；匹配提交写日志：`API-005` | `ProxyController.mirrorRestGet` 无 `@OperationLog`，核验只读零审计日志副作用。 |
| `RSU-025`（通用必填 `{字段名称}不能为空`） | 后端空/纯空白 `queryString` 预期返回 `"赛事名称不能为空"`：序号 25～27；前端表单必填校验：前端功能测试 | 坚持按 PRD L53/L5582 与既有通用设计断言以暴露后端偏差（见第四节 §1）。 |
| 其他模块/同页关联项（`RSU-001～008`、`RSU-012～015`、`RSU-017～018`、`RSU-021`、`Q-003`） | 列表与来源摘要：`API-001`；竞彩赛程预览：`API-003`；标准化比赛预览：`API-004`；批量匹配写入：`API-005`；行高亮、勾选/锁定、`Q-003` 候选计数、弹窗、3s 防抖（`Q-011`）与返回列表：前端功能测试 | 本接口不返回赛程/比赛明细，也不承担 `Q-003` 前端计数逻辑。 |

## 四、已知偏差、实现观察与工程适配

### 1. 已知实现偏差（测试断言不得妥协）

- **空/纯空白关键词必填提示文案偏差（`interface-analysis.md` §7.1.1）**：依据第 13 轮 PRD L53 通用必填提示规则（`{字段名称}不能为空`）、PRD L5582 字段名 `赛事名称` 及既有已测老接口（如 `MCompetitionController`、`RSeasonTeamService`）通用设计，当 `queryString` 缺失、空串 `""` 或去首尾空白后为空时，本接口应返回 `code=2`、**`message="赛事名称不能为空"`**、`data=null`。但现行代码 `SportteryCompetitionService.listCandidates`（L182）及由其 Javadoc 导出的 OpenAPI 返回了 **`"输入框不可为空"`**。
- **处置原则**：序号 25～27 必须严格按 `"赛事名称不能为空"` 断言，**严禁**为了使脚本跑通而把预期改为 `"输入框不可为空"` 或删除测试点；实测若返回 `"输入框不可为空"`，应按接口缺陷提单修复。同时提醒前端关注 `Q-010`，避免直接透传错误接口文案。

### 2. 未纳入正式确定断言的实现观察与契约核实

以下行为来源于静态源码/DDL/OpenAPI 核对，未获需求明文或双方契约全部锁定，不将纯实现细节升格为需求契约，仅在自动化设计与排查时参考：

1. **接口路径核实**：《竞彩管理详细设计文档》§6.1 曾写为 `/relations/sporttery/competition/manual-competitions`，但 OpenAPI、后端 Controller、`ProxyController` 与权限 `#148` 均统一为 `/relations/sporttery/competition/candidates`，以实际契约 `/candidates` 为准。
2. **`shortNameZh` 排序细粒度差异**：PRD 与 OpenAPI 仅规定按 `matchStatus` 降序、简称升序（及 `competitionId` 升序），均未约定中文拼音序或 UTF-16 码点序（现行源码采用 Java `String.naturalOrder()`，非拼音序）。同时 `m_competition` DDL 约束 `short_name_zh NOT NULL` 且存在唯一键 `uk_short_name(sport_id, short_name_zh)`，正常同运动数据不存在 `NULL` 或重复简称（`competitionId ASC` 仅作同简称理论决胜）；若人为构造 `short_name_zh=""`，OpenAPI 称“简称为空置后”而实码 `Comparator.nullsLast` 会把 `""` 排在非空之前，该冲突列为未确认实现观察。
3. **多参数同时非法时的报错优先级**：PRD 与 OpenAPI 均未规定校验先后顺序；`listCandidates` 源码（L176～L186）先校 `sportId`/`sportteryLeagueId`/来源存在性，再判 `queryString` 非空与宽度，属实现观察，不升格为契约。
4. **Unicode 极端字符与空白边界**：`normalize()` 使用 Java `String.strip()`，不清除 `\u00A0`（NBSP）；`Utils.calculateWidth()` 仅对 `[\u4E00-\u9FA5]` 与 `0xFF01～0xFF5E` 计 2，区间外中文标点（如 `。`、`、`、`《`）计 1，4 字节补充平面 Emoji 代理对计 2。上述细粒度边界仅作源码实现观察与探索观察，不写入正式断言表。
5. **孤立/跨运动脏数据防御观察（`Q-002` 已收敛）**：正常写入校验同运动且 `m_competition` 无软删除/失效字段；源码 `findAllById` 未做二次 `sportId` 过滤，仅在人工脏库制造跨运动旧关系时才可能触发，属防御性实现观察，不阻断本测试方案。
6. **BFF `TrimRequestWrapper` 特殊路径**：非精确 `Content-Type: application/json` 请求时，`TrimRequestWrapper` 仅对同名参数 `values[0]` 执行 `String.trim()`，纯空白仍会以 `key=` 转发；若重复传入同名参数（如 `?queryString=%20A%20&queryString=%20B%20`）仅首值裁剪且 Spring MVC 对字符串按逗号拼接、对整型报 `400`；若 GET 误带精确 `Content-Type: application/json` 头将跳过 query 参数 trim。
7. **未在 PRD/OpenAPI 约定的源码错误文案参考**：`sportId` 缺失/非法或 `sportteryLeagueId` 非正/不存在时，源码分别抛出 `"sportId 不能为空"`、`"sportId 仅支持 1（足球）或 2（篮球）"`、`"sportteryLeagueId 必须为正数"`、`"竞彩赛事不存在"`。因 PRD 与 OpenAPI 仅约定 `code=2`，序号 32～35 仅强断言 `code=2`、`data=null`、`message` 非空，上述源码文案仅作定位参考。

### 3. 现有测试框架适配评估

- **通用查询、并集、排序与动态预期核对（序号 1～24、28、30、32～35、38）**：API 可观察；现有框架已可直接实现——`DataBff` 经 [common/api.py](../../../../../../test-league-platform/common/api.py)（L163～L166）通过 `httpx` `params=` 发起 GET 请求（默认不附带 `Content-Type: application/json`），支持 `DB_CONN` 独立查询 `sporttery_football_league` / `sporttery_basketball_league`、`r_sporttery_basic_data`、`m_competition` 与 `toto_operation_record` 并通过 `json_tools.diff` 全量比对动态预期。
- **序号 25～27、29、31（缺失参数、空串 `""`、纯空白及首尾全角空格 `\u3000` 构造）**：API 可观察；现有框架需注意参数传递与空值清洗细节——[common/api.py](../../../../../../test-league-platform/common/api.py) L163 仅在 `if request_param:` 为真时附加 query 参数，且 Excel 参数表空单元格或常见过滤逻辑容易将 `""` 清洗或移除。自动化设计需在 generator 中显式控制：缺失参数场景 `pop('queryString')`，空串/纯空白/全角空格场景显式保留键并传入 `""` / `"   "` / `"\u3000\u3000"` / `"  a  "` 等原始值；同时序号 25～27 必须坚持断言 `"赛事名称不能为空"` 以暴露 §7.1.1 缺陷，严禁从实际响应回填 `预期['message']`。
- **序号 36（统一参数类型绑定 `code=2`）**：API 可观察；2026-12-21 测试环境已将 `@RequestParam` `MethodArgumentTypeMismatchException` 统一封装为 HTTP `200`、`{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`，已在 Excel 中静态固化完整预期 JSON。
- **序号 37（`API-005` 写后刷新联动）**：API 可观察；可在 generator 中结合受控写入（或调用 `API-005`）并在 `try...finally` 内按独占 `relation_id` 精确清理，具体数据闭包编排与写入联动归属在自动化设计阶段确认。
- **序号 39（`code=31` 未预期服务异常）**：API 可观察；现有测试框架在共享测试环境缺乏无侵入的安全故障注入能力，保留本测试点并由自动化设计阶段评估是否具备隔离注入条件或登记为执行阻塞，严禁破坏共享数据库。
- **权限与执行状态说明**：网关未登录（`1002`）与 `#148` 权限拦截（`1005`）已收敛至统一鉴权/权限专项测试；本轮仅输出单接口测试方案，尚未进入自动化设计，未生成 SQL、Excel 或 pytest 代码，亦未执行任何真实接口、数据库查询或 pytest 运行，不存在已通过的接口执行覆盖证据。

---

**交付状态**：`ready`（模式：单接口测试方案；范围：`API-002` `GET /data-backend/relations/sporttery/competition/candidates` 共 39 条测试点；无阻塞问题；`Q-003`/`Q-010` 仅涉及前端展示与首进交互不阻塞本方案；已标注 §7.1.1 空关键词文案已知实现偏差并坚持按 `"赛事名称不能为空"` 断言；待用户审核确认后决定是否进入 `api-test-automation-design`）。
