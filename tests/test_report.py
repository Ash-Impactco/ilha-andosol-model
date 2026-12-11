import datetime as dt

import pandas as pd

from rockcheck import report, sampling, simulate, traceability
from rockcheck.data import get_feedstock
from rockcheck.minerals import feedstock_phases


def _record(fid="basalt_bhvo2", **extra):
    f = get_feedstock(fid)
    return report.ReportRecord(
        name=f["name"], rock_type=f["rock_type"], source=f["source_key"], oxides=f["oxides"], traces=f["traces"],
        phases=feedstock_phases(fid), d50_um=50.0, d90_um=120.0, date=dt.date(2026, 12, 10), **extra)


def test_section_order_is_the_reviewer_order():
    assert report.SECTION_ORDER == [
        "Identity", "Chemistry", "Mineralogy", "Particle size", "Potentially toxic elements",
        "CO2 potential", "Sampling and chain of custody", "Limitations"]


def test_minimal_report_is_a_pdf():
    pdf = report.build_report(_record())
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 3000


def test_full_report_with_sampling_custody_and_simulation(tmp_path):
    plan = sampling.gy_sample_mass(5.0, 0.05, fraction_of_interest=0.01, density_of_interest=4.5)
    coc = traceability.ChainOfCustody()
    sid = traceability.make_sample_id("DEMO", "SP1", dt.date(2026, 12, 10), 1)
    coc.add_event(sid, "stockpile", handled_by="A. Sampler", timestamp=dt.datetime(2026, 12, 10, 9, 0))
    coc.add_event(sid, "sample", handled_by="A. Sampler", timestamp=dt.datetime(2026, 12, 10, 9, 30))
    sim = simulate.run_simulation(simulate.SimulationInputs(phases=feedstock_phases("basalt_bhvo2"), duration_days=30, n_steps=6))
    rec = _record(sampling_plan=plan, custody=coc.to_frame(), simulation=sim, sample_id=sid,
                  psd_table=pd.DataFrame({"size_um": [10, 50, 120, 300], "passing": [10, 50, 90, 100]}))
    out = tmp_path / "r.pdf"
    pdf = report.build_report(rec, path=str(out))
    assert out.read_bytes() == pdf
    assert pdf[:5] == b"%PDF-"


def test_report_for_feedstock_with_no_trace_metals():
    rec = _record("wollastonite_h2020")
    res = report.summarise(rec)
    assert res["pte"].overall == "not reported"
    assert report.build_report(rec)[:5] == b"%PDF-"


def test_no_em_dash_in_limitations():
    assert all(chr(0x2014) not in t for t in report.GENERAL_LIMITATIONS)
