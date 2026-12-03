"""Local stand-in for .github/workflows/tests.yml when GitHub Actions is unavailable.

Mirrors the workflow steps (install, pytest -v, coverage xml) without Docker/`act`.
Writes logs under evidence/ci-runs/.

Usage (from project root):
    python3 evidence/run_week3_ci_local.py            # one green run
    python3 evidence/run_week3_ci_local.py --name run1-success
    python3 evidence/run_week3_ci_local.py --fault     # temporary SD-1, then restore
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence" / "ci-runs"
PRICING = ROOT / "bookstore" / "pricing.py"
GOOD = "if premium and subtotal >= 10000:"
FAULT = "if premium and subtotal > 10000:"


def run_step(name: str, cmd: list[str], log) -> int:
    log.write(f"\n## {name}\n$ {' '.join(cmd)}\n")
    log.flush()
    proc = subprocess.run(
        cmd,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    log.write(proc.stdout or "")
    log.write(f"\n[exit {proc.returncode}]\n")
    log.flush()
    return proc.returncode


def one_run(name: str, expect_fail: bool = False) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    log_path = OUT / f"{name}.txt"
    cov_copy = OUT / f"{name}-coverage.xml"
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with log_path.open("w", encoding="utf-8") as log:
        log.write(f"local CI stand-in for .github/workflows/tests.yml\n")
        log.write(f"run: {name}\nstarted_utc: {ts}\n")
        log.write(f"python: {sys.version}\n")
        log.write("steps: install, pytest -v, coverage xml (same as workflow)\n")
        rc_install = run_step(
            "Install dependencies",
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            log,
        )
        rc_test = run_step(
            "Run tests",
            [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-v", "--tb=short"],
            log,
        )
        rc_cov = run_step(
            "Measure coverage",
            [
                sys.executable,
                "-m",
                "pytest",
                "-p",
                "no:cacheprovider",
                "--cov=bookstore",
                "--cov-branch",
                "--cov-report=term-missing",
                "--cov-report=xml",
            ],
            log,
        )
        xml = ROOT / "coverage.xml"
        uploaded = xml.is_file()
        if uploaded:
            shutil.copy2(xml, cov_copy)
        log.write(
            "\n## Upload coverage.xml (local copy of the Actions artifact step)\n"
            f"artifact_present: {uploaded}\n"
            f"artifact_copy: {cov_copy if uploaded else 'missing'}\n"
        )
        overall = 0 if (rc_install == 0 and rc_test == 0 and rc_cov == 0 and uploaded) else 1
        log.write(f"\noverall_exit: {overall}\nexpect_fail: {expect_fail}\n")
        print(f"wrote {log_path} overall_exit={overall} expect_fail={expect_fail}")
        if expect_fail:
            return 0 if overall != 0 else 1
        return overall


def apply_fault() -> None:
    text = PRICING.read_text(encoding="utf-8")
    if GOOD not in text:
        raise SystemExit(f"cannot inject fault: {GOOD!r} not in {PRICING}")
    PRICING.write_text(text.replace(GOOD, FAULT, 1), encoding="utf-8")


def restore() -> None:
    subprocess.run(
        ["git", "checkout", "--", "bookstore/pricing.py"],
        cwd=ROOT,
        check=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="manual")
    parser.add_argument(
        "--fault",
        action="store_true",
        help="temporarily re-introduce SD-1 (premium > 10000), run, restore",
    )
    args = parser.parse_args()
    if args.fault:
        apply_fault()
        try:
            rc = one_run(args.name, expect_fail=True)
        finally:
            restore()
        return rc
    return one_run(args.name, expect_fail=False)


if __name__ == "__main__":
    raise SystemExit(main())
