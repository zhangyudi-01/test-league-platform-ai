"""Deterministic DingTalk Markdown background-color highlighter & cross-version mark carrier."""
from __future__ import annotations

import re
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

_SPAN_OPEN_RE = re.compile(r"<span\b([^>]*)>", re.IGNORECASE)
_SPAN_CLOSE_RE = re.compile(r"</span\s*>", re.IGNORECASE)
_BG_COLOR_RE = re.compile(r"background-color\s*:\s*([^;\"']+)", re.IGNORECASE)
_HEX6_RE = re.compile(r"^#([0-9a-fA-F]{6})$")
_HEX3_RE = re.compile(r"^#([0-9a-fA-F]{3})$")
_RGB_RE = re.compile(r"^rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})(?:\s*,\s*[\d.]+)?\s*\)$", re.IGNORECASE)
_LIST_PREFIX_RE = re.compile(r"^(\s*(?:(?:#{1,6}\s+)|(?:[-*+]\s+)|(?:\d+\.\s+)))")
_HEADING_RE = re.compile(r"^[ \t]{0,4}(#{1,6})\s+(.+?)\s*$")
_FENCE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
_ZH_DIGITS = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_INT_TO_ZH = {v: k for k, v in _ZH_DIGITS.items()}


def normalize_sprint_number(sprint: str | int) -> tuple[int, str]:
    """Normalize sprint number (e.g. 16, '16', '十六', '第16轮', '第十六轮冲刺') to (int, chinese_str)."""
    if isinstance(sprint, bool):
        raise ValueError(f"Invalid sprint number: {sprint!r}")
    if isinstance(sprint, int):
        num = sprint
    else:
        raw = str(sprint or "").strip()
        raw = re.sub(r"^[（(\s]+|[）)\s]+$", "", raw).strip()
        raw = re.sub(r"^第\s*", "", raw)
        raw = re.sub(r"\s*(?:轮\s*(?:冲刺)?|冲刺)$", "", raw).strip()
        if not raw:
            raise ValueError(f"Invalid sprint number: {sprint!r}")
        if raw.isdigit():
            num = int(raw)
        elif raw == "十":
            num = 10
        elif "十" in raw:
            left, right = raw.split("十", 1)
            tens = 1 if left == "" else _ZH_DIGITS.get(left, -1)
            ones = 0 if right == "" else _ZH_DIGITS.get(right, -1)
            if tens < 1 or ones < 0:
                raise ValueError(f"Invalid sprint number: {sprint!r}")
            num = tens * 10 + ones
        elif raw in _ZH_DIGITS:
            num = _ZH_DIGITS[raw]
        else:
            raise ValueError(f"Invalid sprint number: {sprint!r}")

    if not (1 <= num <= 99):
        raise ValueError(f"Sprint number out of supported range 1..99: {sprint!r}")
    if num < 10:
        zh = _INT_TO_ZH[num]
    elif num == 10:
        zh = "十"
    elif num < 20:
        zh = "十" + _INT_TO_ZH[num - 10]
    else:
        tens, ones = divmod(num, 10)
        zh = _INT_TO_ZH[tens] + "十" + (_INT_TO_ZH[ones] if ones else "")
    return num, zh


def build_sprint_tag_regex(sprint: str | int) -> re.Pattern[str]:
    """Build regex matching parenthesized sprint markers like (16), （16）, （十六）, （第16轮冲刺）."""
    num, zh = normalize_sprint_number(sprint)
    return re.compile(rf"[（(]\s*(?:第\s*)?(?:{num}|{re.escape(zh)})\s*(?:轮\s*(?:冲刺)?|冲刺)?\s*[）)]")


def _strip_inline_markup_for_scan(text: str) -> str:
    s = _SPAN_OPEN_RE.sub("", text)
    s = _SPAN_CLOSE_RE.sub("", s)
    s = s.replace("**", "").replace("\u00a0", " ")
    return s


def inspect_markdown_sprint_tags(
    md_text: str,
    sprint: str | int,
    *,
    target_colors: set[str] | None = None,
    markers: tuple[str, ...] = ("✅", "⭐"),
) -> dict[str, Any]:
    """Cross-check sprint-round markers (e.g. （16）/（十六）) against background colors or ✅/⭐ marks."""
    num, zh = normalize_sprint_number(sprint)
    tag_re = build_sprint_tag_regex(num)
    norm_target_colors: set[str] | None = None
    if target_colors is not None:
        norm_target_colors = {c for raw in target_colors if (c := normalize_color(raw))}

    lines = md_text.splitlines()
    # Track heading stack: (level, raw_title, clean_title, line_no, has_tag)
    stack: list[dict[str, Any]] = []
    # Preserve section order by heading line_no (0 for preamble)
    sections: dict[int, dict[str, Any]] = {}
    heading_matches: list[dict[str, Any]] = []
    body_matches: list[dict[str, Any]] = []

    def _line_signal(line: str) -> tuple[bool, set[str]]:
        has_marker = any(mk in line for mk in markers)
        bg_found: set[str] = set()
        if "<span" in line.lower():
            for seg in _tokenize_line_spans(line):
                if seg.bg and seg.text.strip() and not _is_fully_struck(seg.text):
                    bg_found.add(seg.bg)
        if norm_target_colors is not None:
            has_color = bool(bg_found & norm_target_colors)
        else:
            has_color = bool(bg_found)
        return (has_marker or has_color), bg_found

    fence_marker: str | None = None
    fence_length = 0

    for idx, line in enumerate(lines, start=1):
        fence_match = _FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)
            marker_char = marker[0]
            if fence_marker is None:
                fence_marker = marker_char
                fence_length = len(marker)
            elif marker_char == fence_marker and len(marker) >= fence_length:
                fence_marker = None
                fence_length = 0
            continue
        if fence_marker is not None:
            continue

        clean_line = _strip_inline_markup_for_scan(line)
        m = _HEADING_RE.match(line)
        if m:
            lvl = len(m.group(1))
            raw_title = m.group(2).strip()
            clean_title = _strip_inline_markup_for_scan(raw_title).strip()
            struck = _is_fully_struck(clean_title)
            matched_tags = [] if struck else tag_re.findall(clean_title)
            has_sig, bgs = (False, set()) if struck else _line_signal(line)

            while stack and stack[-1]["level"] >= lvl:
                stack.pop()
            if has_sig:
                for anc in stack:
                    sections[anc["line"]]["hasColorOrMark"] = True
            ancestor_tagged = any(item["hasTag"] for item in stack)
            path_str = " > ".join([item["cleanTitle"] for item in stack] + [clean_title])
            sec = {
                "line": idx,
                "level": lvl,
                "title": clean_title,
                "headingPath": path_str,
                "hasHeadingTag": bool(matched_tags),
                "hasBodyTag": False,
                "hasAncestorTag": ancestor_tagged,
                "hasColorOrMark": has_sig,
                "bgColors": set(bgs),
                "unmarkedTagLines": [],
                "markedLineCount": 1 if has_sig else 0,
            }
            sections[idx] = sec
            stack.append({
                "level": lvl,
                "cleanTitle": clean_title,
                "line": idx,
                "hasTag": bool(matched_tags) or ancestor_tagged,
            })
            if matched_tags:
                heading_matches.append({
                    "line": idx,
                    "level": lvl,
                    "title": clean_title,
                    "headingPath": path_str,
                    "matchedTags": matched_tags,
                    "headingHasColorOrMark": has_sig,
                })
            continue

        if not stack:
            continue
        cur_sec = sections[stack[-1]["line"]]
        clean_body = _LIST_PREFIX_RE.sub("", clean_line).strip()
        if not clean_body or _is_fully_struck(clean_body):
            continue

        has_sig, bgs = _line_signal(line)
        if bgs:
            cur_sec["bgColors"].update(bgs)
        if has_sig:
            cur_sec["hasColorOrMark"] = True
            cur_sec["markedLineCount"] += 1
            # Bubble color/mark presence up to tagged ancestor headings so parent sections
            # like `## 数据报表（16）` or `### 周报报表（16）` recognize marks in child H4s.
            for anc in stack[:-1]:
                sections[anc["line"]]["hasColorOrMark"] = True

        matched_tags = tag_re.findall(clean_line)
        if matched_tags:
            cur_sec["hasBodyTag"] = True
            body_matches.append({
                "line": idx,
                "headingPath": cur_sec["headingPath"],
                "matchedTags": matched_tags,
                "hasColorOrMark": has_sig,
                "text": clean_line.strip()[:140],
            })
            if not has_sig:
                cur_sec["unmarkedTagLines"].append({
                    "line": idx,
                    "text": clean_line.strip()[:140],
                })

    unmarked_sprint_sections: list[dict[str, Any]] = []
    color_only_sections: list[dict[str, Any]] = []
    matched_sections: list[dict[str, Any]] = []

    for sec in sections.values():
        has_own_tag = sec["hasHeadingTag"] or sec["hasBodyTag"]
        has_any_tag = has_own_tag or sec["hasAncestorTag"]
        if has_own_tag:
            entry = {
                "line": sec["line"],
                "level": sec["level"],
                "headingPath": sec["headingPath"],
                "hasHeadingTag": sec["hasHeadingTag"],
                "hasBodyTag": sec["hasBodyTag"],
                "hasColorOrMark": sec["hasColorOrMark"],
                "markedLineCount": sec["markedLineCount"],
                "bgColors": sorted(sec["bgColors"]),
            }
            if sec["hasColorOrMark"]:
                matched_sections.append(entry)
            else:
                unmarked_sprint_sections.append(entry)
        elif sec["hasColorOrMark"] and not has_any_tag and sec["markedLineCount"] > 0:
            color_only_sections.append({
                "line": sec["line"],
                "level": sec["level"],
                "headingPath": sec["headingPath"],
                "markedLineCount": sec["markedLineCount"],
                "bgColors": sorted(sec["bgColors"]),
            })

    unmarked_body_lines = [bm for bm in body_matches if not bm["hasColorOrMark"]]
    return {
        "sprint": num,
        "chineseSprint": zh,
        "targetColors": sorted(norm_target_colors) if norm_target_colors is not None else None,
        "headingMatchCount": len(heading_matches),
        "bodyMatchCount": len(body_matches),
        "headingMatches": heading_matches,
        "bodyMatches": body_matches,
        "matchedSections": matched_sections,
        "unmarkedSprintSections": unmarked_sprint_sections,
        "unmarkedBodyLines": unmarked_body_lines,
        "colorOnlySections": color_only_sections,
    }


def normalize_color(raw: str | None) -> str | None:
    """Normalize '#e4eddb', '#fff', or 'rgb(255, 245, 184)' to canonical '#RRGGBB'."""
    if not raw:
        return None
    s = raw.strip()
    m6 = _HEX6_RE.match(s)
    if m6:
        return "#" + m6.group(1).upper()
    m3 = _HEX3_RE.match(s)
    if m3:
        h = m3.group(1).upper()
        return "#" + "".join(c * 2 for c in h)
    mrgb = _RGB_RE.match(s)
    if mrgb:
        r, g, b = (min(255, int(mrgb.group(i))) for i in (1, 2, 3))
        return f"#{r:02X}{g:02X}{b:02X}"
    return None


def _extract_bg_color(attrs: str) -> str | None:
    m = _BG_COLOR_RE.search(attrs or "")
    if not m:
        return None
    return normalize_color(m.group(1))


def _is_fully_struck(text: str) -> bool:
    s = text.strip()
    if not s:
        return False
    # Strip surrounding bold/italic markers before checking ~~...~~
    inner = re.sub(r"^\*+|\*+$", "", s).strip()
    return inner.startswith("~~") and inner.endswith("~~") and len(inner) > 4 and "~~" not in inner[2:-2]


@dataclass
class _Seg:
    text: str
    bg: str | None
    from_span: bool


def _tokenize_line_spans(line: str) -> list[_Seg]:
    """Parse `<span ...>...</span>` tags on one line into flat segments (supports nesting)."""
    token_re = re.compile(r"<span\b([^>]*)>|</span\s*>", re.IGNORECASE)
    segs: list[_Seg] = []
    bg_stack: list[str | None] = []
    pos = 0
    for m in token_re.finditer(line):
        if m.start() > pos:
            cur_bg = next((c for c in reversed(bg_stack) if c is not None), None)
            segs.append(_Seg(text=line[pos:m.start()], bg=cur_bg, from_span=bool(bg_stack)))
        if m.group(0).lower().startswith("<span"):
            bg_stack.append(_extract_bg_color(m.group(1) or ""))
        else:
            if bg_stack:
                bg_stack.pop()
        pos = m.end()
    if pos < len(line):
        cur_bg = next((c for c in reversed(bg_stack) if c is not None), None)
        segs.append(_Seg(text=line[pos:], bg=cur_bg, from_span=bool(bg_stack)))
    return segs


def inspect_markdown_colors(md_text: str) -> dict[str, Any]:
    """Scan all span background colors in DingTalk-exported Markdown."""
    total_counts: Counter[str] = Counter()
    non_strike_counts: Counter[str] = Counter()
    samples: dict[str, list[str]] = {}
    for line in md_text.splitlines():
        if "<span" not in line.lower():
            continue
        for seg in _tokenize_line_spans(line):
            if not seg.bg or not seg.text.strip():
                continue
            total_counts[seg.bg] += 1
            if not _is_fully_struck(seg.text):
                non_strike_counts[seg.bg] += 1
            bucket = samples.setdefault(seg.bg, [])
            clean_txt = re.sub(r"\s+", " ", seg.text).strip()
            if len(bucket) < 3 and clean_txt and clean_txt not in bucket:
                bucket.append(clean_txt[:60])

    colors = [
        {
            "color": color,
            "totalSpans": cnt,
            "nonStrikeSpans": non_strike_counts[color],
            "samples": samples.get(color, []),
        }
        for color, cnt in total_counts.most_common()
    ]
    return {"distinctColors": len(colors), "colors": colors}


def _wrap_segment_with_marker(text: str, marker: str) -> str:
    """Wrap meaningful inner content with marker, keeping leading/trailing whitespace outside."""
    if not text or not text.strip():
        return text
    lead = len(text) - len(text.lstrip())
    trail = len(text) - len(text.rstrip())
    core = text[lead : len(text) - trail if trail else len(text)]
    if core.startswith(marker) and core.endswith(marker) and len(core) >= 2 * len(marker):
        return text
    return f"{text[:lead]}{marker}{core}{marker}{text[len(text) - trail:] if trail else ''}"


def _process_cell_or_line(
    fragment: str,
    color_map: dict[str, str],
    *,
    strip_spans: bool,
    skip_strikethrough: bool,
    stats: dict[str, int],
) -> str:
    """Apply background-color markers to one line or one Markdown table cell."""
    if "<span" not in fragment.lower():
        return fragment
    segs = _tokenize_line_spans(fragment)

    # Map each segment to its resolved marker (or None)
    tagged: list[tuple[str, str | None]] = []
    for seg in segs:
        marker = color_map.get(seg.bg) if seg.bg else None
        if marker and skip_strikethrough and _is_fully_struck(seg.text):
            marker = None
            stats["skippedStrikethrough"] += 1
        tagged.append((seg.text, marker))

    # Merge adjacent segments with identical non-None markers (even across pure whitespace or empty bridges)
    merged: list[tuple[str, str | None]] = []
    i = 0
    while i < len(tagged):
        txt, mk = tagged[i]
        if mk is not None:
            buf = [txt]
            j = i + 1
            while j < len(tagged):
                ntxt, nmk = tagged[j]
                if nmk == mk:
                    buf.append(ntxt)
                    stats["mergedAdjacent"] += 1
                    j += 1
                elif nmk is None and not ntxt.strip() and j + 1 < len(tagged) and tagged[j + 1][1] == mk:
                    buf.append(ntxt)
                    j += 1
                else:
                    break
            merged.append(("".join(buf), mk))
            i = j
        else:
            merged.append((txt, None))
            i += 1

    # Emit output
    out_parts: list[str] = []
    for txt, mk in merged:
        if mk is not None and txt.strip():
            out_parts.append(_wrap_segment_with_marker(txt, mk))
            stats["markedSegments"] += 1
        else:
            out_parts.append(txt)
    result = "".join(out_parts)
    if not strip_spans:
        return fragment  # pragma: no cover (only strip_spans=True removes tags)
    return result


def apply_background_marks(
    md_text: str,
    color_to_marker: dict[str, str],
    *,
    strip_spans: bool = True,
    skip_strikethrough: bool = True,
) -> tuple[str, dict[str, Any]]:
    """Replace DingTalk `<span style="background-color: ...">` with target markers (e.g. ✅...✅)."""
    norm_map: dict[str, str] = {}
    for k, v in color_to_marker.items():
        nk = normalize_color(k)
        if not nk:
            raise ValueError(f"Invalid color specification: {k!r}")
        norm_map[nk] = str(v)

    stats = {
        "colorRules": norm_map,
        "markedSegments": 0,
        "markedLines": 0,
        "mergedAdjacent": 0,
        "skippedStrikethrough": 0,
        "strippedSpans": len(_SPAN_OPEN_RE.findall(md_text)) if strip_spans else 0,
    }

    out_lines: list[str] = []
    for line in md_text.splitlines():
        before_marked = stats["markedSegments"]
        if "<span" not in line.lower():
            out_lines.append(line)
            continue

        # Handle Markdown table rows cell-by-cell so markers never cross `|` boundaries
        if line.lstrip().startswith("|") and line.rstrip().endswith("|"):
            cells = line.split("|")
            new_cells = [
                _process_cell_or_line(c, norm_map, strip_spans=strip_spans, skip_strikethrough=skip_strikethrough, stats=stats)
                for c in cells
            ]
            new_line = "|".join(new_cells)
        else:
            new_line = _process_cell_or_line(
                line, norm_map, strip_spans=strip_spans, skip_strikethrough=skip_strikethrough, stats=stats
            )

        if stats["markedSegments"] > before_marked:
            stats["markedLines"] += 1
        out_lines.append(new_line)

    trailing_nl = "\n" if md_text.endswith("\n") else ""
    return "\n".join(out_lines) + trailing_nl, stats


# ----------------------------------------------------------------------
# Cross-version mark carrying (e.g. preserve Sprint 13 ✅ marks onto latest PRD)
# ----------------------------------------------------------------------
def _norm_for_match(text: str, markers: tuple[str, ...] = ("✅", "⭐")) -> str:
    s = text.replace("\u00a0", " ")
    for mk in markers:
        s = s.replace(mk, "")
    # Strip markdown heading/list prefix, bold/italic, strikethrough, backslash escapes, and whitespace
    s = _LIST_PREFIX_RE.sub("", s)
    s = s.replace("**", "").replace("~~", "")
    s = re.sub(r"\\([\[\]{}()_*`~|])", r"\1", s)
    s = re.sub(r"\s+", "", s)
    return s.strip()


def _index_headings_per_line(lines: list[str]) -> list[tuple[str, ...]]:
    stack: list[tuple[int, str]] = []
    paths: list[tuple[str, ...]] = []
    for ln in lines:
        m = _HEADING_RE.match(ln)
        if m:
            lvl = len(m.group(1))
            title = _norm_for_match(m.group(2))
            while stack and stack[-1][0] >= lvl:
                stack.pop()
            stack.append((lvl, title))
        paths.append(tuple(t for _, t in stack))
    return paths


def _line_has_marker(line: str, marker: str) -> bool:
    return marker in line


def _find_best_target_line(
    old_norm: str,
    old_heading_path: tuple[str, ...],
    new_lines: list[str],
    new_norms: list[str],
    new_headings: list[tuple[str, ...]],
    used_indices: set[int],
) -> int | None:
    """Find best matching line index in new_lines using normalized text + heading-path similarity."""
    if not old_norm:
        return None
    exact = [idx for idx, nm in enumerate(new_norms) if nm == old_norm]
    if not exact:
        return None
    if len(exact) == 1:
        return exact[0]

    def score(idx: int) -> tuple[int, int, int]:
        nh = new_headings[idx]
        # Count matching heading path elements from deepest upward
        common = 0
        for a, b in zip(reversed(old_heading_path), reversed(nh)):
            if a == b:
                common += 1
            else:
                break
        shared_set = len(set(old_heading_path) & set(nh))
        unused_bonus = 1 if idx not in used_indices else 0
        return (common, shared_set, unused_bonus)

    ranked = sorted(exact, key=score, reverse=True)
    best = ranked[0]
    if len(ranked) > 1 and score(ranked[0])[:2] == score(ranked[1])[:2] and score(ranked[0])[0] == 0:
        return None  # Ambiguous across unrelated sections -> report for AI/human review
    return best


def _apply_old_line_marks_to_new_line(old_line: str, new_line: str, marker: str) -> tuple[str, str]:
    """Transfer `marker` placement from `old_line` onto `new_line`. Returns (updated_line, status)."""
    if marker in new_line:
        return new_line, "already_marked"

    # Case 1: Markdown table row -> transfer per cell
    if old_line.lstrip().startswith("|") and new_line.lstrip().startswith("|"):
        old_cells = old_line.split("|")
        new_cells = new_line.split("|")
        if len(old_cells) == len(new_cells):
            changed = False
            for idx, (oc, nc) in enumerate(zip(old_cells, new_cells)):
                if marker not in oc:
                    continue
                if marker in nc:
                    continue
                updated_cell, _ = _apply_old_line_marks_to_new_line(oc, nc, marker)
                if updated_cell != nc:
                    new_cells[idx] = updated_cell
                    changed = True
            return ("|".join(new_cells), "carried") if changed else (new_line, "already_marked")

    cnt = old_line.count(marker)
    old_stripped = old_line.strip()

    # Case 2: Whole-body wrapped line (e.g. "### ✅标题✅" or "    ✅PBL-638...✅" or "2. ✅全文✅")
    m_old_pref = _LIST_PREFIX_RE.match(old_line)
    old_body = old_line[m_old_pref.end():].strip() if m_old_pref else old_stripped
    m_new_pref = _LIST_PREFIX_RE.match(new_line)
    new_prefix = new_line[: m_new_pref.end()] if m_new_pref else new_line[: len(new_line) - len(new_line.lstrip())]
    new_body = new_line[len(new_prefix):].rstrip()
    new_trail = new_line[len(new_prefix) + len(new_body):]

    # Never carry ✅/⭐ back onto a line that was struck out (deprecated) in the newer PRD
    if _is_fully_struck(new_body):
        return new_line, "skipped_strikethrough"

    if cnt == 2 and old_body.startswith(marker) and old_body.endswith(marker):
        return f"{new_prefix}{marker}{new_body}{marker}{new_trail}", "carried"

    # Case 3: Multi-line block opening marker (single marker at start of body, e.g. "#### ✅（1）比赛列表")
    if cnt == 1 and old_body.startswith(marker):
        return f"{new_prefix}{marker}{new_body}{new_trail}", "carried"

    # Case 4: Multi-line block closing marker (single marker at end of line, e.g. "8. 点击...。✅")
    if cnt == 1 and old_body.endswith(marker):
        return f"{new_prefix}{new_body}{marker}{new_trail}", "carried"

    # Case 5: Inline span(s) `✅sub1✅ ... ✅sub2✅` inside a longer line
    if cnt >= 2 and cnt % 2 == 0:
        pat = re.compile(re.escape(marker) + r"(.+?)" + re.escape(marker))
        spans = [m.group(1) for m in pat.finditer(old_line)]
        updated = new_line
        applied = 0
        for sub in spans:
            sub_clean = sub.replace("\u00a0", " ")
            if sub_clean and sub_clean in updated:
                updated = updated.replace(sub_clean, f"{marker}{sub_clean}{marker}", 1)
                applied += 1
            else:
                # Fallback: match allowing whitespace differences (e.g. nbsp vs space or bold **)
                tokens = [re.escape(tok) for tok in re.split(r"\s+", sub_clean.strip()) if tok]
                if tokens:
                    flex_re = re.compile(r"\s*".join(tokens))
                    mf = flex_re.search(updated)
                    if mf:
                        updated = updated[: mf.start()] + f"{marker}{mf.group(0)}{marker}" + updated[mf.end():]
                        applied += 1
        if applied == len(spans):
            return updated, "carried"
        return updated, "partial"

    return new_line, "unmatched"


def carry_existing_marks(
    new_md_text: str,
    old_md_text: str,
    *,
    markers: tuple[str, ...] = ("✅", "⭐"),
) -> tuple[str, dict[str, Any]]:
    """Carry existing ✅/⭐ marks from an older PRD version onto a freshly exported PRD."""
    old_lines = old_md_text.splitlines()
    new_lines = new_md_text.splitlines()
    old_headings = _index_headings_per_line(old_lines)
    new_headings = _index_headings_per_line(new_lines)
    new_norms = [_norm_for_match(ln, markers) for ln in new_lines]

    carried: list[dict[str, Any]] = []
    already_marked: list[dict[str, Any]] = []
    unmatched: list[dict[str, Any]] = []
    used_indices: set[int] = set()

    for old_idx, old_ln in enumerate(old_lines):
        present_markers = [mk for mk in markers if mk in old_ln]
        if not present_markers:
            continue
        old_norm = _norm_for_match(old_ln, markers)
        target_idx = _find_best_target_line(
            old_norm,
            old_headings[old_idx],
            new_lines,
            new_norms,
            new_headings,
            used_indices,
        )
        if target_idx is None:
            unmatched.append({
                "oldLine": old_idx + 1,
                "headingPath": " > ".join(old_headings[old_idx][-3:]),
                "text": old_ln.strip()[:140],
                "reason": "no_unique_match_in_new_doc",
            })
            continue

        used_indices.add(target_idx)
        cur_line = new_lines[target_idx]
        line_statuses = []
        for mk in present_markers:
            cur_line, st = _apply_old_line_marks_to_new_line(old_ln, cur_line, mk)
            line_statuses.append(st)

        new_lines[target_idx] = cur_line
        if all(st in ("already_marked", "skipped_strikethrough") for st in line_statuses):
            already_marked.append({
                "oldLine": old_idx + 1,
                "newLine": target_idx + 1,
                "status": ",".join(line_statuses),
                "text": cur_line.strip()[:120],
            })
        elif any(st in ("partial", "unmatched") for st in line_statuses):
            unmatched.append({
                "oldLine": old_idx + 1,
                "newLine": target_idx + 1,
                "headingPath": " > ".join(old_headings[old_idx][-3:]),
                "text": old_ln.strip()[:140],
                "reason": ",".join(line_statuses),
            })
        else:
            carried.append({
                "oldLine": old_idx + 1,
                "newLine": target_idx + 1,
                "text": cur_line.strip()[:120],
            })

    trailing_nl = "\n" if new_md_text.endswith("\n") else ""
    report = {
        "oldMarkedLineCount": len(carried) + len(already_marked) + len(unmatched),
        "carriedCount": len(carried),
        "alreadyMarkedCount": len(already_marked),
        "unmatchedCount": len(unmatched),
        "unmatched": unmatched,
    }
    return "\n".join(new_lines) + trailing_nl, report


# ----------------------------------------------------------------------
# Remote image localization (prevent expiring DingTalk OSS signed URLs)
# ----------------------------------------------------------------------
_MD_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\((https?://[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\)")
_CONTENT_TYPE_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "image/bmp": ".bmp",
    "image/svg+xml": ".svg",
}


def _stable_image_filename(url: str, fallback_ext: str = ".png") -> str:
    """Derive a stable, collision-safe filename from a DingTalk OSS URL (ignoring expiring query params)."""
    import hashlib

    parsed = urllib.parse.urlsplit(url)
    leaf = Path(urllib.parse.unquote(parsed.path)).name
    leaf = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", leaf).strip(".")
    ext = Path(leaf).suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"}:
        ext = fallback_ext
    stem = Path(leaf).stem if leaf else ""
    # DingTalk URLs already have UUID filenames like 12c48c2d-c1d7-4a1a-b9f2-c3a61a68732f.png
    if re.fullmatch(r"[0-9a-fA-F-]{16,64}", stem):
        return f"{stem.lower()}{ext}"
    base_key = f"{parsed.netloc}{parsed.path}"
    digest = hashlib.sha256(base_key.encode("utf-8")).hexdigest()[:16]
    safe_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", stem)[:40].strip("_")
    return f"{safe_stem}_{digest}{ext}" if safe_stem else f"img_{digest}{ext}"


def _download_image_bytes(url: str, timeout: int = 30, retries: int = 2) -> tuple[bytes, str]:
    last_err: Exception | None = None
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) dingtalk-wiki-localizer/1.0"}
    for _ in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
                ctype = (resp.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
                if not data:
                    raise ValueError("Empty image response")
                return data, ctype
        except Exception as exc:
            last_err = exc
    assert last_err is not None
    raise last_err


def localize_markdown_images(
    md_text: str,
    assets_dir: Path,
    *,
    rel_prefix: str = "assets",
    max_workers: int = 8,
    fetcher: Callable[[str], tuple[bytes, str]] | None = None,
) -> tuple[str, dict[str, Any]]:
    """Download remote image URLs in Markdown into `assets_dir` and rewrite links to local relative paths."""
    matches = list(_MD_IMAGE_RE.finditer(md_text))
    if not matches:
        return md_text, {
            "totalRefs": 0,
            "uniqueUrls": 0,
            "downloaded": 0,
            "reused": 0,
            "failed": 0,
            "assetsDir": rel_prefix,
            "failedUrls": [],
        }

    assets_dir.mkdir(parents=True, exist_ok=True)
    unique_urls = list(dict.fromkeys(m.group(2) for m in matches))
    url_to_rel: dict[str, str] = {}
    failed_urls: list[dict[str, str]] = []
    reused = 0
    downloaded = 0
    dl_fn = fetcher or _download_image_bytes

    pending: list[tuple[str, str, Path]] = []
    prefix_clean = rel_prefix.replace("\\", "/").strip("/")
    for url in unique_urls:
        fname = _stable_image_filename(url)
        target = assets_dir / fname
        if target.is_file() and target.stat().st_size > 0:
            url_to_rel[url] = f"{prefix_clean}/{fname}" if prefix_clean else fname
            reused += 1
        else:
            pending.append((url, fname, target))

    def _work(item: tuple[str, str, Path]) -> tuple[str, str | None, str | None]:
        url, fname, target = item
        try:
            data, ctype = dl_fn(url)
            ext_from_ct = _CONTENT_TYPE_EXT.get(ctype)
            final_name = fname
            final_target = target
            if ext_from_ct and target.suffix.lower() != ext_from_ct and not Path(urllib.parse.urlsplit(url).path).suffix:
                final_name = target.stem + ext_from_ct
                final_target = assets_dir / final_name
            tmp = final_target.parent / f".{final_name}.tmp"
            try:
                tmp.write_bytes(data)
                tmp.replace(final_target)
            finally:
                tmp.unlink(missing_ok=True)
            rel_out = f"{prefix_clean}/{final_name}" if prefix_clean else final_name
            return url, rel_out, None
        except Exception as exc:
            return url, None, f"{type(exc).__name__}: {str(exc)[:180]}"

    if pending:
        with ThreadPoolExecutor(max_workers=max(1, min(max_workers, len(pending)))) as pool:
            futs = [pool.submit(_work, it) for it in pending]
            for fut in as_completed(futs):
                url, rel_out, err = fut.result()
                if rel_out:
                    url_to_rel[url] = rel_out
                    downloaded += 1
                else:
                    failed_urls.append({"url": url[:160], "error": err or "download_failed"})

    def _replace(m: re.Match[str]) -> str:
        alt, url = m.group(1), m.group(2)
        local_rel = url_to_rel.get(url)
        if not local_rel:
            return m.group(0)
        return f"![{alt}]({local_rel})"

    new_md = _MD_IMAGE_RE.sub(_replace, md_text)
    return new_md, {
        "totalRefs": len(matches),
        "uniqueUrls": len(unique_urls),
        "downloaded": downloaded,
        "reused": reused,
        "failed": len(failed_urls),
        "assetsDir": rel_prefix,
        "failedUrls": failed_urls[:10],
    }
