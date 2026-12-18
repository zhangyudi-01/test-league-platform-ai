---
name: api-test-implementation
description: 按已审核的极简自动化方案一次性实现 data/init 基础数据 Workbook、四段式 fixture、接口用例 Workbook 与 pytest 脚本，并通过内置审计脚本和双轮串行执行完成闭环验证。
---

# 接口自动化实施（`liuyi` 极简预期驱动实现）

## 1. 编码硬门禁与框架契约（违反任一条立即停止并 `audit_test_module.py` 拦截）

1. **按接口类型与数据拓扑分级收敛结构，严守 `test_<api>` 1 行入口与 `case_dict: CaseDict` 首参契约**
   - **查询接口（GET / 只读，`query`）**：默认收敛为 **`liuyi` 最简 2～3 个顶层函数**（硬上限：顶层函数 **<= 5 个**、Python 逻辑行数 **<= 160 行**、独立 `处理数据` 函数名 **<= 4 个**）；常规无状态纯 `SELECT` GET **0 函数传 `data_bff`、0 处 `data_bff.session`**（不建 `assert_<api>_repeat` 或 `assert_<api>_read_only` 样板）。
   - **写接口（POST / PUT / DELETE / UPLOAD）**：
     - **模式 W1（基于 `data/init` 基线行的更新 / Upsert / 删除 / 批量匹配接口，默认首选，收敛为 2～3 函数，审计类型 `write`）**：
       - **硬上限**：顶层函数 **<= 4 个**、Python 逻辑行数 **<= 115 行**（不含多行 SQL 字符串内部展开行）、独立 `处理数据` 函数名 **<= 3 个**；
       - 简单单表写接口可用 1 个主处理函数 `assert_<api>_<action>` 覆盖；若成功校验较重而失败用例占多数，**按 `liuyi` 风格拆为轻量单参 `assert_<api>_fail(case_dict: CaseDict)`（约 5～10 行）与 `assert_<api>_success(case_dict: CaseDict, ...)`**（单处理函数物理行数 `<= 75` 行；仅用当前请求参数范围核验，不在 Python 重复硬编码 `data/init` 全量主键元组；`finally` 仅清理本次自建业务行，**严禁 `DELETE` `toto_operation_record`/`audit_*`/`revinfo` 等共享审计表**；无外层 `yield from` 接收返回值时直接写 `yield`）；
       - `set_param(case_dict: CaseDict, key: str, value=None)` / `set_random(...)`：**默认不设**（**严禁声明 `data_bff`**）；仅限真实契约字段核心业务场景且 Excel 确实无法表达且无等价覆盖的极少数刚需（如超长随机串、嵌套结构置 `None`/`[]`、后端直接以 JPA Entity 作 `@RequestBody` 的真实过绑防篡改、或无其他等价 `400` 覆盖的 JSON `|int` 错配），严禁为 GET 已有参数列、`unknownParam`、独立 DTO 不存在的伪造字段或已有溢出/`|json` 等价 `400` 覆盖的冗余 `'abc'` 建 `set_param`；
       - `assert_<api>_repeat(case_dict: CaseDict, data_bff: DataBff)`：**默认不设**；仅当已审核方案明确证明接口存在**缓存更新/失效**或**异步队列/状态机流转**（二次请求语义依赖接口自身产出的运行时状态、无法靠静态预置模拟）时才允许编写（常规同步单库写接口的重复提交 / 唯一键冲突一律靠前置数据库状态单次请求触发）。
     - **模式 W2（无 `data/init` 基线目标行的纯自增宽表新建接口，对标 `liuyi` `test_m_season_post.py`，审计类型 `write_insert`）**：
       - 上限：顶层函数 **<= 14 个**、总行数 **<= 230 行**、独立 `处理数据` 函数名 **<= 11 个**；采用 `add_success(case_dict: CaseDict)` + `add_fail(case_dict: CaseDict)` + 唯一键冲突 `yield from` 前置变体。
   - **Pytest 入口与函数签名硬门禁**：
     - `test_<api>` 形参必须完整标注客户端（如 `data_bff: DataBff`）与 `case_dict: CaseDict`；
     - 凡存在 `data/init` 基线（`has_init_fixture=True`），**`test_<api>` 除 docstring 外只允许有 1 行可执行语句** `data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))`——**严禁**在 `test_` 入口写 `try/finally/except`、`.login()`、`.logout()`、`.set_options()` 或 `DB_CONN.update/insert/backup_to_table/recovery_from_table`；
     - 业务处理函数首参必须为 `case_dict: CaseDict`；**严禁**声明 `restore` 开关参数；**默认 0 处手写 `data_bff.session`、严禁使用 `DataBff.login.__defaults__[0]` 反射默认参数**——仅在两类正当场景允许处理函数声明 `data_bff: DataBff`：① 写接口在 `yield` 后读取框架原生运行时登录账号 `case_dict.get('用户名') or data_bff.username`（用于校验 `create_account`/`update_account`/操作日志 `account`）；② 满足三类架构准入条件且函数体内实际调用 `<client>.session` 发第二次 HTTP 请求；常规查询、失败校验及 `set_param` 均不声明 `data_bff`。
   - **单接口边界与反膨胀硬门禁（AST 机械校验）**：
     - **严禁**导入或使用 `ThreadPoolExecutor`、`threading`、`multiprocessing`、`asyncio` 或 `httpx.Client`；
     - **严禁**跨接口调用、在常规业务写接口中混入横切审计表（`toto_operation_record`、`audit_*` 归日志/审计专项，常规写接口只核验核心业务表与必要非目标表不变性），或在常规业务接口脚本中混入网关级 `1002`/`1005` 鉴权权限拦截测试及临时改权逻辑；
     - **严禁**为了迁就新开发业务代码缺陷或 Javadoc OpenAPI 偏差而篡改 Excel `预期|json`、SQL Oracle 或测试断言逻辑（例如将应报 `code=2`/“赛事名称不能为空”改写成代码实际返回的错误文案/HTTP 500，或跳过既有通用设计的 `audit_*` Envers 审计核验）来强行让 `pytest` 绿灯；遇到此类情况必须保留正确预期让用例如实失败并提交缺陷记录；
     - **严禁**在生成器中通过 `expect['message'] = ...` 或 `case_dict['预期']['message'] = ...` 动态回填/篡改预期 `message`（所有静态错误响应均直接写在 Excel `预期|json`）；
     - **严禁**编写 `_` 开头私有微函数、场景路由函数或 `pytest.skip()` 桩代码；
     - **严禁**使用分号 `;` 将多条 Python 语句强行压缩在一行、为了凑行数上限把多键字典/SQL 硬挤成 140+ 字符超长单行，或将多子句 SQL 塞成无换行超长字符串；
     - **严禁**在 `yield` 前对 `expected_data` 自我断言，或 `yield` 后手写 `assert actual['code'] == 0` / `assert actual['message'] == 'OK'`。

2. **动态预期与数据库核验准则（对齐 `liuyi` `common/data.py` 与标杆实现）**
   1. **主干 SQL 平铺直叙与格式化排版**：`SELECT col AS camelCase` 直接产出驼峰字段，仅用直观 `IF()` / `CONCAT()`；多表动态查询顶层 `*_SQL` 常量严禁内嵌 `WHERE` / `ORDER BY` / `LIMIT`；严禁 `(SELECT ...)` 标量子查询、`JSON_OBJECT`、`COALESCE`、`NULLIF`、`REGEXP`、外层 `SELECT * FROM (...)` 及 Python 10+ 键大字典搬运。**SQL 美化排版硬要求**：单表短 SQL（单行 ≤ 240 字符且不含 `JOIN`）可保持单行紧凑（静态单表查询直接内联或用 `DB_CONN.sql_args_query`，不生硬拆成顶层常量+函数内拼接）；凡含 `JOIN` 的长 SQL（> 160 字符）或较长多行 SQL，必须使用**三引号 `"""..."""`** 按标准 SQL 美化风格自然换行缩进（`SELECT` 字段清晰分行、`FROM` / `JOIN` / `LEFT JOIN` / `WHERE` / `ORDER BY` / `LIMIT` 独立成行并对齐），**严禁**用普通引号每行硬写 `\n` 拼接，短动态拼接片段直接用普通空格 `' WHERE ' + ' AND '.join(conds)`、`' UNION ALL '.join(...)`（不手写冗余 `\n`），且严禁把整段 SQL 无换行拼接塞满一整行再强行折行（`audit_test_module.py` 机械拦截）。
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

- **默认极简 `liuyi` 2 函数形态（单参 `assert_<api>_get(case_dict)` + 1 行 `test_` 入口，0 函数传 `data_bff`）**：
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
      yield


  @pytest.mark.parametrize(
      'case_dict',
      api_test_data(Path(TEST_DATA_DIR, 'data-bff', '接口测试用例_<接口名>.xlsx')),
  )
  def test_<api>(data_bff: DataBff, <base_data_fixture>, case_dict: CaseDict):
      """<接口名>接口测试。"""
      data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))
  ```
- **特殊条件扩展**：仅当存在静态 `data/init` 无法表达的动态时间窗口等数据生命周期刚需时，按需增加严格单参的 `assert_<api>_tz_window(case_dict: CaseDict)`（`yield` 前批量插瞬态行 → `try: yield from assert_<api>_get(case_dict)` → `finally:` 按自建主键精确删除；常规 GET 默认 0 `set_param`、0 `data_bff`）；仅当 GET 存在**缓存失效实时读回 / 懒初始化写库 / 有状态游标**时，才允许按已审核方案增设调用 `data_bff.session.get` 的二次请求函数。

### 2.2 写接口（POST / PUT / DELETE / UPLOAD）

- **模板 W1（默认首选：基于 `data/init` 基线行的更新 / Upsert / 删除 / 批量匹配，默认 2～4 函数、0 `set_param`、0 处 `data_bff.session`、1 行 `test_` 入口）**
  无需读登录账号的处理函数保持严格单参；需在 `yield` 后核验 `update_account`/`create_account` 时声明 `data_bff: DataBff` 并读取 `case_dict.get('用户名') or data_bff.username`（严禁 `__defaults__` 反射）。重复提交 / 唯一键冲突通过 `data/init` 预置行单次提交覆盖；常规整型溢出与 `|json` 类型错配直接由 Excel 表达。仅当已审核方案确有真实契约字段刚需且 Excel 无法表达又无等价覆盖（如超长随机串、嵌套结构置 `None`/`[]`）时，才增设无 `data_bff` 的 4 行 `set_param`/`set_random`；仅当写接口确有**缓存更新/失效**或**异步队列/状态机流转**且无法静态预置时，才增设调用 `data_bff.session` 的 `assert_<api>_repeat(case_dict, data_bff)`：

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
          yield
          after = DB_CONN.get_asdict(sql, args)
          if case_dict['预期'].get('code') == 0:
              expected = copy.deepcopy(before)
              for r, a in zip(expected, after):
                  if r['id'] == target_id:
                      r['desc_text'] = params['descText'].strip(' \t\r\n')
                      r['update_account'] = case_dict.get('用户名') or data_bff.username
                      r['update_time'] = a['update_time']
              compare_result([(expected, after, '修改持久化与相邻隔离')])
          else:
              compare_result([(before, after, '失败请求数据库零变更')])
      finally:
          if target_before:
              DB_CONN.update('<table_name>', target_before[0], {'id': target_id})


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
  - **按 GET Query 与 POST/PUT JSON Body 区分 `|int` 写法**：
    - **GET Query 参数列禁止加 `|int`**（`httpx` Query 天然按字符串发送；`>15` 位大整数与 19 位溢出串用 `xlsxwriter.write_string()` 写入即可直接表达合法主键、`'abc'`/`'1.5'`/`'2147483648'`/`'9223372036854775808'`、`'null'` 与留空 `''`，禁止对 GET 已有参数列建 `set_param`）；
    - **POST/PUT JSON Body 固定整数主键直接使用 `<idField>|int`**（如 `taskId|int`、`remarkId|int`、`sportId|int`）直接填固定主键、`0`、`-1`、`'null'`（19 位溢出整数用 `write_string()` 写入仍可被 `Excel.__convert('int', ...)` 无损转为 `int`），严禁绕弯填其他表的字符串自然键再到 Python 里查库转换。
  - 若存在全参数留空的用例行，必须在 `{接口名}-参数` 最右侧追加 1 列**第 1 行表头留空 `''` 的无表头编号列**，防止命中 `common/data.py` L960 空行截断。
- **账号列与预期 / HTTP 状态码**：常规业务接口主 Sheet 的 `是否登录`、`用户名`、`密码` 列默认**留空**（复用 `DataBff.login()` 默认全权限账号），仅在存在业务内多账号数据隔离或鉴权/权限专项模块时显式填写；所有静态 200 / 业务 `code=2` / BFF 包装 `code=400`（以及鉴权/权限专项模块中的 `1002` / `1005`）用例必须在主 Sheet `预期|json` 填写完整预期 JSON，**严禁**留 `{}` 或 `{message: ""}` 然后在 Python 里动态拷贝 `actual['message']`。
- **`测试内容` 与 `描述` 列业务可读性规范（面向不懂代码/SQL 的业务与测试审阅人）**：
  - `描述` 列必须非空（同时作为 Allure 用例描述），统一使用通俗中文业务语言按**「前置场景/准备条件 + 请求操作/入参条件 + 预期业务结果」**写清测试内容（建议 25～120 字，列宽 60+ 并开启 `text_wrap: True` 自动换行）；
  - **严禁**在 `描述` 列裸露数据库表名或下划线字段名（如 `s_match`、`bd_batch_matchup`、`batch_sale_status=1`、`is_final_version=0`、`event_type=1`、`task_status=0`、`manual_season_id`）、代码/JSON 表达式（如 `data=[]`、`code=400`、`!=`、`null`）、内部文档章节编号（如 `§7.1 #2`）或仅机械复述编号/短语（如 `TP1: 排除系统账号`）；确需提及关键入参边界值（如 `0`、`-1`、`abc`、超限整数 `2147483648`、对照账号名）时，必须配合中文业务含义说明（如“传入超限整数 2147483648（超出 32 位整数上限）”）；
  - 用于暴露已知实现偏差的用例，在 `描述` 末尾用通俗中文括号说明预期与现行缺陷差异（如“（用于暴露后端未过滤非正式版批次的已知缺陷）”），不写内部章节编号；
  - `测试内容` 列保持简洁业务化（作 Allure 标题），优先使用业务术语，避免裸露数据库表名或代码下划线字段名。

---

## 5. 标准实施与验证流程

1. **检查工作区**：执行 `git status --short`，保留用户已有改动；读取 `AGENTS.md` 与 `docs/测试工程/代码编写规则.md`。
2. **生成 `.xlsx` 工作簿**：在 `scratch/` 编写 `xlsxwriter` 生成脚本，生成/更新 `data/init/<模块名>基础数据.xlsx` 与 `data/data-bff/接口测试用例_<接口名>.xlsx`。
3. **实现 `conftest.py` 与 `test_<api>.py`**：严格按第 1～3 节实现。
4. **执行内置 AST 结构审计脚本（必过门禁）**：
   审计脚本与被审计仓库按「测试工程根目录 → 同级 `test-league-platform-ai` → 本 Skill」的固定相对位置互相定位，不依赖任何机器绝对路径；在 `test-league-platform-ai` 根目录运行（`SkillDir` 取本 `SKILL.md` 所在目录）：
   ```powershell
   python "$SkillDir/scripts/audit_test_module.py" --test-file <test_xxx.py路径> `
     --case-xlsx <接口测试用例_xxx.xlsx路径> `
     --init-xlsx <基础数据_xxx.xlsx路径> `
     --api-type auto
   ```
   路径一律相对于**测试工程根目录** `tests/test-league-platform/` 书写（如 `testsuites/data-bff/alert_management/test_get_alert_list.py`）。`--repo-root` 不传时，脚本由自身位置推导为 `test-league-platform-ai` 的同级目录 `test-league-platform`；仅当两个仓库不满足该同级布局时才需显式传 `--repo-root`。
   若报告任何 `FAIL`，必须立即整改至全部通过。
5. **执行语法、Excel 三重读回与双轮串行验证**：
   - `python -m py_compile` 检查语法；
   - Microsoft Excel COM 打开校验 + `Excel` (`pylightxl`) 与 `api_test_data()` 读回核对行数、参数与预期类型；
   - `python -m pytest <test_file> --collect-only`；
   - **连续串行执行两遍** `python -m pytest <test_file> -v` + 代表性 `-k` 单条独立执行（若存在“已知实现偏差”用例按权威预期断言失败，须如实保留正确预期并在交付报告中明确列为代码缺陷，**严禁**改松断言换取全绿）；
   - 跑后查询数据库目标表与子号段确认零残留。
6. **落盘复读与交付报告**：重新读取最终文件，检查 `git status --short`，按 `代码编写规则.md` 第 10.1 节输出规范审核结论。
