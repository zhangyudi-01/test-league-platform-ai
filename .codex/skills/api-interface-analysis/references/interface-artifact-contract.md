# Interface Analysis Artifacts

This contract defines the supporting files owned by one API operation. The endpoint analysis remains the business baseline; supporting files contain only focused material that downstream `api-test-plan` and `api-test-automation-design` need to reuse.

## Directory Layout

Keep the current module-level `preanalysis/` intact. Do not copy its requirement pack, question list, Context Cards, or Data Closures into an API bundle.

```text
<module-root>/
  preanalysis/                       # existing module-level inputs
  interfaces/<API-ID>-<slug>/
    interface-analysis.md            # unique operation analysis
    clarification-questions.md
    context-cards/                   # optional; only when useful
      README.md
      AFC-001-<topic>.md
    data-closures/                   # optional; only when module DCs are insufficient
      README.md
      ADC-001-<data-path>.md
```

The interface analysis links directly to its question file and any relevant module/API FC/DC cards. No module-level interface manifest or overview directory is created; the module's interface list is the enumeration of `interfaces/API-*/`. When an analyzed operation has authoritative files under a legacy module-level `interface-analysis/` directory (e.g. `endpoints/`, `artifacts/`), or an interface question file named `03-clarification-questions.md`, migrate or rename only that operation's files into `interfaces/<API-ID>-<slug>/`, preserving content, answers and status. Update links and retain a single authoritative copy; do not migrate unrelated operations, do not recreate the module-level overview directory, and do not rename the module-level `preanalysis/03-clarification-questions.md`.

### Directory Naming (`<API-ID>-<slug>`)

Use lowercase English kebab-case in the form `<verb>-<concise-business-object>` (typically 2-4 words) so the directory name immediately communicates the operation's business intent within the module:

- **Standard verbs**: use `get-` consistently for read/list/detail queries (avoid mixing `list-`, `find-`, or `query-`); use clear business action verbs such as `save-`, `create-`, `update-`, `delete-`, or `confirm-` for writes.
- **Concise business object**: prefer domain terms recognizable from the module requirements (e.g., `API-001-update-alert-detail`, `API-002-get-alert-list`, `API-001-get-match-monitor`, `API-005-save-match-remark`).
- **Avoid**: copying opaque/internal OpenAPI `operationId` names (e.g., `listEventTask`, `getSMatchLive`), raw database column names (e.g., `attribution-desc`), or generic/ambiguous route prefixes that obscure business meaning.

## Reuse Before Creation

Before creating an API Data Closure, compare the operation's data path with the module `preanalysis/data-closures/` cards. Reuse a module card when its tables, fields, join predicates, filters, cardinality, result semantics, and preparation/cleanup boundaries are sufficient for this operation. Create an API card only for a distinct path or material operation-specific details missing from the module card; link the reused module card and state the gap this API card fills.

Create an API Context Card only when a stable, non-trivial context spans several sources or rule sections and is likely to be reused by the API test-plan or automation stages. Prefer a module FC when it already owns that context. Do not create a card that merely summarizes the endpoint analysis, repeats a DC, or repeats one short rule.

Create no empty `context-cards/` or `data-closures/` directory. The question file is always present, including when there are no open questions.

## Clarification Questions

`clarification-questions.md` records questions whose decision is specific to this operation, **as well as** any Step 1 pure-PRD ambiguity or Step 3 Case B conflict that upstream `preanalysis/03-clarification-questions.md` does **not** already track under a canonical `Q-ID` (for example, when upstream `preanalysis` missed a PRD ambiguity or misclassified a Case B conflict as an implementation observation/deviation). Only when module `preanalysis/03-clarification-questions.md` **already** has a canonical `Q-ID` covering that exact module-wide question should you reference the existing module `Q-ID` from `interface-analysis.md` without duplicating it under a new API `Q-ID`. For newly raised upstream re-audit questions, mark them in `clarification-questions.md` as needing upstream `preanalysis` sync rather than silently rewriting `preanalysis/` during interface analysis.

Follow the three-step sequence and Case A / Case B split when populating `clarification-questions.md`:

- **Step 1 (pure requirement ambiguity, before reading code/old scripts)**: Read only the PRD text, `global/project-context.md`, and confirmed user/product answers first—do not let code observations, SQL mappings, or deviation judgments in upstream `preanalysis/` suppress pure-PRD ambiguity judgment. If the PRD text itself is ambiguous and `global/project-context.md` (or confirmed answers) has no confirmed rule, raise a `pending Q-*` immediately without peeking at code or old test scripts.
- **Step 3 Case A (unambiguous hard bugs)**: Explicit PRD violations (wrong length/enum/status code/required check, unhandled `500`/`400` stack traces) go straight to `§7.1 已知实现偏差与潜在缺陷（不得作为预期）` and must **not** create `Q-*` noise.
- **Step 3 Case B (legacy code discrepancies, historical feature overlay trade-offs, cross-table field ownership, or write pre-condition invariant mismatches)**: AI must **not** unilaterally rule these as bugs. Keep the requirement baseline and raise a `pending Q-*` here for user/product confirmation—**even if upstream `preanalysis` already recorded the item as an implementation deviation, re-audit and correct it into a `pending Q-*`** (unless module `preanalysis/03-clarification-questions.md` already holds an open canonical `Q-ID` for it, in which case reference that `Q-ID` and mark the interface blocked). Once confirmed: move confirmed bugs to `§7.1`, or backfill confirmed intended rules into the analysis (noting upstream `preanalysis` sync where applicable) and persist reusable global rules into `global/project-context.md`.

Use IDs `Q-001`, `Q-002`, ... scoped to this file. Preserve IDs when maintaining an existing file. Keep answered questions for traceability; do not turn resolved questions into new rows.

```markdown
# <API-ID> <operation> 问题确认清单

## 引用入口
- 接口分析：[接口分析](./interface-analysis.md)
- 模块问题清单：[模块问题清单](../../preanalysis/03-clarification-questions.md)

## 已确认问题与结论
| Q-ID | 关联来源 | 状态 | 确认结论 | 回填位置 |
|---|---|---|---|---|

## 待确认问题
| Q-ID | 关联来源 | 状态 | 问题与影响 | 需要确认 | 未确认时的处理 |
|---|---|---|---|---|---|

当前无待确认问题。
```

Keep only the applicable no-open-questions sentence: remove it when pending rows exist. Allowed states are `answered`, `pending`, `deferred`, and `out-of-scope`. A pending/deferred question states which conclusion or downstream work it blocks. When answered, update this file, the endpoint analysis, and any dependent API card in the same maintenance pass.

## API Data Closures

An API Data Closure records the smallest database path needed to understand the endpoint's data behavior and prepare later test design. It is not an executable oracle, fixture recipe, sample dataset, or copy of the whole module graph. Concrete SQL, test values, and per-case data ownership are completed in automation design/implementation.

Use IDs `ADC-001`, `ADC-002`, ... within the API bundle. Create one card per independently reusable path, not one per test point. Statuses:

- `ready`: semantic and physical data path is clear enough for test-point and automation design; concrete SQL and case values may still be downstream work.
- `test-point-ready`: business semantics are clear, but physical fields, joins, preparation, or cleanup still have an identified gap for automation design.
- `blocked`: missing/contradictory data semantics can change the expected behavior; link the blocking API Q-ID and do not imply the downstream contract is resolved.

The API Data Closure index uses:

```markdown
# API Data Closures

## 闭包索引
| ADC-ID | 业务数据路径 | 可点击文件 | 状态 | 来源资源 | 下游用途 |
|---|---|---|---|---|---|

## 状态与使用规则
```

Each `ADC-xxx` card follows the module Data Closure shape where applicable, but omits RSU references and module-map registration. Required sections:

```markdown
# ADC-xxx <业务数据路径>

## 引用入口
## 定位
## 关联范围
## 闭包目标
## 输入与输出
## 关系图
## 表角色
## 连接与过滤契约
## 数据状态与准备契约
## 查询与断言契约
## 清理与隔离
## 当前缺口
```

The relationship diagram is navigation only. Record, when applicable, exact table/field roles, complete join predicates, filters, cardinality, null/empty behavior, ordering/aggregation, relevant data profiles, independently derivable expected-result semantics, and safe preparation/cleanup boundaries. Cite the source for each important relation. Never infer a join from names alone. Do not copy the implementation query verbatim and label it an independent oracle.

When defining expected write/read side effects and assertion contracts inside an `ADC` card (such as Envers `audit_*` revisions, optimistic lock `@Version` checks, or `@OperationLog` writes), strictly derive **expected** outcomes from Step 1 requirement baselines (current requirements, explicit user confirmations, and battle-tested legacy common designs, plus OpenAPI fill-ins only where requirements and legacy designs are silent) before Step 2 code/SQL/schema verification. Never codify implementation bugs or omissions from any code (new source, legacy code, or existing test scripts—e.g., disabled `@Audited`, missing `@Version`, NPE skipping log writes, or missing SQL filters) as expected outcomes in `ADC` contracts. Apply the Step 3 split: record unambiguous Case A hard bugs strictly as implementation deviations to be exposed by testing; for Case B mismatches (legacy SQL discrepancies, historical feature overlay trade-offs, cross-table field ownership, or write pre-condition invariants), preserve the business baseline, raise a `pending Q-*` (re-auditing even if upstream `preanalysis` wrote it as a deviation), and mark the `ADC` `blocked` when expected behavior depends on the decision.

Every `ADC` card must be linked from its API index and endpoint analysis. The endpoint analysis identifies which behavior groups use it. If it reuses a module `DC`, link that card directly instead of creating a duplicate `ADC`.

## API Context Cards

Use IDs `AFC-001`, `AFC-002`, ... within the API bundle. The index format is:

```markdown
# API Context Cards

## 卡片索引
| AFC-ID | 类型 | 可点击文件 | 复用内容 |
|---|---|---|---|

## 使用规则
```

Each card contains:

```markdown
# AFC-xxx <主题>

## 引用入口
## 定位
## 关联来源
## 已确认上下文
## 当前边界
```

Record only the reusable cross-source context and its evidence. Keep operation behavior and response contracts in the endpoint analysis; keep database relations in the DC. Link a module FC instead when its scope already fits.

## Downstream Consumption

`api-test-plan` reads the endpoint analysis, the question file's pending/deferred items, and only the FC/DC cards linked for the operation. `api-test-automation-design` follows the final test-point Data Closure references to either module DCs or API ADCs. A missing physical preparation/cleanup detail belongs in automation design as a gap; it does not justify inventing semantics in the interface analysis.

When a source or answer changes, update only affected endpoint artifacts and their links. Do not regenerate unrelated API bundles or rewrite the module-level preanalysis.
