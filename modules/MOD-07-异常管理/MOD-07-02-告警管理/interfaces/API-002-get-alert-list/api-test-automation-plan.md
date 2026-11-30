# 告警列表查询接口自动化实施方案

> API-002：`GET /data-backend/monitor`（内部 `GET /monitor` · `listEventTask`）  
> 方案状态：`awaiting-review`（待用户审阅确认后进入实施）  
> 独立 SQL Oracle：[api-query-oracle.sql](./api-query-oracle.sql)（Q1～Q8 平铺只读短查询）

## 一、范围和依据

### 1.1 上游依据与单接口职责边界

输入为已审阅的 [46 条接口测试方案](./api-test-plan.md)、[API-002 接口分析](./interface-analysis.md)、[接口问题清单](./clarification-questions.md)、[ADC-001](./data-closures/ADC-001-告警列表多表聚合与过滤排序数据路径.md)、[DC-001](../../preanalysis/data-closures/DC-001-告警列表与详情聚合数据闭包.md)、[FC-001](../../preanalysis/context-cards/FC-001-告警列表查询与聚合链路.md)、[FC-002](../../preanalysis/context-cards/FC-002-比赛详情变动前后展示链路.md)，以及 `liuyi` 与同模块工程标杆（[common/api.py](../../../../../../test-league-platform/common/api.py)、[common/data.py](../../../../../../test-league-platform/common/data.py)、[alert_management/conftest.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/conftest.py)、[API-001 自动化方案](../API-001-update-alert-detail/api-test-automation-plan.md)、[test_get_sporttery_match_remarks.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_remarks.py)、[代码编写规则.md](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)）。

按“单接口极简 `liuyi` 查询架构”划清实施边界：
- **全量覆盖（46 个测试点 → 81 条独立 Excel 用例）**：完整实施 TP 1～46，覆盖人工/系统与来源隔离、告警类型与全 8 类异常类型（含 `task_type=NULL` 无异常类型容错）、双账号 A/B 当前用户核实隔离、确认状态全分区与跨账号一致、单日/跨天整日双侧 `±1s`/秒级/单侧/倒置时间区间、忽略大小写与空串比赛编号、六维组合、变更管理复用参数（`drawNo`/`changeType`/`taskStatus`）、四分支双口径动态排序（均含主排序倒序与同分 `match_time` 升序）及交叉反序、1-based 分页与回退/越界、`updateTime` 三级优先级强判据真值表（含 `task.update_time > B.check_time > A.check_time`）、赛程主干（含 `bd_batch_matchup.match_time != s_match.match_time`）与官媒外链真值表、任务/核实/变更明细装配、`eventMatchErrorList` 全分型与主客反向比分调序、参数类型/时间绑定错误及连续查询幂等与业务表只读核验。
- **提请确认的轻量收敛项（1 项）**：
  - **TP 46 横切操作日志表收敛**：按单接口铁律（不将横切 `toto_operation_record` 耦合进常规业务接口脚本），TP 46 保留完整连续两次查询幂等 + 核心业务表（`task`/`s_event`/`event_match_check`）基线快照零变更断言；`ProxyController.mirrorRestGet` 无 `@OperationLog` 注解已静态核实，不在查询脚本中额外查 `toto_operation_record`。
  - **未纳入正式断言的实现观察**：主查询 vs `countQuery` 缺少 `bd_batch_matchup` 连接、`checkStatus` 子查询缺 `check_type=1` 与非法值退化全量、BFF `TrimRequestWrapper` 空白 `taskType` 查空、`sort` 冲突与脏数据 `code=31` 等均保留在 [api-test-plan.md](./api-test-plan.md) 第四节，不设 `pytest.skip` 桩用例。
- **环境前置**：
  - 复用根级 `conftest.py` 默认全权限账号（账号 A），并需在实施前核实目标库 `toto_account` 中第二个具备 `GET /data-backend/monitor` 权限的测试账号（账号 B，供 TP 13/14/33 多用户隔离用例在主 Sheet 显式填写 `用户名`/`密码`，不硬编码生产凭证，且不得在模块 `conftest.py` 造账号或改权限）。
  - 实施前在测试环境对 TP 44、45 执行只读探针，确认 `BindException` 实际返回的精确 `message` 文本后静态固化至 Excel `预期\|json`，严禁在代码中动态改写预期 `message`。

### 1.2 目标文件清单（相对于 `tests/test-league-platform/`）

| 目标文件路径 | 动作 | 职责说明 |
| --- | --- | --- |
| `data/init/告警管理基础数据.xlsx` | **复用并扩展** | 严格保留 `API-001` 已有 8 表与号段 `97020001～97020112`（`AG070200001～AG070200012`）；按依赖顺序新增 `bd_game_draw`、`event_match_check`、`task_operation_record` 3 张表（共 11 张表），并按独立子号段 `97020201～97020299`、`AG070202001～AG070202044` 及隔离时间窗 `2088-06-01～2088-06-06` 扩展 `API-002` 正交基线 |
| `testsuites/data-bff/alert_management/conftest.py` | **直接复用（零修改）** | 既有 23 行标准四段式 `package` 级 fixture `alert_management_base_data` 自动按 `excel.file.ws_names` 批量插入并逆序清理全部 11 张表，零新增 fixture/helper |
| `data/data-bff/接口测试用例_查询告警列表.xlsx` | **新建（81 条）** | 标准 3-Sheet 结构（`接口路径`、`查询告警列表`、`查询告警列表-参数`），常规用例账号三列留空复用默认账号，仅多用户隔离用例显式填账号 B；所有异常参数直接由 Excel 表达，零中间包装函数 |
| `testsuites/data-bff/alert_management/test_get_alert_list.py` | **新建（Python 逻辑行 ≤ 160 行）** | 3 个顶层函数（2 个业务处理函数 + 严格 1 行 `test_get_alert_list` 入口），0 个私有微函数，全部满足 `audit_test_module.py` `query` 门禁 |

---

## 二、独立预期与核验口径

1. **SQL Oracle 与 Python 职责分工（[api-query-oracle.sql](./api-query-oracle.sql)）**：
   - **Q1 / Q2（主干过滤 + 动态排序 + 分页与总数）**：顶层常量 `BASE_SQL` 保持纯净（不含 `WHERE`/`ORDER BY`/`LIMIT`，符合 AST 审计），在 `assert_alert_list_get(case_dict: CaseDict)` 内按 `match-case` 动态拼接 `where_sql` 与 `order_sql`（排序 100% 交由 MySQL `ORDER BY` 完成，严禁 Python `sorted(..., key=...)`）并执行 `LIMIT/OFFSET` 与同口径 `COUNT`，独立算出 `meta = {'totalPages': ..., 'totalElements': ...}`。
   - **当前登录账号获取（零时序缺陷）**：`common/api.py` L295 先执行 `next(generator)`（`yield` 前），L307～L321 才执行 `self.login()`；若在 GET 查询 `yield` 前读取 `data_bff.username`，首条用例会读到 `None`、账号 B 后的下一条留空用例会读串为账号 B。因此 `assert_alert_list_get` **不接收 `data_bff`**，统一通过 `account = case_dict.get('用户名') or DataBff.login.__defaults__[0]` 解析本条用例实际登录账号，与框架即将登录的账号 100% 同步。
   - **Q3～Q7（逐行嵌套聚合装配）**：在 `for row in rows:` 中分别用平铺短查询直接按 SQL `AS` 产出 `taskEntity`、`eventEntity`、`eventMatch`、`eventMatchCheckEntityList`、`taskOperationRecordEntityList` 驼峰结构（严禁构造 `>10` 键的 Python 字面量字典，也不使用 `COALESCE`/`NULLIF`/`JSON_OBJECT`/`REGEXP` 或标量子查询），再按需求规则独立计算：
     - `taskEntity.attributionTitleLevel1` / `attributionDescLevel2`（按首个 `'-'` 拆分，无 `'-'` 或空时为 `None`）；
     - 当前登录账号 `account` 对应的 `checkStatus`（`0`/`1`）、`checkChannel` 与三级优先级 `updateTime`（`confirmTime` > 本人 `checkTime` > `task.updateTime`）；
     - `eventMatch.statusDesc`（通过 `LEFT JOIN toto_dict` 复用字典表 `dict_key='match_status'` 按基础码 `(status_id DIV 100) * 100` 直接查询产出）、升序 `matchupUniqueNoList`、去重升序 `saleEndTimeList` 与各游戏场次号，并剔除内部判定辅助键（确保预期不含 `sMatchEntity`）；
     - `eventMatchErrorList`（按 `taskType` 与 `identityData` 独立生成 `[变动前, 变动后]`；赛果争议比分变更且 `s_match.bd_matchup_home_team_id != s_match.home_team_id` 时同步对调半/全场比分；缺字段回退变动前；空 `identityData` 或非映射类型返回 `[]`）。
2. **全量 JSON 比对交由 `DataBff.test()`**：
   - 成功用例（`code == 0`）：Excel `预期\|json` 放骨架 `{"code": 0, "message": "OK", "data": [], "meta": {"totalPages": 0, "totalElements": 0}}`，由 `assert_alert_list_get` 在 `yield` 前填入计算出的 `data` 与 `meta`，`DataBff.test()` 经 `verify_response()`（`json_tools.diff`）全量比对所有顶层与嵌套字段、顺序、空数组 `[]`、`null` 与缺字段；
   - 参数绑定错误用例（TP 44～45，`code == 2`）：Excel `预期\|json` 直接静态固化实测确认的完整 `{"code": 2, "message": "<BindException 精确文案>", "data": null}`，**严禁**在生成器中 `expect['message'] = actual['message']` 或手写 `assert actual['code'] == ...`；
   - 只读幂等用例（TP 46）：`assert_alert_list_repeat` 在 `yield from assert_alert_list_get(case_dict)` 后调用 `data_bff.session.get` 发第二次请求，并用 `compare_result` 一次核验二次响应一致及 Q8 基线快照零变更。

---

## 三、数据准备与清理

1. **造数决策（§2.1）**：直接复用并扩展同模块共享静态基线 `data/init/告警管理基础数据.xlsx` + 既有 `conftest.py` 四段式批量 fixture `alert_management_base_data`，**零单用例写库增量、零 `finally` 还原负担**（本接口为严格只读查询）。
2. **主键号段与多场景正交分桶设计（不触碰 `API-001` 已有 `97020001～97020112`）**：
   - 保留 `API-001` 已有 `97020001～97020112`（`AG070200001～AG070200012`，`task.create_time` 固定为 `2026-11-20 09:xx:00`），避免污染 `API-001` 的 `task_id BETWEEN 97020101 AND 97020112` 区间与 `API-002` 的远未来查询时间窗。
   - `API-002` 占用 `97020201～97020299`（整数主键）与 `AG070202001～AG070202044`（11 位 `event_id`），按 5 个独立远未来隔离日期桶组织（每条用例以对应日期桶 `startTime`/`endTime` 或专属编号前缀隔离测试库既有数据）：

| 依赖顺序 | Sheet / 物理表 | 首列清理键 | `API-002` 新增号段与核心正交数据 |
| --- | --- | --- | --- |
| 1 | `m_competition` | `competition_id\|int` | `97020201～97020202`（足球/篮球测试赛事，`short_name_zh` 刻意区别于 `m_season.bd_short_name`） |
| 2 | `m_season` | `season_id\|int` | `97020201～97020204`（含官媒外链全配置、部分配置、全未配置 3 态，及不同 `bd_short_name`） |
| 3 | `m_team` | `team_id\|int` | `97020201～97020206`（`name_zh` 刻意区别于 `r_season_team.season_bd_team_name`，覆盖主客官网有/无） |
| 4 | `r_season_team` | `season_team_id\|int` | `97020201～97020208`（关联各测试赛季的北单主客队全称） |
| 5 | `bd_game_draw`（新增） | `game_draw_id\|int` | `97020201～97020202`（`draw_no='97021'`、`'97022'`，供 `drawNo` 模糊过滤） |
| 6 | `s_match` | `match_id\|int` | `97020201～97020210`（含足球/篮球、正向与反向 `bd_matchup_home_team_id != home_team_id`、`97020204`/`97020205` `match_time` 刻意区别于 `bd_batch_matchup` 验证来源、3 组递增开赛时间） |
| 7 | `bd_batch_matchup` | `batch_matchup_id\|int` | `97020201～97020211`（含单场双编号混合大小写 `9702A001-BD`/`9702b002-bd`、多停售时间、三游戏场次号及主客与 `s_match` 相反赛程） |
| 8 | `s_event` | `event_id` | `AG070202001～AG070202044`（覆盖 `event_type=0/1/2/3`、非 `s_match.match_id` 来源、全部 8 类异常与开赛时间/状态/比分变更 `identity_data`、缺字段与空串/`null`） |
| 9 | `task` | `task_id\|int` | `97020201～97020244`（分 5 个隔离时间桶 `2088-06-01～2088-06-06`：桶 1 准入/类型、桶 2 全 8 类异常与变动前后及 `task_type=NULL` 与 `D1-1s`、桶 3 核实隔离/确认态/跨天时间闭区间/编号/组合/复用参数/`updateTime` 强判据/原因拆分及已解除空串详情、桶 4 四分支完整双口径排序与 1-based 分页、桶 5 官媒外链真值表；含系统账号 `data-computation` 对照行） |
| 10 | `event_match_check`（新增） | `check_id\|int` | `97020201～97020208`（账号 A 与账号 B 独立 `check_type=1` 核实记录、同 `check_time` 不同 `check_id` 倒序对照、双人核实 `A < B < task.update_time` 强判据、以及 1 条 `check_type=2` 赛果审核隔离记录） |
| 11 | `task_operation_record`（新增） | `operation_record_id\|int` | `97020201～97020202`（含 `change_type='调整停售时间'`/`'退票'` 等合法 `change_info` JSON、同 `create_time` 不同 `operation_record_id` 倒序对照） |

3. **清理与共存保障**：`alert_management_base_data` 在 `finally` 中严格按 `task_operation_record → event_match_check → task → s_event → bd_batch_matchup → s_match → bd_game_draw → r_season_team → m_team → m_season → m_competition` 逆序批量 `DB_CONN.delete`；实施前先在目标库校验 `97020201～97020299` 与 `AG070202001～AG070202044` 及 `draw_no` `'97021'`/`'97022'` 未被占用。

---

## 四、测试点到实施映射（46 个测试点 → 81 条独立用例）

| 场景组 / 测试点序号 | 隔离桶与核心判据 | `处理数据` 表达式 | 展开条数 |
| --- | --- | --- | --- |
| **A：人工准入与告警类型**<br>TP `1～8` | 桶 1（`2088-06-01`）：人工 vs 系统账号、非比赛来源排除、`eventTypeList=[1,2]`/`[1]`/`[2]`/省略/`[1,1]`/`[99]` | `assert_alert_list_get(case_dict)` | 8 |
| **B：异常类型全 8 类筛选**<br>TP `9～12` | 桶 2（`2088-06-02`）：8 类异常各 1 行单选精确匹配 + 省略全量（1 行）+ 不存在异常类型返空（1 行） | `assert_alert_list_get(case_dict)` | 10 |
| **C：双账号核实状态隔离**<br>TP `13` | 桶 3（`2088-06-03`）：账号 A（留空默认）与账号 B（显式填账号列）分别测 `checkStatus` 省略/`1`/`0` | `assert_alert_list_get(case_dict)` | 6 |
| **D：确认状态筛选与跨账号一致**<br>TP `14～15` | 桶 3（`2088-06-03～04`）：`confirmResult=0/1/2`/省略 + 账号 B 对照一致 + `confirmResult=3` 返空 | `assert_alert_list_get(case_dict)` | 6 |
| **E：告警时间闭区间与格式**<br>TP `16～18` | 桶 3（`2088-06-03～04`）：单日空格闭区间（含 `D1-1s`/`D1+1s` 排除）、跨天双日闭区间（含 `D1-1s`/`D2+1s` 排除）、`startTime` 单侧 ISO `T`、`endTime` 单侧、同秒相等、`startTime > endTime` 返空 | `assert_alert_list_get(case_dict)` | 6 |
| **F：比赛编号、组合与复用参数**<br>TP `19～23` | 桶 3：大小写模糊查（`a001`/`A001`/`B002-BD` 3 行）、空串不过滤（参数格填 `'null'` → `None`，`httpx` 发 `?matchupUniqueNo=`）、无匹配返空、六维组合、`drawNo`/`changeType`/`taskStatus`（3 行） | `assert_alert_list_get(case_dict)` | 9 |
| **G：双口径动态排序与 1-based 分页**<br>TP `24～30` | 桶 4（`2088-06-05`，9 条）：`confirmResult=null`/`0`/`1`/`2` 四分支排序（均含主排序倒序与同分 `match_time` 升序，4 行）；默认分页、`page=1/2/5&size=2`、`page=0/-1`、`size=0/-5`、`page=6` 越界（9 行） | `assert_alert_list_get(case_dict)` | 13 |
| **H：三级 `updateTime` 真值表**<br>TP `31～33` | 桶 3：终态（已确认/已解除）取 `confirm_time`；未确认双人核实（`A.check_time < B.check_time < task.update_time`）A/B 各自仅取本人 `check_time`（2 行）；账号 B 未确认未核实（他人已核实与无人核实）回退 `task.update_time` | `assert_alert_list_get(case_dict)` | 4 |
| **I：赛程主干、官媒外链、任务与明细装配**<br>TP `34～37` | 桶 3 & 桶 5（`2088-06-06`）：多编号/北单名与 `bd_batch_matchup.match_time != s_match.match_time` 对照/不外泄 `sMatchEntity`、官媒外链 3 态、`attributionTitle` 拆分 3 态（含已解除 `attribution_desc=""`）、全员核实（仅 `check_type=1`）与变更记录倒序及空态 | `assert_alert_list_get(case_dict)` | 4 |
| **J：比赛详情 `[变动前, 变动后]` 全分型**<br>TP `38～43` | 桶 2：开赛时间变更（3 类）、比赛状态变更（5 类）、赛果争议正向（含 `0:0`/半场缺）、赛果争议反向调序、缺字段回退、空 `identity_data`/`task_type=NULL`/非映射类型返 `[]` | `assert_alert_list_get(case_dict)` | 6 |
| **K：参数类型/时间绑定错误**<br>TP `44～45` | 4 个整型 query 参数各 1 行 `'abc'` + 1 行 `int32` 溢出值（5 行）；`startTime` 仅日期、`startTime` 非法月份、`endTime` 带 `Z` 后缀（3 行，均为静态 `code=2, data=null` JSON 预期） | `assert_alert_list_get(case_dict)` | 8 |
| **L：连续查询幂等与只读**<br>TP `46` | 桶 1：连续两次 GET 响应一致 + `task` 基线快照零变更 | `assert_alert_list_repeat(case_dict, data_bff)` | 1 |

---

## 五、Excel、脚本与执行

### 5.1 Excel 用例工作簿设计（`data/data-bff/接口测试用例_查询告警列表.xlsx`）

1. **`接口路径`**：`查询告警列表` → `/data-backend/monitor`
2. **`查询告警列表`**（81 行）：表头为 `测试内容`、`处理数据`、`请求方式`、`是否登录`、`用户名`、`密码`、`预期\|json`、`描述`；常规用例 `是否登录`/`用户名`/`密码` 三列统一留空复用默认全权限账号，仅账号 B 对照行（TP 13×3、TP 14×1、TP 32×1、TP 33×1 共 6 行）显式填写已核实的账号 B 凭据；所有成功用例 `预期\|json` 填骨架 `{"code": 0, "message": "OK", "data": [], "meta": {"totalPages": 0, "totalElements": 0}}`，所有绑定失败用例填实测固化后的完整静态 `code=2` JSON。
3. **`查询告警列表-参数`**（81 行）：表头严格仅含真实请求参数列 + 最右侧无表头对齐编号列 `''`（防全空参数行触发 `common/data.py` L960 截断）：
   `eventTypeList\|list`、`taskType`、`checkStatus`、`confirmResult`、`startTime`、`endTime`、`matchupUniqueNo`、`drawNo`、`changeType`、`taskStatus`、`page`、`size`、`''`。
   - **为何 GET query 不加 `\|int` 且无需 `set_param`**：HTTP GET 查询串在 `httpx` 中本质为字符串，`'1,2'` 经 `eventTypeList\|list` 转为 `['1', '2']` 发出的 `?eventTypeList=1&eventTypeList=2` 与 `[1, 2]` 逐字节一致，同时可直接承载 TP 44 的 `'abc'`/`'2147483648'`；而单元格 `'null'` 经框架转为 `None`，`httpx` 编码为 `?matchupUniqueNo=`，与空白单元格 `''`（由主函数弹键省略）天然区分，故 TP 20 与 TP 44 全部由 Excel 数据直接驱动，**彻底省去 `set_param` 中间函数**。

### 5.2 Python 测试脚本设计（`test_get_alert_list.py` · 3 函数、≤ 150 行）

| # | 完整函数签名 | 职责 | 覆盖数 |
| --- | --- | --- | --- |
| 1 | `assert_alert_list_get(case_dict: CaseDict)` | **唯一主处理函数（严格单参）**：弹出留空参数（`''`/`[]`，保留 `None` 供 TP 20 发 `?matchupUniqueNo=`）；`code == 0` 时通过 `account = case_dict.get('用户名') or DataBff.login.__defaults__[0]` 确定当前登录账号，用纯净 `BASE_SQL` + `match-case` 拼 `where_sql`/`order_sql`/`LIMIT` 与同条件 `COUNT`，在循环内通过 Q3～Q7 独立短查询组装每条 `EventTaskDTO`（含账号隔离、三级 `updateTime`、`attributionTitle` 拆分、`eventMatchErrorList` 与主客反向比分调序）填入 `case_dict['预期']['data']` 与 `meta`；`code != 0` 直接交框架校验静态预期 | **80 条** |
| 2 | `assert_alert_list_repeat(case_dict: CaseDict, data_bff: DataBff)` | **唯一需传 `data_bff` 的二次请求生命周期**：`yield` 前拍 Q8 业务表快照，`yield from assert_alert_list_get(case_dict)` 取得首次响应，用 `data_bff.session.get` 发第二次请求，`compare_result` 核验二次响应完全一致且业务表快照零变更 | **1 条** |
| 3 | `test_get_alert_list(data_bff: DataBff, alert_management_base_data, case_dict: CaseDict)` | **严格 1 行 Pytest 入口**：`data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))` | 全部 **81 条** |

- **执行策略**：所有 81 条用例支持 `-k` 任意单条独立执行（自动触发 `package` 级 `alert_management_base_data` 初始化与清理）；禁止并行，统一串行执行，且需验证 `test_get_alert_list.py` 与既有 `test_update_monitor_attribution_desc.py` 同包串行回归零冲突。

---

## 六、实施前门禁和验证

1. **只读环境前置预检**：
   - 检查测试库中 `97020201～97020299`、`AG070202001～AG070202044` 与 `draw_no IN ('97021', '97022')` 未被占用；
   - 确认测试库可用的第二个全权限账号（账号 B）及 `GET /data-backend/monitor` 权限就绪；
   - 对 TP 44/45 执行只读探针获取 `BindException` 精确静态 `message`，确认 `api-query-oracle.sql`（Q1～Q8）在测试库 `EXPLAIN` 语法无误。
2. **静态语法与规范审计**：
   - `python -m py_compile` 检查 `test_get_alert_list.py` 与 `conftest.py`；
   - 运行 `audit_test_module.py --api-type auto`（自动识别 `query`：函数 `<= 5`、行 `<= 160`、独立处理函数 `<= 4`、`test_` 严格 1 行、SQL 无禁用函数/标量子查询/顶层 `WHERE`/`ORDER BY`/`LIMIT`、无 `>10` 键字面量字典、无动态改 `message`、同目录仅 1 个 `data/init` fixture），要求输出 `=== AUDIT PASSED (query) ===`。
3. **Excel 三重读回校验**：
   - 使用 `xlsxwriter` 生成/重建 `data/init/告警管理基础数据.xlsx`（保留原 `API-001` 全部 Sheet/数据/样式）与 `data/data-bff/接口测试用例_查询告警列表.xlsx`；
   - 依次经 Microsoft Excel COM 实际打开、`pylightxl` 读取及项目 `api_test_data()` 读取，核对 81 条用例行数对齐、参数类型转换（`list` 与 `'null'`→`None`）及关键字段无截断。
4. **执行与回归验证**：
   - `pytest --collect-only` 核对收集到 81 项（及同包 `API-001` 36 项不受影响）；
   - 连续两轮串行执行 `pytest -v testsuites/data-bff/alert_management/test_get_alert_list.py`，代表性 `-k` 单条独立执行，以及同包回归 `pytest -v testsuites/data-bff/alert_management/`（确认 `API-001` 36 条仍全绿）；
   - 跑后核查 11 张表 `97020001～97020299` / `AG070200001～AG070202044` 零残留及 `git diff` 无临时脚本残留。
