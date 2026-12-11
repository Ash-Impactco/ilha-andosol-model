"""Screening of potentially toxic elements (PTEs) against published limits.

Limits come from data/pte_limits.csv (see data/SOURCES.md). The status words:

  pass              reported value is at or below the limit and below the warn band
  warn              reported value is within the warn band below the limit
  fail              reported value is above the limit
  needs speciation  the limit is for a chemical species (hexavalent chromium)
                    that a total analysis cannot confirm or rule out
  not reported      the analysis has no value for this element
  no limit          the framework sets no limit for this element

The warn band (default: from 75% of the limit up to the limit) is a choice made
in this tool. It is not part of any regulation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import pandas as pd

from .data import PTE_ELEMENTS, load_pte_limits

WARN_FRACTION = 0.75

# Thresholds below are screening choices made in this tool, not regulatory values,
# except where a source is named.
ULTRAMAFIC_SIO2_MAX = 45.0  # wt%. Basalt is 45 to 55 wt% SiO2 (FAO lecture notes); below that is ultrabasic.
ULTRAMAFIC_MGO_MIN = 18.0  # wt%. Tool choice.
ULTRAMAFIC_NI_MIN = 500.0  # mg/kg. Tool choice.
ULTRAMAFIC_CR_MIN = 1000.0  # mg/kg. Tool choice.
RCS_QUARTZ_MIN = 1.0  # wt% crystalline silica that triggers the dust note. Tool choice.

ASBESTOS_WARNING = (
    "Ultramafic chemistry. Ultramafic rocks can contain serpentine and amphibole minerals, "
    "some of which occur in asbestiform habit (chrysotile, tremolite, actinolite, anthophyllite; "
    "see Directive 2009/148/EC, Article 2). Chemistry cannot show this. Ask for polarised light "
    "or electron microscopy and XRD for asbestiform minerals before any crushing, transport or spreading."
)
RCS_WARNING = (
    "Crystalline silica is present. Crushing and spreading can release respirable crystalline "
    "silica dust. The EU occupational limit value is 0.1 mg/m3 over 8 hours (Directive (EU) 2017/2398). "
    "Ask for the respirable fraction and plan dust control."
)


@dataclass
class ElementResult:
    element: str
    value: Optional[float]
    limit: Optional[float]
    species: str
    status: str
    message: str


@dataclass
class PTEScreen:
    framework: str
    framework_name: str
    results: List[ElementResult]
    flags: List[str] = field(default_factory=list)
    assumptions: List[str] = field(default_factory=list)

    @property
    def overall(self) -> str:
        order = ["fail", "needs speciation", "warn", "not reported", "pass", "no limit"]
        statuses = {r.status for r in self.results}
        for s in order:
            if s in statuses:
                return s
        return "no limit"

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "element": r.element,
                    "value_mg_kg": r.value,
                    "limit_mg_kg": r.limit,
                    "limit_species": r.species,
                    "status": r.status,
                    "message": r.message,
                }
                for r in self.results
            ]
        )


def frameworks() -> Dict[str, str]:
    """Available limit frameworks as {key: name}."""
    df = load_pte_limits()
    return dict(df[["framework", "framework_name"]].drop_duplicates().values.tolist())


def screen(
    traces: Dict[str, float],
    framework: str = "EU_FPR_PFC3B",
    warn_fraction: float = WARN_FRACTION,
    cr_vi: Optional[float] = None,
) -> PTEScreen:
    """Compare trace metals (mg/kg dry matter) against one framework.

    traces: total concentrations by element symbol. Leave out what was not measured.
    cr_vi: measured hexavalent chromium, if a speciation test exists.
    """
    df = load_pte_limits()
    fw = df[df["framework"] == framework]
    if fw.empty:
        raise KeyError("Unknown framework: %s" % framework)
    name = fw["framework_name"].iloc[0]
    limits = fw[fw["kind"] == "limit"].set_index("element")
    labelling = fw[fw["kind"] == "labelling"].set_index("element")

    results: List[ElementResult] = []
    for el in PTE_ELEMENTS:
        value = traces.get(el)
        value = None if value is None or pd.isna(value) else float(value)
        if value is not None and value < 0:
            raise ValueError("Negative concentration for %s" % el)
        if el not in limits.index:
            msg = "No limit for %s in this framework." % el
            if value is not None:
                msg += " Reported value: %g mg/kg." % value
            results.append(ElementResult(el, value, None, "", "no limit", msg))
            continue
        limit = float(limits.loc[el, "limit_mg_kg"])
        species = str(limits.loc[el, "species"])

        if el == "Cr":
            results.append(_chromium(value, cr_vi, limit, labelling, warn_fraction))
            continue
        if value is None:
            results.append(
                ElementResult(el, None, limit, species, "not reported", "No value reported. The limit is %g mg/kg." % limit)
            )
            continue
        suffix = ""
        if species == "inorganic":
            suffix = " The limit is for inorganic %s; the total is compared here, which is the cautious reading." % el
        if value > limit:
            status, msg = "fail", "%g mg/kg is above the limit of %g mg/kg.%s" % (value, limit, suffix)
        elif value >= warn_fraction * limit:
            status = "warn"
            msg = "%g mg/kg is within %d%% of the limit of %g mg/kg.%s" % (
                value,
                round((1 - warn_fraction) * 100),
                limit,
                suffix,
            )
        else:
            status, msg = "pass", "%g mg/kg is below the limit of %g mg/kg.%s" % (value, limit, suffix)
        results.append(ElementResult(el, value, limit, species, status, msg))

    assumptions = [
        "Values are total concentrations in mg/kg dry matter, compared with %s." % name,
        "The warn band (%d%% of the limit and above) is a choice made in this tool." % round(warn_fraction * 100),
        "A pass here is a screening result on one analysis. It is not a conformity assessment.",
        "Limits apply to the product as sold. Long-term build-up in soil from repeated spreading is a separate question.",
    ]
    return PTEScreen(framework=framework, framework_name=name, results=results, assumptions=assumptions)


def _chromium(value, cr_vi, limit, labelling, warn_fraction) -> ElementResult:
    label_note = ""
    if value is not None and "Cr" in labelling.index:
        threshold = float(labelling.loc["Cr", "limit_mg_kg"])
        if value > threshold:
            label_note = (
                " Total Cr is above %g mg/kg, so the label must state the maximum quantity and "
                "exact source of total chromium (Annex III)." % threshold
            )
    if cr_vi is not None:
        cr_vi = float(cr_vi)
        if cr_vi > limit:
            return ElementResult("Cr", value, limit, "Cr(VI)", "fail", "Cr(VI) %g mg/kg is above the limit of %g mg/kg.%s" % (cr_vi, limit, label_note))
        status = "warn" if (cr_vi >= warn_fraction * limit or label_note) else "pass"
        return ElementResult("Cr", value, limit, "Cr(VI)", status, "Cr(VI) %g mg/kg is at or below the limit of %g mg/kg.%s" % (cr_vi, limit, label_note))
    if value is None:
        return ElementResult("Cr", None, limit, "Cr(VI)", "not reported", "No chromium value reported. The limit is %g mg/kg Cr(VI)." % limit)
    if value <= limit:
        return ElementResult("Cr", value, limit, "Cr(VI)", "pass", "Total Cr %g mg/kg is below the Cr(VI) limit of %g mg/kg, so Cr(VI) cannot exceed it." % (value, limit))
    return ElementResult(
        "Cr",
        value,
        limit,
        "Cr(VI)",
        "needs speciation",
        "Total Cr is %g mg/kg. The limit is %g mg/kg for hexavalent chromium only, which a total "
        "analysis cannot confirm or rule out. A Cr(VI) test is needed.%s" % (value, limit, label_note),
    )


def chemistry_flags(
    oxides: Dict[str, float],
    traces: Dict[str, float],
    minerals: Optional[Dict[str, float]] = None,
) -> List[str]:
    """Plain-language warnings that go beyond the limit table.

    minerals: optional {mineral name: wt%} from XRD, used for the silica note.
    """
    flags: List[str] = []
    sio2 = oxides.get("SiO2")
    mgo = oxides.get("MgO") or 0.0
    ni = traces.get("Ni") or 0.0
    cr = traces.get("Cr") or 0.0
    low_silica = sio2 is not None and sio2 < ULTRAMAFIC_SIO2_MAX
    if mgo >= ULTRAMAFIC_MGO_MIN and (low_silica or ni >= ULTRAMAFIC_NI_MIN or cr >= ULTRAMAFIC_CR_MIN):
        flags.append(ASBESTOS_WARNING)
        if ni >= ULTRAMAFIC_NI_MIN or cr >= ULTRAMAFIC_CR_MIN:
            flags.append(
                "High MgO with high Ni (%g mg/kg) and Cr (%g mg/kg) is typical of olivine and "
                "serpentine rich rocks. Ni and Cr are released as the rock weathers, so soil and "
                "crop monitoring would be needed." % (ni, cr)
            )
    silica = 0.0
    if minerals:
        for name, wt in minerals.items():
            if name.lower() in ("quartz", "cristobalite", "tridymite"):
                silica += float(wt or 0.0)
    if silica >= RCS_QUARTZ_MIN:
        flags.append(RCS_WARNING + " Crystalline silica in this analysis: %.1f wt%%." % silica)
    elif minerals is None:
        flags.append(
            "No mineralogy supplied, so crystalline silica (quartz) content is unknown. "
            "Ask for XRD before judging dust risk."
        )
    return flags
