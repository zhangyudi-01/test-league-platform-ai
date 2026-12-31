"""On-demand DingTalk Wiki CLI (probe / search / inspect-colors / fetch) targeting global/source-materials/."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import uuid
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from dingtalk_wiki.dws_client import (
        DEFAULT_DWS_CONFIG_DIR,
        PROJECT_ROOT,
        classify_dws_error,
        is_auth_expired_error,
        run_dws_json,
    )
    from dingtalk_wiki.md_highlighter import (
        apply_background_marks,
        carry_existing_marks,
        inspect_markdown_colors,
        inspect_markdown_sprint_tags,
        localize_markdown_images,
        normalize_color,
    )
else:
    from .dws_client import (
        DEFAULT_DWS_CONFIG_DIR,
        PROJECT_ROOT,
        classify_dws_error,
        is_auth_expired_error,
        run_dws_json,
    )
    from .md_highlighter import (
        apply_background_marks,
        carry_existing_marks,
        inspect_markdown_colors,
        inspect_markdown_sprint_tags,
        localize_markdown_images,
        normalize_color,
    )

CONFIG_PATH = Path(__file__).resolve().parent / "config.json"
INVALID_WIN_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED_WIN_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def load_config(path: Path | None = None) -> dict[str, Any]:
    return json.loads((path or CONFIG_PATH).read_text(encoding="utf-8-sig"))


def safe_filename(name: str, max_len: int = 140) -> str:
    cleaned = INVALID_WIN_CHARS_RE.sub("_", str(name or "")).strip().rstrip(".")
    if not cleaned or cleaned in {".", ".."}:
        cleaned = "unnamed"
    stem = cleaned.split(".", 1)[0]
    if stem.upper() in RESERVED_WIN_NAMES:
        cleaned = "_" + cleaned
    if len(cleaned) > max_len:
        p = Path(cleaned)
        ext = p.suffix[:16]
        base = p.stem[: max(1, max_len - len(ext))]
        cleaned = (base + ext).rstrip(".")
    return cleaned


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_copy(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.parent / f".{dest.name}.{uuid.uuid4().hex[:8]}.tmp"
    try:
        shutil.copy2(src, tmp)
        os.replace(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)


def atomic_write_text(dest: Path, content: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.parent / f".{dest.name}.{uuid.uuid4().hex[:8]}.tmp"
    try:
        tmp.write_text(content, encoding="utf-8", newline="\n")
        os.replace(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)


def resolve_dest_dir(dest: str, *, project_root: Path | None = None) -> Path:
    root = (project_root or PROJECT_ROOT).resolve()
    raw = str(dest or "").strip()
    if not raw:
        raise ValueError("Destination directory (--dest) is required.")
    p = Path(raw)
    resolved = p.resolve() if p.is_absolute() else (root / p).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"Destination must stay inside project root ({root}): {dest!r}")
    return resolved


def parse_mark_bg_specs(raw_specs: list[str] | None) -> dict[str, str]:
    """Parse repeatable `--mark-bg` flags like '#E4EDDB=✅', '#E4EDDB' (defaults to ✅), or '#FFF8B9=⭐'."""
    out: dict[str, str] = {}
    for item in raw_specs or []:
        for token in str(item).split(","):
            tok = token.strip()
            if not tok:
                continue
            if "=" in tok:
                color_raw, marker = tok.split("=", 1)
                marker = marker.strip() or "✅"
            else:
                color_raw, marker = tok, "✅"
            norm = normalize_color(color_raw)
            if not norm:
                raise ValueError(f"Invalid --mark-bg color value: {tok!r}")
            out[norm] = marker
    return out


def probe_wiki(
    workspace_id: str,
    *,
    dws_config_dir: str = DEFAULT_DWS_CONFIG_DIR,
    folder_id: str = "",
    include_feeds: bool = True,
    feed_limit: int = 5,
) -> dict[str, Any]:
    """Zero-download online probe: verify auth/space access, list one folder level, and read recent feeds."""
    space_res = run_dws_json(
        ["wiki", "+space-get", "--workspace", workspace_id, "--format", "json"],
        dws_config_dir=dws_config_dir,
        timeout=60,
    )
    if space_res.get("ok") is not True:
        msg, code, _ = classify_dws_error(space_res)
        return {
            "status": "auth_expired" if is_auth_expired_error(msg) else "error",
            "workspaceId": workspace_id,
            "error": msg,
            "errorCode": code,
        }

    node_args = ["wiki", "+node-list", "--workspace", workspace_id, "--page-all", "--limit", "50", "--format", "json"]
    if folder_id.strip():
        node_args.extend(["--folder", folder_id.strip()])
    list_res = run_dws_json(node_args, dws_config_dir=dws_config_dir, timeout=90)
    if list_res.get("ok") is not True or list_res.get("outcome") != "success":
        msg, code, _ = classify_dws_error(list_res)
        return {
            "status": "auth_expired" if is_auth_expired_error(msg) else "error",
            "workspaceId": workspace_id,
            "folderId": folder_id or None,
            "error": msg,
            "errorCode": code,
        }

    list_data = list_res.get("data") or {}
    nodes = [
        {
            "nodeId": n.get("nodeId"),
            "name": n.get("name"),
            "type": n.get("nodeType") or n.get("type"),
            "extension": n.get("extension"),
            "hasChildren": bool(n.get("hasChildren")),
            "updateTime": n.get("updateTime"),
            "url": n.get("url") or n.get("docUrl"),
        }
        for n in (list_data.get("nodes") or [])
    ]

    feeds_out: list[dict[str, Any]] = []
    if include_feeds:
        f_res = run_dws_json(
            ["wiki", "+feed-list", "--workspace", workspace_id, "--limit", str(feed_limit), "--format", "json"],
            dws_config_dir=dws_config_dir,
            timeout=60,
        )
        if f_res.get("ok") is True:
            raw_feeds = ((f_res.get("data") or {}).get("feeds") or [])[:feed_limit]
            for f in raw_feeds:
                doc_info: dict[str, Any] = {}
                parent_info: dict[str, Any] = {}
                raw_content = f.get("content")
                if isinstance(raw_content, str):
                    try:
                        parsed = json.loads(raw_content)
                        if isinstance(parsed, dict):
                            doc_info = parsed.get("doc") if isinstance(parsed.get("doc"), dict) else {}
                            parent_info = parsed.get("parentDoc") if isinstance(parsed.get("parentDoc"), dict) else {}
                    except json.JSONDecodeError:
                        pass
                feeds_out.append({
                    "time": f.get("time"),
                    "type": f.get("type"),
                    "nodeId": doc_info.get("dentryUuid"),
                    "name": doc_info.get("name"),
                    "extension": doc_info.get("extension"),
                    "parentName": parent_info.get("name"),
                    "parentNodeId": parent_info.get("dentryUuid"),
                })

    space_data = space_res.get("data") or {}
    return {
        "status": "ok",
        "workspaceId": workspace_id,
        "workspaceName": space_data.get("name") or (space_data.get("space") or {}).get("name"),
        "folderId": folder_id or None,
        "nodeCount": len(nodes),
        "autoPageComplete": list_data.get("autoPageComplete"),
        "nodes": nodes,
        "recentFeeds": feeds_out,
    }


def search_wiki(
    workspace_id: str,
    query: str,
    *,
    dws_config_dir: str = DEFAULT_DWS_CONFIG_DIR,
) -> dict[str, Any]:
    """Zero-download online search inside the wiki workspace."""
    res = run_dws_json(
        ["wiki", "+node-search", "--workspace", workspace_id, "--query", query, "--page-all", "--format", "json"],
        dws_config_dir=dws_config_dir,
        timeout=90,
    )
    if res.get("ok") is not True:
        msg, code, _ = classify_dws_error(res)
        return {
            "status": "auth_expired" if is_auth_expired_error(msg) else "error",
            "workspaceId": workspace_id,
            "query": query,
            "error": msg,
            "errorCode": code,
        }
    data = res.get("data") or {}
    nodes = [
        {
            "nodeId": n.get("nodeId"),
            "name": n.get("name"),
            "type": n.get("nodeType") or n.get("type"),
            "extension": n.get("extension"),
            "parentFolderId": n.get("parentFolderId"),
            "updateTime": n.get("updateTime"),
            "url": n.get("url") or n.get("docUrl"),
        }
        for n in (data.get("nodes") or [])
    ]
    return {
        "status": "ok",
        "workspaceId": workspace_id,
        "query": query,
        "count": len(nodes),
        "autoPageComplete": data.get("autoPageComplete"),
        "nodes": nodes,
    }


def inspect_doc_colors(
    node_id: str,
    *,
    dws_config_dir: str = DEFAULT_DWS_CONFIG_DIR,
    project_root: Path | None = None,
    sprint: str | int | None = None,
    mark_bg: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Temporarily export an adoc as Markdown, scan all background colors (and optional sprint tags), and immediately delete temp files."""
    root = (project_root or PROJECT_ROOT).resolve()
    stage_dir = root / f".dws_stage_{uuid.uuid4().hex[:10]}"
    stage_dir.mkdir(parents=True, exist_ok=True)
    try:
        tmp_file = stage_dir / f"{uuid.uuid4().hex}.md"
        tmp_rel = tmp_file.resolve().relative_to(root).as_posix()
        res = run_dws_json(
            ["doc", "+export", "--node", node_id, "--export-format", "markdown", "--output", tmp_rel, "--format", "json"],
            dws_config_dir=dws_config_dir,
            cwd=root,
        )
        ok = res.get("ok") is True and res.get("complete") is True and res.get("status") == "success"
        if not ok or not tmp_file.is_file() or tmp_file.stat().st_size == 0:
            msg, code, _ = classify_dws_error(res)
            return {"status": "auth_expired" if is_auth_expired_error(msg) else "error", "nodeId": node_id, "error": msg, "errorCode": code}
        md_text = tmp_file.read_text(encoding="utf-8", errors="replace")
        report = inspect_markdown_colors(md_text)
        out: dict[str, Any] = {"status": "ok", "nodeId": node_id, "sizeBytes": tmp_file.stat().st_size, **report}
        if sprint is not None and str(sprint).strip():
            target_colors = set(mark_bg.keys()) if mark_bg else None
            out["sprintAudit"] = inspect_markdown_sprint_tags(md_text, sprint, target_colors=target_colors)
        return out
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)


def _target_file_path(dest_dir: Path, name: str, ext: str, node_id: str, output_name: str = "") -> Path:
    if output_name.strip():
        return dest_dir / safe_filename(output_name.strip())
    stem = Path(name).stem if ext and Path(name).suffix.lower() == f".{ext}" else name
    safe_stem = safe_filename(stem or node_id)
    out_ext = ".md" if ext == "adoc" else (".xlsx" if ext == "axls" else (f".{ext}" if ext else ".bin"))
    return dest_dir / f"{safe_stem}{out_ext}"


def fetch_node(
    node_id: str,
    workspace_id: str,
    dest_dir: Path,
    *,
    dws_config_dir: str = DEFAULT_DWS_CONFIG_DIR,
    include_media: bool = True,
    localize_images: bool = True,
    assets_subdir: str = "assets",
    output_name: str = "",
    mark_bg: dict[str, str] | None = None,
    carry_marks_from: Path | None = None,
    strip_spans: bool = True,
    sprint: str | int | None = None,
    project_root: Path | None = None,
) -> dict[str, Any]:
    """Export one exact DingTalk wiki node directly into dest_dir with optional color marking & mark carrying."""
    root = (project_root or PROJECT_ROOT).resolve()
    meta_res = run_dws_json(
        ["wiki", "+node-get", "--node", node_id, "--format", "json"],
        dws_config_dir=dws_config_dir,
        timeout=60,
    )
    if meta_res.get("ok") is not True:
        msg, code, _ = classify_dws_error(meta_res)
        return {"nodeId": node_id, "status": "auth_expired" if is_auth_expired_error(msg) else "error", "error": msg, "errorCode": code}

    data = meta_res.get("data") or {}
    node = data.get("node") if isinstance(data.get("node"), dict) else data
    nid = str(node.get("nodeId") or node.get("dentryUuid") or node_id)
    ws = str(node.get("workspaceId") or "")
    if ws and ws != workspace_id:
        return {"nodeId": nid, "status": "error", "error": f"Node belongs to workspace {ws}, expected {workspace_id}"}
    ntype = str(node.get("nodeType") or node.get("type") or "").lower()
    if ntype == "folder":
        return {"nodeId": nid, "status": "error", "error": "Target node is a folder; use `probe --folder-id` to inspect its children first."}

    name = str(node.get("name") or nid)
    ext = str(node.get("extension") or "").lower()
    dest_path = _target_file_path(dest_dir, name, ext, nid, output_name=output_name)

    stage_dir = root / f".dws_stage_{uuid.uuid4().hex[:10]}"
    stage_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[dict[str, Any]] = []
    extra_reports: dict[str, Any] = {}
    try:
        tmp_file = stage_dir / f"{uuid.uuid4().hex}{dest_path.suffix}"
        tmp_rel = tmp_file.resolve().relative_to(root).as_posix()

        if ext == "adoc":
            res = run_dws_json(
                ["doc", "+export", "--node", nid, "--export-format", "markdown", "--output", tmp_rel, "--format", "json"],
                dws_config_dir=dws_config_dir,
                cwd=root,
            )
            ok = res.get("ok") is True and res.get("complete") is True and res.get("status") == "success"
            if not ok or not tmp_file.is_file() or tmp_file.stat().st_size == 0:
                msg, code, _ = classify_dws_error(res)
                return {"nodeId": nid, "name": name, "status": "error", "error": msg, "errorCode": code}

            if mark_bg or carry_marks_from or strip_spans or localize_images or (sprint is not None and str(sprint).strip()):
                raw_md_text = tmp_file.read_text(encoding="utf-8", errors="replace")
                md_text = raw_md_text
                if mark_bg:
                    extra_reports["colorReport"] = inspect_markdown_colors(md_text)
                    md_text, mark_stats = apply_background_marks(md_text, mark_bg, strip_spans=strip_spans)
                    extra_reports["markStats"] = mark_stats
                elif strip_spans:
                    md_text, mark_stats = apply_background_marks(md_text, {}, strip_spans=True)
                    extra_reports["markStats"] = mark_stats
                if localize_images:
                    rel_assets = assets_subdir.replace("\\", "/").strip("/") or "assets"
                    md_text, img_stats = localize_markdown_images(md_text, dest_path.parent / rel_assets, rel_prefix=rel_assets)
                    extra_reports["imageStats"] = img_stats
                if carry_marks_from is not None:
                    old_text = carry_marks_from.read_text(encoding="utf-8", errors="replace")
                    md_text, carry_report = carry_existing_marks(md_text, old_text)
                    extra_reports["carryReport"] = carry_report
                if sprint is not None and str(sprint).strip():
                    audit_markers = tuple(dict.fromkeys(("✅", "⭐", *(mark_bg.values() if mark_bg else ()))))
                    if not mark_bg and not carry_marks_from and strip_spans:
                        extra_reports["sprintAudit"] = inspect_markdown_sprint_tags(
                            raw_md_text,
                            sprint,
                            target_colors=None,
                            markers=audit_markers,
                        )
                    else:
                        target_colors = set(mark_bg.keys()) if (mark_bg and not strip_spans) else None
                        extra_reports["sprintAudit"] = inspect_markdown_sprint_tags(
                            md_text,
                            sprint,
                            target_colors=target_colors,
                            markers=audit_markers,
                        )
                atomic_write_text(dest_path, md_text)
            else:
                atomic_copy(tmp_file, dest_path)

            outputs.append({
                "path": dest_path.resolve().relative_to(root).as_posix(),
                "format": "markdown",
                "sizeBytes": dest_path.stat().st_size,
                "sha256": sha256_file(dest_path),
            })

            if include_media:
                media_res = run_dws_json(
                    ["doc", "+media-list", "--node", nid, "--format", "json"],
                    dws_config_dir=dws_config_dir,
                    cwd=root,
                    timeout=90,
                )
                if media_res.get("ok") is True:
                    media_items = (media_res.get("data") or {}).get("media") or []
                    if media_items:
                        media_dir = dest_path.parent / f"{dest_path.stem}_media"
                        for m in media_items:
                            rid = str(m.get("resourceId") or "")
                            if not rid:
                                continue
                            mname = safe_filename(str(m.get("name") or f"{rid[:12]}.bin"))
                            mtmp = stage_dir / f"{uuid.uuid4().hex}_{mname}"
                            mrel = mtmp.resolve().relative_to(root).as_posix()
                            mr = run_dws_json(
                                ["doc", "+media-download", "--node", nid, "--resource-id", rid, "--output", mrel, "--format", "json"],
                                dws_config_dir=dws_config_dir,
                                cwd=root,
                            )
                            if mr.get("ok") is True and mtmp.is_file() and mtmp.stat().st_size > 0:
                                mdest = media_dir / mname
                                atomic_copy(mtmp, mdest)
                                outputs.append({"path": mdest.resolve().relative_to(root).as_posix(), "format": "media", "sizeBytes": mdest.stat().st_size})
        elif ext == "axls":
            res = run_dws_json(
                ["sheet", "export", "--node", nid, "--output", tmp_rel, "--format", "json"],
                dws_config_dir=dws_config_dir,
                cwd=root,
            )
            if res.get("success") is not True or not tmp_file.is_file() or tmp_file.stat().st_size == 0:
                msg, code, _ = classify_dws_error(res)
                return {"nodeId": nid, "name": name, "status": "error", "error": msg, "errorCode": code}
            atomic_copy(tmp_file, dest_path)
            outputs.append({"path": dest_path.resolve().relative_to(root).as_posix(), "format": "xlsx", "sizeBytes": dest_path.stat().st_size, "sha256": sha256_file(dest_path)})
        else:
            res = run_dws_json(
                ["drive", "+download", "--node", nid, "--output", tmp_rel, "--format", "json"],
                dws_config_dir=dws_config_dir,
                cwd=root,
            )
            ddata = res.get("data") or {}
            ok = res.get("ok") is True and res.get("outcome") == "success" and ddata.get("success") is True
            expected_sz = int(ddata.get("sizeBytes") or 0)
            if not ok or not tmp_file.is_file() or tmp_file.stat().st_size == 0 or (expected_sz and tmp_file.stat().st_size != expected_sz):
                msg, code, _ = classify_dws_error(res)
                return {"nodeId": nid, "name": name, "status": "error", "error": msg, "errorCode": code}
            atomic_copy(tmp_file, dest_path)
            outputs.append({"path": dest_path.resolve().relative_to(root).as_posix(), "format": ext or "file", "sizeBytes": dest_path.stat().st_size, "sha256": sha256_file(dest_path)})
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)

    return {
        "nodeId": nid,
        "name": name,
        "extension": ext,
        "url": node.get("url") or node.get("docUrl") or f"https://alidocs.dingtalk.com/i/nodes/{nid}",
        "status": "ok",
        "outputs": outputs,
        **extra_reports,
    }


def main(argv: list[str] | None = None) -> int:
    cfg = load_config()
    workspace_id = cfg["workspaceId"]
    dws_dir = cfg.get("dwsConfigDir") or DEFAULT_DWS_CONFIG_DIR

    parser = argparse.ArgumentParser(prog="dingtalk-wiki", description="On-demand DingTalk Wiki connector for 《赛事服务大平台文档库》")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_probe = sub.add_parser("probe", help="Zero-download online probe of workspace root or a folder + recent feeds")
    p_probe.add_argument("--folder-id", default="", help="Optional folder nodeId (default: workspace root)")
    p_probe.add_argument("--no-feeds", action="store_true", help="Skip recent feeds query")
    p_probe.add_argument("--feed-limit", type=int, default=5)

    p_search = sub.add_parser("search", help="Zero-download online search by keyword inside the wiki")
    p_search.add_argument("query", help="Keyword to search")

    p_colors = sub.add_parser("inspect-colors", help="Scan all text background colors (and optional sprint tags) in an adoc without keeping any file")
    p_colors.add_argument("--node-id", required=True, help="Exact DingTalk wiki nodeId of an adoc")
    p_colors.add_argument("--sprint", default="", help="Optional sprint round number (e.g. 16 or 十六) to cross-check sprint tags against background colors")
    p_colors.add_argument("--mark-bg", action="append", default=None, help="Optional target background color(s) used with --sprint cross-check, e.g. '#E4EDDB=✅'")

    p_fetch = sub.add_parser("fetch", help="Download specific wiki node(s) directly into a chosen folder under global/source-materials/")
    p_fetch.add_argument("--node-id", action="append", required=True, help="Exact DingTalk wiki nodeId (repeatable)")
    p_fetch.add_argument("--dest", required=True, help="Target directory inside project (e.g. global/source-materials/current-requirement)")
    p_fetch.add_argument("--output-name", default="", help="Optional custom output filename (only when fetching a single node)")
    p_fetch.add_argument("--mark-bg", action="append", default=None, help="Wrap background color in marker, e.g. '#E4EDDB=✅' or '#FFF8B9=⭐' (repeatable)")
    p_fetch.add_argument("--sprint", default="", help="Optional sprint round number (e.g. 16 or 十六) to audit sprint tags vs ✅/⭐ marks after fetch")
    p_fetch.add_argument("--carry-marks", default="", help="Optional path to previous MD file to preserve existing ✅/⭐ marks")
    p_fetch.add_argument("--keep-spans", action="store_true", help="Keep raw HTML <span> tags instead of stripping them")
    p_fetch.add_argument("--no-localize-images", action="store_true", help="Keep remote OSS image URLs instead of downloading into assets/")
    p_fetch.add_argument("--assets-subdir", default="assets", help="Subdirectory under --dest for localized Markdown images (default: assets)")
    p_fetch.add_argument("--no-media", action="store_true", help="Skip downloading extra doc attachments via +media-list")

    args = parser.parse_args(argv)
    if args.cmd == "probe":
        result = probe_wiki(
            workspace_id,
            dws_config_dir=dws_dir,
            folder_id=args.folder_id,
            include_feeds=not args.no_feeds,
            feed_limit=args.feed_limit,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["status"] == "ok" else 1

    if args.cmd == "search":
        result = search_wiki(workspace_id, args.query, dws_config_dir=dws_dir)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["status"] == "ok" else 1

    if args.cmd == "inspect-colors":
        color_map = parse_mark_bg_specs(args.mark_bg)
        result = inspect_doc_colors(
            args.node_id.strip(),
            dws_config_dir=dws_dir,
            sprint=args.sprint.strip() or None,
            mark_bg=color_map or None,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["status"] == "ok" else 1

    if args.cmd == "fetch":
        dest_dir = resolve_dest_dir(args.dest)
        color_map = parse_mark_bg_specs(args.mark_bg)
        carry_path: Path | None = None
        if args.carry_marks.strip():
            cp = Path(args.carry_marks.strip())
            carry_path = cp if cp.is_absolute() else (PROJECT_ROOT / cp)
            if not carry_path.is_file():
                raise FileNotFoundError(f"--carry-marks file not found: {carry_path}")
        nids = [nid.strip() for nid in args.node_id if nid.strip()]
        if args.output_name.strip() and len(nids) != 1:
            raise ValueError("--output-name can only be used with a single --node-id")
        items = [
            fetch_node(
                nid,
                workspace_id,
                dest_dir,
                dws_config_dir=dws_dir,
                include_media=not args.no_media,
                localize_images=not args.no_localize_images,
                assets_subdir=args.assets_subdir,
                output_name=args.output_name,
                mark_bg=color_map or None,
                carry_marks_from=carry_path,
                strip_spans=not args.keep_spans,
                sprint=args.sprint.strip() or None,
            )
            for nid in nids
        ]
        overall = "ok" if all(it.get("status") == "ok" for it in items) else "error"
        print(json.dumps({"status": overall, "dest": dest_dir.relative_to(PROJECT_ROOT).as_posix(), "items": items}, ensure_ascii=False, indent=2))
        return 0 if overall == "ok" else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
