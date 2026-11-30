# 修改告警异常详情接口自动化实施方案

> API-001：`POST /data-backend/monitor/attribution-desc`（内部 `POST /monitor/attribution-desc` · `updateMonitorAttributionDesc`）  
> 方案状态：`ready`（已按统一规范收敛为 36 条单接口纯业务用例、4 个函数、96 行、1 行 `test_` 入口，账号三列留空复用默认全权限账号）  
> 独立 SQL Oracle：[api-query-oracle.sql](./api-query-oracle.sql)（仅保留 Q1 基线快照与 Q2 单行还原）

## 一、范围和依据

### 1.1 上游依据与单接口职责边界

输入为 [接口测试方案](./api-test-plan.md)、[接口分析](./interface-analysis.md)、[ADC-001](./data-closures/ADC-001-异常详情修改读写与审计数据路径.md)、[DC-004](../../preanalysis/data-closures/DC-004-备注与异常详情修改数据闭包.md)、`liuyi` 原生标杆（[common/api.py](../../../../../../test-league-platform/common/api.py)、[common/data.py](../../../../../../test-league-platform/common/data.py)、[test_save_sporttery_match_remark.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_save_sporttery_match_remark.py)）及 [代码编写规则.md](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)。

按“单接口极简 `liuyi` 方案 A + 网关鉴权/权限统一收敛规范”明确边界：
- **核心覆盖（32 个测试点 → 36 条独立 Excel 用例）**：覆盖已确认全 `task_status`（0～4）、已解除三类初始态、连续两次覆盖与相同内容重复提交、相邻任务隔离与额外字段忽略、字符集/Emoji/1～300 长度与 301 超限/空格过滤、必填/null/空串/ASCII 与 Unicode 空白、任务不存在（`999999999`/`0`/`-1`）、确认态门禁（`0`/`NULL`/`3`）、参数类型错配与 int32 溢出（`code=400`）、双必填为 `null` 及空 body（`code=400`）。
- **明确裁剪与收敛项（对标 `liuyi` 与 `代码编写规则.md` 第 5 节第 19 条）**：① 网关级未登录拦截（`code=1002`）与菜单角色权限拦截（`code=1005`）统一收敛至鉴权/权限专项模块，本单接口不编写 `1002`/`1005` 用例，且 Excel `是否登录`/`用户名`/`密码` 列默认留空复用 `DataBff.login()` 默认全权限账号；② TP 12 跨接口 `GET /data-backend/monitor` 回显（不在写接口内跨接口调用）；③ TP 34 多线程并发（不在 Excel 串行脚本中引入 `ThreadPoolExecutor`/独立 `httpx.Client`）；④ TP 35～36 横切操作日志表 `toto_operation_record`（及 Envers `audit_task`），不与单接口写库校验耦合。

### 1.2 目标文件清单（相对于 `tests/test-league-platform/`）

| 目标文件路径 | 动作 | 职责说明 |
| --- | --- | --- |
| `data/init/告警管理基础数据.xlsx` | **新建（模块级共享）** | `MOD-07-02` 静态隔离基础闭包（8 张表按依赖顺序，主键号段 `97020001～97020112`、`AG070200001～AG070200012`） |
| `testsuites/data-bff/alert_management/__init__.py` | **新建** | 测试包标识 |
| `testsuites/data-bff/alert_management/conftest.py` | **新建（23 行）** | 标准四段式批量 `package` 级 fixture `alert_management_base_data`（不造账号、不改权限） |
| `data/data-bff/接口测试用例_修改告警异常详情.xlsx` | **新建（36 条）** | 标准 3-Sheet 结构，`是否登录`/`用户名`/`密码` 留空，`修改告警异常详情-参数` 直接使用 `taskId\|int` 与 `attributionDesc`（加无表头编号列） |
| `testsuites/data-bff/alert_management/test_update_monitor_attribution_desc.py` | **新建（96 行）** | 4 个顶层函数（3 个业务处理函数 + 1 行 `test_` 入口），全流程在生成器 `try...finally` 内完成校验与还原 |

---

## 二、独立预期与核验口径

1. **框架全量 JSON 静态比对**：所有 HTTP 状态码、成功响应 `{"code": 0, "message": "OK", "data": null}`、业务失败 `code=2` 及 BFF 包装 `code=400` 的完整 JSON 均直接写在 Excel `预期|json` 列，100% 交由 `DataBff.test()` -> `verify_response()` 比对。**严禁**在生成器中写 `expect['message'] = actual['message']` 动态改写预期。
2. **数据库落库与零变更核验（Q1/Q2）**：
   - **Q1** 按 `task_id BETWEEN 97020101 AND 97020112` 查询 12 条基线任务全部业务列与审计列：
     - `code == 0`：基于 `copy.deepcopy(before)` 仅更新目标行的 `attribution_desc = params['attributionDesc'].strip(' \t\r\n')`、`update_account = case_dict['用户名'] or data_bff.username` 与 `update_time`，用 `compare_result` 一次核验目标单列更新、目标非目标列（`task_remark`、`attribution_title`、`confirm_result`、`task_status` 等）未篡改及相邻任务 `97020109` 全列完全隔离；
     - `code != 0`：用 `compare_result([(before, after, '失败请求数据库零变更')])` 一次核验全区间零修改。
   - **Q2** 供 `assert_attribution_desc_repeat` 取得单行原始快照，在二次请求后核验最终落库文本并于 `finally` 精确恢复。

---

## 三、数据准备与清理

1. **造数决策（§2.1）**：选用模块级 `data/init/告警管理基础数据.xlsx` + generator 内 `try...finally` `DB_CONN.update` 精确恢复。12 条 `task` 正交基线一次覆盖 `confirm_result=1`（`task_status=0..4`，`97020101～97020105`）、`confirm_result=2`（非空/`""`/`NULL`，`97020106～97020108`）、相邻对照任务 B（`97020109`）及非法确认态 `0`/`NULL`/`3`（`97020110～97020112`），均使用固定整数主键 `97020101～97020112`。
2. **账号与模块 `conftest.py` 职责分离**：测试账号与全权限动态赋权由根级 `conftest.py` 的 `prepare_account()` 统一管理（`data/account/初始化用户_刘家孜.xlsx` 全权限角色 `权限` 列留空动态查询 `toto_permission`）；本模块 `conftest.py` 仅定义 1 个标准四段式批量 fixture（通用读取 → `DB_CONN.insert(sheet, rows)` → `yield` → `finally` 逆序 `DB_CONN.delete(sheet, created[sheet])`），零映射常量、零分支、零私有 helper、零权限操作。
3. **单用例恢复归属**：`assert_attribution_desc_update` 与 `assert_attribution_desc_repeat` 各自在 `try...finally` 内通过 `DB_CONN.update('task', target_before, {'task_id': task_id})` 无条件恢复修改过的基线行，确保任意单条 `-k` 运行与两轮全量串行执行零残留、零漂移。

---

## 四、测试点到实施映射（36 条核心用例）

| 场景组 / 测试点序号 | 基线与核心判据 | `处理数据` 表达式 | 条数 |
| --- | --- | --- | --- |
| **A：已确认全子状态修改**<br>TP `1～5` | `taskId=97020101～97020105`；断 `code=0` 及单列持久化、非目标列与相邻行不变 | `assert_attribution_desc_update(case_dict, data_bff)` | 5 |
| **B：已解除三类初始态修改**<br>TP `6～8` | `taskId=97020106～97020108`（原非空/`""`/`NULL`）；断 `code=0` 及单列更新 | `assert_attribution_desc_update(case_dict, data_bff)` | 3 |
| **C：连续两次提交与重复提交**<br>TP `9～10` | `taskId=97020101`；TP 9 两次不同文本覆盖，TP 10 两次同文本幂等；均核验二次响应与最终落库并恢复 | `assert_attribution_desc_repeat(case_dict, data_bff)` | 2 |
| **D：相邻隔离与忽略额外字段**<br>TP `11` | `taskId=97020101`，注入 `taskRemark='篡改备注'`；断目标非目标列与相邻 `97020109` 全列不变 | `set_param(case_dict, data_bff, 'taskRemark', '篡改备注')` | 1 |
| **E：字符集、边界与空格过滤**<br>TP `13～18` | `taskId=97020101`；含特殊符号换行（13）、300 UTF-16 Emoji（14）、1/300 边界（15/16）、301 超长拒（17）及首尾空格裁剪（18） | `assert_attribution_desc_update(case_dict, data_bff)` | 6 |
| **F：必填、null、空串与空白拦截**<br>TP `19～26` | 缺 `taskId`（19 留空）、`taskId=null`（20）、缺 `attributionDesc`（21 用 `set_param` 弹键）、`null`（22）、已确认/已解除空串（23/24A/24B）、ASCII/Unicode 空白（25/26）；断 `code=2` 零变更 | TP 21：`set_param(case_dict, data_bff, 'attributionDesc')`<br>其余：`assert_attribution_desc_update(case_dict, data_bff)` | 9 |
| **G：存在性、确认态门禁与格式错**<br>TP `27～33` | `999999999`/`0`/`-1`（27A～27C），确认态 `0`/`NULL`/`3`（`97020110～97020112`，28～30），`taskId='abc'`（31A 用 `set_param`）、`2147483648` 溢出（31B，静态 400 JSON），双必填为 `null`（32，静态 `code=2`），双空留空发空 body（33，静态 400 JSON） | TP 31A：`set_param(case_dict, data_bff, 'taskId', 'abc')`<br>其余：`assert_attribution_desc_update(case_dict, data_bff)` | 10 |

---

## 五、Excel、脚本与执行

### 5.1 Excel 用例工作簿设计（`data/data-bff/接口测试用例_修改告警异常详情.xlsx`）

1. **`接口路径`**：`修改告警异常详情` → `/data-backend/monitor/attribution-desc`
2. **`修改告警异常详情`**（36 行）：表头为 `测试内容`、`处理数据`、`请求方式`、`是否登录`、`用户名`、`密码`、`预期\|json`、`描述`；`是否登录`、`用户名`、`密码` 三列统一留空复用默认全权限账号；所有响应预期（含 HTTP 200 下 BFF 包装 `code=400`）均填静态完整 JSON。
3. **`修改告警异常详情-参数`**（36 行）：表头为 `taskId\|int`、`attributionDesc`、`''`（最右侧无表头编号列，防止 TP 33 双空行触发 `common/data.py` L960 提前截断）。
   - `taskId\|int` 直接填固定主键 `97020101～97020112`、`999999999`、`0`、`-1`、`2147483648`、`'null'` 或留空 `''`；框架自动完成整数/空值转换，**Python 入口无需查库换算 ID**。

### 5.2 Python 测试脚本设计（`test_update_monitor_attribution_desc.py` · 4 函数、96 行）

| # | 完整函数签名 | 职责 | 覆盖数 |
| --- | --- | --- | --- |
| 1 | `assert_attribution_desc_update(case_dict: CaseDict, data_bff: DataBff)` | **唯一主处理函数**：处理缺键/空 body 清空、拍 `97020101～97020112` 快照、`yield` 后按 `code==0` / `!=0` 执行 `compare_result`（以 `case_dict['用户名'] or data_bff.username` 校验落库操作人），`finally` 还原 `target_before` | **31 条** |
| 2 | `set_param(case_dict: CaseDict, data_bff: DataBff, key: str, value=None)` | **通用前置参数变体（对标 `liuyi` `set_none`）**：按需删除或覆写非约束值后 `yield from assert_attribution_desc_update(case_dict, data_bff)` | **3 条** |
| 3 | `assert_attribution_desc_repeat(case_dict: CaseDict, data_bff: DataBff)` | **二次 POST 生命周期**：`yield from` 复用主函数后记录原行，用 `data_bff.session` 发第二次 POST，核验二次响应与最终落库并在 `finally` 还原 | **2 条** |
| 4 | `test_update_monitor_attribution_desc(data_bff: DataBff, alert_management_base_data, case_dict: CaseDict)` | **严格 1 行 Pytest 入口**：`data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))` | 全部 **36 条** |

---

## 六、实施前门禁和验证

1. `python -m py_compile` 检查 `audit_test_module.py`、`conftest.py` 与 `test_update_monitor_attribution_desc.py`。
2. 升级后的 `audit_test_module.py --api-type auto`（自动识别 `write`：函数 `<= 4`、行 `<= 115`、`test_` 严格 1 行）：本模块输出 `=== AUDIT PASSED (write) ===`。
3. Excel 三重读回：Microsoft Excel COM 打开 + `pylightxl` + `api_test_data()` 核对 36 条用例、账号三列全空及 `taskId\|int` 整数/None 转换。
4. `pytest --collect-only` 收集 36 项；连续两轮全量串行 `pytest -v`（实测 `36 passed` × 2）及代表性 `-k` 单测；跑后 8 表零残留与 `git status --short` 复核。
