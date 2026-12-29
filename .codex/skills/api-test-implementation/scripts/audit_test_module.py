"""接口自动化实现规范审计脚本。

自动检查：
1. 仓库根目录是否遗留临时脚本（如 _*.py）。
2. test_*.py 按接口类型（query/write）检查行数、顶层函数数量、是否含私有微函数、pytest.skip、Python侧key排序、大字典搬运、重复响应断言与expected_data自我断言。
3. test_*.py SQL（含普通字符串、f-string、+拼接）是否超限（>2 CTE / >40 行）、内嵌标量子查询/外层包裹查询、禁用复杂SQL函数，以及顶层 SQL 常量是否混入 WHERE / ORDER BY / LIMIT。
4. 同目录 conftest.py 是否统一复用 WorkbookDataset、不重复定义多个 data/init fixture，且禁止手写旧式 Excel + DB_CONN.insert/delete 循环。
5. 接口测试用例 .xlsx：主表与 `-参数`/`-预期` 行数一致性、参数表纯净表头、预期骨架规范、`处理数据` 函数名去重收敛及与脚本函数名一致性。
6. data/init 基础数据 .xlsx：各 Sheet 非空、首列清理键非空、非 bool、唯一，且不存在低于安全阈值 10_000_000 的低位业务 ID。
"""
import argparse
import ast
import builtins
import io
import re
import sys
import tokenize
from collections import Counter
from pathlib import Path

BANNED_PARAM_KEYS = {
    '参数说明', '测试内容', '描述', '场景', '场景Key', '备注',
    '说明', '字段说明', '用例说明', '预期', '期望结果',
}
BANNED_DESC_INTERNAL_RE = re.compile(r'§\s*\d|^\s*TP\d+[a-z]?\s*[:：]', re.IGNORECASE)
BANNED_DESC_CODE_RE = re.compile(
    r'\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b|\b(?:data\s*=\s*\[\s*\]|code\s*=\s*-?\d+)\b|==|!=',
    re.IGNORECASE,
)
BANNED_SQL_FUNCS_RE = re.compile(r'\b(?:JSON_OBJECT|COALESCE|NULLIF|REGEXP)\b', re.IGNORECASE)
SUBQUERY_SQL_RE = re.compile(
    r'\(\s*SELECT\b[\s\S]*?\bFROM\b[\s\S]*?\)\s+AS\b|SELECT\s+\*\s*,[\s\S]*?\bFROM\s*\(',
    re.IGNORECASE,
)
TOP_SQL_CONST_RE = re.compile(r'(?:^|_)(?:SQL|QUERY)(?:$|_)')
RESPONSE_VAR_DEFAULTS = {'actual', 'actual_result', 'res', 'resp', 'response'}
BUILTIN_NAMES = frozenset(dir(builtins))
EXPECT_VAR_PREFIXES = ('expected', 'expect')
CLIENT_ARG_NAMES = {'data_bff', 'data_collection', 'data_computation', 'openapi', 'manage'}
CLIENT_TYPE_NAMES = {'DataBff', 'DataCollection', 'DataComputation', 'OpenApi', 'Manage'}
CONCURRENCY_NAMES = {'ThreadPoolExecutor', 'threading', 'multiprocessing', 'asyncio'}
MIN_SAFE_INIT_ID = 10_000_000
API_THRESHOLDS = {
    'query': {'max_functions': 5, 'max_lines': 160, 'max_handlers': 4},
    'write': {'max_functions': 4, 'max_lines': 115, 'max_handlers': 3},
    'write_insert': {'max_functions': 14, 'max_lines': 230, 'max_handlers': 11},
}


def _strip_sql_comments(sql: str) -> str:
    """移除 SQL 单行与块级注释，避免注释词干扰关键词检查。"""
    sql = re.sub(r'/\*[\s\S]*?\*/', ' ', sql)
    return re.sub(r'--[^\r\n]*', ' ', sql)


def _extract_string_expr(node: ast.AST) -> str | None:
    """递归还原字符串字面量、f-string(JoinedStr) 与 + 拼接表达式文本。"""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts = []
        for val in node.values:
            if isinstance(val, ast.Constant) and isinstance(val.value, str):
                parts.append(val.value)
            else:
                parts.append('{...}')
        return ''.join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _extract_string_expr(node.left)
        right = _extract_string_expr(node.right)
        if left is not None or right is not None:
            return (left or '{...}') + (right or '{...}')
    return None


def _is_sql_select(text: str) -> bool:
    """判断文本是否为包含 SELECT ... FROM 的 SQL 语句。"""
    cleaned = _strip_sql_comments(text)
    return bool(re.search(r'\bSELECT\b', cleaned, re.IGNORECASE) and re.search(r'\bFROM\b', cleaned, re.IGNORECASE))


def _check_sql_text(test_name: str, raw_sql: str, errors: list[str]) -> None:
    """对单条提取出的 SQL 文本执行复杂度、子查询与禁用函数检查。"""
    if not _is_sql_select(raw_sql):
        return
    cleaned = _strip_sql_comments(raw_sql).strip()
    sql_lines = [ln for ln in cleaned.splitlines() if ln.strip()]
    cte_count = (
        len(re.findall(r'\bAS\s*\(', cleaned, re.IGNORECASE))
        if re.search(r'^\s*WITH\b', cleaned, re.IGNORECASE)
        else 0
    )
    if cte_count > 2 or len(sql_lines) > 40:
        errors.append(
            f'[禁止巨型多CTE SQL] {test_name} 存在 {len(sql_lines)} 行、{cte_count} 个 CTE 的单条 SQL'
            '（上限 40 行、最多 2 个 CTE），请改为主干 SQL 拼接排序 + 循环内 DB_CONN 短查询回填'
        )
    if SUBQUERY_SQL_RE.search(cleaned):
        errors.append(
            f'[禁止主SQL内嵌SELECT子查询或外层包裹查询] {test_name} 的 SQL 中内嵌了 (SELECT ...) AS 标量子查询'
            '或 SELECT *, ... FROM (...) 外层包裹查询；请在 for r in rows 中用 DB_CONN.count/get_one/独立短查询回填'
        )
    banned_funcs = BANNED_SQL_FUNCS_RE.findall(cleaned)
    if banned_funcs:
        errors.append(
            f'[禁止SQL复杂函数] {test_name} 的 SQL 中使用了复杂函数 {sorted(set(banned_funcs))}；'
            '请遵循 liuyi 简洁 SQL 风格，仅用直观的 IF()/CONCAT()，嵌套结构在 for r in rows 中用短 SQL 或 r.pop() 处理'
        )
    has_join = bool(re.search(r'\bJOIN\b', cleaned, re.IGNORECASE))
    is_crammed_single = len(sql_lines) == 1 and (len(cleaned) > 240 or (has_join and len(cleaned) > 160))
    is_crammed_multi = len(sql_lines) > 1 and any(len(ln.strip()) > 160 for ln in sql_lines)
    if is_crammed_single or is_crammed_multi:
        errors.append(
            f'[SQL排版未格式化] {test_name} 存在未按子句换行美化的长 SQL（总长 {len(cleaned)} 字符，单行超限或无换行拼接）；'
            '请使用三引号 """...""" 按 SELECT / FROM / JOIN / WHERE / ORDER BY 分行缩进排版（单表短 SQL 可保持单行）'
        )


def _walk_sql_roots(node: ast.AST, test_name: str, errors: list[str]) -> None:
    """自顶向下遍历 AST 提取完整字符串表达式根节点，避免对拼接子节点重复审计。"""
    if isinstance(node, (ast.Constant, ast.JoinedStr, ast.BinOp)):
        extracted = _extract_string_expr(node)
        if extracted is not None:
            _check_sql_text(test_name, extracted, errors)
            return
    for child in ast.iter_child_nodes(node):
        _walk_sql_roots(child, test_name, errors)


def _audit_top_sql_constants(tree: ast.Module, test_name: str, errors: list[str]) -> None:
    """检查顶层 SQL/QUERY 常量是否违规内嵌 WHERE / ORDER BY / LIMIT。"""
    for node in tree.body:
        target_names: list[str] = []
        value_node: ast.AST | None = None
        if isinstance(node, ast.Assign):
            target_names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            value_node = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_names = [node.target.id]
            value_node = node.value
        if value_node is None or not any(TOP_SQL_CONST_RE.search(name) for name in target_names):
            continue
        raw_sql = _extract_string_expr(value_node)
        if not raw_sql or not _is_sql_select(raw_sql):
            continue
        cleaned = _strip_sql_comments(raw_sql)
        var_label = ','.join(target_names)
        if re.search(r'\bWHERE\b', cleaned, re.IGNORECASE):
            errors.append(
                f'[禁止顶层SQL常量内嵌WHERE] {test_name} 的顶层常量 {var_label} 中内嵌了 WHERE 条件；'
                '顶层常量必须为纯净 Base SQL，过滤条件必须在函数内通过 where_sql 拼装'
            )
        if re.search(r'\bORDER\s+BY\b', cleaned, re.IGNORECASE):
            errors.append(
                f'[禁止顶层SQL常量内嵌ORDER BY] {test_name} 的顶层常量 {var_label} 中内嵌了 ORDER BY 排序；'
                '排序规则必须在函数内通过 sql_order 拼装'
            )
        if re.search(r'\bLIMIT\b', cleaned, re.IGNORECASE):
            errors.append(
                f'[禁止顶层SQL常量内嵌LIMIT] {test_name} 的顶层常量 {var_label} 中内嵌了 LIMIT 分页/截断；'
                '分页与截断必须在函数内代码拼装'
            )


def _is_response_code_or_msg_access(node: ast.AST, resp_vars: set[str]) -> bool:
    """判断表达式节点是否访问了响应变量的 code / message 字段。"""
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id in resp_vars:
        if isinstance(node.slice, ast.Constant) and node.slice.value in ('code', 'message'):
            return True
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == 'get'
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id in resp_vars
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and node.args[0].value in ('code', 'message')
    ):
        return True
    return False


def _is_expect_message_target(target: ast.AST) -> bool:
    """判断赋值目标是否为 expect['message'] 或 case_dict['预期']['message']。"""
    if not isinstance(target, ast.Subscript):
        return False
    if not (isinstance(target.slice, ast.Constant) and target.slice.value == 'message'):
        return False
    owner = target.value
    if isinstance(owner, ast.Name) and owner.id.startswith(EXPECT_VAR_PREFIXES):
        return True
    if (
        isinstance(owner, ast.Subscript)
        and isinstance(owner.slice, ast.Constant)
        and owner.slice.value == '预期'
    ):
        return True
    if (
        isinstance(owner, ast.Call)
        and isinstance(owner.func, ast.Attribute)
        and owner.func.attr == 'get'
        and owner.args
        and isinstance(owner.args[0], ast.Constant)
        and owner.args[0].value == '预期'
    ):
        return True
    return False


def _audit_no_concurrency_or_raw_client(tree: ast.AST, test_name: str, errors: list[str]) -> None:
    """检查脚本是否违规导入或使用并发原语与独立 httpx.Client。"""
    imported_httpx_client = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split('.')[0]
                if alias.name in CONCURRENCY_NAMES or root in CONCURRENCY_NAMES:
                    errors.append(
                        f'[禁止在Excel驱动脚本中引入多线程并发或独立httpx.Client] {test_name} 导入了并发模块 {alias.name}'
                    )
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ''
            mod_root = mod.split('.')[0]
            if mod in CONCURRENCY_NAMES or mod_root in CONCURRENCY_NAMES or mod == 'concurrent.futures':
                errors.append(
                    f'[禁止在Excel驱动脚本中引入多线程并发或独立httpx.Client] {test_name} 从 {mod} 导入了并发能力'
                )
            for alias in node.names:
                if alias.name in CONCURRENCY_NAMES:
                    errors.append(
                        f'[禁止在Excel驱动脚本中引入多线程并发或独立httpx.Client] {test_name} 导入了 {alias.name}'
                    )
                if mod == 'httpx' and alias.name == 'Client':
                    imported_httpx_client = True
        elif isinstance(node, ast.Attribute):
            if (
                node.attr == 'Client'
                and isinstance(node.value, ast.Name)
                and node.value.id == 'httpx'
            ):
                errors.append(
                    f'[禁止在Excel驱动脚本中引入多线程并发或独立httpx.Client] {test_name} 使用了 httpx.Client'
                )
        elif imported_httpx_client and isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == 'Client':
                errors.append(
                    f'[禁止在Excel驱动脚本中引入多线程并发或独立httpx.Client] {test_name} 调用了独立 httpx Client()'
                )


def _audit_handler_signature(
    func: ast.FunctionDef, resolved_type: str, errors: list[str], notes: list[str] | None = None
) -> None:
    """检查业务处理函数签名规范（首参 case_dict: CaseDict、无 restore、仅满足准入条件的二次请求可传客户端）。"""
    all_args = list(func.args.posonlyargs) + list(func.args.args) + list(func.args.kwonlyargs)
    for arg in all_args:
        if arg.arg == 'restore':
            errors.append(
                f'[禁止处理函数声明restore开关参数] {func.name} 不允许定义 restore 参数，基线还原请在 generator 的 finally 内完成'
            )

    if resolved_type in ('query', 'write'):
        pos_args = list(func.args.posonlyargs) + list(func.args.args)
        first_ann = ast.unparse(pos_args[0].annotation) if pos_args and pos_args[0].annotation else None
        if not pos_args or pos_args[0].arg != 'case_dict' or first_ann != 'CaseDict':
            errors.append(
                f'[处理函数首参必须为case_dict: CaseDict] {func.name} 的第一个参数必须标注为 case_dict: CaseDict'
            )

    for arg in all_args:
        ann_name = ast.unparse(arg.annotation) if arg.annotation else None
        if arg.arg in CLIENT_ARG_NAMES or ann_name in CLIENT_TYPE_NAMES:
            uses_session = any(
                isinstance(n, ast.Attribute)
                and n.attr == 'session'
                and isinstance(n.value, ast.Name)
                and n.value.id == arg.arg
                for n in ast.walk(func)
            )
            uses_username = any(
                isinstance(n, ast.Attribute)
                and n.attr == 'username'
                and isinstance(n.value, ast.Name)
                and n.value.id == arg.arg
                for n in ast.walk(func)
            )
            if not uses_session and not uses_username:
                errors.append(
                    f'[禁止向未使用{arg.arg}.username或{arg.arg}.session的处理函数传{arg.arg}] {func.name} 声明了 {arg.arg} 参数，'
                    f'但函数体内既未读取 {arg.arg}.username 也未调用 {arg.arg}.session，请移除多余参数'
                )
            elif uses_session and notes is not None:
                notes.append(
                    f'[二次HTTP请求人工复核提示] {func.name} 使用了 {arg.arg}.session；请确认其满足“写接口缓存更新/失效、'
                    '异步队列/状态机流转或特殊GET缓存失效实时读回/懒初始化/有状态游标”准入条件之一，而非常规无状态GET或同步单库写接口样板'
                )

    if resolved_type == 'write' and func.end_lineno and func.lineno:
        phys_lines = func.end_lineno - func.lineno + 1
        if phys_lines > 75:
            errors.append(
                f'[单处理函数过度膨胀] {func.name} 物理行数达 {phys_lines} 行（写接口单函数上限 75 行），'
                '请按 liuyi 风格拆出轻量单参失败校验函数，避免所有失败用例陪跑重型多表快照'
            )

    for node in ast.walk(func):
        if isinstance(node, ast.Attribute) and node.attr in ('__defaults__', '__kwdefaults__'):
            errors.append(
                f'[禁止使用__defaults__反射默认参数] {func.name} 访问了 .{node.attr}；'
                '读取运行时登录账号请在 yield 后使用 case_dict.get("用户名") or data_bff.username'
            )
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if re.search(r'\bDELETE\s+FROM\s+(?:revinfo|toto_operation_record|audit_\w+)\b', node.value, re.IGNORECASE):
                errors.append(
                    f'[禁止删除共享审计表] {func.name} 包含删除共享审计/修订表的 SQL：{node.value[:70]!r}；'
                    '共享审计表仅允许只读核验，严禁在测试脚本中执行 DELETE'
                )
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == 'delete'
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
            and (
                node.args[0].value in ('revinfo', 'toto_operation_record')
                or node.args[0].value.startswith('audit_')
            )
        ):
            errors.append(
                f'[禁止删除共享审计表] {func.name} 调用 DB_CONN.delete({node.args[0].value!r}, ...)；'
                '共享审计表仅允许只读核验，严禁在测试脚本中执行删除'
            )


def _audit_test_entrypoint(
    func: ast.FunctionDef, has_init_fixture: bool, errors: list[str]
) -> None:
    """审计 test_* 参数化入口，防止把清洗、login、set_options 和 try/finally 恢复塞入入口函数。"""
    all_args = list(func.args.posonlyargs) + list(func.args.args)
    for arg in all_args:
        if arg.arg == 'case_dict':
            ann = ast.unparse(arg.annotation) if arg.annotation else None
            if ann != 'CaseDict':
                errors.append(
                    f'[test_入口缺少类型标注] {func.name} 的 case_dict 参数必须标注为 case_dict: CaseDict'
                )
        elif arg.arg in CLIENT_ARG_NAMES and arg.annotation is None:
            errors.append(
                f'[test_入口缺少类型标注] {func.name} 的客户端参数 {arg.arg} 必须写明类型标注（如 {arg.arg}: DataBff）'
            )

    for node in ast.walk(func):
        if isinstance(node, ast.Try):
            errors.append(
                f'[禁止在test_入口写try/finally或恢复逻辑] {func.name} 内不允许出现 try/finally/except，基线恢复应留在 generator 内'
            )
            break

    for node in ast.walk(func):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in ('login', 'logout', 'set_options'):
                errors.append(
                    f'[禁止在test_入口调用login/set_options或数据库写操作] {func.name} 调用了 .{node.func.attr}()，登录与请求组装必须交由 client.test() 框架完成'
                )
            elif (
                isinstance(node.func.value, ast.Name)
                and node.func.value.id == 'DB_CONN'
                and node.func.attr in ('update', 'insert', 'backup_to_table', 'recovery_from_table')
            ):
                errors.append(
                    f'[禁止在test_入口调用login/set_options或数据库写操作] {func.name} 调用了 DB_CONN.{node.func.attr}()，数据造数与还原请放回 fixture 或 generator'
                )

    if has_init_fixture:
        stmts = [
            s for s in func.body
            if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and isinstance(s.value.value, str))
        ]
        is_single_test_call = (
            len(stmts) == 1
            and isinstance(stmts[0], ast.Expr)
            and isinstance(stmts[0].value, ast.Call)
            and isinstance(stmts[0].value.func, ast.Attribute)
            and stmts[0].value.func.attr == 'test'
        )
        if not is_single_test_call:
            errors.append(
                f'[test_入口必须保持1行client.test调用] {func.name} 包含 {len(stmts)} 条语句；基于 data/init 基线的接口入口必须保持 1 行 client.test(case_dict, eval(...))'
            )


def _audit_function_body(func: ast.FunctionDef, errors: list[str]) -> None:
    """检查单个业务处理函数体的排序、大字典、skip、动态预期message与重复响应断言。"""
    resp_vars = set(RESPONSE_VAR_DEFAULTS)
    for sub in ast.walk(func):
        if isinstance(sub, ast.Assign) and isinstance(sub.value, (ast.Yield, ast.YieldFrom)):
            for tgt in sub.targets:
                if isinstance(tgt, ast.Name):
                    resp_vars.add(tgt.id)

    for sub in ast.walk(func):
        if isinstance(sub, ast.Assign):
            if any(_is_expect_message_target(tgt) for tgt in sub.targets):
                errors.append(
                    f'[禁止从实际响应动态回填预期message] {func.name} 中动态修改了预期 message，静态错误文案必须直接写在 Excel 预期|json 中'
                )
        elif isinstance(sub, ast.Call):
            func_id = getattr(sub.func, 'id', None) or getattr(sub.func, 'attr', None)
            if func_id in ('sorted', 'sort') and any(kw.arg == 'key' for kw in sub.keywords):
                errors.append(
                    f'[禁止Python侧key排序] {func.name} 中使用了 {func_id}(..., key=...)，结果集排序必须交由 MySQL ORDER BY 完成'
                )
            if (
                isinstance(sub.func, ast.Attribute)
                and sub.func.attr == 'skip'
                and isinstance(sub.func.value, ast.Name)
                and sub.func.value.id == 'pytest'
            ):
                errors.append(
                    f'[禁止 skip 桩代码] {func.name} 中使用了 pytest.skip()，无法构造的场景应与用户确认后剔除或调整预期'
                )
        elif isinstance(sub, ast.Dict) and len(sub.keys) > 10:
            errors.append(
                f'[禁止Python侧大字典字段搬运] {func.name} 中构造了含 {len(sub.keys)} 个键的大字典，'
                '接口顶层驼峰字段必须在 SQL SELECT 中通过 AS 直接产出，辅助列用 row.pop() 移除'
            )
        elif isinstance(sub, ast.Assert):
            if any(_is_response_code_or_msg_access(n, resp_vars) for n in ast.walk(sub.test)):
                errors.append(
                    f'[禁止重复响应断言] {func.name} 中对响应 code/message 编写了 assert，'
                    '完整响应比对必须交由 client.test() 完成'
                )
            names_in_assert = {n.id for n in ast.walk(sub.test) if isinstance(n, ast.Name)}
            comp_targets = {
                n.id
                for comp in ast.walk(sub.test)
                if isinstance(comp, ast.comprehension)
                for n in ast.walk(comp.target)
                if isinstance(n, ast.Name)
            }
            expect_names = {
                n for n in names_in_assert
                if n.startswith(EXPECT_VAR_PREFIXES) and n != 'expect_count'
            }
            other_names = names_in_assert - expect_names - BUILTIN_NAMES - comp_targets
            if expect_names and not other_names:
                errors.append(
                    f'[禁止expected_data自我断言] {func.name} 中对 {sorted(expect_names)} 进行了与实际结果无关的自我断言'
                )


def _loop_target_names(target: ast.AST) -> set[str]:
    """提取 for 循环绑定变量名集合。"""
    return {n.id for n in ast.walk(target) if isinstance(n, ast.Name)}


def _is_row_by_row_db_call(call: ast.Call, loop_targets: set[str], loop_depth: int) -> bool:
    """判断处于 for 循环中的 DB_CONN.insert/delete 调用是否为反模式的逐行操作。"""
    if not (
        isinstance(call.func, ast.Attribute)
        and call.func.attr in ('insert', 'delete')
        and isinstance(call.func.value, ast.Name)
        and call.func.value.id == 'DB_CONN'
    ):
        return False
    kw_map = {kw.arg: kw.value for kw in call.keywords if kw.arg}
    table_arg = call.args[0] if len(call.args) >= 1 else kw_map.get('table')
    payload_arg = call.args[1] if len(call.args) >= 2 else next(
        (kw_map[k] for k in ('update_dict', 'insert_dict', 'where_dict', 'data') if k in kw_map),
        None,
    )
    if loop_depth >= 2 or table_arg is None or payload_arg is None:
        return True
    if isinstance(table_arg, ast.Constant):
        return True
    if isinstance(table_arg, ast.Name) and table_arg.id not in loop_targets:
        return True
    if isinstance(payload_arg, ast.Dict):
        has_listcomp = any(isinstance(v, ast.ListComp) for v in payload_arg.values)
        if not has_listcomp:
            return True
    return False


def _mentions_init_path(node: ast.AST) -> bool:
    """判断 fixture 内是否引用了 data/init 路径段。"""
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            parts = [p for p in sub.value.replace('\\', '/').split('/') if p]
            if 'init' in parts:
                return True
    return False


def _calls_workbook_dataset(node: ast.AST) -> bool:
    """判断函数内是否调用了 WorkbookDataset(...)（支持直接导入或模块属性访问）。"""
    for sub in ast.walk(node):
        if not isinstance(sub, ast.Call):
            continue
        if isinstance(sub.func, ast.Name) and sub.func.id == 'WorkbookDataset':
            return True
        if isinstance(sub.func, ast.Attribute) and sub.func.attr == 'WorkbookDataset':
            return True
    return False


def _is_legacy_excel_init_fixture(node: ast.AST) -> bool:
    """判断函数是否为旧式手写 Excel(.../init/...) 初始化 fixture。"""
    calls_excel = any(
        isinstance(sub, ast.Call)
        and isinstance(sub.func, ast.Name)
        and sub.func.id == 'Excel'
        for sub in ast.walk(node)
    )
    return calls_excel and _mentions_init_path(node)


def _audit_conftest(test_file: Path, errors: list[str]) -> bool:
    """用 AST 检查同目录 conftest.py 是否复用 WorkbookDataset、是否存在旧式手写循环或重复 fixture。"""
    conftest_path = test_file.parent / 'conftest.py'
    if not conftest_path.exists():
        return False
    cf_source = conftest_path.read_text(encoding='utf-8')
    cf_tree = ast.parse(cf_source, filename=str(conftest_path))
    init_fixtures: list[str] = []

    def scan_for_loops(node: ast.AST, func_name: str, active_targets: set[str], depth: int) -> bool:
        found = False
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.For):
                new_targets = _loop_target_names(child.target)
                if scan_for_loops(child, func_name, active_targets | new_targets, depth + 1):
                    found = True
            elif depth > 0 and isinstance(child, ast.Call):
                if _is_row_by_row_db_call(child, active_targets, depth):
                    found = True
            else:
                if scan_for_loops(child, func_name, active_targets, depth):
                    found = True
        return found

    for node in cf_tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        if _calls_workbook_dataset(node):
            init_fixtures.append(node.name)
        elif _is_legacy_excel_init_fixture(node):
            init_fixtures.append(node.name)
            errors.append(
                f'[禁止手写四段式Excel初始化Fixture] {conftest_path.name} 的 {node.name} '
                '仍使用旧式 Excel + 手写插删循环，必须改用 from common.workbook import WorkbookDataset '
                "（with WorkbookDataset('<模块名>基础数据.xlsx') as data: yield data）"
            )
            if scan_for_loops(node, node.name, set(), 0):
                errors.append(
                    f'[禁止Fixture逐行INSERT/DELETE] {conftest_path.name} 的 {node.name} 存在逐行数据库操作循环，'
                    '必须改为复用 common.workbook.WorkbookDataset 按表批量装卸'
                )

    if len(init_fixtures) > 1:
        errors.append(
            f'[禁止同模块重复初始化Fixture/Workbook] {conftest_path} 中定义了 {len(init_fixtures)} 个 data/init fixture '
            f'{init_fixtures}，同模块各接口应共用 1 个模块级基础数据 Workbook 与 1 个 fixture'
        )
    return bool(init_fixtures)


def _count_logic_lines(tree: ast.Module, source: str) -> int:
    """计算 Python 逻辑行数（排除多行 SQL 字符串内部展开行，避免惩罚格式化 SQL）。"""
    total_lines = len(source.splitlines())
    sql_interior: set[int] = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and node.end_lineno is not None
            and node.end_lineno > node.lineno
            and _is_sql_select(node.value)
        ):
            sql_interior.update(range(node.lineno + 1, node.end_lineno + 1))
    return total_lines - len(sql_interior)


def _audit_no_semicolon_cramming(source: str, test_name: str, errors: list[str]) -> None:
    """检查是否使用分号将多条 Python 语句强行压缩在同一行。"""
    semi_lines = sorted({
        tok.start[0]
        for tok in tokenize.generate_tokens(io.StringIO(source).readline)
        if tok.type == tokenize.OP and tok.string == ';'
    })
    if semi_lines:
        errors.append(
            f'[禁止分号同行压缩语句] {test_name} 第 {semi_lines} 行使用分号拼接多条语句，请恢复正常分行以提高可读性'
        )


def audit_python_file(
    test_file: Path,
    max_functions: int = 5,
    max_lines: int = 160,
    resolved_type: str = 'query',
    has_init_fixture: bool = False,
    notes: list[str] | None = None,
) -> tuple[list[str], set[str]]:
    """审计测试 Python 文件，返回 (错误列表, 顶层函数名集合)。"""
    errors: list[str] = []
    source = test_file.read_text(encoding='utf-8')
    tree = ast.parse(source, filename=str(test_file))
    logic_lines = _count_logic_lines(tree, source)
    if logic_lines > max_lines:
        errors.append(
            f'[Python行数超限] {test_file.name} 逻辑代码共 {logic_lines} 行（上限 {max_lines} 行，已排除多行 SQL 展开行），请检查是否按测试点拆碎了函数或内联了冗余逻辑'
        )
    _audit_no_semicolon_cramming(source, test_file.name, errors)
    _audit_no_concurrency_or_raw_client(tree, test_file.name, errors)
    conftest_has_init = _audit_conftest(test_file, errors)
    effective_has_init = has_init_fixture or conftest_has_init

    funcs = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
    defined_func_names = {f.name for f in funcs}
    if len(funcs) > max_functions:
        errors.append(
            f'[函数数量过多] {test_file.name} 定义了 {len(funcs)} 个顶层函数 {[f.name for f in funcs]}（上限 {max_functions} 个），严禁按测试点拆分处理函数'
        )

    private_funcs = [f.name for f in funcs if f.name.startswith('_')]
    if private_funcs:
        errors.append(
            f'[禁止私有微函数/路由函数] 发现私有函数 {private_funcs}，请内联或合并至标准业务处理函数'
        )

    for func in funcs:
        if func.name.startswith('test_'):
            _audit_test_entrypoint(func, effective_has_init, errors)
        else:
            _audit_function_body(func, errors)
            _audit_handler_signature(func, resolved_type, errors, notes=notes)

    _walk_sql_roots(tree, test_file.name, errors)
    _audit_top_sql_constants(tree, test_file.name, errors)
    return errors, defined_func_names


def _extract_handler_func_name(expr: str) -> str | None:
    """用 AST 提取 `处理数据` 表达式的顶层调用函数名。"""
    parsed = ast.parse(expr.strip(), mode='eval')
    if isinstance(parsed.body, ast.Call) and isinstance(parsed.body.func, ast.Name):
        return parsed.body.func.id
    return None


def _extract_set_param_key(expr: str) -> str | None:
    """提取 set_param(case_dict, '<key>', ...) 的目标参数名（字符串字面量）。"""
    parsed = ast.parse(expr.strip(), mode='eval')
    if not (isinstance(parsed.body, ast.Call) and isinstance(parsed.body.func, ast.Name)):
        return None
    if parsed.body.func.id != 'set_param':
        return None
    if len(parsed.body.args) >= 2 and isinstance(parsed.body.args[1], ast.Constant) and isinstance(parsed.body.args[1].value, str):
        return parsed.body.args[1].value
    for kw in parsed.body.keywords:
        if kw.arg == 'key' and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
            return kw.value.value
    return None


def _has_chinese(text: str) -> bool:
    return bool(re.search(r'[\u4e00-\u9fff]', text))


def _has_conftest_init_fixture(test_file: Path) -> bool:
    """静态检测同目录 conftest.py 是否包含 WorkbookDataset 或旧式 data/init fixture。"""
    conftest_path = test_file.parent / 'conftest.py'
    if not conftest_path.exists():
        return False
    cf_tree = ast.parse(conftest_path.read_text(encoding='utf-8'), filename=str(conftest_path))
    return any(
        isinstance(node, ast.FunctionDef)
        and (_calls_workbook_dataset(node) or _is_legacy_excel_init_fixture(node))
        for node in cf_tree.body
    )


def _resolve_api_type(cases: list[dict], requested: str, has_init_fixture: bool = False) -> str:
    if requested != 'auto':
        return requested
    methods = {(c.get('请求方式') or '').strip().upper() for c in cases}
    write_methods = {'POST', 'PUT', 'DELETE', 'PATCH', 'UPLOAD'}
    if methods.intersection(write_methods):
        return 'write' if has_init_fixture else 'write_insert'
    return 'query'


def audit_workbooks(
    repo_root: Path,
    case_xlsx: Path,
    init_xlsx: Path | None,
    defined_func_names: set[str],
    api_type: str = 'auto',
    max_handlers: int | None = None,
    notes: list[str] | None = None,
) -> list[str]:
    """审计用例 Workbook 与基础数据 Workbook，返回错误列表。"""
    errors: list[str] = []
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from common.data import Excel, api_test_data  # noqa: E402

    xl_case = Excel(case_xlsx)
    api_list = xl_case.get_asdict('接口路径')
    param_sheet_keys: set[str] = set()
    has_desc_col = False
    for api_meta in api_list:
        api_name = api_meta['接口名']
        main_rows = xl_case.get_asdict(api_name)
        if '描述' in [str(h).strip().split('|', 1)[0] for h in xl_case.file.ws(api_name).row(1)]:
            has_desc_col = True
        param_sheet = f'{api_name}-参数'
        if param_sheet in xl_case.file.ws_names:
            param_rows = xl_case.get_asdict(param_sheet)
            if len(param_rows) != len(main_rows):
                errors.append(
                    f'[主表与参数表行数不一致] {case_xlsx.name} 的 {api_name} 有 {len(main_rows)} 行，'
                    f'但 {param_sheet} 有 {len(param_rows)} 行，会导致 api_test_data 下标错位或静默丢失参数'
                )
            raw_headers = xl_case.file.ws(param_sheet).row(1)
            seen_blank = False
            for h in raw_headers:
                h_str = str(h).strip()
                if not h_str:
                    seen_blank = True
                    continue
                if seen_blank:
                    errors.append(
                        f'[参数Sheet表头存在空列断点] {param_sheet} 第1行在空白列之后又出现表头 {h_str!r}，后续列会被 Excel 读取截断'
                    )
                col_key = h_str.split('|', 1)[0]
                param_sheet_keys.add(col_key)
                if col_key in BANNED_PARAM_KEYS or _has_chinese(col_key) or '\n' in h_str:
                    errors.append(
                        f'[参数Sheet混入非契约列] {param_sheet} 第1行发现非请求参数列 {h_str!r}，请移除说明列或改用小写/驼峰真实参数名'
                    )
        expect_sheet = f'{api_name}-预期'
        if expect_sheet in xl_case.file.ws_names:
            expect_rows = xl_case.get_asdict(expect_sheet)
            if len(expect_rows) != len(main_rows):
                errors.append(
                    f'[主表与预期表行数不一致] {case_xlsx.name} 的 {api_name} 有 {len(main_rows)} 行，但 {expect_sheet} 有 {len(expect_rows)} 行'
                )

    cases = api_test_data(case_xlsx)
    if not cases:
        errors.append(f'[用例为空] {case_xlsx.name} 未读取到任何用例')
        return errors

    resolved_type = _resolve_api_type(cases, api_type)
    handler_limit = max_handlers if max_handlers is not None else API_THRESHOLDS[resolved_type]['max_handlers']

    handler_names: Counter[str] = Counter()
    for idx, c in enumerate(cases, start=1):
        raw_expr = (c.get('处理数据') or '').strip()
        if raw_expr:
            try:
                func_name = _extract_handler_func_name(raw_expr)
            except SyntaxError as exc:
                errors.append(f'[处理数据语法错误] 第 {idx} 条用例 ({c.get("测试内容")}) 表达式 {raw_expr!r} 无法解析: {exc}')
                func_name = None
            if func_name is None:
                errors.append(
                    f'[处理数据格式非法] 第 {idx} 条用例 ({c.get("测试内容")}) 表达式 {raw_expr!r} 必须为直接函数调用（如 func(case_dict)）'
                )
            else:
                handler_names[func_name] += 1
                if func_name not in defined_func_names:
                    errors.append(
                        f'[处理数据函数未定义] 第 {idx} 条用例调用的 {func_name}() 未在脚本顶层定义，运行时 eval() 将报 NameError'
                    )
                if func_name == 'set_param':
                    target_key = _extract_set_param_key(raw_expr)
                    if resolved_type == 'query' and target_key and target_key in param_sheet_keys:
                        errors.append(
                            f'[GET接口禁止用set_param覆写已有参数列] 第 {idx} 条用例 ({c.get("测试内容")}) '
                            f'调用 set_param 覆写已存在于参数 Sheet 的列 {target_key!r}；GET Query 参数请去掉列头 |int 后缀并直接在 Excel 填写对应参数值（>15位大整数用 write_string 防失真）；非业务参数类型错配/整型溢出健壮性用例默认不再编写'
                        )
                    elif target_key and target_key not in param_sheet_keys and notes is not None:
                        notes.append(
                            f'[非契约字段set_param人工复核提示] 第 {idx} 条用例 ({c.get("测试内容")}) 用 set_param 注入了不在参数 Sheet 中的字段 {target_key!r}；'
                            '请确认其非无价值的 GET unknownParam 或独立 DTO 不存在的伪造字段（liuyi 105 个脚本均仅对真实契约字段使用前置改参）'
                        )

        expect = c.get('预期')
        http_code = c.get('HTTP_STATUS_CODE')
        is_default_200 = http_code in (None, '', 200)
        if is_default_200 and (not isinstance(expect, dict) or 'code' not in expect):
            errors.append(
                f'[预期为空或缺少code] 第 {idx} 条用例 ({c.get("测试内容")}) 的预期为 {expect!r}，常规 200 用例必须提供含 code 的非空响应骨架'
            )

        params = c.get('参数') or {}
        polluted = BANNED_PARAM_KEYS.intersection(params.keys())
        if polluted:
            errors.append(
                f'[参数Sheet混入非请求列] 第 {idx} 条用例参数中包含非契约字段 {polluted}，请移除参数Sheet中的说明列表头'
            )

        if has_desc_col:
            desc = (c.get('描述') or '').strip()
            if len(desc) < 15:
                errors.append(
                    f'[描述列缺失或过短] 第 {idx} 条用例 ({c.get("测试内容")}) 描述为 {desc!r}，'
                    '须按“前置场景 + 操作/入参 + 预期业务结果”使用通俗中文写清（不少于 15 字）'
                )
            else:
                if BANNED_DESC_INTERNAL_RE.search(desc):
                    errors.append(
                        f'[描述列含内部编号或TP简写] 第 {idx} 条用例 ({c.get("测试内容")}) 描述 {desc!r} 含内部章节号或 TP 简写前缀，请改为非技术人员可读的业务描述'
                    )
                if BANNED_DESC_CODE_RE.search(desc):
                    errors.append(
                        f'[描述列含代码或数据库术语不直观] 第 {idx} 条用例 ({c.get("测试内容")}) 描述 {desc!r} 含数据库下划线字段或代码表达式，请改用纯中文业务表达'
                    )

    if len(handler_names) > handler_limit:
        errors.append(
            f'[处理数据函数发散] ({resolved_type} 接口) 共调用了 {len(handler_names)} 个不同处理函数 '
            f'{dict(handler_names)}（上限 {handler_limit} 个），请用基干流 + 参数化微生成器 + yield from 收敛'
        )

    if init_xlsx and init_xlsx.exists():
        xl_init = Excel(init_xlsx)
        for sheet in xl_init.file.ws_names:
            rows = xl_init.get_asdict(sheet, begin=3)
            if not rows:
                errors.append(f'[初始化Sheet为空] {init_xlsx.name} 的 Sheet {sheet} 没有第3行起的真实数据行')
                continue
            pk_col = next(iter(rows[0]))
            pk_vals = [row[pk_col] for row in rows]
            if any(v in ('', None) or isinstance(v, bool) for v in pk_vals):
                errors.append(
                    f'[初始化主键为空或非法] {init_xlsx.name} 的 Sheet {sheet} 首列 {pk_col} '
                    '存在空值或布尔值，无法安全清理'
                )
            low_ids = []
            for v in pk_vals:
                if isinstance(v, int) and not isinstance(v, bool):
                    if 0 <= v < MIN_SAFE_INIT_ID:
                        low_ids.append(v)
                elif isinstance(v, str) and v.isascii() and v.isdigit():
                    if int(v) < MIN_SAFE_INIT_ID:
                        low_ids.append(v)
            if low_ids:
                errors.append(
                    f'[初始化首列存在低位业务ID] {init_xlsx.name} 的 Sheet {sheet} 首列 {pk_col} '
                    f'存在低于安全阈值 {MIN_SAFE_INIT_ID} 的数值 ID（可能误删环境业务数据），'
                    f'样例: {low_ids[:10]}'
                )
            dup_pks = [k for k, cnt in Counter(pk_vals).items() if cnt > 1 and k not in ('', None) and not isinstance(k, bool)]
            if dup_pks:
                errors.append(
                    f'[初始化首列清理键重复] {init_xlsx.name} 的 Sheet {sheet} 首列 {pk_col} 存在重复值 {dup_pks}，请确保首列为唯一单列清理键'
                )

    for temp_py in repo_root.glob('_*.py'):
        errors.append(f'[根目录遗留临时脚本] 发现 {temp_py.name}，必须删除')

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description='Audit API test module compliance.')
    parser.add_argument(
        '--repo-root',
        default=None,
        help='测试工程根目录（含 common/、apis/、settings.py）。默认按同级布局推导：'
             '<test-league-platform-ai>/.codex/skills/api-test-implementation/scripts 的上四级目录的兄弟目录 test-league-platform',
    )
    parser.add_argument('--test-file', required=True)
    parser.add_argument('--case-xlsx', required=True)
    parser.add_argument('--init-xlsx', default='')
    parser.add_argument('--api-type', choices=['auto', 'query', 'write', 'write_insert'], default='auto')
    parser.add_argument('--max-functions', type=int, default=None)
    parser.add_argument('--max-lines', type=int, default=None)
    parser.add_argument('--max-handlers', type=int, default=None)
    args = parser.parse_args()

    # scripts -> api-test-implementation -> skills -> .codex -> <test-league-platform-ai>
    ai_repo_root = Path(__file__).resolve().parents[4]
    repo_root = (
        Path(args.repo_root).resolve()
        if args.repo_root
        else ai_repo_root.parent / 'test-league-platform'
    )
    if not (repo_root / 'settings.py').is_file():
        parser.error(
            f'未找到测试工程根目录：{repo_root}（应有 settings.py）。'
            '请显式传入 --repo-root <test-league-platform 目录>'
        )
    test_file = Path(args.test_file).resolve()
    case_xlsx = Path(args.case_xlsx).resolve()
    init_xlsx = Path(args.init_xlsx).resolve() if args.init_xlsx else None

    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from common.data import api_test_data  # noqa: E402

    has_init_fixture = bool((init_xlsx and init_xlsx.exists()) or _has_conftest_init_fixture(test_file))
    cases_preview = api_test_data(case_xlsx)
    resolved_type = _resolve_api_type(cases_preview, args.api_type, has_init_fixture)
    defaults = API_THRESHOLDS[resolved_type]

    max_functions = args.max_functions if args.max_functions is not None else defaults['max_functions']
    max_lines = args.max_lines if args.max_lines is not None else defaults['max_lines']

    all_errors: list[str] = []
    all_notes: list[str] = []
    py_errors, defined_func_names = audit_python_file(
        test_file,
        max_functions,
        max_lines,
        resolved_type=resolved_type,
        has_init_fixture=has_init_fixture,
        notes=all_notes,
    )
    all_errors.extend(py_errors)
    all_errors.extend(
        audit_workbooks(
            repo_root,
            case_xlsx,
            init_xlsx,
            defined_func_names=defined_func_names,
            api_type=resolved_type,
            max_handlers=args.max_handlers,
            notes=all_notes,
        )
    )

    if all_errors:
        print(f'=== AUDIT FAILED ({resolved_type}) ===')
        for err in all_errors:
            print(' -', err)
        sys.exit(1)
    print(f'=== AUDIT PASSED ({resolved_type}) ===')
    for note in all_notes:
        print(' *', note)


if __name__ == '__main__':
    main()
