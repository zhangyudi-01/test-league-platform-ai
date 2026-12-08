# 竞彩赛事管理原文需求单元映射

## 定位

本文件保存“需求原文到原文单元”的无损映射，不是正式测试点、测试方案或测试用例。

- `RSU-ID` 表示 Requirement Source Unit，即原文需求单元。
- 先按语义完整契约拆分；来源编号、子规则、表格行或附件条款只是边界线索，不按标点、换行或最小编号项机械断句。
- `原文内容` 保持来源可见文字，不改写成断言，不提前生成测试点。
- `父级条件（原文）` 只放理解当前单元所需的最小条件/触发/状态/范围；可独立观察的父级动作或结果必须完整出现在某个 RSU 的 `原文内容` 中。
- 人工确认使用 `Q-ID`，功能链路和验证位置使用 `FC-ID`，数据闭包使用 `DC-ID`，不伪装成需求原文。

## 引用入口

| 资源 ID | 可点击文件 | 定位用途 |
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
| SRC-REL-ENTITY | [当前 Java 关系实体；仅账号/时间审计字段，不写 Envers 修订](<../../../../../../apps/league-platform/coredb-entity/src/main/java/com/league/coredb/entity/RSportteryBasicDataEntity.java>) | 当前 Java 关系实体；仅账号/时间审计字段，不写 Envers 修订 |
| SRC-REL-REPO | [关联状态、已有关系和提交查重的查询谓词](<../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/RSportteryBasicDataRepository.java>) | 关联状态、已有关系和提交查重的查询谓词 |
| SRC-OPER-ENUM | [竞彩赛事匹配操作类型、模块、请求方法及路径](<../../../../../../apps/league-platform/common/src/main/java/com/league/common/enums/OperationTypeEnum.java>) | 竞彩赛事匹配操作类型、模块、请求方法及路径 |
| SRC-OPER-AOP | [用户操作记录切面；正常返回与抛异常证据](<../../../../../../apps/league-platform/data-bff/src/main/java/com/league/bff/aop/OperationLogAspect.java>) | 用户操作记录切面；正常返回与抛异常证据 |
| SRC-WIDTH | [候选关键词宽度的源码实现](<../../../../../../apps/league-platform/common/src/main/java/com/league/common/Utils.java>) | 候选关键词宽度的源码实现 |
| SRC-FT-MATCH-REPO | [足球来源赛程窗口查询](<../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SportteryFootballMatchRepository.java>) | 足球来源赛程窗口查询 |
| SRC-BB-MATCH-REPO | [篮球来源赛程窗口查询](<../../../../../../apps/league-platform/coredb-repo/src/main/java/com/league/coredb/repository/SportteryBasketballMatchRepository.java>) | 篮球来源赛程窗口查询 |
| SRC-SHARED-13 | [第13轮共享条款原文切片；逐项追溯 PRD 行号](<evidence/第13轮PRD-适用共享条款.md>) | 第13轮共享条款原文切片；逐项追溯 PRD 行号 |

## 当前模块原文单元

### 原文结构与拆分决策

| 来源范围 | 语义角色 | 拆分处理 | 对应 RSU | 判定理由 |
| --- | --- | --- | --- | --- |
| SRC-PRD-13 > 基础信息管理／竞彩赛事管理标题与空行 L5532–5533 | structural-container | not-rsu | 无 | 模块标题只限定范围，不包含业务行为。 |
| SRC-SUB-01 > 赛事列表标题、PBL 索引和业务规则标题 L5534–5538、5544 | structural-container | not-rsu | 无 | 章节和需求追溯元信息。 |
| SRC-SUB-01 > 赛事列表／原型与图片 L5540–5542 | visual-placeholder | not-rsu | 无 | 原型已查看；列布局、查询与分页入口参考 FC-001，不将样例数据升级为契约。 |
| SRC-SUB-01 > 赛事列表／业务规则 1 父句 L5547 | structural-container | not-rsu | 无 | 不单独建 RSU；原句限定三个输入控件属于查询条件，随 RSU-001～RSU-003 保留在父级条件列。 |
| SRC-SUB-01 > 赛事列表／业务规则 1.1 运动项目（第13轮原文 L5549） | independent-contract | one-rsu | RSU-001 | 独立下拉项，包括范围与默认值。 |
| SRC-SUB-01 > 赛事列表／业务规则 1.2 匹配状态（第13轮原文 L5551） | independent-contract | one-rsu | RSU-002 | 本行只定义控件枚举和默认值；数据匹配状态与删除口径由 RSU-004/007 和 DC-001 承载。 |
| SRC-SUB-01 > 赛事列表／业务规则 1.3 赛事名称（第13轮原文 L5553） | independent-contract | one-rsu | RSU-003 | 保留两个名称字段、模糊查询与大小写口径。 |
| SRC-SUB-01 > 赛事列表／业务规则 2 结果集（第13轮原文 L5555） | composite-contract | one-rsu | RSU-004 | 同一结果集的过滤、排序与分页保持完整。 |
| SRC-SUB-01 > 赛事列表／业务规则 3 重置（第13轮原文 L5557） | independent-contract | one-rsu | RSU-005 | 条件恢复与不刷新为同一操作。 |
| SRC-SUB-01 > 赛事列表／业务规则 4 跳转（第13轮原文 L5559） | independent-contract | one-rsu | RSU-006 | 行操作跳转匹配页，保留与匹配页返回契约的联动。 |
| SRC-SUB-02 > 匹配赛事标题、PBL 索引和业务规则标题 L5562–5566、5573 | structural-container | not-rsu | 无 | 章节和需求追溯元信息。 |
| SRC-SUB-02 > 匹配赛事／原型和图片 L5568–5571 | visual-placeholder | not-rsu | 无 | 图片已查看；字段、双侧布局及状态样例见 FC-001/FC-003。 |
| SRC-SUB-02 > 匹配赛事／业务规则 1 当前赛事信息（第13轮原文 L5576） | composite-contract | one-rsu | RSU-007 | 展示行为与全部字段、状态枚举同属一个投影。 |
| SRC-SUB-02 > 匹配赛事／业务规则 2 相关竞彩赛程（第13轮原文 L5578） | independent-contract | one-rsu | RSU-008 | 来源、对象、时间窗口和次序不可拆。 |
| SRC-SUB-02 > 匹配赛事／业务规则 3 父句 L5580 | structural-container | not-rsu | 无 | 不单独建 RSU；原句限定输入框属于匹配区域，随 RSU-009 保留在父级条件列。 |
| SRC-SUB-02 > 匹配赛事／业务规则 3.1 名称输入（第13轮原文 L5582） | independent-contract | one-rsu | RSU-009 | 默认值、字段范围、比较方式、必填和宽度是一个输入契约。 |
| SRC-SUB-02 > 匹配赛事／业务规则 4 父句 L5584 | structural-container | not-rsu | 无 |「查询结果」仅给出对象范围，不包含独立行为；在 RSU-010 父级条件列保留。 |
| SRC-SUB-02 > 匹配赛事／业务规则 4.1–4.2 候选结果及字段（第13轮原文 L5586–5588；父句 L5584） | composite-contract | one-rsu | RSU-010 | 结果的合集、过滤、排序、不分页与标准化字段同属一个契约，两个子项保留在原文内容。 |
| SRC-SUB-02 > 匹配赛事／业务规则 4.2 结果字段片段 L5588 | field-fragment | not-rsu | RSU-010 | 字段定义从属于完整候选结果，不另生单元。 |
| SRC-SUB-02 > 匹配赛事／业务规则 5 重置（第13轮原文 L5590） | independent-contract | one-rsu | RSU-011 | 恢复默认简称却不刷新候选；与列表默认空不同。 |
| SRC-SUB-02 > 匹配赛事／业务规则 6 结果行高亮及标准化预览（第13轮原文 L5592） | composite-contract | one-rsu | RSU-012 | 同一个行点击的可见状态和预览联动；不与勾选等同。 |
| SRC-SUB-02 > 匹配赛事／业务规则 7–9 多选、锁定和提交门禁（第13轮原文 L5594–5598） | composite-contract | one-rsu | RSU-013 | 一起刻画可选、锁定和空选三类状态，避免旧匹配当成新添可选项。 |
| SRC-SUB-02 > 匹配赛事／业务规则 10 点击与确认弹窗（第13轮原文 L5600） | independent-contract | one-rsu | RSU-014 | 触发、提示原文、简称列表与依次展示共同构成确认契约。 |
| SRC-SUB-02 > 匹配赛事／业务规则 11 和 11.1 确认后校验（第13轮原文 L5602–5604） | composite-contract | one-rsu | RSU-015 | 父句包含确认触发和执行校验；随校验子项原文分行保留，并非无行为的对象标签。 |
| SRC-SUB-02 > 匹配赛事／业务规则 12 校验通过写入、刷新和停留（第13轮原文 L5606） | independent-contract | one-rsu | RSU-016 | 成功触发、写入、刷新和停留同属成功链路。 |
| SRC-SUB-02 > 匹配赛事／业务规则 13 返回（第13轮原文 L5608） | independent-contract | one-rsu | RSU-017 | 返回前一查询结果页面且不修改既有关系；不把返回等同撤销已提交。 |
| SRC-SHARED-13 > 通用需求／按钮防抖说明（第13轮原文 L61–63） | independent-contract | one-rsu | RSU-018 | 独立全局契约，适用于真正提交匹配的修改动作，不覆盖只读查询。 |
| SRC-SHARED-13 > 通用需求／列表页列表选择 L45–47 | unresolved | pending | 无 | 主列表无行勾选；通用选择计数的适用对象及锁定项是否计入仍待 Q-003。此缺口与候选勾选、确认提交规则分开。 |
| SRC-SHARED-13 > 系统权限／无权限菜单（第13轮原文 L6265） | independent-contract | one-rsu | RSU-019 | 权限隐藏为可独立观察的共享契约；PBL-639 专项矩阵仍不纳入。 |
| SRC-SHARED-13 > 非功能性需求／性能需求／非复杂功能页面（第13轮原文 L6328） | independent-contract | one-rsu | RSU-020 | 只纳入未列为复杂页面的本模块响应上限；复杂页面500场/5秒口径不适用。 |
| SRC-SHARED-13 > 通用需求／比赛状态映射说明／比赛状态表（第13轮原文 L67–76） | composite-contract | one-rsu | RSU-021 | 标准化复合状态 → 一级比赛状态是共享展示契约；右侧原型有此列，L78–91 的入稿/开售/开奖三表不适用。 |
| SRC-SHARED-13 > 登录／点击登录逻辑校验规则12（第13轮原文 L194） | independent-contract | one-rsu | RSU-022 | 登录后功能访问受角色权限限制，超权提示原文明确；不带入认证、令牌和会话全链。 |
| SRC-SHARED-13 > 系统权限／竞彩赛事管理 权限项（第13轮原文 L6287；父级 L6285） | composite-contract | one-rsu | RSU-023 | 系统权限表仅纳入本模块查询和匹配两个功能点；原表合并的一级菜单作为父级范围。 |
| SRC-SHARED-13 > 操作日志／竞彩赛事匹配（第13轮原文 L5970） | composite-contract | one-rsu | RSU-024 | 只纳入本模块日志事件、模块及对应操作，不纳入日志检索或其他功能矩阵。 |
| SRC-SHARED-13 > 通用需求／校验失败提示说明／必填项（第13轮原文 L53） | composite-contract | one-rsu | RSU-025 | 匹配区赛事名称必填；通用缺值文案和当前 API 文案不同，保留原文并区分 UI 验收与 API。 |

### RSU 映射

#### MOD-11-03-01-赛事列表

| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RSU-001 | 查询条件包括： | 运动项目，通过下拉框选择，包含全部、足球、篮球，默认为全部； | SRC-SUB-01 | 赛事列表／业务规则 1.1 运动项目（第13轮原文 L5549） | CTX、FC-001 | 无 | captured |
| RSU-002 | 查询条件包括： | 匹配状态，通过下拉框选择，包含，全部、未匹配、已匹配，默认为全部; | SRC-SUB-01 | 赛事列表／业务规则 1.2 匹配状态（第13轮原文 L5551） | CTX、FC-001 | 无 | captured |
| RSU-003 | 查询条件包括： | 赛事名称，输入框，默认为空，从赛事简称、赛事全称中查询，支持模糊查询，忽略英文大小写。 | SRC-SUB-01 | 赛事列表／业务规则 1.3 赛事名称（第13轮原文 L5553） | CTX、FC-001 | 无 | captured |
| RSU-004 | 无 | 查询结果为符合查询条件且未删除的竞彩赛事列表，按更新时间倒序排列，支持分页； | SRC-SUB-01 | 赛事列表／业务规则 2 结果集（第13轮原文 L5555） | CTX、FC-001、DC-001 | Q-001 | captured |
| RSU-005 | 无 | 点击“重置”按钮，则将查询条件重置为默认值，不刷新查询结果； | SRC-SUB-01 | 赛事列表／业务规则 3 重置（第13轮原文 L5557） | CTX、FC-001 | 无 | captured |
| RSU-006 | 无 | 点击【匹配】，跳转竞彩赛事匹配页面，详见后续章节。✅ | SRC-SUB-01 | 赛事列表／业务规则 4 跳转（第13轮原文 L5559） | CTX、FC-001 | 无 | captured |

#### MOD-11-03-02-匹配赛事

| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RSU-007 | 无 | 显示当前赛事的信息，包括：运动项目、赛事全称、赛事简称、匹配状态（包括已匹配和未匹配）； | SRC-SUB-02 | 匹配赛事／业务规则 1 当前赛事信息（第13轮原文 L5576） | CTX、FC-001、DC-001 | Q-001 | captured |
| RSU-008 | 无 | 显示当前赛事的相关赛程，即当前时间前后各 5 场该赛事的竞彩赛程信息，按开赛时间顺序排列； | SRC-SUB-02 | 匹配赛事／业务规则 2 相关竞彩赛程（第13轮原文 L5578） | CTX、FC-003、DC-003 | Q-005 | captured |
| RSU-009 | 匹配区域的查询条件包括： | 赛事名称，输入框，默认为当前赛事的赛事简称，从赛事简称、赛事全称、英文名称中查询，支持模糊查询，忽略英文大小写，必填，不少于 2 个字符宽度； | SRC-SUB-02 | 匹配赛事／业务规则 3.1 名称输入（第13轮原文 L5582） | CTX、FC-001 | 无 | captured |
| RSU-010 | 查询结果 | 为已匹配的赛事列表以及符合查询条件且未删除的当前运动项目下赛事列表的合集，按匹配状态和简称顺序排列，已匹配状态排序靠前，不分页；<br>赛事 ID、 赛事简称、赛事全称、英文名称均显示**标准化赛事**中的信息。 | SRC-SUB-02 | 匹配赛事／业务规则 4.1–4.2 候选结果及字段（第13轮原文 L5586–5588；父句 L5584） | CTX、FC-001、DC-002 | Q-002 | captured |
| RSU-011 | 无 | 点击“重置”按钮，则将查询条件重置为默认值，不刷新查询结果； | SRC-SUB-02 | 匹配赛事／业务规则 5 重置（第13轮原文 L5590） | CTX、FC-001 | 无 | captured |
| RSU-012 | 无 | 点击查询结果中的任一记录时，高亮显示该记录，并显示**标准化比赛**中的该赛事当前时间前后各 5 场比赛信息，按开赛时间顺序排列； | SRC-SUB-02 | 匹配赛事／业务规则 6 结果行高亮及标准化预览（第13轮原文 L5592） | CTX、FC-001、FC-003、DC-004 | Q-005、Q-006 | captured |
| RSU-013 | 无 | 可勾选赛事进行匹配，支持多选；<br>已匹配的赛事不可取消勾选；<br>未勾选任何选项时，不可点击“匹配”按钮； | SRC-SUB-02 | 匹配赛事／业务规则 7–9 多选、锁定和提交门禁（第13轮原文 L5594–5598） | CTX、FC-001、FC-002 | 无 | captured |
| RSU-014 | 无 | 点击“匹配”按钮，提示“是否确认与以下赛事进行匹配：{赛事简称}、{赛事简称}？”，依次显示所勾选的赛事信息； | SRC-SUB-02 | 匹配赛事／业务规则 10 点击与确认弹窗（第13轮原文 L5600） | CTX、FC-002 | 无 | captured |
| RSU-015 | 无 | 用户确认后，进行以下校验：<br>所选的赛事未与当前赛事匹配，否则提示“{赛事简称}已匹配”。 | SRC-SUB-02 | 匹配赛事／业务规则 11 和 11.1 确认后校验（第13轮原文 L5602–5604） | CTX、FC-002、DC-005 | Q-007 | captured |
| RSU-016 | 无 | 校验通过后，将相关赛事进行匹配，刷新并停留在当前页面； | SRC-SUB-02 | 匹配赛事／业务规则 12 校验通过写入、刷新和停留（第13轮原文 L5606） | CTX、FC-001、FC-002、DC-005 | Q-004、Q-007 | captured |
| RSU-017 | 无 | 点击“返回”按钮，则返回之前查询结果所在的赛事列表页，不修改匹配信息。✅ | SRC-SUB-02 | 匹配赛事／业务规则 13 返回（第13轮原文 L5608） | CTX、FC-001 | Q-004 | captured |

#### 共享规则

| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RSU-018 | 无 | 涉及修改数据的按钮，均设置 3s 防抖，防止用户连续点击造成重复提交等问题。 | SRC-SHARED-13 | 通用需求／按钮防抖说明（第13轮原文 L61–63） | CTX、FC-002 | Q-011 | captured |
| RSU-019 | 无 | 若模块、菜单未开启任何权限，整个菜单隐藏 | SRC-SHARED-13 | 系统权限／无权限菜单（第13轮原文 L6265） | CTX、FC-002 | 无 | captured |
| RSU-020 | 无 | 非复杂功能页面，响应时间不超过2s。 | SRC-SHARED-13 | 非功能性需求／性能需求／非复杂功能页面（第13轮原文 L6328） | CTX、FC-001 | Q-009 | captured |
| RSU-021 | 无 | &#124; **比赛状态** &#124; **标准化状态码** &#124;<br>&#124; --- &#124; --- &#124;<br>&#124; 未开赛 &#124; 未开赛(未入稿)<br>未开赛(已入稿)<br>未开赛(赛程已提交)<br>未开赛(已开售) &#124;<br>&#124; 比赛中 &#124; 比赛中(未入稿)<br>比赛中(已入稿)<br>比赛中(赛程已提交)<br>比赛中(已开售) &#124;<br>&#124; 完场 &#124; 完场(未入稿)<br>完场(已入稿)<br>完场(赛程已提交)<br>完场(已开售)<br>完场(赛果已提交)<br>完场(已开奖) &#124;<br>&#124; 推迟 &#124; 推迟(未入稿)<br>推迟(已入稿)<br>推迟(赛程已提交)<br>推迟(已开售)<br>推迟(赛果已提交)<br>推迟(已开奖) &#124;<br>&#124; 中断 &#124; 中断(未入稿)<br>中断(已入稿)<br>中断(赛程已提交)<br>中断(已开售)<br>中断(赛果已提交)<br>中断(已开奖) &#124;<br>&#124; 腰斩 &#124; 腰斩(未入稿)<br>腰斩(已入稿)<br>腰斩(赛程已提交)<br>腰斩(已开售)<br>腰斩(赛果已提交)<br>腰斩(已开奖) &#124;<br>&#124; 取消 &#124; 取消(未入稿)<br>取消(已入稿)<br>取消(赛程已提交)<br>取消(已开售)<br>取消(赛果已提交)<br>取消(已开奖) &#124;<br>&#124; 待定 &#124; 待定 &#124; | SRC-SHARED-13 | 通用需求／比赛状态映射说明／比赛状态表（第13轮原文 L67–76） | CTX、FC-003 | 无 | captured |
| RSU-022 | 无 | 用户登录成功后，只能查看和操作所分配角色权限范围内的功能，访问权限外的功能时，提示“无访问权限”； | SRC-SHARED-13 | 登录／点击登录逻辑校验规则12（第13轮原文 L194） | CTX、FC-002 | Q-008 | captured |
| RSU-023 | 基础信息管理 | ✅竞彩赛事管理✅ &#124; ✅查询；匹配✅ | SRC-SHARED-13 | 系统权限／竞彩赛事管理 权限项（第13轮原文 L6287；父级 L6285） | CTX、FC-002 | Q-008 | captured |
| RSU-024 | 无 | ✅基础信息管理✅ &#124; ✅竞彩赛事匹配✅ &#124; ✅竞彩赛事匹配页的匹配按钮✅ | SRC-SHARED-13 | 操作日志／竞彩赛事匹配（第13轮原文 L5970） | CTX、FC-002 | Q-008 | captured |
| RSU-025 | 无 | &#124; 必填项 &#124; 必填项非空 &#124; {字段名称}不能为空 &#124; | SRC-SHARED-13 | 通用需求／校验失败提示说明／必填项（第13轮原文 L53） | CTX、FC-001 | Q-010 | captured |

## 原文来源覆盖检查

| 原文来源范围 | 处理结果 | 对应 RSU/问题 | 说明 |
| --- | --- | --- | --- |
| SRC-PRD-13 > 基础信息管理／竞彩赛事管理标题与空行 L5532–5533 | not-rsu | 无 | structural-container；模块标题只限定范围，不包含业务行为。 |
| SRC-SUB-01 > 赛事列表标题、PBL 索引和业务规则标题 L5534–5538、5544 | not-rsu | 无 | structural-container；章节和需求追溯元信息。 |
| SRC-SUB-01 > 赛事列表／原型与图片 L5540–5542 | not-rsu | 无 | visual-placeholder；原型已查看；列布局、查询与分页入口参考 FC-001，不将样例数据升级为契约。 |
| SRC-SUB-01 > 赛事列表／业务规则 1 父句 L5547 | not-rsu | 无 | structural-container；原句不单独映射，作为查询条件的适用范围随 RSU-001～RSU-003 保留。 |
| SRC-SUB-01 > 赛事列表／业务规则 1.1 运动项目（第13轮原文 L5549） | mapped | RSU-001 | 已映射原文；独立下拉项，包括范围与默认值。 |
| SRC-SUB-01 > 赛事列表／业务规则 1.2 匹配状态（第13轮原文 L5551） | mapped | RSU-002 | 已保留控件枚举和默认值，不受删除数据口径缺口阻断。 |
| SRC-SUB-01 > 赛事列表／业务规则 1.3 赛事名称（第13轮原文 L5553） | mapped | RSU-003 | 已映射原文；保留两个名称字段、模糊查询与大小写口径。 |
| SRC-SUB-01 > 赛事列表／业务规则 2 结果集（第13轮原文 L5555） | mapped | RSU-004 | 已映射原文；Q-001 确认为物理删除，列表只从现存来源读取，不因旧关系显示已删行。 |
| SRC-SUB-01 > 赛事列表／业务规则 3 重置（第13轮原文 L5557） | mapped | RSU-005 | 已映射原文；条件恢复与不刷新为同一操作。 |
| SRC-SUB-01 > 赛事列表／业务规则 4 跳转（第13轮原文 L5559） | mapped | RSU-006 | 已映射原文；行操作跳转匹配页，保留与匹配页返回契约的联动。 |
| SRC-SUB-02 > 匹配赛事标题、PBL 索引和业务规则标题 L5562–5566、5573 | not-rsu | 无 | structural-container；章节和需求追溯元信息。 |
| SRC-SUB-02 > 匹配赛事／原型和图片 L5568–5571 | not-rsu | 无 | visual-placeholder；图片已查看；字段、双侧布局及状态样例见 FC-001/FC-003。 |
| SRC-SUB-02 > 匹配赛事／业务规则 1 当前赛事信息（第13轮原文 L5576） | mapped | RSU-007 | 已映射原文；来源摘要以现存来源为前提，Q-001 不把缺失摘要视作未匹配。 |
| SRC-SUB-02 > 匹配赛事／业务规则 2 相关竞彩赛程（第13轮原文 L5578） | mapped | RSU-008 | 已映射原文；来源、对象、时间窗口和次序不可拆。 |
| SRC-SUB-02 > 匹配赛事／业务规则 3 父句 L5580 | not-rsu | 无 | structural-container；原句不单独映射，作为匹配区域的适用范围随 RSU-009 保留。 |
| SRC-SUB-02 > 匹配赛事／业务规则 3.1 名称输入（第13轮原文 L5582） | mapped | RSU-009 | 已映射原文；默认值、字段范围、比较方式、必填和宽度是一个输入契约。 |
| SRC-SUB-02 > 匹配赛事／业务规则 4 父句 L5584 | not-rsu | 无 | structural-container；不单独映射，原句在 RSU-010 父级条件列保留。 |
| SRC-SUB-02 > 匹配赛事／业务规则 4.1–4.2 候选结果及字段（第13轮原文 L5586–5588；父句 L5584） | mapped | RSU-010 | 已映射原文；Q-002 已核对收敛：`m_competition` 无软删字段且传统删除入口已划除，正常候选与写入均限定当前运动现存行；旧异常脏数据无二次运动过滤仅为后端实现观察。 |
| SRC-SUB-02 > 匹配赛事／业务规则 4.2 结果字段片段 L5588 | not-rsu | RSU-010 | field-fragment；字段定义从属于完整候选结果，不另生单元。；归入 RSU-010 |
| SRC-SUB-02 > 匹配赛事／业务规则 5 重置（第13轮原文 L5590） | mapped | RSU-011 | 已映射原文；恢复默认简称却不刷新候选；与列表默认空不同。 |
| SRC-SUB-02 > 匹配赛事／业务规则 6 结果行高亮及标准化预览（第13轮原文 L5592） | mapped | RSU-012 | 已映射原文；窗口、现行置换过滤、已知状态映射及 API 兜底“未知状态”均已核实（Q-005/Q-006 已解答）；时钟/样本等留执行准备项。 |
| SRC-SUB-02 > 匹配赛事／业务规则 7–9 多选、锁定和提交门禁（第13轮原文 L5594–5598） | mapped | RSU-013 | 已映射原文；旧项锁定，没有本次新增勾选时禁用，候选计数不影响已知门禁。 |
| SRC-SUB-02 > 匹配赛事／业务规则 10 点击与确认弹窗（第13轮原文 L5600） | mapped | RSU-014 | 已映射原文；弹窗逐项展示本次新选简称，不依赖候选计数，不影响确认范围。 |
| SRC-SUB-02 > 匹配赛事／业务规则 11 和 11.1 确认后校验（第13轮原文 L5602–5604） | mapped | RSU-015 | 已映射原文；将确认动作与唯一校验子项一并保留，不把行为藏到父级条件列。 |
| SRC-SUB-02 > 匹配赛事／业务规则 12 校验通过写入、刷新和停留（第13轮原文 L5606） | mapped | RSU-016 | 已映射原文；确认新增成功后刷新候选、留在当前匹配页；辅助微交互细节已收敛至执行准备项（Q-004 out-of-scope）。 |
| SRC-SUB-02 > 匹配赛事／业务规则 13 返回（第13轮原文 L5608） | mapped | RSU-017 | 已映射原文；返回原查询结果且不修改关系；辅助页面状态保留细节已转执行准备项（Q-004 out-of-scope）。 |
| SRC-SHARED-13 > 通用需求／按钮防抖说明（第13轮原文 L61–63） | mapped | RSU-018 | 已映射原文；Q-011 按共享条款与既有做法解答，针对实际确认写入检查 3 秒内只发一次 POST。 |
| SRC-SHARED-13 > 通用需求／列表页列表选择 L45–47 | pending-context | Q-003 | 主列表无复选框不套用计数；只保留候选区是否适用计数及是否计入锁定项的缺口（Q-003），不阻断核心勾选/提交 RSU。 |
| SRC-PRD-13 > 通用需求／异常原因、V2 文件类型与提交目录 L93–133 | scope-excluded | 无 | 无异常表单、文件导入/提交或 FTP 契约。 |
| SRC-PRD-13 > 基础信息管理／赛事管理、球队管理、竞彩球队管理 L4767–5531、5611–5691 | scope-excluded | 无 | 兄弟模块不可套用；尤其不套用球队单选/不可匹配冲突与标准赛事通用默认排序。 |
| SRC-PRD-13 > 其余顶层独立业务章节 L1–42、134–4764（登录后权限 L194 已单独映射）、5692–5861、5862–6325（上述已登记的交界条款除外） | scope-excluded | 无 | 全文背景，不流入本次模块 RSU。 |
| SRC-PRD-15 > PBL-632 同章节 L3397–3448（边界以竞彩球队管理标题为准） | indexed-only | 无 | 对照业务可见正文；章节样式、空格、内层编号、签名图片链接转储差异不构成已确认行为变更。 |
| SRC-PBL-13 > PBL-632 原始条目和验收项 | indexed-only | 无 | 验证需求目标与能力完整性；不二次复制同一功能条款。 |
| SRC-PBL-13 > PBL-639 原始条目 | indexed-only | 无 | 交叉核对配置查询/匹配权限、未授权功能隐藏和非查询操作留痕；只保留本模块交界。 |
| SRC-PROT-01 > 主列表列头、筛选、操作、分页与样例 | indexed-only | 无 | 已目视读取；羽毛球例与 PRD 冲突，不进入运动项目枚举。 |
| SRC-PROT-02 > 当前赛事、左侧赛程、右侧候选与比赛、返回及匹配 | indexed-only | 无 | 已目视读取；样例赛事名、赛程、勾选状态不作为领域事实。 |
| SRC-DESIGN > §4–6 术语、关系、赛事管理和流程 | indexed-only | RSU-009、RSU-013、RSU-014、RSU-016 | §6.2 提供匹配首入加载、只选/提交新增项、成功刷新候选的设计根据；旧路由及唯一键示意不覆盖当前源码。 |
| SRC-LEGACY-REF > 贝泰赛事候选 GET /relations/beitai/competition | indexed-only | RSU-009、RSU-010 | 参考并集、去重、匹配状态；不继承贝泰关系状态、空格匹配/搜索字段或旧脚本判据。 |
| SRC-LEGACY-REF > 贝泰十场预览 GET /realtime/beitai/matchup | indexed-only | RSU-008、RSU-012、RSU-021 | 参考分段限量再合并；不继承复赛时间、相等边界、单足球或原始状态。纳米脚本仅为相邻证据。 |
| SRC-LEGACY-REF > 传统赛事匹配 POST /dimension/relations/competition | indexed-only | RSU-015、RSU-016 | 参考两类重复、单/多项及隔离校验，不继承供应商、关系键、状态写入或清理谓词。 |
| SRC-LEGACY-REF > 标准赛事详情 GET /m-competition/detail | indexed-only | RSU-004、RSU-007、RSU-010 | 参考按恰当 ID 取主档及查无的验证方法；不把标准赛事详情的字段或错误投给竞彩来源摘要。 |
| SRC-LEGACY-REF > 通用防抖的既有验收口径 | indexed-only | RSU-018 | 实际修改按钮的 3 秒内单次写请求；不是对竞彩前端的实测结果。 |
| SRC-DB-SCHEMA > 来源联赛、赛程、球队、关系、审计和权限 | indexed-only | 无 | 数据库设计依据；赔率、异常和球队匹配关系非本模块。 |
| SRC-DDL > m_competition、s_match、m_team、竞彩来源、关系及审计 DDL | indexed-only | 无 | 历史 schema 快照；仅作为字段、键证据。 |
| SRC-DB-LIVE > 竞彩来源联赛、赛程及关系表实时结构核验（2026-12-02） | indexed-only | Q-007 | 实库确认 `r_sporttery_basic_data` 无联合唯一索引，且来源联赛/赛程表已包含 `select_sort_order` 与 `pool_status`/`match_status`/`match_result_status` 列。 |
| SRC-CODE > 查询、两种预览和事务写入方法 | indexed-only | 无 | 静态实现，不代表部署通过。 |
| SRC-API > 竞彩赛事控制器五个操作 | indexed-only | 无 | 实现接口证据，不生成接口方案。 |
| SRC-BFF > BFF 路由及匹配 POST 日志入口 | indexed-only | 无 | 实现线索，不假定已开通。 |
| SRC-CANDIDATE-REPO > findSportteryCandidatesByName | indexed-only | 无 | LIKE 过滤与转义证据。 |
| SRC-MATCH-REPO > 标准赛程的两个 Top5 方法 | indexed-only | 无 | 实际比较条件和排序证据。 |
| SRC-GLOBAL > §1、§3.2、§3.5、§4、§5、§6 | indexed-only | 无 | 项目资料注册索引、模块背景、证据层及环境边界。 |
| SRC-MARK > 符号优先级 | indexed-only | 无 | 范围标记解释。 |
| SRC-VERSION > 替换与归档、版本核对原则 | indexed-only | 无 | 不自动升级本次切片。 |
| SRC-WORKFLOW > 功能链及双仓入口 | indexed-only | 无 | 只交付前置分析。 |
| SRC-DESIGN > §7–8 竞彩球队、赛程监控 | scope-excluded | 无 | 与本模块不同操作对象。 |
| SRC-DB-SCHEMA > 赔率、异常任务、备注、球队匹配和其他权限 DDL | scope-excluded | 无 | 不扩展赛事关系路径。 |
| SRC-RESULT > 按运动赛事的赛果判定 | scope-excluded | 无 | 预览不计算赛果；不是模块实际引用附件。 |
| SRC-MODEL > 比赛状态／关键逻辑关系第 1.2 项 L625 | indexed-only | RSU-021 | 明确展示时映射回比赛基础状态；作为通用 PRD 状态映射的佐证，不引入数据融合。 |
| SRC-MODEL > 多源融合、赛果、开奖用比分和其他字段 | scope-excluded | 无 | PBL-632 不写或不计算。 |
| SRC-PRD-12 > 传统基础信息管理及匹配章节 | scope-excluded | 无 | 未获确认沿用，不引入旧模块原文。 |
| SRC-REL-ENTITY > `RSportteryBasicDataEntity` 审计标记 | indexed-only | Q-008 | 当前实体不产生 Envers 修订；旧表存在不能证实仍在写审计。 |
| SRC-SHARED-13 > 系统权限／无权限菜单（第13轮原文 L6265） | mapped | RSU-019 | 权限隐藏为可独立观察的共享契约；PBL-639 专项矩阵仍不纳入。 |
| SRC-SHARED-13 > 非功能性需求／性能需求／非复杂功能页面（第13轮原文 L6328） | mapped | RSU-020 | 已映射原文；Q-009 已收敛为全平台通用非功能兜底条款（常规响应 ≤2s），不阻塞模块测试点生成。 |
| SRC-PRD-13 > 非功能性需求／性能需求／复杂功能页面 L6328 | scope-excluded | 无 | 500 场不卡顿和提交不超过 5 秒只适用于列举的复杂页面。 |
| SRC-SHARED-13 > 通用需求／比赛状态映射说明／比赛状态表（第13轮原文 L67–76） | mapped | RSU-021 | 标准化复合状态 → 一级比赛状态是共享展示契约；右侧原型有此列，L78–91 的入稿/开售/开奖三表不适用。 |
| SRC-SHARED-13 > 登录／点击登录逻辑校验规则12（第13轮原文 L194） | mapped | RSU-022 | 登录后功能访问受角色权限限制，超权提示原文明确；不带入认证、令牌和会话全链。 |
| SRC-SHARED-13 > 系统权限／竞彩赛事管理 权限项（第13轮原文 L6287；父级 L6285） | mapped | RSU-023 | 系统权限表仅纳入本模块查询和匹配两个功能点；原表合并的一级菜单作为父级范围。 |
| SRC-SHARED-13 > 操作日志／竞彩赛事匹配（第13轮原文 L5970） | mapped | RSU-024 | 只纳入本模块日志事件、模块及对应操作，不纳入日志检索或其他功能矩阵。 |
| SRC-SHARED-13 > 通用需求／校验失败提示说明／必填项（第13轮原文 L53） | mapped | RSU-025 | 已映射原文；必填提示按字段名为“赛事名称不能为空”；API 的空词和宽度提示单独取证。 |
| SRC-PRD-13 > 通用需求／校验失败提示说明 L54–59 | indexed-only | 无 | 仅必填文案随候选名称映射；不自动将最大长度、取值范围和其他模块样例纳为当前断言。 |
| SRC-PRD-13 > 通用需求／比赛状态映射说明 L78–91 | scope-excluded | 无 | 入稿、开售、开奖状态是其他列的口径，不在本预览列新增对应规则。 |
| SRC-SHARED-13 > 操作日志／操作结果及用户等字段 L5888–5896 | indexed-only | Q-008 | 仅作为本模块对应日志事件的取证口径；不纳入日志页功能专项。 |
| SRC-REL-REPO > findForPreprocessing 与关系批量/查重方法 | indexed-only | 无 | 关联状态、已有关系和提交查重的查询谓词；静态代码证据。 |
| SRC-OPER-ENUM > JCXXGL_JCSSGL_MATCH | indexed-only | 无 | 竞彩赛事匹配操作类型、模块、请求方法及路径；静态代码证据。 |
| SRC-OPER-AOP > AfterReturning、AfterThrowing 与 result.code | indexed-only | 无 | 用户操作记录切面；正常返回与抛异常证据；静态代码证据。 |
| SRC-WIDTH > Utils.calculateWidth | indexed-only | 无 | 候选关键词宽度的源码实现；静态代码证据。 |
| SRC-FT-MATCH-REPO > 按联赛时间的两个 Top5 方法 | indexed-only | 无 | 足球来源赛程窗口查询；静态代码证据。 |
| SRC-BB-MATCH-REPO > 按联赛时间的两个 Top5 方法 | indexed-only | 无 | 篮球来源赛程窗口查询；静态代码证据。 |

## 后续使用规则

每次固定读取：

1. `SRC-GLOBAL` 项目全局上下文全文。
2. `SRC-MOD` 当前模块需求全文。
3. `CTX` 中的模块背景、能力、已确认详细逻辑和理解边界。
4. 当前 `RSU-ID` 的完整映射行。

读取映射行时，将「父级条件（原文）」与「原文内容」合起来理解。仅标明对象或适用范围的父句（如「查询结果」）写入「父级条件（原文）」，不单独建 RSU。含可观察行为的父句必须在「原文内容」中保留；与子项不可分割时一并写入，不在父级条件列重复填写。

共享规则集中在独立分段。只按子模块消费时不会自动带入共享行；需要模块全量覆盖时使用全模块，或显式纳入「共享规则」。`mapped` 表示原文已有映射，不代表 `pending-context` 已解锁。

再解析并读取当前 RSU 显式声明的 Q、FC、DC、来源片段、附件、API、数据库、配置、环境和必要跨 RSU 映射。Q 列仅绑定交给下游仍需要的明确问题；FC 卡引用的其他待确认边界不自动阻断已明确的原文契约。FC/DC 卡内引用入口和依据资源只作为追溯证据保留路径、用途和正文哈希，不自动展开全文或继承其他 RSU 的动态依赖；确需来源正文时，将聚焦资源 ID 直接加入当前 RSU 的“相关上下文”。
