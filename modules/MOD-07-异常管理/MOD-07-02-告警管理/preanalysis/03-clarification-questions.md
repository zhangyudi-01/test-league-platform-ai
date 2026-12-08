# MOD-07-02 告警管理问题确认清单

## 引用入口

| 资源 ID | 可点击文件 | 用途 |
|---|---|---|
| SRC-MOD | [当前模块需求](./00-module-requirement-pack.md) | 告警管理 6 个子模块需求原文 |
| CTX | [模块 Context Pack](./01-context-pack.md) | 模块背景、能力、详细逻辑和边界 |
| RSU-INDEX | [原文需求单元映射](./02-sentence-test-point-map.md) | 受影响的 RSU 映射行 |
| SRC-PRD13 | [第十三轮 PRD 全文](../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md) | 通用规则、异常原因表、操作日志与权限依据 |
| SRC-CODE-TASK-REPO | [TaskRepository](../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/TaskRepository.java) | 告警列表原生 SQL 与排序证据 |
| SRC-CODE-MON-SVC | [MonitorService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/MonitorService.java) | 备注与异常详情更新实码证据 |
| SRC-CODE-CHK-SVC | [EventMatchCheckService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/EventMatchCheckService.java) | 告警核实校验实码证据 |
| SRC-CODE-CFM-SVC | [EventCheckService](../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/monitor/EventCheckService.java) | 异常确认与 `s_match` 回写实码证据 |
| SRC-CODE-OPLOG | [OperationTypeEnum](../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/OperationTypeEnum.java) | 异常管理操作日志枚举证据 |
| SRC-DB13 | [第十三轮数据库设计与权限变更](../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md) | 权限 `#147` 定义证据 |
| SRC-ENV-DB | [测试库连接配置](../../../../global/source-materials/database-docs/database.toml) | 测试数据库连接配置入口（不拷贝敏感凭证） |
| SRC-ENV-SETTINGS | [测试环境配置](../../../../../test-league-platform/settings.py) | 测试环境与服务地址配置入口（不拷贝敏感凭证） |

## 已确认问题与结论

| Q-ID | 关联原文/上下文 | 状态 | 人工确认结论 | 回填结果 |
|---|---|---|---|---|
| Q-001 | `RSU-002`、`FC-001`、`DC-001`、`SRC-CODE-TASK-REPO` | answered | 用户确认：“比赛编号，无数据时显示‘-’”为历史业务遗留，当前业务不会出现比赛编号无数据（未关联 `bd_batch_matchup`）的人工告警，无需考虑该场景；核库 SQL 亦按 `bd_batch_matchup` 内连接查询。 | 已回填 `CTX`、`FC-001`、`DC-001` |
| Q-002 | `RSU-006`、`RSU-010`、`RSU-023`、`RSU-024`、`RSU-026`、`FC-002`、`DC-001` | answered | 已下载并完整查看需求包中全部 5 张原图（告警列表/告警核实/异常确认/告警详情/备注），确认弹窗字段结构：① 上半区含告警类型、异常类型、告警渠道、告警时间、异常详情、比赛详情表（变动前/变动后 9 列）、核实情况表（核实结果/复核渠道/核实人员/核实时间，截图区已废弃）；② 下半区（分隔线以下，未确认时为空）含异常原因、确认状态、确认人员、确认时间、备注。用户并确认：“已解除”状态下，空异常原因前端显示空，空或空字符串异常详情前端显示 `"-"`。 | 已回填 `CTX`、`FC-002`、`DC-001` |
| Q-003 | `RSU-001`、`RSU-002`、`FC-001`、`DC-001` | answered | 结合用户提供的实际页面截图（核实状态下拉：全部/未核实/已核实；确认状态下拉：全部/未确认/已确认/已解除）确认：二者均为单选下拉框且默认选中“全部”（对应接口传 `null`），选择“全部”时固定按“告警时间倒序、开赛时间正序”排序。 | 已回填 `CTX`、`FC-001`、`DC-001` |
| Q-004 | `RSU-015`、`RSU-016`、`FC-003`、`DC-002` | answered | 用户确认：截图功能已彻底取消，告警核实规则 8 中的“截图”属遗留文案，不纳入测试；告警终态（已确认/已解除）核实拦截暂统一按现行提示“当前事件已确认，不可再核实”验收，后续结合接口文档细化。 | 已回填 `CTX`、`FC-003`、`DC-002` |
| Q-005 | `RSU-013`、`RSU-014`、`FC-003`、`DC-002` | answered | 用户确认并附截图：目前告警仅人工添加不含系统采集；前端复核渠道固定限制为 4 个选项（联赛官网、当地媒体、俱乐部官网、官方社交媒体）；接口层枚举与参数约束后续按接口文档细化核验。结合实码明确字段口径：`task.confirm_result`（0 待确认/1 已确认/2 已解除）表全局确认态，`event_match_check.check_status`（0 未核实/1 已核实）表当前用户核实态，“已核实且未确认”对应 `check_status=1` 且 `task.confirm_result=0`，而 `event_match_check.check_result` 表本次核实结论（1 确有变动 / 2 无变动，后端枚举类复用 `ConfirmResultEnum` 故含 0）。 | 已回填 `CTX`、`FC-003`、`DC-002` |
| Q-006 | `RSU-017`、`RSU-019`、`RSU-020`、`FC-003`、`DC-003` | answered | 用户确认：选择“解除告警”（`confirmResult=2`）时，异常详情允许传空字符串（如 `{"eventId":"8kRWbwM42gE","confirmResult":2,"attributionDesc":""}`，不传 `attributionTitle`），落库为空串/空原因，详情页按 `Q-002` 口径显示空原因与 `"-"` 异常详情。 | 已回填 `CTX`、`FC-003`、`DC-003` |
| Q-007 | `RSU-019`、`RSU-021`、`FC-003`、`DC-003` | answered | 用户确认存量旧功能均已通过测试、以现行后端实现为准，且进一步核查上游事件规则源码确认：① **异常原因校验**：`EventCheckService.validIsExitAndInit` 在 `confirmResult=1` 时校验 `attributionTitle` 非空，含 `"-"` 时拆分分别校验一级（`ExceptionCauseEnum` 11 大类）与二级（`ExceptionCauseDetailEnum` 22 小类）各自存在，不含 `"-"` 时允许仅传合法一级原因（兼容历史一级数据），父子级联归属由前端级联下拉约束；② **`s_match.status_id` 回写**：核查 `MatchStatusCancelledRuleImpl`、`MatchStatusInterruptedRuleImpl`、`MatchStatusDelayRuleImpl`、`MatchStatusPostponedRuleImpl` 源码，`s_event.identity_data.afterChangeStatus` 在生成事件时已调用 `getAfterCompositeStatusCode` / `POSTPONED_ON_SALE` 写入完整复合状态描述（如 `"推迟(已开售)"`、`"中断(已开售)"`、`"取消(已开售)"`），故 `EventCheckService.generatedMatchStatus` 通过 `SMatchStatus.fromDescription` 落库时同样保留复合阶段码（如 `1303`/`1403`/`1603`），与 `比赛延期` 口径一致。 | 已回填 `CTX`、`FC-003`、`DC-003` |
| Q-008 | `RSU-008`、`RSU-024`、`RSU-025`、`FC-004`、`DC-004` | answered | 用户确认存量旧功能以现行后端实现为准：结合 `MonitorController` 与 `MonitorService.updateMonitorRecordRemark` 实现，`POST /data-backend/monitor/remark` 同时复用于告警管理与预警管理（预警无确认流、`confirm_result=0`），因此后端仅校验 `taskId` 非空且任务存在、`taskRemark` 长度 ≤300 字符（`@Size(max=300)`，无 `@NotBlank`），允许传空串 `""` 或 `null` 清空备注，后端不校验 `task.confirm_result`；告警列表“仅已确认/已解除可点击【备注】”由前端按钮状态控制。 | 已回填 `CTX`、`FC-004`、`DC-004` |
| Q-009 | `RSU-008`、`RSU-026`、`RSU-027`、`FC-004`、`DC-004` | answered | 用户确认：第 13 轮新增修改详情功能（PBL-638/639）的权限测试在功能测试点中采用清晰文字描述即可（配置具备“告警管理-修改”权限的用户与无该权限的用户分别验证按钮显示与操作）；同时操作日志严格按 PRD L5983“异常管理 - 修改详情”作为功能/审计预期断言（备注：现行 `OperationTypeEnum` 尚未补录 `/data-backend/monitor/attribution-desc`，实测若退化记录 `POST`+URI 直接按缺陷反馈）。权限相关校验不放在 API 接口自动化技能中重复测试。 | 已回填 `CTX`、`FC-004`、`DC-004` |
| Q-010 | `RSU-004`、`RSU-007`、`RSU-008`、`RSU-014`、`RSU-018`、`RSU-020`、`RSU-025`、`RSU-027`、`DC-001`～`DC-004` | answered | 用户确认：测试环境配置见 `SRC-ENV-SETTINGS`（`test-league-platform/settings.py`），数据库连接配置见 `SRC-ENV-DB`（`global/source-materials/database-docs/database.toml`）；测试点与用例中涉及角色权限时统一以文字描述所需权限账号（如“具备告警核实权限的用户 A/B”、“具备异常确认权限的用户”、“具备/不具备修改权限的用户”），API 类接口测试不覆盖权限校验，密码与连接凭证不写入产物。 | 已回填 `CTX`、`DC-001`～`DC-004` |

## 待确认问题

当前所有预分析问题（`Q-001`～`Q-010`）已全部确认关闭。

| Q-ID | 关联来源 | 状态 | 问题 | 未确认时的处理 |
|---|---|---|---|---|

## 已确认的告警管理模块逻辑总结

以下基线已通过 `SRC-PRD13` 全文（L1～L6328）、5 张原图与 3 张现网截图查看、`SRC-PBL13`、OpenAPI、实库 DDL、后端全链路源码及用户针对 `Q-001`～`Q-010` 的全部确认完成锁定（全部 6 个子模块业务、接口与数据闭包均已就绪）：

1. **人工告警准入、单选筛选与排序（`Q-001`、`Q-003`）**：仅展示人工添加且已关联 `bd_batch_matchup` 的告警（无需考虑无比赛编号历史场景）；核实状态（全部/未核实/已核实）与确认状态（全部/未确认/已确认/已解除）均为单选下拉默认“全部”；全部/未确认按 `task.create_time DESC, match_time ASC`，已确认/已解除按 `task.confirm_time DESC, match_time ASC`；`updateTime` 遵循 `confirm_time > 当前用户 check_time > task.update_time` 三级优先级。
2. **弹窗结构与共享展示规则（`Q-002`）**：已核验全部 5 张原图——详情/备注/修改详情弹窗上半区含告警类型、异常类型、告警渠道、告警时间、异常详情、比赛详情表（变动前/变动后 9 列）、核实情况表（4 列，截图已废弃），下半区（未确认时为空）含异常原因、确认状态、确认人员、确认时间、备注；“已解除”状态下空异常原因前端显空、空或空串异常详情前端显 `"-"`；官媒超链同赛程草稿（PRD L1061～L1069），变动前比赛状态固定 `"-"`，提交类按钮统一 3s 防抖。
3. **核实与确认全链路（`Q-004`、`Q-005`、`Q-006`、`Q-007`）**：截图功能彻底废弃（含核实规则 8 遗留文案）；前端复核渠道固定为 4 项官媒选项；同一用户对同一告警在 `event_match_check(check_type=1)` 幂等覆盖写入，终态（已确认/已解除）拦截提示按“当前事件已确认，不可再核实”验收；异常确认前置要求 ≥1 条核实记录，确认为比赛异常使用 PRD L93～L118 完整 11 大类/22 小类级联原因（前端级联保配对，后端分别校验枚举并兼容历史单一级原因），事务内更新 `task`、按异常类型回写 `s_match`（各状态变更型异常的 `afterChangeStatus` 均携带复合状态描述，落库均保留赛程复合阶段码）、流转异常变更列表、重置相关赛果批次 `review_status=0`；解除告警允许传 `attributionDesc: ""` 且不传 `attributionTitle`，置 `task_status=3` 且无下游副作用。
4. **终态备注、13 轮新增修改详情与权限/环境分工（`Q-008`、`Q-009`、`Q-010`）**：告警列表已确认/已解除状态点击【备注】弹出备注框、点击【修改】弹出修改详情框；备注接口 `POST /data-backend/monitor/remark` 复用于告警与预警，仅校验 `taskId` 存在及 `taskRemark` ≤300 字符、允许传空清空且后端不校验 `confirm_result`；第 13 轮新增 `POST /data-backend/monitor/attribution-desc` 采用 `SELECT ... FOR UPDATE` 行锁校验 `confirm_result IN (1,2)`、非纯空白（含全角空白）与 ≤300 字符，仅更新 `task.attribution_desc`；功能测试按文字描述的“有/无对应权限用户”验证按钮与菜单控制（操作日志按 PRD L5983 预期核验，实码 `OperationTypeEnum` 若未补齐直接提单），API 类接口测试不重复覆盖权限校验；执行环境与数据库配置统一引用 `SRC-ENV-SETTINGS` 与 `SRC-ENV-DB`。

## 执行准备项

- 环境与数据库入口（`Q-010` 已确认）：服务地址与账号体系读取 `SRC-ENV-SETTINGS`（`test-league-platform/settings.py`），测试数据库连接读取 `SRC-ENV-DB`（`global/source-materials/database-docs/database.toml`），产物中不抄录任何密码或敏感凭证。
- 功能测试权限角色描述规范（`Q-009`、`Q-010` 已确认）：功能测试点/用例直接以文字说明前置账号权限（例如“具备告警核实权限的用户 A/B”、“具备异常确认权限的用户”、“具备/不具备告警管理-修改权限的用户”）；API 类接口自动化不测试权限维度。
- 造数与清理隔离准备（`DC-001`～`DC-004`）：使用独立测试赛程或测试前快照 `s_match` / `bd_batch_matchup_draw_review`，串行执行写入型用例并按子表到父表逆序清理测试数据。

## 回填规则

1. 后续若需求变更或第 13 轮新增缺陷修复后产生新问题，按 `Q-011+` 递增登记至“待确认问题”，获确认后移入“已确认问题与结论”并同步回填 `01-context-pack.md`、相关 `FC-*` / `DC-*` 与 RSU 映射行。
2. 若执行阶段发现实码与需求预期不符（如 `Q-009` 标注的 `OperationTypeEnum` 修改详情操作日志缺口），须保持需求预期断言并提交缺陷单，不得迁就缺陷降低断言标准。
