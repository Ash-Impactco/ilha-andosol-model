"""Run the whole planning model end to end, in order, with fixed seeds.

    .venv/bin/python run_all.py            # everything
    .venv/bin/python run_all.py --quick    # smaller Monte Carlo and grids (for tests)
    .venv/bin/python run_all.py model1     # one or more named steps

PLANNING MODEL ONLY: no rock has been spread and no field data exist. Nothing produced here is
measured or creditable removal. NDA feedstock inputs are read from data/raw (gitignored).
"""
from __future__ import annotations

import importlib
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "models"))

STEPS = [
    ("phase2", "phase2_parameters", "Parameter tables, private feedstock overlay, CO2 potential"),
    ("model1", "model1_detectability", "Model 1: soil mass balance detectability and sampling design"),
    ("model2", "model2_cation_fate", "Model 2: PHREEQC 1D Andosol column, cation fate and Method B/C"),
    ("model3", "model3_downstream", "Model 3: island river and ocean losses"),
    ("model4", "model4_net_removal", "Model 4: net removal Monte Carlo, Sobol, value of information"),
    ("first", "first_measurements", "First measurements: value-of-information tables merged by one rule"),
    ("rockchar", "rockchar", "Rock-char and biochar scenarios"),
    ("ledgercheck", "ledger_check", "Proton-budget ledger against PHREEQC on the same runs"),
    ("stats", "trial_statistics", "Trial statistics: t-test, ANOVA, MANOVA, mixed models, power"),
    ("lab", "lab_simulator", "Lab simulator: batch, columns, mesocosms"),
    ("update", "update_with_field_data", "Field-data updater (fake-data self-test)"),
    ("cdr", "cdr_options", "Other removal options on Azorean land: desk screening for the site tab"),
    ("explorer", "build_explorer", "Offline interactive explorer"),
    ("report", "build_report", "Report (Markdown and PDF)"),
    ("guide", "build_guide", "Offline guide for non-specialists (same data as the explorer; findings from the report)"),
    ("site", "build_site", "Site folder (site/), built from files that git does not ignore"),
]
AFTER_TESTS = ["build_report", "build_guide", "build_site"]     # rebuilt once after pytest: the report states the result of that run


def main(argv):
    quick = "--quick" in argv
    if quick:
        os.environ["ERW_QUICK"] = "1"
    wanted = [a for a in argv if not a.startswith("--")]
    t_all = time.time()
    for key, module, label in STEPS:
        if wanted and key not in wanted:
            continue
        if not (ROOT / "models" / f"{module}.py").exists():
            print(f"[skip] {label} (models/{module}.py not built yet)")
            continue
        t0 = time.time()
        print(f"[run ] {label}")
        mod = importlib.import_module(module)
        mod.main()
        print(f"[done] {key} in {time.time() - t0:.1f} s")
    print(f"All requested steps finished in {time.time() - t_all:.1f} s")
    if not wanted:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", str(ROOT / "tests")], cwd=ROOT)
        # The report's verification table quotes the test run, so it is built before the tests (they check it) and
        # once more after them (REVIEW.md m1). Nothing but that table and the build time changes in the second build.
        for module in AFTER_TESTS:
            if (ROOT / "models" / f"{module}.py").exists():
                print(f"[run ] {module} again, now that the tests have run")
                importlib.import_module(module).main()
        sys.exit(r.returncode)


if __name__ == "__main__":
    main(sys.argv[1:])
