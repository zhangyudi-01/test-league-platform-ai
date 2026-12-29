# 竞彩赛事列表查询接口自动化实施方案

> API-ID：`API-001`（`GET /data-backend/sporttery/competition`，内部 `GET /sporttery/competition` · `listCompetitions`）  
> 方案状态：`awaiting-review`（待用户审阅确认后进入实施）  
> 独立 SQL Oracle：[api-query-oracle.sql](./api-query-oracle.sql)（Q1～Q4 平铺只读短查询）

## 一、范围和依据

### 1.1 上游依据与单接口职责边界

输入为已审核的 [41 条接口测试方案](./api-test-plan.md)、[API-001 接口分析](./interface-analysis.md)、[接口问题清单](./clarification-questions.md)、[DC-001](../../preanalysis/data-closures/DC-001-数据闭包.md)、[FC-001](../../preanalysis/context-cards/FC-001-候选联动和页面状态.md)、[模块问题清单](../../preanalysis/03-clarification-questions.md)、邻接写接口 [API-005 接口分析](../API-005-create-competition-relations/interface-analysis.md)，以及 `liuyi` 与同仓标杆工程规范（[AGENTS.md](../../../../../../test-league-platform/AGENTS.md)、[代码编写规则.md](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)、[common/api.py](../../../../../../test-league-platform/common/api.py)、[common/data.py](../../../../../../test-league-platform/common/data.py)、[alert_management/conftest.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/conftest.py)、[test_get_alert_list.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/test_get_alert_list.py)、[MOD-07-02 API-002 自动化方案](../../../../MOD-07-异常管理/MOD-07-02-告警管理/interfaces/API-002-get-alert-list/api-test-automation-plan.md)、[sporttery_match_monitoring/conftest.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/conftest.py)、[test_get_sporttery_match_remarks.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_remarks.py)、[test_save_sporttery_match_remark.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_save_sporttery_match_remark.py)、[audit_test_module.py](../../../../../.codex/skills/api-test-implementation/scripts/audit_test_module.py)）。

数据库表结构与字典依据来自 2026-12-02 离线缓存的实库元数据（`sporttery_football_league` 与 `sporttery_basketball_league` 均已补齐 `select_sort_order` 列、`utf8mb4_bin` 排序规则、`update_time NOT NULL`；`r_sporttery_basic_data` 仅含主键 `relation_id`；`m_competition` 含 `uk_short_name`/`uk_name`；`toto_dict` 含 `dict_key='league_sport_id'` 共 15 项映射），本设计阶段不连接在线数据库或调用真实接口。

按“单接口极简 `liuyi` 查询架构”划清实施边界：
- **核心保留覆盖（38 个测试点 TP 1～29、31～38、41 → 97 条独立 Excel 用例）**：完整覆盖足球/篮球双来源路由与合并、可选数值空串等价省略、同 `BIGINT` ID 跨运动隔离、匹配状态全分区与多关系防扩增、`source_type!=4` 隔离、物理删除来源与残留关系隔离、单条来源摘要定位、简称/全称忽略大小写模糊筛选（含单字符、首尾 ASCII/全角空白、空串/纯空白、`%`/`_`/`!` 字面量）、名称单双 `null` 与 `""` 真值表、多条件合取与空结果、跨运动交叉反序全局排序与次级/三级决胜（`updateTime DESC, sportteryLeagueId DESC, sportId ASC`）、1-based 分页与极值/越界 `meta`、7 项响应字段契约与 `BIGINT`/`updateTime` 来源、参数业务校验（`code=2`，含排除原型“羽毛球”）及统一参数类型/溢出校验（`code=2` `"参数格式不正确: <参数名>"`）。

### 1.2 目标文件清单（相对于 `tests/test-league-platform/`）

| 目标文件路径 | 动作 | 职责说明 |
| --- | --- | --- |
| `data/init/竞彩赛事管理基础数据.xlsx` | **新建（模块级共享）** | `MOD-11-03` 静态隔离基础闭包（`API-001` 占用 4 表共 77 行：`m_competition`、`sporttery_football_league`、`sporttery_basketball_league`、`r_sporttery_basic_data`），供本模块 `API-001` 占用及后续 `API-002`～`API-005` 按独立号段扩展 |
| `testsuites/data-bff/sporttery_competition/__init__.py` | **新建** | 测试包标识 |
| `testsuites/data-bff/sporttery_competition/conftest.py` | **新建（23 行）** | 标准四段式 `package` 级批量 fixture `sporttery_competition_base_data`，通用按表插入与逆序清理，零账号/改权/业务分支 |
| `data/data-bff/接口测试用例_查询竞彩赛事列表.xlsx` | **新建（97 条）** | 标准 3-Sheet 结构（`接口路径`、`查询竞彩赛事列表`、`查询竞彩赛事列表-参数`），账号三列留空复用默认全权限账号，成功填骨架、失败填静态固化 JSON |
| `testsuites/data-bff/sporttery_competition/test_get_competition_list.py` | **新建（≤ 95 逻辑行）** | **2 个顶层函数**（1 个严格单参主处理函数 + 严格 1 行 `test_get_competition_list` 入口，**0 `set_param`、0 函数传 `data_bff`、0 处 `data_bff.session`**），0 个私有微函数，完全对标 `liuyi` 最简查询形态并满足 `audit_test_module.py` `query` 门禁 |

### 1.3 裁剪项、收敛口径与环境前置

1. **TP 29 `unknownParam='123'` 附带未知参数子项——已确认收敛裁剪**：Spring MVC `@RequestParam` 天然忽略未声明的 query 参数，PRD 与 OpenAPI 均无拒收或透传要求；保留 TP 29 全部有价值断言（精确 7 项字段结构、`BIGINT > 2147483647` 精度保真、`updateTime` 严格取来源联赛表而非关系表），去掉低价值 `unknownParam='123'` 附带条件与 `set_param`，全脚本收敛为 **2 函数、0 `set_param`**。
2. **TP 30（跨接口 `API-005` 批量匹配写后状态联动）——提请确认裁剪**：遵循单接口边界铁律（严禁在单接口脚本内跨接口调用另一写接口），不纳入 `test_get_competition_list.py`；本接口侧的未匹配/多关系已匹配不扩增/`updateTime` 取来源联赛表已由 TP 6、TP 7、TP 29 独立覆盖，`API-005` 写入不改 `sporttery_*_league.update_time` 归属 `API-005` 写接口数据库不变性断言，跨接口写后读回联动统一交由模块端到端 / `functional-residual-test-point`（功能残余阶段）承接验收，不设 `pytest.skip` 桩。
3. **TP 39（无状态 GET 连续重复调用与只读快照样板）——已确认裁剪**：本接口为纯只读无状态 `SELECT` 查询（无缓存刷新、无懒初始化写库、无有状态游标）；常规每条用例均与独立 DB SQL Oracle 全量比对，且验证门禁固定连续两轮串行回归；按 `liuyi` 最简原则裁掉 `assert_competition_list_repeat(case_dict, data_bff)` 且不单拆 `assert_competition_list_read_only`，全脚本实现 **0 函数传 `data_bff`、0 处手写 `data_bff.session`**（`ProxyController.mirrorRestGet` 无 `@OperationLog` 且纯只读已静态核实）。
4. **TP 40（可控后端查询异常 `code=31`）——提请确认延后/裁剪**：共享测试环境无不影响共享库的安全故障注入能力（严禁停库或破坏表结构），且审计门禁禁止 `pytest.skip` 桩代码；保留于 [api-test-plan.md](./api-test-plan.md)，延后至独立隔离故障注入环境或服务单测覆盖。
5. **已知偏差与实现观察处置（反代码妥协原则）**：原型图“羽毛球”样例按第 13 轮 PRD L5549 在 TP 31 严格断言 `code=2`；`updateTime` 按既有全平台统一格式 `"yyyy-MM-dd HH:mm:ss"` 且可空名称按显式 `null` 断言；网关鉴权（`code=1002`）与 `#148` URL 权限拦截（`code=1005`）收敛至统一鉴权/权限专项，常规用例账号三列统一留空复用 `DataBff.login()` 默认全权限账号；`\u00A0` 不裁剪、BFF 同名重复 query 仅裁剪首元素、精确 `Content-Type: application/json` GET 跳过 query trim、孤立脏关系（`Q-002`）、`update_time IS NULL` 置后与 `findAll()` 内存分页仅作实现观察，不纳入正式自动化断言。
6. **实施前环境前置**：
   - 检查测试库 `test2_newgoal` 中 `911030101～911030199` 及 `3911030101～3911030105` 主键号段与 `S632B1_～S632B4_` 名称前缀未被占用；
   - 确认默认全权限账号对应角色已绑定 `#148`（`jcxxgl:jcssgl:query`）并重登生效（`Q-008`）；
   - 实施前在目标环境对 TP 31～37（`code=2` 业务校验）与 TP 38（2026-12-21 已实测统一收敛为 `{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`，不含 `meta` 键）执行复核，静态固化至 Excel `预期\|json`，严禁在代码中动态覆盖 `expect['message']`。

---

## 二、独立预期与核验口径

1. **SQL Oracle（[api-query-oracle.sql](./api-query-oracle.sql)）与 Python 职责分工**：
   - 顶层常量 `FOOTBALL_SQL` 与 `BASKETBALL_SQL` 严格保持纯净（仅平铺 `SELECT ... FROM sporttery_*_league AS l LEFT JOIN toto_dict AS td ...`，**不含** `WHERE`/`ORDER BY`/`LIMIT`，亦不内嵌 CTE 与标量子查询，全面满足 `audit_test_module.py` AST 门禁）；
   - `assert_competition_list_get(case_dict: CaseDict)` 内按 `match-case` 动态拼装 `where_sql` 与选中分支（`sports = [1, 2]` / `[1]` / `[2]`）：
     - `sportteryLeagueId` → `l.league_id = %s`
     - `matchStatus` → `EXISTS (SELECT 1 FROM r_sporttery_basic_data r WHERE r.source_type = 4 AND r.sport_id = <branch_sport_id> AND r.sporttery_league_id = l.league_id)`（`1`）或 `NOT EXISTS (...)`（`0`）
     - `queryString`（经 `.strip()` 去除首尾 ASCII 及全角 `\u3000` 空白后非空）→ `(INSTR(LOWER(l.league_name), LOWER(%s)) > 0 OR INSTR(LOWER(l.league_full_name), LOWER(%s)) > 0)`（兼容 `utf8mb4_bin` 排序规则，天然按字面匹配 `%`/`_`/`!`，且对单/双侧 `NULL` 与 `""` 安全求值，无需 `COALESCE`/`NULLIF`/`REGEXP`）
   - **总数与分页元数据**：先按 Q2a/Q2b 对各选中分支独立执行 `SELECT COUNT(l.league_id)` 并求和得到 `totalElements`（不使用外层包裹子查询），计算 `totalPages = 0 if total == 0 else (total + page_size - 1) // page_size`；仅当 `offset = (page_num - 1) * page_size < total` 时再按 Q1 形态拼接 `UNION ALL` + `ORDER BY updateTime DESC, sportteryLeagueId DESC, sportId ASC LIMIT %s OFFSET %s`（排序 100% 交由 MySQL，严禁 Python `sorted(..., key=...)`；`offset >= total` 如 TP 28 的 `page=2147483647` 直接赋 `rows = []` 避免无效大偏移扫描）。
   - **零大字典字段映射与 `matchStatus` 回填**：主干 SQL `SELECT ... AS` 直接产出 6 个驼峰字段（`sportId`、`sportName`、`sportteryLeagueId`、`leagueName`、`leagueFullName`、`updateTime`），其中 `sportName` 取自 `toto_dict`（`dict_key='league_sport_id'`），`updateTime` 由 PyMySQL `conv[FIELD_TYPE.DATETIME] = str` 自动格式化为 `"yyyy-MM-dd HH:mm:ss"`，`NULL` 与 `""` 原样保真；`for r in rows:` 内调用 `DB_CONN.count('r_sporttery_basic_data', {'source_type': 4, 'sport_id': r['sportId'], 'sporttery_league_id': r['sportteryLeagueId']})` 回填 `matchStatus`（`> 0` 为 `1`，否则 `0`），天然实现一对多防扩增，并与 [api-query-oracle.sql](./api-query-oracle.sql) Q1/Q3 的 `LEFT JOIN + GROUP BY + IF(COUNT(r.relation_id) > 0, 1, 0)` 独立只读口径完全等价。
2. **全量 JSON 比对与错误预期分工**：
   - 成功用例（`code == 0`）：Excel `预期\|json` 填骨架 `{"code": 0, "message": "OK", "data": [], "meta": {"totalPages": 0, "totalElements": 0}}`，`assert_competition_list_get` 在 `yield` 前填入计算出的 `data` 与 `meta`，交由 `DataBff.test()` → `verify_response()`（`json_tools.diff`）全量比对 7 字段、顺序、空数组 `[]`、`null` 与 `""`；
   - 业务校验失败（TP 31～37，`code == 2`）：Excel `预期\|json` 静态写明 `{"code": 2, "message": "<探针确认文案>", "data": null, "meta": null}`（PRD 与 OpenAPI 仅锁定 `code=2`/`data=null`/`meta=null`，文案固化仅满足框架全量比对约束，不将源码现行文案提升为需求契约）；
   - 参数类型绑定错误（TP 38，`code == 2`）：Excel `预期\|json` 静态写明 `{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`（显式不含 `meta` 键，对齐 2026-12-21 全局 `MethodArgumentTypeMismatchException` 实测口径）；**严禁**在生成器中 `expect['message'] = actual['message']` 或在 `yield` 后手写 `assert actual['code'] == ...`（[api-query-oracle.sql](./api-query-oracle.sql) 中 Q4a～Q4c 仅留作人工只读巡检 SQL，脚本不单拆 `repeat`/`read_only` 函数）。

---

## 三、数据准备与清理

1. **造数决策（§2.1）**：新建模块级共享静态基线 `data/init/竞彩赛事管理基础数据.xlsx` + `testsuites/data-bff/sporttery_competition/conftest.py` 标准四段式批量 `package` 级 fixture `sporttery_competition_base_data`；本接口为纯只读查询，**零单用例写库增量、零 `finally` 还原负担**。
2. **主键号段与四桶正交基线（与 `sporttery_match_monitoring` `880000001～880007xxx` 及 `alert_management` `9702xxxx` 严格隔离；为 `API-002`～`API-005` 预留 `911030201+`）**：

| 依赖顺序 | Sheet / 物理表 | 首列清理键 | `API-001` 号段与核心正交数据（共 77 行） |
| --- | --- | --- | --- |
| 1 | `m_competition` | `competition_id\|int` | `911030101～911030106`（6 行：足球 3 条 `竞彩测足1～3`、篮球 3 条 `竞彩测篮1～3`，满足 `uk_short_name`/`uk_name`，确保所有正常关系指向有效同运动标准赛事，不造孤立脏关系） |
| 2 | `sporttery_football_league` | `league_id\|int` | `3911030101～3911030104`（`BIGINT > 2147483647`）及 `911030103～911030144`（共 27 行）：<br>• **桶 1 `S632B1_`**（`2088-07-01`）：同号跨运动 `3911030101`（已匹配，`S632B1_SAME`）/`3911030102`（未匹配，`S632B1_SAME`）、3 关系多关 `911030103`（`S632B1_多关`）、非 `source_type=4` 干扰 `911030104`（`S632B1_非源4`）；<br>• **桶 2 `S632B2_`**（`2088-07-02`）：`911030111～911030114`（仅简称/仅全称/双侧命中/双侧不含 `S632B2_HIT`）、`911030115`（`S632B2_AbC杯Z` / `S632B2_Auto Premier Cup`，覆盖大小写、单字符 `Z`、词内空格及跨运动空交集）、`911030116`（`S632B2_Wild%1` / `S632B2_Under_Bang!`，覆盖 `%`/`_`/`!` 字面量）；<br>• **桶 3 `S632B3S_`/`S632B3P_`**（`2088-07-03`）：交叉反序 `3911030104`/`911030121`/`911030122`（`S632B3S_ORD`，含最旧超大 ID `3911030104`）、跨运动同时间中间 ID `911030125`（`S632B3S_TIE`）、同运动同时间 3 条 `3911030103`/`911030123`/`911030124`（`S632B3S_ID`）、分页 6 条 `911030131～911030136`（奇数秒，含 `S632B3P_`、`S632B3P5_`、`S632B3P4_` 子集）；<br>• **桶 4 `S632B4_`**（`2088-07-05`，全局最新时间确保首屏可见）：`911030141～911030144`（`null`+全称、简称+`null`、双 `null`、`""`+`null`） |
| 3 | `sporttery_basketball_league` | `league_id\|int` | `3911030101～3911030103` 及 `911030103～911030144`（共 25 行）：对称覆盖桶 1（`3911030101` 未匹配、`3911030102` 已匹配、多关 `103`、非源 4 `104`）、桶 2（`111～114` `S632B2_HIT` 四态）、桶 3（`121`/`122` 交叉反序晚于足球、`911030126`/`911030123` 同时间最大/最小 ID、`3911030103`/`124`/`125` 同时间乱序、分页 6 条偶数秒 `131～136`）、桶 4（`141～144` 可空与空串 4 态） |
| 4 | `r_sporttery_basic_data` | `relation_id\|int` | `911030101～911030119`（共 19 行）：含 `3911030101`（足球，`update_time='2088-07-01 12:30:00'` != 联赛 `10:00:10`）、`3911030102`（篮球）、`911030103` 足球/篮球各 3 条、`911030104` 足球/篮球各 3 条 `source_type=1/2/3`、物理不存在来源残留关系 `911030191`（足球）/`911030192`（篮球）各 1 条、及桶 2 已匹配行（`FB 113`/`BB 113`/`FB 116`）各 1 条 |

   - **不存在对照主键**：`911030198`（足球）与 `911030199`（篮球）在来源联赛表与关系表均不落库，专供 TP 10 无残留不存在摘要查空验证。
3. **清理与隔离保障**：`sporttery_competition_base_data` 在 `finally` 中严格按 `r_sporttery_basic_data → sporttery_basketball_league → sporttery_football_league → m_competition` 逆序批量 `DB_CONN.delete`；全过程不修改或删除环境既有数据。

---

## 四、测试点到实施映射（38 个保留测试点 → 97 条独立用例；3 项裁剪见 1.3）

| 场景组 / 测试点序号 | 隔离桶与核心判据 | `处理数据` 表达式 | 展开条数 |
| --- | --- | --- | --- |
| **A：运动项目与同 ID 隔离**<br>TP `1～5` | 桶 1（`2088-07-01`）：全表默认合并 + `S632B1_` 双运动、仅足球/仅篮球、数值参数空串（填 `'null'` 发 `?key=`）等价省略、同 ID 跨运动主数据与状态双向隔离 | `assert_competition_list_get(case_dict)` | 6 |
| **B：匹配状态与关系隔离**<br>TP `6～8` | 桶 1：省略/`0`/`1` 三态筛选（3 行）、多关系不扩增行（省略/`1`，2 行）、非 `source_type=4` 关系隔离（`0`/`1`，2 行） | `assert_competition_list_get(case_dict)` | 7 |
| **C：物理删除与单条摘要**<br>TP `9～11` | 桶 1：物理缺失来源残留关系隔离（省略/`1`，2 行）；`911030191/192`（有残留）与 `911030198/199`（无残留）单条摘要返空集（4 行）；同 ID `3911030101` 足球/篮球单条摘要精确返回（2 行） | `assert_competition_list_get(case_dict)` | 8 |
| **D：名称模糊筛选与空值真值表**<br>TP `12～16` | 桶 2 & 桶 4：简称/全称 OR 去重双运动（1 行）；忽略大小写（`abc`/`PREMIER`/`pReMiEr`）与单字符 `Z` 无宽度限制（4 行）；首尾 ASCII/全角空格保留词内空格、空串/纯 ASCII 空格/纯全角空格不过滤（5 行）；`%`/`_`/`!` 字面量匹配（3 行）；`null`/空串 4 态组合查询与非空侧命中（4 行） | `assert_competition_list_get(case_dict)` | 17 |
| **E：多条件合取与空结果**<br>TP `17～20` | 桶 1 & 桶 2：运动 × 状态四象限（4 行）；`sportId+queryString`/`matchStatus+queryString`/三条件 AND（3 行）；`sportId+sportteryLeagueId` 合取成功及 `matchStatus`/`queryString` 失配（3 行）；不存在关键词与跨条件空交集（2 行） | `assert_competition_list_get(case_dict)` | 12 |
| **F：跨运动全局排序与次级决胜**<br>TP `21～23、41` | 桶 3（`2088-07-03`）：跨分表交叉反序 `updateTime DESC`（含最旧超大 ID，1 行）、同时间 `sportteryLeagueId DESC` 优先于 `sportId ASC`（1 行）、足球/篮球各自同时间按 `sportteryLeagueId DESC` 数值倒序（2 行）、同时间同 `league_id` 跨运动按 `sportId ASC` 三级决胜与 `size=4` 跨页切分（3 行） | `assert_competition_list_get(case_dict)` | 7 |
| **G：1-based 分页与元数据**<br>TP `24～28` | 桶 3 分页子集：默认 `1/10` 截断 12 条（1 行）、`size=2` 第 `1/2/3` 页非整除遍历 5 条（3 行）、`size=2` 整除 4 条（2 行）、`size=1` 与 `size=100` 边界（2 行）、越界 `page=4` / `2147483647` 防溢出与空集越界（3 行） | `assert_competition_list_get(case_dict)` | 11 |
| **H：响应字段契约、`BIGINT` 精度与 `updateTime` 来源**<br>TP `29` | 桶 1 `3911030101`（`BIGINT > 2147483647` 且来源 `update_time != r_sporttery_basic_data.update_time`）验证精确 7 字段、`BIGINT` 无截断与 `updateTime` 取来源联赛表（去掉低价值 `unknownParam='123'` 见 §1.3） | `assert_competition_list_get(case_dict)` | 1 |
| **I：参数业务校验（`code=2`）**<br>TP `31～37` | `sportId`=`0`/`-1`/`3`/`8`/`17`（5 行）；缺 `sportId`（省略与空串）+ `sportteryLeagueId=100`（2 行）；`sportId=1/2` 下 `sportteryLeagueId=0/-1`（4 行）；非法 `sportId` + `sportteryLeagueId`（2 行）；`matchStatus=-1/2/99`（3 行）；`page=0/-1`（2 行）；`size=0/-1/101`（3 行） | `assert_competition_list_get(case_dict)` | 21 |
| **J：参数类型/溢出校验（`code=2`）**<br>TP `38` | `sportId='abc'`/`'1.5'`/`'2147483648'`、`matchStatus='abc'`、`page='abc'`、`size='abc'`、`sportteryLeagueId='99999999999999999999'`（配 `sportId=1`），静态固化 `{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}` | `assert_competition_list_get(case_dict)` | 7 |

> 注：TP 30（跨接口 `API-005` 联动）、TP 39（无状态 GET 连查/只读样板）与 TP 40（隔离故障注入 `code=31`）见第 1.3 节裁剪，TP 1～41 全量测试点已完整追溯。

---

## 五、Excel、脚本与执行

### 5.1 Excel 用例工作簿设计（`data/data-bff/接口测试用例_查询竞彩赛事列表.xlsx`）

1. **`接口路径`**：`查询竞彩赛事列表` → `/data-backend/sporttery/competition`（请求方式 `GET`）。
2. **`查询竞彩赛事列表`**（97 行）：表头为 `测试内容`、`处理数据`、`请求方式`、`是否登录`、`用户名`、`密码`、`预期\|json`、`描述`；常规用例 `是否登录`/`用户名`/`密码` 三列统一留空复用默认全权限账号；所有成功用例填骨架 `{"code": 0, "message": "OK", "data": [], "meta": {"totalPages": 0, "totalElements": 0}}`，所有 `code=2`（含 TP 38 统一参数格式错误）失败用例填静态完整 JSON。
3. **`查询竞彩赛事列表-参数`**（97 行）：表头严格仅含真实请求参数列 + 最右侧无表头对齐编号列 `''`（防全空参数行触发 `common/data.py` L960 提前截断）：
   `sportId`、`sportteryLeagueId`、`matchStatus`、`queryString`、`page`、`size`、`''`。
   - **为何 GET query 不加 `\|int` 且以字符串填数字主键**：HTTP GET 查询串在 `httpx` 中本质为字符串，固定主键（如 `3911030101`）由 `xlsxwriter.write_string` 直接写入参数表避免 Excel 数值精度与科学计数法问题、无需查库反查转换，同时可直接承载 TP 38 的 `'abc'`/`'1.5'`/`'99999999999999999999'`；单元格 `'null'` 经 `Excel.__convert` 转为 `None` 后由 `httpx` 编码为 `?key=`（精确覆盖 TP 4 的空串等价省略与 TP 32 的 `sportId=`），与空白单元格 `''`（由主函数弹出键实现参数省略）天然区分；`xlsxwriter` + `pylightxl` 原样保留 TP 14 的首尾 ASCII 与全角 `\u3000` 空白字符串。

### 5.2 Python 测试脚本设计（`test_get_competition_list.py` · 2 函数、≤ 95 逻辑行，0 `set_param`、0 函数传 `data_bff`）

| # | 完整函数签名 | 职责 | 覆盖数 |
| --- | --- | --- | --- |
| 1 | `assert_competition_list_get(case_dict: CaseDict)` | **唯一主处理函数（严格单参）**：弹出留空参数（`''`，保留 `None` 供 `httpx` 发 `?key=`）；`code == 0` 时用纯净 `FOOTBALL_SQL` / `BASKETBALL_SQL` + `match-case` 拼 `where_sql`，先按 Q2a/Q2b 分支计数求和得出 `meta`，再在未越界时按 `UNION ALL` + `ORDER BY updateTime DESC, sportteryLeagueId DESC, sportId ASC LIMIT/OFFSET` 查询并经 `DB_CONN.count` 回填 `matchStatus` 后填入 `case_dict['预期']['data']` 与 `meta`；`code != 0` 直接交框架校验静态预期 | **97 条** |
| 2 | `test_get_competition_list(data_bff: DataBff, sporttery_competition_base_data, case_dict: CaseDict)` | **严格 1 行 Pytest 入口**：`data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))` | **全部 97 条** |

- **执行策略**：所有 97 条用例支持 `-k` 任意单条独立执行（自动触发 `package` 级 `sporttery_competition_base_data` 初始化与清理）；禁止并行，统一串行执行。

---

## 六、实施前门禁和验证

1. **只读环境前置预检**：核查 `test2_newgoal` 中 `911030101～911030199`、`3911030101～3911030105` 与 `S632B1_～S632B4_` 未被占用；确认测试账号 `#148`（`jcxxgl:jcssgl:query`）权限及重登生效；对 TP 31～38 执行只读探针获取精确静态 `message`；验证 `api-query-oracle.sql`（Q1～Q4）`EXPLAIN` 语法无误。
2. **静态语法与规范审计**：`python -m py_compile` 检查 `conftest.py` 与 `test_get_competition_list.py`；运行 `audit_test_module.py --api-type auto`（自动识别 `query`：顶层函数 `2 <= 5`、逻辑行 `<= 95 <= 160`、处理函数 `1 <= 4`、0 `set_param`、0 函数传 `data_bff`、`test_` 严格 1 行、SQL 无禁用函数/标量子查询/顶层 `WHERE`/`ORDER BY`/`LIMIT`、无 `>10` 键字面量字典、无动态改 `message`、同目录仅 1 个 `data/init` fixture），要求输出 `=== AUDIT PASSED (query) ===`。
3. **Excel 三重读回校验**：使用 `xlsxwriter` 生成 `data/init/竞彩赛事管理基础数据.xlsx` 与 `data/data-bff/接口测试用例_查询竞彩赛事列表.xlsx`；依次经 Microsoft Excel COM 实际打开、`pylightxl` 读取及项目 `api_test_data()` 读取，核对 97 条用例行数对齐、`'null'`→`None`/空串/空白字符串/`BIGINT` 主键保真及账号三列全空。
4. **执行与回归验证**：`pytest --collect-only` 收集 97 项；连续两轮串行执行 `pytest -v testsuites/data-bff/sporttery_competition/test_get_competition_list.py` 与代表性 `-k` 单条独立执行。
5. **跑后清理与规范审核**：核查 `m_competition`、`sporttery_football_league`、`sporttery_basketball_league`、`r_sporttery_basic_data` 在专属号段零残留，检查 `git diff` 与 `git status --short` 无临时脚本残留，并按 [代码编写规则.md](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md) §10.1 输出规范审核结论。
