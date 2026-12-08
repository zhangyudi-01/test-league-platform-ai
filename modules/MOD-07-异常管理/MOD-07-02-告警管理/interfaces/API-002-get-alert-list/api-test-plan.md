# 告警列表查询接口测试方案

> 接口：`GET /data-backend/monitor`  
> 内部 operation：`GET /monitor`，`listEventTask`  
> API-ID：`API-002`  
> 方案状态：`ready`（待用户审阅确认）  
> 执行状态：尚未执行

## 一、测试类型

单接口查询与契约测试，覆盖人工告警准入隔离、告警列表多条件筛选（含当前登录账号核实状态隔离与变更管理复用参数）、双口径动态排序、1-based 分页、多表聚合字段与官媒外链装配、三级优先级 `updateTime`、比赛详情变动前后对比及主客反向比分调序、只读无副作用和参数绑定校验；网关级未登录拦截（`code=1002`）与菜单角色权限拦截（`toto_permission.urls` -> `code=1005`）统一收敛至鉴权/权限专项测试与前端功能测试，不作为本单接口业务测试点展开；不生成独立 SQL、Excel、测试代码或自动化实施方案。

## 二、依据与范围

- [API-002 接口分析](./interface-analysis.md)、[接口问题清单](./clarification-questions.md)：分析状态 `ready`、测试方案就绪为“是”，当前无接口专属待确认问题；已锁定全部 13 个查询参数、人工告警过滤、双口径动态排序、1-based 分页、`CommonResultPageable` 顶层 `data[]`/`meta` 结构、三级 `updateTime`、`eventMatchErrorList` 装配及跨层差异。
- [MOD-07-02-01-告警列表 需求包](../../MOD-07-02-01-告警列表/00-module-requirement-pack.md)、[RSU-001～RSU-009](../../preanalysis/02-sentence-test-point-map.md)（L98～L111）、[第 13 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L49～L63 通用校验、L1061～L1069 赛程草稿官媒外链、L3508～L3565 告警列表、L6277 系统权限）：确定 6 项查询条件、人工告警范围、双口径排序、分页、11 列展示字段、当前用户核实状态隔离及三级更新时间规则。
- [模块问题清单](../../preanalysis/03-clarification-questions.md)（`Q-001`、`Q-002`、`Q-003`、`Q-008`、`Q-009`、`Q-010`，均已 `answered`）及本轮用户确认：确认无“无比赛编号”历史场景（`Q-001`）、弹窗上下半区与已解除空值展示口径（`Q-002`）、核实状态/确认状态单选下拉默认“全部”与排序规则（`Q-003`）、已解除态（`confirm_result=2`）`updateTime` 同样优先取 `confirm_time`、保留变更管理复用参数契约，以及权限测试分工与环境入口（`Q-009`、`Q-010`）。
- [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`/paths/~1monitor/get`、`CommonResultPageableEventTaskDTO` 及关联 Schema）、[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`/paths/~1data-backend~1monitor/get`）与 [Vegas2.0 接口错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)：核对参数定义、分页响应结构与通用错误码。
- 复用模块级 [FC-001](../../preanalysis/context-cards/FC-001-告警列表查询与聚合链路.md)、[FC-002](../../preanalysis/context-cards/FC-002-比赛详情变动前后展示链路.md)、[DC-001](../../preanalysis/data-closures/DC-001-告警列表与详情聚合数据闭包.md) 与接口专属 [ADC-001](./data-closures/ADC-001-告警列表多表聚合与过滤排序数据路径.md)：明确 11 张只读物理表关系、过滤/排序路径、主客反向依据（`s_match.bd_matchup_home_team_id != home_team_id`）、`utf8mb4_bin` 排序规则及清理边界。
- 历史参考：[第 12 轮 PRD](../../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-12轮冲刺.md)（L3353～L3407）用于确认查询、排序与字段规则沿用，本轮无后端行为变更（模块无 `reference-analysis/` 目录）。
- 测试工程的 [测试代码知识图谱](../../../../../../test-league-platform/docs/测试工程/测试代码知识图谱.md)（第 4～6 节）、[测试脚本开发规范](../../../../../../test-league-platform/docs/测试工程/测试脚本开发规范.md)（第 6～10 节）、[代码编写规则](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)（第 2.1 节），以及 [common/api.py](../../../../../../test-league-platform/common/api.py)、[apis/_data_bff.py](../../../../../../test-league-platform/apis/_data_bff.py)、[alert_management/conftest.py](../../../../../../test-league-platform/testsuites/data-bff/alert_management/conftest.py) 与 [test_get_sporttery_match_monitor.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_get_sporttery_match_monitor.py) 仅用于核实可观察性与框架能力，不作为业务预期来源。

### 公共前提与判定

1. 除明确测试多用户隔离（切换两个不同已登录全权限账号 `A`/`B`）外，均使用已登录且具备 `GET /data-backend/monitor` 访问权限的默认测试账号，通过管理端 BFF 发起 `GET /data-backend/monitor` 请求。
2. 所有测试场景均使用本次测试独立准备且可唯一圈定范围（如专属测试时间窗或专属 `matchupUniqueNo` 前缀）的赛程与人工告警数据，不依赖测试环境存量历史数据；每条受测人工告警均关联有效 `bd_batch_matchup`（非空 `matchup_unique_no`）与合法 `s_match.status_id`。
3. 成功共同预期：HTTP `200`、`code=0`、`message="OK"`、`data` 为 `EventTaskDTO` 数组（无匹配时为 `[]`，非 `null`）、`meta` 为包含 `totalElements` 与 `totalPages` 的对象；所有 `LocalDateTime` 字段格式为 `"yyyy-MM-dd HH:mm:ss"`；响应列表项不包含 `@JsonIgnore` 的 `sMatchEntity` 字段。
4. 参数绑定错误共同预期：HTTP `200`、`code=2`、`data=null`（不预设 Spring `BindException` 具体英文/中文拼接文案，不强制要求返回 `meta` 键）。
5. 涉及数据库数据核对的测试点均需在自动化阶段通过独立查询核对返回条目、顺序、总数及嵌套字段（备注标注 `DC-001`/`ADC-001`），不得复制实现 SQL 作为唯一判据。

## 三、测试内容

### 预期目标

验证 `GET /data-backend/monitor` 严格隔离人工告警与系统事件、准确执行告警类型/异常类型（全 8 类）/当前用户核实状态/全局确认状态/告警时间闭区间/忽略大小写比赛编号模糊查及变更复用参数过滤、按确认状态正确切换双口径排序与 1-based 分页、完整组装赛程与官媒外链/多用户核实列表/三级优先级 `updateTime`/异常原因拆分/变更记录及 `[变动前, 变动后]` 比赛对比（含主客反向比分调序）、保持严格只读无副作用并正确拦截非法参数类型与时间格式。

| 序号 | 测试项 | 测试点 | 备注 |
| --- | --- | --- | --- |
| 1 | 人工告警准入隔离 | 【人工账号与系统账号隔离】同一测试赛程下准备 1 条人工账号告警（`task.create_account` 存在于 `toto_account`、`s_event.source_type="s_match.match_id"`、`event_type=1`）与 1 条系统账号告警（`task.create_account="data-computation"` 不在 `toto_account`）；按测试范围传 `eventTypeList=[1,2]` 调用 `GET /data-backend/monitor` → 仅返回人工账号告警，系统账号告警不出现，`meta.totalElements` 不计入系统告警。 | RSU-002、FC-001、DC-001、ADC-001 |
| 2 | 人工告警准入隔离 | 【非比赛来源事件排除】同一人工账号下准备 1 条 `s_event.source_type="s_match.match_id"` 告警与 1 条非比赛来源（如 `source_type="m_season.season_id"`）任务；按测试范围传 `eventTypeList=[1,2]` 查询 → 仅返回 `source_type="s_match.match_id"` 的告警，非比赛来源任务被排除。 | FC-001、DC-001、ADC-001 |
| 3 | 告警类型筛选 | 【告警列表“全部”传 `[1,2]` 隔离预警与无异常】同一测试范围内准备 `event_type=1`（比赛异常）、`2`（数据异常）、`3`（预警）、`0`（无异常）4 条人工任务；传 `eventTypeList=[1,2]` 查询 → 返回 `event_type=1` 与 `2` 两条告警，`event_type=3`（预警）与 `0`（无异常）均不返回，`meta.totalElements=2`。 | RSU-001、FC-001、ADC-001 |
| 4 | 告警类型筛选 | 【仅比赛异常】同上 4 类人工任务基线，传 `eventTypeList=[1]` 查询 → 仅返回 `eventEntity.eventType=1` 的告警，数据异常/预警/无异常均不返回。 | RSU-001、DC-001、ADC-001 |
| 5 | 告警类型筛选 | 【仅数据异常】同上 4 类人工任务基线，传 `eventTypeList=[2]` 查询 → 仅返回 `eventEntity.eventType=2` 的告警，比赛异常/预警/无异常均不返回。 | RSU-001、DC-001、ADC-001 |
| 6 | 告警类型筛选 | 【省略 `eventTypeList` 跨类型全量查询】同上 4 类人工任务基线，不传 `eventTypeList`（区别于告警列表前端默认传 `[1,2]`，测试接口级可选参数不过滤契约） → 返回测试范围内包含 `event_type=0/1/2/3` 在内的全部人工任务，`meta.totalElements=4`。 | OpenAPI、API-002、ADC-001；通用查询不限类型契约 |
| 7 | 告警类型筛选 | 【`eventTypeList` 重复元素去重】测试范围内存在 `event_type=1` 告警；传 `eventTypeList=[1,1]` 查询 → 目标告警仅返回 1 次且 `meta.totalElements` 不重复计数。 | OpenAPI、API-002、ADC-001 |
| 8 | 告警类型筛选 | 【`eventTypeList` 不存在枚举返回空】测试范围内存在合法告警；传 `eventTypeList=[99]` 查询 → 返回 `code=0`、`message="OK"`、`data=[]`、`meta={"totalPages": 0, "totalElements": 0}`。 | OpenAPI、API-002、ADC-001 |
| 9 | 异常类型筛选 | 【精确筛选时间类与推迟/延期异常】同一测试范围内准备 PRD 定义的全部 8 类异常告警（`比赛提前`、`比赛推迟`、`比赛延期`、`比赛中断`、`比赛腰斩`、`比赛取消`、`球队变更`、`赛果争议`）；分别单传 `taskType="比赛提前"`、`taskType="比赛推迟"`、`taskType="比赛延期"` 配合 `eventTypeList=[1,2]` 查询 → 每次均仅精确返回对应 `taskEntity.taskType` 的 1 条告警，其余 7 类不混入。 | RSU-001、DC-001、ADC-001；覆盖 8 类子集（前 3 类） |
| 10 | 异常类型筛选 | 【精确筛选状态类与球队/赛果异常】同上 8 类异常基线，分别单传 `taskType="比赛中断"`、`taskType="比赛腰斩"`、`taskType="比赛取消"`、`taskType="球队变更"`、`taskType="赛果争议"` 配合 `eventTypeList=[1,2]` 查询 → 每次均仅精确返回对应 `taskEntity.taskType` 的 1 条告警，其余 7 类不混入。 | RSU-001、DC-001、ADC-001；覆盖 8 类子集（后 5 类） |
| 11 | 异常类型筛选 | 【省略 `taskType`（全部）】同上 8 类异常基线，不传 `taskType` 配合 `eventTypeList=[1,2]` 查询 → 返回全部 8 条告警，`meta.totalElements=8`。 | RSU-001、DC-001、ADC-001 |
| 12 | 异常类型筛选 | 【不存在的 `taskType` 返回空】同上 8 类异常基线，传 `taskType="不存在的异常类型"` 查询 → 返回 `code=0`、`message="OK"`、`data=[]`、`meta={"totalPages": 0, "totalElements": 0}`。 | RSU-001、ADC-001 |
| 13 | 当前用户核实状态筛选与隔离 | 【双账号核实状态隔离（全部/已核实/未核实）】准备 2 条人工告警 `E1`（仅账号 A 存在 `event_match_check(check_type=1, check_status=1, check_channel="联赛官网")`）、`E2`（仅账号 B 存在 `event_match_check(check_type=1, check_status=1, check_channel="当地媒体")`）；分别使用账号 A、B 登录查询：① 不传 `checkStatus`（全部）→ 双方均返回 `E1`/`E2`，但账号 A 看到 `E1.checkStatus=1, checkChannel="联赛官网"`、`E2.checkStatus=0, checkChannel=null`，账号 B 相反；② 传 `checkStatus=1` → A 仅返回 `E1`，B 仅返回 `E2`；③ 传 `checkStatus=0` → A 仅返回 `E2`，B 仅返回 `E1`。 | RSU-001、RSU-004、Q-003、FC-001、ADC-001；多用户切换见第四节 |
| 14 | 确认状态筛选 | 【全局确认状态全分区与跨用户一致】测试范围内分别准备 `confirm_result=0`（未确认）、`1`（已确认）、`2`（已解除）3 条人工告警；① 分别传 `confirmResult=0`、`1`、`2` 查询 → 各自仅返回对应 `taskEntity.confirmResult` 的告警；② 不传 `confirmResult` → 返回全部 3 条；③ 切换不同登录账号查询 → 同一告警的 `taskEntity.confirmResult` 保持完全一致。 | RSU-001、RSU-004、Q-003、DC-001、ADC-001 |
| 15 | 确认状态筛选 | 【非目标 `confirmResult` 返回空】同上确认状态基线，传不在 `0/1/2` 枚举内的 `confirmResult=3` 查询 → 返回 `code=0`、`message="OK"`、`data=[]`、`meta={"totalPages": 0, "totalElements": 0}`。 | RSU-001、ADC-001 |
| 16 | 告警时间范围筛选 | 【双闭区间跨天整日与秒级边界（空格格式）】准备 4 条人工告警，`task.create_time` 分别位于 `D1-1s`（前一日 `23:59:59`）、`D1 00:00:00`、`D2 23:59:59`、`D2+1s`（次日 `00:00:00`）；传 `startTime="D1 00:00:00"` 与 `endTime="D2 23:59:59"`（空格格式 `yyyy-MM-dd HH:mm:ss`）查询 → 仅返回 `D1 00:00:00` 与 `D2 23:59:59` 两条闭区间边界记录，`D1-1s` 与 `D2+1s` 不返回。 | RSU-001、API-002、DC-001、ADC-001 |
| 17 | 告警时间范围筛选 | 【单侧时间边界、同秒相等与 ISO `T` 格式】同上时间基线：① 仅传 `startTime=D1T00:00:00`（省略 `endTime`，格式 `yyyy-MM-ddTHH:mm:ss`）→ 返回 `create_time >= D1 00:00:00` 的记录；② 仅传 `endTime=D1 00:00:00`（省略 `startTime`）→ 返回 `create_time <= D1 00:00:00` 的记录；③ 传 `startTime=D1 00:00:00` 且 `endTime=D1 00:00:00` → 仅精确返回该秒记录。 | RSU-001、API-002、ADC-001 |
| 18 | 告警时间范围筛选 | 【起始时间晚于截止时间返回空】同上时间基线，传 `startTime=D2 23:59:59` 且 `endTime=D1 00:00:00` 查询 → 返回 `code=0`、`message="OK"`、`data=[]`、`meta={"totalPages": 0, "totalElements": 0}`。 | RSU-001、API-002、ADC-001 |
| 19 | 比赛编号模糊查询 | 【忽略英文大小写模糊匹配与多编号命中】准备 1 场比赛关联 2 条 `bd_batch_matchup`（编号含混合大小写英文如 `"2611A001-BD"`、`"2611b002-bd"`）的告警，及另 1 条不同编号告警；分别传 `matchupUniqueNo="a001"`、`matchupUniqueNo="A001"`、`matchupUniqueNo="B002-BD"` 查询 → 均命中该告警且返回其完整升序 `matchupUniqueNoList=["2611A001-BD", "2611b002-bd"]`，不含另 1 条不相关告警。 | RSU-001、FC-001、DC-001、ADC-001 |
| 20 | 比赛编号模糊查询 | 【`matchupUniqueNo` 空串归一化不过滤】同上编号基线，传 `matchupUniqueNo=""`（空串）查询 → 视作不过滤比赛编号，返回测试范围内全部告警。 | RSU-001、API-002、ADC-001 |
| 21 | 比赛编号模糊查询 | 【`matchupUniqueNo` 无匹配关键字返回空】同上编号基线，传不存在的编号片段（如 `"NO-SUCH-9999"`）查询 → 返回 `code=0`、`message="OK"`、`data=[]`、`meta={"totalPages": 0, "totalElements": 0}`。 | RSU-001、ADC-001 |
| 22 | 多条件组合筛选 | 【六维查询条件同时生效】准备多条人工告警，仅 1 条同时满足 `eventTypeList=[1]`、`taskType="比赛提前"`、`checkStatus=1`（当前账号已核实）、`confirmResult=0`、`create_time` 在 `[startTime, endTime]` 内且 `matchupUniqueNo` 模糊命中；同时传入上述 6 项条件 → 仅精确返回该 1 条告警，`meta.totalElements=1`。 | RSU-001、FC-001、ADC-001 |
| 23 | 变更管理复用参数筛选 | 【`drawNo`、`changeType`、`taskStatus` 过滤】测试范围内准备挂接奖期 `bd_game_draw.draw_no="26110"` 与 `"26111"` 的已确认告警，分别配置 `task_status=0`/`2` 及关联 `task_operation_record(change_type="调整停售时间")` 与无变更记录；分别传 `drawNo="6110"`、`changeType="调整停售时间"`、`taskStatus=2` 查询 → 各自精准过滤命中对应任务，不匹配项被排除。 | OpenAPI、API-002、ADC-001；变更管理复用参数契约，非告警列表页面条件 |
| 24 | 动态排序（全部与未确认） | 【`confirmResult=null` 跨状态交叉排序与同时间次级排序】准备 4 条人工告警：`T1`（未确认，`create_time=10:00:00`、`match_time=18:00:00`）、`T2`（已确认，`create_time=10:00:00`、`confirm_time=12:00:00`、`match_time=16:00:00`）、`T3`（已解除，`create_time=09:00:00`、`confirm_time=13:00:00`、`match_time=15:00:00`）、`T4`（未确认，`create_time=11:00:00`、`match_time=20:00:00`）；不传 `confirmResult`（全部）查询 → 按 `create_time DESC, match_time ASC` 全局排序，返回顺序严格为 `[T4, T2, T1, T3]`（验证 `confirm_time` 较新的 `T3` 不排在 `create_time` 较新的 `T4`/`T2`/`T1` 之前，且同 `create_time` 的 `T2` 因 `match_time` 更早排在 `T1` 前）。 | RSU-002、Q-003、FC-001、ADC-001；交叉反序构造 |
| 25 | 动态排序（全部与未确认） | 【`confirmResult=0` 未确认按告警时间倒序、开赛时间正序】准备 3 条未确认告警：`U1`（`create_time=10:00:00`、`match_time=19:00:00`）、`U2`（`create_time=10:00:00`、`match_time=17:00:00`）、`U3`（`create_time=11:00:00`、`match_time=21:00:00`）；传 `confirmResult=0` 查询 → 返回顺序严格为 `[U3, U2, U1]`。 | RSU-002、FC-001、ADC-001 |
| 26 | 动态排序（已确认与已解除） | 【`confirmResult=1` 已确认按确认时间倒序、开赛时间正序】准备 3 条已确认告警：`C1`（`create_time=11:00:00`、`confirm_time=12:00:00`、`match_time=19:00:00`）、`C2`（`create_time=09:00:00`、`confirm_time=12:00:00`、`match_time=17:00:00`）、`C3`（`create_time=08:00:00`、`confirm_time=13:00:00`、`match_time=21:00:00`）；传 `confirmResult=1` 查询 → 返回顺序严格为 `[C3, C2, C1]`（验证按 `confirm_time DESC` 而非 `create_time DESC`，且同 `confirm_time` 按 `match_time ASC`）。 | RSU-002、FC-001、ADC-001；交叉反序构造 |
| 27 | 动态排序（已确认与已解除） | 【`confirmResult=2` 已解除按确认时间倒序、开赛时间正序】对称准备 3 条已解除告警：`R1`（`create_time=11:00:00`、`confirm_time=12:00:00`、`match_time=19:00:00`）、`R2`（`create_time=09:00:00`、`confirm_time=12:00:00`、`match_time=17:00:00`）、`R3`（`create_time=08:00:00`、`confirm_time=13:00:00`、`match_time=21:00:00`）；传 `confirmResult=2` 查询 → 返回顺序严格为 `[R3, R2, R1]`。 | RSU-002、FC-001、ADC-001；对偶分支对称覆盖 |
| 28 | 1-based 分页契约 | 【默认分页与多页切片无重漏】在独立时间窗内准备 5 条排序时间错开的人工告警：① 不传 `page`/`size` → 默认第 1 页、`size=10`，返回 5 条且 `meta={"totalPages": 1, "totalElements": 5}`；② 分别传 `page=1&size=2`、`page=2&size=2`、`page=3&size=2` → 分别返回 2、2、1 条，`meta={"totalPages": 3, "totalElements": 5}`，三页拼接与全局排序序列逐项一致、无重复无遗漏。 | RSU-002、OpenAPI、API-002、ADC-001 |
| 29 | 1-based 分页契约 | 【`page<=0` 与 `size<=0` 边界回退】同上 5 条告警基线：① 传 `page=0&size=2` 与 `page=-1&size=2` → 均按 1-based 规则回退至第 1 页（与 `page=1&size=2` 返回一致）；② 传 `page=1&size=0` 或 `size=-5` → 回退默认 `size=10`，返回全部 5 条且 `meta={"totalPages": 1, "totalElements": 5}`。 | API-002、ADC-001 |
| 30 | 1-based 分页契约 | 【越界页码返回空列表且保留真实总数】同上 5 条告警基线，传 `page=4&size=2`（超出 `totalPages=3`）查询 → 返回 `code=0`、`message="OK"`、`data=[]`、`meta={"totalPages": 3, "totalElements": 5}`。 | API-002、ADC-001 |
| 31 | 三级优先级 `updateTime` | 【已确认与已解除优先取 `confirm_time`（晚于确认的修改不覆盖）】准备 1 条已确认（`confirm_result=1`）和 1 条已解除（`confirm_result=2`）告警，均具备当前用户核实记录 `check_time=11:00:00`、`confirm_time=12:00:00`，且 `task.update_time=13:00:00`（晚于 `confirm_time`，模拟终态修改详情/备注后）；当前账号查询 → 两条记录的列表 `updateTime` 均等于 `"12:00:00"`（`task.confirm_time`），不取 `task.update_time` 或 `check_time`。 | RSU-005、API-001/002、FC-001、ADC-001；用户已确认已解除态口径 |
| 32 | 三级优先级 `updateTime` | 【未确认且当前用户已核实取本人 `check_time`】准备 1 条未确认告警（`confirm_result=0`、`confirm_time=null`、`task.update_time=13:00:00`），账号 A 存在核实记录 `check_time=11:00:00`，账号 B 存在更晚核实记录 `check_time=12:00:00`；账号 A 登录查询 → `updateTime` 等于 `"11:00:00"`（本人 `check_time`），不取 B 的核实时间或 `task.update_time`。 | RSU-005、FC-001、ADC-001；合成字段真值表组合 2 |
| 33 | 三级优先级 `updateTime` | 【未确认且当前用户未核实（他人已核实/无人核实）回退 `task.update_time`】准备 2 条未确认告警（`confirm_time=null`）：`N1` 仅账号 B 已核实（`B.check_time=11:00:00`、`task.update_time=10:00:00`），`N2` 无人核实（`task.update_time=10:05:00`）；账号 A 登录查询 → `N1.updateTime="10:00:00"`（不借用他人核实时间）、`N2.updateTime="10:05:00"`，均回退取 `task.update_time`。 | RSU-005、FC-001、ADC-001；合成字段真值表组合 3 & 4 |
| 34 | 赛程主干字段与主客序装配 | 【多编号升序、赛季北单简称/球队北单全称/开赛时间来源对照及隐藏字段隔离】准备 1 场关联 2 条 `bd_batch_matchup` 的测试赛程告警（含两个未按插入顺序排列的编号、2 个不同 `sale_end_time`、`game1260_sale_end_time` 与 `1200/1260/1270` 场次号），令 `m_season.bd_short_name` 不同于 `m_competition.short_name_zh`、`r_season_team.season_bd_team_name` 不同于 `m_team.name_zh`、`bd_batch_matchup.match_time` 不同于 `s_match.match_time` 且 `bd_batch_matchup` 主客序与 `s_match` 相反 → `matchupUniqueNoList` 自然序升序、`saleEndTimeList` 去重升序，`eventMatch.seasonBdShortName` 取 `m_season.bd_short_name`、`homeSeasonBdTeamName`/`awaySeasonBdTeamName` 取 `r_season_team.season_bd_team_name` 且严格按 `bd_batch_matchup` 主客序，`eventMatch.matchTime` 与排序开赛时间取 `bd_batch_matchup.match_time`（不取 `s_match.match_time`），`sportId`/停售与场次号/`statusDesc` 精确映射，且响应项不含 `@JsonIgnore sMatchEntity`。 | RSU-002、RSU-003、FC-001、DC-001、ADC-001 |
| 35 | 官媒外链装配 | 【官媒外链全配置、部分配置与全未配置真值表】准备 3 场测试赛程的告警：① `W1` 全配置：`m_season.official_web`、`media_web_name_1..3`/`media_web_1..3` 及主/客 `m_team.official_web` 均非空；② `W2` 部分配置：仅 `m_season.media_web_name_2`/`media_web_2` 与主队 `official_web` 非空，其余为 `null`；③ `W3` 全未配置：赛季官网、媒体 1～3 与主客队官网均为 `null` → `W1` 全部 9 项外链字段精确返回；`W2` 已配置侧返回原值、未配置侧为 `null` 不互串；`W3` 全部返回 `null`。 | RSU-003、PRD L1061～L1069、FC-001、DC-001、ADC-001 |
| 36 | 任务与事件基础字段装配 | 【`taskEntity`/`eventEntity` 字段映射与 `attributionTitle` 拆分真值表】准备 3 条告警：① `A1`（已确认，`attribution_title="天气-恶劣天气"`、`attribution_desc="强降雨"`、`task_remark="已备注"`）；② `A2`（已确认历史单一级，`attribution_title="天气"`）；③ `A3`（已解除，`attribution_title=null`、`attribution_desc=""`） → `A1` 的 `attributionTitleLevel1="天气"`、`attributionDescLevel2="恶劣天气"`；`A2` 与 `A3` 的 `attributionTitleLevel1=null`、`attributionDescLevel2=null`；`taskEntity` 与 `eventEntity`（含 `identityData`）其余字段与库值一致，且 `eventEntity.confirmResult=null`。 | RSU-002、RSU-006、Q-002、DC-001、ADC-001 |
| 37 | 核实与变更明细装配 | 【全员核实明细仅 `check_type=1` 倒序与变更记录倒序及空态】准备 2 条人工告警：① `D1` 存在 3 条 `event_match_check(check_type=1)` 记录（含 2 条同 `check_time` 不同 `check_id`）与 1 条 `check_type=2` 赛果审核记录，另存在 2 条 `task_operation_record`（含同 `create_time` 不同 `operation_record_id` 与合法 `change_info` JSON）；② `D2` 无核实记录、无变更记录 → `D1.eventMatchCheckEntityList` 仅含 3 条 `check_type=1` 记录且按 `check_time DESC, check_id DESC` 排序（不混入 `check_type=2`），`D1.taskOperationRecordEntityList` 按 `create_time DESC, operation_record_id DESC` 排序并反序列化对应 `changeInfo` 字段，`processDesc`/`processDateTime` 取最新 1 条；`D2.eventMatchCheckEntityList=[]`、`D2.taskOperationRecordEntityList=[]`、`processDesc=null`、`processDateTime=null`。 | RSU-006、FC-001、DC-001、ADC-001 |
| 38 | 比赛详情变动前后装配 | 【开赛时间变更型（比赛提前 / 推迟-改时间 / 延期-改时间）】分别准备 `task_type="比赛提前"`，以及 `identity_data.eventName="开赛时间变更"` 的 `比赛推迟`、`比赛延期` 共 3 条告警（`identity_data` 含有效 `afterChangeMatchTime`） → 每条的 `eventMatchErrorList` 固定返回 2 元素：`[0].title="变动前"`（赛程基础字段、`statusDesc="-"`、四比分均为 `null`）；`[1].title="变动后"`（仅 `matchTime` 覆盖为 `afterChangeMatchTime`，其余赛程字段、`statusDesc="-"` 与四比分 `null` 保持与变动前一致）。 | RSU-006、FC-002、DC-001、ADC-001 |
| 39 | 比赛详情变动前后装配 | 【比赛状态变更型（推迟/延期-改状态、中断、取消、赛果争议完场转其他）】分别准备 `eventName!="开赛时间变更"` 的 `比赛推迟`/`比赛延期`、`比赛中断`、`比赛取消`，以及 `eventName="比赛状态变更（完场->其他状态）"` 的 `赛果争议` 共 5 条告警（`identity_data` 含 `afterChangeStatus`） → 每条 `eventMatchErrorList` 返回 `[变动前, 变动后]`：`变动前` `statusDesc="-"`、`matchTime` 为赛程时间、四比分 `null`；`变动后` 仅 `statusDesc` 覆盖为 `afterChangeStatus`，`matchTime` 及四比分保持变动前值。 | RSU-006、FC-002、DC-001、ADC-001 |
| 40 | 比赛详情变动前后装配 | 【赛果争议比分变更型——主客同向（含零比分与半场缺失）】准备主客同向（`s_match.bd_matchup_home_team_id == s_match.home_team_id`）的 `赛果争议`（`eventName="比分变更"`）告警：覆盖 ① 四比分完整含 `0:0`（如变动前半场 `0:0`/全场 `1:0`，变动后半场 `0:0`/全场 `2:1`）；② 非足球半场为 `null`、全场有值 → `变动前`/`变动后` 各自保留 `0` 值与 `null`，主客比分顺序与 `identity_data` 一致不被交换。 | RSU-006、FC-002、DC-001、ADC-001；对称分支（正向）+ 零值/缺失边界 |
| 41 | 比赛详情变动前后装配 | 【赛果争议比分变更型——主客反向同步调序】准备主客反向（`s_match.bd_matchup_home_team_id != s_match.home_team_id` 且均非空）的 `赛果争议`（`eventName="比分变更"`）告警，`identity_data` 变动前半/全场主客比分 `1:0`/`2:1`、变动后 `1:2`/`3:2` → 返回 `eventMatchErrorList` 中 `变动前` 半/全场对调为 `0:1`/`1:2`、`变动后` 对调为 `2:1`/`2:3`，与 `eventMatch` 北单主客队顺序对齐。 | RSU-006、FC-002、DC-001、ADC-001；对称分支（反向） |
| 42 | 比赛详情变动前后装配 | 【变动字段缺失回退变动前值】准备 `task_type="比赛提前"` 但 `identity_data` 缺少 `afterChangeMatchTime` 键（以及 `比赛中断` 缺少 `afterChangeStatus` 键）的告警 → 每条仍返回 2 元素 `[变动前, 变动后]`，`变动后` 缺失侧分别回退等于 `变动前.matchTime` 与 `变动前.statusDesc`（`"-"`）。 | FC-002、API-002、ADC-001 |
| 43 | 比赛详情变动前后装配 | 【`identity_data` 为空、`task_type` 为空或非映射异常类型返回空列表】准备 `identity_data` 为 `null`、`task_type=null`（规则 2.3 无异常类型数据场景），以及 `task_type="数据异常"`（不在 8 类映射表内）的人工告警 → 均正常返回 `code=0`（不报 NPE/`code=31`），`taskEntity.taskType` 按库值透传（空时为 `null`），且 `eventMatchErrorList` 返回空数组 `[]`（不是 `null`）。 | RSU-002、FC-002、API-002、ADC-001 |
| 44 | 参数类型与格式校验 | 【整型参数非整数绑定错误】分别向 `eventTypeList`、`checkStatus`、`confirmResult`、`taskStatus` 传入非整数字符串（如 `"abc"`）或 `int32` 溢出值调用 `GET /data-backend/monitor` → 每次均触发 `BindException`，返回 HTTP `200`、`code=2`、`data=null`（不返回列表数据）。 | PRD L54、OpenAPI、API-002 第 3.3 节 |
| 45 | 参数类型与格式校验 | 【时间参数格式错误】分别向 `startTime`、`endTime` 传入仅日期 `"2026-11-01"`、非法月份日期 `"2026-13-01 00:00:00"`、带毫秒/时区后缀 `"2026-11-01T00:00:00Z"` 或乱码 `"bad-time"` → 每次均触发 `BindException`，返回 HTTP `200`、`code=2`、`data=null`（注：`"2026-02-30"` 会被 Spring 默认 `ResolverStyle.SMART` 容错滚动为月末而非报错）。 | PRD L54、OpenAPI、API-002 第 3.3 节 |
| 46 | 只读与重复调用 | 【连续查询幂等与数据库零写入副作用】在受控测试基线上连续两次以相同参数调用 `GET /data-backend/monitor`，并比对请求前后 `task`、`s_event`、`event_match_check`、`task_operation_record`、`s_match`、`bd_batch_matchup` 及 `toto_operation_record` → 两次返回 `data` 与 `meta` 完全一致，上述业务表无变更，且 `toto_operation_record` 不新增操作日志。 | API-002 第 6.2 节、DC-001、ADC-001 |

### 需求覆盖与职责边界

| 需求来源 | 覆盖去向 | 说明 |
| --- | --- | --- |
| `RSU-001`（告警列表规则 1：6 项查询条件与默认值） | 告警类型：序号 3～8；异常类型（全 8 类）：序号 9～12；核实状态：序号 13；确认状态：序号 14～15；告警时间：序号 16～18；比赛编号：序号 19～21；多条件组合：序号 22；控件默认展示与下拉渲染：前端功能测试 | `Q-003` 已确认核实/确认状态为单选默认“全部”（传 `null`），删除线“确认状态多选”不纳入。 |
| `RSU-002`（告警列表规则 2 总述与 2.1～2.5：仅人工告警、双口径动态排序、分页、前 5 列） | 人工告警准入：序号 1～2；双口径动态排序：序号 24～27；分页：序号 28～30；前 5 列字段数据：序号 1～21、34、36；空值显 `"-"` 与运动项目中文映射：前端功能测试 | `Q-001` 已确认业务无“无比赛编号（未关联 `bd_batch_matchup`）”历史场景，不作为正常业务测试点。 |
| `RSU-003`（告警列表规则 2.6～2.8：赛事简称/主客队全称超链、开赛时间、北单主客序） | 赛程名称、开赛时间、北单主客序及官媒外链字段映射：序号 34～35；超链样式、赛事下拉菜单、新标签页跳转与无链接普通文本：前端功能测试 | 接口提供 `officialWeb`、`mediaWebName1..3`/`mediaWeb1..3`、`homeTeamOfficialWeb`/`awayTeamOfficialWeb` 原值，点击跳转归前端。 |
| `RSU-004`（告警列表规则 2.9～2.10：当前用户核实状态、全局确认状态） | 多用户核实状态隔离与全局确认状态一致：序号 13～14 | 属本接口核心数据级账号隔离业务规则，完整纳入单接口测试。 |
| `RSU-005`（告警列表规则 2.11：更新时间三级优先级） | 三级优先级全真值表（确认 > 本人核实 > 任务更新）：序号 31～33 | 含已确认/已解除（已确认取 `confirm_time`）后续修改详情或备注不覆盖列表 `updateTime` 的验证。 |
| `RSU-006`（告警列表规则 3：点击【详情】弹出详情框） | 详情弹窗消费的聚合数据（基础字段与原因拆分、核实/变更明细、变动前/后 2 元组）：序号 36～43；弹窗布局、分隔线、高亮与已解除空值显 `"-"`：前端功能测试 | 详情数据由本列表接口一次聚合返回，视觉呈现归功能测试。 |
| `RSU-007`、`RSU-008`（告警列表规则 4～5：按确认状态控制【核实】【确认】【备注】【修改】按钮） | 按钮显隐/置灰与弹窗入口：前端功能测试；各弹窗写操作：各自写接口方案（如 `API-001`） | 本接口仅提供 `taskEntity.confirmResult` 状态数据。 |
| `RSU-009`（告警列表规则 6：点击【重置】恢复默认条件且不刷新查询结果） | 纯前端交互：前端功能测试 | 点击【重置】不发起 HTTP 请求，不在 API 层可观察。 |
| PRD L6277（系统权限：告警管理-查询） | 网关未登录（`1002`）与菜单角色权限拦截（`1005`）：统一鉴权/权限专项测试；菜单/页面入口显隐：前端功能测试 | 按测试方案编写规范与模块 `Q-009`/`Q-010` 收敛至统一专项，不在本单接口重复展开。 |

## 四、差异与工程适配

### 1. 未纳入正式测试表的实现观察与潜在缺陷风险

以下行为来自源码/DDL 审查，**未获需求或 OpenAPI 契约承诺**，不写成正式确定断言；自动化设计/测试执行中可作为专项排查或提单依据：

1. **主查询与 `countQuery` 缺少 `bd_batch_matchup` 内连接风险**：`TaskRepository` 主查询内连接 `all_matchup_time`（`bd_batch_matchup`），而 `countQuery` 未连接；若环境存在未关联 `bd_batch_matchup` 的脏人工告警，会导致 `meta.totalElements` 偏大而 `data` 缺失该行。测试造数须严格保证所有测试告警均关联有效 `bd_batch_matchup`。
2. **`checkStatus` SQL 过滤缺 `check_type=1`、漏判 `check_status=0`、非法值退化为全量及同账号多条记录未排序风险**：`TaskRepository` L57～L70 的子查询未限定 `emc.check_type=1`，`checkStatus=0` 仅用 `NOT EXISTS` 导致 `check_status=0` 记录双向丢失，且传非 0/1 整数（如 `2`/`-1`）经 `ELSE TRUE` 静默不过滤；同时 `MonitorQueryService.setEventCheck` L299～L304 命中当前账号即硬编码 `checkStatus=1`，且 `event_match_check` 无 `(check_source_id, create_account, check_type)` 物理唯一索引，若历史或并发下同账号存在多条核实记录，`findFirst()` 未按 `update_time DESC, check_id DESC` 排序可能取到旧记录的 `checkTime`/`checkChannel`（正常业务核实写接口为幂等原地更新单行）。
3. **BFF `TrimRequestWrapper` 对 GET 参数的特殊行为**：
   - 经 BFF 传纯空白 `taskType`（如 `?taskType=%20%20`）或空串 `?taskType=` 时，`TrimRequestWrapper.buildQueryString()` 仍发出 `taskType=`，后端因无 `StringTrimmerEditor` 绑定为 `""` 进而精确匹配 `t.task_type = ''` 查空；`drawNo=""` 则变成 `LIKE '%%'`；重复键（如 `?eventTypeList=%201%20&eventTypeList=%202%20`）仅裁剪 `values[0]`。
   - 若请求携带 `Content-Type: application/json` 发 GET，将跳过 query 参数 trim。
4. **`matchupUniqueNo` 未转义 SQL LIKE 通配符**：传入 `%` 或 `_` 会被 MySQL 作为通配符匹配所有/单字符编号，需避免将其当作合法精确字面量断言。
5. **同排序键无第三级稳定决胜键及 `sort` 参数冲突**：`ORDER BY` 缺少 `task_id DESC` 兜底，自动化构造排序与分页基线（序号 24～30）时须错开非对照记录的 `create_time`/`confirm_time` 与 `match_time`，避免同分记录跨页顺序漂移；另原生 SQL 已硬编码 `ORDER BY`，外部传 `sort` 可能引发 `code=31`（未实测）。
6. **脏数据致整页 `code=31` 崩溃与直连缺登录头差异**：若测试环境或测试数据存在 `bd_batch_matchup.matchup_unique_no IS NULL`、`s_match.status_id` 非法、`task_operation_record.change_type` 非枚举或畸形 JSON，整页请求会失败返回 `code=31`；直连 `data-backend` 缺少 `x-login-user` 会返回 `code=2`（`"请先登录"`），与经 BFF 的 `code=1002` 不同。
7. **OpenAPI 文档过时项**：`data-backend-openapi.json` 描述遗漏 `confirmResult=2` 排序、“比赛延期”枚举及第三级 `updateTime` 兜底，且误写 `taskDesc`/`taskDetail.checkConfirm`、“变更前/变更后”与 `page.default=0`；全部以当前需求、已确认问题与实码核实口径为准。

### 2. 现有测试框架适配评估

- **通用查询、分页与动态预期核对（序号 1～12、14～31、34～46）**：API 可观察；现有测试框架已完全支持——`DataBff` 经 `common/api.py`（L165～L166）通过 `httpx` `params=` 发起 GET 请求（不附加 `Content-Type: application/json`，列表参数自动编码为重复 query key），支持 `DB_CONN` 独立查询构造动态预期并用 `compare_result`/`json_tools.diff` 逐字段断言；模块目录 `testsuites/data-bff/alert_management/conftest.py` 已具备 `alert_management_base_data` 共享初始化 Workbook 机制，可由自动化设计阶段评估复用或扩展基础数据闭包。
- **序号 13、32、33（双登录账号 A/B 多用户核实隔离与 `updateTime` 隔离）**：API 可观察；现有框架 `common/api.py`（L307～L321）与 `DataBff.login(username, password)`（`apis/_data_bff.py` L17～L53）已支持通过 Excel `用户名`/`密码` 列在单条用例间切换账号，并自动读取 `toto_account` 的 TOTP 密钥完成双因子登录；自动化设计阶段需确认测试环境可用的第二个具备 `GET /data-backend/monitor` 权限的隔离账号（账号 B，引用模块 `Q-010`），或在 `conftest.py` / `prepare_account` 体系内准备双账号并确保用例结束切回默认账号。
- **序号 44、45（参数绑定错误）**：API 可观察；`UnifiedExceptionHandler` 返回 `CommonResult`（不含 `meta` 键）且 `BindException` 后端直接返回 HTTP `200` + `code=2`，在框架 `API.test()` 中可直接断言 `code=2` 与 `data=null`（自动化设计阶段需在测试环境核实实际 `message` 字段是否需宽松校验或忽略具体绑定文案）。
- **序号 46（只读与操作日志零写入）**：API 可观察；可直接在 generator `yield` 前后查询受控范围业务表快照与 `toto_operation_record` 计数完成断言。

---

**交付状态**：`ready`（模式：单接口测试方案；范围：`API-002` `GET /data-backend/monitor` 全量业务与契约测试点共 46 条；无阻塞问题；尚未进入自动化设计、未生成 SQL/Excel/脚本，亦未执行，请审阅确认）。
