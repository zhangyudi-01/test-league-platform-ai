# MOD-06-01-01 比赛列表问题确认清单

## 引用入口

- [原文需求单元映射](./02-sentence-test-point-map.md)
- [模块 Context Pack](./01-context-pack.md)
- [Context Cards](./context-cards/README.md)
- [Data Closures](./data-closures/README.md)

## 已确认问题与结论

| Q-ID | 关联原文/上下文 | 状态 | 人工确认结论 | 回填结果 |
|---|---|---|---|---|
| Q-001 | SRC-MOD > 业务规则 23.43、SRC-PROTO-ATTENTION、RSU-032、FC-002、DC-002 | answered | 用户确认：需关注比赛弹窗按纯文本只读展示，不做跳转（与原型 `SRC-PROTO-ATTENTION` 一致，不展示赛事级别徽章、官网/媒体外链与点击跳转，也不做超链接置灰交互）。 | 已回填 `01-context-pack.md`、`02-sentence-test-point-map.md`（`RSU-032` 置为 `captured`）、`FC-002` 与 `DC-002`（升级为 `ready`）。 |

## 待确认问题

| Q-ID | 关联来源 | 状态 | 问题 | 未确认时的处理 |
|---|---|---|---|---|
| Q-002 | SRC-MOD > 业务规则 2.25、SRC-PROTO-MAIN、FC-001 | pending | PRD 业务规则 2 排序中的「~~置顶状态~~」与业务规则 22 整条「~~点击列表中的置顶图标……~~」均已加删除线废弃，主列表原型图 `SRC-PROTO-MAIN` 也无「置顶」列，但业务规则 2.25「置顶，显示当前用户的置顶状态；」未加删除线。请确认「置顶」列是否已随规则 2/22 一并废弃（仅文档漏加删除线）？ | 用户反馈「先暂定，待后续确认结果」；`SRC-MOD > 业务规则 2.25` 在拆分决策与覆盖表中保持 `pending`，暂不生成「置顶」列测试点；确认后再迁入已确认表。 |
| Q-003 | SRC-MOD > 业务规则 4、SRC-CODE-EVENT-REPO、RSU-014、FC-001 | deferred | PRD 业务规则 4 原文标注「（存在系统事件未被标注的问题，方案待定）」。经参照 `SEventRepository.findBySourceIdInAndSaleStatusAndConfirmResult` 实现观察，后端当前通过 `s_event INNER JOIN task` 且 `t.confirm_result != 2` 查询标色事件，未生成 `task` 记录的纯系统/数据源事件不会参与标色。待需求方确认是否维持现行标色口径或调整方案。 | 用户反馈「这是需求原文标明的待定说明，先维持现状，待需求确认后再调整」；不阻塞 `RSU-014`（保持 `captured`），测试点按现行 PRD 4.26～4.31 编写并在备注中标注「需求标注待定」。 |

## 已确认的模块逻辑摘要

- 本模块所有业务口径均以 PRD 原文（`SRC-MOD`、`SRC-PRD-15`）、原型及用户人工确认结论（如 `Q-001`）为唯一业务权威；后端代码与 OpenAPI 仅用于补齐 PRD 未显式写明的接口传输契约、表字段映射与工程实现观察（差异点以实现观察/潜在缺陷暴露为目标，不反向覆盖需求）。
- 本模块主体为北单已开售正式版赛程监控列表（`GET /data-backend/s-match`）与第 15 轮新增的需关注比赛统计提醒（`GET /data-backend/s-match/attention`，PBL658）。
- 需关注比赛统计仅覆盖当前奖期内在售且开奖状态为「未开奖」（`s_match.status_id NOT IN (1206, 1306, 1406, 1506, 1606)`）的比赛，筛选告警/变更/预警/事件/备注五类计数任一大于 0 者，与主列表查询及表头筛选条件无关，按编号数值正序不分页返回；弹窗内全部字段已由 `Q-001` 确认为纯文本只读展示，不做外链或点击跳转。
- 后端 `PermissionMetadataService` 已将 `GET /data-backend/s-match/attention` 对齐至 `比赛监控 -> 比赛赛程监控 -> 查询` 权限点，`ProxyController` 已完成 BFF 代理注册。
- 主列表字段取值、三态主客队顺序与比分优先级、足球贝泰 live 时钟、五类计数口径及行背景色规则以 PRD 与既定通用设计为准，既有 `SMatchService`/`SEventRepository` 实现与 `test_get_monitoring_list.py` 自动化基线可作接口契约与数据准备参考。

## 执行准备项

- **前端环境实测**：当前仓库 `apps/league-ui` 未检出前端源码，前端行为（自动刷新定时与保留勾选/筛选/滚动条、表头 9 项筛选弹窗交互、按钮 3s 防抖、外链/管理页新标签页跳转、需关注比赛按钮本地已读态及关闭弹窗后保留列表状态）需在测试环境部署后通过浏览器/人工实测验证。
- **BFF 文档与权限实测**：`data-bff-openapi.json` 尚未重新导出 `/data-backend/s-match/attention`；测试执行阶段需在 BFF 入口实际验证透传响应及无「比赛赛程监控-查询」权限账号的拦截表现。
- **自动化脚本扩展准备**：既有 `test-league-platform/testsuites/data-bff/match_monitoring/` 已通过 `conftest.py`（`create_bd_batch_matchup` + `set_bd_batch_matchup_on_sale` + `delete_bd_game_draw_data`）与 `test_get_monitoring_list.py` 覆盖 `/data-backend/s-match`；后续可直接在同目录下复用独立奖期造数与清理机制补充 `test_get_attention_matches.py`（覆盖 `GET /data-backend/s-match/attention`）。
- **性能基线准备**：`SRC-PRD15` 非功能性需求规定比赛监控列表在 500 场比赛规模下页面操作不卡顿、后台响应不超过 5s，需在专项性能测试时构造 500 场已开售正式版赛程样本执行压测。

## 回填规则

- 所有问题获得确认后，更新本文件的状态、`人工确认结论` 与 `回填结果`，保留原 `Q-ID` 不重编。
- 模块级业务口径同步回填至 `01-context-pack.md`；链路或数据边界同步回填至对应 `FC-*` 与 `DC-*`（如 `Q-001` 确认后更新 `FC-002` 与 `DC-002` 状态）。
- 只更新 `02-sentence-test-point-map.md` 中的相关上下文、相关问题与状态（如将 `RSU-032` 从 `pending-context` 改为 `captured`，或将 `业务规则 2.25` 归入 `scope-excluded`），绝不改写 RSU 原文内容。
