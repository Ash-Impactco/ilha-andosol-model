"""Smoke tests for the Streamlit app, run headless with Streamlit's own test harness."""
import pathlib

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(pathlib.Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")


def _run(**session):
    at = AppTest.from_file(APP, default_timeout=120)
    for k, v in session.items():
        at.session_state[k] = v
    at.run()
    return at


def test_app_starts_without_errors():
    at = _run()
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    assert [t.label for t in at.tabs] == ["Feedstock check", "Sampling", "Traceability", "Weathering simulator", "Soil column", "Compare", "Report"]


@pytest.mark.parametrize("fid", ["basalt_bcr2", "dunite_dts1", "wollastonite_h2020"])
def test_each_library_feedstock_renders(fid):
    at = _run(feedstock_choice=fid)
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def test_custom_feedstock_renders():
    at = _run(feedstock_choice="Custom (enter your own analysis)")
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def test_simulation_button_gives_a_result():
    at = _run()
    [b for b in at.button if b.key == "sim_run"][0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert "simulation" in at.session_state
    assert at.session_state["simulation"].summary["CO2_uptake_kg_per_t_rock"] > 0


def test_soil_column_button_gives_a_result():
    at = _run(col_years=0.5)
    [b for b in at.button if b.key == "col_run"][0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    res = at.session_state["column"]
    assert res.budget["released_eq_ha"] > 0


def test_worked_custody_example_fills_the_table():
    at = _run()
    [b for b in at.button if b.key == "tr_example"][0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.session_state["custody"].to_frame()) == 5
