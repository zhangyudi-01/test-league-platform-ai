#!/usr/bin/env python3
"""Read-only live MySQL schema & dictionary inspector with local cache fallback."""

from __future__ import annotations

import argparse
import difflib
import fnmatch
import json
import os
import re
import sys
import tomllib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping

try:
    import pymysql
except ImportError:  # pragma: no cover - verified at runtime when connecting to MySQL
    pymysql = None  # type: ignore[assignment]


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CACHE_REL = Path(".cache") / "db-schema"
TABLE_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")
TABLE_AUTOINCREMENT_RE = re.compile(
    r"(?m)(^\)\s+[^;\n]*?)\s+AUTO_INCREMENT=\d+\b"
)


class DbInspectError(RuntimeError):
    """Domain error for config discovery, identifier validation, or cache misses."""


@dataclass(frozen=True)
class DbConnectionSettings:
    """Sanitized MySQL connection settings (never serialized to cache or logs)."""

    config_path: Path
    host: str
    port: int
    database: str
    user: str
    password: str
    charset: str = "utf8mb4"
    connect_timeout: int = 10
    read_timeout: int = 10


def validate_table_name(name: str) -> str:
    """Ensure table identifier contains only ASCII letters, digits, and underscores."""
    cleaned = name.strip()
    if not cleaned or TABLE_NAME_RE.fullmatch(cleaned) is None:
        raise DbInspectError(f"invalid table identifier: {name!r}")
    return cleaned


def normalize_ddl(ddl: str) -> str:
    """Normalize line endings and strip volatile table-level AUTO_INCREMENT noise."""
    normalized = ddl.replace("\r\n", "\n").replace("\r", "\n").strip()
    normalized = TABLE_AUTOINCREMENT_RE.sub(r"\1", normalized)
    lines = [line.rstrip() for line in normalized.splitlines()]
    return "\n".join(lines).strip()


def discover_config_path(
    explicit: Path | None = None,
    repo_root: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> Path:
    """Resolve database.toml path following explicit > env > docs > root order."""
    root = (repo_root or REPO_ROOT).resolve()
    environ = env if env is not None else os.environ

    if explicit is not None:
        candidate = explicit.expanduser().resolve()
        if not candidate.is_file():
            raise DbInspectError(f"database config file not found: {candidate}")
        return candidate

    env_raw = environ.get("DB_CONFIG_PATH", "").strip()
    if env_raw:
        candidate = Path(env_raw).expanduser().resolve()
        if not candidate.is_file():
            raise DbInspectError(f"DB_CONFIG_PATH target not found: {candidate}")
        return candidate

    candidates = (
        root / "global" / "source-materials" / "database-docs" / "database.toml",
        root / "database.toml",
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()

    searched = ", ".join(str(p) for p in candidates)
    raise DbInspectError(f"database.toml not found (searched: {searched})")


def load_db_settings(config_path: Path) -> DbConnectionSettings:
    """Parse TOML database config supporting [database] table or top-level keys."""
    try:
        raw = tomllib.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        raise DbInspectError(f"cannot parse database config {config_path}: {exc}") from exc

    section = raw.get("database") if isinstance(raw.get("database"), dict) else raw
    if not isinstance(section, dict):
        raise DbInspectError(f"invalid database config structure in {config_path}")

    required = ("host", "port", "database", "user", "password")
    missing = [key for key in required if section.get(key) in (None, "")]
    if missing:
        raise DbInspectError(f"missing required keys in {config_path}: {missing}")

    try:
        port = int(section["port"])
        connect_timeout = int(section.get("connect_timeout", 10))
        read_timeout = int(section.get("read_timeout", 10))
    except (TypeError, ValueError) as exc:
        raise DbInspectError(f"invalid numeric config in {config_path}: {exc}") from exc

    return DbConnectionSettings(
        config_path=config_path,
        host=str(section["host"]).strip(),
        port=port,
        database=str(section["database"]).strip(),
        user=str(section["user"]).strip(),
        password=str(section["password"]),
        charset=str(section.get("charset", "utf8mb4")).strip() or "utf8mb4",
        connect_timeout=connect_timeout,
        read_timeout=read_timeout,
    )


def now_timestamp() -> str:
    """Return local ISO-like timestamp string to second precision."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def resolve_cache_dir(cache_dir: Path | None = None, repo_root: Path | None = None) -> Path:
    """Resolve local cache directory."""
    if cache_dir is not None:
        return cache_dir.expanduser().resolve()
    return ((repo_root or REPO_ROOT) / DEFAULT_CACHE_REL).resolve()


def _read_json_file(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None


def _write_json_file(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    tmp_path.replace(path)


def table_cache_path(cache_dir: Path, table_name: str) -> Path:
    return cache_dir / "tables" / f"{table_name}.json"


def _open_readonly_connection(settings: DbConnectionSettings):
    if pymysql is None:
        raise DbInspectError("pymysql is required for live database inspection")
    return pymysql.connect(
        host=settings.host,
        port=settings.port,
        user=settings.user,
        password=settings.password,
        database=settings.database,
        charset=settings.charset,
        connect_timeout=settings.connect_timeout,
        read_timeout=settings.read_timeout,
        autocommit=True,
    )


def fetch_live_table_list(conn: Any, database: str) -> dict[str, Any]:
    """Query information_schema.TABLES for all tables in the active schema."""
    sql = (
        "SELECT TABLE_NAME, TABLE_COMMENT, ENGINE, TABLE_COLLATION "
        "FROM information_schema.TABLES "
        "WHERE TABLE_SCHEMA = %s "
        "ORDER BY TABLE_NAME"
    )
    with conn.cursor() as cur:
        cur.execute(sql, (database,))
        rows = cur.fetchall()
    tables = [
        {
            "name": row[0],
            "comment": row[1] or "",
            "engine": row[2] or "",
            "collation": row[3] or "",
        }
        for row in rows
    ]
    return {
        "database": database,
        "fetched_at": now_timestamp(),
        "tables": tables,
    }


def fetch_live_table_detail(conn: Any, database: str, table_name: str) -> dict[str, Any] | None:
    """Query metadata, columns, indexes, and normalized DDL for one table."""
    safe_table = validate_table_name(table_name)
    with conn.cursor() as cur:
        cur.execute(
            "SELECT TABLE_COMMENT, ENGINE, TABLE_COLLATION "
            "FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s",
            (database, safe_table),
        )
        meta_row = cur.fetchone()
        if meta_row is None:
            return None

        cur.execute(
            "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, "
            "EXTRA, COLLATION_NAME, COLUMN_COMMENT "
            "FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s "
            "ORDER BY ORDINAL_POSITION",
            (database, safe_table),
        )
        col_rows = cur.fetchall()

        cur.execute(
            "SELECT INDEX_NAME, NON_UNIQUE, SEQ_IN_INDEX, COLUMN_NAME, INDEX_TYPE "
            "FROM information_schema.STATISTICS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s "
            "ORDER BY INDEX_NAME, SEQ_IN_INDEX",
            (database, safe_table),
        )
        stat_rows = cur.fetchall()

        cur.execute(f"SHOW CREATE TABLE `{safe_table}`")
        create_row = cur.fetchone()
        raw_ddl = create_row[1] if create_row and len(create_row) > 1 else ""

    columns = [
        {
            "name": row[0],
            "type": row[1],
            "nullable": row[2],
            "default": row[3],
            "extra": row[4] or "",
            "collation": row[5] or "",
            "comment": row[6] or "",
        }
        for row in col_rows
    ]

    grouped_indexes: dict[str, dict[str, Any]] = {}
    for index_name, non_unique, _seq, column_name, index_type in stat_rows:
        entry = grouped_indexes.setdefault(
            index_name,
            {
                "name": index_name,
                "unique": not bool(non_unique),
                "type": index_type or "",
                "columns": [],
            },
        )
        if column_name:
            entry["columns"].append(column_name)

    def _index_sort_key(item: dict[str, Any]) -> tuple[int, int, str]:
        if item["name"] == "PRIMARY":
            return (0, 0, item["name"])
        if item["unique"]:
            return (1, 0, item["name"])
        return (2, 0, item["name"])

    indexes = sorted(grouped_indexes.values(), key=_index_sort_key)

    return {
        "database": database,
        "table": safe_table,
        "fetched_at": now_timestamp(),
        "table_comment": meta_row[0] or "",
        "engine": meta_row[1] or "",
        "collation": meta_row[2] or "",
        "columns": columns,
        "indexes": indexes,
        "ddl_normalized": normalize_ddl(raw_ddl),
    }


def fetch_live_dict(conn: Any, database: str) -> dict[str, Any]:
    """Query all entries from toto_dict in deterministic order."""
    sql = (
        "SELECT dict_key, dict_value, dict_desc "
        "FROM toto_dict "
        "ORDER BY dict_key, dict_value"
    )
    with conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()
    return {
        "database": database,
        "fetched_at": now_timestamp(),
        "rows": [
            {
                "dict_key": row[0],
                "dict_value": row[1],
                "dict_desc": row[2] if row[2] is not None else "",
            }
            for row in rows
        ],
    }


def _escape_md(value: Any) -> str:
    if value is None:
        return "NULL"
    text = str(value).replace("\r\n", " ").replace("\n", " ").strip()
    return text.replace("|", "\\|")


def format_table_markdown(
    detail: dict[str, Any],
    *,
    offline: bool = False,
) -> str:
    """Render compact, LLM-friendly Markdown for a single table structure."""
    source_tag = (
        f"[OFFLINE CACHE @ {detail.get('fetched_at', 'unknown')}]"
        if offline
        else f"live @ {detail.get('fetched_at', 'unknown')}"
    )
    lines = [
        f"### {detail['table']}",
        (
            f"- 来源：`{source_tag}` | 库：`{detail.get('database', '')}` | "
            f"注释：{_escape_md(detail.get('table_comment') or '无')} | "
            f"引擎：`{detail.get('engine', '')}` | 排序规则：`{detail.get('collation', '')}`"
        ),
        "",
        "| 字段 | 类型 | 可空 | 默认值 | 扩展/排序规则 | 注释 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for col in detail.get("columns", []):
        default_val = "NULL" if col.get("default") is None else f"`{_escape_md(col['default'])}`"
        extra_parts = [p for p in (col.get("extra"), col.get("collation")) if p]
        extra_text = ", ".join(extra_parts) if extra_parts else "无"
        lines.append(
            f"| `{col['name']}` | `{col['type']}` | {col['nullable']} | "
            f"{default_val} | {extra_text} | {_escape_md(col.get('comment') or '无')} |"
        )

    lines.extend(["", "| 索引名 | 唯一性 | 字段顺序 | 类型 |", "| --- | --- | --- | --- |"])
    indexes = detail.get("indexes", [])
    if not indexes:
        lines.append("| 无 | 无 | 无 | 无 |")
    else:
        for idx in indexes:
            kind = "PRIMARY" if idx["name"] == "PRIMARY" else ("UNIQUE" if idx.get("unique") else "INDEX")
            cols = ", ".join(f"`{c}`" for c in idx.get("columns", []))
            lines.append(f"| `{idx['name']}` | {kind} | {cols} | `{idx.get('type', '')}` |")

    return "\n".join(lines)


def filter_table_list(tables: list[dict[str, Any]], pattern: str | None) -> list[dict[str, Any]]:
    """Filter table summaries case-insensitively by glob or substring on name/comment."""
    if not pattern:
        return tables
    needle = pattern.strip().lower()
    if not needle:
        return tables
    use_glob = any(ch in needle for ch in ("*", "?", "["))
    matched: list[dict[str, Any]] = []
    for item in tables:
        name = str(item.get("name", "")).lower()
        comment = str(item.get("comment", "")).lower()
        if use_glob:
            if fnmatch.fnmatchcase(name, needle) or fnmatch.fnmatchcase(comment, needle):
                matched.append(item)
        else:
            if needle in name or needle in comment:
                matched.append(item)
    return matched


def filter_dict_rows(rows: list[dict[str, Any]], key_pattern: str | None) -> list[dict[str, Any]]:
    """Filter toto_dict rows, preferring exact dict_key match before substring/glob."""
    if not key_pattern or not key_pattern.strip():
        return rows
    needle = key_pattern.strip().lower()
    exact = [row for row in rows if str(row.get("dict_key", "")).lower() == needle]
    if exact:
        return exact
    use_glob = any(ch in needle for ch in ("*", "?", "["))
    if use_glob:
        return [
            row
            for row in rows
            if fnmatch.fnmatchcase(str(row.get("dict_key", "")).lower(), needle)
            or fnmatch.fnmatchcase(str(row.get("dict_desc", "")).lower(), needle)
        ]
    return [
        row
        for row in rows
        if needle in str(row.get("dict_key", "")).lower()
        or needle in str(row.get("dict_desc", "")).lower()
    ]


def compute_ddl_diff(
    table_name: str,
    prior_ddl: str | None,
    live_ddl: str,
    prior_fetched_at: str | None = None,
    live_fetched_at: str | None = None,
) -> tuple[str, str]:
    """Compare cached normalized DDL against live normalized DDL.

    Returns ``(status, rendered_output)`` where ``status`` is one of
    ``'NEW'``, ``'UNCHANGED'``, or ``'CHANGED'``.
    """
    if prior_ddl is None:
        return ("NEW", f"### {table_name}: NEW (no prior cache)")
    if prior_ddl == live_ddl:
        stamp = f" (cached @ {prior_fetched_at})" if prior_fetched_at else ""
        return ("UNCHANGED", f"### {table_name}: UNCHANGED{stamp}")

    from_label = f"cache/{table_name}.sql" + (f" ({prior_fetched_at})" if prior_fetched_at else "")
    to_label = f"live/{table_name}.sql" + (f" ({live_fetched_at})" if live_fetched_at else "")
    diff_lines = list(
        difflib.unified_diff(
            prior_ddl.splitlines(),
            live_ddl.splitlines(),
            fromfile=from_label,
            tofile=to_label,
            lineterm="",
        )
    )
    rendered = "\n".join(
        [f"### {table_name}: CHANGED", "```diff", *diff_lines, "```"]
    )
    return ("CHANGED", rendered)


def _try_connect(
    args: argparse.Namespace,
) -> tuple[Any | None, DbConnectionSettings | None, str | None]:
    """Attempt live DB connection unless --offline is specified.

    Returns ``(conn, settings, error_message)``. Never exposes credentials.
    """
    if args.offline:
        return (None, None, "offline mode requested")
    try:
        cfg_path = discover_config_path(args.config)
        settings = load_db_settings(cfg_path)
        conn = _open_readonly_connection(settings)
        return (conn, settings, None)
    except Exception as exc:  # noqa: BLE001 - safe fallback to offline cache
        return (None, None, f"{type(exc).__name__}: {exc}")


def _cmd_list(args: argparse.Namespace, cache_dir: Path) -> int:
    conn, settings, err = _try_connect(args)
    offline = False
    list_cache_file = cache_dir / "table-list.json"

    if conn is not None and settings is not None:
        try:
            payload = fetch_live_table_list(conn, settings.database)
            _write_json_file(list_cache_file, payload)
        finally:
            conn.close()
    else:
        if args.live_only:
            print(f"ERROR: live database unavailable ({err})", file=sys.stderr)
            return 1
        cached = _read_json_file(list_cache_file)
        if cached is None:
            print(
                f"ERROR: live database unavailable ({err}) and no cache at {list_cache_file}",
                file=sys.stderr,
            )
            return 1
        if not args.offline:
            print(
                f"WARN: live database unavailable ({err}); using offline cache @ {cached.get('fetched_at')}",
                file=sys.stderr,
            )
        payload = cached
        offline = True

    all_tables = payload.get("tables", [])
    matched = filter_table_list(all_tables, args.pattern)

    if args.json:
        out = {
            "source": "cache" if offline else "live",
            "database": payload.get("database", ""),
            "fetched_at": payload.get("fetched_at", ""),
            "total": len(all_tables),
            "matched": len(matched),
            "tables": matched,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    lines: list[str] = []
    if offline:
        lines.append(f"[OFFLINE CACHE @ {payload.get('fetched_at', 'unknown')}]")
    lines.append(
        f"source={'cache' if offline else 'live'}, database={payload.get('database', '')}, "
        f"fetched_at={payload.get('fetched_at', '')}, total={len(all_tables)}, matched={len(matched)}"
    )
    lines.append("")
    lines.append("| 表名 | 引擎 | 注释 |")
    lines.append("| --- | --- | --- |")
    for item in matched:
        lines.append(
            f"| `{item['name']}` | `{item.get('engine', '')}` | {_escape_md(item.get('comment') or '无')} |"
        )
    print("\n".join(lines))
    return 0


def _cmd_show(args: argparse.Namespace, cache_dir: Path) -> int:
    try:
        tables = [validate_table_name(name) for name in args.tables]
    except DbInspectError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    conn, settings, err = _try_connect(args)
    offline = False
    results: list[dict[str, Any]] = []
    missing_tables: list[str] = []

    if conn is not None and settings is not None:
        try:
            for tbl in tables:
                detail = fetch_live_table_detail(conn, settings.database, tbl)
                if detail is None:
                    missing_tables.append(tbl)
                else:
                    _write_json_file(table_cache_path(cache_dir, tbl), detail)
                    results.append(detail)
        finally:
            conn.close()
    else:
        if args.live_only:
            print(f"ERROR: live database unavailable ({err})", file=sys.stderr)
            return 1
        offline = True
        if not args.offline:
            print(
                f"WARN: live database unavailable ({err}); trying offline table cache",
                file=sys.stderr,
            )
        for tbl in tables:
            cached = _read_json_file(table_cache_path(cache_dir, tbl))
            if cached is None:
                missing_tables.append(tbl)
            else:
                results.append(cached)
        if not results and missing_tables:
            print(
                f"ERROR: live database unavailable ({err}) and no cache for {missing_tables}",
                file=sys.stderr,
            )
            return 1

    if args.json:
        out = {
            "source": "cache" if offline else "live",
            "tables": results,
            "missing": missing_tables,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        blocks: list[str] = []
        if offline:
            stamps = sorted({str(item.get("fetched_at", "unknown")) for item in results})
            blocks.append(f"[OFFLINE CACHE @ {', '.join(stamps) if stamps else 'unknown'}]")
        detail_map = {item["table"]: item for item in results}
        for tbl in tables:
            if tbl in detail_map:
                item = detail_map[tbl]
                if args.raw_ddl:
                    header = f"-- {tbl} ({'cache' if offline else 'live'} @ {item.get('fetched_at', '')})"
                    blocks.append(f"{header}\n{item.get('ddl_normalized', '')};")
                else:
                    blocks.append(format_table_markdown(item, offline=offline))
            else:
                label = "NOT FOUND IN CACHE" if offline else "NOT FOUND IN LIVE DB"
                blocks.append(f"### {tbl} ({label})")
        print("\n\n".join(blocks))

    if missing_tables and not args.allow_missing:
        return 2
    return 0


def _cmd_diff(args: argparse.Namespace, cache_dir: Path) -> int:
    try:
        tables = [validate_table_name(name) for name in args.tables]
    except DbInspectError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.offline:
        print("ERROR: diff requires live database connection (--offline is unsupported)", file=sys.stderr)
        return 1

    conn, settings, err = _try_connect(args)
    if conn is None or settings is None:
        print(f"ERROR: live database unavailable for diff ({err})", file=sys.stderr)
        return 1

    blocks: list[str] = []
    missing_tables: list[str] = []
    try:
        for tbl in tables:
            live_detail = fetch_live_table_detail(conn, settings.database, tbl)
            if live_detail is None:
                missing_tables.append(tbl)
                blocks.append(f"### {tbl} (NOT FOUND IN LIVE DB)")
                continue
            cached = _read_json_file(table_cache_path(cache_dir, tbl))
            prior_ddl = cached.get("ddl_normalized") if cached else None
            prior_stamp = cached.get("fetched_at") if cached else None
            _, rendered = compute_ddl_diff(
                tbl,
                prior_ddl,
                live_detail["ddl_normalized"],
                prior_fetched_at=prior_stamp,
                live_fetched_at=live_detail["fetched_at"],
            )
            blocks.append(rendered)
            if args.update_cache:
                _write_json_file(table_cache_path(cache_dir, tbl), live_detail)
    finally:
        conn.close()

    print("\n\n".join(blocks))
    if missing_tables and not args.allow_missing:
        return 2
    return 0


def _cmd_dict(args: argparse.Namespace, cache_dir: Path) -> int:
    conn, settings, err = _try_connect(args)
    offline = False
    dict_cache_file = cache_dir / "toto_dict.json"

    if conn is not None and settings is not None:
        try:
            payload = fetch_live_dict(conn, settings.database)
            _write_json_file(dict_cache_file, payload)
        finally:
            conn.close()
    else:
        if args.live_only:
            print(f"ERROR: live database unavailable ({err})", file=sys.stderr)
            return 1
        cached = _read_json_file(dict_cache_file)
        if cached is None:
            print(
                f"ERROR: live database unavailable ({err}) and no cache at {dict_cache_file}",
                file=sys.stderr,
            )
            return 1
        if not args.offline:
            print(
                f"WARN: live database unavailable ({err}); using offline cache @ {cached.get('fetched_at')}",
                file=sys.stderr,
            )
        payload = cached
        offline = True

    all_rows = payload.get("rows", [])
    matched = filter_dict_rows(all_rows, args.key_pattern)

    if args.json:
        out = {
            "source": "cache" if offline else "live",
            "database": payload.get("database", ""),
            "fetched_at": payload.get("fetched_at", ""),
            "matched": len(matched),
            "rows": matched,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    lines: list[str] = []
    if offline:
        lines.append(f"[OFFLINE CACHE @ {payload.get('fetched_at', 'unknown')}]")
    lines.append(
        f"source={'cache' if offline else 'live'}, database={payload.get('database', '')}, "
        f"fetched_at={payload.get('fetched_at', '')}"
    )
    lines.append("")
    if not args.key_pattern:
        counts: dict[str, int] = {}
        for row in all_rows:
            k = str(row.get("dict_key", ""))
            counts[k] = counts.get(k, 0) + 1
        lines.append("| dict_key | 条目数 |")
        lines.append("| --- | --- |")
        for k in sorted(counts):
            lines.append(f"| `{k}` | {counts[k]} |")
    else:
        lines.append("| dict_key | dict_value | dict_desc |")
        lines.append("| --- | --- | --- |")
        for row in matched:
            lines.append(
                f"| `{row['dict_key']}` | `{_escape_md(row['dict_value'])}` | {_escape_md(row.get('dict_desc') or '无')} |"
            )
    print("\n".join(lines))
    return 0


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", type=Path, help="Explicit path to database.toml.")
    common.add_argument("--cache-dir", type=Path, help="Override local schema cache directory.")
    mode_group = common.add_mutually_exclusive_group()
    mode_group.add_argument("--offline", action="store_true", help="Read only from local cache.")
    mode_group.add_argument("--live-only", action="store_true", help="Fail instead of falling back to cache.")

    parser = argparse.ArgumentParser(
        description="Read-only live MySQL schema & toto_dict inspector with local cache fallback."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", parents=[common], help="List tables matching optional pattern.")
    p_list.add_argument("pattern", nargs="?", help="Case-insensitive substring or glob pattern.")
    p_list.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_show = sub.add_parser("show", parents=[common], help="Show columns, indexes, or DDL for tables.")
    p_show.add_argument("tables", nargs="+", help="Table names to inspect.")
    p_show.add_argument("--raw-ddl", action="store_true", help="Print normalized SHOW CREATE TABLE DDL.")
    p_show.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_show.add_argument("--allow-missing", action="store_true", help="Exit 0 even if a table is missing.")

    p_diff = sub.add_parser("diff", parents=[common], help="Diff live normalized DDL against local cache.")
    p_diff.add_argument("tables", nargs="+", help="Table names to compare.")
    p_diff.add_argument("--update-cache", action="store_true", help="Overwrite local cache with live DDL.")
    p_diff.add_argument("--allow-missing", action="store_true", help="Exit 0 even if a table is missing.")

    p_dict = sub.add_parser("dict", parents=[common], help="Query toto_dict keys or entries.")
    p_dict.add_argument("key_pattern", nargs="?", help="Exact dict_key or substring/glob filter.")
    p_dict.add_argument("--json", action="store_true", help="Emit JSON output.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cache_dir = resolve_cache_dir(args.cache_dir)

    if args.command == "list":
        return _cmd_list(args, cache_dir)
    if args.command == "show":
        return _cmd_show(args, cache_dir)
    if args.command == "diff":
        return _cmd_diff(args, cache_dir)
    if args.command == "dict":
        return _cmd_dict(args, cache_dir)
    parser.error(f"unknown command: {args.command}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
