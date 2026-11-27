# MOD-07-02 告警管理需求预分析目录

## 当前目标

本目录为 `MOD-07-02 告警管理`（涵盖告警列表、告警核实、异常确认、告警详情、备注、修改详情 6 个子模块，含第 13 轮冲刺 PBL-638/PBL-639 增量）建立需求预分析基线，供后续按整体模块或按单个子模块（`--submodule`）逐 `RSU-ID` 生成正式测试点使用。

本阶段仅沉淀无损原文映射、模块上下文、局部功能卡、最小可复用数据闭包与待确认问题，不生成正式测试点、测试方案、测试用例或测试脚本。

## 文件职责

| 文件 | 职责 |
|---|---|
| [00-module-requirement-pack.md](./00-module-requirement-pack.md) | 汇总 6 个子模块需求包形成的告警管理模块完整需求原文（`SRC-MOD`） |
| [01-context-pack.md](./01-context-pack.md) | 模块目标、全链路逻辑、跨模块联动、理解边界、契约边界与输入规则（`CTX`） |
| [02-sentence-test-point-map.md](./02-sentence-test-point-map.md) | 按 6 个子模块分组的 `RSU-001`～`RSU-027` 无损原文映射、拆分决策与覆盖对账（`RSU-INDEX`） |
| [03-clarification-questions.md](./03-clarification-questions.md) | 已确认结论、待确认问题（`Q-001`～`Q-010`）、执行准备项与回填规则（`Q-INDEX`） |
| [context-cards/README.md](./context-cards/README.md) | 4 张跨 RSU 复用的功能链路/契约卡索引（`FC-001`～`FC-004`） |
| [data-closures/README.md](./data-closures/README.md) | 4 张数据库读写与联动数据闭包索引（`DC-001`～`DC-004`） |
| [preanalysis-manifest.json](./preanalysis-manifest.json) | 规范目录与资源角色清单（`preanalysis/v1`） |

## 快速索引

- 需求原文汇总：[当前模块需求](./00-module-requirement-pack.md)（来源自 `MOD-07-02-01`～`MOD-07-02-06` 6 份子模块需求包）
- 模块上下文：[MOD-07-02 告警管理 Context Pack](./01-context-pack.md)
- 按子模块分组的 RSU 映射：[MOD-07-02 告警管理原文需求单元映射](./02-sentence-test-point-map.md)
- 待确认问题与准备项：[MOD-07-02 告警管理问题确认清单](./03-clarification-questions.md)
- 局部功能卡：[Context Cards](./context-cards/README.md)
- 数据闭包：[Data Closures](./data-closures/README.md)

## 分析流程

1. 全文通读第 13 轮需求 PRD（6328 行）、PBL 需求列表、项目全局上下文、测试点编写规范与标记符号说明，先自解通用需求（异常原因级联表、赛程草稿官媒外链、通用校验与 3s 防抖、操作日志与权限、变更管理/赛果批次联动）。
2. 核验 `data-backend` 与 `data-bff` OpenAPI 规范、最新实库 DDL、追溯矩阵与后端 Java 源码（`MonitorController`、`EventMatchCheckController`、`MonitorQueryService`、`MonitorService`、`EventMatchCheckService`、`EventCheckService`、`MatchEventService`、`TaskRepository`、`ProxyController`、`OperationTypeEnum`）。
3. 将 6 个子模块需求包无损汇聚为 `00-module-requirement-pack.md`，在 `02-sentence-test-point-map.md` 中按 Pass 1（结构与拆分决策）→ Pass 2（按 6 个子模块 `#### <子模块>` 分组的全局连续 `RSU-001`～`RSU-027`）→ 覆盖检查 1:1 对账。
4. 为跨 RSU 复用的核心链路和数据库表关系建立 `FC-001`～`FC-004` 与 `DC-001`～`DC-004`，将不可推断的 PRD/代码分歧、外链原型未见明细与环境权限缺口如实登记至 `Q-001`～`Q-010`。

## 后续测试点生成输入

后续按整体模块或单个子模块（`--submodule`）逐 `RSU-ID` 生成测试点时，固定读取 4 项输入：

1. `SRC-GLOBAL` 项目全局上下文全文。
2. `SRC-MOD` 当前模块需求全文。
3. `CTX` 中的模块背景、能力、已确认详细逻辑和理解边界。
4. 当前 `RSU-ID` 的完整映射行。

再按当前 `RSU-ID` 显式声明的相关上下文和相关问题动态读取对应 `FC-ID`、`DC-ID`、`Q-ID` 及必要证据资源。

## 后续追溯关系

`PRD / 子模块需求包 (SRC-SUB-01..06)` → `汇聚需求包 (SRC-MOD)` → `子模块分组 RSU-001..027 (RSU-INDEX)` + `上下文/闭包/问题 (CTX, FC-001..004, DC-001..004, Q-001..010)` → `按模块或子模块生成测试点` → `测试用例 / 自动化脚本`。

## 约束

- 严禁在本阶段输出正式测试点、测试方案、测试用例或测试数据 Excel。
- `原文内容` 严格保留来源文字，删除线条款按标记规范识别为已废弃历史对照，不伪造未确认规则。
- 涉及实码与 PRD 差异、外链原型图未读像素明细或测试环境权限/账号缺口时，必须保留为 `pending` 状态 `Q-ID`，待人工确认后回填。
