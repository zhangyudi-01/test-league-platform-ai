from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import scaffold_preanalysis as scaffold  # noqa: E402
import validate_preanalysis as validator  # noqa: E402


def write_global_context(root: Path) -> Path:
    context_dir = root / "00-global"
    context_dir.mkdir(parents=True, exist_ok=True)
    context = context_dir / "00-project-context.md"
    context.write_text("# 项目全局上下文\n", encoding="utf-8")
    return context


def create_parent_module_fixture(
    root: Path,
    *,
    map_rsu_body: str,
    child_dirs: tuple[str, ...] = ("MOD-07-02-01-告警列表", "MOD-07-02-02-告警核实"),
) -> tuple[Path, Path]:
    write_global_context(root)
    module_root = root / "MOD-07-02-告警管理"
    preanalysis = module_root / "preanalysis"
    (preanalysis / "context-cards").mkdir(parents=True, exist_ok=True)

    for child_name in child_dirs:
        child = module_root / child_name
        child.mkdir(parents=True, exist_ok=True)
        if "告警列表" in child_name:
            (child / "00-module-requirement-pack.md").write_text(
                "#### （1）告警列表\n\n1. 点击查询返回符合条件的告警列表。\n",
                encoding="utf-8",
            )
        else:
            (child / "00-module-requirement-pack.md").write_text(
                "#### （2）告警核实\n\n1. 点击提交后保存核实信息。\n",
                encoding="utf-8",
            )

    (preanalysis / "00-module-requirement-pack.md").write_text(
        "#### （1）告警列表\n\n1. 点击查询返回符合条件的告警列表。\n\n"
        "#### （2）告警核实\n\n1. 点击提交后保存核实信息。\n",
        encoding="utf-8",
    )
    (preanalysis / "preanalysis-manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "preanalysis/v1",
                "module_root": "..",
                "artifacts": {
                    "readme": "README.md",
                    "module_requirement": "00-module-requirement-pack.md",
                    "context_pack": "01-context-pack.md",
                    "rsu_map": "02-sentence-test-point-map.md",
                    "clarifications": "03-clarification-questions.md",
                    "context_card_index": "context-cards/README.md",
                },
                "resource_roles": {
                    "global_context": "SRC-GLOBAL",
                    "module_requirement": "SRC-MOD",
                    "module_context": "CTX",
                },
                "output": {
                    "test_points_dir": "../test-points",
                },
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (preanalysis / "README.md").write_text(
        "# 告警管理需求前置分析\n\n"
        "## 当前目标\n\n建立告警管理前置基线。\n\n"
        "## 文件职责\n\n"
        "| 文件 | 职责 |\n|---|---|\n"
        "| `01-context-pack.md` | 上下文基线 |\n\n"
        "## 快速索引\n\n- [Context Pack](./01-context-pack.md)\n\n"
        "## 分析流程\n\n1. 先读全文再拆 RSU。\n\n"
        "## 后续测试点生成输入\n\n"
        "1. `SRC-GLOBAL` 全文。\n2. `SRC-MOD` 全文。\n"
        "3. 模块背景与详细逻辑。\n4. 当前 `RSU-ID` 映射行。\n\n"
        "## 后续追溯关系\n\n保留 RSU 追溯。\n\n"
        "## 约束\n\n不提前生成测试点。\n",
        encoding="utf-8",
    )
    (preanalysis / "01-context-pack.md").write_text(
        "# 告警管理 Context Pack\n\n"
        "## 目标\n\n建立告警管理统一基线。\n\n"
        "## 资源索引\n\n"
        "| 资源 ID | 可点击文件 | 用途 |\n|---|---|---|\n"
        "| SRC-MOD | [当前模块需求](./00-module-requirement-pack.md) | 告警管理总需求 |\n"
        "| SRC-GLOBAL | [项目全局上下文](../../00-global/00-project-context.md) | 全局上下文 |\n"
        "| CTX | [本文件](./01-context-pack.md) | 模块逻辑基线 |\n"
        "| RSU-INDEX | [RSU 映射](./02-sentence-test-point-map.md) | 原文映射 |\n"
        "| Q-INDEX | [问题清单](./03-clarification-questions.md) | 澄清问题 |\n"
        "| FC-INDEX | [Context Cards](./context-cards/README.md) | 卡片索引 |\n\n"
        "## 当前阶段边界\n\n### In Scope\n\n- 告警列表与告警核实。\n\n### Out of Scope\n\n- 预警管理。\n\n"
        "## 资料优先级\n\n1. `SRC-MOD`。\n\n"
        "## 模块在需求全文中的背景与定位\n\n- 告警管理覆盖查询和核实。\n\n"
        "## 模块目标与能力\n\n1. 查询告警列表与提交核实。\n\n"
        "## 已确认的详细逻辑\n\n### 主链路\n\n```text\n列表 -> 核实\n```\n\n### 逻辑说明\n\n1. 列表查询后点击核实并提交。\n\n"
        "## 已确认的理解边界\n\n- 仅告警管理。\n\n"
        "## 接口契约边界\n\n- 待接口分析细化。\n\n"
        "## 原文、上下文和验证信息的边界\n\n"
        "| 信息类型 | 保存位置 | 示例 |\n|---|---|---|\n"
        "| 原文单元 | `02-sentence-test-point-map.md` | RSU |\n\n"
        "## 后续测试点生成输入规则\n\n### 固定输入\n\n"
        "1. `SRC-GLOBAL` 全文。\n2. `SRC-MOD` 全文。\n3. 模块背景与详细逻辑。\n4. 当前 `RSU-ID` 映射行。\n\n"
        "### 动态输入\n\n1. 按当前 RSU 声明加载。\n\n"
        "## 当前缺口\n\n- 无。\n",
        encoding="utf-8",
    )
    (preanalysis / "02-sentence-test-point-map.md").write_text(
        "# 告警管理原文需求单元映射\n\n"
        "## 定位\n\n原文映射。\n\n"
        "## 引用入口\n\n"
        "| 资源 ID | 可点击文件 | 定位用途 |\n|---|---|---|\n"
        "| SRC-MOD | [当前模块需求](./00-module-requirement-pack.md) | 告警管理总需求 |\n"
        "| SRC-GLOBAL | [项目全局上下文](../../00-global/00-project-context.md) | 全局上下文 |\n"
        "| CTX | [Context Pack](./01-context-pack.md) | 模块逻辑基线 |\n"
        "| Q-INDEX | [问题清单](./03-clarification-questions.md) | 澄清问题 |\n"
        "| FC-INDEX | [Context Cards](./context-cards/README.md) | 卡片索引 |\n\n"
        "## 当前模块原文单元\n\n"
        "### 原文结构与拆分决策\n\n"
        "| 来源范围 | 语义角色 | 拆分处理 | 对应 RSU | 判定理由 |\n|---|---|---|---|---|\n"
        "| SRC-MOD > 告警列表 > 业务规则 1 | independent-contract | one-rsu | RSU-001 | 列表查询完整契约。 |\n"
        "| SRC-MOD > 告警核实 > 业务规则 1 | independent-contract | one-rsu | RSU-002 | 核实提交完整契约。 |\n\n"
        "### RSU 映射\n\n"
        f"{map_rsu_body.strip()}\n\n"
        "## 原文来源覆盖检查\n\n"
        "| 原文来源范围 | 处理结果 | 对应 RSU/问题 | 说明 |\n|---|---|---|---|\n"
        "| SRC-MOD > 告警列表 > 业务规则 1 | mapped | RSU-001 | 已映射。 |\n"
        "| SRC-MOD > 告警核实 > 业务规则 1 | mapped | RSU-002 | 已映射。 |\n\n"
        "## 后续使用规则\n\n"
        "1. `SRC-GLOBAL` 全文。\n2. `SRC-MOD` 全文。\n3. 模块背景与详细逻辑。\n4. 当前 `RSU-ID` 映射行。\n",
        encoding="utf-8",
    )
    (preanalysis / "03-clarification-questions.md").write_text(
        "# 告警管理问题确认清单\n\n"
        "## 引用入口\n\n- [Context Pack](./01-context-pack.md)\n\n"
        "## 已确认问题与结论\n\n"
        "| Q-ID | 关联原文/上下文 | 状态 | 人工确认结论 | 回填结果 |\n|---|---|---|---|---|\n\n"
        "## 待确认问题\n\n"
        "| Q-ID | 关联来源 | 状态 | 问题 | 未确认时的处理 |\n|---|---|---|---|---|\n\n"
        "## 已确认的模块逻辑摘要\n\n- 无额外补充。\n\n"
        "## 执行准备项\n\n- 无。\n\n"
        "## 回填规则\n\n- 人工确认后回填。\n",
        encoding="utf-8",
    )
    (preanalysis / "context-cards" / "README.md").write_text(
        "# Context Cards\n\n## 卡片索引\n\n"
        "| Card ID | 类型 | 可点击文件 | 职责 |\n|---|---|---|---|\n\n"
        "当前无 Context Card。\n\n## 使用规则\n\n按需创建。\n",
        encoding="utf-8",
    )
    return module_root, preanalysis


class SubmodulePartitioningTests(unittest.TestCase):
    def run_validator(self, preanalysis: Path, *extra: str) -> tuple[int, str]:
        old_argv = sys.argv
        sys.argv = ["validate_preanalysis.py", str(preanalysis), *extra]
        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                rc = validator.main()
            return rc, buf.getvalue()
        finally:
            sys.argv = old_argv

    def run_scaffold(self, module_root: Path, *extra: str) -> int:
        old_argv = sys.argv
        sys.argv = [
            "scaffold_preanalysis.py",
            str(module_root),
            "--module-name",
            "告警管理",
            *extra,
        ]
        try:
            return scaffold.main()
        finally:
            sys.argv = old_argv

    def test_valid_submodule_grouped_map_passes_canonical_validation(self) -> None:
        rsu_body = (
            "#### MOD-07-02-01-告警列表\n\n"
            "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
            "|---|---|---|---|---|---|---|---|\n"
            "| RSU-001 | 无 | 点击查询返回符合条件的告警列表。 | SRC-MOD | 告警列表 > 业务规则 1 | CTX | 无 | captured |\n\n"
            "#### MOD-07-02-02-告警核实\n\n"
            "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
            "|---|---|---|---|---|---|---|---|\n"
            "| RSU-002 | 无 | 点击提交后保存核实信息。 | SRC-MOD | 告警核实 > 业务规则 1 | CTX | 无 | captured |"
        )
        with tempfile.TemporaryDirectory() as temp:
            _, preanalysis = create_parent_module_fixture(Path(temp), map_rsu_body=rsu_body)
            rc, out = self.run_validator(preanalysis, "--require-canonical-layout")
            self.assertEqual(rc, 0, out)
            self.assertIn("errors=0, warnings=0", out)
            self.assertIn("submodules=2", out)

    def test_parent_module_without_submodule_headings_fails_canonical_and_warns_legacy(self) -> None:
        flat_body = (
            "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
            "|---|---|---|---|---|---|---|---|\n"
            "| RSU-001 | 无 | 点击查询返回符合条件的告警列表。 | SRC-MOD | 告警列表 > 业务规则 1 | CTX | 无 | captured |\n"
            "| RSU-002 | 无 | 点击提交后保存核实信息。 | SRC-MOD | 告警核实 > 业务规则 1 | CTX | 无 | captured |"
        )
        with tempfile.TemporaryDirectory() as temp:
            _, preanalysis = create_parent_module_fixture(Path(temp), map_rsu_body=flat_body)
            rc_canonical, out_canonical = self.run_validator(preanalysis, "--require-canonical-layout")
            self.assertEqual(rc_canonical, 1, out_canonical)
            self.assertIn("not partitioned by #### <子模块> headings", out_canonical)

            rc_compat, out_compat = self.run_validator(preanalysis)
            self.assertEqual(rc_compat, 0, out_compat)
            self.assertIn("WARN:", out_compat)
            self.assertIn("not partitioned by #### <子模块> headings", out_compat)

    def test_duplicate_and_mixed_submodule_headings_fail(self) -> None:
        dup_body = (
            "#### MOD-07-02-01-告警列表\n\n"
            "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
            "|---|---|---|---|---|---|---|---|\n"
            "| RSU-001 | 无 | 点击查询返回符合条件的告警列表。 | SRC-MOD | 告警列表 > 业务规则 1 | CTX | 无 | captured |\n\n"
            "#### MOD-07-02-01-告警列表\n\n"
            "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
            "|---|---|---|---|---|---|---|---|\n"
            "| RSU-002 | 无 | 点击提交后保存核实信息。 | SRC-MOD | 告警核实 > 业务规则 1 | CTX | 无 | captured |"
        )
        with tempfile.TemporaryDirectory() as temp:
            _, preanalysis = create_parent_module_fixture(Path(temp), map_rsu_body=dup_body)
            rc, out = self.run_validator(preanalysis, "--require-canonical-layout")
            self.assertEqual(rc, 1, out)
            self.assertIn("duplicate submodule heading", out)

        mixed_body = (
            "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
            "|---|---|---|---|---|---|---|---|\n"
            "| RSU-001 | 无 | 点击查询返回符合条件的告警列表。 | SRC-MOD | 告警列表 > 业务规则 1 | CTX | 无 | captured |\n\n"
            "#### MOD-07-02-02-告警核实\n\n"
            "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
            "|---|---|---|---|---|---|---|---|\n"
            "| RSU-002 | 无 | 点击提交后保存核实信息。 | SRC-MOD | 告警核实 > 业务规则 1 | CTX | 无 | captured |"
        )
        with tempfile.TemporaryDirectory() as temp:
            _, preanalysis = create_parent_module_fixture(Path(temp), map_rsu_body=mixed_body)
            rc, out = self.run_validator(preanalysis, "--require-canonical-layout")
            self.assertEqual(rc, 1, out)
            self.assertIn("cannot mix unheaded and #### submodule RSU tables", out)

    def test_unknown_mod_submodule_heading_fails(self) -> None:
        bad_mod_body = (
            "#### MOD-07-02-01-告警列表\n\n"
            "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
            "|---|---|---|---|---|---|---|---|\n"
            "| RSU-001 | 无 | 点击查询返回符合条件的告警列表。 | SRC-MOD | 告警列表 > 业务规则 1 | CTX | 无 | captured |\n\n"
            "#### MOD-07-02-99-不存在模块\n\n"
            "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
            "|---|---|---|---|---|---|---|---|\n"
            "| RSU-002 | 无 | 点击提交后保存核实信息。 | SRC-MOD | 告警核实 > 业务规则 1 | CTX | 无 | captured |"
        )
        with tempfile.TemporaryDirectory() as temp:
            _, preanalysis = create_parent_module_fixture(Path(temp), map_rsu_body=bad_mod_body)
            rc, out = self.run_validator(preanalysis, "--require-canonical-layout")
            self.assertEqual(rc, 1, out)
            self.assertIn("does not match any child module directory", out)

    def test_scaffold_auto_detects_child_submodules_and_aggregates_packs(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            write_global_context(root)
            module_root = root / "MOD-07-02-告警管理"
            for name, body in (
                ("MOD-07-02-01-告警列表", "#### （1）告警列表\n\n1. 查询列表。\n"),
                ("MOD-07-02-02-告警核实", "#### （2）告警核实\n\n1. 提交核实。\n"),
            ):
                sub = module_root / name
                sub.mkdir(parents=True, exist_ok=True)
                (sub / "00-module-requirement-pack.md").write_text(body, encoding="utf-8")

            rc = self.run_scaffold(module_root, "--aggregate-submodules")
            self.assertEqual(rc, 0)

            agg = (module_root / "preanalysis" / "00-module-requirement-pack.md").read_text(encoding="utf-8")
            self.assertIn("#### （1）告警列表", agg)
            self.assertIn("#### （2）告警核实", agg)

            rsu_map = (module_root / "preanalysis" / "02-sentence-test-point-map.md").read_text(encoding="utf-8")
            self.assertIn("SRC-SUB-01", rsu_map)
            self.assertIn("SRC-SUB-02", rsu_map)
            self.assertIn("#### MOD-07-02-01-告警列表", rsu_map)
            self.assertIn("#### MOD-07-02-02-告警核实", rsu_map)
            self.assertIn("| RSU-001 |", rsu_map)
            self.assertIn("| RSU-002 |", rsu_map)


if __name__ == "__main__":
    unittest.main()
