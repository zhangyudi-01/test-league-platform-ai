"""Unit tests for requirement_splitter title normalization and dual-signal sprint audit."""
from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from requirement_splitter.docx_source import DocxSource
from requirement_splitter.mapper import DeterministicMapper, record_to_plan_dict
from requirement_splitter.markdown_source import MarkdownSource
from requirement_splitter.modules import ModuleTree
from requirement_splitter.sources import (
    ScopeResolver,
    SplitError,
    audit_sprint_headings,
    normalize_sprint_number,
    normalize_title,
)


class TestRequirementSplitterSprintSupport(unittest.TestCase):
    def test_normalize_title_strips_chinese_and_arabic_sprint_tags(self) -> None:
        self.assertEqual(normalize_title("**赛程批次管理列表（16）**"), "赛程批次管理列表")
        self.assertEqual(normalize_title("✅**导出赛程明细（16）**✅"), "导出赛程明细")
        self.assertEqual(normalize_title("✅赛程删除记录**（16）**✅"), "赛程删除记录")
        self.assertEqual(normalize_title("**数据报表（十六）**"), "数据报表")
        self.assertEqual(normalize_title("**操作日志（十七）**"), "操作日志")
        self.assertEqual(normalize_title("**系统权限（二十）**"), "系统权限")
        self.assertEqual(normalize_title("**某模块（第16轮）**"), "某模块")
        self.assertEqual(normalize_title("**赛程删除记录（第16轮冲刺）**"), "赛程删除记录")
        self.assertEqual(normalize_title("**赛程删除记录（第十六轮冲刺）**"), "赛程删除记录")
        self.assertEqual(normalize_title("**（1）周报报表列表**"), "周报报表列表")
        self.assertEqual(normalize_title("**（3）新增和修改周报页**"), "新增和修改周报页")

    def test_normalize_sprint_number_edge_cases(self) -> None:
        self.assertEqual(normalize_sprint_number(16), (16, "十六"))
        self.assertEqual(normalize_sprint_number("十六"), (16, "十六"))
        self.assertEqual(normalize_sprint_number("第十六轮"), (16, "十六"))
        self.assertEqual(normalize_sprint_number("第16轮冲刺"), (16, "十六"))
        self.assertEqual(normalize_sprint_number("第十六轮冲刺"), (16, "十六"))
        self.assertEqual(normalize_sprint_number("25"), (25, "二十五"))
        for bad in ("", "0", "100", "xyz", "第轮", "冲刺", True):
            with self.assertRaises(SplitError):
                normalize_sprint_number(bad)

    def test_audit_sprint_headings_dual_signal(self) -> None:
        md = (
            "# **产品详细功能说明**\n"
            "## **风险管理**\n"
            "### **操作记录**\n"
            "5. 时间精确至✅秒✅；\n"
            "## **北单赛程管理-其他菜单**\n"
            "### 赛程删除记录**（16）**\n"
            "1. 忘记涂背景色的新功能\n"
            "## **数据报表（16）**\n"
            "✅一级菜单“数据报表”，下设二级菜单“周报报表”、“月报报表”。✅\n"
            "### ✅**周报报表（16）**✅\n"
            "#### **（1）周报报表列表**\n"
            "2. ⭐已开售状态奖期⭐\n"
            "#### **（2）周报线上预览页**\n"
            "1. 预览详情\n"
            "## **北单赛程管理-赛程批次**\n"
            "### **草稿管理列表页（16）**\n"
            "1. ✅备注删除（16）✅\n"
            "2. 漏涂背景色的新规则（16）\n"
            "## **用户管理**\n"
            "### **角色管理**\n"
            "#### **（3）添加角色**\n"
            "| 赛程组 | ✅导出赛程明细✅ |\n"
            "# **非功能性需求**\n"
        )
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src_file = root / "prd.md"
            src_file.write_text(md, encoding="utf-8")
            mods_root = root / "modules"
            (mods_root / "MOD-05-北单赛程管理-赛程批次" / "MOD-05-07-草稿管理列表页").mkdir(parents=True)
            (mods_root / "MOD-17-北单赛程管理-其他菜单" / "MOD-17-02-赛程删除记录").mkdir(parents=True)
            (mods_root / "MOD-18-数据报表" / "MOD-18-01-周报报表" / "MOD-18-01-01-周报报表列表").mkdir(parents=True)

            source = MarkdownSource(src_file)
            modules = ModuleTree(mods_root, r"^(?P<prefix>MOD)-(?P<id>\d+(?:-\d+)*)-(?P<title>(?!\d+-).+)$")
            scope = ScopeResolver(source, ["产品详细功能说明"], ["非功能性需求"])
            records = DeterministicMapper(source, modules, scope).map_all()
            plan_modules = [record_to_plan_dict(r, source, modules, scope, None) for r in records]

            audit = audit_sprint_headings(source, scope, plan_modules, "16", write_scope="direct")
            by_path = {it["path"]: it for it in audit["items"]}

            self.assertEqual(by_path["风险管理 > 操作记录"]["signal"], "mark-only")
            self.assertEqual(by_path["风险管理 > 操作记录"]["covered_by"], [])

            self.assertEqual(by_path["北单赛程管理-其他菜单 > 赛程删除记录"]["signal"], "sprint-tag-only")
            self.assertEqual(by_path["北单赛程管理-其他菜单 > 赛程删除记录"]["covered_by"], ["MOD-17-02"])

            self.assertEqual(by_path["数据报表"]["signal"], "both")
            self.assertEqual(by_path["数据报表"]["covered_by"], ["MOD-18"])
            self.assertEqual(by_path["数据报表 > 周报报表"]["signal"], "both")
            self.assertEqual(by_path["数据报表 > 周报报表 > 周报报表列表"]["signal"], "inherited-tag+mark")
            self.assertEqual(by_path["数据报表 > 周报报表 > 周报报表列表"]["covered_by"], ["MOD-18-01-01"])
            # Inherited-tag child without direct marks must still be audited & flagged as uncovered
            self.assertEqual(by_path["数据报表 > 周报报表 > 周报线上预览页"]["signal"], "inherited-tag")
            self.assertEqual(by_path["数据报表 > 周报报表 > 周报线上预览页"]["covered_by"], [])
            uncovered_paths = [it["path"] for it in audit["uncovered_sprint_sections"]]
            self.assertIn("数据报表 > 周报报表 > 周报线上预览页", uncovered_paths)

            # Unmarked (16) body line inside an otherwise-marked section must be surfaced
            self.assertEqual(len(audit["unmarked_body_lines"]), 1)
            self.assertIn("漏涂背景色的新规则", audit["unmarked_body_lines"][0]["text"])

            self.assertEqual(by_path["用户管理 > 角色管理 > 添加角色"]["signal"], "mark-only")
            self.assertEqual(len(audit["sprint_tag_only"]), 1)
            self.assertEqual(len(audit["mark_only"]), 2)

            # Under write_scope="leaf", parent MOD-18 is not written, so 数据报表 is uncovered
            audit_leaf = audit_sprint_headings(source, scope, plan_modules, "16", write_scope="leaf")
            by_path_leaf = {it["path"]: it for it in audit_leaf["items"]}
            self.assertEqual(by_path_leaf["数据报表"]["covered_by"], [])

    def test_audit_sprint_headings_enclosing_leaf_and_docx_source(self) -> None:
        doc_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body>"
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>产品详细功能说明</w:t></w:r></w:p>'
            '<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t>数据报表（16）</w:t></w:r></w:p>'
            '<w:p><w:pPr><w:pStyle w:val="Heading3"/></w:pPr><w:r><w:t>✅周报报表（16）✅</w:t></w:r></w:p>'
            '<w:p><w:pPr><w:pStyle w:val="Heading4"/></w:pPr><w:r><w:t>（1）周报报表列表</w:t></w:r></w:p>'
            "<w:p><w:r><w:t>⭐已开售状态奖期⭐</w:t></w:r></w:p>"
            "</w:body></w:document>"
        )
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            docx_path = root / "prd.docx"
            with zipfile.ZipFile(docx_path, "w") as zf:
                zf.writestr("word/document.xml", doc_xml.encode("utf-8"))
            mods_root = root / "modules"
            # MOD-18-01 is a leaf covering all H4s beneath 周报报表
            (mods_root / "MOD-18-数据报表" / "MOD-18-01-周报报表").mkdir(parents=True)

            source = DocxSource(docx_path)
            modules = ModuleTree(mods_root, r"^(?P<prefix>MOD)-(?P<id>\d+(?:-\d+)*)-(?P<title>(?!\d+-).+)$")
            scope = ScopeResolver(source, ["产品详细功能说明"], [])
            records = DeterministicMapper(source, modules, scope).map_all()
            plan_modules = [record_to_plan_dict(r, source, modules, scope, None) for r in records]

            audit = audit_sprint_headings(source, scope, plan_modules, "16", write_scope="direct")
            by_path = {it["path"]: it for it in audit["items"]}
            # Enclosing leaf module MOD-18-01 must cover child H4 周报报表列表
            self.assertEqual(by_path["数据报表 > 周报报表 > 周报报表列表"]["covered_by"], ["MOD-18-01"])
            self.assertEqual(audit["uncovered_sprint_sections"], [])


if __name__ == "__main__":
    unittest.main()
