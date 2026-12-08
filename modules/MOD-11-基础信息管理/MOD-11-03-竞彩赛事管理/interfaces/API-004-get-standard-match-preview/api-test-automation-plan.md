# 标准化赛事比赛预览查询接口自动化实施方案

> API-004：`GET /data-backend/relations/sporttery/competition/match-preview`（内部 `GET /relations/sporttery/competition/match-preview` · `listStandardMatches`）  
> 方案状态：`awaiting-review`（待用户审阅确认后进入实施）  
> 独立 SQL Oracle：[api-query-oracle.sql](./api-query-oracle.sql)（Q1～Q4 平铺只读短查询）

## 一、范围和依据

### 1.1 上游依据与单接口职责边界

输入为单接口测试方案 [api-test-plan.md](./api-test-plan.md)（共 43 条测试点；当前磁盘状态仍为 `ready（待用户审阅确认）`，本阶段保持只读不代填审批，依据用户明确启动 `api-test-automation-design` 推进设计并在本方案保持 `awaiting-review` 待审）、[API-004 接口分析](./interface-analysis.md)、[接口问题清单](./clarification-questions.md)、[DC-004 标准化比赛预览](../../preanalysis/data-closures/DC-004-标准化比赛预览.md)、[FC-003 双预览和比赛状态](../../preanalysis/context-cards/FC-003-双预览和比赛状态.md)、[模块问题清单](../../preanalysis/03-clarification-questions.md)，以及测试工程规范与标杆模块（[AGENTS.md](../../../../../../test-league-platform/AGENTS.md)、[代码编写规则.md](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)、[common/api.py](../../../../../../test-league-platform/common/api.py)、[common/data.py](../../../../../../test-league-platform/common/data.py)、[MOD-07-02 API-002 自动化方案](../../../../MOD-07-异常管理/MOD-07-02-告警管理/interfaces/API-002-get-alert-list/api-test-automation-plan.md)、[test_get_alert_list.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/test_get_alert_list.py)、[alert_management/conftest.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/conftest.py)、[test_get_sporttery_match_remarks.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_remarks.py)、[sporttery_match_monitoring/conftest.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/conftest.py)）。

按“`liuyi` 极简预期驱动架构”与单接口边界划定自动化设计范围：

- **可自动化覆盖范围（40 个测试点 → 79 条独立 Excel 用例）**：完整实施 TP 1～14 与 TP 16～41，覆盖足球/篮球双运动全字段映射与字符保真、与竞彩匹配关系解耦、阶段/分组/轮次可空与空串边界、主客队缺失容错及不随 `bd_matchup_home_team_id` 翻转、双段独立 Top 5 窗口与不借额、`Asia/Shanghai`（UTC+8）8 小时动态时差窗截点校验、同刻决胜键截断与全局升序重排、`replace_id IS NULL` 与 `match_time IS NOT NULL` 过滤、同运动不同赛事与异运动 `s_match` 行隔离、全部 **39 项**标准化比赛复合状态及空/未识别状态（含 `xx04` 空洞）兜底 `"未知状态"`、合法空结果（无比赛/全替换/全空时间）、参数缺失/空串/纯空白/非正/不存在（含残留 `s_match`）/异运动校验（`code=2`），以及非整数及 `int32` 溢出绑定错误（经 BFF 返 `code=400`）。
- **裁剪与暂缓项（3 个测试点，详见 §1.3）**：TP 15（`match_time == now` 精确截点）与 TP 43（可控后端异常 `code=31`）依赖隔离服务可控时钟注入或安全故障注入能力，提请用户确认暂缓纳入共享环境回归集；TP 42（无状态 GET 连续重复调用与只读快照样板）已确认裁剪，**严禁**在脚本中编写 `pytest.skip` 桩代码。
- **已知偏差与源核对口径**：当前静态后端实现 `listStandardMatches`（`babc2a910`）在核心业务契约上未发现类似其他接口的错误文案或禁用审计类功能性偏差；上游 `interface-analysis.md` 与 `project-context.md` 将 `s_match_status` 笔误记为“40 项”，本设计严格回源 [SMatchStatus.java](../../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/SMatchStatus.java)、PRD L67～L76 与 2026-12-02 实库缓存 `toto_dict.json`，按真实 **39 项**（不含 `xx04`，`1600` 为半角 `"取消(未入稿)"`）设计基线与独立 SQL Oracle，不修改上游只读文件。未固化错误文案及实现观察（`m_team.name_zh=""`、`m_team.sport_id != sportId`、`TrimRequestWrapper` 跳过条件、多错顺序）按权威优先级隔离处理，不向源码妥协。
- **环境前置**：
  1. 复用根级 `conftest.py` / `DataBff.login()` 默认全权限账号（确认具备 `#148` `jcxxgl:jcssgl:query` 权限），主 Sheet `是否登录`、`用户名`、`密码` 三列统一留空，严禁在模块 `conftest.py` 造账号或增删角色权限；
  2. 实施前在目标环境执行只读探针：运行 [api-query-oracle.sql](./api-query-oracle.sql) Q3 核实 `toto_dict` `s_match_status` 精确 39 项且 `1600` 为半角括号；对 TP 35～41 执行只读探针获取目标环境 `code=2` 与 `code=400`（经 BFF 附带 `\non "data-bff" invoke "GET <backend-url>?..."` 调用链后缀）的精确静态 `message`，在实施阶段静态固化至 Excel `预期\|json`（严禁在生成器内动态回填 `expect['message']`）。

### 1.2 目标文件清单（相对于 `tests/test-league-platform/`）

| 目标文件路径 | 规划动作（实施阶段） | 职责说明 |
| --- | --- | --- |
| `data/init/竞彩赛事管理基础数据.xlsx` | **新建（若同模块已建则复用扩展）** | 承载 `MOD-11-03` 共享静态基线；`API-004` 独占子号段 `91103401～91103440`（`m_competition`/`m_team`/`r_sporttery_basic_data`）与 `911034001～911034250`（静态 `s_match`，TP 16 动态瞬态赛程占用 `911034901～911034912`），4 张表按外键依赖顺序排列 |
| `testsuites/data-bff/sporttery_competition/conftest.py` | **新建（若已建则直接复用零修改）** | 仅定义 1 个 `package` 级标准四段式批量 fixture `sporttery_competition_base_data`（约 23 行），通过 `excel.file.ws_names` 批量插入并逆序删除，零表顺序常量、零业务分支 |
| `data/data-bff/接口测试用例_查询标准赛事比赛预览.xlsx` | **新建（79 条）** | 标准 3-Sheet 结构（`接口路径`、`查询标准赛事比赛预览`、`查询标准赛事比赛预览-参数`）；全部用例账号三列留空，参数表直填固定整数主键与非法输入，零 `set_param` 包装 |
| `testsuites/data-bff/sporttery_competition/test_get_standard_match_preview.py` | **新建（3 函数、逻辑行 ≤ 90 行）** | 仅含 `assert_standard_match_preview_get(case_dict)`、`assert_standard_match_preview_tz_window(case_dict)` 与严格 1 行 `test_get_standard_match_preview` 入口（**0 `set_param`、0 函数传 `data_bff`、0 处 `data_bff.session`**），对标 `API-003` 与 `liuyi` 极简查询形态并满足 `audit_test_module.py` `query` 门禁 |

### 1.3 裁剪与暂缓自动化项

1. **TP 15（`match_time == now` 精确截点归后段）**：Java 实现使用纳秒级 `LocalDateTime.now(Asia/Shanghai)`，而 MySQL `s_match.match_time` 为 `DATETIME(0)` 秒精度；在无法将服务时钟锁定为整秒 `.000` 的共享环境中，同秒样本几乎必然因小数秒偏差落入 `< now` 前段。提请用户确认暂缓纳入共享环境 Excel 回归集（保留在 `api-test-plan.md`），改由可注入固定 `Clock` 的隔离服务或后端单元测试专项验证，不在自动化脚本中编写 `pytest.skip` 桩。
2. **TP 43（可控后端查库异常 `code=31`）**：共享测试环境不得通过停库或破坏表结构触发数据库异常；提请确认暂缓纳入共享环境回归集，交由可安全注入故障的隔离环境或后端单测验证。
3. **TP 42（无状态 GET 连续重复调用与只读快照样板）— 已确认裁剪**：本接口为纯只读无状态 `SELECT` 查询（无缓存刷新、无懒初始化写库、无有状态游标）；常规每条用例均与独立 DB SQL Oracle 全量比对且回归固定连续两轮串行执行；按 `liuyi` 最简原则直接裁掉 `assert_standard_match_preview_repeat(case_dict, data_bff)` 且不单拆 `assert_standard_match_preview_read_only`，全脚本实现 **0 函数传 `data_bff`、0 处手写 `data_bff.session`**（`ProxyController.mirrorRestGet` 无 `@OperationLog` 且纯只读已静态核实）。
4. **未纳入正式断言的源码实现观察**：`m_team.name_zh=""`、`m_team.sport_id != sportId`、`TrimRequestWrapper` 在携带 `Content-Type: application/json` 时跳过 trim，以及多错入参校验优先级顺序，均维持在 [api-test-plan.md](./api-test-plan.md) 第四节第 1 节记录，不设桩用例。

---

## 二、独立预期与核验口径

1. **SQL Oracle 与 Python 职责分工（[api-query-oracle.sql](./api-query-oracle.sql)）**：
   - **Q1 与 Q2（目标校验 + 1-CTE 双段未置换 Top 5 合并查询）**：测试脚本顶层定义纯净的 `BASE_SQL`（仅含 Q2 的 `WITH base_matches AS (...)` 与字段投影框架，或遵循 `audit_test_module.py` 对顶层 `*_SQL` 常量禁含 `WHERE`/`ORDER BY`/`LIMIT` 的 AST 门禁——将完整 Q2 拼接或短 SQL 构建放在 `assert_standard_match_preview_get` 函数体内部，顶层不留含 `WHERE`/`ORDER BY`/`LIMIT` 的 `*_SQL` 常量！）。函数内先校验 Q1（`m_competition` 存在且 `sport_id == sportId`），再以标准库 `datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')` 获取请求开始前 `Asia/Shanghai` 时刻（零外部 `tzdata` 依赖），执行 Q2 的前段（`< now`，`matchTime DESC, matchId DESC LIMIT 5`）与后段（`>= now`，`matchTime ASC, matchId ASC LIMIT 5`）`UNION ALL` 并交由 MySQL 统一 `ORDER BY matchTime ASC, matchId ASC` 输出，**严禁**使用 Python `sorted(..., key=...)`、标量子查询或 `COALESCE`/`NULLIF`/`JSON_OBJECT`/`REGEXP`。
   - **状态字典与球队映射独立规则**：`matchStatusName` 100% 在 Q2 SQL 中通过 `LEFT JOIN toto_dict AS td ON td.dict_key = 's_match_status' AND td.dict_value = CAST(m.status_id AS CHAR)` 配合 `IF(td.dict_desc IS NULL, '未知状态', td.dict_desc)` 产出，严禁在 Python 维护 39 项状态映射常量字典；`homeTeamNameZh`/`awayTeamNameZh` 直接按 `m.home_team_id`/`m.away_team_id` 左关联 `m_team.name_zh`（不按 `bd_matchup_home_team_id` 翻转，不做简称/英文名回退）。`common/data.py` `DB.__init__` 已通过 `conv[FIELD_TYPE.DATETIME] = str` 自动将 `matchTime` 转为 `"yyyy-MM-dd HH:mm:ss"` 字符串。
2. **全量 JSON 比对交由 `DataBff.test()`**：
   - **成功用例（`code == 0`）**：Excel `预期\|json` 放置骨架 `{"code": 0, "message": "OK", "data": []}`，由 `assert_standard_match_preview_get` 在 `yield` 前填入 SQL Oracle 算出的 `data` 列表，`DataBff.test()` 自动通过 `verify_response()`（`json_tools.diff`）全量比对 10 个字段、排序、空数组 `[]` 与 `null` 值。
   - **错误用例（`code == 2` 与 BFF `code == 400`）**：Excel `预期\|json` 静态固化目标环境只读探针核实后的完整 `{"code": 2, "message": "...", "data": null}` 或 `{"code": 400, "message": "...", "data": null}`，生成器在 `code != 0` 时不覆盖 `case_dict['预期']`，**严禁**写 `expect['message'] = actual['message']` 或在 `yield` 后手写 `assert actual['code'] == ...`（[api-query-oracle.sql](./api-query-oracle.sql) 中 Q4a～Q4d 仅留作人工只读巡检 SQL，脚本不单拆 `repeat`/`read_only` 函数）。

---

## 三、数据准备与清理

1. **造数决策（`代码编写规则.md` §2.1）**：选用 **模块级专用初始化 Workbook（`data/init/竞彩赛事管理基础数据.xlsx`）+ 1 个 `package` 级四段式批量 fixture（`sporttery_competition_base_data`）**作为主方案承载 78/79 条静态正交基线；唯一例外 **TP 16**（`Asia/Shanghai` 8 小时时差窗，1 条）需围绕运行当下数据库上海时刻动态偏移 `now_shanghai ±30m..±180m` 造数，下沉至严格单参专用处理函数 `assert_standard_match_preview_tz_window(case_dict: CaseDict)` 在 `yield` 前批量插入 12 条足球 `s_match` 瞬态行（`911034901～911034912`）并在 `try...finally` 内精确删除（完全对标 `API-003` TP 6，不改服务器系统时钟、不污染静态基线）。
2. **时间防抖与 6 态全量返回策略**：
   - 所有常规过去场次统一置于远过去（`2020-06-01`～`2020-06-15`，TP 1 专用 `2026-01-05 08:05:09` 测前导零），所有常规未来场次统一置于远未来（`2088-06-01`～`2088-06-15`），执行过程中永不跨越 `now` 截点；TP 16 动态窗口最近一场距 `now_shanghai` 留 30 分钟防抖缓冲、最远一场距 `now_shanghai` 3 小时（严格 `< 8h` 稳落 UTC+8 时差窗内）且取自 MySQL `DATE_ADD(UTC_TIMESTAMP(), INTERVAL 8 HOUR)` 避免本机时钟偏差。
   - 凡需单次请求同时返回 6 场比赛的组别（TP 26～30 与 TP 32），均拆分为 **前段 3 场（`2020-06-xx`）+ 后段 3 场（`2088-06-xx`）**，避免单侧超过 5 场被截断漏验。
3. **子号段规划与四表依赖顺序**：为 `MOD-11-03` 统一预留不冲突整数子号段（避开 `MOD-06-03` `88xxxxxx`/`9000xxxx` 与 `MOD-07-02` `9702xxxx`；模块内按接口分段：`API-001` `9110301xx`、`API-002` `911302xx`、`API-003` `9110303xx`、`API-004` `911034xx`/`911034xxx`、`API-005` `911035xx`）：

| 依赖顺序 | Sheet / 物理表 | 首列清理键 | `API-004` 独占号段与正交数据闭环 |
| --- | --- | --- | --- |
| 1 | `m_competition` | `competition_id\|int` | `91103401～91103440`（40 行正交标准赛事：覆盖足球 `91103401`/`91103403～91103435`/`91103437～91103438`、篮球 `91103402`/`91103413`/`91103436`、非足篮网球 `91103439(sport_id=6)` 及 TP 16 动态时差窗专用宿主足球赛事 `91103440`；`short_name_zh` ≤ 10 字符且 `name_zh` ≤ 20 字符满足双唯一索引，其中 `91103401` 五个名称列值互异、`91103405` 含特殊符号与混合大小写空格） |
| 2 | `m_team` | `team_id\|int` | `91103401～91103406`（6 行：足球/篮球标准主客队及特殊字符队名，`name_zh` 与 `short_name_zh`/`bd_team_name`/`jc_name`/`name_en` 互异，满足 `uk_name_zh`/`uk_short_name_zh` 唯一索引；不写入缺失对照 ID `91103498`/`91103499`） |
| 3 | `r_sporttery_basic_data` | `relation_id\|int` | `91103401`（1 行：`source_type=4, sport_id=1, sporttery_league_id=91103400001, manual_competition_id=91103403, version=0`，供 TP 3 与无关系 `91103404` 对照） |
| 4 | `s_match` | `match_id\|int` | 静态基线 `911034001～911034250`（覆盖 39 个静态正交赛事所需全部窗口/排序/置换/空时间/缺失球队/全 39 态/空与未知码/跨运动脏行场景；其中 `911034250` 设 `competition_id=91103497` 指向不存在的标准赛事，供 TP 38 拦截残留比赛校验）；TP 16 动态瞬态赛程占用 `911034901～911034912` 由 generator 随用随清；不含共享表修改 |

4. **清理机制**：**Track A** 由 `sporttery_competition_base_data` 在 `finally` 中严格按 `s_match → r_sporttery_basic_data → m_team → m_competition` 逆序批量 `DB_CONN.delete`；**Track B** 仅 `assert_standard_match_preview_tz_window` 在 `finally` 中按 `{'match_id': created}` 精确删除 `911034901～911034912`（12 条）；实施前先查库确认 `91103401～91103499`、`911034001～911034299`、`911034901～911034912` 及唯一名称键未被占用。

---

## 四、测试点到实施映射（40 个保留测试点 → 79 条独立用例）

> 覆盖对账：下表映射 `TP 1～14`、`TP 16～41` 共 **40** 个测试点（展开 **79** 条用例），连同 §1.3 的 **3** 个暂缓/裁剪测试点（`TP 15`、`TP 42`、`TP 43`），完整追溯 [api-test-plan.md](./api-test-plan.md) 全部 **43** 个测试点（`40 + 3 = 43`）。

| 场景组 / 测试点序号 | 基线赛事（`competition_id`）与核心判据 | `处理数据` 表达式 | 展开条数 |
| --- | --- | --- | --- |
| **A：基本预览、关系解耦与文本边界**<br>TP `1～5` | `91103401`（足球 10 字段+前导零时间）、`91103402`（篮球）、`91103403`/`91103404`（已匹配 vs 未匹配且 `bd_betting_flag=0` 2 行）、`91103405`（特殊字符保真）、`91103406`（阶段/分组/轮次 4 态） | `assert_standard_match_preview_get(case_dict)` | 6 |
| **B：主客队映射、缺失容错与不翻转**<br>TP `6～9` | `91103407`（主/客 `NULL` 对称）、`91103408`（主/客 `m_team` 缺失对称）、`91103409`（双侧无有效球队/空球队集合）与 `91103410`（复用同队且主客互换 2 行）、`91103411`（`bd_matchup_home_team_id != home_team_id` 不翻转） | `assert_standard_match_preview_get(case_dict)` | 5 |
| **C：双段独立 Top 5 窗口与不借额**<br>TP `10～14` | `91103412`（足球 7+7 交叉 ID）、`91103413`（篮球 6+6 交叉 ID）、`91103414`（7+0）、`91103415`（0+7）、`91103416`/`91103417`（2+7 与 7+2 对称 2 行） | `assert_standard_match_preview_get(case_dict)` | 6 |
| **C2：`Asia/Shanghai` UTC+8 动态时差窗**<br>TP `16`（TP `15` 提请暂缓） | `91103440`（动态在 `now_shanghai - 180m..-30m` 与 `+30m..+180m` 各批量插入 6 场未置换足球赛程，验证以 `Asia/Shanghai` 而非 UTC 切分前后各 Top 5 并在 `finally` 精确清理） | `assert_standard_match_preview_tz_window(case_dict)` | 1 |
| **D：同刻截断决胜与置换/空时间过滤**<br>TP `17～21` | `91103418`（前 7 同刻 `matchId DESC` 截后重排）、`91103419`（后 7 同刻 `matchId ASC`）、`91103420`（4+3 前后第 5 席同刻竞争）、`91103421`（`replace_id IS NOT NULL` 排除不占名额）、`91103422`（`match_time IS NULL` 排除不报错） | `assert_standard_match_preview_get(case_dict)` | 5 |
| **E：同运动与异运动数据隔离**<br>TP `22～23` | `91103423` vs `91103424`（同足球不同标准赛事隔离 2 行）、`91103425`（同 `competition_id` 下 `sport_id=2` 脏比赛行隔离 1 行） | `assert_standard_match_preview_get(case_dict)` | 3 |
| **F：全 39 项复合状态与空/未识别兜底**<br>TP `24～32` | `91103426`（`1000～1003`、`1700` 5 场）、`91103427`（`1100～1103` 4 场）、`91103428`（`1200～1206` 3+3 场）、`91103429`（`1300～1306` 3+3 场）、`91103430`（`1400～1406` 3+3 场）、`91103431`（`1500～1506` 3+3 场）、`91103432`（`1600～1606` 3+3 场含 `1600` 半角括号）、`91103433`（`status_id=NULL` 返 `"未知状态"`）、`91103434`（`1004/1204/1701/0/-1/9999` 3+3 场返 `"未知状态"`） | `assert_standard_match_preview_get(case_dict)` | 9 |
| **G：合法空结果**<br>TP `33～34` | `91103435`（足球无比赛）、`91103436`（篮球无比赛）、`91103437`（全部已替换）、`91103438`（全部开赛时间为空） | `assert_standard_match_preview_get(case_dict)` | 4 |
| **H：参数与目标赛事校验（`code=2`）**<br>TP `35～40` | `sportId` 省略/空/纯空白（3 行）；`sportId=0/-1/3/6/8/13/14/99`（8 行）；`manualCompetitionId` 省略/空/纯空白/`0`/`-1`/`-2147483648` 分别配 `sportId=1/2`（12 行）；目标赛事不存在 `91103498`/`2147483647`/残留孤儿 `91103497` 配 `1/2`（4 行）；足篮双向与 `91103439(sport_id=6)` 运动不匹配（4 行）；双缺与双非法（2 行） | `assert_standard_match_preview_get(case_dict)` | 33 |
| **I：类型绑定与 `int32` 溢出（`code=400`）**<br>TP `41` | `sportId` 传 `'abc'`/`'1.5'`/`'2147483648'`（3 行）与 `manualCompetitionId` 传 `'abc'`/`'10.5'`/`'2147483648'`/`'-2147483649'`（4 行），经 BFF 验证 HTTP `200`、`code=400`、`data=null` | `assert_standard_match_preview_get(case_dict)` | 7 |

---

## 五、Excel、脚本与执行

### 5.1 Excel 用例工作簿设计（`data/data-bff/接口测试用例_查询标准赛事比赛预览.xlsx`）

1. **`接口路径`**（2 行）：`查询标准赛事比赛预览` → `/data-backend/relations/sporttery/competition/match-preview`
2. **`查询标准赛事比赛预览`**（79 行数据）：表头为 `测试内容`、`处理数据`、`请求方式`、`是否登录`、`用户名`、`密码`、`预期\|json`、`描述`；`请求方式` 全填 `GET`；`是否登录`/`用户名`/`密码` 三列统一留空复用默认全权限账号；成功用例 `预期\|json` 填骨架 `{"code": 0, "message": "OK", "data": []}`，失败用例静态固化目标环境探针核实后的完整 `code=2` 或 BFF `code=400` JSON。
3. **`查询标准赛事比赛预览-参数`**（79 行数据）：表头严格仅含真实请求参数列 + 最右侧无表头对齐编号列 `''`（防双参数同时省略的 TP 40 行触发 `common/data.py` L960 整行空值截断）：
   `sportId`、`manualCompetitionId`、`''`
   - **直接填固定整数主键、零 `set_param` 包装函数的设计说明**：所有 `m_competition` 基线主键均为固定整数（`91103401～91103440`），参数表直接填入真实整数 ID（零自然键字符串反查）；同时不加 `\|int` 后缀——HTTP GET query 在 `httpx` 中本质为字符串，单元格 `'1'`/`'91103401'` 发出的 `?sportId=1&manualCompetitionId=91103401` 与整型完全一致，同时单元格 `'null'` 转 `None` 发 `?key=`（空串）、空白单元格 `''` 由主函数弹出（省略参数）、`'   '` 经 `xlsxwriter`/`pylightxl` 原样保留空白发 `?key=+++`（触发 BFF `TrimRequestWrapper`）、`'abc'`/`'1.5'`/`'2147483648'` 直接驱动 TP 41 绑定错误，**彻底免除 `set_param` 中间函数**。

### 5.2 Python 测试脚本设计（`test_get_standard_match_preview.py` · 3 函数、逻辑行 ≤ 90 行，0 `set_param`、0 函数传 `data_bff`）

| # | 完整函数签名 | 职责 | 覆盖数 |
| --- | --- | --- | --- |
| 1 | `assert_standard_match_preview_get(case_dict: CaseDict)` | **主处理函数（严格单参）**：弹出留空 `''` 参数（保留 `None` 发 `?key=` 与 `'   '` 发空白）；`code == 0` 时转整数查询 Q1 校验标准赛事存在且同运动，取 MySQL `DATE_ADD(UTC_TIMESTAMP(), INTERVAL 8 HOUR)`（`Asia/Shanghai` 时刻）执行 Q2 双段 Top 5 `UNION ALL` 查询（含 `LEFT JOIN toto_dict` 状态映射与 `ORDER BY matchTime ASC, matchId ASC`）并将结果写入 `case_dict['预期']['data']`；`code != 0` 直接交由框架核验静态预期 | **78 条** |
| 2 | `assert_standard_match_preview_tz_window(case_dict: CaseDict)` | **TP 16 专用动态时差窗生命周期（严格单参）**：取数据库 `now_shanghai`，在 `now_shanghai - 180m..-30m` 与 `+30m..+180m`（跨越 UTC 8h 时差窗）批量插入 12 条未置换足球 `s_match`（`911034901～911034912`）至宿主赛事 `91103440`，在 `try:` 中 `yield from assert_standard_match_preview_get(case_dict)`，`finally:` 中按 `{'match_id': created}` 精确删除 | **1 条** |
| 3 | `test_get_standard_match_preview(data_bff: DataBff, sporttery_competition_base_data, case_dict: CaseDict)` | **严格 1 行 Pytest 入口**：`data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))` | 全部 **79 条** |

- **执行策略**：全部 79 条用例支持 `-k` 任意单条独立执行（自动触发 `package` 级 `sporttery_competition_base_data` 安装与清理）；禁止并行执行，统一串行执行并核对与同包兄弟接口共存零冲突。

---

## 六、实施前门禁和验证

1. **只读环境前置预检**：
   - 核实测试库中 `91103401～91103499`（`m_competition`/`m_team`/`r_sporttery_basic_data`）、`911034001～911034299` 与 `911034901～911034912`（`s_match`）及拟用唯一名称键未被占用；
   - 执行 [api-query-oracle.sql](./api-query-oracle.sql) Q3 核实 `toto_dict` `s_match_status` 精确 39 项且 `1600` 为半角括号，并对 Q1/Q2/Q4a～Q4d 执行 `EXPLAIN` 验证语法与索引使用；
   - 对 TP 35～41 执行只读 HTTP 探针，记录并静态固化目标环境返回的精确 `code=2` 与 BFF `code=400` 完整 `message` 至 Excel `预期\|json`（严禁在脚本动态修改预期）。
2. **静态语法与 AST 审计**：
   - 执行 `python -m py_compile` 检查 `test_get_standard_match_preview.py` 与 `conftest.py`；
   - 运行 `audit_test_module.py --api-type auto` 校验 `query` 门禁（顶层函数 `3 <= 5`、逻辑行 `<= 90 <= 160`、处理函数 `2 <= 4`、0 `set_param`、0 函数传 `data_bff`、`test_` 严格 1 行、SQL 无禁用函数/标量子查询/顶层 `WHERE`/`ORDER BY`/`LIMIT`、无 `>10` 键字面量字典、无动态回填 `message`、同目录仅 1 个 `data/init` fixture），要求输出 `=== AUDIT PASSED (query) ===`。
3. **Excel 三重读回校验**：
   - 必须使用 `xlsxwriter` 生成/更新 `data/init/竞彩赛事管理基础数据.xlsx` 与 `data/data-bff/接口测试用例_查询标准赛事比赛预览.xlsx`；
   - 依次经 Microsoft Excel 实际打开、`pylightxl` 读取及项目 `api_test_data()` 读取，重点核对 79 行对齐、`'   '` 空格保留、`'null'` 转 `None` 及 TP 40 全空参数行不被 L960 截断。
4. **执行与收尾核查**：
   - `pytest --collect-only` 确认精确收集 79 项；
   - 连续两轮串行执行 `pytest -v testsuites/data-bff/sporttery_competition/test_get_standard_match_preview.py` 及代表性 `-k` 单条独立运行；
   - 跑后查核 4 张表 `API-004` 号段零残留、`git diff` 无临时脚本残留，并按 `代码编写规则.md` §10.1 输出规范符合性审核结论。
