"""The built report: tagged numbers re-read from their sources, style rules of the brief, figures and
the planning-model notice. Skipped until the report has been built."""
import json
import math
import os
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "models"))
from common import OUT  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HOME_POSIX = "/" + "Users" + "/"          # assembled from pieces: this file must not itself contain a local folder path
HOME_WINDOWS = "\\" + "Users" + "\\"
MD = ROOT / "report" / "Andosol_Isometric_Assessment.md"
PDF = ROOT / "report" / "Andosol_Isometric_Assessment.pdf"
LOG = OUT / "report_numbers.csv"
needs_report = pytest.mark.skipif(not (MD.exists() and PDF.exists() and LOG.exists()), reason="report not built yet")
NOTICE = "No rock has been spread and no field data exist"


def _same(a, b):
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-12)
    return a == b


def _pdf_text():
    import pdfplumber
    with pdfplumber.open(PDF) as pdf:
        return len(pdf.pages), "\n".join((pg.extract_text() or "") for pg in pdf.pages)


@needs_report
def test_ten_tagged_numbers_match_their_sources():
    """Ten tagged numbers drawn with a fixed seed: each is read again from its source file and must equal the
    value logged at build time, and the text must show it beside its tag."""
    import report_render as R
    log = pd.read_csv(LOG)
    numbers = log[~log.selector.str.contains('"table"')]
    md = MD.read_text(encoding="utf-8")
    for _, row in numbers.sample(10, random_state=20261204).iterrows():
        assert _same(R.recheck(row), json.loads(row["value"])), f"{row['tag']}: source changed since the report was built"
        assert f"{row['shown']} [{row['tag']}]" in md, f"{row['tag']}: '{row['shown']}' is not in the text beside its tag"


@needs_report
def test_every_tag_in_the_text_has_a_source():
    log = pd.read_csv(LOG)
    md = MD.read_text(encoding="utf-8")
    body = md.split("## Appendix A.")[0]
    used = set(re.findall(r"\bm\d+\b", " ".join(re.findall(r"\[([m\d, ]+)\]", body))))
    assert used, "no tags found in the report"
    assert used <= set(log.tag), f"tags without a source: {sorted(used - set(log.tag))[:10]}"
    assert set(log.tag) <= used, f"sources never shown in the text: {sorted(set(log.tag) - used)[:10]}"


@needs_report
def test_style_rules_of_the_brief():
    """No em or en dashes and no local folder paths in anything meant to be read; figures exist."""
    texts = {"report PDF": _pdf_text()[1]}
    for rel in ["report/Andosol_Isometric_Assessment.md", "report/summary.md", "report/lab_test_plan.md", "report/protocol_requirements.md",
                "report/interactive/explorer.html", "README.md", "ASSUMPTIONS.md", "DECISIONS.md", "data/field/README.md"]:
        f = ROOT / rel
        if f.exists():
            texts[rel] = f.read_text(encoding="utf-8")
    bad = []
    for name, text in texts.items():
        for ch, label in (("—", "em dash"), ("–", "en dash")):
            if ch in text:
                i = text.index(ch)
                bad.append(f"{name}: {label} near '{text[max(0, i - 30):i + 10]!r}'")
        if HOME_POSIX in text or HOME_WINDOWS in text:
            bad.append(f"{name}: local folder path")
    assert not bad, "\n".join(bad)
    md = texts["report/Andosol_Isometric_Assessment.md"]
    for fig in re.findall(r"\]\(\.\./figures/([^)]+)\)", md):
        assert (ROOT / "figures" / fig).exists(), fig


@needs_report
def test_planning_notice_and_no_claim_wording():
    """The notice that nothing has been spread or measured is in the Markdown, the PDF, the summary and the
    explorer; the report never says credits were issued or removal was measured."""
    pages, pdf = _pdf_text()
    md = MD.read_text(encoding="utf-8")
    assert pages >= 10
    assert NOTICE in md and NOTICE in " ".join(pdf.split())
    assert "not a carbon claim" in (ROOT / "report" / "summary.md").read_text(encoding="utf-8").lower()
    for phrase in ["credits were issued", "we measured", "was measured in the field", "measured removal of"]:
        assert phrase not in md.lower(), phrase
    assert "(anonymised)" in md
