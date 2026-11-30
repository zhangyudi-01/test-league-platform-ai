# API-002 GET /monitor 问题确认清单

## 引用入口

- 接口分析：[接口分析](./interface-analysis.md)
- 模块问题清单：[模块问题清单](../../preanalysis/03-clarification-questions.md)

## 已确认问题与结论

| Q-ID | 关联来源 | 状态 | 确认结论 | 回填位置 |
|---|---|---|---|---|

## 待确认问题

当前无待确认问题。

> 说明：
> 1. 本接口关联的模块级业务口径问题——无“无比赛编号”历史场景（`Q-001`）、详情/弹窗上下半区及已解除空值口径（`Q-002`）、核实状态/确认状态单选下拉与默认“全部”排序规则（`Q-003`）、存量口径与 API 不重复覆盖菜单权限校验及环境配置入口（`Q-008`、`Q-009`、`Q-010`）——均已在 [模块问题清单](../../preanalysis/03-clarification-questions.md) 确认关闭（`answered`），本文件不重复登记。
> 2. 源码审查识别出的实现差异与潜在风险（主查询与 `countQuery` 缺少 `bd_batch_matchup` 内连接、`checkStatus` 子查询缺少 `check_type=1` 与非法值 `ELSE TRUE` 退化、BFF `TrimRequestWrapper` 对空白/多值 query 的处理、OpenAPI 描述过时、脏数据导致整页 `code=31` 等）以及未实测项（运行库 `toto_permission` 中 `GET /data-backend/monitor` 绑定的精确权限码、`sort` 参数与原生 SQL 冲突行为等），已完整记录于 [接口分析第 7 节](./interface-analysis.md#7-来源差异假设与待确认问题)，当前不阻塞单接口测试方案设计。
