from __future__ import annotations

import sys
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import validate_preanalysis as validator  # noqa: E402


class ReadyDataClosureWordingTests(unittest.TestCase):
    def test_ignores_domain_status_literals_and_resource_index(self) -> None:
        card = (
            "# DC-004 标准化比赛预览\n\n"
            "## 引用入口\n\n"
            "| 资源 ID | 可点击文件 | 用途 |\n"
            "| --- | --- | --- |\n"
            "| Q-INDEX | [待确认问题清单](<../03-clarification-questions.md>) | 已有与待确认问题 |\n\n"
            "## 定位\n\n"
            "- 状态：`ready`\n\n"
            "## 查询与断言契约\n\n"
            "| 用途 | 查询入口 | 断言口径 | 空结果含义 | 依据 |\n"
            "| --- | --- | --- | --- | --- |\n"
            "| 标准预览 | GET `/match-preview` | 枚举兜底返回 `未知状态` 或“未知状态”；支持“待确认”及未知状态码和未知码映射。 | 无数据返回空数组 | SRC-CODE |\n\n"
            "## 当前缺口\n\n"
            "- 无\n"
        )
        self.assertFalse(validator.has_unresolved_dc_wording(card))

    def test_detects_real_unresolved_contract_wording_in_body(self) -> None:
        for phrase in ("物理表名未知", "过滤条件待确认", "清理口径未提供"):
            card = (
                "# DC-001 示例\n\n"
                "## 定位\n\n"
                "- 状态：`ready`\n\n"
                "## 表角色\n\n"
                f"当前{phrase}。\n\n"
                "## 当前缺口\n\n"
                "- 无\n"
            )
            with self.subTest(phrase=phrase):
                self.assertTrue(validator.has_unresolved_dc_wording(card))


if __name__ == "__main__":
    unittest.main()
