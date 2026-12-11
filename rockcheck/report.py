"""One-click PDF report for a feedstock.

The sections follow the order a registry reviewer would read them in:

1. Identity
2. Chemistry
3. Mineralogy
4. Particle size
5. Potentially toxic elements
6. CO2 potential
7. Sampling and chain of custody
8. Limitations

Every section prints its assumptions under its result. The report is a screening
document. It is not a certificate, a compliance statement or a carbon claim.
"""
from __future__ import annotations

import datetime as _dt
import io
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from . import __version__
from . import pte as _pte
from . import reactivity as _reactivity
from .co2_potential import UPPER_BOUND_NOTE, both_pathways
from .data import OXIDES, PTE_ELEMENTS
from .minerals import Phase, phases_frame

ACCENT = colors.HexColor("#0B7A75")
BLACK = colors.HexColor("#111111")
GREY = colors.HexColor("#6B6B6B")
LIGHT = colors.HexColor("#EDEDED")
RULE = colors.HexColor("#BDBDBD")

SECTION_ORDER = [
    "Identity",
    "Chemistry",
    "Mineralogy",
    "Particle size",
    "Potentially toxic elements",
    "CO2 potential",
    "Sampling and chain of custody",
    "Limitations",
]

GENERAL_LIMITATIONS = [
    "This is a screening report. It is not a certificate of analysis, a statement of regulatory "
    "compliance or a carbon removal claim.",
    "The CO2 potential is a theoretical upper bound from stoichiometry. It assumes that all of the "
    "calcium, magnesium, sodium and potassium is released and that all of the released charge is "
    "balanced by carbon. Real removal is lower and has to be measured.",
    "The trace metal screen compares total concentrations with limits. It does not cover "
    "bioavailability, soil background, cumulative loading or national rules.",
    "A value that is not reported cannot be screened. 'Not reported' is not a pass.",
    "The reactivity score is a ranking aid. Its weights and scale ends are choices made in the tool. "
    "It is not a dissolution rate and has not been calibrated against field data.",
    "Chemistry cannot show asbestiform minerals or the respirable dust fraction. Those need "
    "microscopy and dust measurements.",
    "Gy's formula gives the fundamental sampling error only. Segregation, poor increment "
    "extraction and laboratory preparation add to it.",
]


@dataclass
class ReportRecord:
    """Everything the report needs about one feedstock."""

    name: str
    rock_type: str = ""
    sample_id: str = ""
    site: str = ""
    source: str = ""
    prepared_by: str = ""
    notes: str = ""
    oxides: Dict[str, float] = field(default_factory=dict)
    traces: Dict[str, float] = field(default_factory=dict)
    phases: List[Phase] = field(default_factory=list)
    glass_wt_pct: float = 0.0
    d50_um: Optional[float] = None
    d90_um: Optional[float] = None
    psd_table: Optional[pd.DataFrame] = None
    framework: str = "EU_FPR_PFC3B"
    cr_vi: Optional[float] = None
    sampling_plan: Optional[object] = None
    custody: Optional[pd.DataFrame] = None
    simulation: Optional[object] = None
    date: Optional[_dt.date] = None


def _styles():
    base = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=base["BodyText"], fontName="Helvetica", fontSize=9, leading=12.5,
                          textColor=BLACK, alignment=TA_LEFT)
    return {
        "title": ParagraphStyle("title", parent=body, fontName="Helvetica-Bold", fontSize=18, leading=22),
        "subtitle": ParagraphStyle("subtitle", parent=body, fontSize=10, textColor=GREY),
        "h": ParagraphStyle("h", parent=body, fontName="Helvetica-Bold", fontSize=12, leading=15,
                            textColor=ACCENT, spaceBefore=10, spaceAfter=4),
        "body": body,
        "small": ParagraphStyle("small", parent=body, fontSize=7.5, leading=10, textColor=GREY),
        "note": ParagraphStyle("note", parent=body, fontSize=8, leading=10.5, textColor=GREY, leftIndent=8),
        "cell": ParagraphStyle("cell", parent=body, fontSize=8, leading=10),
        "cellb": ParagraphStyle("cellb", parent=body, fontName="Helvetica-Bold", fontSize=8, leading=10),
    }


def _fmt(value, digits=3) -> str:
    if value is None:
        return "not reported"
    try:
        if pd.isna(value):
            return "not reported"
    except (TypeError, ValueError):
        pass
    if isinstance(value, (int, float)):
        return ("%." + str(digits) + "g") % value
    return str(value)


def _table(rows, styles, col_widths=None, header=True):
    data = []
    for i, row in enumerate(rows):
        style = styles["cellb"] if (header and i == 0) else styles["cell"]
        data.append([Paragraph(escape(str(c)), style) for c in row])
    t = Table(data, colWidths=col_widths, repeatRows=1 if header else 0, hAlign="LEFT")
    cmds = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, RULE),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        cmds += [("BACKGROUND", (0, 0), (-1, 0), LIGHT), ("LINEBELOW", (0, 0), (-1, 0), 0.75, BLACK)]
    t.setStyle(TableStyle(cmds))
    return t


def _assumptions(items, styles, title="Assumptions"):
    out = [Spacer(1, 3), Paragraph("<b>%s</b>" % escape(title), styles["note"])]
    for item in items:
        out.append(Paragraph("&bull; " + escape(str(item)), styles["note"]))
    return out


def summarise(record: ReportRecord) -> dict:
    """Run the checks the report prints. Returned so the app and the tests can reuse them."""
    out = {}
    out["co2"] = both_pathways(record.oxides, subtract_inorganic_carbon=True) if record.oxides else None
    out["pte"] = _pte.screen(record.traces, framework=record.framework, cr_vi=record.cr_vi)
    minerals = {p.name.split(" ")[0]: p.wt_pct for p in record.phases}
    out["flags"] = _pte.chemistry_flags(record.oxides, record.traces, minerals)
    if record.phases:
        psd = None
        if record.psd_table is not None and len(record.psd_table) >= 2:
            psd = {"sizes_um": list(record.psd_table.iloc[:, 0]), "cumulative_passing_pct": list(record.psd_table.iloc[:, 1])}
        try:
            out["reactivity"] = _reactivity.reactivity_score(
                record.phases, glass_wt_pct=record.glass_wt_pct, d50_um=record.d50_um, d90_um=record.d90_um, psd=psd)
        except Exception as exc:  # a report should still print when the score cannot be made
            out["reactivity"] = None
            out["reactivity_error"] = str(exc)
    else:
        out["reactivity"] = None
    return out


def build_report(record: ReportRecord, path: Optional[str] = None) -> bytes:
    """Build the PDF. Returns the bytes and also writes them to ``path`` if given."""
    styles = _styles()
    results = summarise(record)
    date = record.date or _dt.date.today()
    story = []

    story.append(Paragraph("Feedstock screening report", styles["title"]))
    story.append(Paragraph(escape(record.name), styles["subtitle"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "Screening only. Theoretical CO2 figures are upper bounds. Nothing in this report is a measured "
        "or verified carbon removal.", styles["small"]))

    # 1 Identity
    story.append(Paragraph("1. Identity", styles["h"]))
    rows = [["Field", "Value"],
            ["Feedstock", record.name],
            ["Rock type", record.rock_type or "not stated"],
            ["Sample ID", record.sample_id or "not stated"],
            ["Site or stockpile", record.site or "not stated"],
            ["Source of the analysis", record.source or "not stated"],
            ["Report date", date.isoformat()],
            ["Prepared by", record.prepared_by or "not stated"],
            ["Notes", record.notes or "none"]]
    story.append(_table(rows, styles, col_widths=[45 * mm, 125 * mm]))

    # 2 Chemistry
    story.append(Paragraph("2. Chemistry", styles["h"]))
    rows = [["Oxide", "wt%"]]
    total = 0.0
    for ox in OXIDES:
        v = record.oxides.get(ox)
        if v is None or pd.isna(v):
            continue
        rows.append([ox, _fmt(v, 4)])
        if ox != "FeO":  # FeO is part of Fe2O3T when both are given
            total += float(v)
    rows.append(["Sum of the oxides listed (FeO not added to Fe2O3T)", _fmt(total, 4)])
    story.append(_table(rows, styles, col_widths=[95 * mm, 40 * mm]))
    story += _assumptions([
        "Oxides not listed were not reported. They are not counted as zero in the sum.",
        "Fe2O3T is total iron expressed as Fe2O3.",
        "A sum far from 100% points to missing volatiles (water, CO2) or a normalised analysis.",
    ], styles)

    # 3 Mineralogy
    story.append(Paragraph("3. Mineralogy", styles["h"]))
    if record.phases:
        pf = phases_frame(record.phases)
        rows = [["Phase", "wt%", "Basis", "Rate constants used"]]
        for _, r in pf.iterrows():
            if r["wt_pct"] < 0.05:
                continue
            rows.append([r["phase"], _fmt(r["wt_pct"], 3), r["basis"], r["rate_constants"]])
        if record.glass_wt_pct:
            rows.append(["glass (as entered)", _fmt(record.glass_wt_pct, 3), "entered by the user", "none (score only)"])
        story.append(_table(rows, styles, col_widths=[55 * mm, 18 * mm, 45 * mm, 52 * mm]))
        notes = ["'normative (calculated)' means the mineralogy was calculated from the chemistry with a "
                 "simplified CIPW norm. It is not a measurement and cannot show glass, clay or serpentine.",
                 "Phases with no rate constants in the tool are treated as inert."]
        story += _assumptions(notes, styles)
    else:
        story.append(Paragraph("No mineralogy was supplied or calculated.", styles["body"]))
    score = results.get("reactivity")
    if score is not None:
        story.append(Spacer(1, 4))
        story.append(Paragraph(
            "<b>Reactivity score: %.0f out of 100</b> (mineral term %.2f, glass term %.2f, size term %.2f). "
            "A screening indicator, not a rate." % (score.score, score.mineral_term, score.glass_term, score.size_term),
            styles["body"]))
        story += _assumptions([score.formula] + list(score.assumptions), styles, title="Formula and assumptions")

    # 4 Particle size
    story.append(Paragraph("4. Particle size", styles["h"]))
    rows = [["Measure", "Value"],
            ["d50 (µm)", _fmt(record.d50_um)],
            ["d90 (µm)", _fmt(record.d90_um)]]
    if score is not None:
        rows.append(["Diameter used for the score (µm)", "%s (%s)" % (_fmt(score.diameter_um), score.diameter_basis)])
    story.append(_table(rows, styles, col_widths=[70 * mm, 100 * mm]))
    if record.psd_table is not None and len(record.psd_table):
        rows = [["Size (µm)", "Cumulative passing (%)"]]
        for _, r in record.psd_table.iterrows():
            rows.append([_fmt(r.iloc[0]), _fmt(r.iloc[1])])
        story.append(Spacer(1, 3))
        story.append(_table(rows, styles, col_widths=[40 * mm, 50 * mm]))
    story += _assumptions([
        "Particle size is as entered. The tool does not check how it was measured (sieve or laser).",
        "Specific surface area was not measured. Where a surface area is needed it is the geometric "
        "area of smooth spheres, which is lower than a BET area.",
    ], styles)

    # 5 PTEs
    story.append(Paragraph("5. Potentially toxic elements", styles["h"]))
    screen = results["pte"]
    story.append(Paragraph("Framework: %s. Overall: <b>%s</b>." % (escape(screen.framework_name), escape(screen.overall)),
                           styles["body"]))
    rows = [["Element", "Value (mg/kg)", "Limit (mg/kg)", "Status", "Comment"]]
    by_el = {r.element: r for r in screen.results}
    for el in PTE_ELEMENTS:
        r = by_el.get(el)
        if r is None:
            continue
        rows.append([el, _fmt(r.value, 4), _fmt(r.limit, 4) if r.limit is not None else "none", r.status, r.message])
    story.append(Spacer(1, 3))
    story.append(_table(rows, styles, col_widths=[16 * mm, 24 * mm, 24 * mm, 28 * mm, 78 * mm]))
    story += _assumptions(list(screen.assumptions), styles)
    flags = list(screen.flags) + [f for f in results["flags"] if f not in screen.flags]
    if flags:
        story += _assumptions(flags, styles, title="Flags")

    # 6 CO2 potential
    story.append(Paragraph("6. CO2 potential (theoretical upper bound)", styles["h"]))
    co2 = results["co2"]
    if co2:
        rows = [["Pathway", "t CO2 per t rock", "mol CO2 per mol of oxide"],
                ["Bicarbonate (enhanced weathering)", "%.3f" % co2["bicarbonate"].t_co2_per_t_rock, _fmt(co2["bicarbonate"].eta)],
                ["Carbonate (mineral carbonation)", "%.3f" % co2["carbonate"].t_co2_per_t_rock, _fmt(co2["carbonate"].eta)]]
        story.append(_table(rows, styles, col_widths=[70 * mm, 40 * mm, 50 * mm]))
        story.append(Spacer(1, 3))
        story.append(Paragraph(escape(UPPER_BOUND_NOTE), styles["body"]))
        story += _assumptions(list(co2["bicarbonate"].assumptions), styles)
    else:
        story.append(Paragraph("No chemistry supplied.", styles["body"]))
    sim = record.simulation
    if sim is not None:
        s = sim.summary
        story.append(Spacer(1, 4))
        story.append(Paragraph(
            "<b>Batch weathering simulation</b> (%s). After %.0f days: pH %.2f, alkalinity %.3g meq per kg water, "
            "CO2 taken up as bicarbonate %.3g kg per t rock, before any losses. This is an upper bound from a "
            "closed beaker model, not a field prediction."
            % (escape(str(sim.engine)), float(sim.timeseries["time_days"].iloc[-1]), s["final_pH"], s["final_alkalinity_meq_kgw"],
               s["CO2_uptake_kg_per_t_rock"]), styles["body"]))
        story += _assumptions(list(sim.assumptions), styles, title="Simulation assumptions")
        story += _assumptions(list(sim.not_modelled), styles, title="Not modelled")

    # 7 Sampling and chain of custody
    story.append(Paragraph("7. Sampling and chain of custody", styles["h"]))
    plan = record.sampling_plan
    if plan is not None:
        rows = [["Quantity", "Value"],
                ["Minimum sample mass (g)", _fmt(plan.min_sample_mass_g, 4)],
                ["Sampling constant K (g/cm3)", _fmt(plan.sampling_constant_k, 4)],
                ["Increments", _fmt(plan.increments)],
                ["Mass per increment (g)", _fmt(plan.increment_mass_g, 4)]]
        story.append(_table(rows, styles, col_widths=[70 * mm, 60 * mm]))
        story += _assumptions(list(plan.assumptions) + [plan.segregation_note], styles)
    else:
        story.append(Paragraph("No sampling plan was attached to this report.", styles["body"]))
    if record.custody is not None and len(record.custody):
        story.append(Spacer(1, 4))
        cols = list(record.custody.columns)
        rows = [cols] + [[_fmt(v) if not isinstance(v, str) else v for v in row] for row in record.custody.itertuples(index=False)]
        width = 170.0 / max(1, len(cols))
        story.append(_table(rows, styles, col_widths=[width * mm] * len(cols)))
        story += _assumptions(["The chain of custody is as entered in the tool. It is a record, not proof: "
                               "signatures and sealed sample bags are outside the tool."], styles)
    else:
        story.append(Paragraph("No chain of custody was attached to this report.", styles["body"]))

    # 8 Limitations
    story.append(Paragraph("8. Limitations", styles["h"]))
    for item in GENERAL_LIMITATIONS:
        story.append(Paragraph("&bull; " + escape(item), styles["body"]))

    def _footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(GREY)
        canvas.drawString(20 * mm, 10 * mm, "RockCheck %s. Screening report. Not a carbon claim." % __version__)
        canvas.drawRightString(A4[0] - 20 * mm, 10 * mm, "Page %d" % doc.page)
        canvas.restoreState()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm,
                            bottomMargin=18 * mm, title="RockCheck feedstock screening report",
                            author=record.prepared_by or "RockCheck")
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    pdf = buf.getvalue()
    if path:
        with open(path, "wb") as fh:
            fh.write(pdf)
    return pdf
