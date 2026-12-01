"""verinum: Numerical integrity & statistical consistency linter."""

from .checks import (
    Finding,
    Severity,
    check_bounds,
    check_percentage,
    check_subgroup_sums,
    grim_test,
)
from .scanner import audit_file, audit_text

__all__ = [
    "Finding",
    "Severity",
    "grim_test",
    "check_percentage",
    "check_subgroup_sums",
    "check_bounds",
    "audit_text",
    "audit_file",
]
__version__ = "0.1.0"
