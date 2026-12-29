---
name: api-test-automation-design
description: 为已审核的 API 测试方案设计独立 SQL oracle 与极简自动化实施方案。严格遵循“数据区分场景、函数定义执行生命周期、默认仅传 case_dict、动态预期交由框架比对、静态闭包收敛至初始化 Workbook”原则。只产出设计，不写业务代码或造数。
---

# 接口自动化设计（`liuyi` 极简预期驱动架构）

> **适用边界**：默认面向 `data-bff` 等业务接口（HTTP + MySQL 验证）；若涉及 `data-collection`（`MockAPI` + Redis 时间戳）或 `data-computation`（跨表预处理/积分计算），沿用本框架引擎与 `compare_result` / `backup_to_table` / `recovery_from_table` 机制并单列 Mock 与 Redis 规划。

## 1. 核心设计铁律（最高优先级）

在设计任何接口的自动化方案前，必须透彻理解框架核心执行链 `Excel -> api_test_data() -> test_<api>(data_bff: DataBff, <base_data>, case_dict: CaseDict) -> data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))`，并无条件执行以下六条铁律：

1. **透彻复用 `API.test()` 框架核心，严守 `test_<api>` 1 行入口、`case_dict: CaseDict` 单参契约与单接口边界裁剪铁律**
   - **框架已封装职责（严禁在处理函数或入口重复实现）**：`data_bff.test(case_dict, generator)` 内部按固定时序自动完成：① `next(generator)` 执行 `yield` 前置处理；② 按 Excel `是否登录`（`是`/`否`）、`用户名`、`密码` 自动执行 `login()`/`check_login()` 或 `logout()`；③ 将 `case_dict['参数']` 自动封装为 Query（`GET`）或 JSON Body（`POST`/`PUT`/`PATCH`/`DELETE`）发送 HTTP 请求；④ `generator.send(actual_result)` 执行 `yield` 后置核验与 `finally` 还原；⑤ 校验 `HTTP_STATUS_CODE`（默认 `200`）并通过 `verify_response(case_dict['预期'])`（`json_tools.diff`）完成全量 JSON 比对。
   - **`test_<api>` 入口必须严格保持 1 行**：基于 `data/init` 基线的接口，`test_<api>(data_bff: DataBff, <base_data_fixture>, case_dict: CaseDict)` **只允许有 1 行可执行语句** `data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))`！**严禁**把 `try...finally` 恢复、`.login()` / `.logout()` / `.set_options()`、`DB_CONN.update/insert/backup_to_table/recovery_from_table` 或字段转换逻辑塞进 `test_<api>` 入口！
   - **单接口自动化边界裁剪铁律（对标 `liuyi` 与 `sporttery_match_monitoring`）**：
     - **严禁跨接口调用**：不在写接口脚本中调用另一查询接口验证回显；
     - **严禁在 Excel 驱动脚本中设计多线程并发**：不在单接口脚本中设计 `ThreadPoolExecutor`、`threading`、`multiprocessing`、`asyncio` 或独立 `httpx.Client` Cookie 克隆，底层并发测试点必须在方案 1.3 提请用户确认裁剪；
     - **严禁在常规业务接口脚本中混入横切审计表**：不把 `toto_operation_record`、`audit_*` 维护进常规写接口主函数或单拆日志处理函数（横切操作日志归 `MOD-13`/日志专项，Envers 审计缺项按缺陷/专项跟踪，常规写接口只核验核心业务表及必要非目标表不变性，避免 1 个函数塞 6 张表又横向挤成 150+ 字符超长行）；
     - **严禁在常规业务接口脚本中混入网关级鉴权/权限（`1002`/`1005`）测试及临时改权逻辑**：未登录（`1002`）与角色菜单权限拦截（`1005`）统一收敛至鉴权/权限专项模块；常规业务接口用例的 Excel `是否登录`、`用户名`、`密码` 列默认**留空**，直接复用 `DataBff.login()` 的默认全权限账号，并依赖根级 `conftest.py` 的 `prepare_account` 动态全权限初始化，严禁在业务模块 `conftest.py` 中自行造账号或增删角色权限；
     - **严禁为发送 `{}` 规划 `set_options(content=b'{}')` 或手写 `.login()`**：常规业务接口默认不规划 0 字节空 body、畸形 JSON、参数类型错配或整型位数溢出等非业务健壮性用例；业务必填字段同时置空直接在参数表填 `'null'`（发出 `{"a": null, "b": null}`），如需缺失字段则留空 `''` 触发框架省略/空参数语义。
   - **函数签名与入参硬门禁**：
     1. **Pytest 入口函数**必须带完整类型标注：`def test_<api>(data_bff: DataBff, <base_data_fixture>, case_dict: CaseDict):`（按对应服务客户端替换类型）。
     2. **业务处理函数首参必须且只能是 `case_dict: CaseDict`**，严禁声明 `restore: bool = True` 等恢复控制开关参数（基线原值恢复必须留在各自 generator 的 `try...finally` 内完成）。
     3. **传入 `data_bff: DataBff` 与二次 HTTP 请求（`data_bff.session`）的严格准入条件**：
        - **默认零传参（对标 `liuyi`）**：常规无状态纯 `SELECT` GET 查询接口与无需核验操作账号的常规写接口，**全部处理函数均不声明 `data_bff`、0 处手写 `data_bff.session`**。常规无状态 GET **不规划** `assert_<api>_repeat(case_dict, data_bff)` 也不单拆 `assert_<api>_read_only`（若上游既有测试方案含该样板点，在方案 1.3 提请确认裁剪）；常规同步单库写接口的重复提交 / 唯一键冲突一律通过**前置数据库状态**（`data/init` 预置已有行或 `yield` 前预插冲突行）发单次请求验证，**不规划** `assert_<api>_repeat(case_dict, data_bff)`。
        - **仅在以下两类正当用途允许声明 `data_bff: DataBff`**：
          1. **读取运行时已登录账号（零 `.session`）**：当写接口后置断言确需核验 `create_account` / `update_account` 或操作日志 `account` 时，在 `yield` 之后直接读取 `case_dict.get('用户名') or data_bff.username`（`API.test()` 在 `yield` 前完成 `login()`，故 `yield` 后 `data_bff.username` 为框架原生真实登录态）；**严禁**使用 `DataBff.login.__defaults__[0]` 等 Python 内部反射黑魔法。
          2. **调用 `data_bff.session` 发起第二次 HTTP 请求（须满足三类架构准入条件之一并写明依据）**：① 写接口存在**缓存更新/失效**（如写了 DB 但可能忘清 Redis 导致二次提交漏检）；② 写接口存在**异步队列 / 状态机流转**，且二次请求语义完全依赖接口自身产出的运行时状态（无法靠 `data/init` 静态预置模拟）；③ 特殊 GET 存在**缓存失效实时读回**（两次查询间隙改库验证实时生效）、**懒初始化写库**或**有状态游标/令牌**。
     4. **`set_param` / `set_none` / `set_random` 严格准入边界（对标 `liuyi` 全仓 105 个脚本）**：**默认不设**（严禁声明 `data_bff`、严禁在 Excel `处理数据` 硬编码业务 ID/预期文案/开关参数）。轻量改参前置函数**仅允许**服务于**真实契约字段的核心业务场景、且 Excel 现有列机制确实表达不了、且无其他等价覆盖**的极少数情形：① 超长边界随机字符串（如 1000/3000 字符 `set_random`）；② 平铺列拼嵌套数组/对象后显式将必填字段置 `None` / 空数组 `[]`；③ 后端直接以 JPA Entity 作为 `@RequestBody`（而非独立 DTO）存在真实过绑篡改风险时注入敏感属性。**严禁**为以下非业务健壮性或低价值场景引入 `set_param`：① 参数类型错配（`'abc'`/`'1.5'`）、整型位数溢出（`2147483648`/`9223372036854775808`）、0 字节空 body、畸形 JSON 等非业务健壮性用例；② GET 附加未知参数（如 `unknownParam='123'`）；③ POST 独立 DTO 伪造不存在的服务端字段（如 `sourceType`/`createAccount`/`version`）；④ GET Query 先加 `|int` 再绕回覆写已有参数列（若上游既有 `api-test-plan.md` 含此类非业务健壮性或低价值子项，在方案 1.3 明确收敛/裁剪，保持 0 `set_param`）。

2. **数据区分场景，按接口类型与数据拓扑收敛处理函数（严禁按测试点或成功/失败机械拆函数）**
   - 不同测试点必须通过 **`data/init` 正交基线行 + Excel `-参数` Sheet / 登录账号 / 静态预期** 区分，**严禁为每个测试点或业务规则面（Facet）单拆处理函数**。
   - **查询接口（GET / 只读查询）** 默认收敛为 **`liuyi` 最简 2 个顶层函数**（`assert_<api>_get(case_dict)` + 1 行 `test_<api>`；硬上限：顶层函数 **<= 5 个**、独立处理函数 **<= 4 个**、Python 逻辑行数 **<= 160 行**，不含多行 SQL 字符串内部展开行）：
     1. `assert_<api>_get(case_dict: CaseDict)`：唯一主处理函数，处理动态预期（`code == 0` 时按铁律 5 组装 `case_dict['预期']['data']`）与静态异常预期（`code != 0`）；
     2. 按需仅在确有动态数据生命周期刚需（如围绕当下上海时刻动态偏移造数测 8 小时时差窗的 `assert_<api>_tz_window(case_dict: CaseDict)`，静态 `data/init` 无法表达）时增设严格单参处理函数（在 `try:` 中 `yield from assert_<api>_get(case_dict)`、`finally:` 按自建主键精确删除；常规无状态 GET 默认 0 `set_param`、0 `data_bff`）；
     3. `assert_<api>_repeat(case_dict: CaseDict, data_bff: DataBff)`：**默认不设**；仅当满足铁律 1.3 规定的特殊 GET（缓存失效实时读回 / 懒初始化写库 / 有状态游标）时才允许规划。
   - **写接口（POST / PUT / DELETE / UPLOAD）** 分为两种标准模式：
     1. **模式 W1：基于 `data/init` 基线行的更新 / Upsert / 删除 / 批量匹配接口（默认首选，收敛为 2～4 个顶层函数；硬上限：顶层函数 `<= 4` 个、总逻辑行数 `<= 115` 行、单处理函数物理行数 `<= 75` 行、独立 `处理数据` 函数名 `<= 3` 个）**：
        - **轻量单函数 / 复杂写接口按成功与失败分流（对标 `liuyi`）**：简单单表写接口可用 1 个主处理函数覆盖；若成功校验涉及多表/动态回填/非目标表不变性，而失败用例占大多数（如 30+ 条参数校验失败），**应按 `liuyi` 风格拆出轻量单参 `assert_<api>_fail(case_dict: CaseDict)`**（约 5～10 行，仅核验目标表无新增/无变更）与 `assert_<api>_success(case_dict: CaseDict, ...)`（成功落库、非目标表不变性与 `finally` 精确清理；严禁在 Python 顶部硬编码 `data/init` 全量主键元组），避免 40+ 条失败用例条条陪跑重型全表快照或单函数膨胀超 75 行。若经确认需在少数代表用例上叠加操作日志只读核验，通过第 3 个处理函数 `yield from` 复用成功/失败函数，**严禁 `DELETE` 共享审计表（`toto_operation_record`/`audit_*`/`revinfo`）**。
        - `set_param(case_dict: CaseDict, key: str, value=None)` / `set_random(...)`：**默认不设**（严禁声明 `data_bff`）；仅当满足铁律 1.4 真实契约字段且 Excel 无法表达且无等价覆盖的极少数场景时才允许规划。
        - `assert_<api>_repeat(case_dict: CaseDict, data_bff: DataBff)`：**默认不设**；仅当写接口满足铁律 1.3 规定的**缓存更新/失效**或**异步队列/状态机流转**准入条件时才允许规划（常规同步单库写接口的重复提交 / 唯一键冲突一律由 `data/init` 或 `yield` 前预置数据库状态发单次请求触发）。
        - `test_<api>(data_bff: DataBff, <base_data_fixture>, case_dict: CaseDict)`：严格 **1 行** `data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))`。
     2. **模式 W2：无预置目标行的纯自增宽表新建接口（对标 `liuyi` `test_m_season_post.py`，上限 `<= 14` 函数、`<= 230` 行、`<= 11` 处理函数）**：
        - 仅在无 `data/init` 基线目标行且含多组运行时唯一键冲突时采用 `add_success(case_dict: CaseDict)` + `add_fail(case_dict: CaseDict)` + `yield from` 唯一键冲突前置变体（均只收 `case_dict: CaseDict`）。

3. **账号默认留空与多账号/跨运动项目拆分规则**
   - 常规业务接口主 Sheet 的 `是否登录`、`用户名`、`密码` 列默认**留空**，由 `DataBff.test()` 自动复用默认全权限账号登录；仅当存在**业务内多账号数据隔离**（如不同 `rdc_id` 或不同创建人）或权限/鉴权专项模块时，才在主 Sheet 拆为独立用例行显式填写 `用户名`、`密码` 或 `是否登录=否`。

4. **数据隔离与双轨清理设计（模块级共享基线批量进退 + generator 内单行精准还原）**
   - **Track A**：同目录已有 `WorkbookDataset` 初始化 Workbook 及 fixture 时必须直接复用并按主键子号段扩展；尚无时新建模块级 `data/init/<模块名>基础数据.xlsx` 并在 `conftest.py` 统一复用 `common/workbook.py` 的 `WorkbookDataset`（`with WorkbookDataset('<模块名>基础数据.xlsx') as data: yield data`）。`WorkbookDataset` 已内置构造期清理键校验、MySQL 原生 `GET_LOCK` 并发锁（进程中断自动释放）、前置逆序清残留、顺序插入成功后再登记与容错逆序清理；严禁在 `conftest.py` 手写重复的 `Excel` + `DB_CONN.insert/delete` 循环；**严禁在 `data/init` 首列清理键中使用 `0 <= id < 10_000_000` 的低位业务 ID**（必须使用负数、`>= 10_000_000` 独占高位整数或专用字符串前缀）。
   - **Track B**：单用例对基线行的修改/删除，在对应 generator 的 `finally` 内用 `target_before` 执行 `DB_CONN.update` / `DB_CONN.insert` 精确还原（或 `DB_CONN.backup_to_table` / `recovery_from_table`）。

5. **Excel `预期|json` 静态预期必须真实完整，严禁动态篡改预期 `message`**
   - 主 Sheet `预期|json` **必须写明真实静态预期 JSON**：成功写 `{"code": 0, "message": "OK", "data": ...}`，业务失败 `code=2`（以及权限/鉴权专项模块中的 `1002`/`1005`，或用户/PRD 明确要求健壮性覆盖时的 `code=400`）均直接在 Excel `预期|json` 写明完整预期（动态查询列表则放骨架 `{"code": 0, "message": "OK", "data": []}` 由 `assert_<api>_get` 填 `data`）。
   - **严禁在生成器中写 `expect['message'] = actual['message']` 或从实际响应回填预期文案**（`audit_test_module.py` AST 直接拦截）。
   - **动态填充与数据库核验核心准则**：
     1. **主干 SQL 平铺直叙与美化排版**（顶层 `*_SQL` 可按单表或安全区间定义，禁止在多表动态查询常量内嵌复杂子查询、`JSON_OBJECT`、`COALESCE`、`NULLIF`、`REGEXP` 或 Python 10+ 键大字典搬运；短 SQL 单行展示，多字段/多 `JOIN` 长 SQL 必须用三引号 `"""..."""` 按 `SELECT`/`FROM`/`JOIN`/`WHERE`/`ORDER BY` 自然换行缩进排版，禁止用普通引号每行硬拼 `\n`，短动态拼接片段直接用普通空格 `' WHERE '` / `' AND '` / `' UNION ALL '` 不手写冗余 `\n`；常规静态短查询直接内联或用 `DB_CONN.sql_args_query`，不生硬劈成两半）；
     2. **字典表 `toto_dict` 优先复用**：状态/类型/项目中文描述（如 `statusDesc`、`sportName`）先排查 `toto_dict` 是否有对应 `dict_key`，可直接 `LEFT JOIN toto_dict` 产出的不在 Python 重复定义常量字典；
     3. 动态条件通过 `DB_CONN.sql_args_query` 或 `match-case` 拼装；
     4. 排序 100% 交给 MySQL `ORDER BY`，严禁 Python `sorted(..., key=...)`；
     5. 回填用 `for r in rows:` + `DB_CONN` 快捷方法，写库持久化与快照对比统一用 `compare_result()`。
   - **严禁**在 `yield` 后手写 `assert actual['code'] == 0`、`assert actual['message'] == 'OK'`；**严禁**在 `yield` 前对 `expected_data` 写自我断言。

6. **默认拆分 `{接口名}-参数` Sheet，按 GET Query 与 POST/PUT JSON Body 区分 `|int` 写法**
   - **默认拆分 `{接口名}-参数` Sheet**：凡接口含平铺字段入参（无论 1～2 个还是多个字段），默认拆出 `{接口名}-参数` Sheet，第 1 行只允许写真实请求参数名（严禁混入 `参数说明`/`描述`/`场景Key` 等说明列），且数据行数必须与主 Sheet 严格一致。
   - **GET Query 参数列禁止加 `|int`（防大整数失真且免去 `set_param`）**：HTTP GET Query 在 `httpx` 中天然以字符串发送；参数 Sheet 数值/主键列**不得加 `|int` 后缀**（`>15` 位 `BIGINT` 主键写入时使用 `xlsxwriter.write_string()` 防 Excel 浮点失真），即可在同一列直接承接合法固定整数主键、`0`/`-1`、`'null'`（转 `None` 由 `httpx` 发 `?key=`）和留空 `''`（主函数弹键省略），严禁对 GET 已有参数列引入 `set_param`！常规业务接口不再编写类型错配或整型位数溢出等非业务健壮性用例。
   - **POST/PUT JSON Body 固定整数主键直接使用 `<idField>|int`（严禁绕弯转换）**：当 JSON 请求体需要真实整型且 `data/init` 基线表主键本身就是固定整数（如 `task_id=97020101`、`remark_id=90004503`、`sport_id=1`）时，参数 Sheet 必须直接使用 `<idField>|int` 填固定主键、`0`、`-1`、`'null'` 或留空 `''`，**严禁**绕弯填另一张表的字符串再去 Python 里查库转换；常规业务接口不再规划类型错配、整型位数溢出或 0 字节空 body 等非业务健壮性用例。
   - **规避 `Excel.__get_data` L948 & L960 空行截断**：若参数表存在全参数留空行，必须在最右侧追加 1 列首行表头留空 `''`、第 2～N 行为用例编号的无表头对齐列（L948 遇空表头停收字段绝不污染参数，L960 因第 3 列非空不会提前 `break`）。

---

## 2. 输入发现与前置核查

1. **定位上游依据**：读取 `interface-analysis.md`、`clarification-questions.md`、已审核 `api-test-plan.md` 及关联 `DC-*` / `ADC-*`。
2. **核对源码、实库结构与裁剪边界**：
   - 核对涉及表的实时字段、索引、排序规则及 `toto_dict` 字典时，直接调用 `python tools/db_schema/db_inspect.py show <tables...>` / `dict [key]`（不依赖历史时间戳 `.sql` 快照）；
   - 属于当前需求、用户确认或**经测试验证的既有旧通用设计**下的代码偏差（包括新实体禁用 `@Audited`/`@Version`、偏离既有通用错误文案/错误码、Javadoc OpenAPI 与需求/既有通用设计冲突等）：**必须保留正确 SQL Oracle 与正确 Excel 预期**，严禁为迎合新开发代码或 Javadoc OpenAPI 而修改预期，并在方案中明确标注待暴露缺陷；
   - 属于跨接口回显、底层多线程竞态、横切操作日志或未确认猜测分支：在方案 1.3 提请用户确认裁剪，严禁规划 `pytest.skip` 桩代码或多线程并发/独立 `httpx.Client`。
3. **读取测试工程规范与标杆模块**：对照 `AGENTS.md`、`docs/测试工程/代码编写规则.md`、纯 `liuyi` 源码（`common/api.py`、`common/data.py`、`m-season`）及 `sporttery_match_monitoring/`（`test_save_sporttery_match_remark.py`、`test_get_sporttery_match_remarks.py`）。

---

## 3. 交付物规范

### 3.1 `api-query-oracle.sql`
- 只读、参数化、平铺直叙的短 SQL（最多 2 个 CTE、不超过 35 行），只包含本单接口需要的查询/写后快照对照 SQL。

### 3.2 `api-test-automation-plan.md`（6 个标准章节，不默写全量 Excel 预览表）

1. **`一、范围和依据`**：上游依据、单接口范围边界、目标文件清单表（W1 模块基线 + 单接口脚本与用例表）、用户确认裁剪项及环境前置。
2. **`二、独立预期与核验口径`**：`api-query-oracle.sql` 分工、`DataBff.test()` 全量 JSON 比对与处理函数 `compare_result` 落库/隔离核验分工，明确不动态回填 `message`。
3. **`三、数据准备与清理`**：§2.1 造数决策、基线主键号段（数值清理键严格避开 `0 <= id < 10_000_000` 低位区间）、`data/init/<模块名>基础数据.xlsx` 表清单、`conftest.py` 复用 `WorkbookDataset` fixture（`with WorkbookDataset('<模块名>基础数据.xlsx') as data: yield data`）与单用例 generator `finally` 精确恢复边界。
4. **`四、测试点到实施映射`**：按场景组（`A`、`B`、`C`...）紧凑汇总映射全部保留测试点，列出展开总条数与 `处理数据` 表达式（不展开全量 Excel 单元格预览）。
5. **`五、Excel、脚本与执行`**：标准 3-Sheet 结构（明确 `<idField>|int` 直填固定主键与最右侧空表头列；主 Sheet `描述` 列须使用面向非技术人员的通俗中文业务语言按“前置场景 + 操作 + 预期业务结果”书写，严禁裸露库表下划线字段、代码表达式或内部章节编号）、全部顶层函数完整类型标注签名（W1 严格 `<= 4` 函数 / `<= 115` 行 / 入口 **1 行**）、分布统计及串行单条可执行策略。
6. **`六、实施前门禁和验证`**：预检 -> `py_compile` -> Excel 三重读回 -> 升级版 `audit_test_module.py` -> `pytest --collect-only` -> 连续两轮串行 `pytest -v` -> 代表性 `-k` 单测 -> 零残留与 `git diff` 核查。

### 3.3 设计交付前自检门禁（必查）
1. **极简结构与签名自检**：查询与 W1 写接口是否优先收敛为 2～4 个顶层函数（不超上限、单处理函数物理行数 `<= 75` 行）；`test_<api>` 是否严格 **1 行** `client.test(...)`（无 `try`、无 `.login`/`.set_options`、无 DB 写）；是否已彻底剔除跨接口调用、并发线程、`httpx.Client`、动态改 `message`、`restore` 参数、`__defaults__` 反射、删除共享审计表及**所有未满足三类严格准入条件的 `data_bff.session` 二次请求样板**（常规无状态 GET 与无需读登录账号的处理函数保持 0 `data_bff`；写接口后置需核验登录账号时在 `yield` 后使用 `case_dict.get('用户名') or data_bff.username`）。
2. **参数列类型、非业务健壮性裁剪与 `set_param` 自检**：是否已剔除非业务健壮性测试点（参数类型错配、整型位数溢出、0 字节空 body、畸形 JSON、`unknownParam`、独立 DTO 伪造字段）；GET Query 参数 Sheet 是否已去掉 `|int` 并用 `write_string` 防大整数失真（禁止为 GET 已有参数列建 `set_param`）；POST/PUT JSON Body 的固定整数主键是否直接使用 `<idField>|int` 填整数而非绕弯填字符串自然键；若规划了 `set_param` / `set_random`，是否确属“真实契约字段且 Excel 无法表达且无等价覆盖”的极少数业务刚需且不带 `data_bff`。
3. **Markdown 表格转义自检**：表格单元内带竖线列名/类型后缀均转义为 `\|`（如 `` `task_id\|int` ``、`` `预期\|json` ``）。
4. **反代码妥协预期自检**：确认所有存在实现偏差的用例均在设计方案与断言规划中保留“需求 + 既有旧通用设计”正确预期（未向新开发代码/Javadoc 偏差低头），PRD 未写明细节仅按 OpenAPI 传输契约补齐。

完成设计后将方案状态标为 `awaiting-review` 并交用户审核，不自动启动实施。
