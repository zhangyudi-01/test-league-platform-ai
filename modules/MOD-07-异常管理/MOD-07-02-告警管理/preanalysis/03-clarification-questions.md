# MOD-07-02 告警管理问题确认清单

## 引用入口

| 资源 ID | 可点击文件 | 用途 |
|---|---|---|
| SRC-MOD | [当前模块需求](./00-module-requirement-pack.md) | 告警管理 6 个子模块需求原文 |
| CTX | [模块 Context Pack](./01-context-pack.md) | 模块背景、能力、详细逻辑和边界 |
| RSU-INDEX | [原文需求单元映射](./02-sentence-test-point-map.md) | 受影响的 RSU 映射行 |
| SRC-PRD13 | [第十三轮 PRD 全文](../../../../global/source-materials/current-requirement/竞猜赛事运营系统需求PRD文档-13轮冲刺.md) | 通用规则、异常原因表、操作日志与权限依据 |
| SRC-CODE-TASK-REPO | [TaskRepository](../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/TaskRepository.java) | 告警列表原生 SQL 与排序证据 |
| SRC-CODE-MON-SVC | [MonitorService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MonitorService.java) | 备注与异常详情更新实码证据 |
| SRC-CODE-CHK-SVC | [EventMatchCheckService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/EventMatchCheckService.java) | 告警核实校验实码证据 |
| SRC-CODE-CFM-SVC | [EventCheckService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/EventCheckService.java) | 异常确认与 `s_match` 回写实码证据 |
| SRC-CODE-OPLOG | [OperationTypeEnum](../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/OperationTypeEnum.java) | 异常管理操作日志枚举证据 |
| SRC-DB13 | [第十三轮数据库设计与权限变更](../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md) | 权限 `#147` 定义证据 |

## 已确认问题与结论

| Q-ID | 关联原文/上下文 | 状态 | 人工确认结论 | 回填结果 |
|---|---|---|---|---|
| Q-001 | `RSU-002`、`FC-001`、`DC-001`、`SRC-CODE-TASK-REPO` | answered | 用户确认：“比赛编号，无数据时显示‘-’”为历史业务遗留，当前业务不会出现比赛编号无数据（未关联 `bd_batch_matchup`）的人工告警，无需考虑该场景；核库 SQL 亦按 `bd_batch_matchup` 内连接查询。 | 已回填 `CTX`、`FC-001`、`DC-001` |
| Q-002 | `RSU-006`、`RSU-010`、`RSU-023`、`RSU-024`、`RSU-026`、`FC-002`、`DC-001` | answered | 已下载并完整查看需求包中全部 5 张原图（告警列表/告警核实/异常确认/告警详情/备注），确认弹窗字段结构：① 上半区含告警类型、异常类型、告警渠道、告警时间、异常详情、比赛详情表（变动前/变动后 9 列）、核实情况表（核实结果/复核渠道/核实人员/核实时间，截图区已废弃）；② 下半区（分隔线以下，未确认时为空）含异常原因、确认状态、确认人员、确认时间、备注。用户并确认：“已解除”状态下，空异常原因前端显示空，空或空字符串异常详情前端显示 `"-"`。 | 已回填 `CTX`、`FC-002`、`DC-001` |
| Q-003 | `RSU-001`、`RSU-002`、`FC-001`、`DC-001` | answered | 结合用户提供的实际页面截图（核实状态下拉：全部/未核实/已核实；确认状态下拉：全部/未确认/已确认/已解除）确认：二者均为单选下拉框且默认选中“全部”（对应接口传 `null`），选择“全部”时固定按“告警时间倒序、开赛时间正序”排序。 | 已回填 `CTX`、`FC-001`、`DC-001` |
| Q-004 | `RSU-015`、`RSU-016`、`FC-003`、`DC-002` | answered | 用户确认：截图功能已彻底取消，告警核实规则 8 中的“截图”属遗留文案，不纳入测试；告警终态（已确认/已解除）核实拦截暂统一按现行提示“当前事件已确认，不可再核实”验收，后续结合接口文档细化。 | 已回填 `CTX`、`FC-003`、`DC-002` |
| Q-005 | `RSU-013`、`RSU-014`、`FC-003`、`DC-002` | answered | 用户确认并附截图：目前告警仅人工添加不含系统采集；前端复核渠道固定限制为 4 个选项（联赛官网、当地媒体、俱乐部官网、官方社交媒体）；接口层枚举与参数约束后续按接口文档细化核验。注：结合实码明确字段口径——`task.confirm_result`（0 待确认/1 已确认/2 已解除）表全局确认态，`event_match_check.check_status`（0 未核实/1 已核实）表当前用户核实态，“已核实且未确认”对应 `check_status=1` 且 `task.confirm_result=0`，而 `event_match_check.check_result` 表本次核实结论（1 确有变动 / 2 无变动，后端枚举类复用 `ConfirmResultEnum` 故含 0）。 | 已回填 `CTX`、`FC-003`、`DC-002` |
| Q-006 | `RSU-017`、`RSU-019`、`RSU-020`、`FC-003`、`DC-003` | answered | 用户确认：选择“解除告警”（`confirmResult=2`）时，异常详情允许传空字符串（如 `{"eventId":"8kRWbwM42gE","confirmResult":2,"attributionDesc":""}`，不传 `attributionTitle`），落库为空串/空原因，详情页按 `Q-002` 口径显示空原因与 `"-"` 异常详情。 | 已回填 `CTX`、`FC-003`、`DC-003` |

## 待确认问题

| Q-ID | 关联来源 | 状态 | 问题 | 未确认时的处理 |
|---|---|---|---|---|
| Q-007 | `RSU-019`、`RSU-021`、`FC-003`、`DC-003` | pending | ① 异常原因级联校验：`EventCheckService` 仅分别校验一级原因和二级原因各自在枚举中存在，未校验父子归属关系（如“天气-球场积水”可通过），且允许仅传一级原因不带“-”；② 确认异常回写 `s_match.status_id` 时，`比赛延期` 通过 `getAfterMatchCompositeStatusCode` 保留赛程阶段码（如 `1003→1303`），而 `比赛推迟(状态变更)`/`比赛中断`/`比赛取消` 直接写入基础状态码（`1300/1400/1600`，丢失已开售阶段后缀 `03`）。请确认：① 后端是否需校验一二级合法配对且强制二级必选？② `比赛推迟(状态变更)/中断/取消` 更新 `s_match.status_id` 是否应与 `比赛延期` 一致保留复合阶段码？ | 正常用例按 PRD L93～L118 合法“一级-二级”配对构造；对“错配级联拦截”与“`s_match.status_id` 复合阶段码保留”标为高风险待确认项，待拍板后确定预期断言或提缺陷单。 |
| Q-008 | `RSU-008`、`RSU-024`、`RSU-025`、`FC-004`、`DC-004` | pending | PRD 告警列表规则 5 限定仅“已确认、已解除”时【备注】可用，备注规则 2 写“可编辑备注信息，最多可输入 300 字符”。但实码 `MonitorController` 注释写“备注不能为空”，实际 `MonitorRemarkRequest` 未加 `@NotBlank`（允许空串/null），且 `MonitorService.updateMonitorRecordRemark` 未校验 `task.confirm_result`（未确认任务直调接口也可更新备注）。请确认：告警备注是否允许保存为空以清空备注？后端接口是否要求拦截“未确认（`confirm_result=0`）”任务的备注修改？ | 正向测试点覆盖已确认/已解除告警的 1～300 字符编辑保存、超 300 字符拦截与取消不落库；空值清空与未确认态直调接口拦截待确认后定断言。 |
| Q-009 | `RSU-008`、`RSU-026`、`RSU-027`、`FC-004`、`DC-004` | pending | 第 13 轮 PBL-638/PBL-639 修改详情存在 3 处落地缺口：① 实库快照 `test2_newgoal.toto_permission` 尚未执行 `#147 ycgl:gjgl:update`（绑定 `POST /data-backend/monitor/attribution-desc`）插入 SQL，且 PRD 预设角色表（L6194、L6211）未明确【修改】权限默认分配给监控组长还是同时给监控组员；② PRD 操作日志表（L5983）要求记录“异常管理 - 修改详情”，`ProxyController` 已挂 `@OperationLog`（且路由重复登记 2 次），但 `OperationTypeEnum` 尚未新增 `/data-backend/monitor/attribution-desc` 枚举项。请确认：测试环境 `#147` 入库与默认角色分配策略，以及操作日志枚举补齐计划？ | PBL-638 业务与接口测试点按 `POST /data-backend/monitor/attribution-desc` 与 PRD L5983/L6277 契约设计，将 `#147` 权限入库校验与 `toto_operation_record` 修改详情日志落库列为必验风险点并等待确认。 |
| Q-010 | `RSU-004`、`RSU-007`、`RSU-008`、`RSU-014`、`RSU-018`、`RSU-020`、`RSU-025`、`RSU-027`、`DC-001`～`DC-004` | pending | 确认告警管理测试执行所用的测试环境地址、直连测试库方式、多角色测试账号（2 个告警核实账号、1 个监控组长、1 个监控组员、1 个无告警管理权限的赛程组账号）以及前置告警造数策略（复用上游 `POST /data-backend/monitor` 或测试库直写闭包）。 | 不阻塞测试点生成（`DC-001`～`DC-004` 均为 `test-point-ready`），但在进入可执行用例与接口自动化脚本编写前须完成确认；密码不写入产物。 |

## 已确认的告警管理模块逻辑总结

以下基线已通过 `SRC-PRD13` 全文（L1～L6328）、5 张原图与 3 张现网截图查看、`SRC-PBL13`、OpenAPI、实库 DDL、后端源码及用户针对 `Q-001`～`Q-006` 的人工确认完成锁定：

1. **人工告警准入、单选筛选与排序（`Q-001`、`Q-003`）**：仅展示人工添加且已关联 `bd_batch_matchup` 的告警（无需考虑无比赛编号历史场景）；核实状态（全部/未核实/已核实）与确认状态（全部/未确认/已确认/已解除）均为单选下拉默认“全部”；全部/未确认按 `task.create_time DESC, match_time ASC`，已确认/已解除按 `task.confirm_time DESC, match_time ASC`；`updateTime` 遵循 `confirm_time > 当前用户 check_time > task.update_time` 三级优先级。
2. **弹窗结构与共享展示规则（`Q-002`）**：已核验全部 5 张原图——详情/备注/修改详情弹窗上半区含告警类型、异常类型、告警渠道、告警时间、异常详情、比赛详情表（变动前/变动后 9 列）、核实情况表（4 列，截图已废弃），下半区（未确认时为空）含异常原因、确认状态、确认人员、确认时间、备注；“已解除”状态下空异常原因前端显空、空或空串异常详情前端显 `"-"`；官媒超链同赛程草稿（PRD L1061～L1069），变动前比赛状态固定 `"-"`，提交类按钮统一 3s 防抖。
3. **核实与确认全链路（`Q-004`、`Q-005`、`Q-006`）**：截图功能彻底废弃（含核实规则 8 遗留文案）；前端复核渠道固定为 4 项官媒选项；同一用户对同一告警在 `event_match_check(check_type=1)` 幂等覆盖写入，终态（已确认/已解除）拦截提示暂按“当前事件已确认，不可再核实”验收；异常确认前置要求 ≥1 条核实记录，确认为比赛异常使用 PRD L93～L118 完整 11 大类/22 小类级联原因并联动更新 `s_match`、流转异常变更列表、重置相关赛果批次 `review_status=0`；解除告警允许传 `attributionDesc: ""` 且不传 `attributionTitle`，置 `task_status=3` 且无下游副作用。
4. **终态维护与 13 轮增量（PBL-638/639）**：已确认/已解除状态点击【备注】弹出备注框、点击【修改】弹出修改详情框；`POST /data-backend/monitor/attribution-desc` 采用 `SELECT ... FOR UPDATE` 行锁校验终态、非纯空白（含全角空白）与 ≤300 字符，仅更新 `task.attribution_desc`。

## 执行准备项

- 环境与权限准备（关联 `Q-009`、`Q-010`）：确认测试环境 BFF/Backend 地址与数据库连接，核验实库 `toto_permission` 是否已执行 `#147 ycgl:gjgl:update` 插入脚本并分配给目标测试角色。
- 多角色测试账号准备（关联 `Q-010`）：准备至少 2 个监控核实账号（验证当前用户核实状态隔离及多人核实结果不一致高亮）、1 个监控组长账号（含异常确认权限）、1 个监控组员账号（无异常确认权限）和 1 个赛程组账号（无告警管理菜单权限）；账号密码不落盘。
- 造数与清理隔离准备（关联 `DC-001`～`DC-004`、`Q-010`）：准备独立测试赛程或可恢复的 `s_match` / `bd_batch_matchup_draw_review` 快照，串行执行写入型用例并按子表到父表逆序清理测试数据。

## 回填规则

1. 任一 `Q-ID` 获需求方或研发确认后，将其从“待确认问题”移入“已确认问题与结论”，状态更新为 `answered`、`deferred` 或 `out-of-scope`，并记录确认来源、结论与受影响文件的回填结果。
2. 同步更新 `01-context-pack.md`、`02-sentence-test-point-map.md` 中相关 RSU 的状态/问题引用，以及对应 `FC-*`、`DC-*` 卡片（若某 DC 的全部缺口关闭则升级为 `ready`）。
3. 若确认结果判定实码存在缺陷（如 `Q-007`、`Q-009`），测试点须坚持以需求预期作为断言，不迁就缺陷修改预期。
