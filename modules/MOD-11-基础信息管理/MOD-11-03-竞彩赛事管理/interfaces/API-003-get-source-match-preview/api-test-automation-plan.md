# 竞彩赛程预览查询接口自动化实施方案

> API-003：`GET /data-backend/relations/sporttery/competition/source-matches`（内部 `GET /relations/sporttery/competition/source-matches` · `listSourceMatches_1`）  
> 方案状态：`awaiting-review`（待用户审阅确认后进入实施）  
> 独立 SQL Oracle：[api-query-oracle.sql](./api-query-oracle.sql)（Q1～Q5 平铺只读短查询）

## 一、范围和依据

### 1.1 上游依据与单接口职责边界

输入为已完成的 [35 条接口测试方案](./api-test-plan.md)、[API-003 接口分析](./interface-analysis.md)、[接口问题确认清单](./clarification-questions.md)、[DC-003 竞彩赛程预览](../../preanalysis/data-closures/DC-003-竞彩赛程预览.md)、[FC-003 双预览和比赛状态](../../preanalysis/context-cards/FC-003-双预览和比赛状态.md)、[模块问题清单](../../preanalysis/03-clarification-questions.md)（`Q-001`、`Q-005`、`Q-008` 已闭合），以及测试工程规范与 `liuyi` / 竞彩标杆（[AGENTS.md](../../../../../../test-league-platform/AGENTS.md)、[代码编写规则.md](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)、[common/api.py](../../../../../../test-league-platform/common/api.py)、[common/data.py](../../../../../../test-league-platform/common/data.py)、[sporttery_match_monitoring/conftest.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/conftest.py)、[test_get_sporttery_match_monitor.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_monitor.py)、[test_get_sporttery_match_remarks.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_remarks.py)、[test_get_alert_list.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/test_get_alert_list.py)）。表字段、可空性与索引均基于 2026-12-02 已缓存的 `db_inspect.py` 实库元数据核对（`test2_newgoal` 的 6 张 `sporttery_*` 表、`r_sporttery_basic_data` 与 `s_match`，本设计阶段未连接在线数据库）。

按“单接口极简 `liuyi` 查询架构”划清实施边界，将 **35 个测试点追溯映射为 33 个纳入黑盒自动化（展开为 58 条独立 Excel 用例）+ 2 个（TP 7、TP 35）裁剪**：
- **核心覆盖范围**：足球/篮球双分表路由与对称验证、前后双段独立 Top 5 窗口与不借额、`Asia/Shanghai` 8 小时时差窗、截断点同刻 `match_id` 决胜与跨段反序按 `matchTime ASC, matchId ASC` 合并、排除 `match_time IS NULL`、合法无赛程返回 `data=[]`、全量 `sell_status` 与 `business_date` 不过滤、独立于 `s_match`（含 `replace_id IS NOT NULL`）及匹配关系、同运动跨联赛及 `league_id IS NULL` 隔离、同数值 ID 跨运动双分表隔离、主客队名 `team_full_name` 优先/空或纯空格回退 `team_name`/双空或缺失返回 `null`、`if_change` 不翻转、`leagueName`/`matchNo` 可空、`int64` 精度、来源不存在/物理删除残留拒查/双向跨运动错配、参数缺失/空串/排除枚举/非正整数拦截，以及参数类型或整型溢出统一返回 `code=2`（`"参数格式不正确: <参数名>"`）。

### 1.2 目标文件清单（相对于 `tests/test-league-platform/`）

> 注：本表规划下游 `api-test-implementation` 阶段的目标落盘路径；当前 `api-test-automation-design` 阶段不在 `tests/test-league-platform/` 创建或修改任何文件。

| 目标文件路径 | 动作 | 职责说明 |
| --- | --- | --- |
| `data/init/竞彩赛事管理基础数据.xlsx` | **新建（或与同模块共享合并）** | 承载 `MOD-11-03` 共享静态基线；`API-003` 独占号段 `911030301～911030399` 与 `3110303001～3110303099`，共 9 张表按依赖顺序初始化，与 `MOD-06-03`（`880000001～900000004504`）、`MOD-07-02`（`97020001～97020299`）及同模块其他接口严格隔离 |
| `testsuites/data-bff/sporttery_competition/conftest.py` | **新建（或同模块共用）** | 18～23 行标准四段式 `package` 级 fixture `sporttery_competition_base_data`，按 `excel.file.ws_names` 通用批量插入并逆序批量删除，0 私有 helper、0 表级分支、0 账号/权限写入 |
| `data/data-bff/接口测试用例_查询竞彩赛程预览.xlsx` | **新建（58 条）** | 标准 3-Sheet 结构（`接口路径`、`查询竞彩赛程预览`、`查询竞彩赛程预览-参数`）；账号三列默认全留空复用默认全权限账号；0 非契约控制列、0 中间包装函数 |
| `testsuites/data-bff/sporttery_competition/test_get_sporttery_source_match_preview.py` | **新建（Python 逻辑行 ≤ 85 行）** | 3 个顶层函数（2 个严格单参业务处理函数 + 严格 1 行 `test_get_sporttery_source_match_preview` 入口，**0 函数传 `data_bff`、0 处 `data_bff.session`**），0 私有微函数，全部满足 `audit_test_module.py` `query` 门禁（≤ 5 函数、≤ 160 行、≤ 4 处理函数） |

### 1.3 裁剪项、已知偏差说明与环境前置

- **提请确认裁剪项（TP 7：`match_time == now` 精确截点相等归属）**：`SportteryCompetitionService.listSourceMatches` 直接调用 `LocalDateTime.now(ZoneId.of("Asia/Shanghai"))`（未注入可控 `Clock` 且包含纳秒精度），而 MySQL `sporttery_*_match.match_time` 列为 `DATETIME(0)`（秒级）。黑盒 HTTP 请求经网络与代理转发无法确定性命中最细到纳秒的 `match_time == now` 瞬间（毫秒级偏前或偏后均会导致前/后段归属偶发翻转）。遵循严禁 `pytest.skip` 与零脆弱时间断言铁律，提请确认从黑盒 pytest 套件裁剪 TP 7，保留其业务契约地位并转由后端可控 `Clock` 单元测试验证；黑盒层通过 TP 6（上海时区 8 小时窗口）与 TP 1/2/8/9（双段各自截断与同刻决胜）验证稳定可观测行为。
- **已确认裁剪项（TP 35：无状态 GET 连续重复调用与只读快照样板）**：本接口为纯只读无状态 `SELECT` 查询（无缓存刷新、无懒初始化写库、无有状态游标）；常规每条用例均与独立 DB SQL Oracle 全量比对且回归固定连续两轮串行执行；按 `liuyi` 最简原则直接裁掉 `assert_source_match_repeat(case_dict, data_bff)` 且不单拆 `assert_source_match_read_only`，全脚本收敛为 **3 函数、0 函数传 `data_bff`、0 处手写 `data_bff.session`**（`ProxyController.mirrorRestGet` 无 `@OperationLog` 且纯只读已静态核实）。
- **已知实现偏差说明与未纳入实现观察**：经逐项对照第 13 轮 PRD、模块用户确认（`Q-001`/`Q-005`/`Q-008`）、既有通用设计与 OpenAPI，**本接口当前静态实现未发现违背需求或既有通用设计的实现偏差**（`matchTime` 输出 `"yyyy-MM-dd HH:mm:ss"` 属平台 `CommonConfigBeans` 既有通用设计，且与 `DB_CONN` 自动字符串转换天然对齐）。源码私有错误文案、多参数校验先后顺序、`firstNonBlank` 对 `\u3000`/`\u00A0` 与不裁剪的细节、`leagueName` 空串/纯空白透传及 BFF `TrimRequestWrapper` GET 空格观察均保持隔离于 [api-test-plan.md](./api-test-plan.md) 第四节，不写入本自动化预期或 `pytest.skip` 桩用例。
- **实施前环境前置（4 项）**：
  1. 实施前查重目标库 `test2_newgoal`，确认号段 `911030301～911030399`、`9110303901～9110303912` 及 `3110303001～3110303099` 未被存量或并行接口占用；
  2. 确认目标环境已存在权限 `#148`（`jcxxgl:jcssgl:query`）且根级默认测试账号已绑定该权限（不在业务 `conftest.py` 造账号或增删权限）；
  3. 核验目标测试环境 `data-backend` 容器与 MySQL 服务器系统时钟均对齐 `Asia/Shanghai`（时钟偏差 < 1 分钟，确保 TP 6 `±30m..±180m` 动态窗口稳定不抖动）；
  4. 实施前在测试环境对 TP 24～34 执行只读复核，TP 33～34 已按 2026-12-21 全局 `MethodArgumentTypeMismatchException` 实测统一口径固化 `{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}` 至 Excel `预期\|json`（严禁在 Python 中动态改写预期 `message`）。

---

## 二、独立预期与核验口径

1. **SQL Oracle（[api-query-oracle.sql](./api-query-oracle.sql)）与 Python 职责分工**：
   - **纯净顶层基干常量（零 `WHERE`/`ORDER BY`/`LIMIT`）**：脚本顶层按 `FOOTBALL_BASE_SQL`、`BASKETBALL_BASE_SQL` 定义平铺 `SELECT ... FROM ... JOIN ... LEFT JOIN ...`（不内嵌任何 `WHERE`、`ORDER BY`、`LIMIT`，严格通过 `audit_test_module.py` 常量检查）；
   - **Q1 / Q4 / Q2 / Q3 独立查询与动态组装**：`assert_source_match_get(case_dict: CaseDict)` 在 `code == 0` 时，先通过 Q4（`SELECT DATE_ADD(UTC_TIMESTAMP(), INTERVAL 8 HOUR)`）获取上海当前时间截点，再根据 `sportId`（`1` 足球 / `2` 篮球）在函数内以对应基干 SQL 拼出 Q2/Q3 双段 Top 5 `UNION ALL` + 外层 `ORDER BY matchTime ASC, matchId ASC`；
   - **纯 SQL 完成字段映射、回退与全局排序**：队名回退通过 `CASE WHEN TRIM(h.team_full_name) != '' THEN h.team_full_name WHEN TRIM(h.team_name) != '' THEN h.team_name ELSE NULL END` 直接在 SQL 产出 `homeTeamName`/`awayTeamName`（零 `COALESCE`/`NULLIF`/`JSON_OBJECT`/`REGEXP`，零标量子查询与 `) AS` 误判）；`matchTime` 由 `DB_CONN` 自动转为 `"yyyy-MM-dd HH:mm:ss"` 字符串；`matchId` 保留 64 位整数 `int`；排序 100% 交由 MySQL `ORDER BY` 完成，严禁 Python `sorted(..., key=...)` 或 `>10` 键字面量字典搬运；
   - **独立存在性辅助核对**：Q1 可用于自动化调试与断言自洽核验（确认正交基线 `league_id` 仅在目标运动表存在）。
2. **全量 JSON 比对交由 `DataBff.test()`**：
   - **成功用例（`code == 0`，TP 1～6、8～23）**：Excel `预期\|json` 统一放置骨架 `{"code": 0, "message": "OK", "data": []}`，由 `assert_source_match_get`（或 `assert_source_match_tz_window`）在 `yield` 前写入独立查询结果列表 `data`，随后由 `DataBff.test()` 经 `verify_response()`（`json_tools.diff`）全量比对顶层结构（无 `meta`）、`code`/`message`、数组长度、顺序、6 个字段键名、可空 `null` 与空数组 `[]`；
   - **失败用例（`code == 2` TP 24～34）**：Excel `预期\|json` 直接静态固化完整 JSON（其中 TP 33～34 对齐 2026-12-21 全局统一口径 `{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`），**严禁**在生成器中写 `expect['message'] = actual['message']`，也**严禁**在 `yield` 后手写 `assert actual['code'] == ...`；若后续运行因具体未约定错误文案差异失败，仅记录对比结果并与用户确认后静态更新 Excel，绝不在代码中绕过比对（[api-query-oracle.sql](./api-query-oracle.sql) 中 Q5a～Q5d 仅留作人工只读巡检 SQL，脚本不单拆 `repeat`/`read_only` 函数）。

---

## 三、数据准备与清理

1. **造数决策（`代码编写规则.md` §2.1）**：
   - 选用**模块级共享静态初始化 Workbook（`data/init/竞彩赛事管理基础数据.xlsx`）+ 1 个 `package` 级四段式批量 fixture（`sporttery_competition_base_data`）**作为主方案，承载全部静态正交基线（57/58 条用例零单用例写库、零 `finally` 还原负担）；
   - 唯一例外 **TP 6**（`Asia/Shanghai` 8 小时时差窗，1 条）需围绕运行当下上海时刻动态偏移 `now_shanghai ±30m..±180m` 造数，下沉至专用业务处理函数 `assert_source_match_tz_window(case_dict: CaseDict)` 在 `yield` 前批量插入 12 条足球赛程并在 `try...finally` 内按主键精确删除，不污染共享静态基线。
2. **主键号段规划与 9 张表正交基线设计**：
   - **号段分配**：常规静态基线占用 `911030301～911030399`（整数兼容 `INT`/`BIGINT`）；超 `int32` 上限测试点（TP 23）占用 `3110303001～3110303099`（`> 2147483647` 合法 `BIGINT`）；TP 6 动态时差窗瞬态赛程占用 `9110303901～9110303912`；
   - **防时间漂移**：静态过去赛程统一固定在 `2024-06-01～2024-06-07`，静态未来赛程统一固定在 `2088-06-01～2088-06-07`，与当前时刻彻底隔离，连续两轮执行或跨日运行均零窗口边界抖动；

| 依赖顺序 | Sheet / 物理表 | 首列清理键 | `API-003` 独占号段与正交基线数据 |
| --- | --- | --- | --- |
| 1 | `m_competition` | `competition_id\|int` | `911030301～911030302`（足球/篮球标准赛事各 1 条，补齐 `name_zh`/`short_name_zh`/默认状态等 `NOT NULL` 列，供 TP 15 关系与 `s_match` 关联） |
| 2 | `s_match` | `match_id\|int` | `911030301～911030304`（含正常 `s_match` 与 `replace_id = 911030301` 已替换 `s_match`，与来源 `match_id` 数值不同，验证 TP 15 不按 `replace_id` 过滤且返回官方 `matchId`） |
| 3 | `sporttery_football_league` | `league_id\|int` | 常规号段 `911030301～911030308`（超 5 截断、前不足后超、仅过去、同刻决胜+空时间混存、无赛程、全空时间、全 `sell_status`/匹配/非过滤属性、`league_name=NULL` + `league_full_name` 非空、`L_B` 隔离对照、`league_id=911030388` 同 ID 隔离、TP 6 宿主联赛 `911030309`）+ `int64` 号段 `3110303001`（TP 23）；刻意留空 `911030398`（未建联赛）与 `911030399`（已删模拟：无联赛行但有赛程/关系） |
| 4 | `sporttery_basketball_league` | `league_id\|int` | 对称号段 `911030311～911030318` + 同 ID 隔离 `911030388`（`league_name` 与足球不同）+ `int64` 号段 `3110303002`（TP 23）；同样留空 `911030398` 与 `911030399` |
| 5 | `sporttery_football_team` | `team_id\|int` | `911030301～911030310` + 同 ID 隔离 `911030388`/`911030389`（仅足球队名）；含全称+简称均有效、`NULL`+简称、`""`+简称、`'   '`+简称、全称+`""`、双 `NULL`、`""`+`'   '`（全称 ≤ 100 字符、简称 ≤ 50 字符）；刻意保留 `911030371` 仅存在于篮球球队表（验证 TP 20 不跨表取名） |
| 6 | `sporttery_basketball_team` | `team_id\|int` | 对称 `911030321～911030330` + 同 ID 隔离 `911030388`/`911030389`（与足球队名不同）+ `911030371`（仅存篮球表，供足球 TP 20 跨表缺失对照）+ `911030372`（仅存足球表对照） |
| 7 | `sporttery_football_match` | `match_id\|int` | `911030301～911030369` + `3110303001～3110303004`：覆盖 7 过去+7 未来反序 ID、2 过去+8 未来、仅 6 过去、同刻 4 选 2 决胜（前大 ID/后小 ID）、`match_time='null'` 混存与全空时间、全 `sell_status`（`0`/`1`/`2`/`3`/`4`/`'null'`）与 `business_date`（历史/当日/未来/`'null'`）、关联 `s_match_id`（`NULL`/正常/`replace_id` 非空）、`league_id='null'` 孤立行、同 ID 跨运动对照、队名 4 组真值表、`team_id='null'`/缺队/异运动 ID、`if_change` `0`/`1`/`'null'`、`match_no='null'`，以及归属已删模拟 `911030399` 的残留赛程 |
| 8 | `sporttery_basketball_match` | `match_id\|int` | 对称号段 `911030371～911030439` + `3110303011～3110303014`：覆盖篮球全部对称样本（8 过去+2 未来、仅 6 未来、同刻 4 选 2、全空时间、全 `sell_status`、同 ID 跨运动对照、篮球队名真值表、缺队、`if_change`、`leagueName`/`matchNo` 可空、残留赛程 `911030399` 等） |
| 9 | `r_sporttery_basic_data` | `relation_id\|int` | `911030301～911030304`：`source_type=4` 已匹配联赛对照记录（TP 15）及已删模拟来源 `911030399` 残留关系记录（TP 25） |

   - **Workbook 编码注意**：可空整型、日期或时间单元格填 `'null'`（框架转为 `None` 入库 `NULL`，避免 `''` 触发 MySQL 类型错误）；`VARCHAR` 空串留空 `''`；TP 18/19 纯 ASCII 空格 `'   '` 必须通过 `xlsxwriter.write_string()` 写入并在三重读回门禁核对未被 Excel 吞掉空白；所有团队/联赛名称长度严守实库 `varchar(50)`/`varchar(100)` 约束。
3. **四段式 `conftest.py` 与双轨清理**：
   - **Track A**：`testsuites/data-bff/sporttery_competition/conftest.py` 定义 18～23 行标准 `package` 级 fixture `sporttery_competition_base_data`（直接对标 `sporttery_monitoring_base_data`：读取 `data/init/竞彩赛事管理基础数据.xlsx` → 按 `excel.file.ws_names` 顺序 `DB_CONN.insert(sheet, rows)` 并记录首列清理键 → `yield` → 逆序 `DB_CONN.delete(sheet, created[sheet])`）；
   - **Track B**：仅 `assert_source_match_tz_window` 在 `try...finally` 内按 `{'match_id': created}` 精确删除其临时写入的 `9110303901～9110303912`（12 条足球赛程），其余 57 条用例纯只读零清理。

---

## 四、测试点到实施映射（35 个测试点 → 33 个纳入 / 58 条独立用例，2 个裁剪）

| 场景组 / 测试点序号 | 隔离基线与核心判据 | `处理数据` 表达式 | 展开条数 |
| --- | --- | --- | --- |
| **A：双段窗口与不借额边界**<br>TP `1～5` | 足球 7+7（反序 ID）、篮球 7+7（反序 ID）、前 2 后 8、前 8 后 2、仅过去 6 场（足球）与仅未来 6 场（篮球），验证各自独立 Top 5、不借额与 `matchTime ASC, matchId ASC` | `assert_source_match_get(case_dict)` | 6 |
| **B：时区截点与相等边界**<br>TP `6`（TP `7` 提请裁剪） | TP 6 在 `now_shanghai` 前/后 `30m～180m`（UTC+8 时差窗内）各批量造 6 场足球赛程，校验归属与 Top 5；TP 7（`match_time == now`）提请确认裁剪转后端可控 `Clock` 单元测试 | `assert_source_match_tz_window(case_dict)` | 1 |
| **C：同刻决胜与空时间排除**<br>TP `8～10` | 足球/篮球前段同刻 4 选 2（留大 `match_id`）与后段同刻 4 选 2（留小 `match_id`）后升序合并（2 条）；足球/篮球混合 `match_time IS NULL` 仅排除空时间行（2 条） | `assert_source_match_get(case_dict)` | 4 |
| **D：合法无赛程空数组**<br>TP `11～13` | 足球/篮球已建联赛无任何赛程返回 `data=[]`（2 条）；足球/篮球已建联赛下全部赛程 `match_time IS NULL` 返回 `data=[]`（2 条） | `assert_source_match_get(case_dict)` | 4 |
| **E：非过滤状态与来源域隔离**<br>TP `14～15` | 足球/篮球全量 `sell_status`（`0`/`1`/`2`/`3`/`4`/`NULL`）与多态 `business_date` 不过滤（2 条）；足球/篮球独立于 `r_sporttery_basic_data` 匹配状态与 `s_match_id`（含 `replace_id IS NOT NULL`）且返回官方 `matchId`（2 条） | `assert_source_match_get(case_dict)` | 4 |
| **F：查询范围与双分表隔离**<br>TP `16～17` | 足球/篮球仅返回目标 `league_id` 排除 `L_B` 与 `league_id IS NULL`（2 条）；相同数值 `league_id=911030388` 与 `team_id=911030388`/`911030389` 在足球/篮球表互不串表（2 条） | `assert_source_match_get(case_dict)` | 4 |
| **G：队名回退、缺失、方向与字段精度**<br>TP `18～23` | 足球/篮球主客队名回退真值表（2 条）；`team_id` 为 `NULL`/缺队/仅存异运动队表返回 `null` 且保留赛程（2 条）；`if_change` `0`/`1`/`NULL` 主客队名不翻转（2 条）；`league_name=NULL` 不回退全称与 `match_no=NULL`（2 条）；`>2147483647` `int64` `sportteryLeagueId`/`matchId` 无截断（2 条） | `assert_source_match_get(case_dict)` | 10 |
| **H：来源存在性与跨运动错配**<br>TP `24～26` | 足球/篮球不存在来源 `911030398` 拒查（2 条）；已删模拟来源 `911030399` 含残留赛程/关系拒查（2 条）；双向跨运动 `sportId` 与 `sportteryLeagueId` 错配拒查（2 条），均断言静态 `code=2`、`data=null` | `assert_source_match_get(case_dict)` | 6 |
| **I：必填与取值范围校验**<br>TP `27～32` | `sportId` 省略留空与传 `'null'`（发 `sportId=`）（2 条）；`sportteryLeagueId` 省略留空与传 `'null'`（2 条）；双必填同时省略全空行（1 条）；`sportId` 排除枚举 `6`/`13`/`14`（3 条）及 `0`/`-1`/`3`（3 条）；`sportteryLeagueId` `0`/`-1`（2 条） | `assert_source_match_get(case_dict)` | 13 |
| **J：参数类型与整型溢出绑定错误**<br>TP `33～34` | `sportId` 传 `'abc'`/`'1.5'`/`'2147483648'`（3 条）；`sportteryLeagueId` 传 `'abc'`/`'100.5'`/`'9223372036854775808'`（3 条），静态固化 `{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}` | `assert_source_match_get(case_dict)` | 6 |

> 注：TP 7（`match_time == now` 精确截点，转后端可控时钟单测）与 TP 35（无状态 GET 连查/只读样板）见第 1.3 节裁剪，TP 1～35 全量测试点已完整追溯。

---

## 五、Excel、脚本与执行

### 5.1 Excel 用例工作簿设计（`data/data-bff/接口测试用例_查询竞彩赛程预览.xlsx`）

1. **`接口路径`**：`查询竞彩赛程预览` → `/data-backend/relations/sporttery/competition/source-matches`（`GET`）。
2. **`查询竞彩赛程预览`**（58 行）：表头为 `测试内容`、`处理数据`、`请求方式`、`是否登录`、`用户名`、`密码`、`预期\|json`、`描述`；全部 58 行 `是否登录`/`用户名`/`密码` 三列留空复用默认全权限账号；TP 1～6、8～23 共 33 行 `预期\|json` 放骨架 `{"code": 0, "message": "OK", "data": []}`；TP 24～34 共 25 行直接静态固化完整 `code=2` JSON（含 TP 33～34 统一参数格式错误）。
3. **`查询竞彩赛程预览-参数`**（58 行）：表头严格仅含真实接口参数列 + 最右侧无表头对齐编号列 `''`（规避 TP 29 全空参数行触发 `Excel.__get_data` L960 截断）：
   `sportId`、`sportteryLeagueId`、`''`。
   - **默认字符串列免去 `\|int` 与 `set_param`**：HTTP GET Query 在 `httpx` 中天然为字符串，默认不加 `\|int` 即可由数据直接区分 4 类输入：合法/边界整数（如 `'1'`、`'3110303001'`）、留空单元格 `''`（由 `assert_source_match_get` 弹键省略，覆盖 TP 27～29 缺参）、`'null'`（框架转为 `None`，`httpx` 编码为 `?sportId=`/`?sportteryLeagueId=` 触发空串绑定，覆盖 TP 27～28 空串）、非整数/小数/溢出串（`'abc'`/`'1.5'`/`'9223372036854775808'`，其中 19 位溢出串写入时须用 `xlsxwriter.write_string()` 防 Excel 转为 float 丢失末位精度），**彻底省去 `set_param` 中间函数**。

### 5.2 Python 测试脚本设计（`test_get_sporttery_source_match_preview.py` · 3 函数、≤ 85 逻辑行，0 函数传 `data_bff`）

| # | 完整函数签名 | 职责 | 覆盖数 |
| --- | --- | --- | --- |
| 1 | `assert_source_match_get(case_dict: CaseDict)` | **主处理函数（严格单参）**：弹出留空 `''` 参数（保留 `None` 以发出 `key=` 空串）；`code == 0` 时通过 Q4 取 `now_shanghai`，按 `sportId` 选择 `FOOTBALL_BASE_SQL` 或 `BASKETBALL_BASE_SQL` 并在函数内拼接 Q2/Q3 双段 Top 5 `UNION ALL` + `ORDER BY matchTime ASC, matchId ASC`，将独立查出的列表写入 `case_dict['预期']['data']`；`code != 0` 直接交由框架比对静态预期 JSON | **57 条** |
| 2 | `assert_source_match_tz_window(case_dict: CaseDict)` | **TP 6 专用动态时差窗生命周期（严格单参）**：用 Q4 取得 `now_shanghai`，在 `now_shanghai - 180m..-30m` 与 `+30m..+180m`（跨越 UTC 8h 窗口）批量插入 12 条足球赛程（`9110303901～9110303912`），在 `try:` 中 `yield from assert_source_match_get(case_dict)`，`finally:` 中按 `{'match_id': created}` 精确删除 | **1 条** |
| 3 | `test_get_sporttery_source_match_preview(data_bff: DataBff, sporttery_competition_base_data, case_dict: CaseDict)` | **严格 1 行 Pytest 入口**：`data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))` | 全部 **58 条** |

- **执行策略**：所有 58 条用例支持 `-k` 任意单条独立执行（自动触发 `package` 级 `sporttery_competition_base_data`）；统一串行运行，禁止并发，且支持与 `MOD-11-03` 其他接口同包回归。

---

## 六、实施前门禁和验证

1. **只读环境前置预检**：
   - 检查 `test2_newgoal` 中号段 `911030301～911030399`、`9110303901～9110303912`、`3110303001～3110303099` 未被占用；
   - 核实目标环境 `#148` 权限存在且默认全权限测试账号可用，`data-backend` 与 MySQL 时钟均对齐 `Asia/Shanghai`；
   - 对 TP 24～34 执行只读 HTTP 探针获取静态 `message` 文案并固化至 Excel，同时在测试库对 `api-query-oracle.sql` Q1～Q5 执行 `EXPLAIN` 确认无语法错误。
2. **静态语法与规范审计**：
   - `python -m py_compile` 检查 `test_get_sporttery_source_match_preview.py` 与 `conftest.py`；
   - 运行 `audit_test_module.py --api-type auto`（自动识别 `query`：总函数 `3 <= 5`、逻辑行 `<= 85 <= 160`、处理函数 `2 <= 4`、0 函数传 `data_bff`、`test_` 严格 1 行、SQL 无禁用函数/标量子查询/顶层 `WHERE`/`ORDER BY`/`LIMIT`、无动态改 `message`、无无用 `data_bff` 与 `restore`、参数表无非契约列且行数一致、同目录仅 1 个 `data/init` fixture），要求输出 `=== AUDIT PASSED (query) ===`。
3. **Excel 三重读回校验**：
   - 确认 `data/init/竞彩赛事管理基础数据.xlsx` 与 `data/data-bff/接口测试用例_查询竞彩赛程预览.xlsx` 均由 `xlsxwriter` 生成；
   - 依次经 Microsoft Excel 实际打开、`pylightxl` 读取与 `api_test_data()` 读取，专项核对：主表与参数表 58 行对齐、`'null'`→`None`、TP 29 全空参数行未提前截断、TP 18/19 `'   '` 纯空格未被吞掉、TP 34 `'9223372036854775808'` 保持字符串未浮点失真。
4. **收集、执行与零残留验证**：
   - `pytest --collect-only` 确认精确收集到 58 项用例；
   - 连续两轮串行执行 `pytest -v testsuites/data-bff/sporttery_competition/test_get_sporttery_source_match_preview.py` 与代表性 `-k` 单条执行（覆盖 TP 1/6/18/23/29）；
   - 跑后查核目标 9 张表 `911030301～911030399`、`9110303901～9110303912`、`3110303001～3110303099` 零残留，`git diff` 无临时脚本残留，并按 `代码编写规则.md` §10.1 输出规范审核结论。

**交付状态**：`awaiting-review`（本阶段仅产出独立 SQL Oracle 与极简自动化实施方案，尚未进入 `api-test-implementation`，未生成测试仓脚本/Excel，亦未执行真实接口或查写线上库；请审阅确认方案与 TP 7 裁剪项后决定是否启动实施）。
