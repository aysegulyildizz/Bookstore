"""Order-dependent flake demo: 10 repeats before repair, 10 after.

Before: evidence/flaky_demo/test_flaky_shared_shop.py (shared module shop).
After:  tests/test_order_isolation.py (fresh shop fixture).

Each repeat is a new pytest process. Order of the two node ids is swapped
so the demo matches CI with an unordered or shuffled worker.

Run from the project root:
    python3 evidence/run_week3_flaky.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTEST = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--tb=line", "-q"]

FLAKY_FILE = "evidence/flaky_demo/test_flaky_shared_shop.py"
FLAKY_NODES = [
    f"{FLAKY_FILE}::test_order_dep_place_two_leaves_three",
    f"{FLAKY_FILE}::test_order_dep_exact_stock_from_five",
]

FIXED_FILE = "tests/test_order_isolation.py"
FIXED_NODES = [
    f"{FIXED_FILE}::test_isolated_place_two_leaves_three",
    f"{FIXED_FILE}::test_isolated_exact_stock_from_five",
]


def run_pair(nodes: list[str], label: str) -> dict:
    cmd = PYTEST + nodes
    proc = subprocess.run(
        cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    passed = proc.returncode == 0
    return {
        "label": label,
        "order": " then ".join(n.split("::")[-1] for n in nodes),
        "returncode": proc.returncode,
        "passed": passed,
        "tail": "\n".join(out.strip().splitlines()[-8:]),
    }


def ten_repeats(nodes: list[str], title: str) -> list[dict]:
    """Five times definition order, five times reversed — 10 processes."""
    print(f"\n=== {title} ===")
    results = []
    for i in range(10):
        ordered = nodes if i < 5 else list(reversed(nodes))
        label = f"{i + 1:02d}/10 {'fwd' if i < 5 else 'rev'}"
        row = run_pair(ordered, label)
        results.append(row)
        status = "PASS" if row["passed"] else "FAIL"
        print(f"{label}  {status}  order={row['order']}  rc={row['returncode']}")
        if not row["passed"]:
            for line in row["tail"].splitlines():
                if "FAILED" in line or "Error" in line or "assert" in line:
                    print(f"         {line}")
    n_pass = sum(1 for r in results if r["passed"])
    n_fail = 10 - n_pass
    print(f"summary: {n_pass} passed, {n_fail} failed / 10")
    return results


def main() -> int:
    before = ten_repeats(FLAKY_NODES, "BEFORE repair (shared module-level shop)")
    after = ten_repeats(FIXED_NODES, "AFTER repair (fresh shop fixture)")
    before_fail = sum(1 for r in before if not r["passed"])
    after_fail = sum(1 for r in after if not r["passed"])
    print("\n=== verdict ===")
    print(f"before: {before_fail}/10 failed (order-dependent flake expected)")
    print(f"after:  {after_fail}/10 failed (want 0)")
    if before_fail == 0:
        print("ERROR: demo did not flake; shared state may not be mutating.")
        return 1
    if after_fail != 0:
        print("ERROR: repaired pair still fails; isolation is incomplete.")
        return 1
    print("repaired pair is stable in both orders; flake is not in the final suite.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
