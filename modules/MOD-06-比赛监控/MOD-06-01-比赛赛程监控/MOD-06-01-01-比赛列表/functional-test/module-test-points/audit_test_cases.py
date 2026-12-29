"""Module-level audit for MOD-06-01-01 match list sprint-15 residual test cases."""

from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(WORKSPACE / ".codex" / "skills" / "functional-residual-test-case" / "scripts"))
from case_workbook import audit_workbooks, parse_source


FILES = [
    ROOT / "module-test-cases" / "测试用例-比赛列表-第15轮冲刺.xlsx",
    WORKSPACE / "test-cases" / "测试用例-比赛列表-第15轮冲刺.xlsx",
]
SOURCE = ROOT / "module-test-points" / "01-迭代测试点.md"
TRACE = ROOT / "module-test-cases" / "逐点覆盖与来源追溯.md"
SPRINT = "十五"
EXPECTED_COUNT = 22
EXPECTED_GROUPS = 6
FORBIDDEN_IN_WORKBOOK = re.compile(
    r"RSU-|API-|TP\s*\d|F-Q|Q-0\d|§\d|类别\s*[ABCD]|(?i:password|passwd|pwd)|密码\s*[:=：]|口令\s*[:=：]"
)


def main() -> None:
    source_rows = parse_source(SOURCE)
    workbook_rows = audit_workbooks(FILES, source_rows, SPRINT, expected_group_count=EXPECTED_GROUPS)
    if len(source_rows) != EXPECTED_COUNT:
        raise SystemExit(f"source point count mismatch: {len(source_rows)} != {EXPECTED_COUNT}")
    for row_index, row in enumerate(workbook_rows[0][1:], 1):
        for cell in row:
            if cell is None:
                continue
            match = FORBIDDEN_IN_WORKBOOK.search(str(cell))
            if match:
                raise SystemExit(f"forbidden code/secret {match.group(0)!r} found in case {row_index}")
    trace_text = TRACE.read_text(encoding="utf-8")
    trace_numbers = [
        int(match.group(1))
        for line in trace_text.splitlines()
        if (match := re.match(r"\|\s*(\d+)\s*\|", line))
    ]
    if trace_numbers != list(range(1, EXPECTED_COUNT + 1)):
        raise SystemExit(f"trace mapping must contain source cases 1..{EXPECTED_COUNT} once: {trace_numbers}")
    for token in ("TP 4", "TP 29", "Q-001", "监控双口径"):
        if token not in trace_text:
            raise SystemExit(f"trace missing boundary/confirmed marker: {token}")
    print(f"PASS: {len(source_rows)} cases, {EXPECTED_GROUPS} groups, 10 columns, {len(trace_numbers)} trace rows; dual paths match; zero internal codes/secrets")


if __name__ == "__main__":
    main()
