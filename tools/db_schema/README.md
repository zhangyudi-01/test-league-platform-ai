# 实库只读元数据查询工具 (`db_inspect.py`)

用于直接读取目标 MySQL 测试库的实时表结构、索引与 `toto_dict` 数据字典，替代人工导出带时间戳的全库 `.sql` 快照。查询结果同时静默缓存至 `.cache/db-schema/`（已加入 `.gitignore`，永不污染 Git）作为断网/离线兜底与结构变更 Diff 基线。

## 配置发现顺序

按以下优先级自动定位 `database.toml`（同时兼容 `[database]` 分节与顶层直接键值）：

1. `--config <path>`
2. 环境变量 `DB_CONFIG_PATH`
3. `<repo-root>/global/source-materials/database-docs/database.toml`
4. `<repo-root>/database.toml`

> 安全约束：本工具绝不在 stdout、stderr、日志或 `.cache/db-schema/` 中输出或保存数据库用户名与密码。

## 常用命令

全部在 AI 仓根目录运行：

```powershell
# 1. 按表名或注释搜索表（支持子串或通配符 *）
python -X utf8 tools/db_schema/db_inspect.py list sporttery

# 2. 查看单表或多表的实时字段、类型、可空、默认值、排序规则、注释与全部索引
python -X utf8 tools/db_schema/db_inspect.py show r_sporttery_basic_data m_competition

# 3. 输出归一化后的原始 SHOW CREATE TABLE（自动剥离 AUTO_INCREMENT=xxx 噪点）
python -X utf8 tools/db_schema/db_inspect.py show --raw-ddl r_sporttery_basic_data

# 4. 对比实库当前 DDL 与本地上次缓存的差异（不自动覆写缓存；加 --update-cache 顺带更新）
python -X utf8 tools/db_schema/db_inspect.py diff r_sporttery_basic_data --update-cache

# 5. 查询系统字典表 toto_dict（无参数汇总全部 dict_key，传参按精确优先匹配）
python -X utf8 tools/db_schema/db_inspect.py dict
python -X utf8 tools/db_schema/db_inspect.py dict league_sport_id

# 6. 离线模式（强制只读本地缓存）与严格实时模式（断网直接失败，不回退缓存）
python -X utf8 tools/db_schema/db_inspect.py show --offline r_sporttery_basic_data
python -X utf8 tools/db_schema/db_inspect.py show --live-only r_sporttery_basic_data
```

## 只读安全边界

- 连接固定开启 `autocommit=True` 与只读超时；
- 全部表名严格校验 `^[A-Za-z0-9_]+$`，拒绝任何非法标识符；
- 仅执行固定白名单只读查询（`information_schema.TABLES` / `COLUMNS` / `STATISTICS`、`SHOW CREATE TABLE`、`SELECT ... FROM toto_dict`），不提供任意 SQL 执行入口。

## 离线兜底语义

- 默认优先直连实库并刷新 `.cache/db-schema/`。
- 当实库不可达（或未配置 `database.toml`）且本地存在缓存时，工具自动回退读取缓存，在 stderr 打印降级提醒，并在 stdout 顶部显式标注 `[OFFLINE CACHE @ <fetched_at>]`。
- 需求左移尚未建表时，可对 `show` / `diff` 追加 `--allow-missing`，工具会输出 `NOT FOUND IN LIVE DB` 且返回退出码 `0`。
