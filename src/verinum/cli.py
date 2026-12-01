"""Command-line interface for verinum."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .checks import Finding
from .scanner import audit_file


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="verinum",
        description="Audit research papers, markdown reports, and analytics briefs for numerical inconsistencies.",
    )
    parser.add_argument(
        "paths",
        nargs="+",
        help="One or more Markdown, LaTeX, or text files to audit.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit findings as machine-readable JSON.",
    )
    parser.add_argument(
        "--no-grim",
        action="store_true",
        help="Disable GRIM mean granularity checks (useful for non-integer continuous metrics).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with status code 1 if any finding is detected.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    all_results: list[tuple[str, list[Finding]]] = []
    total_findings = 0

    for raw_path in args.paths:
        path = Path(raw_path)
        if not path.is_file():
            print(f"verinum: file not found: {raw_path}", file=sys.stderr)
            return 2
        findings = audit_file(path, run_grim=not args.no_grim)
        total_findings += len(findings)
        all_results.append((str(path), findings))

    if args.as_json:
        payload = {
            "total_findings": total_findings,
            "files": [
                {"path": path, "findings": [f.to_dict() for f in findings]}
                for path, findings in all_results
            ],
        }
        print(json.dumps(payload, indent=2))
    else:
        for path, findings in all_results:
            if not findings:
                print(f"[PASS] {path}: 0 numerical inconsistencies found.")
                continue
            print(f"[FAIL] {path}: {len(findings)} issue(s) found:")
            for f in findings:
                print(f"  Line {f.line} [{f.severity.value}] ({f.rule}): {f.message}")

    if args.strict and total_findings > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
