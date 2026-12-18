"""Shared workbook generation and structural auditing for residual test cases."""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

import xlsxwriter


HEADERS = ["序号", "冲刺", "测试项", "测试点", "前置条件", "执行步骤", "预期结果", "测试结果1", "测试结果2", "测试结果3"]
WIDTHS = [8, 10, 24, 46, 42, 50, 50, 16, 16, 16]


def parse_source(source: Path) -> list[tuple[int, str, str, str]]:
    rows = []
    group = ""
    for line_number, line in enumerate(source.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.startswith("|") or line.startswith("| 序号") or re.match(r"\|\s*-", line):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 4 or not cells[2]:
            continue
        if cells[1]:
            group = re.sub(r"[`*]", "", cells[1]).strip()
        if not group:
            raise ValueError(f"测试点缺少测试项分组：{source}:{line_number}")
        rows.append((line_number, group, re.sub(r"[`*]", "", cells[2]).strip(), cells[3].strip()))
    return rows


def numbered_lines(value: str, label: str = "文本") -> list[tuple[int, str | None]]:
    lines = str(value).splitlines()
    if not lines:
        raise ValueError(f"{label}为空")
    numbers = []
    for line in lines:
        match = re.fullmatch(r"\s*(\d+)(?:\.([a-z]))?\.\s+\S.*", line)
        if not match:
            raise ValueError(f"{label}必须逐行使用“1. 内容”或映射子项“1.a. 内容”格式：{line!r}")
        numbers.append((int(match.group(1)), match.group(2)))
    parents = [parent for parent, _ in numbers]
    if not parents or parents[0] != 1 or any(current < previous or current > previous + 1 for previous, current in zip(parents, parents[1:])):
        raise ValueError(f"{label}主编号必须从1连续递增：{parents}")
    for parent in dict.fromkeys(parents):
        children = [child for number, child in numbers if number == parent]
        if len(children) == 1 and children[0] is None:
            continue
        if len(children) < 2 or children != [chr(code) for code in range(ord("a"), ord("a") + len(children))]:
            raise ValueError(f"{label}一对多结果须按{parent}.a、{parent}.b连续标注")
    return numbers


def validate_step_mapping(steps: str, expected: str) -> None:
    step_numbers = numbered_lines(steps, "执行步骤")
    if any(child is not None for _, child in step_numbers):
        raise ValueError("执行步骤只使用连续主编号")
    if [number for number, _ in step_numbers] != list(range(1, len(step_numbers) + 1)):
        raise ValueError("执行步骤编号必须从1连续递增")
    expected_numbers = numbered_lines(expected, "预期结果")
    if list(dict.fromkeys(number for number, _ in expected_numbers)) != [number for number, _ in step_numbers]:
        raise ValueError("预期结果主编号必须逐项映射执行步骤")


def _write_workbook(path: Path, source_rows, details, sprint: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook = xlsxwriter.Workbook(str(path))
    sheet = workbook.add_worksheet("功能测试用例")
    header = workbook.add_format({"bold": True, "bg_color": "#D9E1F2", "text_wrap": True, "valign": "vcenter", "align": "center", "border": 1})
    body = workbook.add_format({"text_wrap": True, "valign": "vcenter", "border": 1})
    for column, width in enumerate(WIDTHS):
        sheet.set_column(column, column, width)
    sheet.freeze_panes(1, 0)
    for column, label in enumerate(HEADERS):
        sheet.write(0, column, label, header)
    seen_groups = set()
    for index, (_, group, point, _) in enumerate(source_rows):
        precondition, steps, expected = details[index]
        row = [index + 1, sprint, group if group not in seen_groups else "", point,
               precondition, steps, expected, "", "", ""]
        seen_groups.add(group)
        for column, value in enumerate(row):
            sheet.write(index + 1, column, value, body)
        sheet.set_row(index + 1, max(48, 20 * max(len(str(steps).splitlines()), len(str(expected).splitlines()))))
    workbook.close()


def audit_workbooks(paths, source_rows, sprint: str, expected_group_count: int | None = None) -> list[list[tuple]]:
    from openpyxl import load_workbook

    workbook_rows = []
    expected_points = [row[2] for row in source_rows]
    for path in paths:
        path = Path(path)
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"工作簿不存在或为空：{path}")
        workbook = load_workbook(path, read_only=True, data_only=True)
        if "功能测试用例" not in workbook.sheetnames:
            raise ValueError(f"缺少工作表“功能测试用例”：{path}")
        rows = list(workbook["功能测试用例"].iter_rows(values_only=True))
        workbook.close()
        if not rows or tuple(rows[0]) != tuple(HEADERS) or any(len(row) != 10 for row in rows):
            raise ValueError(f"工作簿必须为标准10列：{path}")
        cases = rows[1:]
        if len(cases) != len(source_rows):
            raise ValueError(f"源测试点/用例行数不一致：{path}，源{len(source_rows)}条、用例{len(cases)}条")
        if [row[3] for row in cases] != expected_points:
            raise ValueError(f"用例测试点未按源顺序逐条映射：{path}")
        groups = []
        prior_group = ""
        closed_groups = set()
        for number, row in enumerate(cases, 1):
            if row[0] != number or row[1] != sprint:
                raise ValueError(f"序号或冲刺值错误：{path} 第{number}条")
            if not all(row[index] for index in (3, 4, 5, 6)):
                raise ValueError(f"前置条件、步骤或预期为空：{path} 第{number}条")
            group = row[2]
            if group:
                if group == prior_group:
                    raise ValueError(f"组内后续行必须留空测试项：{path} 第{number}条")
                if group in closed_groups:
                    raise ValueError(f"测试项重复分组：{path} 第{number}条")
                if prior_group:
                    closed_groups.add(prior_group)
                groups.append(group)
                prior_group = group
            elif not prior_group:
                raise ValueError(f"首条用例测试项为空：{path}")
            try:
                validate_step_mapping(row[5], row[6])
            except ValueError as error:
                raise ValueError(f"步骤与预期编号/映射错误：{path} 第{number}条：{error}") from error
            for cell in row:
                if cell is None:
                    continue
                text = str(cell)
                if "**" in text or "`" in text or re.search(r"\n\s*\n| {2,}", text):
                    raise ValueError(f"Markdown残留或异常空行/空格：{path} 第{number}条")
        if expected_group_count is not None and len(groups) != expected_group_count:
            raise ValueError(f"测试项组数错误：{path}，期望{expected_group_count}组，实际{len(groups)}组")
        workbook_rows.append(rows)
    if len(workbook_rows) > 1 and any(rows != workbook_rows[0] for rows in workbook_rows[1:]):
        raise ValueError("双路径工作簿内容不一致")
    return workbook_rows


def generate_workbooks(source_rows, details, paths, sprint: str, expected_group_count: int | None = None):
    if not source_rows or len(source_rows) != len(details):
        raise ValueError(f"源测试点与详情数量不一致：{len(source_rows)} vs {len(details)}")
    for details_row in details:
        if len(details_row) != 3:
            raise ValueError("每条详情必须包含前置条件、执行步骤、预期结果")
        for label, value in zip(("前置条件", "执行步骤", "预期结果"), details_row):
            if not str(value).strip():
                raise ValueError(f"{label}不能为空")
        validate_step_mapping(details_row[1], details_row[2])
    for path in paths:
        _write_workbook(Path(path), source_rows, details, sprint)
    return audit_workbooks(paths, source_rows, sprint, expected_group_count)


def self_test() -> None:
    source_rows = [(1, "甲组", "点甲", ""), (2, "甲组", "点乙", ""), (3, "乙组", "点丙", "")]
    details = [
        ("用户A有权限。", "1. 用户A登录。", "1. 用户A成功登录。"),
        ("准备测试数据。", "1. 打开页面。\n2. 点击查询。", "1. 页面显示。\n2. 返回匹配结果。"),
        ("准备第三条数据。", "1. 打开页面。", "1. 页面打开。"),
    ]
    with tempfile.TemporaryDirectory() as directory:
        first, second = Path(directory) / "a.xlsx", Path(directory) / "b.xlsx"
        details[1] = ("准备测试数据。", "1. 打开页面。\n2. 点击查询。", "1.a. 页面正常打开。\n1.b. 查询条件可见。\n2. 返回匹配结果。")
        generated = generate_workbooks(source_rows, details, [first, second], "十三", expected_group_count=2)
        if generated[0][2][2] not in (None, "") or generated[0][2][3] != "点乙":
            raise AssertionError("同组测试项留空规则不正确")
        try:
            numbered_lines("1. 第一步\n3. 第三步", "坏编号自测")
        except ValueError:
            pass
        else:
            raise AssertionError("编号门禁未拒绝跳号")
        try:
            validate_step_mapping("1. 点击查询。", "2. 显示结果。")
        except ValueError:
            pass
        else:
            raise AssertionError("步骤-预期映射门禁未拒绝错号")
    print("PASS shared workbook helper self-test")


if __name__ == "__main__" and "--self-test" in sys.argv:
    self_test()
