---
name: api-test-implementation
description: 按已审核的极简自动化方案一次性实现 data/init 基础数据 Workbook、四段式 fixture、接口用例 Workbook 与 pytest 脚本，并通过内置审计脚本和双轮串行执行完成闭环验证。
---

# 接口自动化实施（`liuyi` 极简预期驱动实现）

## 1. 编码硬门禁与框架契约（违反任一条立即停止并重构）

1. **按接口类型分级收敛结构，严禁按测试点复制代码**
   - **查询接口（GET / 只读）**：推荐 `2～4` 个函数、`60～130` 行；审计硬上限为顶层函数 **<= 5 个**、总行数 **<= 160 行**、独立 `处理数据` 函数名 **<= 4 个**（纯静态异常用例可留空 `''`）。
   - **写接口（POST / PUT / DELETE / UPLOAD）**：采用 `liuyi`（`test_m_season_post.py`）的 **“成功/失败基干流 + `yield from` 参数化微生成器 + 入口共性清洗/先删”** 架构；严禁机械复制整套成功/失败分支或将全部逻辑塞入单个带大 `if/else` 且全表快照的函数。参数化复用允许向 `处理数据` 传递纯字面量配置参数（如 `'field'`、`81`）；审计在 `--api-type write`（默认按 Excel 请求方式自动识别）下对应放宽为顶层函数 **<= 16 个**、总行数 **<= 260 行**、独立 `处理数据` 函数名 **<= 12 个**。
   - **严禁**编写 `_` 开头的私有微函数或场景路由函数；**严禁**写 `pytest.skip()` 桩代码。
   - **严禁**在 `yield` 前对 `expected_data` / `expect_result` 编写自我断言（如 `assert len(expected_data) == ...`）。
   - **严禁**在 `yield` 后手写 `assert actual['code'] == 0`、`assert actual['message'] == 'OK'`、字段集合比对或响应列表长度/顺序重复断言（HTTP 响应比对统一交由 `API.verify_response()` 的 `json_tools.diff` 完成）。

2. **动态预期与数据库核验准则（全面对齐 `liuyi` `common/data.py` 与 `m-season` / `nami` / `computation` 源码）**
   1. **主干 SQL 平铺直叙**：主 SQL 只查主表及 `1:1` 关联表（`JOIN`/`LEFT JOIN`）的平铺字段，用 `AS` 直接命名为驼峰字段；仅用 `IF(cond, a, b)` 与 `CONCAT(...)` 做简单转换。**严禁在 SQL 内嵌 `(SELECT ...)` 标量子查询、`JSON_OBJECT(...)`、`COALESCE(NULLIF(...))`、`REGEXP`，或外层套 `SELECT * FROM (...)`；严禁在 Python 中新建 10+ 键大字典重抄 SQL 列名。**
   2. **SQL 条件、`ORDER BY`、`LIMIT` 分离拼装**：
      - 单表动态查询优先用 `DB_CONN.sql_args_query(select_sql, table, query_dict, orderby=..., size=..., page=...)`；善用 `DB._sql_where` 字典条件 DSL（`__contains`、`__startswith`、`__endswith`、`__lt`、`__lte`、`__gt`、`__gte`、`__between`、`__isnull`、`__not`、`None -> is NULL`、`list -> IN %s`、空列表 `[] -> key!=key` 防语法报错，以及 `Select(table, col, query_dict)` 子查询）。
      - 多表 `JOIN` / 同构 `UNION ALL` 将纯净 `BASE_SQL`（不含 `WHERE` / `ORDER BY` / `LIMIT`）定义在顶层，在函数内用 `match k:` 收集 `conditions` 与 `sql_args`，拼接 `' UNION ALL '.join(sub_sqls) + sql_order`（多个同构子句复用同一套 `WHERE` 时注意按子句数倍增 `sql_args`）。
   3. **排序交给 MySQL `ORDER BY`**：严禁在 Python 中编写 `sorted(..., key=...)` 或 `.sort(key=...)`。
   4. **循环回填与 `compare_result` 写库断言**：
      - 查询回填在 `for r in rows:` 中使用 `DB_CONN.count`、`DB_CONN.get_one`、`DB_CONN.get_first`、`DB_CONN.get_max`、`DB_CONN.get_in_list`、独立平铺短 `DB_CONN.get_asdict`，或辅助列 `r.pop(...)` + `json.loads(...)` 原地组装嵌套对象。
      - **写接口与副作用核验**统一从 `common.data` 导入 `compare_result`：用 `copy.deepcopy(case_dict['参数'])` + 后端默认字段构造预期行，执行 `compare_result([(expected_row, actual_row, '描述')])`（支持 `equal_list` 多对对比与 `not_equal_list` 差异断言），严禁手写长串逐字段 `assert a['x'] == ... and a['y'] == ...`。

3. **框架底层契约（`common/api.py` 与 `Excel.__convert` 必守避坑规则）**
   - **`next(generator)` 早于 `login()`/`logout()` 执行**：`yield` 前置代码运行时，客户端 session 尚未切换到当前用例账号；**严禁**在 `yield` 前通过 `data_bff.session` 发依赖当前账号态的 HTTP 请求。
   - **`generator.send(actual)` 早于 `status_code` 和 `verify_response()` 执行**：`yield` 后可直接修改 `case_dict['预期']` 让随后触发的 `verify_response` 生效；但也意味着若后端返回 `500` HTML，`yield` 后直接访问 `actual['data']` 会提前抛 `KeyError` 掩盖状态码报错，且写库清理必须包在 `try ... finally` 中。
   - **`DELETE` 默认走 JSON Body**：`API.request()` 将 `DELETE` 与 `POST/PUT/PATCH` 一同放入 `json`（或 `data`）体中发送而非 URL Query `params`；若被测 `DELETE` 契约要求 Query/Path 传参，需在前置处理中显式拼接路由。
   - **`Excel.__convert` 空值转换规律**：`|json` 列空白单元格会被框架转为 **`{}`**（而非 `None` 或 `[]`）；`|int` / `|float` 空白单元格保持 `''`，**只有填入字符串 `'null'` 才会转为 `None`**；`|list` / `|list|int` / `|list|float` 空白单元格转为 `[]`。

---

## 2. 标准 `liuyi` 风格代码模板

### 2.1 查询接口（GET / 只读）

- **模板 A：单表直查（优先 `DB_CONN.sql_args_query`）**
  ```python
  def assert_<api>_get(case_dict: CaseDict):
      """单表动态条件查询并由 DB_CONN.sql_args_query 自动拼装排序与分页。"""
      params = case_dict['参数']
      if case_dict['预期'].get('code') == 0:
          query_dict = {}
          if params.get('competitionId'):
              query_dict['competition_id'] = params['competitionId']
          if params.get('keyword'):
              query_dict['name_zh__contains'] = params['keyword']
          sql, sql_args = DB_CONN.sql_args_query(
              'SELECT season_id AS seasonId, competition_id AS competitionId, name_zh AS nameZh',
              'm_season',
              query_dict,
              orderby='year COLLATE utf8mb4_bin DESC',
              size=params.get('pageSize'),
              page=params.get('pageNum'),
          )
          rows = DB_CONN.get_asdict(sql, sql_args)
          for r in rows:
              r['detail'] = json.loads(r['detail']) if r.get('detail') else None
          case_dict['预期']['data'] = rows
      return (yield)
  ```

- **模板 B：多表 `JOIN` / 同构 `UNION ALL` + 循环回填（纯净顶层 `BASE_SQL`）**
  ```python
  FOOTBALL_SQL = """
  SELECT 1 AS sportId, m.match_id AS matchId, m.match_no AS matchNo, l.league_name AS leagueName,
         s.home_score AS homeScore, m.half_score AS helperHalf
  FROM sporttery_football_match m
  LEFT JOIN sporttery_football_league l ON l.league_id = m.league_id
  LEFT JOIN s_match s ON s.match_id = m.s_match_id AND s.sport_id = 1"""

  def assert_<api>_get(case_dict: CaseDict):
      """归一化参数、动态拼装 WHERE/ORDER BY，并在循环中回填子表数据。"""
      params = case_dict['参数']
      # 1) 参数归一化（如将自然键转为 ID，供异常用例与正例共用）
      ...
      if case_dict['预期'].get('code') == 0:
          conditions, cond_args = [], []
          for k, v in list(params.items()):
              match k:
                  case 'leagueId' if v:
                      conditions.append('m.league_id = %s')
                      cond_args.append(v)
          where_sql = f" WHERE {' AND '.join(conditions)}" if conditions else ''
          sql_order = ' ORDER BY matchNo, matchId'
          sub_sqls = [FOOTBALL_SQL + where_sql]
          sql_args = cond_args * len(sub_sqls)
          rows = DB_CONN.get_asdict(' UNION ALL '.join(sub_sqls) + sql_order, sql_args)
          for r in rows:
              r['eventCount'] = DB_CONN.count('sporttery_match_event', {'source_id': r['matchId']})
              r['latestEvent'] = DB_CONN.get_one(
                  'SELECT event_name FROM sporttery_match_event WHERE source_id=%s ORDER BY update_time DESC LIMIT 1',
                  [r['matchId']],
              )
              helper_half = r.pop('helperHalf')
              r['scoreInfo'] = {'half': helper_half} if helper_half else None
          case_dict['预期']['data'] = rows
      return (yield)
  ```

- **重复查询、只读核验与 Pytest 入口**：
  ```python
  def assert_<api>_repeat(case_dict: CaseDict, data_bff: DataBff):
      """验证相同条件下连续两次查询返回一致（第二次请求仅允许在 yield 后使用当前 session）。"""
      actual = yield from assert_<api>_get(case_dict)
      response = data_bff.session.get(
          data_bff.base_url + case_dict['路径'], params=case_dict['参数'], timeout=30
      )
      assert response.json() == actual, f'重复查询结果不一致: {response.json()} != {actual}'


  def assert_<api>_read_only(case_dict: CaseDict):
      """验证查询接口不修改数据库记录。"""
      sql = 'SELECT * FROM <table_name> WHERE <pk> BETWEEN %s AND %s ORDER BY <pk>'
      before = DB_CONN.get_asdict(sql, [...])
      yield from assert_<api>_get(case_dict)
      assert DB_CONN.get_asdict(sql, [...]) == before, '查询前后数据库记录被修改'
  ```

### 2.2 写接口（POST / PUT / DELETE / UPLOAD）

按 `liuyi`（`test_m_season_post.py`）模式组合：**入口共性清洗与幂等先删 -> 成功/失败基干流（`compare_result` / `DB_CONN.count`） -> 参数化微生成器 `yield from` 复用 -> 既有行变更还原**：

```python
def delete_<module>_data(case_dict: CaseDict):
    """按唯一键或测试号段做幂等先删，防止历史中断脏数据污染本轮测试。"""
    DB_CONN.delete('<table_name>', {'name_zh': case_dict['参数']['nameZh'], 'sport_id': 1})


def assert_<api>_success(case_dict: CaseDict):
    """成功基干流：构造写入预期并用 compare_result 核验数据库持久化结果。"""
    actual = yield
    expected = copy.deepcopy(case_dict['参数'])
    expected['sportId'] = 1  # 叠加后端默认值/派生字段
    try:
        rows = DB_CONN.get_asdict(
            'SELECT name_zh AS nameZh, sport_id AS sportId FROM <table_name> ORDER BY id DESC LIMIT 1'
        )
        assert rows, '写库成功后未查询到目标记录'
        compare_result([(expected, rows[0], '<场景描述>写入成功')])
        if isinstance(actual, dict) and actual.get('code') == 0 and isinstance(actual.get('data'), dict):
            case_dict['预期']['data']['id'] = actual['data'].get('id')
    finally:
        DB_CONN.delete('<table_name>', {'name_zh': case_dict['参数']['nameZh']})


def assert_<api>_fail(case_dict: CaseDict):
    """失败基干流：断言失败场景目标表记录数与内容零变化。"""
    expect_count = DB_CONN.count('<table_name>', {})
    yield
    actual_count = DB_CONN.count('<table_name>', {})
    assert expect_count == actual_count, f'写失败不应改动数据: {expect_count=}, {actual_count=}'


def set_none(case_dict: CaseDict, key: str):
    """参数化前置变体：将指定字段置为 None 后复用失败基干流。"""
    case_dict['参数'][key] = None
    yield from assert_<api>_fail(case_dict)


def set_conflict_and_fail(case_dict: CaseDict):
    """前置插入临时冲突数据（或 backup_to_table 修改既有行），yield from 复用后清理恢复。"""
    DB_CONN.insert('<table_name>', {'name_zh': case_dict['参数']['nameZh'], 'sport_id': 1})
    try:
        yield from assert_<api>_fail(case_dict)
    finally:
        DB_CONN.delete('<table_name>', {'name_zh': case_dict['参数']['nameZh'], 'sport_id': 1})


def mutate_existing_row_success(case_dict: CaseDict):
    """涉及修改/删除既有基线行时，必须使用 backup_to_table / recovery_from_table 原样还原。"""
    target = {'id': case_dict['参数']['id']}
    DB_CONN.backup_to_table('<table_name>', target)
    try:
        yield from assert_<api>_success(case_dict)
    finally:
        DB_CONN.recovery_from_table('<table_name>', target)
```

Pytest 统一入口（查询/写接口通用，按需做参数自然键解析与空串/空对象标准化）：
```python
@pytest.mark.parametrize(
    'case_dict',
    api_test_data(Path(TEST_DATA_DIR, 'data-bff', '接口测试用例_<接口名>.xlsx')),
)
def test_<api>(data_bff: DataBff, <base_data_fixture>, case_dict: CaseDict):
    # 如写接口涉及 Excel 空白标准化/自然键转 ID/幂等先删，统一在此清洗
    delete_<module>_data(case_dict)
    data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))
```

---

## 3. 模块级初始化 Workbook 与数据还原模板

1. **静态隔离基线（优先）**：先检查当前测试目录 `conftest.py` 与 `data/init/`。同模块已有四段式 fixture 与 `<模块名>基础数据.xlsx` 时，**必须直接复用并在该 Workbook 内按负数主键子号段与自然键前缀增量追加**（严格确认负数号段不与同模块/同库碰撞），严禁一接口一初始化文件。
2. `data/init/<模块名>基础数据.xlsx` 规范：Sheet 名即真实表名，Sheet 顺序即插入顺序；第 1 行为 `字段名|类型`，第 2 行为中文说明，第 3 行起为真实值（SQL `NULL` 写 `'null'`），第 1 列必须为单列唯一清理主键。
3. **`conftest.py` 标准 16 行四段式批量 fixture（严禁逐行循环 `DB_CONN.insert/delete`、表级 `if/elif` 或映射字典）**：
   ```python
   @pytest.fixture(scope='package')
   def <module_base_data_fixture>():
       """初始化本模块共享基础数据，并在测试结束后按表逆序批量清理。"""
       excel = Excel(Path(TEST_DATA_DIR, 'init', '<模块名>基础数据.xlsx'))
       base_data = {sheet: excel.get_asdict(sheet, begin=3)
                    for sheet in excel.file.ws_names}
       created = {}
       try:
           for sheet, rows in base_data.items():
               key = next(iter(rows[0]))
               created[sheet] = {key: [row[key] for row in rows]}
               DB_CONN.insert(sheet, rows)
           yield
       finally:
           for sheet in reversed(created):
               DB_CONN.delete(sheet, created[sheet])
   ```
4. **修改/删除既有行兜底**：无法通过负数新增行隔离的测试点，直接在生成器中调用 `DB_CONN.backup_to_table` 与 `DB_CONN.recovery_from_table`（根 `conftest.py` 会在每次 session 开始时用 `clear_table_bak('__all__')` 清理残留 `_bak` 表）。

---

## 4. Excel 工作簿写入与纯净性门禁

- 所有 `.xlsx` 必须且只能使用 **`xlsxwriter`** 写入（先写临时文件再 `os.replace`，构建脚本放在对话 `scratch/` 目录，严禁在业务仓库遗留 `_*.py` 临时脚本）。
- **参数位置规范**：
  - `>= 3` 个平铺标量参数拆出独立 `接口名-参数` Sheet，第 1 行表头**只允许写真实请求参数名**（严禁混入 `参数说明`/`描述`/`场景` 等说明列），且**数据行数必须与主 Sheet 严格相等**（`api_test_data` 按下标对齐，缺行会静默发送 `{}`）。
  - 仅 `1～2` 个简单入参或含嵌套 JSON 数组/对象时，允许直接填写在主 Sheet 的 `参数|json` 列。
- **预期与 HTTP 状态码**：常规 200 用例的 `预期|json` 每行必须提供包含 `code` 的非空骨架；当测试非 200 状态码（如 `HTTP_STATUS_CODE|int=400`）且无标准业务 JSON 响应体时，允许 `预期|json` 留空 `{}`。

---

## 5. 标准实施与验证流程

一次性完成已审核方案的全部实现：

1. **检查工作区**：执行 `git status --short`，保留用户已有改动；按路径逐级读取 `AGENTS.md` 与 `docs/测试工程/代码编写规则.md`。
2. **生成 `.xlsx` 工作簿**：在 `scratch/` 编写 `xlsxwriter` 生成脚本，生成/增量更新 `data/init/<模块名>基础数据.xlsx` 与 `data/data-bff/接口测试用例_<接口名>.xlsx`。
3. **实现 `conftest.py` 与 `test_<api>.py`**：按第 1～3 节模板实现。
4. **执行内置结构审计脚本（必过门禁）**：
   ```powershell
   python D:\pythonProject\sdd-league-platform\tests\test-league-platform-ai\.codex\skills\api-test-implementation\scripts\audit_test_module.py `
     --test-file <test_xxx.py路径> `
     --case-xlsx <接口测试用例_xxx.xlsx路径> `
     --init-xlsx <基础数据_xxx.xlsx路径> `
     --api-type auto
   ```
   （`--api-type` 默认 `auto`，按 Excel `请求方式` 自动识别 `query` / `write` 并应用对应阈值；也可显式传 `--api-type query|write` 或微调 `--max-functions` / `--max-lines`。）若报告任何 `FAIL`，必须先修复再继续。
5. **执行三重读回与 `pytest` 双轮串行验证**：
   - `python -m py_compile` 检查语法；
   - Microsoft Excel COM 打开校验 + `Excel` (`pylightxl`) 与 `api_test_data()` 读回核对行数、参数与预期类型；
   - `python -m pytest <test_file> --collect-only`；
   - **连续串行执行两遍** `python -m pytest <test_file> -v`（严禁以 `SKIPPED` 绕过失败）；
   - **失败归类与“以需求为准”**：若 `FAILED`，按源码、Oracle 与数据库确认结果归类为 **测试代码问题 / 前置数据问题 / 测试环境问题 / 后端接口缺陷（Bug）**；凡属需求或已确认口径下的后端缺陷，**保留正确 Oracle 与数据使用例真实 `FAILED`** 并明确上报，严禁修改正确预期或数据掩盖 Bug；
   - 测试完成后查询数据库目标表与子号段，确认零残余。
6. **落盘复读与交付报告**：重新读取修改后的磁盘文件，检查 `git status --short` 确认无临时文件残留，按 `代码编写规则.md` 第 10.1 节输出规范审核结论。
