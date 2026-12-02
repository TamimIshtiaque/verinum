# verinum

**Zero-dependency numerical integrity and statistical consistency linter for researchers and data analysts.**

`verinum` audits Markdown, LaTeX, and plain-text drafts before you publish—catching impossible means, mismatched percentages, and broken subgroup totals automatically in your terminal or CI/CD pipeline.

---

## Why `verinum`?

Researchers and analysts frequently catch embarrassing numerical typos *after* publishing a paper, notebook, or executive brief:
- **Impossible integer means**: Reporting `N = 25, M = 3.42` on a 1–5 Likert scale when $25 \times 3.42 = 85.5$ is mathematically impossible for integer responses (**GRIM test**).
- **Percentage-count drift**: Writing `12/47 (28.5%)` after updating a sample size when $12 / 47 = 25.5\%$.
- **Subgroup sum mismatches**: Writing `N = 50 (treatment = 24, control = 25)` where $24 + 25 = 49 \neq 50$.
- **Dispersion & quartile violations**: Negative standard deviations, means outside `[min, max]`, or `Q1 > median`.

Existing tools (such as `statcheck` in R) focus on APA-formatted PDFs. `verinum` is a **pure Python 3.10+ CLI and library** with **zero external dependencies** and exact `Decimal` arithmetic.

---

## Screenshots

### CLI Audit &amp; Test Suite
![verinum CLI audit output](docs/screenshots/cli_audit.svg)

### Machine-Readable JSON Output (`--json`)
![verinum JSON output](docs/screenshots/json_output.svg)

---

## Installation

```bash
pip install git+https://github.com/TamimIshtiaque/verinum.git
```

Or clone and install locally:

```bash
git clone https://github.com/TamimIshtiaque/verinum.git
cd verinum
pip install -e .
```

---

## Quick Start (CLI)

Run `verinum` on the included sample report ([examples/sample_paper.md](examples/sample_paper.md)):

```bash
verinum examples/sample_paper.md
```

Output:

```text
[FAIL] examples/sample_paper.md: 3 issue(s) found:
  Line 4 [ERROR] (SUBGROUP_SUM_MISMATCH): Subgroup counts (24 + 25 = 49) do not equal reported N=50.
  Line 7 [ERROR] (PCT_MISMATCH): Percentage mismatch for 12/47: reported 28.5%, expected 25.5%.
  Line 8 [ERROR] (GRIM_IMPOSSIBLE_MEAN): GRIM test failed: mean 3.42 is mathematically impossible for integer data with N=25 and items=1 (closest valid: 3.44).
```

### Useful CLI Flags

- `--json`: Output machine-readable JSON for dashboards or scripts.
- `--strict`: Exit with code `1` if any inconsistency is found (ideal for GitHub Actions / pre-commit).
- `--no-grim`: Skip GRIM granularity checks when auditing continuous (non-integer) metrics.

---

## Python Library Usage

```python
from verinum import grim_test, check_percentage, check_subgroup_sums, check_bounds, audit_text

# 1. GRIM test (Brown & Heathers, 2017)
print(grim_test("3.42", n=25))
# -> Finding(rule='GRIM_IMPOSSIBLE_MEAN', ...)

# 2. Percentage-count consistency
print(check_percentage(12, 47, "28.5"))
# -> Finding(rule='PCT_MISMATCH', ...)

# 3. Subgroup total check
print(check_subgroup_sums(50, [24, 25]))
# -> Finding(rule='SUBGROUP_SUM_MISMATCH', ...)

# 4. Dispersion & quartile invariants
print(check_bounds(mean=5.2, sd=-0.1, min_val=1.0, max_val=5.0))

# 5. Full document scan
findings = audit_text("Success: 25/50 (50.0%). N = 25, M = 3.40.")
assert findings == []
```

---

## GitHub Actions Integration

Add numerical linting to any research repo or analytics docs repo:

```yaml
- name: Audit report numbers
  run: |
    pip install git+https://github.com/TamimIshtiaque/verinum.git
    verinum reports/*.md --strict
```

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

---

## License

[MIT](LICENSE)
