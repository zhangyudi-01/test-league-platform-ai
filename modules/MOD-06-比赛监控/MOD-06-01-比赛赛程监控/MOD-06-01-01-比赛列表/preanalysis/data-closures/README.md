# Data Closures

## 闭包索引

| DC-ID | 业务数据闭包 | 可点击文件 | 状态 | 关联 RSU | 来源资源 |
|---|---|---|---|---|---|
| DC-001 | 北单监控主列表聚合数据闭包 | [北单监控主列表聚合数据闭包](./DC-001-北单监控主列表聚合数据闭包.md) | `ready` | RSU-001、RSU-003～RSU-014 | SRC-MOD、SRC-API-BACKEND、SRC-DB-LIVE、SRC-CODE-SVC、SRC-CODE-REPO、SRC-CODE-EVENT-REPO、SRC-CODE-REMARK-REPO、SRC-CODE-STATUS、SRC-CODE-DRAFT-SVC、SRC-OLD-LIST-TEST |
| DC-002 | 需关注比赛统计数据闭包 | [需关注比赛统计数据闭包](./DC-002-需关注比赛统计数据闭包.md) | `ready` | RSU-030～RSU-032 | SRC-MOD、SRC-API-BACKEND、SRC-DB-LIVE、SRC-CODE-SVC、SRC-CODE-REPO、SRC-CODE-EVENT-REPO、SRC-CODE-REMARK-REPO、SRC-CODE-STATUS、SRC-CODE-BFF-PROXY、SRC-CODE-BFF-PERM |

## 状态定义

- `ready`：物理表角色、完整 Join Predicate、过滤条件、数据状态、动态预期推导及准备/清理边界已闭合，可直接支撑测试点与可执行用例设计。
- `test-point-ready`：业务与数据语义已足够支撑正确生成测试点，但存在明确待补充或待对齐契约（用例阶段需闭合或核验）。
- `blocked`：存在会改变测试点语义的缺失或冲突，关联 RSU 必须保持 `pending` 或 `pending-context` 并关联待确认 `Q-ID`。

## 使用规则

- 每张 `DC-*` 卡覆盖一条最小可复用业务数据路径，不堆叠整库全表关系，也不按单个测试点复制卡片。
- 测试点生成阶段引用 `DC-ID`，具体测试库连接、样本参数与清理 SQL 在用例就绪性阶段实例化。
- 卡内登记的 `SRC-*` 资源仅用于证明数据结论来源（实库表结构均已通过 `SRC-DB-LIVE` 于 `2026-12-15` 实时核验），不要求下游逐 RSU 递归复制全文。
