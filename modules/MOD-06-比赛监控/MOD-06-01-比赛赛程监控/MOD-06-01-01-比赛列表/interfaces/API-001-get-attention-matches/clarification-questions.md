# API-001 GET /data-backend/s-match/attention 问题确认清单

## 引用入口
- 接口分析：[接口分析](./interface-analysis.md)
- 模块问题清单：[模块问题清单](../../preanalysis/03-clarification-questions.md)
- 复用功能链路卡：[FC-002 关注比赛统计与提示弹窗链路](../../preanalysis/context-cards/FC-002-关注比赛统计与提示弹窗链路.md)
- 复用模块数据闭包：[DC-002 需关注比赛统计数据闭包](../../preanalysis/data-closures/DC-002-需关注比赛统计数据闭包.md)

## 已确认问题与结论
| Q-ID | 关联来源 | 状态 | 确认结论 | 回填位置 |
|---|---|---|---|---|
| Q-001 | `test_get_monitoring_list.py`（`_get_s_match_base_list` + `_fill_extra_fields`）、`SMatchService.getAttentionMatches` | answered | 用户确认本接口以既有比赛监控列表查询（`test_get_monitoring_list.py` `_get_s_match_base_list` + `_fill_extra_fields`）为数据逻辑底座：仅保留 `gameDrawId` 入参（去掉主列表过滤条件），在底座结果上叠加「未开奖（`prized = 0`）+ 五类计数任一 `> 0`」筛选，并将字段精简拍平为 `SMatchAttentionResponse` 17 字段；下游 `api-test-plan` 与 `api-test-automation-design` 可直接复用该底座 SQL 并结合已核对的字段/实现差异做适配。 | [接口分析 §1、§2.2、§4.3、§7.1、§7.2、§8](./interface-analysis.md) |

说明：
- 模块级 [Q-001](../../preanalysis/03-clarification-questions.md)（「需关注比赛弹窗中赛事简称、主客队及五类计数字段按纯文本只读展示，不做外链、点击跳转及超链接置灰交互」）已在模块问题清单中置为 `answered`，本接口直接沿用该模块级结论，不重复新建重复问题（本文件 `Q-001` 专指用户补充确认的“以监控列表查询 SQL 为数据逻辑底座”）。
- 模块级 [Q-002](../../preanalysis/03-clarification-questions.md)（主列表业务规则 2.25「置顶」列）与 [Q-003](../../preanalysis/03-clarification-questions.md)（主列表业务规则 4 行背景标色系统事件）均不涉及本接口范围。

## 待确认问题
| Q-ID | 关联来源 | 状态 | 问题与影响 | 需要确认 | 未确认时的处理 |
|---|---|---|---|---|---|

当前无待确认问题。
