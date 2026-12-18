"""Unit tests for tools/dingtalk_wiki (probe, search, selective fetch, color highlighting, mark carrying)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dingtalk_wiki.md_highlighter import (
    apply_background_marks,
    carry_existing_marks,
    inspect_markdown_colors,
    localize_markdown_images,
    normalize_color,
)
from dingtalk_wiki.wiki_tool import fetch_node, parse_mark_bg_specs, probe_wiki, resolve_dest_dir, search_wiki


class TestMarkdownHighlighter(unittest.TestCase):
    def test_normalize_colors_and_inspect(self) -> None:
        self.assertEqual(normalize_color("#e4eddb"), "#E4EDDB")
        self.assertEqual(normalize_color("rgb(255, 245, 184)"), "#FFF5B8")
        self.assertEqual(normalize_color("#abc"), "#AABBCC")

        md = (
            '23. <span style="color: ; background-color: #E4EDDB;">关注比赛统计：（15）</span>\n'
            '24. <span style="background-color: rgb(255, 245, 184);">开奖时间顺延规则</span>\n'
            '25. <span style="background-color: #E4EDDB;">~~已废弃内容~~</span>\n'
        )
        rep = inspect_markdown_colors(md)
        by_col = {c["color"]: c for c in rep["colors"]}
        self.assertEqual(by_col["#E4EDDB"]["totalSpans"], 2)
        self.assertEqual(by_col["#E4EDDB"]["nonStrikeSpans"], 1)
        self.assertEqual(by_col["#FFF5B8"]["totalSpans"], 1)

    def test_apply_marks_merges_adjacent_skips_strike_and_handles_tables(self) -> None:
        md = (
            '22. <span style="background-color: #BFBFBF;">~~点击置顶图标~~</span>\n'
            '23. <span style="color: ; background-color: #E4EDDB;">关注比赛</span><span style="background-color: #E4EDDB;">统计：（15）</span>\n'
            '24. <span style="color: ;">普通文本</span>与<span style="background-color: #FFF8B9;">变更内容</span>\n'
            '| 列1 | <span style="background-color: #E4EDDB;">单元格A</span> | <span style="background-color: #E4EDDB;">单元格B</span> |\n'
        )
        out, stats = apply_background_marks(md, {"#E4EDDB": "✅", "#FFF8B9": "⭐"})
        self.assertNotIn("<span", out)
        self.assertIn("22. ~~点击置顶图标~~", out)
        self.assertIn("23. ✅关注比赛统计：（15）✅", out)
        self.assertIn("24. 普通文本与⭐变更内容⭐", out)
        self.assertIn("| 列1 | ✅单元格A✅ | ✅单元格B✅ |", out)
        self.assertEqual(stats["mergedAdjacent"], 1)

    def test_carry_existing_marks_block_inline_table_and_dedup(self) -> None:
        old_md = (
            "### ✅竞彩赛程监控(13)✅\n"
            "#### ✅（1）比赛列表\n"
            "1. 普通行\n"
            "8. 点击列表中的备注，弹出备注框，详见后续章节。✅\n"
            "#### （6）修改详情（13）\n"
            "5. 已确认时，【备注】、✅【修改】✅按钮可用。\n"
            "5. ✅【匹配纳米数据源】（十三）\n"
            "| ✅基础信息管理✅ | ✅竞彩赛事匹配✅ |\n"
        )
        new_md = (
            "### 竞彩**赛程监控(13)**\n"
            "#### **（1）比赛列表**\n"
            "1. 普通行\n"
            "8. 点击列表中的备注，弹出备注框，详见后续章节。\n"
            "#### **（6）修改详情（13）**\n"
            "5. 已确认时，【备注】、【修改】按钮可用。\n"
            "5. ✅【匹配纳米数据源】（十三）✅\n"
            "| 基础信息管理 | 竞彩赛事匹配 |\n"
        )
        out, report = carry_existing_marks(new_md, old_md)
        self.assertEqual(report["unmatchedCount"], 0, report)
        self.assertEqual(report["alreadyMarkedCount"], 1)
        self.assertIn("### ✅竞彩**赛程监控(13)**✅", out)
        self.assertIn("#### ✅**（1）比赛列表**", out)
        self.assertIn("8. 点击列表中的备注，弹出备注框，详见后续章节。✅", out)
        self.assertIn("5. 已确认时，【备注】、✅【修改】✅按钮可用。", out)
        self.assertIn("5. ✅【匹配纳米数据源】（十三）✅", out)
        self.assertNotIn("✅✅", out)
        self.assertIn("| ✅基础信息管理✅ | ✅竞彩赛事匹配✅ |", out)

        # Newly struck-out line in newer PRD must NOT have ✅ carried back onto it
        out_strike, rep_strike = carry_existing_marks("14. ~~已废弃需求~~\n", "14. ✅已废弃需求✅\n")
        self.assertEqual(out_strike, "14. ~~已废弃需求~~\n")
        self.assertEqual(rep_strike["unmatchedCount"], 0)

    def test_localize_markdown_images_downloads_reuses_and_rewrites(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            assets_dir = Path(td) / "assets"
            url1 = "https://alidocs2.oss-cn-zhangjiakou.aliyuncs.com/res/abc/img/12c48c2d-c1d7-4a1a-b9f2-c3a61a68732f.png?Expires=123&Signature=xyz"
            md = f'原型图：\n![image.png]({url1} "")\n重复引用：![img]({url1})\n'
            calls: list[str] = []

            def fake_fetch(u: str) -> tuple[bytes, str]:
                calls.append(u)
                return b"\x89PNG\r\n\x1a\nfake", "image/png"

            out1, st1 = localize_markdown_images(md, assets_dir, fetcher=fake_fetch)
            self.assertEqual(st1["totalRefs"], 2)
            self.assertEqual(st1["uniqueUrls"], 1)
            self.assertEqual(st1["downloaded"], 1)
            self.assertEqual(st1["failed"], 0)
            self.assertEqual(len(calls), 1)
            self.assertIn("![image.png](assets/12c48c2d-c1d7-4a1a-b9f2-c3a61a68732f.png)", out1)
            self.assertNotIn("Expires=", out1)
            self.assertTrue((assets_dir / "12c48c2d-c1d7-4a1a-b9f2-c3a61a68732f.png").is_file())

            # Second run reuses existing file without re-downloading
            out2, st2 = localize_markdown_images(md, assets_dir, fetcher=fake_fetch)
            self.assertEqual(st2["reused"], 1)
            self.assertEqual(st2["downloaded"], 0)
            self.assertEqual(len(calls), 1)
            self.assertEqual(out1, out2)


class TestDingTalkWikiTool(unittest.TestCase):
    def test_parse_mark_bg_specs(self) -> None:
        self.assertEqual(parse_mark_bg_specs(["#e4eddb"]), {"#E4EDDB": "✅"})
        self.assertEqual(parse_mark_bg_specs(["#E4EDDB=✅,#FFF8B9=⭐"]), {"#E4EDDB": "✅", "#FFF8B9": "⭐"})

    def test_resolve_dest_dir_stays_inside_project(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ok = resolve_dest_dir("global/source-materials/current-requirement", project_root=root)
            self.assertEqual(ok, (root / "global" / "source-materials" / "current-requirement").resolve())
            with self.assertRaises(ValueError):
                resolve_dest_dir("../escape", project_root=root)

    def test_probe_and_search(self) -> None:
        def fake_dws(args, **kwargs):
            if "+space-get" in args:
                return {"ok": True, "data": {"name": "赛事服务大平台文档库"}}
            if "+node-list" in args:
                return {"ok": True, "outcome": "success", "data": {"autoPageComplete": True, "nodes": [{"nodeId": "f1", "name": "产品&需求", "nodeType": "folder", "hasChildren": True}]}}
            if "+feed-list" in args:
                return {"ok": True, "data": {"feeds": []}}
            if "+node-search" in args:
                return {"ok": True, "data": {"autoPageComplete": True, "nodes": [{"nodeId": "n1", "name": "竞彩需求", "nodeType": "file", "extension": "adoc"}]}}
            return {"ok": False}

        with mock.patch("dingtalk_wiki.wiki_tool.run_dws_json", side_effect=fake_dws):
            p = probe_wiki("ws1")
            self.assertEqual(p["status"], "ok")
            self.assertEqual(p["nodeCount"], 1)

            s = search_wiki("ws1", "竞彩")
            self.assertEqual(s["status"], "ok")
            self.assertEqual(s["count"], 1)

    def test_fetch_node_with_color_marks_and_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            dest = root / "global" / "source-materials" / "current-requirement"

            def fake_dws(args, **kwargs):
                if "+node-get" in args:
                    return {
                        "ok": True,
                        "data": {
                            "nodeId": "n123",
                            "workspaceId": "ws1",
                            "name": "需求说明书",
                            "nodeType": "file",
                            "extension": "adoc",
                        },
                    }
                if "+export" in args:
                    out_idx = args.index("--output") + 1
                    out_file = root / args[out_idx]
                    out_file.parent.mkdir(parents=True, exist_ok=True)
                    out_file.write_text('# 需求说明书\n1. <span style="background-color: #E4EDDB;">新增功能</span>\n', encoding="utf-8")
                    return {"ok": True, "complete": True, "status": "success"}
                return {"ok": False}

            with mock.patch("dingtalk_wiki.wiki_tool.run_dws_json", side_effect=fake_dws):
                res = fetch_node(
                    "n123",
                    "ws1",
                    dest,
                    include_media=False,
                    output_name="自定义名.md",
                    mark_bg={"#E4EDDB": "✅"},
                    project_root=root,
                )
                self.assertEqual(res["status"], "ok")
                out_file = dest / "自定义名.md"
                self.assertTrue(out_file.is_file())
                content = out_file.read_text(encoding="utf-8")
                self.assertIn("1. ✅新增功能✅", content)
                self.assertNotIn("<span", content)
                self.assertEqual(list(root.glob(".dws_stage_*")), [])
                self.assertFalse((root / "global" / "kb").exists())


if __name__ == "__main__":
    unittest.main()
