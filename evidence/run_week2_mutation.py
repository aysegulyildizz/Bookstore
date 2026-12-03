"""Controlled one-at-a-time mutation experiment. Does not commit mutants.

Restores bookstore/*.py from git after every mutant. Run from the project root:
    python3 evidence/run_week2_mutation.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRICING = ROOT / "bookstore" / "pricing.py"
ORDERS = ROOT / "bookstore" / "orders.py"

# Mutants: relational / arithmetic / Boolean / constant. One operator or
# constant change each. Expected classification is a prediction, not a result.
MUTANTS = [
    {
        "id": "M1",
        "kind": "relational",
        "file": "bookstore/pricing.py",
        "line": 4,
        "original": "if premium and subtotal >= 10000:",
        "mutated": "if premium and subtotal > 10000:",
        "note": "off-by-one at the premium 15% closed bound (original SD-1)",
    },
    {
        "id": "M2",
        "kind": "relational",
        "file": "bookstore/pricing.py",
        "line": 16,
        "original": "if subtotal >= 15000:",
        "mutated": "if subtotal > 15000:",
        "note": "off-by-one at the free-shipping closed bound",
    },
    {
        "id": "M3",
        "kind": "relational",
        "file": "bookstore/orders.py",
        "line": 14,
        "original": "if quantity > self.stock[sku]:",
        "mutated": "if quantity >= self.stock[sku]:",
        "note": "rejects exact stock (original SD-2)",
    },
    {
        "id": "M4",
        "kind": "arithmetic",
        "file": "bookstore/pricing.py",
        "line": 26,
        "original": "discount = subtotal * discount_rate(subtotal, premium, coupon) // 100",
        "mutated": "discount = subtotal * discount_rate(subtotal, premium, coupon) // 10",
        "note": "floors discount against 10 instead of 100",
    },
    {
        "id": "M5",
        "kind": "arithmetic",
        "file": "bookstore/pricing.py",
        "line": 27,
        "original": "return subtotal - discount + shipping_fee(subtotal, premium, express)",
        "mutated": "return subtotal + discount + shipping_fee(subtotal, premium, express)",
        "note": "adds the discount instead of subtracting it",
    },
    {
        "id": "M6",
        "kind": "boolean",
        "file": "bookstore/pricing.py",
        "line": 4,
        "original": "if premium and subtotal >= 10000:",
        "mutated": "if premium or subtotal >= 10000:",
        "note": "non-premium high subtotals wrongly get 15%",
    },
    {
        "id": "M7",
        "kind": "constant",
        "file": "bookstore/pricing.py",
        "line": 5,
        "original": "        return 15\n",
        "mutated": "        return 14\n",
        "note": "premium high-band rate 15 -> 14",
    },
    {
        "id": "M8",
        "kind": "constant",
        "file": "bookstore/pricing.py",
        "line": 19,
        "original": "        return 500",
        "mutated": "        return 1000",
        "note": "premium paid shipping 500 -> 1000",
    },
    {
        "id": "M9",
        "kind": "boolean",
        "file": "bookstore/pricing.py",
        "line": 8,
        "original": "    if coupon:",
        "mutated": "    if not coupon:",
        "note": "inverts the non-premium coupon branch",
    },
    {
        "id": "M10",
        "kind": "relational",
        "file": "bookstore/orders.py",
        "line": 30,
        "original": (
            "    def cancel(self, order_id):\n"
            "        order = self.orders[order_id]\n"
            "        if order['status'] != 'PLACED':"
        ),
        "mutated": (
            "    def cancel(self, order_id):\n"
            "        order = self.orders[order_id]\n"
            "        if order['status'] == 'CANCELLED':"
        ),
        "note": "SHIPPED can be cancelled again (original SD-3)",
    },
]


def restore() -> None:
    subprocess.run(
        ["git", "checkout", "--", "bookstore/pricing.py", "bookstore/orders.py"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def apply_mutant(m: dict) -> None:
    path = ROOT / m["file"]
    text = path.read_text()
    if text.count(m["original"]) != 1:
        raise SystemExit(
            f"{m['id']}: original snippet count={text.count(m['original'])} in {m['file']}"
        )
    path.write_text(text.replace(m["original"], m["mutated"], 1))


def run_pytest(args: list[str]) -> dict:
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "--tb=no",
            "-q",
            *args,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    failed = []
    for line in out.splitlines():
        if line.startswith("FAILED "):
            failed.append(line[len("FAILED ") :].split(" - ", 1)[0].strip())
    summary = ""
    for line in reversed(out.splitlines()):
        if "passed" in line or "failed" in line or "error" in line:
            summary = line.strip()
            break
    if proc.returncode == 0:
        classification = "survived"
    else:
        classification = "killed"
    return {
        "returncode": proc.returncode,
        "summary": summary,
        "failed": failed,
        "classification": classification,
        "output_tail": "\n".join(out.splitlines()[-8:]),
    }


def main() -> int:
    restore()
    rows = []
    try:
        for m in MUTANTS:
            apply_mutant(m)
            starter = run_pytest(["tests/test_starter.py"])
            expanded = run_pytest([])
            restore()
            row = {
                "id": m["id"],
                "kind": m["kind"],
                "file": m["file"],
                "line": m["line"],
                "original": m["original"].replace("\n", " / "),
                "mutated": m["mutated"].replace("\n", " / "),
                "note": m["note"],
                "starter": starter["classification"],
                "starter_failed": starter["failed"],
                "starter_summary": starter["summary"],
                "expanded": expanded["classification"],
                "expanded_failed": expanded["failed"],
                "expanded_summary": expanded["summary"],
            }
            if expanded["classification"] == "killed":
                row["final"] = "killed"
            else:
                row["final"] = "survived"
            rows.append(row)
            print(
                f"{m['id']} {m['kind']:11} starter={row['starter']:8} "
                f"expanded={row['expanded']:8} killers={len(expanded['failed'])}",
                flush=True,
            )
    finally:
        restore()

    out_json = ROOT / "evidence" / "week2-mutation-results.json"
    out_txt = ROOT / "evidence" / "week2-mutation-log.txt"
    out_json.write_text(json.dumps(rows, indent=2) + "\n")

    killed = sum(1 for r in rows if r["final"] == "killed")
    survived = [r for r in rows if r["final"] == "survived"]
    equivalent = []  # none pre-classified; surviving would be reviewed, not assumed equivalent
    denom = killed + len(survived)
    score = (killed / denom * 100) if denom else 0.0

    lines = [
        "Week 2 controlled mutation experiment",
        "Baseline: corrected implementation (git HEAD after SD-1/SD-2/SD-3).",
        "Each mutant is a single change; source restored from git after every run.",
        "Live mutants are not committed.",
        "",
        f"Mutants: {len(rows)}",
        f"Killed (expanded suite): {killed}",
        f"Survived (non-equivalent until reviewed): {len(survived)}",
        f"Equivalent / invalid / timeout: 0 / 0 / 0",
        f"Mutation score = killed / (killed + non-equivalent survived) = "
        f"{killed}/{denom} = {score:.1f}%",
        "",
        "ID   kind         file:line                    starter   expanded  first expanded killer",
        "-" * 110,
    ]
    for r in rows:
        loc = f"{r['file']}:{r['line']}"
        first = r["expanded_failed"][0] if r["expanded_failed"] else "-"
        lines.append(
            f"{r['id']:<4} {r['kind']:<12} {loc:<27} {r['starter']:<9} {r['expanded']:<9} {first}"
        )
    lines.append("")
    lines.append("Per-mutant detail")
    lines.append("-" * 110)
    for r in rows:
        lines.append(f"{r['id']} ({r['kind']}) {r['file']}:{r['line']}")
        lines.append(f"  original: {r['original']}")
        lines.append(f"  mutated:  {r['mutated']}")
        lines.append(f"  note:     {r['note']}")
        lines.append(f"  starter:  {r['starter']}  {r['starter_summary']}  failed={r['starter_failed']}")
        lines.append(
            f"  expanded: {r['expanded']}  {r['expanded_summary']}  "
            f"n_failed={len(r['expanded_failed'])}"
        )
        if r["expanded_failed"]:
            shown = r["expanded_failed"][:8]
            extra = "" if len(r["expanded_failed"]) <= 8 else f" (+{len(r['expanded_failed'])-8} more)"
            lines.append(f"  killers:  {', '.join(shown)}{extra}")
        lines.append("")
    out_txt.write_text("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
