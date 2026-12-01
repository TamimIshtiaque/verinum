"""Core statistical and numerical consistency checks using exact Decimal math."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, ROUND_HALF_UP
from enum import Enum
from typing import Sequence


class Severity(str, Enum):
    """Severity level for an audit finding."""

    ERROR = "ERROR"
    WARNING = "WARNING"


@dataclass(frozen=True)
class Finding:
    """Represents a single numerical or statistical inconsistency."""

    rule: str
    severity: Severity
    message: str
    line: int = 0
    reported: str = ""
    expected: str = ""

    def to_dict(self) -> dict[str, object]:
        """Serialize finding to a JSON-friendly dictionary."""
        data = asdict(self)
        data["severity"] = self.severity.value
        return data


def _decimal_places(num_str: str) -> int:
    s = num_str.strip()
    if "." not in s:
        return 0
    return len(s.split(".", 1)[1])


def grim_test(
    mean_str: str,
    n: int,
    items: int = 1,
    line: int = 0,
) -> Finding | None:
    """Run the GRIM (Granularity-Related Invalidity of Means) test.

    Checks whether a reported mean of integer-valued observations (e.g. Likert
    scales or counts) is mathematically possible given sample size `n` and
    number of scale `items`.
    """
    if n <= 0 or items <= 0:
        return Finding(
            rule="GRIM_INVALID_N",
            severity=Severity.ERROR,
            line=line,
            reported=f"n={n}, items={items}",
            expected="n > 0 and items > 0",
            message=f"Sample size and item count must be positive (got n={n}, items={items}).",
        )

    try:
        reported_mean = Decimal(mean_str.strip())
    except InvalidOperation:
        return None

    decimals = _decimal_places(mean_str)
    denom = Decimal(n * items)

    # GRIM only has diagnostic power when denom < 10^decimals.
    if denom >= Decimal(10) ** decimals:
        return None

    quant = Decimal(10) ** -decimals
    nearest_sum = (reported_mean * denom).to_integral_value(rounding=ROUND_HALF_UP)

    for rounding in (ROUND_HALF_UP, ROUND_HALF_EVEN):
        if (nearest_sum / denom).quantize(quant, rounding=rounding) == reported_mean:
            return None

    closest_mean = (nearest_sum / denom).quantize(quant, rounding=ROUND_HALF_UP)
    return Finding(
        rule="GRIM_IMPOSSIBLE_MEAN",
        severity=Severity.ERROR,
        line=line,
        reported=mean_str.strip(),
        expected=f"{closest_mean} (nearest valid mean for N={n}, items={items})",
        message=(
            f"GRIM test failed: mean {mean_str.strip()} is mathematically impossible "
            f"for integer data with N={n} and items={items} (closest valid: {closest_mean})."
        ),
    )


def check_percentage(
    count: int,
    total: int,
    pct_str: str,
    line: int = 0,
) -> Finding | None:
    """Verify that reported percentage matches `count / total * 100` within rounding."""
    if total <= 0:
        return Finding(
            rule="PCT_INVALID_TOTAL",
            severity=Severity.ERROR,
            line=line,
            reported=f"{count}/{total}",
            expected="total > 0",
            message=f"Denominator must be positive in {count}/{total}.",
        )
    if count < 0 or count > total:
        return Finding(
            rule="PCT_COUNT_OUT_OF_RANGE",
            severity=Severity.ERROR,
            line=line,
            reported=f"{count}/{total}",
            expected=f"0 <= count <= {total}",
            message=f"Count {count} exceeds total {total}.",
        )

    clean_pct = pct_str.strip().rstrip("%").strip()
    try:
        reported_pct = Decimal(clean_pct)
    except InvalidOperation:
        return None

    decimals = _decimal_places(clean_pct)
    quant = Decimal(10) ** -decimals
    exact_pct = (Decimal(count) * Decimal(100)) / Decimal(total)

    for rounding in (ROUND_HALF_UP, ROUND_HALF_EVEN):
        if exact_pct.quantize(quant, rounding=rounding) == reported_pct:
            return None

    expected_pct = exact_pct.quantize(quant, rounding=ROUND_HALF_UP)
    return Finding(
        rule="PCT_MISMATCH",
        severity=Severity.ERROR,
        line=line,
        reported=f"{clean_pct}%",
        expected=f"{expected_pct}%",
        message=(
            f"Percentage mismatch for {count}/{total}: reported {clean_pct}%, "
            f"expected {expected_pct}%."
        ),
    )


def check_subgroup_sums(
    total: int,
    subgroups: Sequence[int],
    line: int = 0,
) -> Finding | None:
    """Verify that subgroup sample sizes sum to the reported total."""
    if not subgroups:
        return None
    subgroup_sum = sum(subgroups)
    if subgroup_sum == total:
        return None
    joined = " + ".join(str(x) for x in subgroups)
    return Finding(
        rule="SUBGROUP_SUM_MISMATCH",
        severity=Severity.ERROR,
        line=line,
        reported=f"N={total} vs ({joined} = {subgroup_sum})",
        expected=f"N={subgroup_sum}",
        message=f"Subgroup counts ({joined} = {subgroup_sum}) do not equal reported N={total}.",
    )


def check_bounds(
    *,
    mean: float | None = None,
    sd: float | None = None,
    min_val: float | None = None,
    max_val: float | None = None,
    q1: float | None = None,
    median: float | None = None,
    q3: float | None = None,
    line: int = 0,
) -> list[Finding]:
    """Check basic dispersion and order-statistic invariants."""
    findings: list[Finding] = []
    if sd is not None and sd < 0:
        findings.append(
            Finding(
                rule="NEGATIVE_SD",
                severity=Severity.ERROR,
                line=line,
                reported=f"SD={sd}",
                expected="SD >= 0",
                message=f"Standard deviation cannot be negative (got {sd}).",
            )
        )
    if min_val is not None and max_val is not None and min_val > max_val:
        findings.append(
            Finding(
                rule="MIN_EXCEEDS_MAX",
                severity=Severity.ERROR,
                line=line,
                reported=f"[{min_val}, {max_val}]",
                expected="min <= max",
                message=f"Minimum ({min_val}) exceeds maximum ({max_val}).",
            )
        )
    if mean is not None and min_val is not None and mean < min_val:
        findings.append(
            Finding(
                rule="MEAN_BELOW_MIN",
                severity=Severity.ERROR,
                line=line,
                reported=f"mean={mean}, min={min_val}",
                expected="mean >= min",
                message=f"Reported mean ({mean}) is below minimum ({min_val}).",
            )
        )
    if mean is not None and max_val is not None and mean > max_val:
        findings.append(
            Finding(
                rule="MEAN_ABOVE_MAX",
                severity=Severity.ERROR,
                line=line,
                reported=f"mean={mean}, max={max_val}",
                expected="mean <= max",
                message=f"Reported mean ({mean}) exceeds maximum ({max_val}).",
            )
        )
    if q1 is not None and median is not None and q1 > median:
        findings.append(
            Finding(
                rule="QUARTILE_ORDER_ERROR",
                severity=Severity.ERROR,
                line=line,
                reported=f"Q1={q1}, median={median}",
                expected="Q1 <= median",
                message=f"Q1 ({q1}) cannot exceed median ({median}).",
            )
        )
    if median is not None and q3 is not None and median > q3:
        findings.append(
            Finding(
                rule="QUARTILE_ORDER_ERROR",
                severity=Severity.ERROR,
                line=line,
                reported=f"median={median}, Q3={q3}",
                expected="median <= Q3",
                message=f"Median ({median}) cannot exceed Q3 ({q3}).",
            )
        )
    return findings
