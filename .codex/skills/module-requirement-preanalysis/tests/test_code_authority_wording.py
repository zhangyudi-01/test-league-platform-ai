from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import validate_preanalysis as validator  # noqa: E402


class CodeAuthorityWordingTests(unittest.TestCase):
    def test_detects_code_as_authority_phrases(self) -> None:
        samples = [
            "实际执行以 SEventRepository 实现与实库结构为准。",
            "后续预期应以 `SEventRepository` 为准。",
            "开赛时间以主列表原型与后端为准。",
            "过滤条件以现行代码为准。",
            "预期以旧测试脚本 SQL 为准。",
            "过滤条件按现行代码实现为准。",
            "跨表字段归属按后端 SQL 为准。",
            "接口不得返回空对象，其余过滤条件以现行代码为准。",
            "并非只看需求，而是按现行代码实现为准。",
        ]
        for line in samples:
            text = "# 示例\n\n## 正文\n\n" + line + "\n"
            findings = validator.find_code_authority_wording(text)
            with self.subTest(line=line):
                self.assertEqual(len(findings), 1)
                self.assertEqual(findings[0][0], 5)
                self.assertTrue(findings[0][1].startswith(("以", "按")))
                self.assertTrue(findings[0][1].endswith("为准"))

    def test_ignores_negations_user_confirmations_quotes_fences_and_resource_index(self) -> None:
        text = (
            "# 示例\n\n"
            "## 引用入口\n\n"
            "| 资源 ID | 可点击文件 | 用途 |\n"
            "|---|---|---|\n"
            "| SRC-CODE | [Repo](./repo.java) | 以 SEventRepository 实现为准的旧备注忽略 |\n\n"
            "## 资源索引\n\n"
            "| 资源 ID | 可点击文件 | 用途 |\n"
            "|---|---|---|\n"
            "| SRC-CODE-2 | [Repo2](./repo2.java) | 按 SMatchService 实现为准的索引说明忽略 |\n\n"
            "## 边界与逻辑\n\n"
            "- 不得以代码实现为准，亦不以现行 SQL 为准，并非以后端实现为准，不要按旧测试脚本为准。\n"
            "- 严禁写为“以代码/实现/SQL 为准”或「以旧测试脚本为准」。\n"
            "- 用户确认存量旧功能以现行后端实现为准（例外记录）。\n"
            "- 产品确认跨表字段归属按现行代码实现为准（已回填并沉淀到 global/project-context.md）。\n"
            "- 业务预期仍以 PRD「开售后且来源为贝泰/纳米」定义为准。\n\n"
            "```text\n"
            "以 SEventRepository 实际 SQL 为准\n"
            "```\n"
        )
        self.assertEqual(validator.find_code_authority_wording(text), [])

    def test_validator_warns_without_failing_on_context_fc_and_dc(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            module_root = root / "MOD-99-示例"
            pre_dir = module_root / "preanalysis"
            (pre_dir / "context-cards").mkdir(parents=True)
            (pre_dir / "data-closures").mkdir(parents=True)

            (root / "global.md").write_text("# 全局上下文\n", encoding="utf-8")
            (module_root / "00-module-requirement-pack.md").write_text(
                "# 示例需求\n\n## 业务规则\n\n1. 点击查询按钮展示列表数据。\n",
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
                "## 分析流程\n\n1. 先读全文再拆 RSU。\n\n"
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
                "| FC-001 | [链路](./context-cards/FC-001-链路.md) | 链路 |\n"
                "| DC-INDEX | [闭包索引](./data-closures/README.md) | 索引 |\n"
                "| DC-001 | [闭包](./data-closures/DC-001-闭包.md) | 闭包 |\n\n"
                "## 当前阶段边界\n\n- 仅示例模块。\n\n"
                "## 资料优先级\n\n1. `SRC-MOD`。\n\n"
                "## 模块在需求全文中的背景与定位\n\n- 示例。\n\n"
                "## 模块目标与能力\n\n- 查询列表。\n\n"
                "## 已确认的详细逻辑\n\n"
                "### 主链路\n\n```text\n查询 -> 展示\n```\n\n"
                "### 逻辑说明\n\n1. 查询逻辑以现行代码为准。\n\n"
                "## 已确认的理解边界\n\n- 示例。\n\n"
                "## 接口契约边界\n\n- 无。\n\n"
                "## 原文、上下文和验证信息的边界\n\n"
                "| 信息类型 | 保存位置 | 示例 |\n|---|---|---|\n"
                "| 原文单元 | `02-sentence-test-point-map.md` | RSU |\n\n"
                "## 后续测试点生成输入规则\n\n### 固定输入\n\n"
                "1. `SRC-GLOBAL` 全文。\n2. `SRC-MOD` 全文。\n"
                "3. 模块背景与详细逻辑。\n4. 当前 `RSU-ID` 映射行。\n\n"
                "### 动态输入\n\n1. 按当前 RSU 声明加载。\n\n"
                "## 当前缺口\n\n- 无\n",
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
                "| FC-001 | [链路](./context-cards/FC-001-链路.md) | 链路 |\n"
                "| DC-INDEX | [闭包索引](./data-closures/README.md) | 索引 |\n"
                "| DC-001 | [闭包](./data-closures/DC-001-闭包.md) | 闭包 |\n\n"
                "## 当前模块原文单元\n\n"
                "### 原文结构与拆分决策\n\n"
                "| 来源范围 | 语义角色 | 拆分处理 | 对应 RSU | 判定理由 |\n|---|---|---|---|---|\n"
                "| SRC-MOD > 业务规则 1 | independent-contract | one-rsu | RSU-001 | 完整规则 |\n\n"
                "### RSU 映射\n\n"
                "| RSU-ID | 父级条件（原文） | 原文内容 | 来源 | 来源定位 | 相关上下文 | 相关问题 | 状态 |\n"
                "|---|---|---|---|---|---|---|---|\n"
                "| RSU-001 | 无 | 点击查询按钮展示列表数据。 | SRC-MOD | 业务规则 1 | FC-001、DC-001 | 无 | captured |\n\n"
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
                "| Q-ID | 关联原文/上下文 | 状态 | 人工确认结论 | 回填结果 |\n|---|---|---|---|---|\n\n"
                "## 待确认问题\n\n"
                "| Q-ID | 关联来源 | 状态 | 问题 | 未确认时的处理 |\n|---|---|---|---|---|\n\n"
                "## 已确认的模块逻辑摘要\n\n- 示例。\n\n"
                "## 执行准备项\n\n- 无。\n\n"
                "## 回填规则\n\n- 人工确认后回填。\n",
                encoding="utf-8",
            )
            (pre_dir / "context-cards" / "README.md").write_text(
                "# Context Cards\n\n## 卡片索引\n\n"
                "| Card ID | 类型 | 可点击文件 | 职责 |\n|---|---|---|---|\n"
                "| FC-001 | 链路 | [链路](./FC-001-链路.md) | 查询链路 |\n\n"
                "## 使用规则\n\n按需创建。\n",
                encoding="utf-8",
            )
            (pre_dir / "context-cards" / "FC-001-链路.md").write_text(
                "# FC-001 链路\n\n"
                "## 引用入口\n\n"
                "| 资源 ID | 可点击文件 | 用途 |\n|---|---|---|\n"
                "| SRC-MOD | [需求](../../00-module-requirement-pack.md) | 需求 |\n\n"
                "## 定位\n\n- 作用域：示例\n\n"
                "## 关联来源\n\n- SRC-MOD\n\n"
                "## 实现说明\n\n- 排序逻辑以 `SMatchService` 为准。\n\n"
                "## 当前边界\n\n- 无\n",
                encoding="utf-8",
            )
            (pre_dir / "data-closures" / "README.md").write_text(
                "# Data Closures\n\n"
                "## 闭包索引\n\n"
                "| DC-ID | 业务数据闭包 | 可点击文件 | 状态 | 关联 RSU | 来源资源 |\n|---|---|---|---|---|---|\n"
                "| DC-001 | 闭包 | [闭包](./DC-001-闭包.md) | `ready` | RSU-001 | SRC-MOD |\n\n"
                "## 状态定义\n\n- `ready`：闭合。\n\n"
                "## 使用规则\n\n- 最小路径。\n",
                encoding="utf-8",
            )
            (pre_dir / "data-closures" / "DC-001-闭包.md").write_text(
                "# DC-001 闭包\n\n"
                "## 引用入口\n\n"
                "| 资源 ID | 可点击文件 | 用途 |\n|---|---|---|\n"
                "| SRC-MOD | [需求](../../00-module-requirement-pack.md) | 需求 |\n\n"
                "## 定位\n\n- 状态：`ready`\n\n"
                "## 关联范围\n\n- 关联 RSU：RSU-001\n\n"
                "## 闭包目标\n\n查询闭环。\n\n"
                "## 输入与输出\n\n"
                "| 方向 | 逻辑对象 | 物理载体/字段 | 约束 | 依据 |\n|---|---|---|---|---|\n"
                "| 输出 | 列表 | `t.id` | 非空 | SRC-MOD |\n\n"
                "## 关系图\n\n```mermaid\nflowchart LR\n  T001[\"t\"]\n```\n\n"
                "## 表角色\n\n"
                "| Table ID | 物理表 | 职责 | 访问模式 | 主键/自然键 | 关键字段 | 数据所有权 |\n|---|---|---|---|---|---|---|\n"
                "| T-001 | `t` | 主表 | 只读 | `id` | `id` | 测试 |\n\n"
                "## 连接与过滤契约\n\n"
                "| Edge ID | From | To | Join Predicate | 基数 | 附加过滤 | 依据 |\n|---|---|---|---|---|---|---|\n"
                "| E-001 | T-001 | T-001 | 自查询 | 1..1 | 过滤条件以 `SEventRepository` 实际 SQL 为准 | SRC-MOD |\n\n"
                "## 数据状态与准备契约\n\n"
                "| Profile ID | 数据状态目标 | 准备策略 | 预期推导 | 清理策略 |\n|---|---|---|---|---|\n"
                "| DP-001 | 默认 | 插入一条 | 返回一条 | 删除 |\n\n"
                "## 查询与断言契约\n\n"
                "| 用途 | 查询入口 | 断言口径 | 空结果含义 | 依据 |\n|---|---|---|---|---|\n"
                "| 查询 | `GET /list` | 返回列表 | 空数组 | SRC-MOD |\n\n"
                "## 清理与隔离\n\n- 清理。\n\n"
                "## 当前缺口\n\n- 无\n",
                encoding="utf-8",
            )

            buf = io.StringIO()
            old_argv = sys.argv[:]
            try:
                sys.argv = ["validate_preanalysis.py", str(pre_dir), "--require-canonical-layout"]
                with contextlib.redirect_stdout(buf):
                    exit_code = validator.main()
            finally:
                sys.argv = old_argv

            output = buf.getvalue()
            self.assertEqual(exit_code, 0, msg=output)
            self.assertIn("errors=0, warnings=3", output)
            self.assertIn("possible code-as-authority wording '以现行代码为准'", output)
            self.assertIn("possible code-as-authority wording '以 SMatchService 为准'", output)
            self.assertIn("possible code-as-authority wording '以 SEventRepository 实际 SQL 为准'", output)


if __name__ == "__main__":
    unittest.main()
