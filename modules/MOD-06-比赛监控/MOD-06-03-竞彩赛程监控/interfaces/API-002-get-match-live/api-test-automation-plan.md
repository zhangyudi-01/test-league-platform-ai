# API-002 竞彩比赛进程信息自动化实施方案

> operation：`GET /sporttery/match-monitor/live`；BFF：`/data-backend/sporttery/match-monitor/live`  
> 当前状态（2026-12-01 对账）：本方案描述的 45 函数结构、专用 Workbook、`create_bd_batch_matchup` 赛程 fixture 已被测试仓 2026-11-07 的实现取代——脚本为 3 个处理函数 + 1 行入口（`query` 类型），全部数据来自模块共享基线 `data/init/竞彩赛程监控基础数据.xlsx`，用例表 49 行。2026-11-13 本机 Allure 历史汇总为 48 passed / 1 skipped，不代表当前用例表已复测。详见第七节末尾「2026-12-01 对账」。下方 2026-11-05 及以前的记录为历史过程。
> 历史说明：下方第一节至第六节（含 2.1、2.2 草案与逐组映射、4.1、4.2、4.3）均为 2026-11-02～11-05 的设计与过程记录，其函数名、Workbook、fixture、映射与「待审核/未实施」措辞不代表当前状态。当前实现以测试仓代码和第七节「2026-12-01 对账」为准。

## 一、依据与边界

- [接口分析](./interface-analysis.md)、[接口问题](./clarification-questions.md)、[单接口测试方案](./api-test-plan.md)，当前测试点为 1～47；[ADC-001](./data-closures/ADC-001-live数据路径.md)、[DC-002](../../preanalysis/data-closures/DC-002-进程解析数据闭包.md)、[FC-002](../../preanalysis/context-cards/FC-002-竞彩进程解析链路.md)。用户于 2026-11-03 审核通过本实施方案修订、确认测试方案 1～47 均已审核；2026-11-04 对 `init_db` 和 builder 的最新要求见第七节。
- [历史复用回顾](../../reference-analysis/match-monitoring-reuse-review.md)、旧进程需求与测试脚本只提供足球事件、造数和项目组织参考；不引入旧接口入参、旧空集合行为、旧 SQL 的最新/正式记录选择，也不添加篮球进程预期。
- 用户已确认：`if_change` 表示竞彩队序与标准方向的关系，最终事件方和比分依球队身份与竞彩队序一致；无元素集合为 `[]`，元素缺值为 `null`。OpenAPI 中旧的“未查询为 null”描述与确认口径有差异，按已确认需求断言，记录文档差异，不据此改期望。
- 本轮实现并验证全部 1～47，不修改已审核的业务预期。

## 二、Oracle 与比较边界

[api-query-oracle.sql](./api-query-oracle.sql) 提供 6 条可独立参数化的 MySQL 只读查询：竞彩与标准比赛/贝泰球队事实、纳米原始 `incidents`、允许类型贝泰事件、全部正式赛程、当前用户审核、贝泰事件原始快照。执行参数分别为 `[P]`、`[S]`、`[H,H,H,H,S]`、`[S]`、`[S,当前账号]`、`[贝泰来源比赛ID]`；P 为请求官方 ID，S 从首条查询读取并对照本次 fixture 返回的 ID，H 由用例按 3.2 的球队关系单独验证得到。测试账号来自现有认证配置，不写入工作簿或文档。

1. **球队身份先行**：每场按 3.2 登记抽象球队 A/B：竞彩、标准化与贝泰的球队关系由关联表回读核验；本次合成纳米 JSON 的 1/2 对应 A/B 是显式构造约定，helper 不创建纳米比赛或球队档案。确保两队不同且 H 恰等于贝泰两队之一。不能仅凭 `if_change`、审核方向、被测返回值或跨来源不同 ID 的数字相等推导身份。纳米预期按原始数组逐项解码、按已构造身份决定是否交换 1/2 和两侧比分；中立 0 不变、缺失 position 保持 null。贝泰 SQL 用 H 直接计算 position 和分数，原始字段与响应逐项对应。SQL 对 team 为 null/未知的 position 不指定预期，测试点 30 仅核对 team。
2. **读取事实而不复刻服务**：SQL 不根据审核或确认选择一个“优先记录”；场景 42～46 通过查询确认准备的状态，再独立核对最终竞彩方向。正式赛程必须恰好一条、当前账号赛果审核最多一条；不满足则按数据前置失败，不采用 `LIMIT 1` 或“最新记录”弥补。输出相同不能证明内部执行顺序。
3. **列表和顺序**：纳米使用原 JSON 数组次序；不存在 live 行、SQL NULL、空数组均期望 `[]`。贝泰比较完整符合九类的事件集合，`orderId` 不同的升序；相同 `orderId` 的事件按 ID 逐一对应并断言各出现一次，不约定同组顺序，也不增加 ID 排序为接口要求。用例数据须隔离，使返回范围不仅限于本次记录 ID 的查询也不会混入其他事件。
4. **元素和时间**：按 OpenAPI 字段名映射，不用默认 `0`、空字符串或空数组替换 null；查询 `team=null` 时不猜测 position。日期时间保留数据库原值，并在确认测试环境、接口时区/序列化后作等价时间比较，不强加字符串格式或未经确认的时区。涉及 null 字段显式检查键存在且值为 null。
5. **只读性**：测试点 47 在调用前后按主键快照语句 1 和原始贝泰事件查询的关联、`if_change`、来源 ID、team/比分，不用已换向的语句 3 代替原值。测试时禁止并发采集/修改该独立数据；失败不能简单归因于本接口。
6. **包装/错误**：成功核对 HTTP 200、`code=0`、`message=OK` 和目标数据；错误 1～7 只核对 `code=2`，不限定错误 HTTP 状态、message、data。现有 `API.request` 的 `expect_http_code or 200` 无法关闭状态码检查；须先确认真实传输行为，必要时以经审核的最小范围方式使错误用例可只断言业务码，不修改测试点预期。此问题是工程门禁，非已验证缺陷。

### 2.1 client 与 generator 的断言分工

- `DataBff.test` 继承 `API.test → request → verify_response`：client 首次 `next(generator)` 后登录、发请求；`request` 的 `finally` 先 `send(actual_result)` 执行 generator 后置，再检查 HTTP 和预期。入口不手动推进 generator。
- HTTP 默认断言 200，`expect_http_code or 200` 不能关闭。非空 `预期` 且状态非 500 时才调用 `json_tools.diff` 作完整响应比较；状态 500 跳过比较。空 `预期` 时默认成功字段不一致只打印，不抛断言，不构成成功校验。以上是源码静态分析，不是实测。
- **现有实现，待按 2.2 修订**：本接口使用空 `预期`，避免把未约定字段、同序事件或错误响应写为完整预期。成功场景 HTTP 200 由 client 断言；generator 显式断言 `code=0`、`message=OK` 和该场景的 `data`、顺序、空值、字段或只读判据。错误场景仅显式断言 `code=2`，但 HTTP 仍受默认 200 限制；要真正不限制 HTTP 须先审核最小适配并验证，不能称为已覆盖。第 9 点第二次请求的状态、成功包装和 data 比较须单独负责。
- 请求失败时响应可能缺失或残留，登录失败会尝试再次推进 generator；后置断言不得把残留当本次结果，清理须独立且不遮蔽原异常。须用受控异常测试验证。

### 2.2 请求前动态预期重构草案（历史记录）

- 已核实目标 Workbook 主 Sheet 没有 `预期|json` 列，`api_test_data()` 读出的 47 条初始预期均为 `None`。这不代表框架要求空预期：`API.test()` 先执行 generator 的 `yield` 前部分，再将当时的 `case_dict['预期']` 传给 `request()`；`verify_response()` 会用 `json_tools.diff` 比较完整 JSON。此前由此认定必须在每个成功处理函数手写响应断言，是对框架使用方式的错误判断。
- 按用户指定的 `testsuites/data-bff/team/test_nami_team_get.py` 模式，普通成功用例在主 Sheet 使用完整成功响应骨架，业务准备完成后调用一个本接口公共预期流程：从已审核 SQL 和当前比赛的独立来源数据组装 `liveIncidents`、`beitaiLiveIncidents`，在首次请求前写入 `case_dict['预期']['data']`。实际数据中的 ID、事件字段、空集合、方向和比分均从本次数据和已确认规则得到，不从接口响应复制。特殊准备函数只负责对应业务场景并通过调用或 `yield from` 复用公共流程；不要再给每个函数重复写首次请求的成功包装、完整 JSON、数组长度或字段断言。
- 测试点 1～7 的已审核契约只规定错误 `code=2`，没有确定完整的错误 message 或 data；`json_tools.diff({'code': 2}, actual)` 会将额外字段视为差异，不能用伪造的完整预期代替局部业务码断言。框架仍默认要求 HTTP 200，这一限制继续单独记录，不据此声称覆盖了其他 HTTP 状态。
- 测试点 22 不约定相同 `orderId` 的相对次序，测试点 30 不约定 `team=null` 时的 `position`。这两类场景需要保留不强加未定义字段/顺序的特殊比较；不能为使用完整 JSON 对比而指定事件顺序或猜测 position。测试点 28 及其他含日期时间的事件按已确认的时间语义比较；若使用格式归一化，必须先验证字段的语义等价，不能从未验证的实际响应反推预期。
- 测试点 9 的第二次请求和测试点 47 的数据库前后快照是框架首次响应完整比较无法替代的业务检查，应保留；测试点 10 的目标/对照比赛隔离仍需由独立来源数据证明。其余场景的响应断言须逐项审查，仅保留框架完整比较没有覆盖的判据。
- 不改变 1～47 的业务判据、默认测试账号、`create_bd_batch_matchup` 或 `data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))` 主入口；继续复用共享 `sporttery_match_monitoring/conftest.py`，不影响其他接口的 fixture；不调用、新增或修改 `init_db`。保留已有临时数据的所有权及精确清理，不因重构改变已确认的 `[]`、`null` 或队序预期。

**实施前仍需完成**：当前 12～46 等用例在 `处理数据` 中传入事件、方向、空值或审核状态字面量，与最新 Skill 的硬门禁冲突；普通完整预期的球队身份和时间表示也需逐组核实。需先给出每组数据从真实请求、已有 fixture/数据库或必要的场景准备中取得的具体映射，核对 `data/init` 和单用例增量的所有权，并更新 4.2 与 Workbook 映射，经审核后再修改脚本或 Workbook；不得增加场景 Key、按用例标题/编号路由，或照搬实际响应。此草案只纠正方向，不表示重构已经完成或通过审核。

#### 逐组映射核查（2026-11-04，历史记录）

用户已确认动态预期重构方向并要求实施。此前本方案将方向性草案交付审核，却没有先补齐下面的具体映射，是方案准备遗漏；旧的 4.2 及其“已审核并实施”只代表当时的历史版本，不表示已经符合当前 Skill。本轮未修改测试脚本、用例或基础数据；已在 dev 单独执行原有请求校验组，结果见第七节，不代表动态预期重构完成。

| 测试点 | 当前数据与可行方向 | 尚需解决的映射和验证 |
| --- | --- | --- |
| 1～7 | 真实请求和自然键已在参数 Sheet；不同标准比赛的 ID 由现有 fixture 返回，错误响应只检查明确约定的 `code=2`。 | 不把未经约定的错误 message 和 data 组装成完整预期；保留框架默认 HTTP 200 的覆盖限制。当前 fixture 上下文确实用于绑定比赛，不能为了形式去掉。 |
| 8～10 | 继续用现有竞彩基础行和 builder 创建的标准比赛；8 构造纳米来源，9 比较两次请求，10 使用两场有区别的来源。 | 写入完整预期前，需明确纳米来源主客与竞彩球队身份如何独立核实，不能只根据 `if_change` 推断；第 9 点不能让第二次请求覆盖框架要比较的第一次响应。 |
| 11～18 | 当前相同请求指向同一基础比赛，但额外实参分别控制来源关联、无行、SQL NULL 和空数组。 | 移除实参后必须仍能独立构造这些不同状态；可按来源状态划分有业务意义的准备入口，但需先给出逐行入口及复用方式，不能简单让所有行调用同一函数。 |
| 19～21、23～29 | 可以评估在一次业务场景中构造包含九类事件、过滤反例、非插入顺序和多字段值的事件集合，由同一 SQL oracle 构造完整预期，使字段检查由框架完成。 | 逐点对照各事件的实际字段及 NULL，证明每一条仍满足原测试点，确认时间值的等价比较方式；不能仅因为多个用例运行相同 generator 就声称都已覆盖。若合并改变原场景造数，应先修订映射并审核。 |
| 22、30 | 同顺序号不保证相对顺序；`team=null` 的 `position` 没有确认值。 | 分别保留对未约定顺序或字段的局部业务比较；不能强行补出排序规则或从接口实际值复制位置到预期。 |
| 31～35 | 可以评估用一组有序纳米事件覆盖不同类型、完整字段、显式 NULL 和缺失字段，从数据库 incidents 构造预期。 | 确认该组合在每行仍满足原测试点，且缺失与显式 NULL 的原始输入可独立核验；合并会改变造数时先修订映射并审核。 |
| 36～41 | 保留同序、反序和单边 NULL 三类真实方向状态；两来源事件可以在同一比赛生命周期内按已确认身份共同验证。 | 需明确每条 Excel 行如何选择相应业务准备，且不传方向字面量、不按标题或编号路由；球队关系、两来源 ID 和清理归属仍按 3.2 核验。 |
| 42～46 | 当前审核、确认、竞彩方向的组合互不相同；账号继续由现有默认登录及审核封装提供。 | 请求及当前三场竞彩基础比赛没有保存这些差异。需要在具体数据闭包与有业务含义的准备入口之间作出可审核的选择；不能伪造请求参数、添加场景控制表或大量单行转发函数。 |
| 47 | 原业务入口已有固定反序数据和请求前后快照，可保留只读比较。 | 首次响应仍需独立完整预期，来源球队身份、时间语义和非重复响应断言需与其他成功场景一起核实。 |

下一步须在上述候选中落定每组的真实数据行、关联与清理、Excel 表达式和预期比较方式；尤其 11～18、36～46 目前不能由现有请求或已装库数据唯一推导差异。若方案需要扩展 `data/init`、改变 builder 创建规模或调整场景造数，先提交具体映射审核。不得以本表的候选方向当作已经审核的实现方案。

**本次框架验证**：使用 `httpx.MockTransport` 模拟 200 响应，generator 在 `yield` 前写入预期后，`API.test()` 对一致结果通过，对内容不一致的结果抛出断言。另对 `json_tools.diff` 验证：实际对象附加字段或数组顺序变化均产生差异。此为本地模拟验证，未连接数据库、调用真实接口或修改测试代码，不代表 47 条用例已经按新结构实现或通过。

## 三、数据闭包与所有权

### 3.1 造数选择与共用基线

- 组合方案：共享竞彩基础层用 `data/init` 专用 Workbook；标准比赛、贝泰比赛及北单赛程链复用 `common/draw.py:create_bd_batch_matchup`；进程、审核及临时关联是单用例增量。旧 builder 不创建竞彩赛程，因此不能单独覆盖完整闭包；每行都新建整条链会重复造数，单用例只做必要的关联和差异。与列表接口的 Workbook 分开，避免两个接口争用或互相依赖清理。
- 拟建 `data/init/竞彩比赛进程信息基础数据.xlsx`。每表一个 Sheet，首行为字段名和项目类型、第二行为说明，第三行开始为可直接入库的值；Sheet 顺序即插入顺序，首列为主键和清理键：

| 顺序 / Sheet | 固定基线示意（P、T 均代表实施时经授权且验证未占用的具体数值，不是入库占位符） |
| --- | --- |
| 1 `sporttery_football_team` | 四个不同球队 `T1A、T1B、T2A、T2B`，分别填 `team_id`、可区分的 `team_name` / `team_full_name`。 |
| 2 `sporttery_football_match` | `P1` 对应 `T1A/T1B`，`P2` 对应 `T2A/T2B`，`P3` 可复用 `T1A/T1B`；三个 `s_match_id` 均为 SQL NULL，`if_change=0`。`P1/P2` 支持第 10 点的两场隔离，`P3` 用于第 6 点未关联。每行填不同的 `match_no`（例如 `LIVE002A/B/C`）供定位，以及 `match_id`、主客队、关联、方向和实际库必填字段；日期与销售状态不是本接口前置，不增加联赛或赔率。 |

  真实 ID、字段类型、NULL 表达和额外必填字段须在实施前对照实际库及项目 Excel 读取器确认；固定主键逐个查重，任何冲突即停止，不覆盖、删除旧行或改用环境残留。球队表为构造可核对的竞彩球队身份而建；不额外预置 `r_sporttery_team_data`，它依赖动态 S，属于用例增量，不在 Workbook fixture 中动态回填外键。
- 显式模块级 fixture `sporttery_live_base_data` 通过 `Excel` 读取 `excel.file.ws_names` / `get_asdict`，通用插入并逐次登记已成功主键；最终按 Sheet 逆序和主键精确删除。它只负责 setup/teardown，其基础行不传给 generator，业务函数不重新读取 Workbook。只保留读取、查重、插入、yield、清理及安全必要的 `try/finally`，不新增表名/角色/字段映射、表级分支、外键回填或第二套元数据；中途失败也只回收已成功登记的键。
- 另一显式模块级 fixture `sporttery_live_matches` 调用 `create_bd_batch_matchup(match_count=2, sport_id_list=[1], batch_count=1)`，使用工程默认账号，保存返回的 `draw_no`、`game_draw_id`、`match_ids`、`batch_ids` 和各 `formal_matchup_ids`；用例在绑定时核对两个不同 S 各有一条正式赛程。创建函数从环境候选随机复制标准比赛及贝泰比赛，不保证各候选球队相同；按用户要求直接使用已有创建函数。旧 `match_live_matches` 的 40 场和开售流程不直接复用，当前接口不要求开售。
- pytest 入口显式依赖两个 fixture，单条运行也建立两组基线；同模块串行复用。generator 按 4.1 从真实参数定位 P，需要时直接消费比赛 fixture 返回的 S，将 P 临时关联 S 并修改方向、队序，结束恢复。新增 `match_no` 定位随本方案修订获审核，隔离仍待核实。第 6 点用未关联 P3；第 5 点用真实请求字段中查证不存在的 ID，禁止并发创建；第 10 点绑定两组 P/S 并准备可区分事件。

### 3.1.1 基线与单例增量对账

| 数据和键 | 基线 / 场景目标与责任 |
| --- | --- |
| 竞彩球队和比赛 | fixture 创建并按 `team_id=T1A/T1B/T2A/T2B`、`match_id=P1/P2/P3` 逆序删除；`match_no` 无数据库唯一约束，装库前对 A/B/C 全局查空、使用时参数化查询且恰好一行。generator 修改目标 P 的关联、方向、队序和自动更新时间，按 P 恢复；不能重插基线。 |
| 标准比赛和赛程 | builder fixture 持有返回的奖期、`match_ids=S1/S2`、正式赛程及批次主键；generator 按 S 与赛程主键保存并恢复字段，fixture 证明归属后回收。两场分别核实来源关联及每 S 恰好一条正式赛程。 |
| 竞彩球队关系 | Workbook 不创建；generator 对目标场两队按 `(sporttery_team_id,sport_id,manual_team_id)` 查空、排查冲突映射后创建，记录 `relation_id` 清理。第 10 点两场各自核实，不能复用其他比赛的关系。 |
| 贝泰事件 / 纳米 live | 基线不预置本次来源事件；generator 在目标贝泰 `match_id` 下逐 `event_id` 创建和删除；纳米按新 `nami_match_id` 区分无行、SQL NULL 和 `[]`，删除新增行并恢复 S 原来源 ID。两场来源和事件归属各自核实。 |
| 审核 / 确认 | 基线不预置当前场审核；按 `check_source_id=S`、审核类型和账号查冲突，generator 记录并删除各 `check_id`；按本次正式赛程主键恢复状态，不宽条件清理。 |

固定主键、自然键和关系唯一键写入前须在受控库查冲突。Workbook 用于多场共享的稳定关系；事件、状态和审核随单例改变且须恢复，留在 generator。基线不需固定业务日；若为定位新增日期或变更既定闭包，先核查其他用例查询范围并重新审核。

本地 `global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql` 显示球队和比赛主键为 BIGINT，比赛 `s_match_id` 可空 INT、`match_no` 可空 VARCHAR(10)、`if_change` 可空 TINYINT，`update_time` 自动更新；关系表 `relation_id` 自增且上述三列组合唯一。其他 builder、事件、审核及清理涉及的全部列、默认值和约束本轮尚未逐项完成 DDL 对账，实际 dev 库结构也未核验；实施前补齐并只读核实，不符或无法安全验证即阻断相关写库。

### 3.2 球队身份与场景增量

- 对每个需要方向判断的 P/S，先从本次 S 读取不同的标准主客 `A/B`，从其复制的贝泰比赛读取主客来源 ID，并核对 `r_team_data` 中 `source_type=3` 的映射分别指向 A/B；不满足唯一一致关系则该场景阻断。对需要暂时清空贝泰 ID 的场景，须在清空前读取并保存来源球队事实。用例按 `T1A→A、T1B→B`（第二场使用 `T2A/T2B`）插入两条 `r_sporttery_team_data`，`source_type=4, sport_id=1`。写入前查明 `sporttery_team_id`、`sport_id`、`manual_team_id` 唯一组合不存在并排除同球队冲突映射；每次插入后按该完整组合回查唯一 `relation_id` 并登记。`DB_CONN.insert` 返回受影响行数而非新增 ID，禁止将返回值当成主键，也不使用最大 ID 定位。插入成功但回查失败时，在无并发写入且已证明组合原先不存在的前提下按完整唯一组合回收；无法证明归属或获得稳定结果即阻断，不扩大删除。该表是验证/构造真实身份关系的用例数据，不声称进程接口一定查询该表。
- 同序用竞彩 `T1A/T1B`、`if_change=0`，反序用 `T1B/T1A`、`if_change=1`；由上述关系独立确定 H（竞彩主队对应的贝泰球队 ID），而不是根据标志位或响应推断。每场记录各自 A/B 对应关系，处理第 10 点时禁止跨场复用。
- `add_nami_football_live` 只创建 live 行并关联 S，不创建 `nami_football_match` 或球队关系。按测试点明确约定该人工构造的纳米 JSON 中 `position=1/2` 分别是本场标准 A/B，写入非对称比分并回读原始 JSON；这是受控测试数据的声明，不是已验证的纳米档案映射。若场景或实际接口要求可验证的真实纳米比赛/球队关系，则先找到可安全创建和清理的来源档案链，否则阻断该场景，不伪称已建立映射。
- 用例 generator 在 `yield` 前绑定 P→S 并准备本用例事件/审核、记录需要恢复的 P、S、赛程字段和新增主键，完成断言后删除自己的关系、事件和审核记录并恢复字段；fixture 不管理单例增量。竞彩表 DDL 的 `update_time` 会在更新时自动变化，恢复 P 时也须显式恢复原值并回读，实际库存在其他自动更新字段时一并处理。显式语义参数只描述无法从请求及 fixture 推导的来源数据或期望状态，不以标题、测试点序号或新增场景 Key 做二次路由。
- 来源事件属于单用例：贝泰 `add_beitai_live_event` 创建并返回 `event_id`，`delete_beitai_live_event` 按 event_id 清理；字段缺值必须显式覆盖默认空串/0。该 helper 使用 `MAX(event_id)+1`，与其他写入者并发可能冲突，必须串行且隔离采集，冲突按环境/前置失败处理，不覆盖现有记录。
- 纳米 `add_nami_football_live(S, incidents)` 产生独立来源 ID，更新 `s_match.nami_match_id` 并在 `incidents is not None` 时插入 live；`None` 代表**不插入行**，不代表创建 SQL NULL。测试点 16 须独立准备 live 行并明确写 SQL NULL；17 用 `[]`；15 用来源 ID 存在而 live 行不存在。对应 live 行按新来源 ID 清理。helper 用 `MAX+1` 也要求隔离并发；即使 S 为本次拥有，也必须在移除临时来源前恢复原始 ID，确保后续按关联清理的路径可用。
- 测试点 42～46 使用相同球队身份而独立更改北单确认/当前用户审核状态。`audit_match_result` 按封装默认账号和 S 写入或更新 `event_match_check` 并返回 `check_id`；先确认无既有审核，只清除本次创建的 ID。`swap_bd_batch_matchup_home_away` 会改正式赛程的主客队、`team_reverse` 和 `s_match.bd_matchup_home_team_id`，调用前记录原值并恢复。用户要求使用测试封装的默认账号；44、45 不额外引入审核账号，而是在本次创建的正式赛程和标准比赛上按审核记录准备确认状态及比分，再设置当前用户审核方向并回读核验。此处是查询接口的状态准备，不验证双人审核或确认工作流；修改均由原有快照恢复。
- helper 的创建、清理仅经源码核对，未实际运行。尤其 `create_bd_batch_matchup` 内部有多个独立创建/事务阶段；若中途失败、调用方尚未拿到完整返回值，必须先确认可追踪并精确回收已创建部分，再批准写库；若无法证明，停止实施并解决这个门禁，不用宽条件清理其他数据。

### 清理、失败与重跑

1. generator 在首次写入前进入 `try/finally`，记录本次创建的关系唯一键、event_id、纳米来源 ID、审核 check_id 和原字段；不得删除 fixture 的 P。按用户确认复用工程入口 `data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))`，不额外包裹 `close()`；框架负责推进 generator，后置断言避免覆盖已有异常。已验证本轮常规请求及断言失败时清理；未对所有中断方式做故障注入。
2. 清理顺序：删除本次审核 `check_id`、贝泰 `event_id`、新增纳米 live 行和竞彩球队关系 `relation_id`；恢复 P 的关联/方向/队序，以及 S 来源 ID、正式赛程队序、确认和比分等被修改字段。尤其贝泰 ID 暂置 null 时须在批量 teardown 前恢复原 ID；纳米 helper 的删除函数不恢复 S。禁止按 `match_id+账号` 扩大删除不属于本次测试的审核记录。
3. 用例结束后先断开并恢复 P→S；赛程 fixture 确认 `draw_no`、比赛及引用全部归本次所有且无外部引用后，调用 `delete_bd_game_draw_data(draw_no, delete_matches=True)`；Workbook fixture 再按相反 Sheet 顺序删除已登记的 P 和 T。fixture 顺序以依赖关系或测试入口明确保证，不依赖 pytest 参数顺序。旧删除函数会清理事件域并删除赛程/标准比赛/复制来源比赛，文档说明审计表保留；事故或外部新增引用导致无法证明归属时停止并报告，不扩大删除。按 ID 回查并重复运行两遍；审计保留不冒称完全无痕。
4. 若初始化赛程池被多个用例共享，每个用例只持有当前 S，恢复其状态后才交回池；单独运行任一 Excel 行时同一 fixture 仍创建所需基础链，不依赖其他用例。写库串行、禁并行采集或其他测试对同一 ID 写入。

## 四、测试点到实现映射

每个测试点对应一条独立 Excel 用例；编号不作为新路由字段。下表列出 Excel 实际调用的业务 generator，执行状态见第七节。共用的来源、队序数据准备和字段校验由私有函数承担，不按标题或编号二次路由；参数错误组在不需来源时最小化数据。

| 场景组/处理函数 | 测试点与每行重点 | 数据、断言及清理 |
| --- | --- | --- |
| 请求与关联 `assert_live_request`、`assert_live_valid_match`、`assert_live_mismatched_match` | 1 缺 sportId；2 缺 P；3 sportId=3；4 P=0；5 P 不存在；6 P 无关联；7 matchId 不一致 | 使用共用 P1/S、未关联 P3 或受控不存在值；语句 1 验证前置；仅断言 code=2；generator 恢复修改，fixture 清理基线。缺参按请求参数移除。 |
| 可选 ID `assert_live_optional_match_id`、`assert_live_match_id_consistency` | 8 不传且有单条纳米；9 传 S 与不传的响应相同 | 同一 P/S，隔离来源；8 按 SQL 2 和空贝泰断言；9 在同一用例数据生命周期内发两次请求、对比 data，均校验成功包装；最终统一清理，不依赖另一条 Excel 行。 |
| 比赛隔离 `assert_live_match_isolation` | 10 两场隔离 | 两场使用不同来源 ID 和事件标记，读取来源数据并检查对照事件未混入。 |
| 来源状态 `assert_live_sources` | 11 双来源；12 仅纳米 ID；13 仅贝泰 ID；14 两 ID null；15 纳米 ID 有但无行；16 incidents SQL NULL；17 incidents=[]；18 贝泰 ID 有但无事件 | 分别控制 S 的来源关联和 live/事件存在状态，读取来源并断言内容及 `[]`；清理并恢复各来源 ID。 |
| 贝泰范围/排序 `assert_beitai_event_types`、`assert_beitai_event_order`、`assert_beitai_same_order` | 19 九类各一；20 允许/非允许类型；21 order 3/1/2；22 两 ID 同 order | 每行仅创建目标贝泰事件，非目标纳米来源准备空数组；语句 3 按允许类型过滤，核对事件 ID/数量与非同号升序；22 允许同号任意排列。 |
| 贝泰字段 `assert_beitai_event_fields`、`assert_beitai_team_null` | 23 身份和时间字段；24 两球员换人；25 补时类型；26 非补时类型保留补时；27 其他属性；28 三种时间；29 可选字段 null；30 team null | 用 overrides 写入彼此不同值或显式 NULL；语句 3 逐字段映射，28 做时间语义比较；30 不断言缺队伍时 position；逐 event_id 清理。 |
| 纳米字段 `assert_nami_source_order`、`assert_nami_event_types`、`assert_nami_event_fields` | 31 来源顺序 60/10/30；32 类型 11/12/26/99；33 基础映射；34 null/缺失球员；35 缺失 position | 按场景准备 incidents JSON；贝泰来源 ID 保留但不创建事件；SQL 2 读取实际原文逐个映射，断言保序、字段存在及 null；按来源 ID 删除 live 并恢复 S。 |
| 竞彩方向 `assert_beitai_same_direction`、`assert_beitai_reversed_direction`、`assert_beitai_reversed_null_score`、`assert_nami_same_direction`、`assert_nami_reversed_direction`、`assert_nami_reversed_null_score` | 36 贝泰同序；37 贝泰反序；38 纳米同序；39 纳米反序；40 贝泰反序单边 null；41 纳米反序单边 null | 各行只创建目标来源事件，非目标来源保持空集合；按 A/B 身份映射及标准、审核状态推导 position/比分；关联和事件按本次 ID 清理恢复。 |
| 审核/确认五个业务入口 | 42 审核 B/A、竞彩 B/A；43 审核 B/A、竞彩 A/B；44 已确认 B/A、审核 A/B、竞彩 B/A；45 已确认 A/B、审核 B/A、竞彩 A/B；46 审核 A/B、竞彩 A/B | 五个入口分别表达测试点组合，直接复用方向生命周期和 `_prepare_live_review`；单独准备正式赛程和默认账号审核；44/45 在本次拥有的记录上定向准备确认状态，再调整当前用户审核方向并读回验证；按 check_id 清理，恢复赛程和 S。不以此验证确认工作流。 |
| 源数据只读 `assert_live_read_only` | 47 反序查询前后原始关联、来源 ID 和贝泰比分不变 | 按主键比较原始快照，校验成功包装及两来源响应的事件方向、比分；隔离其他写入；按上节逆序清理。 |

每组使用 Workbook 基线 P 和 fixture 独占的 S，由各行仅创建或修改需要的增量；SQL 1～6 按需调用，不因某组不需要审核而虚构审核数据。实际实施需逐行核对四列表格，尤其 23～30 的全部字段和 36～46 的球队、比分，不用一条笼统 JSON 比较替代条件判定。

### 4.1 Excel 到 generator 的具体差异

本节保留重构前的设计和映射以供追溯；当前实现以 2026-11-05 结构重构记录及代码为准。

`处理数据` 直接指定业务函数，优先传 `case_dict`；必要且无法从真实请求推导的场景差异才以具名业务数据参数承载，不新增控制列，不从标题、编号或场景码再分发。具体 ID 来源和唯一性如下，示例是设计而非已创建数据：

- 参数 Sheet 保留真实字段 `sportId|int`、`sportteryMatchId|json`、`matchId|int`。合法 P 的 `sportteryMatchId` 单元格写 JSON 对象，如 `{"match_no":"LIVE002A"}`；P3 用 `{"match_no":"LIVE002C"}`。`Excel.get_asdict` 的 `|json` 转换后由 `api_test_data` 合并入 `case_dict['参数']`；generator 在首次 `yield` 前以 `SELECT match_id FROM sporttery_football_match WHERE match_no = %s` 参数化查询，严格要求恰好一行，将对象替换为所得整数。`match_no` 不是数据库唯一键，需装库前全局查空、运行期隔离并逐次检查唯一性；不得直接发送对象。本次闭包修订已获审核，后续实质变更仍须复审。
- 直接 ID 保持在 `sportteryMatchId` 同一列：第 4 点用文本单元格写 JSON 数字字符串 `0`，第 5 点同样用文本写受控不存在的整数，发送前确认不存在；第 2 点删除该键。不可写 Excel 数值 0：现有 `|json` 转换按真假值分支，数值 0 会变成 `{}`，非零数值也不能直接交给 `json.loads`；文本 `0` 才解析成整数 0。空单元格同样会成为 `{}`，缺参须在 generator 中明确删除键，并通过项目读取链验证。缺参和非法场景不额外构造定位列或复制 ID；最终请求只含契约参数。
- `sporttery_live_base_data` 仅为测试入口 fixture，不作为处理函数参数；`sporttery_live_matches` 返回的动态 S 仅传给确需绑定、核对或第二场数据的业务 generator，最终消费者直接使用其 `match_ids` / 正式赛程 ID，无法从尚未绑定的 P 推导。其他函数不透传此上下文。第 10 点第二个 P 的 `match_no` 作为该行的第二场业务数据，由该 generator 参数化唯一查询；它不是额外请求参数。事件、比分和状态由业务函数消费，不能重复传请求已有 ID。

| 测试点 | 行内真实请求及必要业务参数 / 动作 |
| --- | --- |
| 1～7 | 真实参数表达缺少 `sportId` / P、`sportId=3` 或 P=0；1/3/7 的 P 用 A 定位，6 用 C 定位，5 直接使用受控不存在值。7 的 `matchId` 在 yield 前用 fixture 的 S2 填入真实请求，与绑定的 S1 不同；不额外传目标基础行。 |
| 8～9 | 8 准备一条纳米事件；9 在同一生命周期分别请求不带及携带 S 的情况并比较 data。第二次请求不得在同一 client 上覆盖首响应供外层框架使用；优先使用隔离的已认证 client 实例，分别核对第二次 HTTP 200 和成功包装，并与首次响应比较。实例初始化、认证和异常清理须先验证；无法隔离则阻断该点，不把响应实际值反填预期。 |
| 10～18 | 10 单独使用两组 P/S 与不同事件标记。11～18 使用反映真实来源状态的参数，例如 `beitai` 是否关联、贝泰事件集合，以及纳米 live 数据取“无行 / SQL NULL / JSON [] / 非空数组”的明确表达；无行和 SQL NULL 必须分别实现，不能将 `None` 同时解释为二者。若一种函数因此变成场景码分发，实施前按来源准备职责拆成稳定业务函数并更新映射。 |
| 19～22 | 贝泰事件数据直接表达九类清单、允许与不允许类型的混合、`order_id` 序列 `[3,1,2]`、两个同号不同 ID；函数根据实际事件列表准备和验证，不以序号路由。 |
| 23～30 | 用事件类型和字段 overrides 表达每行不同字段；24 的两个球员、25/26 的补时、27 的属性、28 的三个时间、29 的显式 null、30 的 `team=null` 均写明真实输入，按该行字段逐项断言。此数据不放只接受接口参数的 `-参数` Sheet。 |
| 31～35 | 传来源 incidents 的实际 JSON 数组：顺序 `[60,10,30]`、类型 `[11,12,26,99]`、完整字段、含 null 与缺失字段、缺失 `position`，以实际字段差异构造和比较。 |
| 36～41 | 传实际来源事件、`if_change=0/1` 和用于测试的非对称比分；40/41 显式提供 A/B 的 `null/3`。由关系映射得到球队 ID，贝泰和纳米各走各自来源数据准备。 |
| 42～46 | 以确认队序（未确认、A/B、B/A）、当前账号审核队序（A/B、B/A）、竞彩队序（A/B、B/A）作为互相独立的语义状态构造，读取赛程和审核核验；具体组合严格按测试方案逐行填写，不用单一场景码代表多个字段。 |
| 47 | 反序且含贝泰事件，在请求前后读取同一 P、S 和事件主键的原值，按字段逐一比较；当前用例创建的关系和事件仍按 3.2 清理。 |

示意参数用于描述输入而非提供新的分派协议：函数签名、表达式能否被现有 `eval` 和 `api_test_data` 读取、SQL NULL 与缺字段如何准确编码，须先用项目读取链验证。无须跨行复制大段 JSON 时可在业务族内使用稳定明确的默认数据，差异保留在实际输入；表达过长或多分支时调整业务族，不引入二次路由。

### 4.2 处理函数实参重构（已审核并实施）

**重构前问题与数据基线**：47 条用例中，8～47 均在 `处理数据` 放入字面场景值；函数 docstring 未逐项解释额外场景值。初始化 Workbook 仅有 `sporttery_football_team` 和 `sporttery_football_match`，包含三场未关联标准比赛的竞彩基础数据；`sporttery_live_matches` 由 `create_bd_batch_matchup` 创建两场标准比赛及赛程。进程事件、来源状态和审核记录均为 generator 本次增量，不存在可直接查询得到各场景差异的已装库事件。相同请求不能自动推导出不同的事件类型、顺序、NULL 或审核组合。

**本次边界**：不改变测试点 1～47 的业务判据、已有两份 Workbook 的数据行所有权、事件和审核的创建/清理责任，或 fixture 的生命周期；不修改或调用 `init_db`，继续使用现有 `create_bd_batch_matchup`、共用 `sporttery_match_monitoring/conftest.py` 和原 `data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))` 入口。不引入新 Sheet、控制列、场景码、按标题/编号分派、全局场景映射或逐用例包装函数。复用业务 generator 和确有共同职责的 helper；不把所有场景数据机械迁到 `data/init`，也不把 Excel 中的长参数换个位置原样复制到私有配置表。

| 实参 / 数据 | 来源、实际消费者与处置 |
| --- | --- |
| `case_dict` | 项目 `api_test_data()` 读取用例和真实请求参数；全部入口保留，generator 在首次请求前完成自然键解析。 |
| `sporttery_live_matches` | 两场 S 及正式赛程的创建结果；P 在单用例绑定前为未关联状态，不能从 P 反查获得本次 fixture 的 S。1、3、7 和 8～47 的业务处理函数或其共用准备逻辑实际消费 `match_ids`，故保留运行上下文；2、4～6 不传。它不是由 Excel 复制的实体 ID。 |
| `data_bff` | 仅第 9 点使用首次请求的已认证客户端发第二次请求并比较 `data`；其余场景不传。调用仍走既有项目 client 流程，不把它当场景数据。 |
| 第 10 点第二场比赛 `LIVE002B` | 它是定位值而不是业务测试变量，不再作为处理函数额外实参。建议在 `sportteryMatchId|json` 原单元格中放目标与对照的自然键，例如 `{"match_no":"LIVE002A","comparison":{"match_no":"LIVE002B"}}`；处理函数分别以参数化 SQL 唯一定位两场，并在请求前将该单元格整体替换为目标 P 的整数 ID。仅第 10 点使用复合定位结构，`comparison` 不得发送给接口；S1/S2 仍取同次 fixture 返回值。该变化涉及用例定位结构，须先审核并实际验证读取及最终请求。 |
| 公共纳米事件、贝泰事件及默认比分 | 8、9、11～18 中重复的纳米 `{time:23,type:11,position:1}`、常规贝泰 `score_change/order_id=1`，以及 36～39、42～47 的 `2:1` 为构造基准，不是各行需反复维护的 ID 或差异。按业务处理族提供新建的默认数据；仅当某行测试无来源 ID、无 live 行、SQL NULL、空数组、无贝泰事件或 `null/3` 时显式表达该差异。默认值不得将无行、SQL NULL 和 `[]` 混为一种状态。 |
| 贝泰事件 / 纳米 incidents 的场景值 | 19～35 中事件类型、顺序、字段、时间、显式 NULL 与字段缺失本身就是待验证变量，当前请求、fixture 和自然键查询均不能推导。继续由相应业务族接收必要场景数据；去除可由该族默认值确定的重复字段，但不得删除关键反例或改为从接口实际响应推导预期。事件 ID、比赛 ID 只来自创建结果或查库。每个保留的额外场景实参须在对应 generator 的 docstring 写明来源、用途和无法推导的原因。 |
| 竞彩方向、来源及审核状态 | 36～41 的同序/反序、来源和单边 NULL，42～46 的竞彩、当前用户审核和确认方向是彼此独立的测试变量；同一 P/S 的请求无法唯一推出这些状态。按贝泰/纳米稳定业务族直接选择处理函数，去掉仅重复函数业务含义的来源实参；保留必要的方向/NULL 差异和审核、确认状态参数并逐项说明。42～45 核对两来源，46 至少保留原有贝泰判据，不因简化悄悄改变断言范围。47 的反序及 `2:1` 属于只读业务入口的固定前置，不必逐行传递。 |

拟采用的直接入口和表达方式如下；参数默认值只在 generator 内生成新的业务数据，不使用可变默认对象：

- 8：`assert_live_optional_match_id(case_dict, sporttery_live_matches)`；9：`assert_live_match_id_consistency(case_dict, sporttery_live_matches, data_bff)`。两者分别表示缺省 ID 和两次请求比较，通过公共来源准备复用，不用 `data_bff` 有无隐式选择来源状态。
- 10：`assert_live_match_isolation(case_dict, sporttery_live_matches)`，两个比赛自然键均由该行 `sportteryMatchId` 定位结构提供。
- 11～18 继续由 `assert_live_sources` 及其直接业务入口表达来源状态；“无来源 ID”“无 live 行”“SQL NULL”“JSON []”“贝泰无事件”仍是不同测试状态，不合并为一个布尔开关。Excel 只选择 `assert_only_nami_source`、`assert_nami_live_missing` 等有业务含义的入口，不传场景字面量。
- 19～30 由 `assert_beitai_event_types`、`assert_beitai_event_order`、`assert_beitai_same_order`、`assert_beitai_event_fields` 和 `assert_beitai_team_null` 直接选择业务场景；31～35 由 `assert_nami_source_order`、`assert_nami_event_types`、`assert_nami_event_fields` 处理。事件样本仍是场景本身的测试变量，事件 ID 和比赛 ID 只由创建结果或查库取得。
- 36～41 由六个来源专属方向入口直接调用 `_live_direction_data`，入口内固定本场测试点所需的来源、方向和比分；删除只转发这些参数的 `_assert_live_direction`。`_live_direction_data` 是唯一的方向临时数据生命周期 helper，负责读取前置、创建关系/来源、yield 请求、删除本次新增事件/关系并恢复竞彩、标准比赛和正式赛程。
- 42～46 由五个审核/确认业务入口直接调用 `_live_direction_data` 和 `_prepare_live_review`；删除只转发方向参数的 `assert_live_review_direction`。审核/确认状态仍在测试脚本内按测试点表达，不写入 Excel 处理数据实参。47 使用 `assert_live_read_only(case_dict, sporttery_live_matches)`。

#### 当前结构与不变判据

1. **1～7**：保留既有请求错误处理和必要的标准比赛 fixture 上下文；不改变真实请求参数、错误断言和恢复方式。
2. **8～9**：分别使用上述缺省 ID、重复请求比较两个业务入口，共用来源准备，不重复传固定纳米事件；8 保持无贝泰来源，9 保持原有双来源数据以及同一生命周期的第二次请求，不以客户端参数隐式充当场景开关。
3. **10**：采用上表的双自然键单元格，不再传第二场比赛名称；保持两场来源事件各自可区分、独立核验和精确清理。不得将复合定位结构直接发到接口。
4. **11～18**：保留一个来源状态业务族及公共默认事件；仅对各行无法推导的来源关联、live 无行/SQL NULL/空数组及贝泰无事件差异传值。逐行核对 12 的贝泰 ID 为 NULL 与 18 的贝泰 ID 存在但无事件不是同一状态；对由 `nami_linked=False` 已确定的空纳米预期不再重复传空事件数组。
5. **19～30**：保留九类事件、过滤、排序、同 order 及字段差异。目标来源创建被测贝泰事件；纳米来源只准备空数组，避免无关纳米事件影响贝泰场景。
6. **31～35**：保留纳米来源顺序、类型、字段、显式 NULL/缺失及缺失 `position`；贝泰来源 ID 保持有效但不创建事件。
7. **36～41**：按 Excel 处理函数区分贝泰和纳米方向场景，非目标来源仅返回空集合。默认比分 `2:1`，40、41 使用 `(None, 3)`；保留同序、反序以及 A/B/中立事件判据。
8. **42～46**：以共用审核/确认业务入口准备不同方向状态，默认 `2:1`；仅传无法从请求或已创建对象推导的竞彩、审核、确认状态及确需改变的来源检查范围。检查前回读正式赛程和当前用户审核；按用户要求使用测试封装默认账号，44、45 的确认状态按第 3.2 节定向准备。
9. **47**：固定反序和 `2:1` 由只读入口自身准备，不再从 Excel 传递；继续同时检查请求前后快照，以及纳米和贝泰响应方向/比分。

**实施及验证门禁**：用户已审核本节，并要求实施。用 `xlsxwriter` 更新用例 Workbook，保留既有 Sheet、单元格类型和布局；逐项复核函数签名、表达式、场景变量说明及创建/清理链，并分别验证语法、Microsoft Excel 打开、项目读取链、47 条收集、dev 串行全量测试、代表用例两次及残留。历史 33 通过、14 失败仅作重构前基线；不因接口现状调整已确认预期。


### 4.3 2026-11-05 结构精简重构

- 本次重构只调整测试脚本内部组织，不改变测试点 1～47、Excel 请求参数、动态预期或清理归属。测试入口仍为 `data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))`。
- 删除 `_get_live_direction_context`、`_restore_live_direction` 和 `_assert_live_direction` 三层方向转发/恢复结构，将方向前置读取、临时关系与来源创建、请求生命周期和精确清理收敛到 `_live_direction_data`。该 helper 仍使用 `@contextmanager`，原因是它必须在 generator 异常、请求失败和正常返回后统一恢复多张表；它不再依赖并行的关系键/关系 ID 列表或独立 context 恢复函数。
- 审核/确认场景删除 `assert_live_review_direction` 转发函数，五个 Excel 业务入口直接表达各自的竞彩方向与审核/确认状态，并复用 `_prepare_live_review` 完成审核/确认数据准备。`_prepare_live_review` 保留，因为它是独立的审核/确认状态动作，不是单行转发包装。
- `assert_live_match_isolation` 保留为测试点 10 的独立入口：它需要同时准备目标和对照两场比赛、分别创建来源事件并验证目标响应不混入对照事件，不能并入普通单场来源准备。
- 重构后的脚本为 45 个函数、7 个私有函数、2 个生命周期 context manager；Excel 47 条处理表达式仍全部可绑定。减少的是无业务语义的中间层，不是把不同来源状态或审核组合强行合并。
## 五、文件与工程接入

测试仓库根目录：`D:/pythonProject/sdd-league-platform/tests/test-league-platform`。实施前复查目标文件是否已存在及 Git 状态，以下为计划路径：

| 路径 | 计划与职责 |
| --- | --- |
| `data/init/竞彩比赛进程信息基础数据.xlsx` | 新建共享基础 Workbook：`sporttery_football_team`、`sporttery_football_match` 两个 Sheet，固定 ID 及依赖见 3.1；与接口用例工作簿分工独立。 |
| `data/data-bff/接口测试用例_竞彩比赛进程信息.xlsx` | 新建一个 operation 的用例工作簿。Sheet 为 `接口路径`、`竞彩比赛进程信息`、`竞彩比赛进程信息-参数`；47 条独立用例，`处理数据` 直接指向业务 generator。参数列和自然键转换见 4.1；不新增预期 Sheet、场景 Key、比赛序号或硬编码账号，空预期的显式断言分工见 2.1。 |
| `testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_live.py` | 新建单接口 pytest 脚本；`api_test_data` 参数化，调用 `data_bff.test`；定义上表稳定业务族 generator，并在本文件构造响应断言和按 ID 还原。明确不同场景中必要且无法从请求推导的数据：由业务 generator 的语义参数或清晰的用例数据表达，不新增隐式标题路由或控制列。 |
| `testsuites/data-bff/sporttery_match_monitoring/conftest.py` | 已存在列表及事件查询 fixture；保留现有内容，计划在同一文件增加两个显式模块 fixture：`sporttery_live_base_data` 和 `sporttery_live_matches`。赛程 fixture 依赖基线 fixture 以保证结束顺序；均不承担单例事件、审核或球队映射。实施前复查用户改动。 |
| `common/monitoring_data.py`、`common/draw.py` | 现有 helper 优先调用，原则上不修改；竞彩基础行由 Workbook fixture 创建，动态关系由用例持有。仅在确有稳定业务动作且审核确认必要时新增 common 方法。 |
| `apis/_data_bff.py`、`common/api.py` | 不预先修改。错误 HTTP 状态适配若确需改公共框架，先单独确认影响与方案；现有 `apis/_data_bff.py` 有用户改动，必须保留。 |
| 已有旧接口工作簿、测试和其他未提交文件 | 不修改、不迁移、不重写。 |

两个工作簿均用 `xlsxwriter` 新建，依据项目 `Excel`/`api_test_data` 的实际 `-参数` sheet 合并规则检查整数/缺参/null 区别。实现预算为一个 pytest 入口、两个显式 fixture、按稳定业务族划分的直接 generator、初始化 Workbook 两个 Sheet；不新建类、通用清理框架或场景控制列。方向场景只保留一个有完整业务职责的生命周期 helper，审核/确认保留一个独立状态动作 helper，不以私有转发函数扩展层级。对只允许真实接口参数的参数 Sheet，不放事件样本等非接口配置；若大量语义参数导致不可维护，重新审视业务分组和基础闭包。

对于 tie 顺序、局部字段、错误码和只读性，不能依赖默认 `json_tools.diff` 对整个响应作严格等序比较；在业务 generator 的响应后置阶段针对响应作可判定的显式断言，避免将未约定字段或错误 HTTP 状态误写进完整预期。重点检查框架请求异常时 `generator.send(...)` 与 `finally` 的行为，防止断言掩盖请求异常或遗漏清理。

## 六、实施门禁与验收

1. **实施前**：确认测试方案 1～47 的明确审核记录及本方案审核；确认目标测试库、写入权限、账号、采集隔离、固定 ID 查重、球队身份及清理授权。用户明确要求直接使用现有 builder，不修改它或将其创建异常处理作为本轮前置；正常返回后由配套函数清理。其他组按需验证 S 唯一北单行、当前账号审核唯一性及 SQL NULL/空数组，不使用生产或共享未知数据凑数。
2. **静态与工作簿**：检查 SQL 仅 SELECT、参数绑定及字段和 DDL 对应；新 Python 用 `py_compile`；xlsx 由 `xlsxwriter` 写入，依次用 Microsoft Excel 实际打开、`pylightxl`/项目 Excel 读取、`api_test_data` 读取，核对 47 行、路径、列类型、缺参和 generator；不能把读取通过称为接口通过。
3. **收集**：运行目标脚本 `pytest --collect-only`，确认 47 行可收集且每行独立可选；收集可能触发工程导入或自动 fixture 相关环境行为，先确认环境，结果只代表收集。
4. **执行**：确认真实测试环境后，串行运行代表性请求、两个方向、NULL/空数组、同 order、审核/确认和异常清理，再完整串行运行目标模块；逐条对照 SQL 和已审核测试点。至少对有增删改、唯一性和清理的代表性用例连续运行两遍；检查各自 ID 残留及恢复值。
5. **归因与状态**：分别记录静态、Excel、收集、实际 API/DB、清理五层结果；失败归类测试代码、前置数据、环境或接口实现，并附可复核但脱敏的请求/响应与数据。发现期望冲突回到分析/测试方案，不以测试通过为目的修改预期。完成结构规范审核和最终文件复读后再向用户报告。

**仍有限制**：错误响应不限制 HTTP 状态的框架适配未实施；来源事件 helper 需要串行并避免并发采集。实际执行结果与接口差异见第七节。

## 七、实施进度与新发现

### 2026-11-04：脚本结构重构与来源场景隔离（历史记录）

- 保留 47 条用例及其预期，只将 Excel 第 36～41 行 `处理数据` 改为六个来源专属方向入口；19～30 的贝泰事件场景使用纳米空数组，31～35 的纳米场景保留贝泰 ID 但不创建事件。`api-test-plan.md` 共用条件同步明确单来源与双来源闭包。
- 测试入口继续使用 `data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))`。删除首次请求后的业务码重复断言；仅保留时间语义、同 order 顺序归一化、第二次响应 data 比较和只读快照等框架无法表达的检查。方向/审核处理拆成场景读取、数据恢复和审核准备职责，均不增加 Excel 实参。
- Python 语法通过，pytest 收集 47 条，ExcelReader 与 `api_test_data()` 读取 47 条且 34 种处理表达式全部可绑定。Microsoft Excel 只读打开 3 个 Sheet；用例 Workbook 使用 `xlsxwriter` 仅更新 B37:B42，其他单元格值/类型及工作表结构保持不变。
- dev 完整串行结果为 **33 passed、14 failed**，失败仍是已确认预期与接口返回差异：8、12～15、30、37、39～44、47；没有测试代码或清理异常。方向代表用例 36 连续串行两次通过；固定竞彩球队、比赛号及方向关系残留查询均为 0。未因当前接口结果修改预期。

### 2026-11-05：方向处理层精简重构与回归（最新）

- 删除 `_get_live_direction_context`、`_restore_live_direction`、`_assert_live_direction` 和 `assert_live_review_direction`。36～41 的六个来源方向入口、42～46 的五个审核/确认入口直接表达各自业务组合，并复用唯一的 `_live_direction_data` 生命周期 helper；审核/确认状态动作仍由 `_prepare_live_review` 承担。测试点 10 的 `assert_live_match_isolation` 保留，因为它同时准备目标/对照两场比赛，职责不能并入单场来源流程。
- `_live_direction_data` 仍保留 `@contextmanager`，但只负责一个完整业务动作：读取并核对方向前置、创建本用例关系和来源事件、在 `yield` 处交给 `client.test()`、最后按已登记主键删除新增数据并恢复竞彩比赛、标准比赛和正式赛程。删除了独立 context 字典、并行关系键/关系 ID 恢复列表和纯转发 helper；没有改变清理对象或测试点预期。
- 语法检查通过，47 条测试收集通过，47 条 Excel 处理表达式签名核对通过。dev 完整串行回归结果仍为 **33 passed、14 failed**，失败点仍为 8、12～15、30、37、39～44、47；没有新增因重构产生的失败类型。方向组定向复测为 4 passed、8 failed，失败均为此前已确认的空集合、team NULL 或反序/审核方向与接口返回不一致。全量运行后的固定球队、竞彩比赛和竞彩球队关系残留计数均为 0。
- `sporttery_live_matches` fixture 进一步精简：保留创建结果中两场标准比赛 ID 的基本唯一性检查，以及删除前竞彩比赛外键引用安全检查；奖期、批次、正式/草稿赛程、`s_match`、来源比赛和事件域的删除由 `delete_bd_game_draw_data(..., delete_matches=True)` 统一执行。fixture 只根据该函数返回的 `skipped_match_ids`、`deleted_match_ids`、`deleted.s_match` 和 `deleted.bd_game_draw` 核对本次比赛未被跳过且已完整回收，不再重复逐表查询同一删除结果。

### 2026-11-04：动态预期重构与回归（历史记录）

- 根据用户要求直接重构：成功用例 8～47 在 Workbook 使用成功响应骨架，由 `assert_live_response` 在请求前读取当前比赛的来源记录，按已确认的空集合、字段和方向规则组装预期 `data`，再由现有 `data_bff.test` 比较首次完整响应。未从接口响应复制预期。1～7 仍仅对已约定的错误业务码作局部断言；第 9 点的第二次请求及第 47 点的前后数据快照保留专门检查。
- Workbook 的 `处理数据` 只传 `case_dict`、需要时传比赛 fixture 或 `data_bff`，事件、比分和审核状态由对应业务函数准备。来源、贝泰事件与字段、纳米事件、比赛隔离、方向、审核确认及只读场景分别使用业务入口，公共准备和预期流程复用。19～20 共用包含九种允许事件及过滤反例的数据；23～29 共用多字段及 NULL 数据；33～35 共用完整及缺失字段数据。21、22 和 31、32 保留各自的顺序或类型数据。
- 对相同 `orderId`，先检查实际结果按 `orderId` 升序，再按事件 ID 对齐同组数据；不约定同组相对顺序。`team=null` 时不限定未约定的 `position`。时间字段在实际值与数据库时间语义相等后规范化比较；带时区值因口径未确认而报错，不默默丢弃偏移。
- 重构后在 dev 完整串行运行 47 点，结果 **33 passed、14 failed**。失败点为 8、12～15、30、37、39～44、47；通过点为 1～7、9～11、16～29、31～36、38、45、46。8、12～15 的空集合实际为 `null` 而非 `[]`；30 的 `team=NULL` 返回 `code=31`；方向和审核组合中的 37、39～44、47 返回的事件方向或比分与已确认竞彩方向不一致。第 47 点的数据库快照检查通过，但响应比较失败，不记为通过。
- `py_compile` 通过；`pytest --collect-only` 收集 47 条；项目读取器读回 47 行、40 条非空成功预期，31 种处理表达式均能绑定函数签名。Microsoft Excel 已只读打开工作簿并确认 3 个 Sheet。使用 `--confcutdir=testsuites/data-bff`，未调用根级 `init_db`。代表性写库场景 28 和 36 连续串行执行两轮，每轮 **2 passed**。
- 全部运行后只读回查本接口固定竞彩球队、比赛/比赛号和竞彩球队关系，计数均为 0；标准比赛及奖期、批次和赛程的本次创建 ID 由 fixture 退出校验检查。此回查不等于核查了所有审计表或并发写入。未修改公共 client、`create_bd_batch_matchup` 或 `init_db`。

### 2026-11-04：请求校验组复核及重构阻塞（历史记录）

- 当前连接的数据库为 `dev_newgoal`，BFF 使用 dev 配置。语法检查通过，使用 `--confcutdir=testsuites/data-bff` 收集到现有 47 条，不调用根级 `init_db`。
- 使用现有实现串行执行测试点 1～7，结果 **7 passed**；测试点 7 再单独执行一次，结果 **1 passed**。这是原有错误请求测试的复核，并非动态预期改造后的验证；错误 HTTP 仍受框架默认 200 限制。
- 两次运行均正常完成 fixture 清理；结束后只读回查本接口固定竞彩球队、比赛/比赛号及竞彩球队关系，计数均为 0。标准比赛、来源比赛、奖期、批次和赛程的本次创建 ID 由 fixture 的退出校验检查；未核查所有审计表或并发写入。
- 8～47 的动态预期改造未实施；2.2 的逐组映射仍需完成并按当前 Skill 对实质变更审核。没有执行这些测试点，也未把历史结果作为本轮结果。

### 2026-11-04：默认账号确认状态回归

- 根据用户要求，审核造数直接使用 `audit_match_result` 默认账号，并核验其与 `DataBff.login` 默认账号一致；不再读取 `LIVE_SECOND_AUDITOR`。赛果确认 helper 需要两位不同审核人，故 44、45 按已审核方案的定向准备方式，在本次创建的比赛和正式赛程上写入确认状态及审核记录对应比分，再调整并读回当前用户审核方向。此准备不执行、也不验证双人审核与确认工作流。
- 44、45 在 dev 连续串行执行两次，每次 45 通过，44 到达响应断言后失败：纳米事件返回 position 1、比分 1:2，预期 position 2、比分 1:2；首次失败后未执行的其他事件或来源断言不记为通过。
- 随后完整串行运行 47 点：**33 passed、14 failed**。通过为 1～7、9～11、16～29、31～36、38、45、46；失败为 8、12～15、30、37、39～44、47。语法检查通过、收集 47 条；不调用或修改 `init_db`。
- 两次定向运行及全量运行后，固定竞彩球队、比赛主键、比赛号和本测试球队关系回查为 0；fixture 按创建 ID 验证标准比赛、来源比赛、奖期、批次和赛程清理。未核查审计表及外部并发写入。

### 历史记录：已审核的实参重构及验证

- 处理数据按业务族选择入口；移除可从请求定位值、fixture 上下文或业务基准推导的重复实参。第 10 点将目标和对照自然键放在 `sportteryMatchId` 定位结构中，首次请求前分别查库并替换为目标整数 ID；第 33 点的 `time/type` 使用处理函数已有的基准值，不在 Excel 重复指定。方向、NULL、事件字段及审核状态等不可推导的场景差异继续保留，并在业务入口 docstring 说明。第 47 点同时检查原始快照及两来源响应。
- 数据仍由专用 `data/init` Workbook 和共享 `sporttery_match_monitoring/conftest.py` 准备，标准比赛继续复用 `create_bd_batch_matchup`；入口继续使用 `data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))`。本轮执行采用 `--confcutdir=testsuites/data-bff`，不调用、不修改 `init_db`。
- 实际静态检查：Python 语法通过；用 `xlsxwriter` 更新工作簿后，Microsoft Excel 只读打开，保留三个 Sheet；项目 `api_test_data()` 读回 47 条，参数字段为 `sportId`、`sportteryMatchId`、`matchId`，47 条表达式均可绑定实际函数；pytest 收集 47 条。静态结果不代替接口验证。
- 在 `dev_newgoal` 和 dev BFF 串行执行完整模块，结果 **32 passed、15 failed**。`integration-passed`：1～7、9～11、16～29、31～36、38、46。响应与已确认预期不一致（`failed`）：8、12～15、30、37、39～43、47；44、45 因当前进程未配置独立的 `LIVE_SECOND_AUDITOR` 测试账号而在确认前置阶段阻塞，pytest 计入 failed，不能据此判断其接口响应。
- 差异证据：8、12～15 的对应来源集合返回 `null` 而不是确认的 `[]`；30 的贝泰 `team` 为 NULL 时返回业务 `code=31`；37、39～41 反序比分未交换，42、43 审核组合的方向或比分不符；47 数据库快照检查通过，但纳米反序比分不符，首次失败后的贝泰响应断言未执行。以上保留原有预期，不以当前实现反推正确口径。
- 代表点 9、10、16、19、24、31、36、40、46、47 串行连续执行两轮，每轮均为 8 passed、2 failed，失败为 40 和 47 的反序比分差异；之后第 33 点去重，单独串行两次均通过，并再次完整执行模块，结果仍为 32 passed、15 failed。两次代表组及最终全量结束后，按基础 Workbook 主键、比赛号和本测试竞彩球队关系回查均为 0；fixture 另按本次创建 ID 核查标准比赛、贝泰比赛、奖期、批次及正式/草稿赛程已清理。该检查不涵盖审计表及并发外部写入。
- 当时 44、45 的恢复条件为另配审核账号；用户随后明确使用测试封装默认账号，现已按上节完成定向状态准备和重跑，不再适用此条件。

### 历史记录：业务处理族重构与回归

- 按 Excel 直接选择可选 ID、来源状态、贝泰事件、贝泰字段、纳米字段、普通方向、审核/确认、只读等业务入口；来源数据准备、字段映射及方向计算由共享私有函数承担。两场比赛隔离函数保持独立。贝泰字段查询显式列出所需字段，不再使用 `SELECT *`。
- 第 47 点先检查数据库快照，再检查两来源响应事件的方向和比分，不能仅凭数据库不变判定整个用例通过。实际运行时快照检查通过，纳米事件的 `position=2`、比分 `2:1`，而反序预期为 `position=2`、比分 `1:2`；因此第 47 点现在失败，首次失败之后的贝泰响应断言未执行。
- 最新全量串行结果：33 passed、14 failed。失败点为 8、12～15、30、37、39～44、47；其余 33 点通过。相比下方历史结果，新增第 47 点失败来自补充响应断言，不应把历史的只读快照通过等同于完整用例通过。
- 代表点 9、16、19、23、31、36、45、47 连续两轮串行执行：每轮前 7 点通过，47 持续因响应比分不符失败。每轮 fixture 对本次赛程、比赛、奖期和批次执行按 ID 的清理核验；两轮后固定竞彩球队、比赛、比赛编号及球队关系回查均为 0。
- 脚本语法检查通过，Workbook 经 Microsoft Excel 只读打开及项目 `api_test_data` 读取：保留 3 个 Sheet、47 条按序用例和真实请求参数；所有处理表达式成功绑定，pytest 收集 47 条。
- 保留 `data_bff.test(case_dict, eval(case_dict['处理数据'] or 'None'))` 入口，未修改 `init_db`、公共 builder 或其他接口；37、39～44 的业务方向预期未因实际返回改变。

### 历史记录：完整实施和首次执行

- 脚本 `testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_live.py`、共享目录中的 `conftest.py`、`data/init/竞彩比赛进程信息基础数据.xlsx` 和 `data/data-bff/接口测试用例_竞彩比赛进程信息.xlsx` 已覆盖 1～47；使用原测试入口和 `create_bd_batch_matchup`，未修改或调用 `init_db`。仅进程专用 fixture 追加至共用 conftest，其他接口内容保留。
- 在 `dev_newgoal` 执行 `python -m pytest --confcutdir=testsuites/data-bff testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_live.py -q --tb=line -o log_cli=false -o addopts=''`；确认及审核场景需要通过环境变量 `LIVE_SECOND_AUDITOR` 提供独立的有效测试审核账号。最终全量结果为 34 passed、13 failed；调用与写库串行。
- `integration-passed`：1～7、9～11、16～29、31～36、38、45～47。`failed`：8、12～15、30、37、39～44。失败后的后续断言未执行，不能据此推断所有字段均已验证。
- 8、12～15：没有相应来源 ID 或纳米 live 行时，对应集合实际为 `null`，与确认的空集合 `[]` 不符。30：贝泰事件 `team` 为 SQL NULL 时接口返回 `code=31`，未返回预期成功事件。
- 37、39～41：反序场景 position 可到达预期方向，但事件比分未按竞彩方向交换，含 `null/3` 反序。42～44：审核/确认组合中，首个断言的纳米事件 position 或比分与竞彩方向不符。状态、球队映射及原始事件已在请求前回读；断言按已确认预期保留，不因实际结果改期望。
- 代表点 10、36、37、43、45、47 又各执行两轮：每轮 10、36、45、47 通过，37、43 保持失败。每轮 fixture 按本次生成 ID 检查正式/草稿赛程、标准及贝泰比赛、奖期和批次清理；结束后固定竞彩球队、比赛、比赛编号和本次球队关系回查均为 0。未声称其他审计记录或并发写入无残留。
- Python 语法检查通过；两个 Workbook 均经 Microsoft Excel 只读打开；项目 `api_test_data` 实际读回 47 条、顺序为 1～47，参数仅 `sportId`、`sportteryMatchId`、`matchId`，处理表达式语法检查通过；pytest 收集 47 条。1～7 实际 HTTP 为 200、code 为 2，但框架额外要求 HTTP 200，未验证其他合法 HTTP 错误状态。

### 历史阶段：测试点 1～7 已实施（后续已扩展至 1～47）

- 用户已明确：不使用 `init_db`，不修改该 fixture；直接使用 `create_bd_batch_matchup`，无需为创建失败另行修改公共函数或设计异常处理。以下历史阻塞及待审核调整不再作为本轮实施条件，仅保留以追溯当时的判断，不代表现行要求。
- 实际入口：`python -m pytest --confcutdir=testsuites/data-bff testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_live.py -q -o log_cli=false -o addopts=''`。fixture 解析确认加载服务级 `data_bff` 与模块级 `sporttery_live_base_data` / `sporttery_live_matches`，未加载根级 `init_db`；不带 `--confcutdir` 的普通运行仍会加载原有根 fixture。
- 已新增 `data/init/竞彩比赛进程信息基础数据.xlsx`、`data/data-bff/接口测试用例_竞彩比赛进程信息.xlsx` 和上述脚本，在共享 `sporttery_match_monitoring/conftest.py` 追加两个显式 fixture。未修改公共 client、`init_db` 或 `create_bd_batch_matchup`。初始化基线由独立工作簿创建并按主键清理，赛程正常创建后使用配套删除函数清理；1、3 使用已关联的 P1，6 使用未关联的 P3，7 以 P1 绑定 S1 并实际传 S2。脚本中的 generator 以数据库查询定位并恢复临时关联。
- 测试工作簿只建立 7 条，使用真实参数列；自然键在请求前查库转换，数值 0 按文本 JSON 存储。两份工作簿均由 `xlsxwriter` 创建，Microsoft Excel 只读打开、项目 `Excel`/`api_test_data` 读取均成功；脚本语法检查和七条 pytest 收集通过。
- 在授权的 `dev_newgoal` 环境串行执行：首条 `1 passed`；完整七条执行通过，最后一次为 `7 passed`；第 7 条单独连续执行两次，各为 `1 passed`。使用新建 P1/S1 另外发起一条有效对照请求，得到 HTTP 200、业务 `code=0`，验证本次使用的数据链路；该对照不计为第 8 点覆盖。fixture 对正常创建链的标准比赛、贝泰来源比赛、奖期、批次和正式/草稿赛程按返回 ID 回查均无残留；另查固定竞彩球队、比赛及 `match_no` 均为 0。此结论不包括并发采集或审计表回收的验证。
- 七条实际响应均满足业务 `code=2` 且通过现有框架默认的 HTTP 200 断言；因此实测本次成功，但自动化目前仍额外限制 HTTP 200，尚不能覆盖合法的非 200 错误响应，不能将该限制误当需求。未修改公共 HTTP 框架。受控模拟检查确认空响应会失败，登录异常期间推进 generator 不会被业务码断言遮蔽；这不代表已模拟验证 builder 创建异常。
- 当时本组函数为 `assert_live_request`、`assert_live_valid_match` 和 `assert_live_mismatched_match`；该时点 8～47 尚未实施，现已按上一节完成。

### 历史记录（已由 2026-11-04 用户指令替代）

2026-11-03：用户要求按现有方案实施测试点 1～7，允许执行 `dev` 写库测试并在执行过程中调试修改；沿用原 `init_db`，不新增或修改它。本次只读复查 `dev_newgoal`：按 `clear_table_snapshot()` 的现有匹配及排除规则，当前匹配的待删除快照表为 0；默认登录账号有且仅有一条有效记录，双因素绑定及 token 已具备，因此当前登录路径不会触发绑定初始化。以上均为检查时的状态，不保证运行时不会变化。未调用接口、pytest 或造数，未输出或修改账号凭据。

复查 `delete_bd_game_draw_data`：用于删除比赛的 ID 来源仅为目标奖期已有的正式及草稿赛程；如果 `create_matches` 提交后、赛程插入成功前出现异常，这些赛程尚未指向新比赛，按奖期清理无法找到已提交的 `s_match` 和复制来源行。用户已授权在 `dev` 调试，但尚不能由此证明中途失败数据可安全归属和回收；依照实施 Skill 的数据归属和清理门禁，本组仍暂不写库或创建 Workbook，待明确可执行的异常恢复方式。本次未新增测试脚本或 fixture。

2026-11-03：用户明确确认单接口测试方案测试点 1～47 均已审核，并决定沿用工程现有 `init_db` 行为，不增加、覆盖或修改该 fixture。进程接口专用数据 fixture 仍按第 5 节添加至共用的 `sporttery_match_monitoring/conftest.py`，不改变既有列表及事件 fixture。已检查公共 builder 在其他监控、草稿、提交等套件有调用，不能无兼容性验证地改变其默认行为。对 `dev_newgoal` 只读元数据检查显示，本组 builder 直接写入的 `bd_game_draw`、`bd_batch`、`s_match`、`beitai_football_match`、`bd_batch_matchup_draft`、`bd_batch_matchup` 均为 InnoDB；当前账号没有查到可见触发器，但这不证明其权限足以看到所有触发器，也不证明跨阶段事务或清理安全。

2026-11-03：用户审核通过本实施方案修订并要求按实施 Skill 开始。对本机直连配置进行只读检查：实际 `SELECT DATABASE()` 为 `dev_newgoal`；`sporttery_football_team`、`sporttery_football_match`、`s_match`、`beitai_football_match`、`bd_game_draw`、`bd_batch`、`bd_batch_matchup`、`bd_batch_matchup_draft` 均存在。只读元数据确认竞彩球队与比赛表的本组主要字段类型及主键与 3.1.1 所列一致，`match_no` 没有唯一索引；未查询业务记录、未确认 BFF 数据链或并发隔离，其他 helper 表的完整字段与约束仍未核验。

本次重读证实 `DB_CONN` 为自动提交，`create_bd_game_draw` 写入后返回奖期号；`create_matches` 在独立事务中提交比赛后返回，而 `create_bd_batch_matchup` 在正式赛程另一个事务提交成功后才把本批 ID 放入最终结果。其清理函数从正式/草稿赛程反查比赛，因此两阶段之间失败不能证明孤立比赛可回收。并发、网络中断导致提交结果不确定的情况也不能靠推测最大 ID 清理。安全调整仍需先明确影响范围和异常验证方案，再按第 7 节审核；本次未改测试工程、Workbook 或业务数据，未运行 pytest/API，1～7 保持 `blocked`。

2026-11-02：用户已确认自动化实施方案审核通过并要求实施。按实施 Skill 默认首先处理测试点 1～7；当前为 `blocked`，未创建测试脚本、fixture 或任何 Workbook，未运行 pytest、接口或数据库操作。8～47 仍为 `planned`。

1. 测试工程根 `conftest.py` 的 session autouse `init_db` 调用 `common/data.py:clear_table_snapshot()`；该函数会执行 `SHOW TABLES LIKE '%__snapshot'` 并对除两个排除项外的匹配表执行 `DROP TABLE`。用户已明确决定沿用工程现有行为，不增加或修改 `init_db`；实际运行仍须先确认目标为获授权的 `dev` 环境，不把这一行为称作本接口自身造数。
2. `common/draw.py:create_bd_batch_matchup` 先创建奖期和批次，接着调用 `create_matches` 单独提交标准比赛和复制来源比赛，最后才在另一事务中创建正式/草稿赛程并于函数末尾返回全部 ID。最后阶段失败时只回滚该阶段，调用方可能拿不到已提交的比赛 ID；配套删除函数按奖期内已有关联查找比赛，不能据此证明未关联比赛可安全回收。现有方案要求部分失败能够追踪并精确清理，此前置尚不满足；不得用范围删除或最大 ID 猜测归属。
3. 用户已明确允许在 `dev` 环境开发。本地无默认 kube 配置和环境变量覆盖；当前 `settings.py` 的用户本地修改使默认 DB 为 `dev_newgoal`，BFF 使用开发环境地址。两者是否连接同一套数据、是否存在并发采集及本次拥有的数据范围，仍待核实；保留用户配置，不发送凭据。上述地址不同本身不能证明它们不匹配。
4. 第 1～7 点的错误响应 HTTP 状态尚未核实，现有 `API.request` 默认断言 200；需在受控环境确认后再确定是否需要经审核的最小适配，不能将默认 200 当作契约。

恢复条件：核实 `dev` DB/BFF 数据链路及隔离范围；为 builder 部分失败制定可精确回收、不影响其他用例的方案并审核后，再继续第 1～7 点。根级 `init_db` 按用户决定沿用现状。固定 ID 查重、代表用例重跑和残留检查仍须在该受控环境中执行。

### 待审核的安全调整

1. 根级 `init_db` 按用户确认的工程现状执行，不新增同名 fixture，不修改根级实现。
2. 保留原有 `create_bd_batch_matchup` 业务造数路径，先为公共 builder 设计最小、向后兼容的异常回收增强：创建阶段把本次奖期、批次、标准比赛和复制来源比赛的确切 ID 保留到可在失败时使用的位置；失败时按已知 ID 和依赖逆序回收，已被其他业务引用或所有权不能证明时停止并报告，不以最大 ID、时间窗口或宽范围条件猜测。该改动可能影响其他调用方，需先审阅具体接口与事务边界，并对正常路径和各阶段注入失败分别做隔离验证；不能假设简单增加 `finally` 已解决 `create_matches` 提交后、返回前失败的窗口。
3. builder 调整仍为待审方向，不是已实现或已验证的修复；在明确改动范围并取得审核前，不修改公共 builder 或运行依赖该 builder 的写库测试。

#### 公共 builder 的具体待审边界

- 涉及 `common/draw.py` 的 `create_bd_game_draw`、`create_bd_batch`、`create_matches`、`create_bd_batch_matchup` 和其清理路径；若必须约束断线自动重连，还需评估 `common/data.py:DB._check_connection` 的最小兼容改动。默认调用签名和成功结果、已有调用方的正常行为必须保持兼容，不对其他套件默认启用新回收行为。
- 本接口启用的安全路径应在每个阶段提交前后向调用方可持有的上下文记录本次奖期、批次、标准比赛及来源比赛的确切主键或可唯一核验的业务键；先证明写前不存在和写入归属，异常后按依赖逆序清理已确认拥有的记录。正式/草稿赛程尚不存在时不能只调用按赛程反查比赛的 `delete_bd_game_draw_data`。各阶段的部分提交、提交结果未知、清理失败和外部引用必须有明确状态和证据；所有权无法确认时停止并报告，不按最大 ID、时间窗口或宽条件删除。
- 如果改成单事务，必须先解决 `DB._check_connection` 当前可能静默重连而令后续写入脱离原事务的问题，核对所有写入表及触发器的事务能力；提交应答丢失仍为结果未知，不得误判为已回滚。不能仅外包一层 `START TRANSACTION`，因为 `create_matches` 和正式赛程内部各自提交。
- 先用模拟连接做纯本地正常路径及每个阶段异常注入，包括提交前、提交后交付前、COMMIT 应答丢失和清理失败；验证原调用方默认路径、错误传播、无扩大删除。仅在 dev 数据链与独占范围确认后，才做真实受控写入及两次重跑/残留验证。具体 API/参数形态和归属证明未确定，须先审查后实施；本条不是已批准的代码补丁。


### 2026-12-01 对账：测试仓现状与本方案的差异

本节由 2026-12-01 对测试仓 `develop`（HEAD `cc35465`）只读核对得出，不新增执行结果；上方各节记录保持原样。

**测试仓已落地**（提交 `75c637e` 2026-11-07；用例表由 `1cd2037` 2026-11-16 重写）：

- 脚本 `testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_live.py`（152 行）：`assert_live_get` / `assert_live_repeat` / `assert_live_read_only` 3 个处理函数 + 1 行 `test_` 入口，`query` 类型，逻辑行 117。
- 用例表 `data/data-bff/接口测试用例_竞彩比赛进程信息.xlsx`：49 行，参数 Sheet 为 `sportId|int`、`sportteryMatchId`、`matchId|int`；`跳过` 列标记 `[API002-030] 贝泰事件球队空值`。
- 数据全部来自模块共享基线 `data/init/竞彩赛程监控基础数据.xlsx`（18 表）和 `package` 级 fixture `sporttery_monitoring_base_data`。本方案第三节规划的 `竞彩比赛进程信息基础数据.xlsx`、`sporttery_live_base_data` / `sporttery_live_matches` fixture、`create_bd_batch_matchup` 调用、`r_sporttery_team_data` 球队关系造数、审核/确认状态准备均**未采用**；脚本没有任何写库造数，纯查询。

**实现要点**：

- `sportteryMatchId` 既可直接传官方比赛 ID，也可传 `match_no`（如 `LIVE002_01`）；为字符串且非数字时按 `match_no` 查 `sporttery_football_match` 取 `match_id`、`s_match_id`、`if_change` 并替换为整数 ID。
- 纳米：`s_match.nami_match_id` 关联 `nami_football_match_live` 读原始 `incidents` JSON，按原数组顺序映射为 `time / type / second / position / playerName / homeScore / awayScore / inPlayerName / outPlayerName`；`if_change=1` 时 `position` 取 `3 - position`、主客比分互换。无来源行时 `liveIncidents=null`。
- 贝泰：`s_match.beitai_match_id` 关联 `beitai_football_match` 与 `beitai_football_event`，仅取九类允许事件，`ORDER BY order_id, event_id`；主客比分与 `position` 用 `CASE WHEN %s = 1 …` 按 `if_change` 对齐到竞彩队序。无来源 ID 时 `beitaiLiveIncidents=null`。
- 预期由脚本在请求前写入 `case_dict['预期']['data']`，框架全量 JSON 比对；错误用例只在 Excel 写 `code` 与完整 `message`。

**测试点与预期口径变化**：

| 项 | 本方案（11-04～11-05） | 现状 |
| --- | --- | --- |
| 测试点数 | 1～47 | 49 行：编号 `API002-001`～`API002-049`；新增 048 贝泰同场多换人、049 纳米同场多换人 |
| 空集合口径 | 无来源 ID / 无行 / SQL NULL / 无事件均预期 `[]`（模块 Q-003） | 纳米无来源行预期 `null`，有行但 incidents 为 SQL NULL 或 `[]` 时预期 `[]`；贝泰无来源 ID 预期 `null`，有来源 ID 但无匹配事件（测试点 18）仍预期 `[]`。仅预期 `null` 的分支与原口径不一致 |
| 30 贝泰事件球队空值 | 预期事件仍返回、`team=null` | 实测返回 `code=31`；用例表标记跳过 |
| 错误响应 | 只断 `code=2` | Excel 写 `code=2` 加完整 `message`（如「比赛进程查询参数错误」「竞彩比赛不存在」「竞彩比赛尚未关联标准比赛」），由框架比对 |

**执行证据**（已落盘记录，非本次新跑）：2026-11-13 本机 Allure 历史汇总为 48 passed / 1 skipped（`[API002-030] 贝泰事件球队空值`）。该汇总不证明 11-16 提交版本已通过，也不能用来归因早期失败点的变化或认定接口已按原口径修复。

**仍待处理**：

1. **口径冲突**：模块 Q-003 与接口分析第 5 节要求返回 `[]`；脚本在无纳米来源行、无贝泰来源 ID 时预期 `null`。这些分支不能计作 `[]` 覆盖；测试点 18 是有贝泰来源 ID 但无事件，仍按 `[]` 断言。
2. 30 仍为已知差异（`team=NULL` 时返回 `code=31`），现为跳过，未覆盖。
3. 第七节 4.3 写「45 个函数」及第三、四、五节的 fixture/Workbook 设计均已被取代，保留仅作过程记录。
