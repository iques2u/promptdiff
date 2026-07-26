'''Command line interface for promptdiff.'''
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import DiffReport, compare_texts, render_text, report_as_dict


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='promptdiff',
        description='Compare prompt revisions and flag removed constraints.',
    )
    parser.add_argument('old', type=Path, help='path to the earlier prompt revision')
    parser.add_argument('new', type=Path, help='path to the later prompt revision')
    parser.add_argument('--json', action='store_true', help='emit machine-readable JSON')
    parser.add_argument(
        '--fail-on-removed-constraint',
        action='store_true',
        help='exit with status 2 when a constraint is removed',
    )
    return parser


def run(old_path: Path, new_path: Path, as_json: bool = False) -> tuple[DiffReport, str]:
    old_text = old_path.read_text(encoding='utf-8')
    new_text = new_path.read_text(encoding='utf-8')
    report = compare_texts(old_text, new_text)
    if as_json:
        payload = json.dumps(report_as_dict(report), indent=2)
    else:
        payload = render_text(report).rstrip('\n')
    return report, payload


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report, payload = run(args.old, args.new, args.json)
    except OSError as exc:
        print(f'promptdiff: {exc}', file=sys.stderr)
        return 1
    if payload:
        print(payload)
    if args.fail_on_removed_constraint and report.removed_constraints:
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
