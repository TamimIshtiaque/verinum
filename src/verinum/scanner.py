"""Document scanner for Markdown, LaTeX, and plain-text research/analytics drafts."""

from __future__ import annotations

import re
from pathlib import Path

from .checks import Finding, check_percentage, check_subgroup_sums, grim_test

# Pattern 1: "12/47 (28.5%)" or "12 / 47 (28.5 %)"
_COUNT_THEN_PCT = re.compile(
    r"\b(\d+)\s*/\s*(\d+)\s*\(\s*(\d+(?:\.\d+)?)\s*%\s*\)"
)

# Pattern 2: "28.5% (12/47)"
_PCT_THEN_COUNT = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*%\s*\(\s*(\d+)\s*/\s*(\d+)\s*\)"
)

# Pattern 3: "N = 25, M = 3.42" or "n=25, mean=3.42" (optional "items=1")
_GRIM_INLINE = re.compile(
    r"\b[Nn]\s*=\s*(\d+)\s*[,;]\s*(?:[Mm]ean|M)\s*=\s*(-?\d+(?:\.\d+)?)"
    r"(?:\s*[,;]\s*items\s*=\s*(\d+))?"
)

# Pattern 4: "N = 50 (n1 = 24, n2 = 25)"
_SUBGROUP_INLINE = re.compile(
    r"\bN\s*=\s*(\d+)\s*\(([^)]+)\)"
)
_SUBGROUP_ITEM = re.compile(r"\b[a-zA-Z_]\w*\s*=\s*(\d+)\b")


def audit_text(text: str, *, run_grim: bool = True) -> list[Finding]:
    """Scan text line-by-line for numerical and statistical inconsistencies."""
    findings: list[Finding] = []

    for line_no, line in enumerate(text.splitlines(), start=1):
        for match in _COUNT_THEN_PCT.finditer(line):
            count, total, pct = int(match.group(1)), int(match.group(2)), match.group(3)
            if finding := check_percentage(count, total, pct, line=line_no):
                findings.append(finding)

        for match in _PCT_THEN_COUNT.finditer(line):
            pct, count, total = match.group(1), int(match.group(2)), int(match.group(3))
            if finding := check_percentage(count, total, pct, line=line_no):
                findings.append(finding)

        if run_grim:
            for match in _GRIM_INLINE.finditer(line):
                n = int(match.group(1))
                mean_str = match.group(2)
                items = int(match.group(3)) if match.group(3) else 1
                if finding := grim_test(mean_str, n, items=items, line=line_no):
                    findings.append(finding)

        for match in _SUBGROUP_INLINE.finditer(line):
            total = int(match.group(1))
            inner = match.group(2)
            subgroups = [int(m.group(1)) for m in _SUBGROUP_ITEM.finditer(inner)]
            if len(subgroups) >= 2:
                if finding := check_subgroup_sums(total, subgroups, line=line_no):
                    findings.append(finding)

    return findings


def audit_file(path: str | Path, *, run_grim: bool = True) -> list[Finding]:
    """Read a UTF-8 file and audit its numerical claims."""
    content = Path(path).read_text(encoding="utf-8")
    return audit_text(content, run_grim=run_grim)
