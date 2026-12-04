"""Shared pytest set-up.

Puts models/ on the import path and, after a run of the whole suite, writes the outcome to
data/derived/pytest_summary.json. The report's verification table reads that file, so the report states
the result of the last full test run and when it was made. A partial run (one file, -k, -m) writes nothing.
"""
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    args = [str(a) for a in config.args]
    partial = (any(a.endswith(".py") or "::" in a for a in args) or bool(config.getoption("keyword", ""))
               or bool(config.getoption("markexpr", "")))
    if partial:
        return
    stats = terminalreporter.stats
    count = lambda k: len([r for r in stats.get(k, []) if getattr(r, "when", "call") != "teardown"])
    out = dict(passed=count("passed"), failed=count("failed") + count("error"), skipped=count("skipped"),
               when=datetime.datetime.now().strftime("%-d %B %Y, %H:%M"))
    target = ROOT / "data" / "derived" / "pytest_summary.json"
    if target.parent.exists():
        target.write_text(json.dumps(out, indent=1) + "\n")
