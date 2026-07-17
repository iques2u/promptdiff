'''Line-oriented semantic diff for prompt revisions.'''
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from typing import Iterable

_BULLET_RE = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+')
_SPACE_RE = re.compile(r'\s+')
_CONSTRAINT_RE = re.compile(
    r'(?<![a-z])(must|never|always|only|required?|do not|shall|should not|cannot|no more than|at least)(?![a-z])',
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DiffEntry:
    kind: str
    old_line: str | None
    new_line: str | None
    old_no: int | None
    new_no: int | None


@dataclass
class DiffReport:
    entries: list[DiffEntry] = field(default_factory=list)
    removed_constraints: list[DiffEntry] = field(default_factory=list)
    added_count: int = 0
    removed_count: int = 0
    changed_count: int = 0


def normalize_line(line: str) -> str:
    stripped = _BULLET_RE.sub('', line.strip())
    return _SPACE_RE.sub(' ', stripped).lower()


def is_constraint(line: str) -> bool:
    return bool(_CONSTRAINT_RE.search(line))


def _numbered(lines: Iterable[str]) -> list[tuple[int, str]]:
    return [
        (number, line)
        for number, line in enumerate(lines, start=1)
        if line.strip()
    ]


def compare_texts(old_text: str, new_text: str) -> DiffReport:
    old_lines = _numbered(old_text.splitlines())
    new_lines = _numbered(new_text.splitlines())
    old_keys = [normalize_line(line) for _, line in old_lines]
    new_keys = [normalize_line(line) for _, line in new_lines]
    matcher = difflib.SequenceMatcher(a=old_keys, b=new_keys, autojunk=False)
    report = DiffReport()
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == 'equal':
            continue
        if tag == 'delete':
            _collect_removed(report, old_lines, i1, i2)
        elif tag == 'insert':
            _collect_added(report, new_lines, j1, j2)
        else:
            _collect_replace(report, old_lines, new_lines, i1, i2, j1, j2)
    return report


def _collect_removed(report: DiffReport, old_lines: list[tuple[int, str]], start: int, stop: int) -> None:
    for index in range(start, stop):
        number, line = old_lines[index]
        entry = DiffEntry('removed', line, None, number, None)
        report.entries.append(entry)
        report.removed_count += 1
        if is_constraint(line):
            report.removed_constraints.append(entry)


def _collect_added(report: DiffReport, new_lines: list[tuple[int, str]], start: int, stop: int) -> None:
    for index in range(start, stop):
        number, line = new_lines[index]
        report.entries.append(DiffEntry('added', None, line, None, number))
        report.added_count += 1


def _collect_replace(
    report: DiffReport,
    old_lines: list[tuple[int, str]],
    new_lines: list[tuple[int, str]],
    i1: int,
    i2: int,
    j1: int,
    j2: int,
) -> None:
    paired = min(i2 - i1, j2 - j1)
    for offset in range(paired):
        old_no, old_line = old_lines[i1 + offset]
        new_no, new_line = new_lines[j1 + offset]
        entry = DiffEntry('changed', old_line, new_line, old_no, new_no)
        report.entries.append(entry)
        report.changed_count += 1
        if is_constraint(old_line) and not is_constraint(new_line):
            report.removed_constraints.append(entry)
    _collect_removed(report, old_lines, i1 + paired, i2)
    _collect_added(report, new_lines, j1 + paired, j2)


def render_text(report: DiffReport) -> str:
    lines: list[str] = []
    for entry in report.entries:
        if entry.kind == 'added':
            lines.append(f'+ new:{entry.new_no}: {entry.new_line}')
        elif entry.kind == 'removed':
            lines.append(f'- old:{entry.old_no}: {entry.old_line}')
        else:
            lines.append(f'~ old:{entry.old_no} -> new:{entry.new_no}')
            lines.append(f'  - {entry.old_line}')
            lines.append(f'  + {entry.new_line}')
    if report.removed_constraints:
        lines.extend(['', 'removed constraints:'])
        for entry in report.removed_constraints:
            text = entry.old_line if entry.old_line is not None else ''
            lines.append(f'! {text}')
    if not lines:
        return 'no semantic line changes\n'
    return '\n'.join(lines) + '\n'


def report_as_dict(report: DiffReport) -> dict:
    return {
        'summary': {
            'added': report.added_count,
            'removed': report.removed_count,
            'changed': report.changed_count,
            'removed_constraints': len(report.removed_constraints),
        },
        'entries': [
            {
                'kind': entry.kind,
                'old_line': entry.old_line,
                'new_line': entry.new_line,
                'old_no': entry.old_no,
                'new_no': entry.new_no,
            }
            for entry in report.entries
        ],
        'removed_constraints': [
            {'old_line': entry.old_line, 'old_no': entry.old_no}
            for entry in report.removed_constraints
        ],
    }
