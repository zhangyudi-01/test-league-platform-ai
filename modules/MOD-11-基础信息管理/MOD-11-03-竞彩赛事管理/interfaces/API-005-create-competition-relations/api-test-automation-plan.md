# 竞彩赛事批量匹配接口自动化实施方案

> API-005：`POST /data-backend/relations/sporttery/competition`（内部 `POST /relations/sporttery/competition` · `matchCompetitions`，管理端 BFF 代理：`mirrorRestPost_12`）  
> 方案状态：`awaiting-review`（待用户审阅确认后进入 `api-test-implementation`；已按 W1 `liuyi` 极简写接口架构收敛为 30 个保留测试点 → 57 条独立 Excel 用例、**4 个顶层函数（3 个按成功/失败/日志分流的处理函数 + 严格 1 行 `test_` 入口）**、单处理函数 ≤ 40 行、**0 `set_param`、0 处 `data_bff.session`、0 `__defaults__` 反射、0 共享审计表删除**，账号三列留空复用默认全权限账号）  
> 独立 SQL Oracle：[api-query-oracle.sql](./api-query-oracle.sql)（Q1～Q5 平铺只读参数化短查询）

## 一、范围和依据

### 1.1 上游依据与单接口职责边界

输入为 [API-005 接口测试方案](./api-test-plan.md)（38 个测试点；上游已由用户明确启动 `api-test-automation-design`，本阶段只读引用不改写上游文档）、[API-005 接口分析](./interface-analysis.md)、[API-005 问题确认清单](./clarification-questions.md)、[ADC-001 批量匹配操作日志写入路径](./data-closures/ADC-001-批量匹配操作日志写入路径.md)、[DC-005 批量写入及审计边界](../../preanalysis/data-closures/DC-005-批量写入及审计边界.md)、[FC-002 批量匹配和权限日志](../../preanalysis/context-cards/FC-002-批量匹配和权限日志.md)、[模块问题清单](../../preanalysis/03-clarification-questions.md)、[实库结构探查工具](../../../../../tools/db_schema/db_inspect.py)（基于 2026-12-02 本地实库缓存元数据）、[AST 审计脚本](../../../../../.codex/skills/api-test-implementation/scripts/audit_test_module.py)、[api-query-oracle.sql](./api-query-oracle.sql)，以及测试工程规范与 `liuyi` 标杆（[AGENTS.md](../../../../../../test-league-platform/AGENTS.md)、[代码编写规则.md](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)、[common/api.py](../../../../../../test-league-platform/common/api.py)、[common/data.py](../../../../../../test-league-platform/common/data.py)、[test_update_monitor_attribution_desc.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/test_update_monitor_attribution_desc.py)、[alert_management/conftest.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/conftest.py)、[test_save_sporttery_match_remark.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_save_sporttery_match_remark.py)）。本设计仅静态规划产物，未连接在线数据库、未调用真实 HTTP 接口，也不进入脚本实施阶段。

按“单接口极简 `liuyi` W1 架构 + 统一网关鉴权收敛规范”划清实施边界：

- **核心覆盖（30 个保留测试点 → 57 条独立 Excel 用例）**：完整覆盖 TP 1～8、TP 10（数据库非目标表零变更部分）、TP 11～12、TP 14～22、TP 24～30、TP 33（6 条 Excel 直写 `code=400` 覆盖全部 3 个 DTO 字段）与 TP 35～36，涵盖足球/篮球单项与多项写入及输入序对齐、增量追加、跨来源多对多/非竞彩 `source_type`/跨运动同号隔离、非目标表（`sporttery_*_league`/`m_competition`/`r_basic_data`）不变性、入参与库内重复匹配及按输入序报首冲突整批回滚、空白简称回退 ID、来源/目标不存在与足/篮物理删除残留对称拒绝及跨运动报错、0 字节空请求体与全必填字段校验、框架 `code=400` 反序列化错误、`audit_r_sporttery_basic_data` Envers 审计修订及 BFF `toto_operation_record` 操作日志按批记账。
- **网关鉴权收敛**：统一未登录拦截（`code=1002`）与 `#149` 菜单角色权限拦截（`code=1005`）已在 `api-test-plan.md` 收敛至 `MOD-15` 鉴权/权限专项；本单接口 Excel 主表 `是否登录`、`用户名`、`密码` 三列统一留空，默认复用 `DataBff.login()` 全权限账号与根级 `prepare_account()` 动态全权限初始化，严禁在模块 `conftest.py` 自建账号或临时改权。

### 1.2 目标文件清单（相对于 `tests/test-league-platform/`）

| 目标文件路径 | 动作 | 职责说明 |
| --- | --- | --- |
| `data/init/竞彩赛事管理基础数据.xlsx` | **新建或按子号段合并（模块级共享）** | `MOD-11-03` 模块静态隔离基础闭包；`API-005` 独占子号段 `91103501～91103599`（与大整型 `BIGINT 911035000001`），按依赖顺序组织 4 张表；若实施时同模块 `API-001`～`API-004` 已先落此文件，则合并子号段共用同一 Workbook |
| `testsuites/data-bff/sporttery_competition/__init__.py` | **新建或复用** | 测试包标识文件 |
| `testsuites/data-bff/sporttery_competition/conftest.py` | **新建（约 23 行）或零修改复用** | 唯一 `package` 级标准四段式批量 fixture `sporttery_competition_base_data`（通用读取 → `DB_CONN.insert` → `yield` → 逆序 `DB_CONN.delete`；零表映射常量、零分支、零造账号） |
| `data/data-bff/接口测试用例_竞彩赛事批量匹配.xlsx` | **新建（57 条）** | 标准 3-Sheet 结构，账号三列留空，参数 Sheet 表头为 `sportId\|int`、`sportteryLeagueId\|int`、`manualCompetitionIds\|json` 及最右侧无表头编号列 `''` |
| `testsuites/data-bff/sporttery_competition/test_create_sporttery_competition_relations.py` | **新建（≤ 115 逻辑行）** | **4 个顶层函数**（`assert_match_fail` + `assert_match_success` + `assert_match_with_log` + 严格 1 行 `test_` 入口；**0 `set_param`、0 处 `data_bff.session`、0 `__defaults__` 反射、0 共享审计表删除**），单函数 ≤ 40 行 |

### 1.3 裁剪项、已知实现偏差与环境前置

1. **裁剪与等效映射清单（38 个测试点全覆盖追溯，不设 `pytest.skip` 桩代码）**：
   - **TP 9（伪造 DTO 不存在的 `sourceType`/`createAccount`/`version` 字段）——已确认裁剪**：入参为仅含 3 个字段的独立 DTO（`SportteryCompetitionMatchRequest`，不含此 3 个属性），Jackson 全局配置直接丢弃未知键，且 TP 1～5 已验证入库强制落 `source_type=4`、`create_account=登录账号`、`version=0`；不为无业务检出价值的 DTO 未知键引入 `set_param`。
   - **TP 33 冗余 `'abc'` 字母串子项（`sportId='abc'`/`sportteryLeagueId='abc'`，2 行）——已确认等价收敛**：TP 33 其余 **6 条**无需 `set_param`、直填 Excel 的用例已覆盖全部 3 个 DTO 字段的 Jackson `code=400` 反序列化路径（`sportId=2147483648` 溢出、`sportteryLeagueId='9223372036854775808'` 溢出、`manualCompetitionIds` 为 `"101"`/`[1.5]`/`["abc"]`/`[2147483648]`），裁掉 2 条冗余 `'abc'` 后彻底省去 `set_param`，全脚本收敛为 **2 函数**。
   - **TP 10 跨接口 HTTP 读回部分（部分裁剪）**：按单接口脚本禁令（严禁在写接口脚本中调用另一查询接口），不在本脚本内调用 `API-001`/`API-002` GET 接口；TP 10 的来源联赛 `update_time`、`m_competition` 传统状态标志与 `r_basic_data` 零变更校验完整自动化，跨接口写后读回（匹配提交 → 候选区刷新已匹配置顶 → 返回列表页状态变已匹配且 `updateTime` 不变）统一交由模块端到端 / `functional-residual-test-point`（功能残余阶段）承接验收。
   - **TP 13（同步单库写接口连续两次提交）——已确认裁剪**：本接口为纯同步单 MySQL 事务（无缓存更新/失效、无异步队列落库），正常写后落库已由 TP 1～5 核验，库内重复冲突与整批回滚已由 TP 12/14/15 通过前置数据库状态覆盖（与 `liuyi` `test_competition_pipei_post.py` 一致），真实双击并发风险归属 TP 37 并发专项；故取消 `assert_competition_match_repeat(case_dict, data_bff)`，全脚本实现 **0 函数传 `data_bff`、0 处手写 `data_bff.session`**。
   - **TP 23（JSON `null` 原始体）、TP 31（畸形 JSON + 双 `Content-Type`）、TP 32（纯空白体 + 双 `Content-Type`）、TP 34（`Content-Type: text/plain`）（4 个 TP 整点裁剪）**：`common/api.py` L163/L168～L171 将字符串 `json=` 二次序列化且未将 `content_type` 写入 HTTP `Content-Type` 头，同时框架规范禁止在 `test_` 入口手写 `set_options`、私建独立 `httpx.Client` 或擅改公共 `common/api.py`。以上 4 个原始报文/请求头契约点移交支持自定义原始字节与头部的 HTTP 契约专项测试（或公共框架扩展后补入），仍保留 **§7.1.1 偏差 #4** 权威预期（HTTP `200` `code=400` + 1 条失败日志）。
   - **TP 37（同来源并发重复/重叠匹配）、TP 38（同来源并发不重叠批次串行化）（2 个 TP 整点裁剪）**：按单接口脚本禁令与 `audit_test_module.py` AST 门禁（禁止 `ThreadPoolExecutor`/`threading`/`multiprocessing`/`asyncio` 与独立 `httpx.Client`），移交批准隔离环境下的并发专项/后端集成测试；保留 **§7.1.1 偏差 #3** 权威预期（`code=2`、`"{简称}已匹配"`，非 `code=31`）与只读巡检 SQL `Q5`。
   - **TP 24（空 JSON 对象 `{}`）等效映射**：按框架规范（严禁为 `{}` 规划 `set_options(content=b'{}')`），在 Excel 中映射为三必填字段全填 `'null'`（发送 `{"sportId": null, "sportteryLeagueId": null, "manualCompetitionIds": null}`），各单字段缺失由 TP 25、TP 27、TP 28 分别独立验证。
   - **横切审计断言保留确认（Q3 `audit_r_sporttery_basic_data` 与 Q4 `toto_operation_record`）**：依据 `api-test-automation-design` 规范例外条款（方案明确要求审计核验时允许纳入）与反代码妥协原则，本方案在 `assert_competition_match` 主函数内同步执行 Q3（TP 1～5 核验 `revtype=0` 新增修订以暴露偏差 #2）与 Q4（核验 `ADC-001` TP 35/36 全列日志及 TP 22 0 字节空体失败日志以暴露偏差 #1），不单拆日志函数、不超 W1 4 函数/115 行门禁。因该两项缺陷尚未修复，实测成功用例与 TP 22 将如实失败报缺；提请用户审阅确认维持该严格暴露口径。

2. **4 项已知实现偏差处理汇总（对应 `interface-analysis.md` §7.1.1，严禁迁就缺陷篡改预期）**：

| 偏差编号 | 现行代码/实库偏差 | 权威预期（坚持断言） | 在本自动化设计中的落点 |
| --- | --- | --- | --- |
| **偏差 #1** | BFF `OperationLogAspect.setRequestValue` 未判空导致 0 字节空请求体抛 NPE 跳过 `toto_operation_record` 落库 | 进入代理的 0 字节空体（`code=2` `"请求体不能为空"`）亦写 1 条 `result="失败"` 日志 | **保留**：TP 22 在 `assert_competition_match` 内经 Q4b 强制断言新增 1 条失败日志，实测零新增即暴露缺陷 |
| **偏差 #2** | `RSportteryBasicDataEntity` L25 私自 `@AuditOverride(..., isAudited = false)` 禁用 Envers 且未映射 `@Version` | 成功新增每条关系同步向 `audit_r_sporttery_basic_data` 写 1 条 `revtype=0` 修订 | **保留**：TP 1～5 成功分支经 Q3 强制断言 `revtype=0` 增量，实测零新增即暴露缺陷 |
| **偏差 #3** | `2026-12-02` 实库 `r_sporttery_basic_data` 缺四元联合唯一索引，且源码未捕获 `DataIntegrityViolationException` 风险返 `code=31` | 重复或并发唯一键冲突统一返回 `code=2`、`"{简称}已匹配"` 并整批回滚 | **保留预期、移交专项**：TP 37 裁剪移交批准隔离并发专项（坚持 `code=2` 非 `code=31`），并保留只读 SQL Q5 巡检 |
| **偏差 #4** | BFF `TrimRequestWrapper` 在精确 `application/json` 下畸形 JSON 直抛 HTTP 500 漏记日志，纯空白被改写为 `"null"` 走 `code=2` | 非合法 JSON 经 BFF 统一返回 HTTP `200` `code=400` 并写 1 条失败日志 | **保留预期、移交专项**：TP 31/32 裁剪移交原始字节契约专项，坚持 `code=400` + 失败日志权威预期 |

3. **环境前置与实施前只读探针**：
   - 确认测试环境默认全权限账号已绑定 `#149`（`jcxxgl:jcssgl:match`）且 `data-bff` 权限缓存已生效（引用模块 `Q-008`）；
   - 实施前对目标库执行只读预检：确认主键号段 `91103501～91103599`、`911035000001`、前缀 `JC05*` 未被占用，且 `m_competition` 中 `sport_id IN (1, 2)` 下无已有 `TRIM(short_name_zh) = ''` 行（防止 `uk_short_name` 冲突）；
   - 实施前于目标环境对 TP 33 的 6 个 `code=400` 反序列化用例执行只读探针，取得 BFF 包装后的精确静态 `message` 后直接固化写入 Excel `预期\|json`，**严禁**在 Python 中动态读取或覆盖 `message`。

---

## 二、独立预期与核验口径

1. **框架全量 JSON 比对与独立组装规则**：
   - **成功用例（`code == 0`）**：Excel `预期\|json` 列写骨架 `{"code": 0, "message": "OK", "data": {}}`。`yield` 后仅从数据库 Q1 增量行 `new_rows`（`after` 减去 `before`）构建 `id_by_comp = {r['manual_competition_id']: r['relation_id'] for r in new_rows}`（**绝不读取 `actual['data']`**），组装 `case_dict['预期']['data'] = {'mappedCount': len(manual_ids), 'relations': [{'relationId': id_by_comp.get(cid), 'manualCompetitionId': cid} for cid in manual_ids]}`，交由 `DataBff.test()` → `verify_response()`（`json_tools.diff`）严格比对顶层结构、`mappedCount`、`relations` 顺序、主键与精确字段集合（自动拒绝任何多余 `version`/`sourceType`/时间字段）。
   - **业务失败（`code=2`）与反序列化失败（`code=400`）**：Excel `预期\|json` 直接固化静态完整 JSON，100% 交由框架比对；**严禁**在生成器写 `expect['message'] = actual['message']`，**严禁**在 `yield` 后手写 `assert actual['code'] == ...` 或 `assert actual['message'] == ...`。
2. **只读 SQL Oracle（`Q1～Q5`）与 `compare_result` 核验分工**：
   - `test_create_sporttery_competition_relations.py` 内顶层 `*_SQL` 常量严格只写 `SELECT ... FROM ...`（不含 `WHERE`/`ORDER BY`/`LIMIT`），查询条件与排序在函数内参数化拼接或通过 `DB_CONN.sql_args_query` 组装。
   - **Q1（`r_sporttery_basic_data` 受测来源号段全量快照）**：`code == 0` 时核验仅新增 `len(manual_ids)` 条记录（`source_type=4`、`sport_id`、`sporttery_league_id`、`manual_competition_id`、`version=0`、`create_account == update_account == account`、`create_time`/`update_time` 非空），同时以 `compare_result` 核验原有基线行、跨来源行、非竞彩 `source_type=1` 行、跨运动同号行及物理删除残留行完全一致；`code != 0` 时以 `compare_result([(before_rel, after_rel, '失败请求关系表零变更')])` 核验整批回滚零部分写入。
   - **Q2a / Q2b / Q2c（非目标主表与传统关系表零变更）**：在 `assert_match_success` 中按当前请求的 `sportteryLeagueId` 与 `manualCompetitionIds` 动态作用域对比 `sporttery_football_league`/`sporttery_basketball_league`、`m_competition`（含 `nami_id_match_status`/`beitai_id_match_status`）及 `r_basic_data` 计数，不在 Python 顶部重复硬编码 `data/init` 全量主键元组。
   - **Q3（`audit_r_sporttery_basic_data` Envers 审计表）**：`code == 0` 时通过 `DB_CONN.count('audit_r_sporttery_basic_data', {'relation_id': new_ids, 'revtype': 0})` 核验新增 `len(manual_ids)` 条 `revtype=0` 审计记录（直接暴露 **偏差 #2**），只读不删。
   - **Q4a / Q4b（`toto_operation_record` 操作日志，不依赖 `operation_key1/2/3`）**：由 `assert_match_with_log(case_dict, data_bff)` 仅在代表性成功/失败用例（TP 3/4/12/14/21a/22）上叠加执行：`yield` 前记 `before_log_id`；`yield` 后读取框架原生 `account = case_dict.get('用户名') or data_bff.username`（严禁 `__defaults__` 反射），按 `record_id > before_log_id AND operation_code = 'jcxxgl:jcssgl:match' AND account = %s`（不依赖易漂移的跨机时钟过滤）核验新增恰好 **1 条**记录（`operation_module='基础信息管理'`、`operation_type='竞彩赛事匹配'`、`operation_code='jcxxgl:jcssgl:match'`、真实账号/分中心/角色/`operation_time`/`ipaddress` 非空）；成功时 `result='成功'`、`error_detail=None`，失败时 `result='失败'` 且 `error_detail` 含对应错误提示（直接暴露 TP 22 **偏差 #1**），**严禁删除 `toto_operation_record` / `audit_r_sporttery_basic_data` / `revinfo` 共享审计历史**。

---

## 三、数据准备与清理

1. **造数决策（`代码编写规则.md` §2.1）**：选用 **模块级专用 `data/init/竞彩赛事管理基础数据.xlsx` + `package` 级四段式批量 fixture `sporttery_competition_base_data` + generator `try...finally` 精确清理新建 `relation_id`**。原因：项目尚无竞彩联赛与竞彩关系业务创建函数，且本接口强依赖精确控制的多组正交关系（足/篮同号 `91103505`、`BIGINT > int32` `911035000001`、单侧独有 `91103506`/`91103507`、物理删除残留 `91103598`、非竞彩 `source_type=1` 预置、以及 `short_name_zh=''`/`'   '` 隔离样本），专用静态基线配合单用例精确删新是总复杂度最低且零环境依赖的方案。
2. **4 张正交基线表设计（主键号段 `91103501～91103599`、`911035000001`，依赖顺序 1→4）**：

| 插入顺序 | Sheet / 物理表 | 首列清理键 | 核心正交数据规划（均采用静态隔离主键与唯一前缀） |
| --- | --- | --- | --- |
| 1 | `sporttery_football_league` | `league_id\|int` | **6 行**：`91103501`（未匹配主目标）、`91103502`（部分已匹配供增量追加/单项重复/空串冲突）、`91103503`（预置2项冲突供按序首冲突/混批回滚）、`91103504`（其他竞彩来源对照）、`91103505`（足篮同号且足球侧未匹配）、`91103506`（仅足球存在供跨运动错配）；`91103598` 刻意缺席模拟物理删除、`91103599` 不存在；`update_time` 固定 `'2026-11-01 10:00:00'` |
| 2 | `sporttery_basketball_league` | `league_id\|int` | **3 行**：`911035000001`（未匹配且超 `int32` 上限的主目标）、`91103505`（足篮同号且篮球侧已匹配 `91103511`/`91103516`）、`91103507`（仅篮球存在供跨运动错配）；`91103598` 刻意缺席模拟篮球物理删除、`91103599` 不存在；`update_time` 固定 `'2026-11-01 10:00:00'` |
| 3 | `m_competition` | `competition_id\|int` | **10 行**：足球 `91103501～91103504`（`short_name_zh` 为 `JC05足A`～`JC05足D`）与 `91103506`（`short_name_zh=''` 空串样本，全称 `JC05足空简称全`）；篮球 `91103511～91103513`（`JC05篮A`～`JC05篮C`）与 `91103516`（`short_name_zh='   '` 纯空白样本，避开足球同键 `uk_short_name` 冲突，全称 `JC05篮空白全`）；冰球 `91103521`（`sport_id=14`，`JC05冰A`）；`nami_id_match_status=0`、`beitai_id_match_status=0`、`update_time='2026-11-01 10:00:00'`；`91103599` 刻意缺席 |
| 4 | `r_sporttery_basic_data` | `relation_id\|int` | **10 行（`91103501～91103510`）**：① `91103502->91103501`；②③ `91103503->91103502`、`91103503->91103503`（且 `91103502 < 91103503`，供传入 `[91103501, 91103503, 91103502, 91103504]` 验证按输入序先报 `JC05足C已匹配`）；④ `91103504->91103501`（他源对照）；⑤ `source_type=1` 的 `91103501->91103504`（非竞彩隔离）；⑥ 篮球 `91103505->91103511`；⑦ 足球物理删除残留 `91103598->91103501`；⑧ 空串简称 `91103502->91103506`；⑨ 空白简称篮球 `91103505->91103516`；⑩ 篮球物理删除残留 `91103598->91103511`（`sport_id=2`） |

3. **双轨清理与只读边界**：
   - **Track A（模块级共享基线）**：`sporttery_competition_base_data` 在 `finally` 中严格按 `r_sporttery_basic_data → m_competition → sporttery_basketball_league → sporttery_football_league` 逆序调用 `DB_CONN.delete(sheet, created[sheet])` 批量清除全部基线行。
   - **Track B（单用例增量清理）**：`assert_match_success` 在 `finally` 中仅按 `new_ids`（本次新建且排除原有 `before_ids` 后的 `relation_id` 集合）执行 `DB_CONN.delete('r_sporttery_basic_data', {'relation_id': new_ids})`，不按 `manual_competition_id` 清理、不修改既有主数据；`audit_r_sporttery_basic_data`、`revinfo` 与 `toto_operation_record` 仅只读核验、严禁删除共享审计历史。

---

## 四、测试点到实施映射（38 个测试点：30 保留 → 57 条独立用例 + 8 裁剪）

| 场景组 / 测试点序号 | 基线目标与核心判据 | `处理数据` 表达式 | 展开条数 |
| --- | --- | --- | --- |
| **A：足球/篮球单多项成功、增量追加与 Envers 审计**<br>TP `1～5` | TP 1 足球单项（`91103501 -> [91103501]`）；TP 2 篮球单项大整型（`911035000001 -> [91103511]`）；TP 3 足球三项非升序（`91103501 -> [91103503, 91103501, 91103502]`，叠加 Q4 成功日志）；TP 4 篮球三项非升序（`911035000001 -> [91103512, 91103513, 91103511]`，叠加 Q4 成功日志）；TP 5 增量追加（`91103502 -> [91103502, 91103503]`，断原 `relation_id=91103501` 不变）；均核验 Q1/Q2/Q3（`revtype=0` 暴露偏差 #2） | `assert_match_success(case_dict, data_bff)`（TP 1/2/5）<br>`assert_match_with_log(case_dict, data_bff)`（TP 3/4） | **5** |
| **B：多对多、非竞彩、跨运动同号隔离与非目标表不变**<br>TP `6～8、10`（TP 10 仅 DB 部分） | TP 6 他源已匹配再匹配（`91103501 -> [91103501, 91103502]` 保留 `91103504->91103501`）；TP 7 非竞彩 `source_type=1` 隔离（`91103501 -> [91103504]`）；TP 8 跨运动同号（`sportId=1, 91103505 -> [91103501]` 不改篮球 `91103505`）；TP 10 非目标表快照不变性（`91103501 -> [91103502, 91103503]`，独立请求负载避免同参数重复） | `assert_match_success(case_dict, data_bff)` | **4** |
| **C：重复匹配、原子回滚、输入序首冲突与空白简称回退**<br>TP `11～12、14～16` | TP 11 入参重复 `[91103501, 91103501]` 与 `[91103501, 91103502, 91103501]`（2 行）；TP 12 库内单项重复（`91103502 -> [91103501]` → `JC05足A已匹配`，叠加 Q4 失败日志）；TP 14 混批首冲突（`91103503 -> [91103501, 91103503, 91103502, 91103504]` → `JC05足C已匹配` 整批回滚，叠加 Q4 失败日志）；TP 15 篮球混批回滚（`91103505 -> [91103512, 91103511]` → `JC05篮A已匹配`）；TP 16 空串 `91103506`（足球）与纯空白 `91103516`（篮球）回退 ID `"{id}已匹配"`（2 行） | `assert_match_fail(case_dict)`（TP 11/15/16）<br>`assert_match_with_log(case_dict, data_bff)`（TP 12/14） | **7** |
| **D：来源与目标存在性及跨运动校验**<br>TP `17～21` | TP 17 足/篮不存在来源 `91103599`（2 行）；TP 18 足/篮已物理删除但留有关系的 `91103598`（`竞彩赛事不存在` 且残留关系不变，2 行）；TP 19 足/篮分表互错 `91103507`（仅篮球）配 `sportId=1` 及 `91103506`（仅足球）配 `sportId=2`（2 行）；TP 20 单项 `[91103599]` 与混批 `[91103501, 91103599, 91103502]`（2 行）；TP 21 足球混篮球 `91103511`（叠加 Q4 失败日志）、足球混冰球 `91103521`、篮球混足球 `91103501` 整批回滚（3 行） | `assert_match_fail(case_dict)`（其余 10 行）<br>`assert_match_with_log(case_dict, data_bff)`（TP 21a） | **11** |
| **E：入参完整性、公共枚举排除值与 0 字节空请求体**<br>TP `22、24、25～30` | TP 22 0 字节空请求体（参数表全留空，断言 `code=2` `"请求体不能为空"` + Q4 失败日志暴露偏差 #1）；TP 24 等效全 `null`；TP 25 缺 `sportId` 与 `sportId=null`（2 行）；TP 26 公共枚举排除值 `3/6/13/14` 及 `0/-1/99`（7 行）；TP 27 `sportteryLeagueId` 缺失/`null`/`0`/`-1`（4 行）；TP 28 `manualCompetitionIds` 缺失/`null`/`[]`（3 行）；TP 29 `[null]`/`[91103501, null]`（2 行）；TP 30 `[0]`/`[-1]`/`[91103501, 0]`/`[91103501, -5]`（4 行） | `assert_match_with_log(case_dict, data_bff)`（TP 22）<br>`assert_match_fail(case_dict)`（其余 23 行） | **24** |
| **F：JSON 字段类型不匹配与整型溢出**<br>TP `33` | `sportId=2147483648`（`int32` 溢出）、`sportteryLeagueId='9223372036854775808'`（Excel 文本写防精度截断，经 `int()` 转 `int64` 溢出）、`manualCompetitionIds` 为 `"101"`/`[91103501.5]`/`["abc"]`/`[2147483648]`（直接由 `manualCompetitionIds\|json` 表达，6 行全覆盖 3 个 DTO 字段的 `code=400` 路径，收敛掉 2 条冗余 `'abc'` 见 §1.3）；均静态固化探针确认的 `code=400` 预期 | `assert_match_fail(case_dict)` | **6** |
| **G：BFF 操作日志按批 1 条与失败全列核验**<br>TP `35～36` | 复用 Group A（TP 3/4 三目标批量成功）与 Group C/D/E（TP 12/14/21a/22 业务失败）通过 `assert_match_with_log` 经 `yield from` 叠加 Q4 全列统一断言，不额外复制相同请求用例 | `assert_match_with_log(case_dict, data_bff)` | **0**（复用） |
| **H：裁剪项（不入 Excel）**<br>TP `9`、TP `10`（跨接口 GET）、TP `13`、TP `23/31/32/34`、TP `37/38` | TP 9 伪造 DTO 不存在字段裁掉（TP 1～5 已验服务端入库值）；TP 10 跨接口 GET 读回交由模块端到端 / `functional-residual-test-point` 承接验收；TP 13 同步单库二次连发已由 TP 12/14/15 前置库态与 TP 37 并发专项覆盖；TP 23/31/32/34 移交原始报文/自定义 `Content-Type` 契约专项（含偏差 #4）；TP 37/38 移交批准隔离并发专项（含偏差 #3 与 Q5 巡检） | 无（不写 `pytest.skip` 桩代码） | **0** |

---

## 五、Excel、脚本与执行

### 5.1 Excel 用例工作簿设计（`data/data-bff/接口测试用例_竞彩赛事批量匹配.xlsx`）

1. **`接口路径`**（1 行）：`竞彩赛事批量匹配` → `/data-backend/relations/sporttery/competition`
2. **`竞彩赛事批量匹配`**（57 行）：表头为 `测试内容`、`处理数据`、`请求方式`、`是否登录`、`用户名`、`密码`、`预期\|json`、`描述`；`请求方式` 全填 `POST`；`是否登录`、`用户名`、`密码` 三列统一留空复用默认全权限账号；成功行 `预期\|json` 填骨架 `{"code": 0, "message": "OK", "data": {}}`，失败行填静态完整 `code=2` 或 `code=400` JSON。
3. **`竞彩赛事批量匹配-参数`**（57 行）：表头严格仅含真实请求参数列与最右侧无表头编号列 `''`：
   `sportId\|int`、`sportteryLeagueId\|int`、`manualCompetitionIds\|json`、`''`。
   - **字段类型转换与空行截断规避**：
     - `sportId\|int`、`sportteryLeagueId\|int` 直接填静态整数、`'null'` 或空白 `''`（由 `assert_competition_match` 弹出 `''` 键实现字段省略与 TP 22 0 字节空体）；`9223372036854775808`（`int64` 溢出）用 `xlsxwriter.write_string()` 写入文本单元格防止 Excel 15 位浮点精度丢失，`Excel.__convert('int', ...)` 仍无损转为精确大整数；
     - `manualCompetitionIds\|json` 直接表达有序数组 `[91103503, 91103501, 91103502]`、`[]`、`null`、`[null]`、非正数元素、重复元素及 TP 33 的 `"101"`/`[1.5]`/`["abc"]`/`[2147483648]`；空白 `''` 经 `Excel.__convert('json', '')` 转为 `{}` 后由主函数按 `{}`/`None` 弹出省略键；
     - 最右侧无表头编号列 `''`（第 2～58 行填 `1～57`）确保 TP 22（前 3 列全空）不被 `common/data.py` L960 判定为全空行而提前 `break` 截断后续用例。

### 5.2 Python 测试脚本设计（`test_create_sporttery_competition_relations.py` · 4 函数、≤ 115 逻辑行，0 `set_param`、0 处 `data_bff.session`、0 `__defaults__`）

| # | 完整函数签名 | 职责说明 | 覆盖数 |
| --- | --- | --- | --- |
| 1 | `assert_match_fail(case_dict: CaseDict)` | **轻量单参失败校验（约 7 行，0 `data_bff`）**：清洗 `''`/`{}` 缺失键，按当前请求 `sportteryLeagueId` 范围核验 `r_sporttery_basic_data` 行数零新增 | **44 条** |
| 2 | `assert_match_success(case_dict: CaseDict, data_bff: DataBff)` | **成功持久化与非目标表核验（约 34 行）**：按当前请求的 `sportteryLeagueId` / `manualCompetitionIds` 拍关系表与非目标表快照，`yield` 后读 `data_bff.username` 回填 `预期['data']` 并核验新增字段、原有/跨来源/非竞彩/跨运动隔离、非目标表零变更及 Envers `revtype=0` 审计（暴露偏差 #2）；`finally` 仅按自建 `relation_id` 清理 `r_sporttery_basic_data` | **7 条**（另被 #3 复用 2 条） |
| 3 | `assert_match_with_log(case_dict: CaseDict, data_bff: DataBff)` | **代表用例叠加 BFF 操作日志只读核验（约 22 行）**：通过 `yield from` 复用 #2/#1，按 `record_id > before_log_id` 核验 `toto_operation_record` 按批 1 条（`operation_type='竞彩赛事匹配'`、`operation_code='jcxxgl:jcssgl:match'`、真实账号/角色/分中心与 `error_detail`，暴露 TP 22 偏差 #1），只读不删共享审计表 | **6 条**（TP 3/4/12/14/21a/22） |
| 4 | `test_create_sporttery_competition_relations(data_bff: DataBff, sporttery_competition_base_data, case_dict: CaseDict)` | **严格 1 行 Pytest 入口**：`data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))` | **全部 57 条** |

- **门禁合规性与执行策略**：4 个顶层函数（`<= 4`）、3 个处理函数（`<= 3`）、单处理函数物理行数 `<= 40`（`<= 75`）、逻辑行数 `<= 80`（`<= 115`）、**0 `set_param`、0 处 `data_bff.session`、0 `__defaults__` 反射、0 共享审计表删除**、0 个私有微函数、0 并发模块或独立 `httpx.Client`、0 动态改写 `message`；全部 57 条用例支持 `-k` 任意单条独立运行，实际执行必须全程串行（禁止并发执行）。

---

## 六、实施前门禁和验证

1. **设计审阅停点**：本方案状态为 `awaiting-review`，须待用户审核确认裁剪项（TP 10 跨接口读回、TP 23/31/32/34、TP 37/38；TP 9、TP 13 与 TP 33 冗余 `'abc'` 已确认裁剪/收敛）、TP 24 等效全 `null` 及 Q3/Q4 严格暴露策略后，方可进入 `api-test-implementation`。
2. **只读环境与探针预检**：确认 `#149` 权限绑定与 BFF 缓存生效、号段 `91103501～91103599`/`911035000001` 与 `JC05*` 未占用、目标库无冲突空简称行，并对 TP 33（6 项 `code=400`）执行只读探针将精确错误文案静态固化进 Excel `预期\|json`。
3. **实施后编码与门禁验证（进入 `api-test-implementation` 后执行）**：
   - `python -m py_compile` 检查 `conftest.py` 与 `test_create_sporttery_competition_relations.py`；
   - `xlsxwriter` 生成两份 Workbook → Microsoft Excel 实际打开 → `pylightxl` 与 `api_test_data()` 三重读回核验 57 行用例、账号三列全空、类型转换与 `9223372036854775808` 精度；
   - 运行 `python .codex/skills/api-test-implementation/scripts/audit_test_module.py --test-file ... --case-xlsx ... --init-xlsx ... --api-type auto`，必须输出 `=== AUDIT PASSED (write) ===`；
   - 执行 `pytest --collect-only` 确认收集 57 项；连续两轮全量串行 `pytest -v`（遇到偏差 #1/#2 导致失败时按接口缺陷归类，严禁篡改正确预期）+ 代表性 `-k` 单条验证；
   - 跑后只读核验 4 张基线表零残留（及 Q5 零重复四元组）、`git diff` 无临时文件残留，并按 `代码编写规则.md` §10.1 输出规范审核结论。
