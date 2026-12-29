# 双仓协作与 AI 接口测试工作流指南

> **文档用途**：新会话的入口文档。读完本文即可接手 `test-league-platform-ai`（上游分析）与 `test-league-platform`（下游自动化）的协作任务，不需要重新扫描两个仓库。
>
> **形成时间**：2026-12-01（基于两仓当日快照实地核对：AI 仓 `021a9ba`、测试仓 `cc35465`）。文中带 **⚠ 易变** 标记的数字/状态会随迭代变化，使用前以仓库实际内容为准；其余为稳定约定。
>
> **与其他入口文档的关系**：业务背景、领域术语、需求资料权威顺序见 [`project-context.md`](./project-context.md)；本文只讲**仓库怎么协作、Skill 怎么串、产物放哪、工程约束是什么**。

---

## 1. 两个仓库，一条流水线

| | `tests/test-league-platform-ai/`（简称 **AI 仓**） | `tests/test-league-platform/`（简称 **测试仓**） |
|---|---|---|
| 版本库 | 独立 git 仓库（`origin = github.com/zhangyudi-01/test-league-platform-ai`，分支 `main`） | 父仓 `sdd-league-platform` 的 **git submodule**（`origin = gitea newgoal/test-league-platform`，分支 `develop`） |
| 与父仓关系 | 在父仓 `.git/info/exclude` 里本地排除，**不是** submodule，父仓不跟踪它 | 父仓记录 gitlink；子模块内提交后，父仓需再提交一次指针 |
| 角色 | 需求前置分析、接口分析、测试方案审核、自动化设计、功能用例设计 | Excel 驱动 + pytest 接口自动化工程（真实执行） |
| 规则入口 | `global/project-context.md` + 3 份《必读》+ `.codex/skills/*/SKILL.md` | `AGENTS.md` + `docs/测试工程/` 三份规范 |
| 提交约定 | 个人设计仓，直接提交 | 禁止在父仓 `develop`/`master` 长期指向子模块 `feature/*`；子模块改动在子模块内提交 |

**协作模式**：在 AI 仓做前置分析、审核执行方案 → 用 Skill 在测试仓落地脚本与用例。

```text
需求 / PRD / OpenAPI / DDL / 实库
        │
        ▼
┌────────────────── AI 仓（设计 + 审核）──────────────────┐
│ module-directory-generator → requirement-document-splitter │
│   → module-requirement-preanalysis（RSU / FC / DC / Q）     │
│   → api-interface-analysis（单接口基线 + 澄清）             │
│   → api-test-plan（四列测试点表）                           │
│   → api-test-automation-design（SQL oracle + 实施方案）     │
└───────────────────────────┬────────────────────────────────┘
                            │ 方案审核通过后才允许实施
                            ▼
┌────────────────── 测试仓（落地 + 执行）────────────────────┐
│ api-test-implementation：                                  │
│   data/init/<模块>基础数据.xlsx      ← 模块级共享基线        │
│   testsuites/<svc>/<模块>/conftest.py ← WorkbookDataset fixture │
│   data/<svc>/接口测试用例_<接口>.xlsx ← 用例                │
│   testsuites/<svc>/<模块>/test_<api>.py ← 1 行入口+generator │
│   audit_test_module.py（AST 门禁）→ pytest 双轮串行          │
└───────────────────────────┬────────────────────────────────┘
                            │ 模块接口全部完成
                            ▼
     functional-residual-test-point → functional-residual-test-case
     （AI 仓 modules/<模块>/functional-test/：功能残余测试点 + Excel）
```

### 1.1 两个目录必须并排放置

两仓只靠**相对路径**互相引用，因此 `tests/test-league-platform-ai/` 与 `tests/test-league-platform/` 必须同时存在于同一个父目录下，目录名不能改：

- AI 仓方案文档用 `../../../../../../test-league-platform/...` 链到测试仓源码与规范；
- AI 仓文档用 `../../../../../../apps/league-platform/...` 链到业务后端子模块（读 Java 实现做「实现观察」，不是业务真值）；
- `audit_test_module.py` 默认把测试仓定位为 AI 仓的同级目录 `test-league-platform`。
- 两个目录名都含 `test-league-platform`，全仓搜索时注意区分。

### 1.2 AI 仓目录地图

```text
tests/test-league-platform-ai/
├── global/
│   ├── project-context.md              # 业务背景、四层数据模型、迭代基线（业务入口）
│   ├── workflow-and-collaboration.md   # 本文（工程 / 流程入口）
│   └── source-materials/
│       ├── 必读-测试点编写规范.md
│       ├── 必读-需求包标记符号说明.md
│       ├── 必读-需求文档版本管理规则.md
│       ├── current-requirement/        # 当前轮次 PRD + PBL CSV + attachments/
│       ├── history-requirements/       # 历史轮次 PRD（新版到来时旧版移到这里）
│       ├── test-plan/                  # 历次冲刺测试方案
│       ├── template/                   # 功能测试用例-模板.xlsx、测试方案模板.md
│       ├── test-cases/                 # functional- / script-test-cases/
│       ├── analysis-docs/              # 全局架构报告、ER 图、追溯矩阵、接口测试框架设计
│       ├── api-docs/                   # Vegas2.0 接口错误码；league-api-definition/（嵌套仓库，只 pull）
│       ├── automation-contracts/       # 历史接口契约资料（供旧接口复用回顾）
│       └── database-docs/              # 数据库设计文档与历史 DDL 快照归档；database.toml（不入仓）
├── modules/MOD-xx-.../                 # 按模块组织的全部产物（见 §3）
├── test-cases/                         # 功能用例 Excel 的全局汇总
├── .codex/skills/                      # 全部 Skill（见 §2）
├── .claude/skills/                     # 仅同步了 4 个 OpenSpec skill
└── tools/
    ├── db_schema/                      # 实库只读元数据/字典 CLI（db_inspect.py，缓存于 .cache/db-schema/）
    └── dingtalk_wiki/                  # 钉钉知识库按需抓取工具
```

- **所有 Skill 都在 `.codex/skills/`**。在 Claude Code 里使用时直接读取 `.codex/skills/<name>/SKILL.md` 并照做，不要去找 `.claude/skills/`。
- `.codex/skills/league-platform-kb/`（知识库抓取）与 `tools/`、`.agents/` 是进行中的未入仓内容，不是本流程的必需项。

---

## 2. Skill 全景

### 2.1 两条并存的链

**链 A · 功能测试链**（产出：评审用测试点 + 10 列功能用例 Excel）

| Skill | 产物 | 要点 |
|---|---|---|
| `module-directory-generator` | `modules/MOD-xx-.../` 目录树 | 源文档章节是唯一命名依据；先出计划，确认后才创建；只建目录不建文件 |
| `requirement-document-splitter` | 各模块 `00-module-requirement-pack.md` | Markdown 按原始行切片，不改字；`inspect → plan → split → validate` |
| `module-requirement-preanalysis` | `preanalysis/`：`01-context-pack.md`、`02-sentence-test-point-map.md`（RSU 映射）、`03-clarification-questions.md`、`context-cards/FC-*`、`data-closures/DC-*`、`preanalysis-manifest.json` | 不改写需求原文；`validate_preanalysis.py` 强校验 |
| `rsu-test-point-generation` | `test-points/` 模块测试点 | 父 Runner + 零工具 Worker；一候选一 TP；只以需求/已确认规则为边界 |
| `tp-test-case-generation` | `test-cases/` 用例 Markdown | SQL 一次规划、简单 TP 批量、复杂 TP 隔离 |
| `testcase-excel-converter` / `sql-md-merger` / `tp-test-plan-conversion` | Excel / SQL 汇总 / 方案片段 | 纯格式转换，不改内容 |

**链 B · 接口测试四件套**（当前主力，产出：单接口分析 → 方案 → 设计 → 测试仓脚本）

| 顺序 | Skill | 产物（都在 `modules/<模块>/interfaces/API-xxx-<slug>/`） | 职责边界 |
|---|---|---|---|
| 1 | `api-interface-analysis` | `interface-analysis.md`、`clarification-questions.md`、可选 `data-closures/ADC-*` | 只定业务基线；不写测试点/SQL/代码 |
| 2 | `api-test-plan` | `api-test-plan.md`（单接口工程级规格真值：四列详版 + 追溯锚点） | 测什么；面向 `api-test-automation-design` 保持高精度；需求行为逐项标去向 |
| 2.5（可选） | `module-test-plan-delivery` | `modules/<模块>/test-plan/接口测试方案-<模块名>.md` | 模块级评审交付投影器：汇聚 `interfaces/API-*/api-test-plan.md`（单接口新增亦累加维护在同一模块文档），按《测试方案模板.md》降噪去重，零内部代号 |
| 3 | `api-test-automation-design` | `api-query-oracle.sql`、`api-test-automation-plan.md` | 独立 SQL oracle + 极简实施方案；状态 `awaiting-review` |
| 4 | `api-test-implementation` | **写到测试仓**：`data/init/*.xlsx`、`conftest.py`、`接口测试用例_*.xlsx`、`test_*.py` | 落地 + `audit_test_module.py` 门禁 + 双轮串行 pytest |

**每一步交付后停下等用户审核，不自动串到下一步。** 方案文档里的「分析 `ready`」不等于方案已审核，「方案完成」不等于允许写库或编码。

**收尾 · 功能残余**：模块接口全部完成后，

| Skill | 产物（`modules/<模块>/functional-test/`） | 要点 |
|---|---|---|
| `functional-residual-test-point` | `01-迭代深度分析报告.md`（内部底稿）、`module-test-points/01-迭代测试点.md`（对外评审） | 以 RSU 为分母逐句对账；剥离接口已覆盖的纯后端逻辑；对外文档不得出现 `类别 A/B/C`、`RSU-`、`API-`、`Q-` 等内部代号 |
| `functional-residual-test-case` | `module-test-cases/测试用例-<模块>-第N轮冲刺.xlsx` + 同步到 `test-cases/` | `xlsxwriter` 生成，标准 10 列；测试点与用例默认 1:1 |

### 2.2 接口测试的关键原则

- **证据优先级**：当前需求与用户确认 > 当前 OpenAPI > DDL/业务 SQL > 历史参考 > 实现代码。实现代码只用于「实现观察」和发现差异，**不因存在就提升为需求**。
- **框架限制不能删需求**：API 可观察但当前框架不支持的测试点，保留并登记扩展/阻塞；只有行为本身无法从请求/响应/副作用观察时才归功能测试。
- **只登记真实执行证据**：`pytest --collect-only`、语法通过、Workbook 解析成功都不算接口覆盖。
- **网关鉴权收敛**：`1002`（未登录）/ `1005`（无权限）统一归鉴权/权限专项，常规业务接口不写，Excel 账号三列默认留空。
- **非业务健壮性收敛**：框架级参数类型错配（`'abc'`/`'1.5'`）、整型位数溢出（`int32`/`int64` 溢出触发 `code=400`）、0 字节空 body、畸形 JSON 语法、非契约未知查询参数及独立 DTO 伪造不存在的服务端字段等非业务健壮性测试点，常规业务接口默认不再编写（仅保留业务必填缺失/`null`/空串/纯空格、合法类型下的业务非法值、业务长度上限与跨字段业务规则）；历史遗留非业务健壮性用例在主 Sheet `跳过` 列填 `跳过` 停用。
- **目录命名**：`interfaces/API-<ID>-<verb>-<object>/`，查询统一 `get-`，写入用 `save-`/`update-`/`delete-`/`confirm-` 等；不照搬 `operationId` 或数据库字段名。
- **模块级 `interface-analysis/` 目录已废弃**（2026-12-01 删除最后一个实例 MOD-06-03）：接口清单直接枚举 `interfaces/API-*/`，不再新建模块级接口总览。

---

## 3. 模块目录结构

```text
modules/MOD-xx-<一级模块>/MOD-xx-yy-<二级模块>/
├── MOD-xx-yy-zz-<子模块>/00-module-requirement-pack.md   # 需求包（splitter 写入）
├── preanalysis/                     # 模块级前置分析（链 A，供链 B 复用）
│   ├── preanalysis-manifest.json    #   schema preanalysis/v1，下游的唯一机器接口
│   ├── 00 / 01 / 02 / 03-*.md       #   需求包汇聚 / Context Pack / RSU 映射 / 问题清单
│   ├── context-cards/FC-00x-*.md    #   跨 RSU 的功能链路卡
│   └── data-closures/DC-00x-*.md    #   最小可复用数据路径闭包
├── reference-analysis/              # 可选：历史资料复用回顾
├── interfaces/                      # 链 B：一个接口一个目录（见 §2.1）
├── test-plan/                       # 模块级评审交付版测试方案（module-test-plan-delivery 投影产出）
└── functional-test/                 # 功能残余阶段产物
```

**ID 体系**：`RSU-xxx`（原文需求单元）· `Q-xxx`（澄清问题；模块级与接口级各自编号，模块级不重复登记）· `FC-xxx` / `AFC-xxx`（模块级 / 接口级 Context Card）· `DC-xxx` / `ADC-xxx`（模块级 / 接口级 Data Closure）· `API-xxx`（模块内接口编号）。

---

## 4. 测试工程约束（链 B 实施阶段）

规则来源：测试仓 `AGENTS.md`、`docs/测试工程/代码编写规则.md`（主执行规则）、`测试脚本开发规范.md`、`测试代码知识图谱.md`。以下是要点，冲突时以测试仓文档为准。

### 4.1 执行链

```text
Excel ──api_test_data()──▶ test_<api>(client, <base_fixture>, case_dict: CaseDict)
                              └─ client.test(case_dict, eval(case_dict['处理数据'] or 'None'))
                                   ① next(generator)     ← yield 前：准备参数 / 造数 / 组动态预期
                                   ② login()/logout()    ← 按 Excel 是否登录/用户名/密码
                                   ③ 发 HTTP 请求
                                   ④ generator.send(actual) ← yield 后：落库核验 / finally 还原
                                   ⑤ HTTP 状态码 + verify_response(json_tools.diff 全量 JSON 比对)
```

- **时序陷阱**：`next(generator)` 早于 `login()`，所以 `yield` 前读 `data_bff.username` 可能是 `None` 或上一个账号；需要当前账号时用 `case_dict.get('用户名') or DataBff.login.__defaults__[0]`。
- `generator.send` 早于 JSON 比对：动态预期在 `yield` 前写入 `case_dict['预期']['data']` 即可被框架比对。
- `test_<api>` 入口**严格 1 行**（docstring 之外）：禁止 `try/finally`、`.login()`、DB 写操作。
- 业务处理函数首参必须是 `case_dict: CaseDict`；只有发第二次请求或读 `.username` 时才声明 `data_bff: DataBff`。

### 4.2 结构上限（`audit_test_module.py` 强制）

| 接口类型 | 判定 | 顶层函数 | 逻辑行数 | 处理函数名 | 典型结构 |
|---|---|---|---|---|---|
| `query` | 只有 GET | ≤ 5 | ≤ 160 | ≤ 4 | `assert_x_get` / `assert_x_repeat` / `assert_x_read_only` + `test_` |
| `write`（W1） | 有写方法且有 `data/init` 基线 | ≤ 4 | ≤ 115 | ≤ 3 | `assert_x_<action>` / `set_param` / `assert_x_repeat` + `test_` |
| `write_insert`（W2） | 有写方法、无基线 | ≤ 14 | ≤ 230 | ≤ 11 | `add_success` / `add_fail` + 唯一键冲突变体 |

禁用项：`_` 私有函数、`pytest.skip()`、并发模块与独立 `httpx.Client`、分号压行、Python `sorted(key=)`、>10 键字面量字典、从实际响应回填 `预期['message']`、`yield` 后手写 `assert actual['code'] == 0`、标量子查询 / `COALESCE` / `NULLIF` / `JSON_OBJECT` / `REGEXP`、顶层 `*_SQL` 常量内嵌 `WHERE`/`ORDER BY`/`LIMIT`、未格式化的超长 SQL。

### 4.3 动态预期写法

- 主干 SQL 平铺，`SELECT col AS camelCase` 直接产出驼峰字段；条件用 `match-case` 拼 `where_sql`，排序 100% 交给 MySQL `ORDER BY`。
- 一对多子表在 `for r in rows:` 里用 `DB_CONN.count/get_one/get_asdict` 短查询回填；辅助列用 `r.pop()` 消费。
- 中文描述优先 `LEFT JOIN toto_dict`，不在 Python 维护映射。
- 静态错误文案直接写 Excel `预期|json`。

### 4.4 数据准备与清理

- **三选一**：现有业务创建函数 / 专用 `data/init` Workbook / 单用例少量直接造数；编码前必须先决策（`代码编写规则.md` §2.1）。
- **`data/init/<模块>基础数据.xlsx`**：Sheet 名 = 表名，Sheet 顺序 = 插入顺序，首列 = 清理键，第 1 行字段名（可带 `|int` 等类型），第 2 行说明，第 3 行起真实值；数值型清理键必须使用负数或 `>= 10_000_000` 的独占高位号段（严禁使用低位业务 ID）。
- **`WorkbookDataset` fixture**（`package`/`module` 级，统一复用 `common/workbook.py`，仅 2 行 `with WorkbookDataset('<模块>基础数据.xlsx') as data: yield data`）：内置构造期清理键与低位 ID 防护、MySQL 原生 `GET_LOCK` 并发锁（进程中断自动释放）、前置逆序清残留、成功后再登记与容错逆序清理。禁止在 fixture 里手写插删循环、造账号、改权限、写表映射或业务分支。
- **单用例修改**在 generator 的 `try…finally` 内用 `DB_CONN.update` 精确还原基线行。
- **账号**：根 `conftest.py` 的 `prepare_account()` **默认是注释状态**（初始化一次后手动注释，测试环境不需要每次运行 —— 用户有意为之）。当前依赖环境已有账号；换环境或新增权限点未入库时需手动取消注释跑一次。
- **Excel 用例 Workbook**：3 Sheet（`接口路径` / `<接口名>` / `<接口名>-参数`）；参数 Sheet 表头只放真实参数名，行数与主 Sheet 一致；若有全空参数行，最右侧加一列表头留空的编号列（规避 `Excel.__get_data` 空行截断）。写入只能用 `xlsxwriter`。

### 4.5 验证门禁

1. `git status --short`（保留用户已有改动）→ 读规则链与 2～3 个最相似实现；
2. `py_compile`；
3. Excel 三重读回（Microsoft Excel 实际打开 → `pylightxl/Excel` → `api_test_data()`）；
4. `audit_test_module.py`（见 §5.2，必须 `AUDIT PASSED`）；
5. `pytest --collect-only`；
6. 连续两轮串行 `pytest -v` + 代表性 `-k` 单条；
7. 跑后查目标表零残留、`git diff` 无临时脚本；
8. 按 `代码编写规则.md` §10.1 输出规范审核结论。

失败必须归类为「测试代码 / 前置数据 / 环境 / 接口缺陷」，不得为通过而改正确预期。

---

## 5. 常用命令

全部在 **AI 仓根目录**运行（PowerShell）。路径均为相对路径，不依赖机器绝对路径。

### 5.1 前置分析校验

```powershell
python .codex/skills/module-requirement-preanalysis/scripts/validate_preanalysis.py "modules/<模块路径>/preanalysis" --require-canonical-layout
```

### 5.2 实施阶段 AST 审计（`--repo-root` 默认自动推导为同级 `test-league-platform`）

```powershell
$SkillDir = ".codex/skills/api-test-implementation"
python "$SkillDir/scripts/audit_test_module.py" `
  --test-file "../test-league-platform/testsuites/<svc>/<模块>/test_<api>.py" `
  --case-xlsx "../test-league-platform/data/<svc>/接口测试用例_<接口>.xlsx" `
  --init-xlsx "../test-league-platform/data/init/<模块>基础数据.xlsx" `
  --api-type auto
```

### 5.3 执行测试（在测试仓根目录）

```powershell
python -m pytest testsuites/data-bff/<模块>/test_<api>.py --collect-only
python -m pytest testsuites/data-bff/<模块>/test_<api>.py -v          # 串行，连续两轮
python -m pytest testsuites/data-bff/<模块>/test_<api>.py -v -k "<用例名片段>"
```

### 5.4 工作区检查

```powershell
git -C ../.. status --short                               # 父仓
git -C ../test-league-platform status --short --branch    # 测试仓
git status --short --branch                               # AI 仓
```

### 5.5 实库表结构与字典查询（停用人工导出时间戳 `.sql`）

```powershell
python -X utf8 tools/db_schema/db_inspect.py list sporttery
python -X utf8 tools/db_schema/db_inspect.py show r_sporttery_basic_data m_competition
python -X utf8 tools/db_schema/db_inspect.py diff r_sporttery_basic_data
python -X utf8 tools/db_schema/db_inspect.py dict league_sport_id
```

---

## 6. 当前进展 ⚠ 易变

### 6.1 模块进度（2026-12-01）

| 模块 | 链 A 前置分析 | 链 B 接口 | 测试仓落地 |
|---|---|---|---|
| `MOD-06-03 竞彩赛程监控` | ✅（RSU-001～016，2 个子模块） | ✅ API-001～005 五件套齐全；⚠ 删除备注接口在 AI 仓无设计产物 | ✅ 6 个脚本 284 例；⚠ 3 处预期口径与设计文档冲突待确认（见 §6.3） |
| `MOD-07-02 告警管理` | ✅（RSU-001～027，6 个子模块） | ✅ API-001 修改详情、API-002 告警列表 | ✅ 2 个脚本 117 例 |
| `MOD-05-07 草稿管理列表页`、`MOD-06-01-03 赛果审核`、`MOD-11-01-07 新建赛季`、`MOD-11-01-09 关联球队`、`MOD-11-02-05 匹配球队` | 部分（仅有测试点/用例） | — | — |
| `MOD-13 操作日志`、`MOD-15 系统权限` | 仅有迭代分析报告 + 测试点/用例 | — | — |

**下一步候选**：`MOD-07-02` 剩余接口（告警核实、异常确认、备注）走链 B。

### 6.2 测试仓已落地的 Skill 驱动模块

| 模块目录 | 脚本 | 用例数 | 基线 Workbook |
|---|---|---|---|
| `testsuites/data-bff/alert_management/` | `test_update_monitor_attribution_desc.py` | 36 | `data/init/告警管理基础数据.xlsx`（11 表） |
| | `test_get_alert_list.py` | 81 | 同上 |
| `testsuites/data-bff/sporttery_match_monitoring/` | `test_get_sporttery_match_monitor.py` | 150 | `data/init/竞彩赛程监控基础数据.xlsx`（18 表） |
| | `test_get_sporttery_match_live.py` | 49 | 同上 |
| | `test_get_match_events.py` | 24 | 同上 |
| | `test_get_sporttery_match_remarks.py` | 26 | 同上 |
| | `test_save_sporttery_match_remark.py` | 25 | 同上 |
| | `test_delete_sporttery_match_remark.py` | 10 | 同上 |

### 6.3 环境与已知注意事项

- **测试环境** ⚠：库 `test2_newgoal`（`192.168.22.218:3306`），BFF `http://test-newgoal2-192-168-22-218.nip.io:30023/`，默认全权限账号取 `apis/_data_bff.py` 的 `DataBff.login()` 默认参数（密码不写入任何文档/产物）。
- **测试仓工作区常有用户的本地改动** ⚠（环境切换的 `settings.py`、`apis/_data_bff.py`、`.gitignore`）：动手前先 `git status --short`，不要回退、不要顺手提交。
- **`MOD-06-03` 自动化方案已对账（2026-12-01）**：五份 `API-00x/api-test-automation-plan.md` 文末各有「2026-12-01 对账」一节，写明测试仓当前实现、与设计稿的差异和已落盘的执行证据；正文各节仍是 2026-11 的设计稿与逐日记录，**看现状直接读文末对账节**。原「实施记录停在 11-04」的问题已处理。
- **`MOD-06-03` 有 3 处预期口径冲突待用户确认**（脚本/用例与已确认的设计口径不一致，相关用例的「通过」不能计入原口径的覆盖）：① API-001 完场是否返回直播对象（Q-009「完场也返回」 vs 用例「仅比赛中 1100～1103 返回」）；② API-002 空集合是 `[]`（模块 Q-003）还是 `null`（脚本现行）；③ API-005 Emoji 长度按用户感知字符（Q-001）还是 UTF-16 代码单元（用例现行）。另有 API-003 标题取 `event_name` 还是 `reason_title` 待确认。逐项见各对账节「仍待处理」。
- **`MOD-06-03` 未覆盖的测试点**：API-001 TP 74/77（blocked）、TP 78（跳过）；API-002 TP 30（跳过，`team=NULL` 返回 `code=31`）；API-004 TP 20/21（用例已删）；API-005 TP 26（用例已删）。
- **删除备注接口（`DELETE /sporttery/match-monitor/remark`）**：测试仓有 `test_delete_sporttery_match_remark.py`（10 例），AI 仓没有对应的分析/方案/设计（`interfaces/` 只有 API-001～005）；该脚本 AST 审计不过（`restore` 开关参数、参数表因空行被截断只读到 6/10 行）。需要纳入链 B 时从 `api-interface-analysis` 起补齐。
- **`MOD-06-03` 前置分析校验**：2026-12-01 已把 `02-sentence-test-point-map.md` 按 `#### MOD-06-03-01-比赛列表` / `#### MOD-06-03-02-备注` 分段，`validate_preanalysis.py --require-canonical-layout` 结果 `errors=0, warnings=0, submodules=2`；`rsu-test-point-generation --submodule` 现在可用（完整目录名 / `MOD-06-03-01` / `比赛列表` 三种写法都能命中）。
- **需求版本位置**：第 13 轮 PRD 与 PBL 已归档到 `global/source-materials/history-requirements/`，`current-requirement/` 现为第 15 轮 PRD（未做版本核对与增量影响评估）。现有模块产物的依据版本仍是第 13 轮，模块内「当前 PRD」链接一律指向归档位置。
- **全仓已有的历史断链**：约 36 处，多为 `OPTIMIZATION-HISTORY.md` 指向已删除的旧项目模块、模板示例链接、`file:///` 本地图片链接。不是本次引入，也不影响流程。
- **`prepare_account()` 未接线**：见 §4.4，有意为之。
- 父仓 `.claude/settings.json` 的 `claudeMdExcludes` 排除了 `tests/test-league-platform/**`，所以在父仓根打开会话时**不会自动加载测试仓的 `AGENTS.md`**，需要显式读取。
- 父仓 CLAUDE.md 提到的 `graphify query`：`graphify-out/` 当前不存在，规则暂不适用。

---

## 7. 新会话接手清单

1. 读本文 + [`project-context.md`](./project-context.md)。
2. 明确任务类型：
   - **新模块**：链 A（目录 → 拆分 → 前置分析）→ 链 B；
   - **新接口**：从 `api-interface-analysis` 开始，用户指定模块 + API 路径/方法；
   - **已有接口迭代**：读对应 `interfaces/API-xxx/` 的分析与问题单，沿用已确认口径，按 ⭐ > ✅ > 删除线识别变更；
   - **落地实施**：读对应 `api-test-automation-plan.md`，确认已审核，再进入测试仓。
   - **已有接口的迭代/补测**：先读该接口 `api-test-automation-plan.md` 文末的「对账」节（若有），确认已知差异与未覆盖测试点，再动脚本或用例。
3. 按对应 `.codex/skills/<name>/SKILL.md` 执行；每步交付后**停下等审核**。
4. 涉及测试仓时：先 `git status --short`，读 `AGENTS.md` 与 `代码编写规则.md`，找 2～3 个最相似实现（优先 `alert_management/` 与 `sporttery_match_monitoring/`）。
5. 涉及 DB schema 或跨子模块/跨包改动：先进入 plan 模式并落盘计划（父仓 CLAUDE.md 要求）。
6. 凭据、Token、账号密码一律不写入文档、Excel 参数 Sheet 之外的产物或日志。
