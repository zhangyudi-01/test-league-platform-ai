# 竞彩赛事管理 Context Pack

## 目标

为基础信息管理下 PBL-632 建立可溯源的功能与数据基线，区分 PRD 可验收行为、静态实现、环境验证及尚未确认的 UI/数据口径。

后续逐 `RSU-ID` 生成测试点时，`SRC-GLOBAL` 全文、`SRC-MOD` 全文、本文件中的模块逻辑基线和当前 `RSU-ID` 映射行是固定输入。

## 资源索引

| 资源 ID | 可点击文件 | 用途 |
| --- | --- | --- |
| SRC-MOD | [父模块聚合原文；固定输入](<00-module-requirement-pack.md>) | 父模块聚合原文；固定输入 |
| SRC-GLOBAL | [全局背景、§1.4 资料索引及 §3.2；固定输入](<../../../../global/project-context.md>) | 全局背景、§1.4 资料索引及 §3.2；固定输入 |
| CTX | [模块逻辑及已知边界；固定输入](<01-context-pack.md>) | 模块逻辑及已知边界；固定输入 |
| RSU-INDEX | [映射与覆盖](<02-sentence-test-point-map.md>) | 映射与覆盖 |
| Q-INDEX | [普通问题及确认状态](<03-clarification-questions.md>) | 普通问题及确认状态 |
| FC-INDEX | [复用功能上下文索引](<context-cards/README.md>) | 复用功能上下文索引 |
| DC-INDEX | [最小业务数据路径索引](<data-closures/README.md>) | 最小业务数据路径索引 |
| SRC-SUB-01 | [赛事列表逐字原文；第13轮 L5534–5561](<../MOD-11-03-01-赛事列表/00-module-requirement-pack.md>) | 赛事列表逐字原文；第13轮 L5534–5561 |
| SRC-SUB-02 | [匹配赛事逐字原文；第13轮 L5562–5610](<../MOD-11-03-02-匹配赛事/00-module-requirement-pack.md>) | 匹配赛事逐字原文；第13轮 L5562–5610 |
| SRC-PRD-13 | [本模块切片对应全文；通用需求、PBL-639 交界](<../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-13轮冲刺.md>) | 本模块切片对应全文；通用需求、PBL-639 交界 |
| SRC-PRD-15 | [现行目录 PRD；只比较同名章节和共享口径，不迁移本模块](<../../../../global/source-materials/current-requirement/竞猜赛事运营系统需求PRD文档-15轮冲刺.md>) | 现行目录 PRD；只比较同名章节和共享口径，不迁移本模块 |
| SRC-PBL-13 | [PBL-632 验收目标；PBL-639 范围边界](<../../../../global/source-materials/history-requirements/赛事运营系统第十三轮冲刺-PBL研发需求.csv>) | PBL-632 验收目标；PBL-639 范围边界 |
| SRC-MARK | [符号生效规则](<../../../../global/source-materials/必读-需求包标记符号说明.md>) | 符号生效规则 |
| SRC-VERSION | [版本及归档边界](<../../../../global/source-materials/必读-需求文档版本管理规则.md>) | 版本及归档边界 |
| SRC-WORKFLOW | [双仓、阶段、产物边界](<../../../../global/workflow-and-collaboration.md>) | 双仓、阶段、产物边界 |
| SRC-DESIGN | [§2–6，产品对照与设计意图，非实测](<../../../../global/source-materials/api-docs/竞彩管理详细设计文档.md>) | §2–6，产品对照与设计意图，非实测 |
| SRC-LEGACY-REF | [传统四接口、测试资产与既有防抖口径](<evidence/既有赛事匹配与按钮防抖参考.md>) | 仅作对照；不扩展当前需求，不作实测证据 |
| SRC-DB-SCHEMA | [足球/篮球来源基础表、关系/审计及权限摘要](<../../../../global/source-materials/database-docs/第十三轮冲刺竞彩抓取数据库设计和变更.md>) | 足球/篮球来源基础表、关系/审计及权限摘要 |
| SRC-DDL | [2026-10-26 schema 快照，不等于环境在线结构](<../../../../global/source-materials/database-docs/北单运营系统-test2_newgoal-202610261418.sql>) | 2026-10-26 schema 快照，不等于环境在线结构 |
| SRC-DB-LIVE | [实库实时表结构与字典核验工具（2026-12-02 核验 test2_newgoal）](<../../../../tools/db_schema/db_inspect.py>) | 实库实时字段、索引与字典核验入口 |
| SRC-CODE | [业务子仓 babc2a910 静态实现；非线上证据](<../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/service/sporttery/SportteryCompetitionService.java>) | 业务子仓 babc2a910 静态实现；非线上证据 |
| SRC-API | [后端现有接口方法/路径/参数/响应注释](<../../../../../../apps/league-platform/data-backend/src/main/java/com/league/backend/controller/sporttery/SportteryCompetitionController.java>) | 后端现有接口方法/路径/参数/响应注释 |
| SRC-BFF | [BFF 路由与权限/日志线索](<../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/controller/ProxyController.java>) | BFF 路由与权限/日志线索 |
| SRC-CANDIDATE-REPO | [候选 SQL 语义与过滤](<../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/MCompetitionRepository.java>) | 候选 SQL 语义与过滤 |
| SRC-MATCH-REPO | [标准化预览过滤及前后方向](<../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SMatchRepository.java>) | 标准化预览过滤及前后方向 |
| SRC-MODEL | [全平台附件；仅参考标准化比赛分层、状态](<../../../../global/source-materials/current-requirement/attachments/赛事服务大平台数据模型设计.md>) | 全平台附件；仅参考标准化比赛分层、状态 |
| SRC-RESULT | [全平台附件；赛果判定不进入本模块](<../../../../global/source-materials/current-requirement/attachments/根据赛事特点确定的比赛赛果.md>) | 全平台附件；赛果判定不进入本模块 |
| SRC-PRD-12 | [历史对照，不引入旧条款](<../../../../global/source-materials/history-requirements/竞猜赛事运营系统需求PRD文档-12轮冲刺.md>) | 历史对照，不引入旧条款 |
| FC-001 | [候选联动和页面状态](<context-cards/FC-001-候选联动和页面状态.md>) | 候选联动和页面状态 |
| FC-002 | [批量匹配和权限日志](<context-cards/FC-002-批量匹配和权限日志.md>) | 批量匹配和权限日志 |
| FC-003 | [双预览和比赛状态](<context-cards/FC-003-双预览和比赛状态.md>) | 双预览和比赛状态 |
| DC-001 | [赛事列表与来源匹配状态](<data-closures/DC-001-数据闭包.md>) | 赛事列表与来源匹配状态 |
| DC-002 | [候选并集与标准赛事投影](<data-closures/DC-002-候选并集与标准赛事投影.md>) | 候选并集与标准赛事投影 |
| DC-003 | [竞彩赛程预览](<data-closures/DC-003-竞彩赛程预览.md>) | 竞彩赛程预览 |
| DC-004 | [标准化比赛预览](<data-closures/DC-004-标准化比赛预览.md>) | 标准化比赛预览 |
| DC-005 | [批量写入及审计边界](<data-closures/DC-005-批量写入及审计边界.md>) | 批量写入及审计边界 |
| SRC-PROT-01 | [赛事列表原型目视记录及原图溯源](<evidence/原型-赛事列表.md>) | 赛事列表原型目视记录及原图溯源 |
| SRC-PROT-02 | [匹配页原型目视记录及原图溯源](<evidence/原型-匹配赛事.md>) | 匹配页原型目视记录及原图溯源 |
| SRC-REL-ENTITY | [现行 Java 关系实体（禁用 Envers 属实现偏差）](<../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/RSportteryBasicDataEntity.java>) | 现行 Java 关系实体（显式设置 `isAudited=false` 属偏离既有通用 `@Audited` 设计的实现偏差） |
| SRC-REL-REPO | [关联状态、已有关系和提交查重的查询谓词](<../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/RSportteryBasicDataRepository.java>) | 关联状态、已有关系和提交查重的查询谓词 |
| SRC-OPER-ENUM | [竞彩赛事匹配操作类型、模块、请求方法及路径](<../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/OperationTypeEnum.java>) | 竞彩赛事匹配操作类型、模块、请求方法及路径 |
| SRC-OPER-AOP | [用户操作记录切面；正常返回与抛异常证据](<../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/aop/OperationLogAspect.java>) | 用户操作记录切面；正常返回与抛异常证据 |
| SRC-WIDTH | [候选关键词宽度的源码实现](<../../../../../../apps/league-platform/common/src/main/java/com/league/common/Utils.java>) | 候选关键词宽度的源码实现 |
| SRC-FT-MATCH-REPO | [足球来源赛程窗口查询](<../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SportteryFootballMatchRepository.java>) | 足球来源赛程窗口查询 |
| SRC-BB-MATCH-REPO | [篮球来源赛程窗口查询](<../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SportteryBasketballMatchRepository.java>) | 篮球来源赛程窗口查询 |
| SRC-SHARED-13 | [第13轮共享条款原文切片；逐项追溯 PRD 行号](<evidence/第13轮PRD-适用共享条款.md>) | 第13轮共享条款原文切片；逐项追溯 PRD 行号 |

## 当前阶段边界

### In Scope

- 赛事列表检索、筛选重置和跳转；匹配页赛事摘要、来源赛程、标准候选、联动预览、选择和确认、当前关系批量新增、刷新和返回；关联的必填提示、一级比赛状态映射、防抖、非复杂页面性能上限，以及本模块权限和操作日志；不扩展整个 PBL-639 专项。

### Out of Scope

- 竞彩足球/篮球官网采集、调度、赔率和赛果；竞彩球队匹配、竞彩赛程监控、传统赛事管理；自动生成比赛级映射、关系解除/编辑；权限和操作日志专项的全矩阵；环境执行和后续测试点。

## 资料优先级

1. 当前模块需求 `SRC-MOD`。
2. 本次人工确认结论 `Q-INDEX`。
3. 当前需求全文和共享规则。
4. 经确认继续沿用的历史资料。
5. 当前需求引用的附件、API、数据库、配置和环境资料。
6. 项目全局上下文 `SRC-GLOBAL`。

## 模块在需求全文中的背景与定位

- 在「基础信息管理」下维护 Sporttery 来源赛事与数据中心标准化赛事的人工关联。上游竞彩足球/篮球采集提供来源数据；标准赛事和标准比赛来自平台。相关赛程/比赛用于核对，不自动勾选或建立比赛匹配，页面不修改来源赛事或标准赛事主数据。

- 本轮顺序阅读第13轮归档 PRD 正文 L1–6328（空行、Markdown 分隔线及图片链接目标不展开）；重点对账通用规则 L43–76、传统匹配 L4891–4941、本模块 L5532–5610、相关日志 L5888–5899/L5970、权限 L194/L6068–6074/L6237–6243/L6256–6299 和性能 L6324–6328。保持第13轮为模块事实源；第15轮仅作同名章节 L3397–3448 与适用共享条款对照，24 条编号业务内容一致，不宣称通读第15轮。沿用前次对两子包及父级聚合的字节比对和两个目标原型的目视记录（SRC-PROT-01/02）；无关章节的图、附件未逐个展开。

## 模块目标与能力

运营人员按运动项目、当前关系匹配状态与名称找到竞彩赛事；对照两侧不同数据域的预览，检索、确认并批量新增相同运动项目的标准赛事关系；维护成功之后回到可继续操作的同一匹配页，返回不附带新的写入。PBL-632 的查询、摘要/来源赛程、候选/标准比赛、匹配前校验和匹配成功目标均在 RSU 中有落点。

## 已确认的详细逻辑

### 主链路

```text
基础信息管理 → 竞彩赛事列表 → 筛选/查询 → 行内匹配（运动项目 + 竞彩联赛 ID）
  → 当前竞彩信息和相关来源赛程；标准候选（既有关系 ∪ 名称命中）
  → 点击候选行高亮并读标准比赛；勾选新增项（既有项锁定）
  → 确认弹窗 → 确认后提交本次新增项 → 校验当前关系 → 成功新增、刷新候选且留在同页／冲突提示且不写入
  → 返回之前查询结果所在列表；返回动作本身不修改已提交关系
```

### 逻辑说明

1. 主列表三项默认值为全部、全部、空；名称只查来源简称/全称，忽略英文大小写。查询符合条件且未删除的来源赛事，按更新时间倒序、分页。Q-001 已确认物理删除：列表从选定运动分表的现存联赛行出发，摘要也不由残留关系补出已删来源。重置只改筛选，不刷新结果。原型羽毛球、条数和页码仅是样例。
2. 匹配页左侧显示当前来源赛事四字段与该来源赛事前后各 5 场竞彩赛程。按 SRC-DESIGN §6.2，进入时加载来源赛程和候选（设计，不是前端实测）。候选默认当前竞彩简称，标准化简称/中文全称/英文名称模糊查询，忽略英文大小写；必填且不少于 2 个字符宽度。空值的通用页面文案为“赛事名称不能为空”，不以 API 文案替代；候选并集合并现存已匹配项与同运动名称命中项，按 ID 去重、已匹配置顶，不分页。重置恢复默认简称，不刷新已有结果。
3. 点击任一候选行高亮并切换该标准赛事比赛预览；按详细设计，预览并非勾选操作。两侧窗口分别按各自体系的赛事和比赛，不以前置比赛关联为前提。多选新增候选，已匹配项勾选锁定；没有新增项时【匹配】不可点（SRC-GLOBAL §3.2、SRC-DESIGN §6.2）。
4. 【匹配】先提示并逐项展示本次新选的标准赛事简称；确认后只提交新增目标。接口区分请求内重复与当前来源已有关系重复（后者提示“{赛事简称}已匹配”）；其他竞彩来源的关系不构成冲突。合法目标同运动，整批在来源行锁保护的事务中新增，不外推全库唯一性。成功后刷新同一匹配页，详细设计明确刷新候选；返回原查询结果所在列表、不另行写入或撤销已提交。
5. 共享 3 秒防抖按实际确认并发出匹配写请求的按钮验收：第一次有效确认后 3 秒内重复点击不应再发 POST（Q-011、SRC-LEGACY-REF）。不把打开确认框、取消、只读查询或第二次请求被后端查重拦截算作防抖。

## 已确认的理解边界

- 以竞彩 PBL-632 原文为业务基线；PRD 限定足球和篮球；原型羽毛球、数值、赛事名称和时间不作为验收依据。传统模块的供应商标签、单项/批量数据形态、取数细节和 PBL-633 的单选/占用冲突均不继承。已对照 `relations/beitai/competition`、`realtime/beitai/matchup`、`dimension/relations/competition`、`m-competition/detail` 的后端和可得测试资产（SRC-LEGACY-REF）。共通的是当前关系候选并集、两段近邻比赛、分层校验与按 ID 核对；不是只换表。传统从平台赛事选数据源候选，竞彩从来源联赛选平台标准赛事：关联锚点、候选 ID 域和写入边界不同。
- **当前后端实现差异**：竞彩候选是单关键词宽度校验及字面子串，不使用贝泰空格拆词、`checkStatus` 或贝泰 ID 降序；竞彩两段预览用各自 `match_time`、上海时钟、截点归后段并在截断前按 ID 稳定排序，不用贝泰复赛时间优先或截点归前段。当前头部摘要取来源数据与关系计算的状态，不使用传统详情的最新赛季、供应商匹配标志和缺失错误语义。旧测试的 SQL 与部分现行实现不完全一致；贝泰预览未找到本地精确路径绑定的专用自动化，纳米十场仅可对照验证方式。
- SRC-PRD-13 是已拆分的第13轮基线，即使现已位于归档目录；SRC-PRD-15 同名章节对照未发现影响 PBL-632 可见行为的变化，编号、格式、图片链接变化不构成升版。目标子章是 ✅ 更新项，未发现目标正文内的 ⭐ 覆盖或删除线替代。

## 领域契约边界

- 已知标准化状态按通用表映射为一级状态，值为“完场”而非原型“完赛”（SRC-MODEL L625 同证）。标准预览接口只取 `replace_id IS NULL` 的标准比赛，不能推广到左侧；对空/未识别状态码返回“未知状态”，不等于 UI 文案（Q-006）。
- 四类对象严格隔离：竞彩来源联赛、竞彩来源赛程、平台标准化赛事、平台标准化比赛。来源联赛 ID 分运动项且为 BIGINT；标准赛事 ID 为 INT。不得只用来源 ID 穿透足球/篮球分表；不使用 `r_basic_data` 的其他供应商关系。
- 竞彩来源“未删除”按 Q-001 物理删除，不假定级联清理。标准候选与 `m-competition/detail` 共用标准主表 `m_competition`：实体和 DDL 未见软删除或业务失效字段，传统【删除赛事】入口在 PRD L4802 已划除；现存标准行即有效候选，标准行缺失时旧关系不返回。写入接口强校验目标标准赛事与当前运动一致且普通编辑不改原运动；`listCandidates` 中 `findAllById` 未做二次 `sportId` 过滤仅属后端对人工脏库数据的防御性实现观察（Q-002 已核对收敛）。
- 本模块有查询/匹配两项权限，PBL-639 要求未授权功能隐藏、均无权限隐藏菜单，越权访问提示“无访问权限”。权限配置设计 148 对应四个 GET，149 对应匹配 POST；角色变更需重新登录（PRD L6068–6074、L6237–6243）。匹配操作日志与关系行的账号/时间分层：实际提交 POST 进入 BFF 代理后按成功/失败取证（0 字节空请求体等异常请求亦**预期**记录失败日志；当前后端切面未判空触发 NPE 导致漏写属已知实现偏差，不把取消或代理前拦截当作该链路日志）；关系写入**预期**同步向既有 `audit_r_sporttery_basic_data` 写入 `revtype=0` 的 Envers 审计修订（基于既有通用 `@Audited` 设计与实库审计表；当前实体设置 `isAudited=false` 且无 `@Version` 映射属已知实现偏差，详见 `API-005` §7.1.1）。
- 第13轮全文非功能性需求的复杂页面枚举不含本模块；适用非复杂功能页面响应时间不超过 2 秒，属全平台通用非功能兜底条款（Q-009 已收敛），不承接复杂页面的 500 场、5 秒条件。

## 原文、上下文和验证信息的边界

| 信息类型 | 保存位置 | 示例 |
|---|---|---|
| 需求原文单元 | `02-sentence-test-point-map.md` | `RSU-ID` 对应的来源文字 |
| 人工确认或范围结论 | `03-clarification-questions.md` | 时间基准、验证层级、排除范围 |
| 功能链路或既有契约 | `context-cards/` | 页面到外部系统链路、文件或接口契约 |
| 数据闭包 | `data-closures/`（适用时） | 表角色、连接/过滤、数据状态、查询和清理契约 |
| 执行环境准备 | `03-clarification-questions.md` | 环境地址、任务名称、账号权限 |

## 后续测试点生成输入规则

### 固定输入

1. `SRC-GLOBAL` 项目全局上下文全文。
2. `SRC-MOD` 当前模块需求全文。
3. `CTX` 中的模块背景、能力、已确认详细逻辑和理解边界。
4. 当前 `RSU-ID` 的完整映射行。

### 动态输入

1. 当前来源定位指向的实际内容。
2. 相关 `Q-ID` 的答案和状态。
3. 相关 `FC-ID` 和 `DC-ID` 的实际内容。
4. FC/DC 卡必须写全测试点阶段所需语义；卡内引用的 schema、SQL、API、代码或人工确认默认只作为追溯证据，由下游记录路径、用途和正文哈希。
5. 当前 RSU 需要的附件、配置、环境和跨 RSU 依赖。

只有当前 RSU 显式声明的资源加载正文；确需证据原文时，将聚焦资源 ID 直接写入 RSU 的“相关上下文”，不能依赖下游递归展开整份附件。

## 当前缺口

- 11 个 Q-ID 中 9 个已收敛（7 项 `answered`：Q-001/002/005/006/007/008/011，其中 Q-007 已于 2026-12-02 实库核验确认 `r_sporttery_basic_data` 仅有主键且来源联赛/赛程新增列均已补齐；2 项 `out-of-scope`：Q-004/009），仅余 Q-003（候选区选中计数适用性与锁定项统计边界）、Q-010（前端本地空值校验对齐与短默认简称首进页行为）。25 个 RSU 全部 `captured`，5 张 DC 全部 `test-point-ready`；共享选择计数条款（L45–47）保留覆盖缺口。`apps/league-ui` 本地未检出，前端微交互、环境时钟/样本、权限账号绑定与操作日志样本均在 `03-clarification-questions.md` 的 `## 执行准备项` 跟进。
