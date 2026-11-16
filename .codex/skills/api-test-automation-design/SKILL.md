---
name: api-test-automation-design
description: 为已审核的 API 测试方案设计独立 SQL oracle 与极简自动化实施方案。严格遵循“数据区分场景、函数定义执行生命周期、动态预期交由框架比对、静态闭包收敛至初始化 Workbook”原则。只产出设计，不写业务代码或造数。
---

# 接口自动化设计（`liuyi` 极简预期驱动架构）

> **适用边界**：默认面向 `data-bff` 等业务接口（HTTP + MySQL 验证）；若涉及 `data-collection`（`MockAPI` + Redis 时间戳）或 `data-computation`（跨表预处理/积分计算），沿用本框架引擎与 `compare_result` / `backup_to_table` / `recovery_from_table` 机制并单列 Mock 与 Redis 规划。

## 1. 核心设计铁律（最高优先级）

在设计任何接口的自动化方案前，必须无条件执行以下五条铁律：

1. **数据区分场景，按接口类型与执行生命周期收敛函数（严禁按测试点拆函数）**
   - 不同测试点（如当前用户 vs 其他用户、字段映射、置顶与时间排序、同时间 ID 升序、跨项目/同项目隔离、类型过滤、空结果、特殊字符、未关联标准比赛、非法参数 `code=2`、未登录 `code=1002`）必须通过 **`data/init` 基础数据行 + Excel 请求参数 / 登录账号 / 静态预期** 来区分，**绝不允许为每个测试点或每个业务规则面（Facet）单独设计一个 Python 处理函数**。
   - **查询接口（GET / 只读查询）** 的处理函数默认收敛为 **1～3 个**（纯静态非法参数用例 `处理数据` 允许留空 `''`）：
     1. `assert_<api>_get(case_dict)`（覆盖 90% 以上用例）：`yield` 前将参数中的自然键（如比赛编号 `match_no`、球队名称）解析为真实 ID；当 `case_dict['预期'].get('code') == 0` 时，按 **“四条核心准则”**（见铁律 4）从数据库查询并拼装 `case_dict['预期']['data']`（及分页 `meta`）；当 `code != 0`（参数错误、未登录等）时保持 Excel 静态错误预期不变；最后执行 `return (yield)` 将控制权交给 `client.test()` 完成请求与全量 JSON 比对。
     2. `assert_<api>_repeat(case_dict, data_bff)`（仅当测试方案包含“重复查询结果一致”时设计）：通过 `actual = yield from assert_<api>_get(case_dict)` 复用首次请求与校验，随后用 `data_bff.session` 发起第二次请求并断言 `response.json() == actual`。
     3. `assert_<api>_read_only(case_dict)`（仅当测试方案包含“查询不修改数据库”时设计）：在 `yield from assert_<api>_get(case_dict)` 前后对目标表拍快照并断言前后一致。
     *(仅当个别测试点必须临时修改数据库状态且放入共享基线会污染其他用例时，才允许增加一个 `try ... yield from assert_<api>_get(case_dict) ... finally` 的写库恢复函数。)*
   - **写接口（POST / PUT / DELETE / UPLOAD）** 遵循 `liuyi` 在 `test_m_season_post.py` 建立的 **“基干流（成功/失败分离） + 参数化前置变体 + `yield from` 组合树”** 架构（禁止把成功全字段核验与失败零变更检查硬揉进带大段 `if/else` 且无差别全表快照的单个巨型函数，也禁止按字段边界复制粘贴完整函数）：
     1. **成功基干流 `assert_<api>_success(case_dict)`**（或 `<action>_success`）：`yield` 后基于 `copy.deepcopy(case_dict['参数'])` 叠加服务端默认/派生字段构造期望落库对象，从 DB 查出实际持久化/变更行并用 `compare_result([(expected, actual, '<场景>')])` 校验落库及关联副作用（若响应体返回动态 ID/时间则按需回填 `case_dict['预期']['data']`）；新增自增/动态行须在 `finally` 或测试入口幂等清理。
     2. **失败基干流 `assert_<api>_fail(case_dict)`**（或 `<action>_fail`）：用于需验证“写失败时数据库零新增/零改动”的用例——`yield` 前记录 `DB_CONN.count(table, ...)` 或目标行快照，`yield` 后断言记录数/快照不变；仅验证静态响应报错的用例，`处理数据` 可直接留空 `''` 或采用不带 `yield` 的纯前置修改函数（利用 `API.test()` 传参前 `eval()` 即刻求值特性）。
     3. **轻量前置变体（参数化复用 + `yield from`）**：允许通过 `eval(case_dict['处理数据'])` 传入**纯字面量配置参数**（如字段名、超长长度、关联类型）并由 `yield from` 复用基干流，例如：`set_none(case_dict, key)`、`set_random(case_dict, key, length)`、`repeat_<unique_key>(case_dict)`、`set_<branch>(case_dict)`。
     4. **`assert_<api>_repeat(case_dict, data_bff)`**（按需）：通过 `yield from` 复用主函数后验证幂等性或重复提交行为。

2. **多账号切换、跨运动项目对比一律拆分为标准 Excel 用例行**
   - 账号 A 与账号 B 切换查询同一比赛，必须在主 Sheet 拆成两条独立用例行（如 `004A`、`004B`），分别在 `用户名`、`密码` 列填写对应账号，共用 `assert_<api>_get(case_dict)`。
   - 同一官方 ID 在足球与篮球下的隔离查询，必须在参数表拆成两条独立用例行（如 `010A` 传 `sportId=1`、`010B` 传 `sportId=2`），共用 `assert_<api>_get(case_dict)`。
   - **严禁**在一个处理函数内部新建第二客户端、二次登录或对不同项目连续发两次请求。

3. **数据隔离与双轨清理设计（共享基线批量进退 + 已有数据备份还原 + 前置幂等先删）**
   - **Track A：静态隔离基线按【业务模块（子目录）】共建共用，严禁“一接口一 Excel、一接口一重复 Fixture”**：
     1. 若同目录（如 `m-season`、`sporttery_match_monitoring`）已存在采用四段式清理的模块级初始化 Workbook 及 fixture，**必须直接复用并增量扩展该 Workbook**（按依赖顺序追加行或 Sheet，采用【主键子号段 + 自然键前缀】同表分区共存），**严禁**另建 `data/init/<接口名>基础数据.xlsx` 或复制粘贴多个四段式 fixture。
     2. 仅当同目录尚无四段式初始化 Workbook 时，才新建 **模块级** `data/init/<模块名>基础数据.xlsx` 与 1 个模块共享 fixture（`<module>_base_data`）。
     3. 只读查询共享公共父表基线，子表/关联表数据同样采用正交组合直接设计在 `data/init` Workbook 中，**严禁**在 `data/init` 只放空主表而在 Python 用例函数里动态 `INSERT/DELETE` 子表。
   - **Track B：必须改动/删除已有行或无法用负数号段彻底隔离时，显式启用 `backup_to_table` / `recovery_from_table`**：
     - 当测试点需**更新/删除现有正数基线、制造全局唯一索引冲突、篡改最新 `updated_at` 排序窗口或破坏跨表已有集成依赖**时，严禁直接 `DB_CONN.delete` 毁坏已有基线，必须在方案中规划通过 `DB_CONN.backup_to_table(table, query_dict)` 备份，并在 `finally` 中 `DB_CONN.recovery_from_table(table, query_dict)` 原样恢复（或 `recovery_from_data`）。
   - **写接口前置幂等清理与排他锁**：
     - 写接口方案必须在 `test_<api>` 入口（或前置函数）规划按唯一键/子号段的**前置幂等删除**与 `finally` 清理，确保上次运行中断遗留脏数据不导致次轮执行碰撞；涉及全局共享开关/Redis 游标等不可并存资源时，规划 `set_occupation` / `clear_occupation`。

4. **Excel `预期|json` 只存外层骨架，动态预期与落库比对严格遵循 `liuyi` 四条核心准则**
   - 主 Sheet 的 `预期|json` **只填写外层响应骨架**（**严禁**在 Excel 单元格手填冗长业务记录列表）：
     - 成功用例：`{"code": 0, "message": "OK", "data": []}`（对象返回则为 `{}`，带分页则含 `meta` 骨架）
     - 参数/业务错误：`{"code": 2, "message": "<已确认错误文案>", "data": null}`
     - 未登录用例（`是否登录=否`）：`{"code": 1002, "message": "检测到长时间未进行操作，登录失效，请重新登录", "data": null}`
     - 非 200 HTTP 协议校验用例（如 `HTTP_STATUS_CODE|int=400` 且无标准 `{code, message}` 业务 JSON 体）：允许 `预期|json` 留空 `{}`（框架仅校验状态码），其余常规 200 用例**严禁**留 `{}`。
   - **动态填充与数据库核验的四条核心准则（参考 `liuyi` 编写的 `common/data.py`、`test_m_season_get.py`、`test_m_season_post.py`、`test_football_match_update.py`、`test_football_competition_computation.py`）**：
     1. **准则 ①：主干 SQL 保持“平铺直叙”（0 标量子查询、0 复杂 SQL 函数）**
        - 主 SQL 只查主表及 `1:1` 关联表（`JOIN` / `LEFT JOIN`）的平铺字段，直接用 `AS` 命名为接口驼峰字段名（如 `m.match_id AS matchId`）；简单二选一与拼接仅使用直观的 `IF(cond, a, b)` 与 `CONCAT(a, ':', b)`。
        - **严禁在主 SQL 的 `SELECT` 列表中内嵌 `(SELECT COUNT(*) ...)` / `(SELECT ... LIMIT 1)` 标量子查询、`JSON_OBJECT(...)`、`COALESCE(NULLIF(...))`、`REGEXP`，或在外层套 `SELECT * FROM (...) t` 嵌套包裹查询**；**严禁在 Python 中新建 10+ 键大字典搬运字段名**。
     2. **准则 ②：基础 SQL、动态条件 `where_sql` 与排序 `sql_order` 分开写出并通过 `DB._sql_where` / `match-case` 拼接**
        - **单表动态查询**：优先使用 `DB_CONN.sql_args_query(select_sql, table, query_dict, orderby=..., size=..., page=...)`，充分利用 `DB._sql_where` 字典 DSL（支持 `__contains`/`__startswith`/`__endswith`/`__lt`/`__lte`/`__gt`/`__gte`/`__between`/`__isnull`/`__not`、`None -> is NULL`、`list -> IN %s`、空 `[] -> key!=key` 防崩溃，以及 `Select(table, col, query_dict)` 子查询）。
        - **多表 `JOIN` / 同构多表合并**：先定义不含 `WHERE`/`ORDER BY`/`LIMIT` 尾巴的纯净基础 SQL，在函数中用 `for k, v in list(params.items()): match k:` 归一化参数并拼接 `where_sql` 与 `sql_args`，同构多表用 `' UNION ALL '.join(sub_sqls) + sql_order` 拼合（注意多子句复用占位符时同步复制匹配数量的 `sql_args`）。
     3. **准则 ③：结果集排序与分页 100% 交给 MySQL `ORDER BY` / `LIMIT`，严禁在 Python 中写 `sorted(..., key=lambda ...)`**
        - 无论单表、`JOIN` 还是 `UNION ALL`，排序必须在主干 SQL 末尾通过 `ORDER BY` 完成（如 `ORDER BY businessDate, matchNo, matchId`、`CONVERT(col USING gbk)`、`COLLATE utf8mb4_bin DESC`），**严禁**在 Python 中写 `sorted(rows, key=lambda r: ...)`。
     4. **准则 ④：子表回填用 `for r in rows:` + `DB_CONN` 快捷方法，写库多字段核验统一用 `compare_result()`**
        - 查子表计数：`DB_CONN.count(table, query_dict)`；
        - 查单值 / 单行多列 / 最大值 / 单列列表：`DB_CONN.get_one(...)`、`DB_CONN.get_first(...)`、`DB_CONN.get_max(...)`、`DB_CONN.get_in_list(...)`；
        - 查嵌套子对象：单独调用平铺短 SQL `DB_CONN.get_asdict(...)`，或从主表辅助列用 `r.pop(...)` + `json.loads(...)` 原地组装；
        - **写接口持久化与副作用比对**：统一在方案中规划使用 `compare_result(equal_list, not_equal_list)`（如 `compare_result([(expected_row, actual_row, '描述')])`），基于 `copy.deepcopy(case_dict['参数'])` + 默认字段构造预期，严禁手写冗长逐字段布尔比对。
   - **防偏离三向对照表（设计自检必核）**：
     | 维度 | 左偏错误（过度 Python） | 右偏错误（过度复杂 SQL） | 标准 `liuyi` 写法（唯一允许） |
     | :--- | :--- | :--- | :--- |
     | 顶层字段映射 | Python 新建 15+ 键字典逐个搬运字段 | 主 SQL 套多层子查询 + 外层 `SELECT *` | 平铺主 SQL `SELECT col AS camelCol` + 辅助列 `r.pop()` |
     | 条件与多表合并 | Python 分别查多个列表相加过滤 | 单条巨型 CTE 强塞所有逻辑 | `sql_args_query`（单表）或 `match k:` 拼接 `where_sql` + `UNION ALL` |
     | 结果集排序 | Python `sorted(rows, key=lambda ...)` | 在 `ORDER BY` 写复杂子查询 | 主 SQL 末尾拼接 `ORDER BY col1, col2` |
     | 子表/写库校验 | 查全表循环聚合或手写数十个 `assert a==b` | 主 SQL 内嵌 `(SELECT COUNT(*))`、`JSON_OBJECT` | `for r in rows:` 调 `count`/`get_one`/`get_asdict`；写库用 `compare_result` |
   - **严禁**在 `yield` 后手写 `assert actual['code'] == 0`、`assert actual['message'] == 'OK'`；**严禁**在 `yield` 前对 `expected_data` 写自我验证断言。

5. **参数组织规范（`-参数` Sheet vs `参数|json`）、标量自然键与空值契约**
   - **参数表形式选择**：接口包含 `>= 3` 个平铺标量入参时，必须拆分独立的 `接口名-参数` Sheet（且第 1 行表头**只允许出现真实请求参数列名**，严禁混入 `参数说明`/`描述`/`场景Key` 等额外具名表头列，且行数必须与主 Sheet 严格一致）；若接口仅有 `1～2` 个简单参数或参数含多层嵌套 JSON 数组/对象，允许直接写在主 Sheet 的 `参数|json` 列。
   - **标量自然键定位**：需要指向 `data/init` 基础记录的 ID 参数直接填**标量自然键字符串**（如专用 `match_no` `'RMA004_F01'` 或专用名称），非法/边界用例直接填数字（如 `0`、`-1`），严禁包装成冗余 JSON 映射对象。
   - **`Excel.__convert` 空值规则**：规划参数值时，明确需发送 JSON `null` 必须写字符串 `'null'`（`|int`/`|float` 空白单元格会保留为空串 `''`；`|json` 空白单元格会被框架转为 `{}` 而非 `None`/`[]`；`|list*` 空白单元格转为 `[]`）。

---

## 2. 输入发现与前置核查

1. **定位上游权威依据与闭环承接**：
   - 读取目标 operation 的 `interface-analysis.md`、`clarification-questions.md`（核对已回答 `Q-ID` 的确认结论是否已完整承接）、已审核的 `api-test-plan.md` 及关联的 `DC-*` / `FC-*` / `ADC-*`。
   - **以需求与用户已确认口径为唯一预期基准**：独立 SQL Oracle（`api-query-oracle.sql`）与 `data/init` 基础数据必须严格依据需求、接口契约及 `clarification-questions.md` 已确认结论编写，**严禁照抄开发 Mapper SQL，或为迎合开发代码的冗余限制/错误实现去篡改 SQL Oracle 或弱化测试数据闭包**。
2. **核对源码与数据库表结构（区分“开发缺陷”与“未确认猜测”）**：
   - 读取被测接口的 Controller / Service / Mapper SQL 及相关表 DDL。
   - 若发现后端代码实现与 `api-test-plan.md` 测试点预期不一致，对照 `interface-analysis.md` 与 `clarification-questions.md` 判定：
     1. **属于需求明文或用户已确认结论（`Q-ID` 已答复）**：判定为**后端实现缺陷（Bug）**，保留正确 Oracle 与触发数据，方案中明确标注“已知后端实现差异，执行时预期 FAIL 以暴露接口缺陷”；
     2. **属于未经确认的猜测分支**：在方案中指出源码实际行为并提请用户确认后决定保留、调预期或删除，**严禁规划 `pytest.skip` 桩代码**。
3. **读取测试工程规范、`liuyi` 标杆实现与同目录已有初始化资产**：
   - 按目标路径逐级读取 `AGENTS.md` 及 `docs/测试工程/代码编写规则.md`。
   - 对照仓库中 `liuyi`（提交 `f647789`）原始标杆实现：`common/data.py`（`_sql_where` / `sql_args_query` / `compare_result` / `backup_to_table`）、`common/api.py`、`testsuites/data-bff/m-season/test_m_season_get.py`、`testsuites/data-bff/m-season/test_m_season_post.py`、`testsuites/data-collection/nami/test_football_match_update.py`、`testsuites/data-computation/test_football_competition_computation.py`。
   - 检查目标测试目录的 `conftest.py` 与 `data/init/`，确认可复用的模块级初始化 Workbook 与四段式 fixture。

---

## 3. 交付物规范

### 3.1 `api-query-oracle.sql`（仅在需要数据库动态预期或副作用核验时创建）
- 只读、参数化短 SQL（保持平铺直叙；单条 SQL 至多不超过 2 个 CTE、不超过 35 行），明确写出：
  - **Q1（自然键转真实 ID 查询）**：如按 `match_no` 或名称查询主键 ID。
  - **Q2（动态预期查询）**：
    - 主干查询 SQL（Q2a）：通过 `SELECT ... AS camelCase`、动态 `where_sql` / `UNION ALL` 与 `ORDER BY` 产出与接口 `data` 顺序及顶层字段一致的记录列表；
    - 子表/回填短查询（Q2b，按需）：说明如何通过 `DB_CONN.count` / `get_one` / 短 `get_asdict` 及 `row.pop()` 原地组装嵌套对象。
  - **Q3（写库持久化核验 / 数据库快照查询）**：用于写接口入库全字段对比（`compare_result`）或只读/副作用隔离前后快照对比。

### 3.2 `api-test-automation-plan.md`（紧凑、无废话的蓝图）
实施方案必须控制在精简篇幅内，包含以下 5 个标准章节：

1. **范围与文件清单**：
   - 明确 4 类目标文件的复用/增量修改/新建关系：`data/init/<模块名>基础数据.xlsx`、`conftest.py` 中的模块级四段式 fixture、`data/data-bff/接口测试用例_<接口名>.xlsx`、`testsuites/.../test_<api>.py`。
   - 明确需要向用户确认剔除或调整预期的无真实场景测试点（如有）。
2. **`data/init` 共享基础数据与还原设计（模块共表与正交分区）**：
   - 说明本接口在模块级 Workbook 中复用的已有公共行、本次增量追加的主键子号段与自然键前缀；若涉及破坏/更新既有数据，写明 `backup_to_table`/`recovery_from_table` 边界与写接口前置幂等清理键。
   - 按 Sheet 顺序列出涉及表名、表头（首行字段与类型、次行中文说明、首列清理主键）及数据行设计与测试点复用关系。
   - 明确 `conftest.py` 复用或新增标准 16 行“四段式批量” fixture（按表 `DB_CONN.insert(sheet, rows)` 与逆序 `DB_CONN.delete(sheet, created[sheet])`），严禁逐行循环。
3. **处理函数设计（按接口类型收敛与复用）**：
   - **查询接口**：目标定义 `<= 4` 个函数（含 `test_<api>`，审计上限 `5` 函数 / `160` 行；简单单表目标 `60～110` 行）。
   - **写接口**：按“成功/失败基干流 + `yield from` 参数化微生成器 + 入口共性清洗与先删”组织（禁止复制整套读写函数，审计支持放宽至写接口模式 `--api-type write`）。
   - 列出每个函数的职责、参数解析/清洗方式、预期或落库核验方式（`sql_args_query`/`where_sql` + 回填 / `compare_result`）及 `yield from` 复用关系。
4. **Excel 用例全量映射表**：
   - 列出全部用例行：`用例编号/测试内容 | 对应测试点序号 | 是否登录/用户名 | 参数列或参数|json | 处理数据表达式 | 预期|json 骨架`。
   - 核对确保：`处理数据` 仅调用第 3 节定义的业务函数（可传 `(case_dict)`、`(case_dict, <client>)`、`(case_dict, <字面量配置参数...>)`，静态用例可留空 `''`）。
5. **验证门禁清单**：
   - `py_compile` 语法检查 -> `xlsxwriter` 生成并经 Excel COM / `pylightxl` / `api_test_data()` 读回 -> `audit_test_module.py` 结构审计 -> `pytest --collect-only` -> 连续两轮串行 `pytest -v` -> 数据库零残留核查。

完成设计后将方案状态标为 `awaiting-review` 并交用户审核，不自动启动实施。
