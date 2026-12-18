from __future__ import annotations

import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path


PREANALYSIS_SKILL_DIR = Path(__file__).resolve().parents[1]
SKILLS_ROOT = PREANALYSIS_SKILL_DIR.parent
API_ANALYSIS_SKILL_DIR = SKILLS_ROOT / "api-interface-analysis"
SCRIPT_DIR = PREANALYSIS_SKILL_DIR / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import validate_preanalysis as validator  # noqa: E402
import scaffold_preanalysis as scaffolder  # noqa: E402


MARKDOWN_LINK_RE = re.compile(r"(?<!\!)\[[^\]]+\]\(([^)\s]+)\)")


def _build_minimal_module(
    root: Path,
    *,
    dc_status: str,
    dc_filter_text: str,
    dc_gap_text: str,
    rsu_q_ref: str,
    rsu_status: str,
    confirmed_q_rows: str = "",
    pending_q_rows: str = "",
    context_logic_note: str = "1. 查询逻辑按需求口径执行。",
) -> Path:
    module_root = root / "MOD-98-示例"
    pre_dir = module_root / "preanalysis"
    (pre_dir / "context-cards").mkdir(parents=True)
    (pre_dir / "data-closures").mkdir(parents=True)

    (root / "global.md").write_text("# 全局上下文\n", encoding="utf-8")
    (module_root / "00-module-requirement-pack.md").write_text(
        "# 示例需求\n\n## 业务规则\n\n1. 点击查询按钮展示比赛所属赛季关联的球队信息。\n",
        encoding="utf-8",
    )
    (pre_dir / "preanalysis-manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "preanalysis/v1",
                "module_root": "..",
                "artifacts": {
                    "readme": "README.md",
                    "context_pack": "01-context-pack.md",
                    "rsu_map": "02-sentence-test-point-map.md",
                    "clarifications": "03-clarification-questions.md",
                    "context_card_index": "context-cards/README.md",
                    "module_requirement": "../00-module-requirement-pack.md",
                },
                "resource_roles": {
                    "global_context": "SRC-GLOBAL",
                    "module_requirement": "SRC-MOD",
                    "module_context": "CTX",
                },
                "output": {"test_points_dir": "../test-points"},
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (pre_dir / "README.md").write_text(
        "# 模块前置分析\n\n"
        "## 当前目标\n\n建立示例模块前置基线。\n\n"
        "## 文件职责\n\n"
        "| 文件 | 职责 |\n|---|---|\n"
        "| `01-context-pack.md` | 上下文基线 |\n\n"
        "## 快速索引\n\n- [Context Pack](./01-context-pack.md)\n\n"
        "## 分析流程\n\n1. 先纯读需求判歧义，再后置核对代码与实库。\n\n"
        "## 后续测试点生成输入\n\n"
        "1. `SRC-GLOBAL` 全文。\n2. `SRC-MOD` 全文。\n"
        "3. 模块背景与详细逻辑。\n4. 当前 `RSU-ID` 映射行。\n\n"
        "## 后续追溯关系\n\n保留 RSU 追溯。\n\n"
        "## 约束\n\n不提前生成测试点。\n",
        encoding="utf-8",
    )
    (pre_dir / "01-context-pack.md").write_text(
        "# Context Pack\n\n"
        "## 目标\n\n建立示例模块基线。\n\n"
        "## 资源索引\n\n"
        "| 资源 ID | 可点击文件 | 用途 |\n|---|---|---|\n"
        "| SRC-GLOBAL | [全局](../../global.md) | 全局 |\n"
        "| SRC-MOD | [需求](../00-module-requirement-pack.md) | 需求 |\n"
        "| CTX | [上下文](./01-context-pack.md) | 上下文 |\n"
        "| RSU-INDEX | [映射](./02-sentence-test-point-map.md) | 映射 |\n"
        "| Q-INDEX | [问题](./03-clarification-questions.md) | 问题 |\n"
        "| FC-INDEX | [卡片索引](./context-cards/README.md) | 索引 |\n"
        "| DC-INDEX | [闭包索引](./data-closures/README.md) | 索引 |\n"
        "| DC-001 | [闭包](./data-closures/DC-001-闭包.md) | 闭包 |\n\n"
        "## 当前阶段边界\n\n- 仅示例模块。\n\n"
        "## 资料优先级\n\n1. `SRC-MOD` 与 `SRC-GLOBAL`。\n\n"
        "## 模块在需求全文中的背景与定位\n\n- 读取摘要：SRC-MOD 全文 1-5 行，缺口：无。\n\n"
        "## 模块目标与能力\n\n- 查询列表。\n\n"
        "## 已确认的详细逻辑\n\n"
        "### 主链路\n\n```text\n查询 -> 展示\n```\n\n"
        f"### 逻辑说明\n\n{context_logic_note}\n\n"
        "## 已确认的理解边界\n\n- 示例。\n\n"
        "## 接口契约边界\n\n- 无。\n\n"
        "## 原文、上下文和验证信息的边界\n\n"
        "| 信息类型 | 保存位置 | 示例 |\n|---|---|---|\n"
        "| 原文单元 | `02-sentence-test-point-map.md` | RSU |\n\n"
        "## 后续测试点生成输入规则\n\n### 固定输入\n\n"
        "1. `SRC-GLOBAL` 全文。\n2. `SRC-MOD` 全文。\n"
        "3. 模块背景与详细逻辑。\n4. 当前 `RSU-ID` 映射行。\n\n"
        "### 动态输入\n\n1. 按当前 RSU 声明加载。\n\n"
        f"## 当前缺口\n\n{dc_gap_text}\n",
        encoding="utf-8",
    )

    (pre_dir / "02-sentence-test-point-map.md").write_text(
        "# RSU Map\n\n"
        "## 定位\n\n原文映射。\n\n"
        "## 引用入口\n\n"
        "| 资源 ID | 可点击文件 | 定位用途 |\n|---|---|---|\n"
        "| SRC-GLOBAL | [全局](../../global.md) | 全局 |\n"
        "| SRC-MOD | [需求](../00-module-requirement-pack.md) | 业务规则 |\n"
        "| CTX | [上下文](./01-context-pack.md) | 逻辑 |\n"
        "| Q-INDEX | [问题](./03-clarification-questions.md) | 问题 |\n"
        "| FC-INDEX | [卡片索引](./context-cards/README.md) | 索引 |\n"
        "| DC-INDEX | [闭包索引](./data-closures/README.md) | 索引 |\n"
        "| DC-001 | [闭包](./data-closures/DC-001-闭包.md) | 闭包 |\n\n"
        "## 当前模块原文单元\n\n"
        "### 原文结构与拆分决策\n\n"
        "| 来源范围 | 语义角色 | 拆分处理 | 对应 RSU | 判定理由 |\n|---|---|---|---|---|\n"
        "| SRC-MOD > 业务规则 1 | independent-contract | one-rsu | RSU-001 | 完整规则 |\n\n"
        "### RSU 映射\n\n"
        "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
        "|---|---|---|---|---|---|---|---|\n"
        f"| RSU-001 | 无 | 点击查询按钮展示比赛所属赛季关联的球队信息。 | SRC-MOD | 业务规则 1 | DC-001 | {rsu_q_ref} | {rsu_status} |\n\n"
        "## 原文来源覆盖检查\n\n"
        "| 原文来源范围 | 处理结果 | 对应 RSU/问题 | 说明 |\n|---|---|---|---|\n"
        "| SRC-MOD > 业务规则 1 | mapped | RSU-001 | 已映射 |\n\n"
        "## 后续使用规则\n\n"
        "1. `SRC-GLOBAL` 全文。\n2. `SRC-MOD` 全文。\n"
        "3. 模块背景与详细逻辑。\n4. 当前 `RSU-ID` 映射行。\n",
        encoding="utf-8",
    )
    (pre_dir / "03-clarification-questions.md").write_text(
        "# Clarification Questions\n\n"
        "## 引用入口\n\n- [需求](../00-module-requirement-pack.md)\n\n"
        "## 已确认问题与结论\n\n"
        "| Q-ID | 关联原文/上下文 | 状态 | 人工确认结论 | 回填结果 |\n|---|---|---|---|---|\n"
        f"{confirmed_q_rows}\n"
        "## 待确认问题\n\n"
        "| Q-ID | 关联来源 | 状态 | 问题 | 未确认时的处理 |\n|---|---|---|---|---|\n"
        f"{pending_q_rows}\n"
        "## 已确认的模块逻辑摘要\n\n- 示例。\n\n"
        "## 执行准备项\n\n- 无。\n\n"
        "## 回填规则\n\n- 人工/产品确认后回填。\n",
        encoding="utf-8",
    )
    (pre_dir / "context-cards" / "README.md").write_text(
        "# Context Cards\n\n## 卡片索引\n\n"
        "| Card ID | 类型 | 可点击文件 | 职责 |\n|---|---|---|---|\n\n"
        "当前无 Context Card。\n\n"
        "## 使用规则\n\n按需创建。\n",
        encoding="utf-8",
    )
    (pre_dir / "data-closures" / "README.md").write_text(
        "# Data Closures\n\n"
        "## 闭包索引\n\n"
        "| DC-ID | 业务数据闭包 | 可点击文件 | 状态 | 关联 RSU | 来源资源 |\n|---|---|---|---|---|---|\n"
        f"| DC-001 | 闭包 | [闭包](./DC-001-闭包.md) | `{dc_status}` | RSU-001 | SRC-MOD |\n\n"
        "## 状态定义\n\n- `ready`：闭合。\n- `blocked`：存在待确认业务口径。\n\n"
        "## 使用规则\n\n- 最小路径。\n",
        encoding="utf-8",
    )
    (pre_dir / "data-closures" / "DC-001-闭包.md").write_text(
        "# DC-001 闭包\n\n"
        "## 引用入口\n\n"
        "| 资源 ID | 可点击文件 | 用途 |\n|---|---|---|\n"
        "| SRC-MOD | [需求](../../00-module-requirement-pack.md) | 需求 |\n\n"
        f"## 定位\n\n- 状态：`{dc_status}`\n\n"
        f"## 关联范围\n\n- 关联 RSU：RSU-001\n- 关联问题：{rsu_q_ref}\n\n"
        "## 闭包目标\n\n查询闭环。\n\n"
        "## 输入与输出\n\n"
        "| 方向 | 逻辑对象 | 物理载体/字段 | 约束 | 依据 |\n|---|---|---|---|---|\n"
        "| 输出 | 列表 | `t.team_name` | 非空 | SRC-MOD |\n\n"
        "## 关系图\n\n```mermaid\nflowchart LR\n  T001[\"t\"]\n```\n\n"
        "## 表角色\n\n"
        "| Table ID | 物理表 | 职责 | 访问模式 | 主键/自然键 | 关键字段 | 数据所有权 |\n|---|---|---|---|---|---|---|\n"
        "| T-001 | `t` | 主表 | 只读 | `id` | `id, season_id` | 测试 |\n\n"
        "## 连接与过滤契约\n\n"
        "| Edge ID | From | To | Join Predicate | 基数 | 附加过滤 | 依据 |\n|---|---|---|---|---|---|---|\n"
        f"| E-001 | T-001 | T-001 | 自查询 | 1..1 | {dc_filter_text} | SRC-MOD |\n\n"
        "## 数据状态与准备契约\n\n"
        "| Profile ID | 数据状态目标 | 准备策略 | 预期推导 | 清理策略 |\n|---|---|---|---|---|\n"
        "| DP-001 | 默认 | 插入一条 | 按需求口径返回一条 | 删除 |\n\n"
        "## 查询与断言契约\n\n"
        "| 用途 | 查询入口 | 断言口径 | 空结果含义 | 依据 |\n|---|---|---|---|---|\n"
        "| 查询 | `GET /list` | 返回列表 | 空数组 | SRC-MOD |\n\n"
        "## 清理与隔离\n\n- 清理。\n\n"
        f"## 当前缺口\n\n{dc_gap_text}\n",
        encoding="utf-8",
    )
    return pre_dir


def _run_validator(pre_dir: Path) -> tuple[int, str]:
    buf = io.StringIO()
    old_argv = sys.argv[:]
    try:
        sys.argv = ["validate_preanalysis.py", str(pre_dir), "--require-canonical-layout"]
        with contextlib.redirect_stdout(buf):
            code = validator.main()
    finally:
        sys.argv = old_argv
    return code, buf.getvalue()


class RequirementFirstWorkflowContractTests(unittest.TestCase):
    def test_preanalysis_skill_docs_encode_three_step_order_and_case_split(self) -> None:
        skill_text = (PREANALYSIS_SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        workflow_text = (PREANALYSIS_SKILL_DIR / "references" / "workflow.md").read_text(encoding="utf-8")
        dc_text = (PREANALYSIS_SKILL_DIR / "references" / "data-closure-contract.md").read_text(encoding="utf-8")
        history_text = (PREANALYSIS_SKILL_DIR / "OPTIMIZATION-HISTORY.md").read_text(encoding="utf-8")

        for doc_name, text in (
            ("SKILL.md", skill_text),
            ("workflow.md", workflow_text),
        ):
            with self.subTest(doc=doc_name):
                self.assertIn("第 1 步", text)
                self.assertIn("第 2 步", text)
                self.assertIn("第 3 步", text)
                self.assertIn("global/project-context.md", text)
                self.assertIn("情况 A", text)
                self.assertIn("情况 B", text)
                self.assertIn("跨表字段归属", text)
                self.assertIn("写入前置不变量", text)
                self.assertIn("禁止 AI", text)

        artifact_map_text = (PREANALYSIS_SKILL_DIR / "references" / "artifact-map.md").read_text(encoding="utf-8")
        ctx_tmpl_text = (
            PREANALYSIS_SKILL_DIR / "assets" / "templates" / "01-context-pack.md.tmpl"
        ).read_text(encoding="utf-8")
        q_tmpl_text = (
            PREANALYSIS_SKILL_DIR / "assets" / "templates" / "03-clarification-questions.md.tmpl"
        ).read_text(encoding="utf-8")

        self.assertIn("情况 A", dc_text)
        self.assertIn("情况 B", dc_text)
        self.assertIn("写入前置不变量", dc_text)
        self.assertIn("PRE-OPT-022", history_text)
        self.assertIn("情况 A", artifact_map_text)
        self.assertIn("情况 B", artifact_map_text)
        self.assertIn("情况 A", ctx_tmpl_text)
        self.assertIn("情况 B", ctx_tmpl_text)
        self.assertIn("global/project-context.md", q_tmpl_text)

    def test_api_interface_analysis_docs_encode_three_step_order_and_upstream_reaudit(self) -> None:
        api_skill_text = (API_ANALYSIS_SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        api_contract_text = (
            API_ANALYSIS_SKILL_DIR / "references" / "interface-artifact-contract.md"
        ).read_text(encoding="utf-8")

        for keyword in (
            "第 1 步",
            "第 2 步",
            "第 3 步",
            "global/project-context.md",
            "情况 A",
            "情况 B",
            "§7.1",
            "clarification-questions.md",
            "跨表字段归属",
            "写入前置不变量",
            "即使上游 `preanalysis` 已",
            "不得用上游 `preanalysis/`",
            "仅在第 2 步确立需求口径后查阅",
            "上游 `preanalysis` 未建号",
        ):
            with self.subTest(keyword=keyword):
                self.assertIn(keyword, api_skill_text)

        for keyword in (
            "Case A",
            "Case B",
            "preanalysis",
            "global/project-context.md",
            "does **not** already track under a canonical `Q-ID`",
            "do not let code observations",
        ):
            with self.subTest(contract_keyword=keyword):
                self.assertIn(keyword, api_contract_text)

    def test_scaffold_templates_render_cleanly_with_updated_workflow_wording(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            global_ctx = root / "project-context.md"
            global_ctx.write_text("# 全局上下文\n", encoding="utf-8")
            req_src = root / "req.md"
            req_src.write_text("# 模块需求\n\n1. 示例规则。\n", encoding="utf-8")
            module_root = root / "MOD-97-脚手架冒烟"
            module_root.mkdir()

            buf = io.StringIO()
            old_argv = sys.argv[:]
            try:
                sys.argv = [
                    "scaffold_preanalysis.py",
                    str(module_root),
                    "--module-name",
                    "脚手架冒烟",
                    "--global-context",
                    str(global_ctx),
                    "--requirement-source",
                    str(req_src),
                ]
                with contextlib.redirect_stdout(buf):
                    exit_code = scaffolder.main()
            finally:
                sys.argv = old_argv

            self.assertEqual(exit_code, 0, msg=buf.getvalue())
            ctx_text = (module_root / "preanalysis" / "01-context-pack.md").read_text(encoding="utf-8")
            q_text = (module_root / "preanalysis" / "03-clarification-questions.md").read_text(encoding="utf-8")
            readme_text = (module_root / "preanalysis" / "README.md").read_text(encoding="utf-8")
            self.assertIn("情况 A", ctx_text)
            self.assertIn("情况 B", ctx_text)
            self.assertIn("global/project-context.md", q_text)
            self.assertIn("第 1 步", readme_text)
            self.assertIn("第 2 步", readme_text)
            self.assertIn("第 3 步", readme_text)

    def test_case_a_hard_bug_isolated_without_q_noise_passes_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pre_dir = _build_minimal_module(
                Path(tmp),
                dc_status="ready",
                dc_filter_text="按 PRD 明确长度与必填校验执行（实现观察：后端未校验长度且异常返 500 堆栈，属显性硬 Bug）",
                dc_gap_text="- 无",
                rsu_q_ref="无",
                rsu_status="captured",
                context_logic_note="1. 按 PRD 校验长度并正常返回（已知实现偏差：当前后端未捕获异常返 500，待测试暴露）。",
            )
            code, output = _run_validator(pre_dir)
            self.assertEqual(code, 0, msg=output)
            self.assertIn("errors=0, warnings=0", output)

    def test_case_b_unresolved_blocks_dc_with_pending_q_and_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pre_dir = _build_minimal_module(
                Path(tmp),
                dc_status="blocked",
                dc_filter_text="保留需求口径：按比赛所属赛季关联（代码按 s_match.season_id 关联，属跨表字段归属差异，待 Q-001 确认）",
                dc_gap_text="- Q-001：比赛所属赛季归属 s_match 还是 bd_batch_matchup 待产品/用户确认。",
                rsu_q_ref="Q-001",
                rsu_status="pending-context",
                pending_q_rows="| Q-001 | SRC-MOD > 业务规则 1 | pending | 「比赛所属赛季」指 s_match 还是 bd_batch_matchup？ | 暂保留需求口径并阻塞 DC-001 与 RSU-001 |\n",
            )
            code, output = _run_validator(pre_dir)
            self.assertEqual(code, 0, msg=output)
            self.assertIn("errors=0, warnings=0", output)

    def test_case_b_blocked_dc_without_pending_q_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pre_dir = _build_minimal_module(
                Path(tmp),
                dc_status="blocked",
                dc_filter_text="跨表字段归属待确认",
                dc_gap_text="- 待确认。",
                rsu_q_ref="无",
                rsu_status="captured",
            )
            code, output = _run_validator(pre_dir)
            self.assertNotEqual(code, 0, msg=output)
            self.assertIn("blocked status requires at least one pending Q-ID", output)

    def test_case_b_confirmed_by_product_as_intended_rule_has_zero_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pre_dir = _build_minimal_module(
                Path(tmp),
                dc_status="ready",
                dc_filter_text="产品确认按现行后端实现 `s_match.season_id` 为准（已沉淀到 global/project-context.md）",
                dc_gap_text="- 无",
                rsu_q_ref="Q-001",
                rsu_status="captured",
                confirmed_q_rows="| Q-001 | SRC-MOD > 业务规则 1 | answered | 产品确认按现行后端实现 s_match.season_id 为准 | 已回填 Context Pack、DC-001 与 global/project-context.md |\n",
                context_logic_note="1. 产品确认跨表赛季归属以现行代码实现为准（见 Q-001）。",
            )
            code, output = _run_validator(pre_dir)
            self.assertEqual(code, 0, msg=output)
            self.assertIn("errors=0, warnings=0", output)

    def test_modified_skill_markdown_relative_links_resolve(self) -> None:
        docs = [
            PREANALYSIS_SKILL_DIR / "SKILL.md",
            PREANALYSIS_SKILL_DIR / "README.md",
            *sorted((PREANALYSIS_SKILL_DIR / "references").glob("*.md")),
            API_ANALYSIS_SKILL_DIR / "SKILL.md",
            *sorted((API_ANALYSIS_SKILL_DIR / "references").glob("*.md")),
        ]
        for doc in docs:
            text = doc.read_text(encoding="utf-8")
            stripped = re.sub(r"(?ms)^```.*?^```", "", text)
            for match in MARKDOWN_LINK_RE.finditer(stripped):
                target = match.group(1)
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target_path = target.split("#", 1)[0]
                resolved = (doc.parent / target_path).resolve()
                with self.subTest(doc=doc.name, link=target):
                    self.assertTrue(
                        resolved.exists(),
                        msg=f"Broken relative link '{target}' in {doc} -> {resolved}",
                    )

        history_doc = PREANALYSIS_SKILL_DIR / "OPTIMIZATION-HISTORY.md"
        pre_opt_022_lines = [
            line for line in history_doc.read_text(encoding="utf-8").splitlines() if line.startswith("| PRE-OPT-022 ")
        ]
        self.assertEqual(len(pre_opt_022_lines), 1)
        for match in MARKDOWN_LINK_RE.finditer(pre_opt_022_lines[0]):
            target = match.group(1)
            resolved = (history_doc.parent / target.split("#", 1)[0]).resolve()
            with self.subTest(doc="OPTIMIZATION-HISTORY.md#PRE-OPT-022", link=target):
                self.assertTrue(
                    resolved.exists(),
                    msg=f"Broken relative link '{target}' in PRE-OPT-022 -> {resolved}",
                )


if __name__ == "__main__":
    unittest.main()
