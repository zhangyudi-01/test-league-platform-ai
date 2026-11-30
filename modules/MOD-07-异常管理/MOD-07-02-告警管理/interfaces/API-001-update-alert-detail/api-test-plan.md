# 修改告警异常详情接口测试方案

> 接口：`POST /data-backend/monitor/attribution-desc`  
> 内部 operation：`POST /monitor/attribution-desc`，`updateMonitorAttributionDesc`  
> API-ID：`API-001`  
> 方案状态：`ready`（待用户审阅确认）  
> 执行状态：尚未执行

## 一、测试类型

单接口测试，覆盖请求参数、认证与权限门禁、确认状态门禁、响应结果以及 `task` / `audit_task` / `toto_operation_record` 写入与不变性副作用；不生成独立 SQL、Excel、测试代码或自动化实施方案。

## 二、依据与范围

- [API-001 接口分析](./interface-analysis.md)、[接口问题清单](./clarification-questions.md)：分析状态 `ready`，当前无接口专属待确认问题；已锁定请求/响应结构、两层空白校验、悲观行锁单列写入、BFF `TrimRequestWrapper` 空格过滤与跨层差异。
- [MOD-07-02-06-修改详情 需求包](../../MOD-07-02-06-修改详情/00-module-requirement-pack.md)、[RSU-008/026/027](../../preanalysis/02-sentence-test-point-map.md)、[第 13 轮 PRD](../../../../../global/source-materials/current-requirement/竞猜赛事运营系统需求PRD文档-13轮冲刺.md)（L49～L63、L3563、L3706～L3723、L3921、L4020、L5983、L6277）及 [第 13 轮 PBL](../../../../../global/source-materials/current-requirement/赛事运营系统第十三轮冲刺-PBL研发需求.csv)（`PBL-638`、`PBL-639`）：已确认/已解除状态准入、异常详情字符类型与 ≤300 长度限制、下游变更管理共享消费、操作日志与系统权限要求。
- [模块问题清单](../../preanalysis/03-clarification-questions.md)（`Q-002`、`Q-006`、`Q-009`、`Q-010`）、[MOD-13 操作日志分析](../../../../MOD-13-操作日志/01-迭代深度分析报告.md)（L11、L142～L168）与 [MOD-15 系统权限分析](../../../../MOD-15-系统权限/01-迭代深度分析报告.md)（L55、L70～L71、L132～L147）：已确认解除告警允许空异常详情初始态（`Q-006`）、业务失败也记入操作日志，且用户已评估模块 `Q-009`/`Q-010` 不阻塞本接口测试方案与脚本编写。
- [data-backend OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-backend-openapi.json)（`/paths/~1monitor~1attribution-desc/post`、`MonitorAttributionDescRequest`、`CommonResultObject`）、[data-bff OpenAPI](../../../../../global/source-materials/api-docs/league-api-definition/league-core-api/data-bff-openapi.json)（`/paths/~1data-backend~1monitor~1attribution-desc/post`）与 [Vegas2.0 接口错误码](../../../../../global/source-materials/api-docs/Vegas2.0接口错误码.md)：传输结构、BFF 空格过滤声明及通用错误码定义。
- 复用模块级 [FC-004](../../preanalysis/context-cards/FC-004-备注与异常详情修改契约.md)、[DC-004](../../preanalysis/data-closures/DC-004-备注与异常详情修改数据闭包.md)、[DC-001](../../preanalysis/data-closures/DC-001-告警列表与详情聚合数据闭包.md) 与接口专属 [ADC-001](./data-closures/ADC-001-异常详情修改读写与审计数据路径.md)：物理表列角色、行锁写边界、`s_event` 不变性及权限/日志路径。
- 测试工程的 [测试代码知识图谱](../../../../../../test-league-platform/docs/测试工程/测试代码知识图谱.md)（第 4～6 节）、[测试脚本开发规范](../../../../../../test-league-platform/docs/测试工程/测试脚本开发规范.md)（第 7～10 节）、[代码编写规则](../../../../../../test-league-platform/docs/测试工程/代码编写规则.md)（第 2.1、6、8 节），以及 [common/api.py](../../../../../../test-league-platform/common/api.py)、[common/monitoring_data.py](../../../../../../test-league-platform/common/monitoring_data.py)、[test_save_sporttery_match_remark.py](../../../../../../test-league-platform/testsuites/data-bff/sporttery_match_monitoring/test_save_sporttery_match_remark.py) 仅用于核实可观察性与框架适配能力，不作为业务预期来源。

### 公共前提与判定

1. 除明确说明的认证/权限及特殊请求体场景外，均使用**已登录且具备 `#147 ycgl:gjgl:update` 权限的账号**，通过管理端 BFF `POST /data-backend/monitor/attribution-desc` 发送 `Content-Type: application/json` 的 JSON 对象请求。
2. 所有写入型用例均串行执行，且依赖本次测试独立准备并可精确清理的 `task` / `s_event`（及需要列表回显时的 `bd_batch_matchup`）数据，不依赖测试环境碰巧残留的业务告警。
3. 成功共同预期：HTTP `200`、`code=0`、`message="OK"`、`data=null`；数据库核对 `task.attribution_desc` 及审计列变更，同时核对非目标业务列（`event_id`、`task_name`、`task_type`、`task_role`、`confirm_result`、`confirm_time`、`confirm_account`、`task_status`、`attribution_title`、`task_remark`、`task_detail`、`create_account`、`create_time`）与关联 `s_event.identity_data` 均未发生变化。
4. 业务失败共同预期：HTTP `200`、`code=2`、`data=null`，且 `message` 匹配对应业务校验提示；数据库目标 `task` 全列（含 `attribution_desc`、`update_time`、`update_account`）、相邻任务及 `audit_task` 在请求前后完全一致（无写入）。单条失败用例仅构造单一错误条件（除明确测试空对象 `{}` 多字段缺失外），不依赖未定义的校验优先级。
5. `audit_task` 与 `toto_operation_record` 仅作只读断言，不删除共享审计与操作日志历史。

## 三、测试内容

### 预期目标

验证已确认（含全部 `task_status` 生命周期子状态）与已解除（含原异常详情非空/空串/`NULL`）告警的异常详情修改、非目标字段与 `s_event` 不变性、列表/下游回显一致性、字符集与 300 字符长度边界、非空/纯空白拦截、任务存在性与确认状态门禁（覆盖 `0`/`NULL`/非法枚举）、框架参数类型错误、并发写一致性，以及登录态、权限 `#147` 与操作日志落库契约。

| 序号 | 测试项 | 测试点 | 备注 |
| --- | --- | --- | --- |
| 1 | 已确认修改 | 【已确认待执行告警修改详情与不变性校验】准备已确认人工比赛异常告警（`confirm_result=1`、`task_status=0`，含非空原 `attribution_desc`、`attribution_title`、`task_remark`、`confirm_time`、`confirm_account`、`task_detail` 及关联 `s_event`）；发送 `POST /data-backend/monitor/attribution-desc` 提交有效 `taskId` 与新 `attributionDesc` → HTTP `200`、`code=0`、`message="OK"`、`data=null`；数据库仅 `task.attribution_desc` 更新为新值、`update_account` 为当前登录账号、`update_time` 更新，`task` 其余全部业务列及 `s_event.identity_data`（含 `monitorDescription`）不变，`audit_task` 新增 `revtype=1` 且 `attribution_desc` 为新值的快照记录。 | RSU-008、RSU-027、FC-004、DC-004、ADC-001 |
| 2 | 已确认生命周期覆盖 | 【已确认执行中告警修改详情】准备 `confirm_result=1`、`task_status=1`（执行中）的告警；提交有效 `taskId` 与新 `attributionDesc` → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；`task.attribution_desc` 更新为新值，`task_status` 仍为 `1`，其余非目标列不变。 | RSU-008、RSU-027、API-001、ADC-001 |
| 3 | 已确认生命周期覆盖 | 【已确认已完成告警修改详情】准备 `confirm_result=1`、`task_status=2`（任务完成）的告警；提交有效 `taskId` 与新 `attributionDesc` → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；`task.attribution_desc` 更新为新值，`task_status` 仍为 `2`，其余非目标列不变。 | RSU-008、RSU-027、API-001、ADC-001 |
| 4 | 已确认生命周期覆盖 | 【已确认已取消告警修改详情】准备 `confirm_result=1`、`task_status=3`（任务取消）的告警；提交有效 `taskId` 与新 `attributionDesc` → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；`task.attribution_desc` 更新为新值，`task_status` 仍为 `3`，其余非目标列不变。 | API-001、ADC-001；覆盖 `task_status` 全状态族 |
| 5 | 已确认生命周期覆盖 | 【已确认失败态告警修改详情】准备 `confirm_result=1`、`task_status=4`（任务失败）的告警；提交有效 `taskId` 与新 `attributionDesc` → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；`task.attribution_desc` 更新为新值，`task_status` 仍为 `4`，其余非目标列不变。 | API-001、ADC-001；覆盖 `task_status` 全状态族 |
| 6 | 已解除修改 | 【已解除告警（原详情非空）修改详情】准备 `confirm_result=2`、`task_status=3` 且原 `attribution_desc` 非空的已解除告警；提交有效 `taskId` 与新 `attributionDesc` → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；`task.attribution_desc` 更新为新值，`confirm_result` 仍为 `2`、`task_status` 仍为 `3`，其余非目标列及 `s_event.identity_data` 不变，`audit_task` 新增 `revtype=1` 记录。 | RSU-008、RSU-027、FC-004、DC-004、ADC-001 |
| 7 | 已解除修改 | 【已解除告警（原详情为空串 `""`）补充详情】准备 `confirm_result=2`、`task_status=3` 且初始 `attribution_desc=""`、`attribution_title` 为空的已解除告警（解除告警初始态）；提交非空合法 `attributionDesc` → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；`task.attribution_desc` 由 `""` 更新为新文本，`confirm_result` 仍为 `2`，`attribution_title` 保持原值。 | RSU-027、模块 Q-006、ADC-001 |
| 8 | 已解除修改 | 【已解除告警（原详情为 `NULL`）补充详情】准备 `confirm_result=2`、`task_status=3` 且初始 `attribution_desc IS NULL` 的已解除告警；提交非空合法 `attributionDesc` → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；`task.attribution_desc` 由 `NULL` 更新为新文本，其余非目标列不变。 | RSU-027、模块 Q-006、ADC-001 |
| 9 | 多次修改与重复提交 | 【同一告警连续两次修改不同内容】准备已确认告警；依次提交 `attributionDesc="第一次修改后的异常详情"` 与 `"第二次修改后的异常详情"` → 两次均返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；最终 `task.attribution_desc` 为 `"第二次修改后的异常详情"`，`audit_task` 依次记录两次 `revtype=1` 变更快照。 | RSU-027、DC-004、ADC-001 |
| 10 | 多次修改与重复提交 | 【相同内容重复提交】准备已确认告警（原 `attribution_desc="相同内容幂等校验"`）；连续两次提交相同 `attributionDesc="相同内容幂等校验"` → 两次均返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；`task.attribution_desc` 仍为 `"相同内容幂等校验"`，不产生重复 `task` 记录，其余业务列不变。 | API-001、ADC-001；不预设相同内容时 `update_time` 或 `audit_task` 必然变化 |
| 11 | 记录与字段隔离 | 【修改单条任务不影响相邻任务且忽略额外字段】准备两条已确认告警 `taskId=A`、`taskId=B`；仅提交 `taskId=A` 与新 `attributionDesc`，并在 JSON 中附加未定义字段 `confirmResult=2`、`taskRemark="篡改备注"`、`attributionTitle="篡改原因"` → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；仅任务 A 的 `attribution_desc` 变更，任务 A 的 `confirm_result`/`task_remark`/`attribution_title` 未被篡改，任务 B 的全列完全不变。 | API-001、DC-004、ADC-001 |
| 12 | 回显与下游一致性 | 【修改后告警列表回显新详情且更新时间维持确认时间】准备已关联 `bd_batch_matchup` 的已确认人工告警（含非空 `confirm_time`）；调用本接口修改 `attributionDesc` 成功后，调用 `GET /data-backend/monitor` 按该比赛编号查询 → 目标记录的 `taskEntity.attributionDesc` 等于新文本，列表派生 `updateTime` 仍等于原 `task.confirm_time`（不被 `task.update_time` 覆盖），且数据库 `task.attribution_desc` 同步可供下游变更管理读取。 | RSU-005、RSU-027、PRD L3921/L4020、DC-001、ADC-001 |
| 13 | 字符类型支持 | 【混合字符、特殊符号与内部换行】准备已确认告警；提交同时包含汉字、大小写字母、数字、中英文标点、SQL/HTML/JSON 敏感字符（`'"\<>&%;`）以及内部空格和 `\n` 换行的文本（首尾非空白，≤300 字符） → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；数据库 `task.attribution_desc` 与原始字符串逐字符一致，保留内部空格与换行且无转义损坏。 | RSU-027、PRD L3712/L4020、ADC-001 |
| 14 | 字符类型支持 | 【包含 4 字节 Emoji 的合法文本（`utf8mb4` 落库）】准备已确认告警；提交包含 1 个 4 字节 Emoji 与 298 个常规汉字/字母/数字的文本（共 299 个码点、300 个 UTF-16 代码单元，首尾非空白） → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；数据库 `task.attribution_desc` 完整保存原文含该 Emoji，无乱码或截断。 | RSU-027、API-001、ADC-001；301 UTF-16 边界差异见第四节 |
| 15 | 长度边界 | 【最小有效长度 1 个字符】准备已确认告警；提交 1 个非空白字符（如 `"雨"`） → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；`task.attribution_desc` 更新为 `"雨"`。 | RSU-027、OpenAPI、ADC-001 |
| 16 | 长度边界 | 【上限恰好 300 个常规字符】准备已确认告警；提交 300 个非空白 BMP 混合字符（汉字/字母/数字/符号，首尾非空白） → 返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；`task.attribution_desc` 完整等于输入的 300 个字符。 | RSU-027、PRD L3712、OpenAPI、ADC-001 |
| 17 | 长度边界 | 【超过上限 301 个常规字符】准备已确认告警（记录原快照）；提交 301 个非空白 BMP 字符 → 返回 HTTP `200`、`code=2`、`message="异常详情不可超过 300 个字符数"`、`data=null`；数据库 `task` 全列及 `audit_task` 与请求前完全一致。 | RSU-027、PRD L56/L3712、OpenAPI、ADC-001 |
| 18 | BFF 首尾空格处理 | 【标准 `application/json` 提交首尾含 ASCII 空格】准备已确认告警；经 BFF 发送 `Content-Type: application/json` 且 `attributionDesc="  首尾空格 保留内部  "` → 按 BFF 空格过滤契约返回 HTTP `200`、`code=0`、`message="OK"`、`data=null`；`task.attribution_desc` 落库为去除首尾 ASCII 空格并保留内部空格的 `"首尾空格 保留内部"`。 | data-bff OpenAPI、API-001、ADC-001；`charset` 头差异见第四节 |
| 19 | 必填与空值校验 | 【缺少 `taskId` 字段】构造仅含合法 `attributionDesc`、不含 `taskId` 键的 JSON 对象提交 → 返回 HTTP `200`、`code=2`、`message="任务ID不能为空"`、`data=null`；数据库无变更。 | PRD L53、OpenAPI、ADC-001 |
| 20 | 必填与空值校验 | 【`taskId` 为 `null`】提交 `{"taskId": null, "attributionDesc": "有效详情"}` → 返回 HTTP `200`、`code=2`、`message="任务ID不能为空"`、`data=null`；数据库无变更。 | PRD L53、OpenAPI、ADC-001 |
| 21 | 必填与空值校验 | 【缺少 `attributionDesc` 字段】准备已确认告警（记录原快照）；提交仅含有效 `taskId`、不含 `attributionDesc` 键的 JSON 对象 → 返回 HTTP `200`、`code=2`、`message="异常详情不能为空"`、`data=null`；数据库 `task` 及 `audit_task` 无变更。 | PRD L53、OpenAPI、ADC-001 |
| 22 | 必填与空值校验 | 【`attributionDesc` 为 `null`】准备已确认告警（记录原快照）；提交 `{"taskId": <有效ID>, "attributionDesc": null}` → 返回 HTTP `200`、`code=2`、`message="异常详情不能为空"`、`data=null`；数据库 `task` 及 `audit_task` 无变更。 | PRD L53、OpenAPI、ADC-001 |
| 23 | 非空与空白校验 | 【已确认告警提交空字符串 `""`】准备已确认告警（记录原快照）；提交 `attributionDesc=""` → 返回 HTTP `200`、`code=2`、`message="异常详情不能为空"`、`data=null`；数据库 `task` 及 `audit_task` 无变更。 | PRD L53、OpenAPI、FC-004、ADC-001 |
| 24 | 非空与空白校验 | 【已解除告警提交空字符串 `""`】准备已解除告警（`confirm_result=2`，原 `attribution_desc` 分别为非空与 `""` 两种初始态）；提交 `attributionDesc=""` → 返回 HTTP `200`、`code=2`、`message="异常详情不能为空"`、`data=null`；各自数据库原值及 `audit_task` 无变更。 | PRD L53、模块 Q-006、FC-004、ADC-001 |
| 25 | 非空与空白校验 | 【纯 ASCII 空白字符】准备已确认告警（记录原快照）；提交仅含半角空格/制表符/换行的 `attributionDesc="  \t\r\n  "` → 返回 HTTP `200`、`code=2`、`message="异常详情不能为空"`、`data=null`；数据库 `task` 及 `audit_task` 无变更。 | FC-004、API-001、ADC-001 |
| 26 | 非空与空白校验 | 【纯 Unicode 空白字符（全角空格/不间断空格）】准备已确认告警（记录原快照）；提交仅含全角空格 `\u3000` 与不间断空格 `\u00A0` 的 `attributionDesc="\u3000\u00A0\t\n"` → 经业务层 Unicode 判空拦截返回 HTTP `200`、`code=2`、`message="异常详情不能为空"`、`data=null`；数据库 `task` 及 `audit_task` 无变更。 | FC-004、API-001、ADC-001；覆盖 Service `isBlankAttributionDesc` |
| 27 | 任务存在性 | 【不存在的 `taskId`（含正整数、0 及负数）】选取数据库中不存在的正整数 `task_id`，以及 `taskId=0`、`taskId=-1`，分别提交合法 `attributionDesc` → 均返回 HTTP `200`、`code=2`、`message="任务ID为{taskId}的信息不存在"`、`data=null`；数据库无新增或修改记录。 | API-001、DC-004、ADC-001 |
| 28 | 确认状态门禁 | 【未确认告警禁止修改（`confirm_result=0`）】准备 `confirm_result=0`、`task_status=0` 的未确认人工告警（记录原快照）；提交有效 `taskId` 与合法新 `attributionDesc` → 返回 HTTP `200`、`code=2`、`message="当前确认状态不允许修改异常详情"`、`data=null`；数据库 `task` 全列及 `audit_task` 无变更。 | RSU-008、OpenAPI、FC-004、DC-004、ADC-001 |
| 29 | 确认状态门禁 | 【确认状态为 `NULL` 禁止修改】准备 `confirm_result IS NULL` 的测试 `task` 记录（记录原快照）；提交有效 `taskId` 与合法新 `attributionDesc` → 返回 HTTP `200`、`code=2`、`message="当前确认状态不允许修改异常详情"`、`data=null`；数据库 `task` 全列及 `audit_task` 无变更。 | API-001、ADC-001；非目标状态分区 `NULL` 态 |
| 30 | 确认状态门禁 | 【确认状态为非法枚举值禁止修改】准备 `confirm_result=3`（不在 `0/1/2` 枚举内）的测试 `task` 记录（记录原快照）；提交有效 `taskId` 与合法新 `attributionDesc` → 返回 HTTP `200`、`code=2`、`message="当前确认状态不允许修改异常详情"`、`data=null`；数据库 `task` 全列及 `audit_task` 无变更。 | API-001、ADC-001；非目标状态分区非法值 |
| 31 | 参数类型与格式 | 【`taskId` 类型错误或 `int32` 溢出】准备已确认告警环境；分别提交 `taskId="abc"`（非整数字符串）与 `taskId=2147483648`（超出 `int32` 上限）配合法 `attributionDesc` → 触发参数反序列化拒绝，返回 `code=400`、`data=null`（经 BFF 观察为 HTTP `200` 封装 `code=400`，直连后端 HTTP `400`）；数据库无变更。 | PRD L54、OpenAPI、API-001 第 3.3 节 |
| 32 | 参数类型与格式 | 【空 JSON 对象 `{}`（双必填字段同时缺失）】向接口提交空 JSON 对象 `{}` → 返回 HTTP `200`、`code=2`、`data=null`，`message` 为 `"任务ID不能为空"` 或 `"异常详情不能为空"` 之一（不预设 `failFast` 校验先后顺序）；数据库无变更。 | PRD L53、OpenAPI、API-001 第 3.3 节；适配说明见第四节 |
| 33 | 参数类型与格式 | 【缺失请求体（空 body）】向接口发送无请求体的 `POST` 请求 → 触发请求体反序列化拒绝，返回 `code=400`、`data=null`；数据库无变更。 | PRD L54、OpenAPI、API-001 第 3.3 节；适配说明见第四节 |
| 34 | 并发写入 | 【并发修改同一已确认告警】准备 1 条已确认告警；使用两个已登录且具 `#147` 权限的独立会话并发向同一 `taskId` 提交不同合法文本 `text_A` 与 `text_B` → 行锁串行化后两次请求均返回 `code=0`、`message="OK"`、`data=null`（若受控发生锁等待超时则返回 `code=31`）；数据库最终 `task.attribution_desc` 完整等于 `text_A` 或 `text_B` 之一（无拼接或截断损坏），其余非目标列不变。 | FC-004、DC-004、ADC-001；并发构造见第四节 |
| 35 | 认证拦截 | 【未登录或失效会话访问】使用未登录或已失效的独立会话，向有效已确认告警提交合法请求 → BFF 认证拦截返回 HTTP `200`、`code=1002`、`message="检测到长时间未进行操作，登录失效，请重新登录"`、`data=null`；数据库 `task` 无变更且 `toto_operation_record` 不新增日志。 | Vegas2.0 错误码、API-001、ADC-001；独立会话见第四节 |
| 36 | 权限控制 | 【无 `#147` 权限账号直调接口】使用已登录但角色未分配 `#147 ycgl:gjgl:update` 权限的账号，向有效已确认告警提交合法请求 → BFF 鉴权拒绝返回 HTTP `200`、`code=1005`、`message="无访问权限"`、`data=null`；数据库 `task` 无变更且 `toto_operation_record` 不新增日志。 | PRD L6277、PBL-639、MOD-15、模块 Q-009、ADC-001；多角色账号见第四节 |
| 37 | 操作日志落库 | 【修改详情成功写入操作日志】已登录且具 `#147` 权限账号经 BFF 执行一次合法修改（`code=0`），按当前账号与时间窗查询 `toto_operation_record` → 新增 1 条记录，`account` 为当前操作账号，`result="成功"`；需求预期 `operation_module="异常管理"`、`operation_type="修改详情"`。 | PRD L5983、PBL-639、MOD-13、模块 Q-009、ADC-001；枚举缺失风险见第四节 |
| 38 | 操作日志落库 | 【修改详情业务校验失败写入操作日志】已登录且具 `#147` 权限账号经 BFF 执行一次业务校验失败请求（如 301 字符返回 `code=2`），按当前账号与时间窗查询 `toto_operation_record` → 新增 1 条记录，`account` 为当前操作账号，`result="失败"`、`error_detail` 包含 `"异常详情不可超过 300 个字符数"`；需求预期 `operation_module="异常管理"`、`operation_type="修改详情"`。 | PRD L5983、PBL-639、MOD-13、模块 Q-009、ADC-001；枚举缺失风险见第四节 |

### 需求覆盖与职责边界

| 需求来源 | 覆盖去向 | 说明 |
| --- | --- | --- |
| `RSU-008`（告警列表规则 5：已确认/已解除时【修改】按钮可用） | 接口状态门禁：序号 1～8、28～30；UI 按钮显隐/置灰与弹窗触发：功能测试 | 列表按钮是否按确认状态与 `#147` 权限显示/隐藏属于页面交互层，不由本接口响应替代。 |
| `RSU-026`（修改详情规则 1：弹出修改详情框，信息同告警详情） | 回显一致性：序号 12；弹窗静态布局与上下半区展示：功能测试 | 弹窗基础数据由 `GET /data-backend/monitor` 提供，页面渲染归功能层。 |
| `RSU-027`（修改详情规则 2～4：异常详情编辑 ≤300 字符、保存更新并关窗刷新、取消不更新） | 字符集/长度/空白校验与持久化：序号 1～26；输入框限制、3s 防抖（PRD L63）、关窗刷新、取消不请求：功能测试 | 点击【取消】不发起 HTTP 请求，接口层仅覆盖服务端提交行为。 |
| `PBL-639` / PRD L5983 & L6277（操作日志、系统权限 `#147`） | 接口鉴权拦截与日志落库：序号 35～38；角色权限树配置/重登生效与日志页检索展示：`MOD-15` / `MOD-13` | 本方案验证本接口触发的后端鉴权和数据库日志写入，不重复测试角色管理与日志查询页面。 |
| 变更管理消费（PRD L3921、L4020） | 共享字段数据库一致性：序号 12；变更单导出文件渲染与变更页换行展示：变更管理测试 | 变更管理直接读取 `task.attribution_desc`，本方案核验库值与列表回显即可。 |

## 四、差异与工程适配

1. **BFF `TrimRequestWrapper` 空格过滤与 `Content-Type` 差异（未确认/需实测观察）**：
   - 现有框架 [common/api.py](../../../../../../test-league-platform/common/api.py)（L147、L168～L171）默认使用 `httpx` 的 `json=` 发送精确 `Content-Type: application/json`，会命中 BFF `TrimRequestWrapper`，故序号 18 按 BFF OpenAPI 空格过滤契约断言去除首尾 ASCII 空格。
   - **未写入正式表格的差异观察**：① 若请求头改为 `Content-Type: application/json; charset=UTF-8` 或直连 `data-backend`，`TrimRequestWrapper` 不会裁剪首尾空白；② 提交 `" " + 300 常规字符 + " "`（原始 302 字符）经精确 `application/json` 裁剪后可能通过校验，但需求未明示按裁剪前还是裁剪后计长；③ `Content-Type: application/json` 下发送语法破损 JSON 字符串（如 `"{bad"`）会在 Filter 层抛 `JsonSyntaxException`（非 `ProxyController` 业务封装），具体 HTTP 状态待运行环境实测确认。
2. **Unicode 补充平面字符计数差异（未确认观察）**：
   - 序号 14 控制在 299 码点 / 300 UTF-16 代码单元，在 UTF-16 与用户感知字符两种口径下均合法，用于验证 `utf8mb4` 存储。
   - 提交 299 BMP 字符 + 1 个 4 字节 Emoji（300 码点 / 301 UTF-16 代码单元）时，后端 `String.length()` 会按 301 拒绝，而“用户感知字符”口径为 300；因本接口 PRD 未明确计数单位，该边界暂不作为确定断言写入正式表，可在实测后如需产品拍板再回填接口问题清单。
3. **权限 `#147` 与操作日志枚举缺口（关联模块 `Q-009`、`Q-010`）**：
   - **序号 36（权限控制）**：API 可观察；因 BFF `CustomAuthorizationManager` 采用默认拒绝且 `PermissionMetadataService` 仅首次请求加载一次缓存，测试执行前须确认目标环境已执行 `#147` 入库 SQL、已重启 `data-bff` 并具备有/无 `#147` 权限的两个隔离测试账号（按 `MOD-15` 结论不自行向共享库插入权限或篡改正式角色）。若环境尚未发版入库 `#147`，所有经 BFF 调用将统一返回 `code=1005`，届时应按环境/发版阻塞报告，不改写预期。
   - **序号 37、38（操作日志落库）**：API 可观察，可直接查 `toto_operation_record`；因当前源码 `OperationTypeEnum` 尚未补录 `/data-backend/monitor/attribution-desc`，实测预期可能出现降级写入（`operation_module="POST"`、`operation_type="/data-backend/monitor/attribution-desc"`、`operation_code=NULL`），自动化须坚持按 PRD L5983 预期断言并将偏差作为缺陷报告，不得迁就现状降级预期。
4. **现有测试框架适配评估**：
   - **数据准备与清理（序号 1～38）**：API 可观察；测试工程已具备 `DataBff`（`API.request`/`API.test`）、`DB_CONN`、Generator 前后置机制，以及 [common/monitoring_data.py](../../../../../../test-league-platform/common/monitoring_data.py) 中的 `add_match_anomaly`、`audit_warning`、`confirm_match_anomaly`、`delete_match_anomaly`、`delete_audit_warning` 和 [common/task.py](../../../../../../test-league-platform/common/task.py) 的 `create_bd_batch_matchup_multi_sport`。其中 `task_status=1/2/3/4`、`confirm_result IS NULL`/`3`、`attribution_desc=""`/`NULL` 等扩展状态剖面可在自动化设计阶段通过复用基础造数 + `DB_CONN` 精确调整并在 `try...finally` 清理实现。
   - **序号 32、33（`{}` 与空 body）**：API 可观察；但 [common/api.py](../../../../../../test-league-platform/common/api.py) L163 存在 `if request_param:` 判断，导致 `request_param={}` 时不会向 `httpx` 传入 `json={}`（实际退化为空 body）。自动化设计须显式区分发送 `{}`（如使用 `content=b'{}'` 或原始会话请求）与空 body，避免两条用例发出相同请求。
   - **序号 34（并发写入）**：API 可观察；现有 Excel 驱动单次 `api.test()` 为串行调用，需在自动化设计阶段使用独立双会话并发请求（如线程池 + Barrier 对齐）构造受控并发并校验落库与恢复。
   - **序号 35、36（未登录与无权限账号）**：API 可观察；需使用独立无登录态 `httpx` 会话或独立账号会话，避免污染共享 `data_bff` fixture 的登录状态。
5. **方案状态与下一步边界**：本方案基于已确认业务口径编制完成，尚未生成 SQL、Excel 用例或测试脚本，也不将方案完成视为接口测试已执行。请审核确认后决定是否进入 `api-test-automation-design`。
