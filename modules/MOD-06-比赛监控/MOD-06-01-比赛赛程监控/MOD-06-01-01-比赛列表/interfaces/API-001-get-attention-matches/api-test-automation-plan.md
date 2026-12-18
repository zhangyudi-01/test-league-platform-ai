# 需关注比赛统计列表接口自动化实施方案

> API-001：`GET /data-backend/s-match/attention`（内部 `GET /s-match/attention` · `getAttentionMatches`）  
> 方案状态：`executed`（已实施并完成验证）  
> 独立 SQL Oracle：[api-query-oracle.sql](./api-query-oracle.sql)（Q1～Q8 平铺只读短查询）

## 一、范围和依据

### 1.1 上游依据与单接口职责边界

输入为已审阅的 [29 条接口测试方案](./api-test-plan.md)、[API-001 接口分析](./interface-analysis.md)、[问题清单](./clarification-questions.md)、模块级 [DC-002](../../preanalysis/data-closures/DC-002-需关注比赛统计数据闭包.md)（`ready`）、[FC-002](../../preanalysis/context-cards/FC-002-关注比赛统计与提示弹窗链路.md)、[FC-003](../../preanalysis/context-cards/FC-003-既有监控接口测试基线与进程衔接参考.md)，以及 `liuyi` 极简查询工程与同目录监控底座参考（[test_get_monitoring_list.py](../../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/test_get_monitoring_list.py)、[match_monitoring/conftest.py](../../../../../../../test-league-platform/testsuites/data-bff/match_monitoring/conftest.py)、[代码编写规则.md](../../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)、[common/api.py](../../../../../../../test-league-platform/common/api.py)、[apis/_data_bff.py](../../../../../../../test-league-platform/apis/_data_bff.py)）。

按“单接口极简 `liuyi` 查询架构”划清实施边界：
- **全量覆盖（29 个测试点 → 38 条独立 Excel 用例，0 裁剪、0 `pytest.skip`）**：完整实施 TP 1～29，覆盖全奖期多批次多运动聚合与跨奖期隔离、三大北单游戏与无效编号排除、未开售/非正式版批次排除、两类空结果（`data=[]`）、5 类已开奖排除与 13 类未开奖阶段全态保留、五类监控计数精准口径与非关注场隔离、三态主客队顺序（含创建正式赛程互换与数据源交换两类合法场景）与跨账号隔离、赛季北单全称空/缺失回退、同赛事改赛季与跨赛事改赛事/赛季（覆盖未审核/已审核/已确认含互换：赛事简称取正式赛程、球队北单全称沿用 `s_match.season_id`）、17 字段纯文本契约与缺失容错、跨批次数值升序不分页以及 `gameDrawId` 空值/不存在/非整数与 `int32` 溢出校验。
- **实现偏差正向断言隔离**：针对 `interface-analysis.md §7.1 #1～#2` 识别的 2 项已知后端偏差（TP `4` 1 条 + TP `29` 2 条，共 `3` 条用例），本方案严格保留 PRD 与通用设计的权威预期，并将涉数据库偏差的场景放入**独立 `game_draw_id` 奖期桶**，避免污染其余 `35` 条正常用例结果。
- **单接口边界裁剪（已在测试方案收敛）**：不编写网关未登录（`1002`）/权限（`1005`）拦截、重复连查幂等样板或 `unknownParam` 冗余用例；不修改既有 `test_get_monitoring_list.py` 与 `test_get_match_live.py` 及其 `conftest.py` 原有 fixture。
- **环境前置**：
  - 默认测试账号复用根级 `conftest.py` 与 `DataBff.login()` 默认全权限账号（主 Sheet 三列留空）；多账号三态隔离用例（TP `18`、`19`、`20`、`21`）使用已在测试库 `toto_account` 核验具备 `permission_id=79`（`bsjk:bsscjk:query`）的激活测试账号 `cpx` 与 `yudi`（具体登录凭证从测试环境既定账号体系读取，不在文档和脚本硬编码敏感口令，且严禁在模块 `conftest.py` 造账号或改权限）。
  - 实施前确认目标测试环境 BFF 已部署包含 S658 `ProxyController`（`/data-backend/s-match/attention`）与 `PermissionMetadataService` 的版本；本文档涉及独立号段 `96010001～96019999`、`draw_no` `'96010'～'96037'` 及 `AM0601*` 均严格隔离与逆序清理。

### 1.2 目标文件清单（相对于 `tests/test-league-platform/`）

| 目标文件路径 | 动作 | 职责说明 |
| --- | --- | --- |
| `data/init/比赛监控基础数据.xlsx` | **新建** | `match_monitoring/` 模块级共享静态基础数据表（本次 `API-001` 占用独立子号段 `96010001～96019999`、`AM06010001～AM06010056`，承载 TP 1～26 全部 28 个正交奖期桶共 12 张物理表基线；后续同模块接口可按独立号段向该表扩展），由 `xlsxwriter` 生成 |
| `testsuites/data-bff/match_monitoring/conftest.py` | **增量新增 1 个 fixture** | 原样保留既有 `monitoring_matches` 与 `match_live_matches`；末尾追加 1 个 18 行标准四段式 `package` 级 fixture `match_monitoring_base_data` |
| `data/data-bff/接口测试用例_查询需关注比赛列表.xlsx` | **新建（38 条）** | 标准 3-Sheet 结构（`接口路径`、`查询需关注比赛列表`、`查询需关注比赛列表-参数`），由 `xlsxwriter` 生成，主 Sheet `描述` 采用面向非技术人员的通俗中文业务表达 |
| `testsuites/data-bff/match_monitoring/test_get_attention_matches.py` | **新建（≤ 95 逻辑行）** | 仅 2 个顶层函数（1 个业务处理函数 + 严格 1 行 `test_get_attention_matches` 入口），0 个私有微函数，满足 `audit_test_module.py` `query` 门禁 |

---

## 二、独立预期与核验口径

1. **SQL Oracle 与 Python 职责分工（[api-query-oracle.sql](./api-query-oracle.sql)）**：
   - **Q1（主干过滤与数值排序）**：Python 顶层常量 `BASE_SQL` 仅保存纯净 `SELECT ... FROM ... JOIN ...`（严格不含 `WHERE` 与 `ORDER BY`，满足 AST 审计），在 `assert_attention_matches_get` 内按 `gameDrawId` 拼装 `WHERE` 与 `ORDER BY`（排序 100% 交由 MySQL `ORDER BY` 完成，严禁 Python `sorted(..., key=...)`）。
   - **Q2～Q8（循环内动态过滤与逐行回填）**：在 `for row in rows:` 中 Pop 弹出全部内部辅助键（`_season_id`、`_result_status`、`_bm_home_id`、`_bm_away_id`、`_sm_home_id`、`_sm_away_id`），先执行 Q4～Q8 统计五类计数并过滤仅保留 `sum(counts) > 0` 的比赛，再对命中记录按 Q2（当前用户最新 `check_type=2` 记录）+ 三态分支决定最终展示主客队 ID 并以 Q3 查询最终队名（直接取 `rt.season_bd_team_name`，`r_season_team` 行缺失或空时自然为 `None`，与后端对齐）。
   - **零时序缺陷的登录账号解析（不访问 `__defaults__`、`0 data_bff.session`）**：`common/api.py`（L295）先执行 `next(generator)`（`yield` 前），L307～L321 执行 `self.login()` 设置真实 `self.username`，随后 L224 执行 `generator.send(actual_result)`，最后 L233 执行 `self.verify_response(expect_result)`。因此本接口将 `yield` 放在参数清理之后、动态预期构造之前：在 `yield` 后读取 `account = case_dict.get('用户名') or data_bff.username` 即可零误差获得当前用例真实登录账号，既不需要 `DataBff.login.__defaults__` 反射黑魔法，也不额外发送 `data_bff.session` 二次 HTTP 请求。
2. **全量 JSON 比对与静态偏差预期**：
   - 成功用例（`code == 0`）：Excel `预期\|json` 放置骨架 `{"code": 0, "message": "OK", "data": []}`，由 `assert_attention_matches_get` 在 `yield` 后填入计算所得 `data` 列表，交由 `DataBff.test()` 通过 `json_tools.diff` 全量比对全部 17 个字段、字段缺漏、`null` 与列表顺序。
   - 失败用例（TP 27/28/29，`code == 2`）：Excel `预期\|json` 直接静态固化预期 `{"code": 2, "message": "...", "data": null}`（其中 TP 27/28 分别为 `"奖期ID不可为空"`、`"奖期不存在"`，TP 29 为通用业务校验预期 `{"code": 2, "message": "参数格式错误", "data": null}` 以暴露 `§7.1 #2` 400 偏差）；**严禁**在代码中修改 `expect['message']` 或手写 `assert actual['code']`。

---

## 三、数据准备与清理

1. **造数策略决策（§2.1）**：选用 **模块级专用静态初始化 Workbook（`data/init/比赛监控基础数据.xlsx`，本次 `API-001` 使用独立子号段 `96010001～96019999` / `AM06010001～AM06010056`，后续 `match_monitoring/` 其他接口可按独立号段扩展合入）+ 18 行 `package` 级四段式批量 fixture（`match_monitoring_base_data`）**，**单用例 0 写库增量、0 `finally` 还原代码**。
   - **选型理由**：既有 `create_bd_batch_matchup` 面向随机正常池，无法直接构造 TP 4（`is_final_version=0`）、TP 2（`matchup_unique_no=NULL`）、TP 22（精准缺失 `r_season_team` 行）、TP 23a/b（`manual_season_id != s_match.season_id` 及跨赛事改赛事/赛季）、TP 24（`s_match.match_time != bm.match_time` 且各字段刻意差异）及跨批次交错编号等 28 个正交静态闭合场景；本接口为严格只读查询，采用静态 `data/init` Workbook 可使脚本逻辑与清理职责最简。
2. **12 张物理表依赖顺序与清洗号段（`96010001～96019999` / `AM06010001～AM06010056`）**：

| 依赖顺序 | Sheet / 物理表 | 首列清理键 | 基线数据范围与设计要点 |
| --- | --- | --- | --- |
| 1 | `m_competition` | `competition_id\|int` | `96010001～96010005`（足球/篮球/冰球/网球赛事及跨赛事改赛对照赛事，`short_name_zh` 刻意区别于 `m_season.bd_short_name`） |
| 2 | `m_season` | `season_id\|int` | `96010001～96010007`（含 `bd_short_name=NULL`、官媒外链/`competition_level` 配置对照，及供 TP 23a/b 区分同赛事改赛季与跨赛事改赛季的多组赛季） |
| 3 | `m_team` | `team_id\|int` | `96010001～96010010`（`name_zh` 刻意区别于 `r_season_team.season_bd_team_name`） |
| 4 | `r_season_team` | `season_team_id\|int` | `96010001～96010014`（覆盖双全、单侧缺行、双侧缺行；注：实库 `season_bd_team_name` 为 `NOT NULL`，TP 22 无北单全称场景通过省略该关系行构造；含 TP 23a 新旧赛季双有差异映射及 TP 23b 仅新赛季 `96010007` 有关联、旧赛季 `96010001` 无关联映射） |
| 5 | `bd_game_draw` | `game_draw_id\|int` | `96010001～96010028`（28 个正交奖期桶，对应 `draw_no='96010'..'96037'`） |
| 6 | `bd_batch` | `batch_id\|int` | 覆盖 `batch_sale_status=1/0`、`is_final_version=1/0` 及同奖期多批次 |
| 7 | `s_match` | `match_id\|int` | 覆盖足球 `1`/篮球 `2`/冰球 `14`/网球 `6`、全 5 个已开奖状态 `1206～1606`、全 13 个未开奖已开售/已提交/待定态、`s_match` 主客互换（始终满足 `bd_matchup_home_team_id == bm.home_team_id`）及 `match_time` 差异对照 |
| 8 | `bd_batch_matchup` | `batch_matchup_id\|int` | 覆盖 `1200`/`1270`/`1260` 单双三游戏、无游戏编号与 `matchup_unique_no=NULL`、批次间交错 `matchNo`（`0002`/`0009`/`0010`/`0100`）、创建互换 `team_reverse=1`、已确认 `match_result_status=1` 及手工改 `manual_season_id` |
| 9 | `event_match_check` | `check_id\|int` | 覆盖他账号 `cpx` 与当前账号 `zhangyudi` 审核（严格对齐 `bd_matchup_home_team_id == bm.home_team_id`），对照未审核账号 `yudi` |
| 10 | `s_event` | `event_id` | `AM06010001～AM06010056`；开售事件**同时写入** `reason_title='比赛状态变更（开售）'` 与 `identity_data={"eventName":"比赛状态变更（开售）","sourceName":"贝泰"}`（兼容主列表 SQL 与后端）；覆盖 `T0` 同秒、开售前、无开售事件、`贝泰`/`纳米`/废弃 `同行`/`联赛官网`及各 `event_type` |
| 11 | `task` | `task_id\|int` | 覆盖告警（`confirm_result=0/1/2`）、人工变更（`toto_account` 与 `data-computation`，`task_status=0/1/2/3/4`）及预警（`confirm_result=0/1/2`）；另保留仅写 `s_event` 无 `task` 对照行 |
| 12 | `m_match_remark` | `remark_id\|int` | 覆盖 `remark_type=3`（2 账号多条汇总）与对照 `remark_type=1/2` |

3. **隔离与零残留清理**：`match_monitoring_base_data` 在 `finally` 中严格按表名逆序（`m_match_remark → task → s_event → event_match_check → bd_batch_matchup → s_match → bd_batch → bd_game_draw → r_season_team → m_team → m_season → m_competition`）执行整表 `DB_CONN.delete(sheet, created[sheet])`。

---

## 四、测试点到实施映射（29 个测试点 → 38 条独立用例）

| 场景组 / 测试点序号 | 奖期桶 `game_draw_id` 与隔离设计 | `处理数据` 表达式 | 展开条数 |
| --- | --- | --- | --- |
| **A：奖期与赛程准入范围**<br>TP `1～6` | `96010001`（双已开售批次多运动）、`96010002`（跨奖期对照+三大游戏+无效编号）、`96010003`（未开售 vs 已开售）、`96010004`（`is_final_version=0/1`，独立桶暴露 §7.1 #1）、`96010005`（仅未开售空奖期）、`96010006`（全已开奖空奖期）、`96010007`（全 0 计数空奖期） | `assert_attention_matches_get(case_dict, data_bff)` | 7 |
| **B：开奖状态全分区过滤**<br>TP `7～9` | `96010008`（5 类已开奖 `1206～1606` + `1203`）、`96010009`（已开售 8 态 `1003～1603` + `1700`）、`96010010`（赛果已提交 5 态 `1205～1605`） | `assert_attention_matches_get(case_dict, data_bff)` | 3 |
| **C：五类监控计数与隔离**<br>TP `10～17` | `96010011`（五类单命中+组合去重）、`96010012`（告警口径）、`96010013`（变更口径）、`96010014`（预警口径）、`96010015`（事件 `=T0`/`>T0` 正向）、`96010016`（事件排除：开售前/无开售/同行/官网/类型）、`96010017`（备注口径）、`96010018`（非关注/已开奖计数隔离） | `assert_attention_matches_get(case_dict, data_bff)` | 8 |
| **D：三态主客队与队名回退**<br>TP `18～23` | `96010019`（TP `18` `zhangyudi` 未审核隔离 `cpx`）；`96010020`（TP `19a/b` 数据源主客交换后 `zhangyudi` 已审核 vs `yudi` 未审核）；`96010021`（TP `20a/b` 创建正式赛程互换 `team_reverse=1` 后 `zhangyudi` 已审核 vs `yudi` 未审核）；`96010022`（TP `21a/b` 已确认跨账号 `zhangyudi`/`yudi` 一致）；`96010023`（TP `22` 赛季全称完整/单侧缺行/双侧缺行真值表）；`96010024`（TP `23a` 同赛事改赛季+未审核：验赛事简称取正式赛程、队名取原赛季）；`96010028`（TP `23b` 跨赛事改赛事/赛季+仅新赛季有关联+已审核未确认及已确认含互换：验赛事/赛季简称取正式赛程、队名按原赛季无关联返 `null`） | `assert_attention_matches_get(case_dict, data_bff)` | 10 |
| **E：响应契约、缺失与排序**<br>TP `24～26` | `96010025`（TP `24` 17 字段纯文本无外链 & `match_time`/`bd_round`/`bd_short_name` 差异对照）、`96010026`（TP `25` `bd_short_name`/`m_competition` 缺失空值）、`96010027`（TP `26` 双批次 `25` 场跨运动 `0002/0009/0010/0100` 数值升序不分页） | `assert_attention_matches_get(case_dict, data_bff)` | 3 |
| **F：参数校验与异常绑定**<br>TP `27～29` | `TP 27` 拆 2 行（省略 `gameDrawId`、`gameDrawId='null'` 发 `?gameDrawId=`）；`TP 28` 拆 3 行（`99999999`/`0`/`-1`）；`TP 29` 拆 2 行（`'abc'` 与 `'2147483648'` 直接暴露 §7.1 #2） | `assert_attention_matches_get(case_dict, data_bff)` | 7 |

---

## 五、Excel、脚本与执行

### 5.1 Excel 用例工作簿设计（`data/data-bff/接口测试用例_查询需关注比赛列表.xlsx`）

1. **`接口路径`**：`查询需关注比赛列表` → `/data-backend/s-match/attention`
2. **`查询需关注比赛列表`**（38 行）：表头为 `测试内容`、`处理数据`、`请求方式`、`是否登录`、`用户名`、`密码`、`预期\|json`、`描述`；常规用例 `是否登录`、`用户名`、`密码` 留空复用默认账号，仅 TP `19b`、`20b`、`21b` 跨账号隔离用例显式填写对照账号 `yudi`；成功用例 `预期\|json` 填骨架 `{"code": 0, "message": "OK", "data": []}`，TP `27`/`28`/`29` 静态失败用例填完整静态预期 JSON；`描述` 列统一使用面向非技术人员的通俗中文业务表达并开启自动换行。
3. **`查询需关注比赛列表-参数`**（38 行）：表头严格仅 2 列：`gameDrawId`、`''`（最右侧无表头编号对齐列，防止 TP 27 全空行触发 `common/data.py` 读取提前截断）：
   - **为什么 GET query 列 `gameDrawId` 不加 `\|int` 且 0 `set_param`**：HTTP GET Query 在 `httpx` 中全部按字符串发送，不加 `\|int` 时同一列即可直接填入 `96010001`、`'99999999'`、`'abc'`、`'2147483648'`（`xlsxwriter.write_string`）、`'null'`（转 `None` 触发 `?gameDrawId=`）以及空白 `''`（主函数 `pop('gameDrawId')` 实现省略），彻底不需要任何 `set_param` 包装函数！

### 5.2 Python 测试脚本设计（`test_get_attention_matches.py` · 2 函数、97 逻辑行）

| # | 完整函数签名 | 职责 | 覆盖数 |
| --- | --- | --- | --- |
| 1 | `assert_attention_matches_get(case_dict: CaseDict, data_bff: DataBff)` | 唯一主处理函数（使用 `data_bff.username` 获取当前登录账号，满足 `audit_test_module.py` L275～L286 门禁，0 `.session`）：`yield` 前若 `params.get('gameDrawId') == ''` 则弹出 `gameDrawId`；执行 `yield` 使框架完成登录与请求；`yield` 后若 `case_dict['预期']['code'] == 0`，以 `account = case_dict.get('用户名') or data_bff.username` 执行纯净 `BASE_SQL + where_sql + order_sql` 与 Q2～Q8 独立短查询，过滤五类计数任一 `> 0` 场次，按三态补齐主客队名称并填入 `case_dict['预期']['data']`；`code != 0` 直接交由 `DataBff.test()` 核验 Excel 静态预期 | **38 条** |
| 2 | `test_get_attention_matches(data_bff: DataBff, match_monitoring_base_data, case_dict: CaseDict)` | 严格 **1 行** Pytest 入口：`data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))` | **38 条** |

- **执行策略**：所有 38 条用例支持 `-k` 任意单条独立运行（自动触发 `package` 级 `match_monitoring_base_data`）；禁止并行，统一串行执行；执行期间及结束后均不影响同目录既有 `test_get_monitoring_list.py` 与 `test_get_match_live.py`。

---

## 六、实施前门禁和验证

1. **只读环境前置预检**：
   - 实施前确认测试库 `96010001～96019999`、`draw_no IN ('96010'..'96037')`、`event_id LIKE 'AM0601%'` 未被占用；
   - 核对 [api-query-oracle.sql](./api-query-oracle.sql) Q1～Q8 在测试库 `EXPLAIN` 可正常执行；
   - 验证测试环境 BFF `/data-backend/s-match/attention` 路由与权限点 `#79` 联调就绪。
2. **静态语法与规范审计**：
   - 执行 `python -m py_compile` 检查 `test_get_attention_matches.py` 与 `conftest.py`；
   - 运行 `audit_test_module.py --api-type auto`（自动按 `query` 校验：函数 `<= 5`、逻辑行 `<= 160`、处理函数 `<= 4`、入口 1 行、SQL 无禁用函数/子查询/顶层 `WHERE`/`ORDER BY`、无 `>10` 键字典、无动态改 `message`、同目录仅 1 个 `data/init` fixture，及主 Sheet `描述` 列通俗业务可读性），要求输出 `=== AUDIT PASSED (query) ===`。
3. **Excel 三重读回校验**：
   - 确认 `data/init/比赛监控基础数据.xlsx` 与 `data/data-bff/接口测试用例_查询需关注比赛列表.xlsx` 均由 `xlsxwriter` 生成；
   - 依次通过 Microsoft Excel COM 实际打开、`pylightxl` 读取及项目 `api_test_data()` 读取，核对 38 条用例行数对齐、`gameDrawId` 类型/空串/`'null'`/溢出串保真与零提前截断。
4. **执行与回归验证**：
   - 执行 `pytest --collect-only testsuites/data-bff/match_monitoring/test_get_attention_matches.py` 核对收集到 `38` 项；
   - 连续两轮串行执行 `pytest -v testsuites/data-bff/match_monitoring/test_get_attention_matches.py`（核实 35 条正向与边界用例含 TP `23a`/`23b` 全绿，并确认 TP `4`/`29a`/`29b` 共 3 条偏差暴露用例的实测报错与 `§7.1` 记录完全一致——若研发已修复则全量 38 条通过）；
   - 抽取代表性 `-k` 单条独立执行，同时验证同包既有 `test_get_monitoring_list.py` 与 `test_get_match_live.py` 无干扰；
   - 跑后核查 12 张物理表测试号段零残留及 `git diff` 零临时脚本或调试残留。
