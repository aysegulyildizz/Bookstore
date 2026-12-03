# Online Bookstore testing project
Read the separate student project brief for the authoritative requirements and weekly tasks. Run commands from this directory using Python 3.12.

    python -m pip install -r requirements.txt
    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing

The supplied tests are only a starting point. Preserve the original implementation in Git before making changes. Do not treat the implementation as the specification.

CI: `.github/workflows/tests.yml` (Python 3.12, pytest, branch coverage, `coverage.xml` artifact). If GitHub Actions is not connected, the same steps are:

    python3 evidence/run_week3_ci_local.py --name local-success

