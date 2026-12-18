from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(WORKSPACE / ".codex" / "skills" / "functional-residual-test-case" / "scripts"))
from case_workbook import audit_workbooks, parse_source


FILES = [
    ROOT / "module-test-cases" / "测试用例-竞彩赛事管理-第13轮冲刺.xlsx",
    ROOT.parents[3] / "test-cases" / "测试用例-竞彩赛事管理-第13轮冲刺.xlsx",
]
SOURCE = ROOT / "module-test-points" / "01-迭代测试点.md"
TRACE = ROOT / "module-test-cases" / "逐点覆盖与来源追溯.md"


def main():
    source_rows = parse_source(SOURCE)
    workbook_rows = audit_workbooks(FILES, source_rows, "十三", expected_group_count=10)
    if len(source_rows) != 36:
        raise SystemExit(f"source point count mismatch: {len(source_rows)}")
    trace_text = TRACE.read_text(encoding="utf-8")
    trace_numbers = [int(match.group(1)) for line in trace_text.splitlines()
                     if (match := re.match(r"\|\s*(\d+)\s*\|", line))]
    if trace_numbers != list(range(1, 37)):
        raise SystemExit("trace mapping must contain source cases 1 through 36 exactly once")
    if "TP22" not in trace_text or "跳过" not in trace_text or "用户确认行为" not in trace_text:
        raise SystemExit("trace must document TP22 skip boundary and confirmed behavior")
    if any("TP22" in str(value) for row in workbook_rows[0][1:] for value in row):
        raise SystemExit("skipped TP22 appears as a functional test case")
    print(f"PASS: {len(source_rows)} cases, 10 groups, 10 columns, 36 trace rows; TP22 excluded")


if __name__ == "__main__":
    main()
