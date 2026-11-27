# Data Closures

## 闭包索引

| DC-ID | 业务数据闭包 | 可点击文件 | 状态 | 关联 RSU | 来源资源 |
|---|---|---|---|---|---|
| DC-001 | 告警列表与详情聚合数据闭包 | [DC-001 告警列表与详情聚合](./DC-001-告警列表与详情聚合数据闭包.md) | test-point-ready | RSU-001～RSU-006、RSU-010～RSU-012、RSU-017、RSU-023、RSU-024、RSU-026 | SRC-API-BACKEND、SRC-CODE-TASK-REPO、SRC-CODE-MON-QRY、SRC-CODE-EVT-SVC、SRC-DB-SCHEMA |
| DC-002 | 告警核实读写数据闭包 | [DC-002 告警核实读写](./DC-002-告警核实读写数据闭包.md) | test-point-ready | RSU-007、RSU-010、RSU-013～RSU-016、RSU-018 | SRC-API-BACKEND、SRC-CODE-CHK-CTRL、SRC-CODE-CHK-SVC、SRC-DB-SCHEMA |
| DC-003 | 异常确认与标准化比赛变更联动数据闭包 | [DC-003 异常确认与变更联动](./DC-003-异常确认与标准化比赛变更联动数据闭包.md) | test-point-ready | RSU-007、RSU-017～RSU-021 | SRC-API-BACKEND、SRC-CODE-CHK-CTRL、SRC-CODE-CFM-SVC、SRC-DB-SCHEMA |
| DC-004 | 备注与异常详情修改数据闭包 | [DC-004 备注与异常详情修改](./DC-004-备注与异常详情修改数据闭包.md) | test-point-ready | RSU-008、RSU-024～RSU-027 | SRC-API-BACKEND、SRC-CODE-MON-CTRL、SRC-CODE-MON-SVC、SRC-CODE-OPLOG、SRC-DB13、SRC-DB-SCHEMA |

## 状态定义

- `ready`：足以支撑测试点和可执行用例设计，当前无遗留缺口。
- `test-point-ready`：表结构、连接谓词与业务路径已基于 DDL 与源码核验清楚，足以生成测试点，但环境账号/造数样本或局部差异问题仍待确认。
- `blocked`：缺口会改变测试点语义，关联 RSU 必须保持 `pending-context` 或 `pending` 并关联未关闭的 `Q-ID`。

## 使用规则

按最小可复用业务数据路径建卡；RSU 在“相关上下文”中显式引用 `DC-ID`；关系图只用于导航，具体连接谓词、过滤条件、数据状态、查询断言与清理顺序必须写入卡片正文。
