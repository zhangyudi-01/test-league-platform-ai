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

from adaptive_runner import run_adaptive  # noqa: E402
from adaptive_worker import (  # noqa: E402
    SEMANTIC_BASELINE_SCHEMA,
    required_context_dispositions,
    validate_semantic_baseline_result,
)
from common import (  # noqa: E402
    WorkflowError,
    build_bundle,
    default_output_dir,
    load_state,
    parse_module,
    resolve_module_layout,
)
import init_generation  # noqa: E402
import run_generation  # noqa: E402


def create_multi_submodule_workspace(root: Path) -> Path:
    global_dir = root / "00-global"
    global_dir.mkdir(parents=True, exist_ok=True)
    (global_dir / "00-project-context.md").write_text("# 全局上下文\n", encoding="utf-8")

    module_dir = root / "MOD-07-02-告警管理"
    preanalysis = module_dir / "preanalysis"
    (preanalysis / "context-cards").mkdir(parents=True, exist_ok=True)

    for child_name, body in (
        ("MOD-07-02-01-告警列表", "#### （1）告警列表\n\n1. 点击查询返回符合条件的告警列表。\n"),
        ("MOD-07-02-02-告警核实", "#### （2）告警核实\n\n1. 点击提交后保存核实信息，更新当前用户对应比赛为已核实。\n"),
        ("MOD-07-02-03-异常确认", "#### （3）异常确认\n\n1. 点击确认后保存确认信息。\n"),
    ):
        child = module_dir / child_name
        child.mkdir(parents=True, exist_ok=True)
        (child / "00-module-requirement-pack.md").write_text(body, encoding="utf-8")

    (preanalysis / "00-module-requirement-pack.md").write_text(
        "#### （1）告警列表\n\n1. 点击查询返回符合条件的告警列表。\n\n"
        "#### （2）告警核实\n\n1. 点击提交后保存核实信息，更新当前用户对应比赛为已核实。\n\n"
        "#### （3）异常确认\n\n1. 点击确认后保存确认信息。\n",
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
        "| `01-context-pack.md` | 模块逻辑基线 |\n\n"
        "## 快速索引\n\n- [Context Pack](./01-context-pack.md)\n\n"
        "## 分析流程\n\n1. 先通读全文再建立 RSU。\n\n"
        "## 后续测试点生成输入\n\n"
        "1. `SRC-GLOBAL` 全文。\n2. `SRC-MOD` 全文。\n"
        "3. 模块背景与详细逻辑。\n4. 当前 `RSU-ID` 映射行。\n\n"
        "## 后续追溯关系\n\n保留 RSU 追溯。\n\n"
        "## 约束\n\n不提前生成测试点。\n",
        encoding="utf-8",
    )
    (preanalysis / "01-context-pack.md").write_text(
        "# 告警管理 Context Pack\n\n"
        "## 目标\n\n建立告警管理前置基线。\n\n"
        "## 资源索引\n\n"
        "| 资源 ID | 可点击文件 | 用途 |\n|---|---|---|\n"
        "| SRC-MOD | [当前模块需求](./00-module-requirement-pack.md) | 告警管理总需求 |\n"
        "| SRC-GLOBAL | [项目全局上下文](../../00-global/00-project-context.md) | 全局上下文 |\n"
        "| CTX | [本文件](./01-context-pack.md) | 模块逻辑基线 |\n"
        "| RSU-INDEX | [RSU 映射](./02-sentence-test-point-map.md) | 原文映射 |\n"
        "| Q-INDEX | [问题清单](./03-clarification-questions.md) | 澄清问题 |\n"
        "| FC-INDEX | [Context Cards](./context-cards/README.md) | 卡片索引 |\n"
        "| FC-001 | [告警核实共享链路](./context-cards/FC-001-告警核实共享链路.md) | 列表与核实共享上下文 |\n"
        "| FC-002 | [异常确认链路](./context-cards/FC-002-异常确认链路.md) | 异常确认专属上下文 |\n\n"
        "## 当前阶段边界\n\n### In Scope\n\n- 告警管理。\n\n### Out of Scope\n\n- 预警管理。\n\n"
        "## 资料优先级\n\n1. `SRC-MOD`。\n\n"
        "## 模块在需求全文中的背景与定位\n\n- 告警管理。\n\n"
        "## 模块目标与能力\n\n1. 列表、核实、确认。\n\n"
        "## 已确认的详细逻辑\n\n### 主链路\n\n```text\n列表 -> 核实 -> 确认\n```\n\n"
        "### 逻辑说明\n\n1. 先核实再确认。\n\n"
        "## 已确认的理解边界\n\n- 按子模块验证。\n\n"
        "## 接口契约边界\n\n- 以接口文档为准。\n\n"
        "## 原文、上下文和验证信息的边界\n\n"
        "| 信息类型 | 保存位置 | 示例 |\n|---|---|---|\n"
        "| 原文单元 | `02-sentence-test-point-map.md` | RSU |\n\n"
        "## 后续测试点生成输入规则\n\n### 固定输入\n\n"
        "1. `SRC-GLOBAL` 全文。\n2. `SRC-MOD` 全文。\n3. 模块背景与详细逻辑。\n4. 当前 `RSU-ID` 映射行。\n\n"
        "### 动态输入\n\n1. 按当前 RSU 声明加载。\n\n"
        "## 当前缺口\n\n- 异常确认尚有待确认问题 Q-002。\n",
        encoding="utf-8",
    )
    (preanalysis / "context-cards" / "README.md").write_text(
        "# Context Cards\n\n## 卡片索引\n\n"
        "| Card ID | 类型 | 可点击文件 | 职责 |\n|---|---|---|---|\n"
        "| FC-001 | 功能链路卡 | [告警核实共享链路](./FC-001-告警核实共享链路.md) | 告警列表与告警核实共享上下文 |\n"
        "| FC-002 | 功能链路卡 | [异常确认链路](./FC-002-异常确认链路.md) | 异常确认专属上下文 |\n\n"
        "## 使用规则\n\n按需引用。\n",
        encoding="utf-8",
    )
    (preanalysis / "context-cards" / "FC-001-告警核实共享链路.md").write_text(
        "# FC-001 告警核实共享链路\n\n"
        "## 引用入口\n\n- [RSU 映射](../02-sentence-test-point-map.md)\n\n"
        "## 定位\n\n记录告警列表与核实的共享状态上下文。\n\n"
        "## 关联来源\n\n- 关联 RSU：RSU-001、RSU-002\n\n"
        "## 系统链路\n\n列表核实入口打开核实弹窗并保存当前用户核实状态。\n\n"
        "## 当前边界\n\n不展开异常确认推送。\n",
        encoding="utf-8",
    )
    (preanalysis / "context-cards" / "FC-002-异常确认链路.md").write_text(
        "# FC-002 异常确认链路\n\n"
        "## 引用入口\n\n- [RSU 映射](../02-sentence-test-point-map.md)\n\n"
        "## 定位\n\n记录异常确认专属上下文。\n\n"
        "## 关联来源\n\n- 关联 RSU：RSU-003\n\n"
        "## 系统链路\n\n异常确认推送变更管理。\n\n"
        "## 当前边界\n\n不展开核实弹窗。\n",
        encoding="utf-8",
    )
    (preanalysis / "03-clarification-questions.md").write_text(
        "# 告警管理问题确认清单\n\n"
        "## 引用入口\n\n- [Context Pack](./01-context-pack.md)\n\n"
        "## 已确认问题与结论\n\n"
        "| Q-ID | 关联原文/上下文 | 状态 | 人工确认结论 | 回填结果 |\n|---|---|---|---|---|\n"
        "| Q-001 | RSU-002、FC-001 | answered | 当前用户由登录会话识别。 | 已回填 Context Pack。 |\n\n"
        "## 待确认问题\n\n"
        "| Q-ID | 关联来源 | 状态 | 问题 | 未确认时的处理 |\n|---|---|---|---|---|\n"
        "| Q-002 | RSU-003、FC-002 | pending | 确认推送失败是否回滚？ | 阻塞异常确认测试点生成。 |\n\n"
        "## 已确认的模块逻辑摘要\n\n- 核实按当前用户维度保存。\n\n"
        "## 执行准备项\n\n- 无。\n\n"
        "## 回填规则\n\n- 人工确认后回填。\n",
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
        "| FC-INDEX | [Context Cards](./context-cards/README.md) | 卡片索引 |\n"
        "| FC-001 | [告警核实共享链路](./context-cards/FC-001-告警核实共享链路.md) | 列表与核实共享上下文 |\n"
        "| FC-002 | [异常确认链路](./context-cards/FC-002-异常确认链路.md) | 异常确认专属上下文 |\n\n"
        "## 当前模块原文单元\n\n"
        "### 原文结构与拆分决策\n\n"
        "| 来源范围 | 语义角色 | 拆分处理 | 对应 RSU | 判定理由 |\n|---|---|---|---|---|\n"
        "| SRC-MOD > 告警列表 > 业务规则 1 | independent-contract | one-rsu | RSU-001 | 列表查询完整契约。 |\n"
        "| SRC-MOD > 告警核实 > 业务规则 1 | independent-contract | one-rsu | RSU-002 | 核实提交完整契约。 |\n"
        "| SRC-MOD > 异常确认 > 业务规则 1 | independent-contract | one-rsu | RSU-003 | 异常确认完整契约。 |\n\n"
        "### RSU 映射\n\n"
        "#### MOD-07-02-01-告警列表\n\n"
        "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
        "|---|---|---|---|---|---|---|---|\n"
        "| RSU-001 | 无 | 点击查询返回符合条件的告警列表。 | SRC-MOD | 告警列表 > 业务规则 1 | FC-001 | 无 | captured |\n\n"
        "#### MOD-07-02-02-告警核实\n\n"
        "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
        "|---|---|---|---|---|---|---|---|\n"
        "| RSU-002 | 无 | 点击提交后保存核实信息，更新当前用户对应比赛为已核实。 | SRC-MOD | 告警核实 > 业务规则 1 | FC-001 | Q-001 | captured |\n\n"
        "#### MOD-07-02-03-异常确认\n\n"
        "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
        "|---|---|---|---|---|---|---|---|\n"
        "| RSU-003 | 无 | 点击确认后保存确认信息。 | SRC-MOD | 异常确认 > 业务规则 1 | FC-002 | Q-002 | pending-context |\n\n"
        "## 原文来源覆盖检查\n\n"
        "| 原文来源范围 | 处理结果 | 对应 RSU/问题 | 说明 |\n|---|---|---|---|\n"
        "| SRC-MOD > 告警列表 > 业务规则 1 | mapped | RSU-001 | 已映射。 |\n"
        "| SRC-MOD > 告警核实 > 业务规则 1 | mapped | RSU-002 | 已映射。 |\n"
        "| SRC-MOD > 异常确认 > 业务规则 1 | mapped | RSU-003 | 已映射。 |\n\n"
        "## 后续使用规则\n\n"
        "1. `SRC-GLOBAL` 全文。\n2. `SRC-MOD` 全文。\n3. 模块背景与详细逻辑。\n4. 当前 `RSU-ID` 映射行。\n",
        encoding="utf-8",
    )
    return module_dir


class SubmoduleScopingTests(unittest.TestCase):
    def test_parse_module_matches_heading_id_and_title_and_isolates_bundles(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            module_dir = create_multi_submodule_workspace(Path(temp))
            layout = resolve_module_layout(module_dir, None, None)

            for query in ("MOD-07-02-02-告警核实", "MOD-07-02-02", "告警核实"):
                model = parse_module(layout, [query])
                self.assertEqual(model.selected_submodules, ("MOD-07-02-02-告警核实",))
                self.assertEqual([r.rsu_id for r in model.rsus], ["RSU-002"])
                self.assertEqual([r.rsu_id for r in model.all_rsus], ["RSU-001", "RSU-002", "RSU-003"])

                # FC-001 mentions RSU-001 and RSU-002, but RSU-001 belongs to sibling submodule:
                # it must NOT cause an undefined blocker and must NOT leak into allowed_rsu_ids.
                bundle = build_bundle(model, model.rsu_by_id["RSU-002"])
                self.assertEqual(bundle.blockers, [])
                self.assertEqual(bundle.allowed_rsu_ids, ["RSU-002"])
                self.assertEqual(bundle.supporting_rsus, [])
                self.assertEqual(bundle.allowed_q_ids, ["Q-001"])

                # Default output dir is isolated per submodule.
                out_dir = default_output_dir(layout, None, model.selected_submodules)
                self.assertEqual(out_dir, (module_dir / "test-points" / "MOD-07-02-02-告警核实").resolve())

                # Required context dispositions exclude sibling FC-002 and pending Q-002.
                ledger = {(row["resource_type"], row["resource_id"]) for row in required_context_dispositions(model)}
                self.assertIn(("context", "FC-001"), ledger)
                self.assertIn(("question", "Q-001"), ledger)
                self.assertNotIn(("context", "FC-002"), ledger)
                self.assertNotIn(("question", "Q-002"), ledger)

            # Unknown submodule fails loudly with available choices.
            with self.assertRaises(WorkflowError) as ctx:
                parse_module(layout, ["不存在的子模块"])
            self.assertIn("MOD-07-02-02-告警核实", str(ctx.exception))

    def test_list_submodules_cli_outputs_all_sections(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            module_dir = create_multi_submodule_workspace(Path(temp))
            buf = io.StringIO()
            old_argv = sys.argv
            sys.argv = ["init_generation.py", str(module_dir), "--list-submodules"]
            try:
                with redirect_stdout(buf):
                    rc = init_generation.main()
            finally:
                sys.argv = old_argv
            self.assertEqual(rc, 0)
            out = buf.getvalue()
            self.assertIn("SUBMODULE_COUNT=3", out)
            self.assertIn("MOD-07-02-02-告警核实", out)
            self.assertIn("RSUS=RSU-002", out)

    def test_state_rejects_mismatched_submodule_scope_in_same_output_dir(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            module_dir = create_multi_submodule_workspace(Path(temp))
            shared_out = module_dir / "custom-out"
            old_argv = sys.argv
            sys.argv = [
                "init_generation.py",
                str(module_dir),
                "--submodule",
                "告警核实",
                "--output-dir",
                str(shared_out),
            ]
            try:
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(init_generation.main(), 0)
            finally:
                sys.argv = old_argv

            layout = resolve_module_layout(module_dir, None, None)
            with self.assertRaises(WorkflowError) as ctx:
                load_state(shared_out, layout, ("MOD-07-02-01-告警列表",))
            self.assertIn("different submodule scope", str(ctx.exception))

    def test_end_to_end_adaptive_generation_for_single_submodule_with_sibling_pending_q(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            module_dir = create_multi_submodule_workspace(Path(temp))
            config = run_generation.RunnerConfig(
                module_dir=module_dir,
                manifest=None,
                preanalysis_dir=None,
                output_dir=None,
                workdir=Path(temp),
                logs_dir=None,
                codex_bin="codex",
                model=None,
                profile=None,
                sandbox="read-only",
                max_rsu_turns=None,
                pipeline_architecture="module-baseline",
                baseline_only=True,
                submodules=("告警核实",),
            )

            def fake_worker(cfg, run_dir, turn_number, phase, prompt, scope_id, **kwargs):
                # Prompt must restrict RSU list, questions, materialized cards, and ledger to 告警核实.
                self.assertIn("MOD-07-02-02-告警核实", prompt)
                ledger_section = prompt.split("## Required context disposition ledger", 1)[1].split(
                    "## Exact semantic output schema", 1
                )[0]
                self.assertIn('"FC-001"', ledger_section)
                self.assertIn('"Q-001"', ledger_section)
                self.assertNotIn('"FC-002"', ledger_section)
                self.assertNotIn('"Q-002"', ledger_section)

                rsu_section = prompt.split("## RSU 清单", 1)[1].split("## 语义输出边界", 1)[0]
                self.assertIn("| RSU-002 |", rsu_section)
                self.assertNotIn("| RSU-001 |", rsu_section)
                self.assertNotIn("| RSU-003 |", rsu_section)

                q_section = prompt.split("## 相关问题（仅 RSU 实际引用）", 1)[1].split("## RSU 清单", 1)[0]
                self.assertIn("### Q-001", q_section)
                self.assertNotIn("### Q-002", q_section)
                self.assertNotIn("### FC-002", prompt)

                # Extract packet_sha256 from prompt
                marker = "packet_sha256 must be "
                start = prompt.index(marker) + len(marker)
                packet_sha = prompt[start : start + 64]

                payload = {
                    "schema": SEMANTIC_BASELINE_SCHEMA,
                    "packet_sha256": packet_sha,
                    "rsus": [
                        {
                            "rsu_id": "RSU-002",
                            "status": "generated",
                            "candidate_keys": ["k1"],
                            "reason": "",
                        }
                    ],
                    "candidates": [
                        {
                            "key": "k1",
                            "primary_rsu": "RSU-002",
                            "source_rsus": ["RSU-002"],
                            "test_item": "告警核实提交",
                            "test_point": "在告警核实弹窗填写核实信息并点击提交，系统保存核实记录并将当前用户对应比赛状态更新为已核实。",
                            "remarks": "",
                            "question_refs": ["Q-001"],
                            "context_refs": ["SRC-GLOBAL", "SRC-MOD", "CTX", "FC-001"],
                            "data_closure_refs": [],
                            "derivation": "原文内容：点击提交后保存核实信息，更新当前用户对应比赛为已核实。",
                        }
                    ],
                    "complex_scopes": [],
                    "context_dispositions": [
                        {
                            "resource_type": "context",
                            "resource_id": "FC-001",
                            "rsu_ids": ["RSU-002"],
                            "candidate_keys": ["k1"],
                            "disposition": "generated",
                            "reason": "由 k1 覆盖核实保存链路。",
                        },
                        {
                            "resource_type": "question",
                            "resource_id": "Q-001",
                            "rsu_ids": ["RSU-002"],
                            "candidate_keys": ["k1"],
                            "disposition": "absorbed",
                            "reason": "当前用户身份口径由 k1 体现。",
                        },
                    ],
                }
                msg_path = run_dir / f"turn-{turn_number}.json"
                msg_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
                return run_generation.CodexTurnResult(
                    returncode=0,
                    jsonl_log=run_dir / "log.jsonl",
                    stderr_log=run_dir / "err.log",
                    last_message=msg_path,
                    tool_calls=0,
                    thread_id="thread-sub-1",
                )

            result = run_adaptive(config, run_generation.initialize_generation, fake_worker)
            out_dir = (module_dir / "test-points" / "MOD-07-02-02-告警核实").resolve()
            self.assertEqual(result.state_file, out_dir / "generation-state.json")
            self.assertTrue((out_dir / "by-rsu" / "RSU-002.md").is_file())
            self.assertFalse((out_dir / "by-rsu" / "RSU-001.md").exists())
            self.assertFalse((out_dir / "by-rsu" / "RSU-003.md").exists())

            final_md = (out_dir / "module-test-points.md").read_text(encoding="utf-8")
            self.assertIn("MOD-07-02-02-告警核实", final_md)
            self.assertIn("RSU-002", final_md)
            self.assertNotIn("RSU-001", final_md)
            self.assertNotIn("RSU-003", final_md)

            coverage_md = (out_dir / "coverage-matrix.md").read_text(encoding="utf-8")
            self.assertIn("| RSU-002 |", coverage_md)
            self.assertNotIn("| RSU-001 |", coverage_md)
            self.assertNotIn("| RSU-003 |", coverage_md)

            # Verify out-of-scope RSU reference is strictly rejected by validator.
            layout = resolve_module_layout(module_dir, None, None)
            model = parse_module(layout, ["告警核实"])
            bad_semantic = {
                "schema": SEMANTIC_BASELINE_SCHEMA,
                "packet_sha256": "a" * 64,
                "rsus": [
                    {"rsu_id": "RSU-002", "status": "generated", "candidate_keys": ["k1"], "reason": ""}
                ],
                "candidates": [
                    {
                        "key": "k1",
                        "primary_rsu": "RSU-002",
                        "source_rsus": ["RSU-002", "RSU-001"],
                        "test_item": "越界测试",
                        "test_point": "引用了范围外 RSU-001。",
                        "remarks": "",
                        "question_refs": [],
                        "context_refs": ["SRC-GLOBAL", "SRC-MOD", "CTX"],
                        "data_closure_refs": [],
                        "derivation": "原文内容：测试。",
                    }
                ],
                "complex_scopes": [],
                "context_dispositions": [],
            }
            with self.assertRaises(WorkflowError):
                validate_semantic_baseline_result(bad_semantic, model, "a" * 64, baseline_only=True)

    def test_manifest_allows_module_root_requirement_pack_single_source(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            module_dir = create_multi_submodule_workspace(Path(temp))
            preanalysis = module_dir / "preanalysis"
            pack_content = (preanalysis / "00-module-requirement-pack.md").read_text(encoding="utf-8")
            (module_dir / "00-module-requirement-pack.md").write_text(pack_content, encoding="utf-8")
            (preanalysis / "00-module-requirement-pack.md").unlink()
            manifest_path = preanalysis / "preanalysis-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["artifacts"]["module_requirement"] = "../00-module-requirement-pack.md"
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

            layout = resolve_module_layout(module_dir, None, None)
            self.assertEqual(
                layout.artifact_paths["00-module-requirement-pack.md"],
                (module_dir / "00-module-requirement-pack.md").resolve(),
            )


if __name__ == "__main__":
    unittest.main()
