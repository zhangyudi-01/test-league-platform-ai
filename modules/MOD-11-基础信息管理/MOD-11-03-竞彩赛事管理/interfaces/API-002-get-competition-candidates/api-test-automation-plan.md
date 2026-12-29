# 标准化赛事候选查询接口自动化实施方案

> API-002：`GET /data-backend/relations/sporttery/competition/candidates`（内部 `GET /relations/sporttery/competition/candidates` · `listCandidates`）  
> 方案状态：`awaiting-review`（待用户审阅确认后进入实施）  
> 独立 SQL Oracle：[api-query-oracle.sql](./api-query-oracle.sql)（Q1～Q6 平铺只读短查询）

## 一、范围和依据

### 1.1 上游依据与单接口职责边界

输入为已完成的 [39 条接口测试方案](./api-test-plan.md)、[API-002 接口分析](./interface-analysis.md)、[接口问题清单](./clarification-questions.md)、[DC-002 候选并集与标准赛事投影](../../preanalysis/data-closures/DC-002-候选并集与标准赛事投影.md)、[FC-001 候选联动和页面状态](../../preanalysis/context-cards/FC-001-候选联动和页面状态.md)、[模块问题清单](../../preanalysis/03-clarification-questions.md)，以及 `liuyi` 极简框架与既有标杆（[AGENTS.md](../../../../../../test-league-platform/AGENTS.md)、[代码编写规则.md](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)、[common/api.py](../../../../../../test-league-platform/common/api.py)、[common/data.py](../../../../../../test-league-platform/common/data.py)、[sporttery_match_monitoring/conftest.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/conftest.py)、[test_get_sporttery_match_remarks.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_remarks.py)、[alert_management/conftest.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/conftest.py)、[告警列表自动化方案](../../../../MOD-07-异常管理/MOD-07-02-告警管理/interfaces/API-002-get-alert-list/api-test-automation-plan.md)）。

本轮未连接在线数据库与业务环境，涉及表的字段类型、索引、可空性与排序规则均依据 2026-12-02 通过 [db_inspect.py](../../../../../tools/db_schema/db_inspect.py) 生成的本地结构缓存（确认 `sporttery_football_league`、`sporttery_basketball_league` 含 `select_sort_order` 列，`r_sporttery_basic_data` 无联合唯一键，`m_competition` 字符集 `utf8mb4_bin` 且存在 `uk_short_name`/`uk_name`）及 DDL 快照（`r_basic_data`）。

按“单接口极简 `liuyi` 查询架构”划清实施边界：
- **核心自动化覆盖（39 个测试点中 36 个纳入自动化 → 74 条独立 Excel 用例）**：完整实施 TP `1～36`，覆盖足球/篮球双分表三类集合并集与去重、`int64` 大来源联赛 ID、跨运动与他来源及非 `source_type=4` 与传统 `r_basic_data` 隔离、孤立旧关系静默忽略、三字段 OR 模糊检索与 `utf8mb4_bin` 下忽略英文大小写、SQL 通配符（`%`/`_`/`!`）字面转义、内部空格字面保留、附加标志不误筛、`m_competition` 字段严格投影与可空 `nameEn`（`NULL` 与 `""`）、`matchStatus` 置顶交叉反序与跨分支全局升序及 `105` 条不分页、空/纯空白 `queryString` 必填校验（坚持暴露 §7.1.1 缺陷）、1/2 字符宽度与首尾空格/全角空格 `\u3000` 裁剪、`sportId` / `sportteryLeagueId` / 物理删除拦截及统一参数类型与溢出校验（`code=2` `"参数格式不正确: <参数名>"`）。

### 1.2 目标文件清单（相对于 `tests/test-league-platform/`）

| 目标文件路径 | 动作 | 职责说明 |
| --- | --- | --- |
| `data/init/竞彩赛事管理基础数据.xlsx` | **新建或复用扩展** | 模块级静态隔离基线（5 张表按依赖顺序）；`API-002` 占用独占子号段 `91130201～91130405` 与 `9113020000001`，若同伴接口先落地则直接复用并在独立子号段扩展 |
| `testsuites/data-bff/sporttery_competition/__init__.py` | **新建或复用** | `MOD-11-03` 测试包标识 |
| `testsuites/data-bff/sporttery_competition/conftest.py` | **新建或直接复用** | 23 行标准四段式 `package` 级 fixture `sporttery_competition_base_data`（通用读取 `ws_names` → `DB_CONN.insert` → `yield` → 逆序 `DB_CONN.delete`）；同模块仅保留 1 个 `data/init` fixture，不造账号、不改权限 |
| `data/data-bff/接口测试用例_查询标准赛事候选.xlsx` | **新建（74 条）** | 标准 3-Sheet 结构（`接口路径`、`查询标准赛事候选`、`查询标准赛事候选-参数`），账号三列留空复用默认全权限账号，最右侧加无表头对齐编号列防全空行截断 |
| `testsuites/data-bff/sporttery_competition/test_get_sporttery_competition_candidates.py` | **新建（≤ 75 逻辑行）** | **2 个顶层函数**（1 个严格单参主处理函数 + 严格 1 行 `test_` 入口，**0 函数传 `data_bff`、0 处 `data_bff.session`、0 `set_param`**），完全对标 `liuyi` 最简查询形态并满足 [audit_test_module.py](../../../../../.codex/skills/api-test-implementation/scripts/audit_test_module.py) `query` 门禁 |

### 1.3 裁剪项、反妥协断言与环境前置

1. **TP 37（`API-005` 写后刷新联动）— 提请确认裁剪**：按单接口自动化裁剪铁律，严禁在查询脚本中跨接口调用 `POST /data-backend/relations/sporttery/competition`。本接口所需的“已有关系无论命中与否均返回 `matchStatus=1` 置顶并去重”数据状态已由 TP `1`/`2`/`4`/`22`/`23` 完整覆盖，写入后联动刷新统一交由模块端到端 / `functional-residual-test-point`（功能残余阶段）承接验收，不设 `pytest.skip`。
2. **TP 39（`code=31` 未预期后端服务异常）— 提请确认裁剪**：共享测试环境缺乏无侵入的安全故障注入手段，严禁以破坏共享数据库或停服务制造异常，保留在 [api-test-plan.md](./api-test-plan.md) 而不纳入常规回归脚本，不设 `pytest.skip`。
3. **TP 38（无状态 GET 连续重复调用与只读快照样板）— 已确认裁剪**：本接口为纯只读无状态 `SELECT` 查询（无缓存刷新、无懒初始化写库、无有状态游标）；每条用例均与独立 DB SQL Oracle 全量比对且回归固定连续两轮串行执行；按 `liuyi` 最简原则直接裁掉 `assert_candidates_repeat(case_dict, data_bff)` 且不单拆 `assert_candidates_read_only`，全脚本收敛为 **2 函数、0 函数传 `data_bff`、0 处手写 `data_bff.session`**（`ProxyController.mirrorRestGet` 无 `@OperationLog` 且纯只读已静态核实）。
4. **已知实现偏差反妥协断言声明（`interface-analysis.md` §7.1.1）**：TP `25～27`（5 条空/纯空白 `queryString` 用例）必须在 Excel `预期\|json` 坚持静态断言 `{"code": 2, "message": "赛事名称不能为空", "data": null}`（依据 PRD L53/L5582 与既有已测老接口通用设计）。面对现行实码 `babc2a910` 及其 Javadoc OpenAPI 误返 `"输入框不可为空"`，实测运行预期失败并归类为“接口缺陷”，严禁改弱预期迁就现状。
5. **未决项与未升格实现观察**：模块 `Q-003`（`pending`，候选区勾选计数）与 `Q-010`（`deferred`，前端空值拦截与短默认简称首进表现）仅涉及前端 UI，不阻塞本接口自动化；`shortNameZh` 拼音与 UTF-16 排序细节、`short_name_zh=""` 顺序、多错校验先后、`String.strip()` 对 `\u00A0` 边界、区间外标点与 Emoji 计宽、`findAllById` 脏库无二次运动过滤、BFF `TrimRequestWrapper` 重复同名 query 键等均保持在 [api-test-plan.md](./api-test-plan.md) 第四节，不设 `pytest.skip`。
6. **环境前置**：网关级 `1002`/`1005` 收敛至统一鉴权/权限专项，常规用例 `是否登录`/`用户名`/`密码` 留空复用 `DataBff.login()` 默认全权限账号（实施前需确保目标库已入库 `#148 jcxxgl:jcssgl:query` 权限并授予默认账号）；实施前还需完成只读预检（`db_inspect.py` 复核、ID 号段与专属 `Q2` 名称冲突检查，以及复核 TP `36` 四条用例对齐 2026-12-21 全局 `code=2` `"参数格式不正确: <参数名>"` 实测口径）。

---

## 二、独立预期与核验口径

1. **SQL Oracle 与 Python 分工（[api-query-oracle.sql](./api-query-oracle.sql)）**：
   - **Q1 / Q2（主干候选并集与独立预期装配）**：脚本顶层常量 `CANDIDATE_BASE_SQL` 严格保持纯净（仅含 `SELECT ... FROM m_competition AS c LEFT JOIN r_sporttery_basic_data AS r ON ...`，**不含 `WHERE`、`ORDER BY`、`LIMIT`**，满足 `audit_test_module.py` 门禁）。在 `assert_candidates_get(case_dict: CaseDict)` 中，当 `case_dict['预期'].get('code') == 0` 时：
     - 先用 **Q1** 独立核对目标 `sportId` 对应来源分表存在性（作为构造前置护栏）；
     - 再将 `queryString` 按 `.strip().lower()` 与 `!`→`!!`、`%`→`!%`、`_`→`!_` 转义并包裹 `'%...%'` 绑定 `%(like_pattern)s`，在 `CANDIDATE_BASE_SQL` 后拼接 Q2 的 `WHERE`、`GROUP BY c.competition_id`（`MAX(IF(r.relation_id IS NOT NULL, 1, 0)) AS matchStatus`）与 `ORDER BY matchStatus DESC, c.short_name_zh IS NULL ASC, c.short_name_zh ASC, c.competition_id ASC`；
     - 排序 100% 交由 MySQL `ORDER BY` 完成（`utf8mb4_bin` 按码点序与 Java `naturalOrder()` 对齐），严禁 Python 使用 `sorted(..., key=...)` 或构造 `>10` 键字面量字典。
   - **Q3（人工/调试交叉复核）**：按 `source_type = 4 AND sport_id = %(sport_id)s AND sporttery_league_id = %(sporttery_league_id)s` 读取原始关系明细，用于孤立关系（TP 12）、非竞彩隔离（TP 11）与他来源隔离（TP 10）的数据对照。
   - **Q4～Q6（人工只读巡检 SQL）**：保留于 [api-query-oracle.sql](./api-query-oracle.sql) 供人工核对三类表受控号段数据，脚本不额外单拆 `repeat` 或 `read_only` 函数。
2. **全量 JSON 比对完全交由 `DataBff.test()`**：
   - **成功用例（`code == 0`）**：Excel `预期\|json` 填写骨架 `{"code": 0, "message": "OK", "data": []}`，生成器在 `yield` 前仅写入 `case_dict['预期']['data'] = rows`，交由框架 `verify_response()`（`json_tools.diff`）全量比对顶层仅 3 键（无 `meta`）、每项 6 字段精确值与整体顺序。
   - **静态业务/绑定错误用例（`code != 0`）**：直接在 Excel `预期\|json` 固化完整预期 JSON——TP `25～27` 坚持写 `{"code": 2, "message": "赛事名称不能为空", "data": null}`；TP `28～29` 写 `{"code": 2, "message": "输入框不可少于 2 个字符宽度", "data": null}`；TP `9` 与 TP `32～35` 在 Excel 静态固化对应的确定性 `code=2` JSON（强业务契约为 `code=2, data=null`，不将未在 PRD/OpenAPI 约定的源码参考文案升格为需求契约）；TP `36` 按 2026-12-21 全局 `MethodArgumentTypeMismatchException` 实测统一口径静态固化 `{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}`。**严禁**在生成器中动态改写 `expect['message'] = actual['message']`，也**严禁**在 `yield` 后手写 `assert actual['code'] == ...`。

---

## 三、数据准备与清理

1. **造数决策（`代码编写规则.md` §2.1）**：采用**模块级共享静态初始化 Workbook（`data/init/竞彩赛事管理基础数据.xlsx`）+ 23 行四段式 `package` 级 fixture `sporttery_competition_base_data`**，实现**零单用例写库增量、零 `finally` 还原负担**。本接口全部为只读查询且需同时控制跨运动同数值 `league_id`、`int64` 大主键、`source_type=1/4`、孤立关系（目标缺失 `m_competition`）、`r_basic_data` 传统关系、通配符字面量、内部单/双空格、`name_en` `NULL` vs `""`、交叉排序与 `105` 条不分页大集合，静态基线是最简洁可控的方案。
2. **独占主键号段与专属前缀规划**：
   - **测试用固定整数主键**：`91130201～91130405`（远高于现存业务主键、远低于 `INT` 上限 `2,147,483,647`）以及 `9113020000001`（13 位 `BIGINT`，`> 2^31 - 1` 且 `< 2^53` 确保 Excel 整数零精度丢失，专供 TP 6）。
   - **保留绝不入库的缺失正整数 ID**：`91130298`（不在 `sporttery_football_league` / `sporttery_basketball_league` 插入，但在 `r_sporttery_basic_data` 预置足/篮各 1 条残留关系，专供 TP 35 模拟来源物理删除）与 `91130299`（不在 `m_competition` 插入，但在 `r_sporttery_basic_data` 预置 1 条孤立关系，专供 TP 12）。
   - **名称唯一性约束护栏**：`m_competition` 存在 `uk_short_name(sport_id, short_name_zh)`（`varchar(10)`）与 `uk_name(sport_id, name_zh)`（`varchar(20)`）且均 `NOT NULL`。所有基线行均使用专属 `Q2` 前缀/标识命名，严守 `short_name_zh <= 10` 字符、`name_zh <= 20` 字符且同运动下绝不重名。

| 依赖顺序 | Sheet / 物理表 | 首列清理键 | `API-002` 正交基线数据与核心用途 |
| --- | --- | --- | --- |
| 1 | `sporttery_football_league` | `league_id\|int` | `91130201`（`F1`/同号 `L_same`，`league_name` 刻意区别于标准简称）、`91130202`（他来源 `L2`）、`91130203`（无已有关系检索锚点）、`91130204`（仅足球存在供 TP 9）、`91130205`（仅有关系+孤立关系锚点 TP 4/12）、`91130206`（仅孤立关系返空锚点 TP 12）、`91130207`（排序交叉反序锚点 TP 22）、`91130208`（跨分支归并升序锚点 TP 23）、`9113020000001`（`int64` 大 ID TP 6） |
| 2 | `sporttery_basketball_league` | `league_id\|int` | `91130201`（与足球同数值 ID 供 TP 8）、`91130211`（篮球三类并集锚点 `B1` 供 TP 2）、`91130212`（篮球无关系检索锚点 TP 3/5/7）、`91130213`（仅篮球存在供 TP 9） |
| 3 | `m_competition` | `competition_id\|int` | `91130201～91130235`（35 条特性正交行，覆盖足/篮/网球 `sport_id=1/2/6`；仅已有/交集/仅命中；`short_name_zh`/`name_zh`/`name_en` 独立命中与三字段同命中；混合大小写 `Q2Premier Cup` 与 `Q2NbA杯`；通配符 `Q2K%1`/`Q2K_1`/`Q2K!1` 与干扰 `Q2KX1`/`Q2KY1`；空格 `Q2Super League`/`Q2SuperLeague`/`Q2Super  League`；附加标志全 0/1 组合；`jc_short_name`/`ctzc_short_name` 对照；`name_en` `NULL`（填 `'null'`）与 `""`（**单元格留空未写入，严禁 `write_string(..., '')`**）；交叉反序 `Z_Q2已有1`/`M_Q2已有2`/`A_Q2可配1`/`B_Q2可配2`；归并升序组；宽度=2 单汉字 `"曜"`/全角 `"Ｑ"`/双字母 `"q2"`/双数字 `"92"` 及 `"Q2测超"`/`"Q2NBA"`）+ `91130301～91130405`（105 条不分页行，`short_name_zh='Q2P001'～'Q2P105'`、`name_zh='竞彩候选不分页001'～'竞彩候选不分页105'`、`name_en='Q2NoPage_001'～'Q2NoPage_105'`，供 TP 24） |
| 4 | `r_sporttery_basic_data` | `relation_id\|int` | `91130201～91130222`（覆 `source_type=4` 各测试锚点当前关系、`9113020000001` 关联、交叉/归并已匹配组、`L2` 专属关系 TP 10、`source_type=1` 非竞彩隔离行 TP 11、指向缺失 `91130299` 的孤立关系 TP 12，以及指向缺失来源 `91130298` 的足/篮残留关系 TP 35） |
| 5 | `r_basic_data` | `relation_id\|int` | `91130201`（1 条传统 `source_type=1, sport_id=1, manual_competition_id=91130209, relation_status=1` 关系，供 TP 11 验证不混入当前竞彩关系） |

3. **清理与隔离保障**：`sporttery_competition_base_data` 在 `finally` 中严格按 `r_basic_data → r_sporttery_basic_data → m_competition → sporttery_basketball_league → sporttery_football_league` 逆序批量执行 `DB_CONN.delete(sheet, created[sheet])`。`m_competition`（TP 21）中预期为 SQL `""` 的 `name_en` 单元格在 `xlsxwriter` 生成时保持空白不调用 `write_string(..., '')`，确保 `pylightxl` 读取为 `''` 写入 MySQL 空串而不被转换为 `None`/`NULL`。

---

## 四、测试点到实施映射（39 个测试点：36 个自动化 → 74 条用例；3 个裁剪）

| 场景组 / 测试点序号 | 隔离基线与核心判据 | `处理数据` 表达式 | 展开条数 |
| --- | --- | --- | --- |
| **A：候选并集、去重与大 ID**<br>TP `1～6` | 足球 `F1=91130201`（1 条）、篮球 `B1=91130211`（1 条）三类并集与去重；足/篮无关系仅命中（2 条）；`91130205` 仅有关系零命中保留（1 条）；足/篮无关系无命中返 `[]`（2 条）；`9113020000001` `int64` 大 ID（1 条） | `assert_candidates_get(case_dict)` | 8 |
| **B：跨运动与关系隔离**<br>TP `7～12` | 足/篮隔离异运动与网球 `sport_id=6`（2 条）；同数值 `91130201` 跨运动来源表与关系隔离（2 条）；双运动错用对方来源联赛 ID 报 `code=2`（2 条）；`L2=91130202` 他来源不占用不泄漏（1 条）；非 `source_type=4` 与传统 `r_basic_data` 命中/不命中隔离（2 条）；指向缺失 `91130299` 孤立关系静默忽略与仅孤立返 `[]`（2 条） | `assert_candidates_get(case_dict)` | 11 |
| **C：名称模糊检索与通配符边界**<br>TP `13～19` | `short_name_zh` 前缀/中间/后缀（3 条）；`name_zh`（1 条）；`name_en` 全小写/全大写/混合大小写 + 简称内混写字母忽略大小写（4 条）；三字段 OR 合并与去重（1 条）；`K%`/`K_`/`K!`/`%%`/`__` 字面转义不扩散（5 条）；内部单空格 `Q2Super League` 不拆词（1 条）；附加标志 `bd_betting_flag`/`collect_match_flag`/`nami`/`beitai`/`type` 不过滤（1 条） | `assert_candidates_get(case_dict)` | 16 |
| **D：响应字段投影与可空区分**<br>TP `20～21` | `m_competition` 6 字段严格投影、不借用来源联赛名与 `jc_short_name`/`ctzc_short_name`（1 条）；`nameEn` `NULL` 与 `""` 同批区分且不异常（1 条） | `assert_candidates_get(case_dict)` | 2 |
| **E：排序与不分页**<br>TP `22～24` | `91130207` `matchStatus=1` 置顶交叉反序（1 条）；`91130208` 跨分支合并分组内简称全局升序（1 条）；`91130301～91130405` 共 `105` 条全量返回且顶层无 `meta`（1 条） | `assert_candidates_get(case_dict)` | 3 |
| **F：关键词必填校验（暴露 §7.1.1 偏差）**<br>TP `25～27` | 省略 `queryString`（参数表留空 `''` 弹键，1 条）；`queryString=""`（参数表填 `'null'` 发 `?queryString=`，1 条）；纯空白 `"   "`/`"\t\n "`/`"\u3000\u3000"`（3 条）；均坚持静态断言 `code=2`、`message="赛事名称不能为空"`、`data=null` | `assert_candidates_get(case_dict)` | 5 |
| **G：关键词字符宽度门禁与裁剪**<br>TP `28～31` | 宽度 1 拦截 `"a"`/`"1"`/`"%"`（3 条）；首尾空格/全角空格裁剪后宽度 1 拦截 `"  a  "`/`"\u3000a\u3000"`（2 条）；宽度 2 通过 `"曜"`/`"Ｑ"`/`"q2"`/`"92"`（4 条）；合法词首尾裁剪匹配 `"  Q2测超  "`/`"\u3000Q2NBA\u3000"`（2 条） | `assert_candidates_get(case_dict)` | 11 |
| **H：运动与来源联赛参数校验**<br>TP `32～35` | `sportId` 省略（`''` 弹键）与空串（`'null'` 发 `?sportId=`）（2 条）；`sportId` 非 `1`/`2` 取值 `0`/`-1`/`3`/`6`/`13`/`14`（6 条）；`sportteryLeagueId` 省略/`'null'`/`0`/`-1`（4 条）；足/篮传入物理删除缺失 ID `91130298`（含残留关系）拒绝（2 条） | `assert_candidates_get(case_dict)` | 14 |
| **I：参数类型绑定与溢出**<br>TP `36` | `sportId="abc"`、`sportId="2147483648"`（`int32` 溢出）、`sportteryLeagueId="abc"`、`sportteryLeagueId="9223372036854775808"`（`int64` 溢出，经 `write_string` 直填 Excel）；均静态固化 `{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}` | `assert_candidates_get(case_dict)` | 4 |
| **裁剪项（不进入脚本）**<br>TP `37`、`TP 38`、`TP 39` | `TP 37`（`API-005` 写后跨接口刷新）、`TP 38`（无状态 GET 连查/只读样板）与 `TP 39`（隔离环境 `code=31` 服务异常）按 1.3 节裁剪，不设 `pytest.skip` | — | 0 |

---

## 五、Excel、脚本与执行

### 5.1 Excel 用例工作簿设计（`data/data-bff/接口测试用例_查询标准赛事候选.xlsx`）

1. **`接口路径`**：`查询标准赛事候选` → `/data-backend/relations/sporttery/competition/candidates`
2. **`查询标准赛事候选`**（74 行）：表头为 `测试内容`、`处理数据`、`请求方式`、`是否登录`、`用户名`、`密码`、`预期\|json`、`描述`；`是否登录`、`用户名`、`密码` 三列统一留空复用默认全权限账号；成功用例 `预期\|json` 填骨架 `{"code": 0, "message": "OK", "data": []}`，失败用例均填完整静态 JSON（含 TP `25～27` 的 `"赛事名称不能为空"`）。
3. **`查询标准赛事候选-参数`**（74 行）：表头严格仅含真实接口参数列 + 最右侧无表头对齐编号列 `''`（防全空行触发 [common/data.py](../../../../../../test-league-platform/common/data.py) L960 提前截断）：
   `sportId`、`sportteryLeagueId`、`queryString`、`''`（填 `1..74`）。
   - **GET Query 去 `\|int` 与零 `set_param` 收敛**：HTTP GET 查询串在 `httpx` 中本质为字符串，参数列不加 `\|int` 后缀，固定整数主键（含 13 位 `9113020000001`）与 TP `36` 的非整数/溢出值（`'abc'`、`'2147483648'`、`'9223372036854775808'`）均通过 `xlsxwriter.write_string()` 直接写入参数表，既防 Excel 15 位浮点精度丢失、无需查库反查转换，又彻底省去 `set_param` 中间函数；未写入空单元格（`pylightxl` 读为 `''`）由 `assert_candidates_get` 弹键表达**省略参数**（TP `25`/`32a`/`34a`）；单元格 `'null'` 经框架转为 `None` 保留在 `params` 中由 `httpx` 发 `?key=` 表达**显式空串**（TP `26`/`32b`/`34b`）；空白与全角空格串（`"   "`、`"\t\n "`、`"\u3000\u3000"`、`"  a  "`、`"\u3000a\u3000"`、`"  Q2测超  "`、`"\u3000Q2NBA\u3000"`）经 `xlsxwriter.write_string` 写入并在 `pylightxl` 读回原样保留。

### 5.2 Python 测试脚本设计（`test_get_sporttery_competition_candidates.py` · 2 函数、≤ 75 逻辑行，0 函数传 `data_bff`）

| # | 完整函数签名 | 职责 | 覆盖数 |
| --- | --- | --- | --- |
| 1 | `assert_candidates_get(case_dict: CaseDict)` | **唯一主处理函数（严格单参）**：弹出留空参数（`v == ''`，保留 `v is None` 供发 `?key=`）；当 `case_dict['预期'].get('code') == 0` 时，先按 Q1 校来源存在性（`int(params['sportId'])`、`int(params['sportteryLeagueId'])`），再将 `queryString` 去首尾空白、转小写并转义 `!`/`%`/`_` 构造 `like_pattern`，在纯净 `CANDIDATE_BASE_SQL` 后拼接 Q2 的 `WHERE`/`GROUP BY`/`ORDER BY` 查询结果写入 `case_dict['预期']['data']`；`code != 0` 直接交由框架校验静态预期 | **74 条** |
| 2 | `test_get_sporttery_competition_candidates(data_bff: DataBff, sporttery_competition_base_data, case_dict: CaseDict)` | **严格 1 行 Pytest 入口**：`data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))` | 全部 **74 条** |

- **门禁自检**：`query` 类型阈值对比——顶层函数 `2 <= 5`、独立处理函数 `1 <= 4`、逻辑行预计 `<= 75 <= 160`、0 函数传 `data_bff`、0 处 `data_bff.session`、0 `set_param`、0 私有 `_` 函数、入口严格 1 行、0 `pytest.skip`、0 多线程并发与独立 `httpx.Client`、0 动态改写 `预期['message']`、0 Python `sorted(key=)`、0 `>10` 键字面量字典、顶层 SQL 无 `WHERE`/`ORDER BY`/`LIMIT`。

### 5.3 执行策略

全 74 条用例均依赖 `package` 级 `sporttery_competition_base_data` 独立构造并清理共享基线，支持 `-k` 任意单条独立执行；统一串行执行，禁止并发，可与 `MOD-11-03` 其他接口同包串行回归无冲突。

---

## 六、实施前门禁和验证

1. **只读环境前置预检**：
   - 运行 `python -X utf8 tools/db_schema/db_inspect.py show sporttery_football_league sporttery_basketball_league m_competition r_sporttery_basic_data r_basic_data` 复核最新表结构无漂移；
   - 查询确认 `91130201～91130405`、`9113020000001` 与全部 `Q2` 专属 `short_name_zh` / `name_zh` 在目标库未被占用；
   - 核实目标环境 `toto_permission` 已入库 `#148`（`jcxxgl:jcssgl:query`）且默认全权限账号具备该权限；
   - 复核 TP `36` 已按 2026-12-21 全局统一口径固化 `{"code": 2, "message": "参数格式不正确: <参数名>", "data": null}` 至 Excel；确认 [api-query-oracle.sql](./api-query-oracle.sql) 在目标库 `EXPLAIN` 语法无误。
2. **静态语法与规范审计**：
   - `python -m py_compile` 检查 `test_get_sporttery_competition_candidates.py` 与 `conftest.py`；
   - 运行 [audit_test_module.py](../../../../../.codex/skills/api-test-implementation/scripts/audit_test_module.py)（`--api-type auto`），要求输出 `=== AUDIT PASSED (query) ===`。
3. **Excel 生成与三重读回**：
   - 仅使用 `xlsxwriter` 生成 `data/init/竞彩赛事管理基础数据.xlsx` 与 `data/data-bff/接口测试用例_查询标准赛事候选.xlsx`；
   - 依次通过 Microsoft Excel COM 打开、`pylightxl` 读取及 `api_test_data()` 读取，重点核验 TP `21` `name_en` 空串（`''`）vs `NULL`（`None`）、TP `27`/`29`/`31` 纯空白与全角空格 `\u3000` 原样保留、`'9113020000001'` 与 `'9223372036854775808'` 字符串写入精度无损及 74 行参数对齐无断点。
4. **执行与回归门禁**：
   - `pytest --collect-only` 确认收集 74 条用例；
   - 连续两轮串行运行 `pytest -v testsuites/data-bff/sporttery_competition/test_get_sporttery_competition_candidates.py` + 代表性 `-k` 单条独立运行；明确 TP `25～27`（5 条）在后端修复 §7.1.1 文案偏差前预期失败并归类为“接口缺陷”，其余 69 条预期全部通过，严禁妥协修改正确预期；
   - 跑后复查 5 张表在 `91130201～91130405`、`9113020000001` 范围零残留及 `git diff` 无临时脚本残留，再按 `代码编写规则.md` §10.1 输出规范审核结论。
