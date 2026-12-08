from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


TOOL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL_DIR))

import db_inspect  # noqa: E402


SAMPLE_DDL = (
    "CREATE TABLE `r_sporttery_basic_data` (\r\n"
    "  `relation_id` bigint NOT NULL AUTO_INCREMENT COMMENT '关联ID AUTO_INCREMENT=9',\r\n"
    "  `sport_id` int NOT NULL COMMENT '运动项目ID',\r\n"
    "  PRIMARY KEY (`relation_id`) USING BTREE\r\n"
    ") ENGINE=InnoDB AUTO_INCREMENT=104 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin COMMENT='匹配关系表'\r\n"
)


class DbInspectTests(unittest.TestCase):
    def test_normalize_ddl_strips_table_auto_increment_only(self) -> None:
        normalized = db_inspect.normalize_ddl(SAMPLE_DDL)
        self.assertNotIn("AUTO_INCREMENT=104", normalized)
        self.assertIn("`relation_id` bigint NOT NULL AUTO_INCREMENT", normalized)
        self.assertIn("ENGINE=InnoDB DEFAULT CHARSET=utf8mb4", normalized)
        self.assertNotIn("\r", normalized)

    def test_validate_table_name_allows_valid_and_rejects_unsafe(self) -> None:
        self.assertEqual(
            db_inspect.validate_table_name(" r_sporttery_basic_data "),
            "r_sporttery_basic_data",
        )
        for bad in ("", "   ", "a b", "a;DROP TABLE x", "`m_competition`", "a-b", "t.c"):
            with self.subTest(bad=bad):
                with self.assertRaises(db_inspect.DbInspectError):
                    db_inspect.validate_table_name(bad)

    def test_discover_config_path_priority(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            root_cfg = root / "database.toml"
            docs_cfg = root / "global" / "source-materials" / "database-docs" / "database.toml"
            env_cfg = root / "env.toml"
            explicit_cfg = root / "explicit.toml"

            docs_cfg.parent.mkdir(parents=True)
            for path in (root_cfg, docs_cfg, env_cfg, explicit_cfg):
                path.write_text("[database]\nhost='h'\nport=3306\ndatabase='d'\nuser='u'\npassword='p'\n", encoding="utf-8")

            self.assertEqual(
                db_inspect.discover_config_path(explicit_cfg, repo_root=root, env={"DB_CONFIG_PATH": str(env_cfg)}),
                explicit_cfg.resolve(),
            )
            self.assertEqual(
                db_inspect.discover_config_path(None, repo_root=root, env={"DB_CONFIG_PATH": str(env_cfg)}),
                env_cfg.resolve(),
            )
            self.assertEqual(
                db_inspect.discover_config_path(None, repo_root=root, env={}),
                docs_cfg.resolve(),
            )
            docs_cfg.unlink()
            self.assertEqual(
                db_inspect.discover_config_path(None, repo_root=root, env={}),
                root_cfg.resolve(),
            )

    def test_format_table_markdown_contains_columns_indexes_and_timestamp(self) -> None:
        detail = {
            "database": "test2_newgoal",
            "table": "r_sporttery_basic_data",
            "fetched_at": "2026-12-02 15:00:00",
            "table_comment": "竞彩关系",
            "engine": "InnoDB",
            "collation": "utf8mb4_bin",
            "columns": [
                {
                    "name": "relation_id",
                    "type": "bigint",
                    "nullable": "NO",
                    "default": None,
                    "extra": "auto_increment",
                    "collation": "",
                    "comment": "主键",
                }
            ],
            "indexes": [
                {"name": "PRIMARY", "unique": True, "type": "BTREE", "columns": ["relation_id"]},
                {"name": "uk_rel", "unique": True, "type": "BTREE", "columns": ["sport_id", "league_id"]},
            ],
        }
        live_md = db_inspect.format_table_markdown(detail, offline=False)
        self.assertIn("live @ 2026-12-02 15:00:00", live_md)
        self.assertIn("`relation_id`", live_md)
        self.assertIn("PRIMARY", live_md)
        self.assertIn("UNIQUE", live_md)
        self.assertIn("`uk_rel`", live_md)

        cached_md = db_inspect.format_table_markdown(detail, offline=True)
        self.assertIn("[OFFLINE CACHE @ 2026-12-02 15:00:00]", cached_md)

    def test_offline_and_live_fallback_and_live_only_behavior(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = Path(tmp) / ".cache"
            detail = {
                "database": "test2_newgoal",
                "table": "m_competition",
                "fetched_at": "2026-12-02 12:00:00",
                "table_comment": "赛事",
                "engine": "InnoDB",
                "collation": "utf8mb4_bin",
                "columns": [
                    {
                        "name": "competition_id",
                        "type": "int",
                        "nullable": "NO",
                        "default": None,
                        "extra": "auto_increment",
                        "collation": "",
                        "comment": "ID",
                    }
                ],
                "indexes": [
                    {"name": "PRIMARY", "unique": True, "type": "BTREE", "columns": ["competition_id"]},
                ],
                "ddl_normalized": "CREATE TABLE `m_competition` (\n  `competition_id` int NOT NULL\n)",
            }
            db_inspect._write_json_file(db_inspect.table_cache_path(cache_dir, "m_competition"), detail)

            # 1) --offline reads cache cleanly and marks [OFFLINE CACHE @ ...]
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = db_inspect.main(["show", "--offline", "--cache-dir", str(cache_dir), "m_competition"])
            self.assertEqual(rc, 0)
            self.assertIn("[OFFLINE CACHE @ 2026-12-02 12:00:00]", out.getvalue())
            self.assertIn("`competition_id`", out.getvalue())

            # 2) connection failure falls back to cache without leaking secrets
            out, err = io.StringIO(), io.StringIO()
            with patch.object(
                db_inspect,
                "_try_connect",
                return_value=(None, None, "OperationalError: unreachable"),
            ):
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    rc = db_inspect.main(["show", "--cache-dir", str(cache_dir), "m_competition"])
            self.assertEqual(rc, 0)
            self.assertIn("[OFFLINE CACHE @ 2026-12-02 12:00:00]", out.getvalue())
            self.assertIn("WARN:", err.getvalue())

            # 3) --live-only fails non-zero when live DB is unavailable
            out, err = io.StringIO(), io.StringIO()
            with patch.object(
                db_inspect,
                "_try_connect",
                return_value=(None, None, "OperationalError: unreachable"),
            ):
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    rc = db_inspect.main(["show", "--live-only", "--cache-dir", str(cache_dir), "m_competition"])
            self.assertNotEqual(rc, 0)
            self.assertIn("ERROR: live database unavailable", err.getvalue())

    def test_compute_ddl_diff_new_unchanged_and_changed(self) -> None:
        base = "CREATE TABLE `t` (\n  `id` int NOT NULL,\n  PRIMARY KEY (`id`)\n)"
        added = (
            "CREATE TABLE `t` (\n"
            "  `id` int NOT NULL,\n"
            "  `code` varchar(20) DEFAULT NULL,\n"
            "  PRIMARY KEY (`id`),\n"
            "  UNIQUE KEY `uk_code` (`code`)\n"
            ")"
        )
        status_new, msg_new = db_inspect.compute_ddl_diff("t", None, base)
        self.assertEqual(status_new, "NEW")
        self.assertIn("NEW (no prior cache)", msg_new)

        status_same, msg_same = db_inspect.compute_ddl_diff("t", base, base, "2026-12-01 00:00:00")
        self.assertEqual(status_same, "UNCHANGED")
        self.assertIn("UNCHANGED", msg_same)

        status_chg, msg_chg = db_inspect.compute_ddl_diff("t", base, added, "2026-12-01", "2026-12-02")
        self.assertEqual(status_chg, "CHANGED")
        self.assertIn("+  `code` varchar(20) DEFAULT NULL,", msg_chg)
        self.assertIn("+  UNIQUE KEY `uk_code` (`code`)", msg_chg)

    def test_filter_dict_rows_prefers_exact_match_then_substring(self) -> None:
        rows = [
            {"dict_key": "league_sport_id", "dict_value": "1", "dict_desc": "足球"},
            {"dict_key": "league_sport_id_extra", "dict_value": "9", "dict_desc": "其他"},
            {"dict_key": "s_match_status", "dict_value": "1000", "dict_desc": "未开赛(未入稿)"},
        ]
        exact = db_inspect.filter_dict_rows(rows, "league_sport_id")
        self.assertEqual(len(exact), 1)
        self.assertEqual(exact[0]["dict_key"], "league_sport_id")

        sub = db_inspect.filter_dict_rows(rows, "sport")
        self.assertEqual(len(sub), 2)


if __name__ == "__main__":
    unittest.main()
