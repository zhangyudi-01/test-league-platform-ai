---
name: api-test-implementation
description: 按已审核的极简自动化方案一次性实现 data/init 基础数据 Workbook、四段式 fixture、接口用例 Workbook 与 pytest 脚本，并通过内置审计脚本和双轮串行执行完成闭环验证。
---

# 接口自动化实施（`liuyi` 极简预期驱动实现）

## 1. 编码硬门禁与框架契约（违反任一条立即停止并 `audit_test_module.py` 拦截）

1. **按接口类型与数据拓扑分级收敛结构，严守 `test_<api>` 1 行入口与 `case_dict: CaseDict` 首参契约**
   - **查询接口（GET / 只读，`query`）**：顶层函数 **<= 5 个**、Python 逻辑行数 **<= 160 行**（不含多行 SQL 字符串内部展开行）、独立 `处理数据` 函数名 **<= 4 个**。
   - **写接口（POST / PUT / DELETE / UPLOAD）**：
     - **模式 W1（基于 `data/init` 基线行的更新 / Upsert / 删除接口，默认首选，对标 `liuyi` 与 `test_save_sporttery_match_remark.py`，审计类型 `write`）**：
       - **硬上限**：顶层函数 **<= 4 个**、Python 逻辑行数 **<= 115 行**（不含多行 SQL 字符串内部展开行）、独立 `处理数据` 函数名 **<= 3 个**；
       - `assert_<api>_<action>(case_dict: CaseDict)`：唯一主处理函数，在 `try: actual = yield ... finally:` 中完成 `compare_result` 落库/隔离核验与 `DB_CONN.update` / `insert` 基线还原；
       - `set_param(case_dict: CaseDict, key: str, value=None)`（按需）：`value is None` 时 `pop(key, None)`，否则覆写 `case_dict['参数'][key] = value`，再 `yield from` 复用主函数；
       - `assert_<api>_repeat(case_dict: CaseDict, data_bff: DataBff)`（按需）：`yield from` 复用主函数后调用 `data_bff.session` 发起第二次 HTTP 请求并核验响应与落库，`finally` 还原。
     - **模式 W2（无 `data/init` 基线目标行的纯自增宽表新建接口，对标 `liuyi` `test_m_season_post.py`，审计类型 `write_insert`）**：
       - 上限：顶层函数 **<= 14 个**、总行数 **<= 230 行**、独立 `处理数据` 函数名 **<= 11 个**；采用 `add_success(case_dict: CaseDict)` + `add_fail(case_dict: CaseDict)` + 唯一键冲突 `yield from` 前置变体。
   - **Pytest 入口与函数签名硬门禁**：
     - `test_<api>` 形参必须完整标注客户端（如 `data_bff: DataBff`）与 `case_dict: CaseDict`；
     - 凡存在 `data/init` 基线（`has_init_fixture=True`），**`test_<api>` 除 docstring 外只允许有 1 行可执行语句** `data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))`——**严禁**在 `test_` 入口写 `try/finally/except`、`.login()`、`.logout()`、`.set_options()` 或 `DB_CONN.update/insert/backup_to_table/recovery_from_table`；
     - 业务处理函数首参必须为 `case_dict: CaseDict`；**严禁**声明 `restore` 开关参数；**只有函数体内实际调用 `<client>.session` 发第二次 HTTP 请求，或在 `yield` 后读取 `<client>.username` 校验落库操作人（Excel `用户名` 默认留空场景）时**才允许声明 `data_bff: DataBff` 等客户端参数。
   - **单接口边界与反膨胀硬门禁（AST 机械校验）**：
     - **严禁**导入或使用 `ThreadPoolExecutor`、`threading`、`multiprocessing`、`asyncio` 或 `httpx.Client`；
     - **严禁**跨接口调用、混入无关横切审计表，或在常规业务接口脚本中混入网关级 `1002`/`1005` 鉴权权限拦截测试及临时改权逻辑；
     - **严禁**在生成器中通过 `expect['message'] = ...` 或 `case_dict['预期']['message'] = ...` 动态回填/篡改预期 `message`（所有静态错误响应均直接写在 Excel `预期|json`）；
     - **严禁**编写 `_` 开头私有微函数、场景路由函数或 `pytest.skip()` 桩代码；
     - **严禁**使用分号 `;` 将多条 Python 语句强行压缩在一行，或为了凑行数而将多子句 SQL 塞成无换行超长字符串；
     - **严禁**在 `yield` 前对 `expected_data` 自我断言，或 `yield` 后手写 `assert actual['code'] == 0` / `assert actual['message'] == 'OK'`。

2. **动态预期与数据库核验准则（对齐 `liuyi` `common/data.py` 与标杆实现）**
   1. **主干 SQL 平铺直叙与格式化排版**：`SELECT col AS camelCase` 直接产出驼峰字段，仅用直观 `IF()` / `CONCAT()`；多表动态查询顶层 `*_SQL` 常量严禁内嵌 `WHERE` / `ORDER BY` / `LIMIT`；严禁 `(SELECT ...)` 标量子查询、`JSON_OBJECT`、`COALESCE`、`NULLIF`、`REGEXP`、外层 `SELECT * FROM (...)` 及 Python 10+ 键大字典搬运。**SQL 美化排版硬要求**：单表短 SQL（单行 ≤ 240 字符且不含 `JOIN`）可保持单行紧凑；凡含 `JOIN` 的长 SQL（> 160 字符）或较长单表多字段 SQL（> 240 字符），必须使用三引号 `"""..."""` 按标准 SQL 美化风格分行缩进（`SELECT` 字段清晰分行、`FROM` / `JOIN` / `LEFT JOIN` / `WHERE` / `ORDER BY` / `LIMIT` 独立成行并对齐），严禁把整段 SQL 无换行拼接塞满一整行再强行折行（`audit_test_module.py` 机械拦截）。
   2. **字典表 `toto_dict` 优先复用**：若接口返回状态/类型/运动项目等中文描述（如 `statusDesc`、`sportName`），先核查数据库字典表 `toto_dict` 是否已有对应 `dict_key`（如 `match_status`、`league_sport_id`）；能通过 `LEFT JOIN toto_dict` 直接产出的描述字段，优先在 SQL 中直接关联产出，不在 Python 重复维护硬编码映射表。仅当字典表不含目标值（如 Java DTO 瞬态属性名映射）或业务仅取枚举特定子集时，才保留精简常量。
   3. **SQL 条件、`ORDER BY`、`LIMIT` 分离拼装**：单表优先用 `DB_CONN.sql_args_query`；多表 `JOIN` / 同构 `UNION ALL` 在函数内用 `match k:` 拼接 `where_sql` 与 `' UNION ALL '.join(sub_sqls) + sql_order`。
   4. **排序交给 MySQL `ORDER BY`**：严禁 Python `sorted(..., key=...)`。
   5. **循环回填与 `compare_result` 写库断言**：查询回填用 `for r in rows:` + `DB_CONN.count/get_one/get_asdict` / `r.pop()`；写库核验统一用 `compare_result([(expected, actual, '描述')])`。

3. **框架底层契约（`common/api.py` 与 `Excel.__convert`）**
   - **`next(generator)` 早于 `login()`/`logout()` 执行**：`yield` 前不可用 `data_bff.session` 发依赖当前账号态的请求。
   - **`generator.send(actual)` 早于 `status_code` 与 `verify_response()` 执行**：动态查询可修改 `case_dict['预期']['data']` 让随后触发的 `verify_response` 校验；写库恢复必须包在 `try...finally` 内。
   - **`DELETE` 默认走 JSON Body**：若契约要求 Query 传参，在处理函数内拼接路由并在 `finally` 还原。
   - **`Excel.__convert` 转换规律**：`'null'` 转为 `None`；`|int` / `|float` 把数字转为 `int`/`float`，空白保持 `''`；`|json` 空白转为 `{}`；`|list*` 空白转为 `[]`。

---

## 2. 标准 `liuyi` 风格代码模板

### 2.1 查询接口（GET / 只读）

- **单表 / 多表动态查询 + `repeat` / `read_only` + 1 行 `test_` 入口**：
  ```python
  def assert_<api>_get(case_dict: CaseDict):
      """单表动态条件查询并由 DB_CONN.sql_args_query 自动拼装排序与分页。"""
      params = case_dict['参数']
      if case_dict['预期'].get('code') == 0:
          query_dict = {}
          if params.get('competitionId'):
              query_dict['competition_id'] = params['competitionId']
          sql, sql_args = DB_CONN.sql_args_query(
              'SELECT season_id AS seasonId, competition_id AS competitionId, name_zh AS nameZh',
              'm_season',
              query_dict,
              orderby='year COLLATE utf8mb4_bin DESC',
              size=params.get('pageSize'),
              page=params.get('pageNum'),
          )
          case_dict['预期']['data'] = DB_CONN.get_asdict(sql, sql_args)
      return (yield)


  def assert_<api>_repeat(case_dict: CaseDict, data_bff: DataBff):
      """验证相同条件下连续两次查询返回一致（仅二次发请求时声明 data_bff）。"""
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

- **模板 W1（首选：基于 `data/init` 基线行的更新 / Upsert / 删除，严格 `<= 4` 函数、`<= 115` 行、1 行 `test_` 入口）**
  对标 `liuyi` 与 `test_save_sporttery_match_remark.py`：主处理函数、二次请求函数各自在 `try...finally` 内完成快照对比与原行恢复（零 `restore` 参数、`test_<api>` 严格 1 行）：

  ```python
  import copy
  from pathlib import Path

  import pytest

  from apis import DataBff
  from common.data import DB_CONN, CaseDict, api_test_data, compare_result
  from settings import TEST_DATA_DIR

  TARGET_SELECT = 'SELECT id, title, desc_text, remark, update_account, update_time'


  def assert_<api>_update(case_dict: CaseDict, data_bff: DataBff):
      """核验持久化与相邻隔离（code=0）或数据库零变更（code!=0），并在 finally 中还原基线。"""
      params = case_dict['参数']
      if params.get('id') == '':
          params.pop('id')
          if params.get('descText') == '':
              params.clear()
      target_id = params.get('id')
      sql, args = DB_CONN.sql_args_query(
          TARGET_SELECT, '<table_name>', {'id__between': [97020101, 97020112]}, orderby='id'
      )
      before = DB_CONN.get_asdict(sql, args)
      target_before = [r for r in before if r['id'] == target_id]

      try:
          actual = yield
          after = DB_CONN.get_asdict(sql, args)
          if case_dict['预期'].get('code') == 0:
              expected = copy.deepcopy(before)
              for r, a in zip(expected, after):
                  if r['id'] == target_id:
                      r['desc_text'] = params['descText'].strip(' \t\r\n')
                      r['update_account'] = case_dict['用户名'] or data_bff.username
                      r['update_time'] = a['update_time']
              compare_result([(expected, after, '修改持久化与相邻隔离')])
          else:
              compare_result([(before, after, '失败请求数据库零变更')])
          return actual
      finally:
          if target_before:
              DB_CONN.update('<table_name>', target_before[0], {'id': target_id})


  def set_param(case_dict: CaseDict, data_bff: DataBff, key: str, value=None):
      """按指定键值覆写或移除请求参数后复用主校验流程。"""
      if value is None:
          case_dict['参数'].pop(key, None)
      else:
          case_dict['参数'][key] = value
      yield from assert_<api>_update(case_dict, data_bff)


  def assert_<api>_repeat(case_dict: CaseDict, data_bff: DataBff):
      """连续两次提交并核验二次响应与最终落库，finally 还原基线。"""
      params = case_dict['参数']
      target_id = params['id']
      orig_row = DB_CONN.get_asdict(f'{TARGET_SELECT} FROM <table_name> WHERE id = %s', [target_id])[0]
      yield from assert_<api>_update(case_dict, data_bff)
      second_val = '第二次修改值' if params['descText'] != orig_row['desc_text'] else params['descText']
      try:
          second = data_bff.session.post(
              data_bff.base_url + case_dict['路径'],
              json={'id': target_id, 'descText': second_val},
              timeout=30,
          ).json()
          compare_result([
              ({'code': 0, 'message': 'OK', 'data': None}, second, '二次提交响应'),
              (second_val, DB_CONN.get_one('SELECT desc_text FROM <table_name> WHERE id = %s', [target_id]), '二次提交落库'),
          ])
      finally:
          DB_CONN.update('<table_name>', orig_row, {'id': target_id})


  @pytest.mark.parametrize(
      'case_dict',
      api_test_data(Path(TEST_DATA_DIR, 'data-bff', '接口测试用例_<接口名>.xlsx')),
  )
  def test_<api>(data_bff: DataBff, <base_data_fixture>, case_dict: CaseDict):
      """<接口名>接口测试。"""
      data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))
  ```

- **模板 W2：无预置目标行的纯自增宽表新建接口（对标 `liuyi` `test_m_season_post.py`，`--api-type write_insert`）**
  仅在无 `data/init` 基线目标行且每次请求自增写入时采用 `add_success(case_dict: CaseDict)` + `add_fail(case_dict: CaseDict)` + 冲突前置 `yield from` 变体（均只收 `case_dict: CaseDict`）。

---

## 3. 模块级初始化 Workbook 与四段式 Fixture 模板

1. **静态隔离基线（优先）与账号权限分层**：同目录已有四段式 fixture 与 `<模块名>基础数据.xlsx` 时直接复用并按不冲突号段增量追加；否则新建模块级 `data/init/<模块名>基础数据.xlsx` 与 1 个 `conftest.py`（18～23 行四段式批量插删）。测试账号与角色权限由根目录 `conftest.py` 的 `prepare_account` 会话级统一初始化（`data/account/初始化用户_刘家孜.xlsx` 中全权限角色的 `权限` 列留空动态获取全部有效权限），**业务模块 `conftest.py` 严禁自行初始化账号或增删改角色权限**。
2. **`conftest.py` 标准四段式批量 fixture**：
   ```python
   from pathlib import Path

   import pytest

   from common.data import DB_CONN, Excel
   from settings import TEST_DATA_DIR


   @pytest.fixture(scope='package')
   def <module_base_data_fixture>():
       """初始化本模块共享基础数据，并在测试结束后按表逆序批量清理。"""
       excel = Excel(Path(TEST_DATA_DIR, 'init', '<模块名>基础数据.xlsx'))
       base_data = {sheet: excel.get_asdict(sheet, begin=3) for sheet in excel.file.ws_names}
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

---

## 4. Excel 工作簿写入与纯净性门禁

- 所有 `.xlsx` 必须且只能使用 **`xlsxwriter`** 写入（先写临时文件再 `os.replace`，构建脚本放在对话 `scratch/` 目录，严禁在业务仓库遗留 `_*.py` 临时脚本）。
- **参数位置与类型后缀规范**：
  - 凡接口含平铺字段入参（无论 1～2 个还是多个字段），默认拆出独立 `{接口名}-参数` Sheet，第 1 行表头**只允许写真实请求参数名**（严禁混入 `参数说明`/`描述`/`场景Key` 等说明列），数据行数必须与主 Sheet 严格相等。
  - **固定整数主键直接使用 `<idField>|int`**（如 `taskId|int`、`remarkId|int`）直接填 `97020101`、`0`、`-1`、`'null'`，严禁绕弯填其他表的字符串自然键再到 Python 里查库转换。
  - 若存在全参数留空的用例行，必须在 `{接口名}-参数` 最右侧追加 1 列**第 1 行表头留空 `''` 的无表头编号列**，防止命中 `common/data.py` L960 空行截断。
- **账号列与预期 / HTTP 状态码**：常规业务接口主 Sheet 的 `是否登录`、`用户名`、`密码` 列默认**留空**（复用 `DataBff.login()` 默认全权限账号），仅在存在业务内多账号数据隔离或鉴权/权限专项模块时显式填写；所有静态 200 / 业务 `code=2` / BFF 包装 `code=400`（以及鉴权/权限专项模块中的 `1002` / `1005`）用例必须在主 Sheet `预期|json` 填写完整预期 JSON，**严禁**留 `{}` 或 `{message: ""}` 然后在 Python 里动态拷贝 `actual['message']`。

---

## 5. 标准实施与验证流程

1. **检查工作区**：执行 `git status --short`，保留用户已有改动；读取 `AGENTS.md` 与 `docs/测试工程/代码编写规则.md`。
2. **生成 `.xlsx` 工作簿**：在 `scratch/` 编写 `xlsxwriter` 生成脚本，生成/更新 `data/init/<模块名>基础数据.xlsx` 与 `data/data-bff/接口测试用例_<接口名>.xlsx`。
3. **实现 `conftest.py` 与 `test_<api>.py`**：严格按第 1～3 节实现。
4. **执行内置 AST 结构审计脚本（必过门禁）**：
   ```powershell
   python D:\pythonProject\sdd-league-platform\tests\test-league-platform-ai\.codex\skills\api-test-implementation\scripts\audit_test_module.py `
     --test-file <test_xxx.py路径> `
     --case-xlsx <接口测试用例_xxx.xlsx路径> `
     --init-xlsx <基础数据_xxx.xlsx路径> `
     --api-type auto
   ```
   若报告任何 `FAIL`，必须立即整改至全部通过。
5. **执行语法、Excel 三重读回与双轮串行验证**：
   - `python -m py_compile` 检查语法；
   - Microsoft Excel COM 打开校验 + `Excel` (`pylightxl`) 与 `api_test_data()` 读回核对行数、参数与预期类型；
   - `python -m pytest <test_file> --collect-only`；
   - **连续串行执行两遍** `python -m pytest <test_file> -v` + 代表性 `-k` 单条独立执行；
   - 跑后查询数据库目标表与子号段确认零残留。
6. **落盘复读与交付报告**：重新读取最终文件，检查 `git status --short`，按 `代码编写规则.md` 第 10.1 节输出规范审核结论。
