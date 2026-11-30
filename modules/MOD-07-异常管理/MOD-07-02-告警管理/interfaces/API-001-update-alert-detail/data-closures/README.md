# API Data Closures

## 闭包索引

| ADC-ID | 业务数据路径 | 可点击文件 | 状态 | 来源资源 | 下游用途 |
|---|---|---|---|---|---|
| ADC-001 | 异常详情修改读写与审计数据路径 | [ADC-001 异常详情修改读写与审计数据路径](./ADC-001-异常详情修改读写与审计数据路径.md) | test-point-ready | 需求包、OpenAPI、DDL 快照、`MonitorService`、`TaskRepository`、`MonitorQueryService`、`OperationRecordTypeService`、`PermissionMetadataService`；复用 `DC-004`/`DC-001` | 供 `api-test-plan` 与 `api-test-automation-design` 精准设计 `POST /monitor/attribution-desc` 状态集、单列写/不变性断言、回显核验及隔离清理 |

## 状态与使用规则

- `ready`：语义与物理数据路径、前置准备及清理均已清晰，可直接进入自动化实现。
- `test-point-ready`：业务语义与表/列/锁/断言边界清晰，可直接用于单接口测试方案；仅保留运行环境权限与账号准备项（关联模块 `Q-009`/`Q-010`），留待自动化设计与实测阶段补齐。
- `blocked`：存在会改变业务预期的数据语义冲突，须待确认后解除阻塞。
- 本目录仅补充模块 `preanalysis/data-closures/` 未覆盖的接口专属细节，不复制整模块闭包，不保存可执行 SQL 或测试样本。
