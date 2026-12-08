# Data Closures

## 闭包索引

| DC-ID | 业务数据闭包 | 可点击文件 | 状态 | 关联 RSU | 来源资源 |
| --- | --- | --- | --- | --- | --- |
| DC-001 | 赛事列表与来源匹配状态 | [DC-001 赛事列表与来源匹配状态](./DC-001-数据闭包.md) | `test-point-ready` | RSU-004、RSU-007 | SRC-MOD、SRC-DB-SCHEMA、SRC-DDL、SRC-CODE、SRC-API、SRC-REL-REPO |
| DC-002 | 候选并集与标准赛事投影 | [DC-002 候选并集与标准赛事投影](./DC-002-候选并集与标准赛事投影.md) | `test-point-ready` | RSU-010 | SRC-MOD、SRC-DB-SCHEMA、SRC-DDL、SRC-CODE、SRC-API、SRC-CANDIDATE-REPO、SRC-REL-REPO、SRC-WIDTH |
| DC-003 | 竞彩赛程预览 | [DC-003 竞彩赛程预览](./DC-003-竞彩赛程预览.md) | `test-point-ready` | RSU-008 | SRC-MOD、SRC-DB-SCHEMA、SRC-DDL、SRC-CODE、SRC-API、SRC-FT-MATCH-REPO、SRC-BB-MATCH-REPO |
| DC-004 | 标准化比赛预览 | [DC-004 标准化比赛预览](./DC-004-标准化比赛预览.md) | `test-point-ready` | RSU-012 | SRC-MOD、SRC-DDL、SRC-CODE、SRC-API、SRC-MATCH-REPO、SRC-SHARED-13 |
| DC-005 | 批量写入及审计边界 | [DC-005 批量写入及审计边界](./DC-005-批量写入及审计边界.md) | `test-point-ready` | RSU-015、RSU-016 | SRC-MOD、SRC-DESIGN、SRC-DB-SCHEMA、SRC-DDL、SRC-DB-LIVE、SRC-CODE、SRC-API、SRC-REL-ENTITY、SRC-REL-REPO、SRC-OPER-AOP、SRC-OPER-ENUM |

## 状态定义

- `ready`：足以支撑测试点和可执行用例设计。
- `test-point-ready`：足以生成测试点，但查询、造数或清理仍有明确缺口。
- `blocked`：缺口会改变测试点语义，关联 RSU 必须保持 `pending-context` 或 `pending`。

## 使用规则

- 按最小可复用业务数据路径建卡，不按整个模块堆叠无关表，也不按每个测试点复制关系图。
- RSU 在 `相关上下文` 中引用 `DC-ID`；后续测试点在 `Data Closure Refs` 中继承实际使用的闭包。
- 图只用于导航，连接谓词、过滤条件、数据状态、查询口径和清理策略必须写入固定表格。
- 缺口影响测试点语义时回到前置分析；只缺环境样本或可执行准备参数时留给用例就绪性审查。
