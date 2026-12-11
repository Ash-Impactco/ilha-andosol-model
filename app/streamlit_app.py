"""RockCheck web app.

Run from the repository root with:

    streamlit run app/streamlit_app.py

Six tabs: Feedstock check, Sampling, Traceability, Weathering simulator, Compare, Report.
Every result has its assumptions in an expandable box right under it.
"""
from __future__ import annotations

import datetime as dt
import html
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# Lets the app run from a plain checkout, before "pip install -e ." has been done.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import rockcheck  # noqa: E402
from rockcheck import column, pte, reactivity, report, sampling, simulate, traceability
from rockcheck.co2_potential import UPPER_BOUND_NOTE, both_pathways
from rockcheck.data import OXIDES, PTE_ELEMENTS, get_feedstock, get_measured_minerals, load_feedstocks, load_minerals
from rockcheck.minerals import feedstock_phases, phases_frame, phases_from_measured
from rockcheck.norm import cipw_norm

ACCENT, BLACK, GREY, LIGHT = "#0B7A75", "#111111", "#7A7A7A", "#C9C9C9"
CUSTOM = "Custom (enter your own analysis)"
LINE_STYLES = ["-", "--", ":", "-."]

st.set_page_config(page_title="RockCheck", page_icon=None, layout="wide")
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": BLACK})


def assumptions_box(items, label="Assumptions", extra=None):
    """The small expandable box that sits under every result."""
    with st.expander(label):
        for item in items:
            st.markdown("- " + str(item))
        if extra:
            st.caption(extra)


def note(text, strong=False):
    """A grey callout. The app uses black, white and grey with one accent colour, so the
    coloured Streamlit boxes are not used for notes and warnings."""
    bar = BLACK if strong else ACCENT
    label = "<b>Check this.</b> " if strong else ""
    st.markdown(
        '<div style="background:#F2F2F2;border-left:4px solid %s;padding:0.6rem 0.9rem;margin:0.3rem 0 0.8rem 0;'
        'border-radius:2px;color:#111111;font-size:0.95rem;line-height:1.45">%s%s</div>' % (bar, label, html.escape(str(text))),
        unsafe_allow_html=True)


def bounded_caption():
    st.caption("Theoretical or simulated upper bound. Not a measured or verified removal.")


# ---------------------------------------------------------------- sidebar: the feedstock in use
library = load_feedstocks()
names = dict(zip(library["id"], library["name"]))

with st.sidebar:
    st.title("RockCheck")
    st.caption("Open feedstock checker and weathering simulator for enhanced rock weathering. Version %s." % rockcheck.__version__)
    choice = st.selectbox("Feedstock", list(names) + [CUSTOM], format_func=lambda k: names.get(k, k), key="feedstock_choice")

    if choice == CUSTOM:
        st.markdown("**Your analysis**")
        fs_name = st.text_input("Name", "My feedstock", key="custom_name")
        rock_type = st.text_input("Rock type", "", key="custom_rock_type")
        st.caption("Major oxides in wt%. Leave a cell empty if it was not measured.")
        ox_default = pd.DataFrame({"oxide": OXIDES, "wt_pct": [49.0, 2.0, 14.0, 12.0, None, 0.2, 7.0, 10.0, 2.5, 0.6, 0.3, None, None]})
        ox_table = st.data_editor(ox_default, hide_index=True, key="custom_oxides", disabled=["oxide"])
        st.caption("Trace metals in mg/kg dry matter. Empty means not reported.")
        tr_default = pd.DataFrame({"element": PTE_ELEMENTS, "mg_kg": [None] * len(PTE_ELEMENTS)})
        tr_table = st.data_editor(tr_default, hide_index=True, key="custom_traces", disabled=["element"])
        oxides = {r["oxide"]: float(r["wt_pct"]) for _, r in ox_table.iterrows() if pd.notna(r["wt_pct"])}
        traces = {r["element"]: float(r["mg_kg"]) for _, r in tr_table.iterrows() if pd.notna(r["mg_kg"])}
        source = "entered by the user"
        notes = ""
        measured = None
        st.markdown("**Mineralogy**")
        mode = st.radio("Where does the mineralogy come from?", ["Calculate a norm from the chemistry", "Enter XRD phases"], key="custom_min_mode")
        if mode == "Enter XRD phases":
            options = list(load_minerals()["mineral"]) + ["unspecified"]
            xrd_default = pd.DataFrame({"mineral": ["anorthite", "diopside", "unspecified"], "wt_pct": [45.0, 25.0, 30.0]})
            xrd = st.data_editor(
                xrd_default, hide_index=True, num_rows="dynamic", key="custom_xrd",
                column_config={"mineral": st.column_config.SelectboxColumn("mineral", options=options, required=True)})
            xrd = xrd.dropna(subset=["mineral", "wt_pct"])
            if len(xrd):
                measured = xrd.assign(basis="measured XRD (entered)")
    else:
        f = get_feedstock(choice)
        fs_name, rock_type, source, notes = f["name"], f["rock_type"], f["source_key"], f["notes"]
        oxides, traces = f["oxides"], f["traces"]
        measured = get_measured_minerals(choice)
        st.caption("Published analysis. Source key: %s. See data/SOURCES.md." % source)

    st.markdown("**Particle size and glass**")
    d50 = st.number_input("d50 (µm)", min_value=0.1, max_value=50000.0, value=50.0, step=5.0, key="d50")
    d90 = st.number_input("d90 (µm)", min_value=0.1, max_value=50000.0, value=150.0, step=10.0, key="d90")
    glass = st.number_input("Glass or amorphous content (wt%)", min_value=0.0, max_value=100.0, value=0.0, step=5.0, key="glass",
                            help="From XRD with an internal standard. Leave at 0 if unknown. Glass counts in the score only. The simulator has no glass rate law.")
    st.caption("The library holds chemistry, not particle size. Enter the size of your own material.")

phase_error = None
try:
    if measured is not None and len(measured):
        phases = phases_from_measured(measured)
    else:
        phases = feedstock_phases(oxides=oxides) if oxides else []
except Exception as exc:  # show the reason in the app instead of a stack trace
    phases, phase_error = [], str(exc)

st.title("RockCheck")
st.markdown(
    "Screen a rock for enhanced rock weathering: **what it could capture at most, what it carries, how fast it is "
    "likely to react, how much to sample, and what a simple model says it does in soil water.** "
    "Every number is a screening result with its assumptions shown. Nothing here is a verified carbon removal.")
st.markdown("Feedstock in use: **%s**%s" % (fs_name, " (%s)" % rock_type if rock_type else ""))
if notes:
    st.caption(str(notes))

tab_check, tab_sampling, tab_trace, tab_sim, tab_column, tab_compare, tab_report = st.tabs(
    ["Feedstock check", "Sampling", "Traceability", "Weathering simulator", "Soil column", "Compare", "Report"])

# ---------------------------------------------------------------- 1. Feedstock check
with tab_check:
    st.subheader("Theoretical CO2 potential")
    if oxides:
        subtract = st.checkbox("Subtract carbon already in the rock as carbonate (uses the CO2 value of the analysis)", value=True, key="subtract_c")
        co2 = both_pathways(oxides, subtract_inorganic_carbon=subtract)
        c1, c2 = st.columns(2)
        c1.metric("Bicarbonate pathway, enhanced weathering (t CO2 per t rock)", "%.3f" % co2["bicarbonate"].t_co2_per_t_rock)
        c2.metric("Carbonate pathway, mineral carbonation (t CO2 per t rock)", "%.3f" % co2["carbonate"].t_co2_per_t_rock)
        note(UPPER_BOUND_NOTE)
        contrib = pd.DataFrame({"bicarbonate": co2["bicarbonate"].contributions, "carbonate": co2["carbonate"].contributions}).fillna(0.0).round(4)
        contrib.index.name = "contribution (t CO2 per t rock)"
        st.dataframe(contrib)
        assumptions_box(co2["bicarbonate"].assumptions + ["Carbonate pathway: " + a for a in co2["carbonate"].assumptions[:2]])
    else:
        note("Enter at least one oxide to calculate a CO2 potential.", strong=True)

    st.subheader("Potentially toxic elements")
    fw = pte.frameworks()
    c1, c2 = st.columns([2, 1])
    framework = c1.selectbox("Limits to screen against", list(fw), format_func=lambda k: fw[k], key="framework")
    cr_known = c2.checkbox("Cr(VI) was measured", value=False, key="cr_known")
    cr_vi = c2.number_input("Cr(VI) (mg/kg)", min_value=0.0, value=0.0, step=0.1, key="cr_vi") if cr_known else None
    screen = pte.screen(traces, framework=framework, cr_vi=cr_vi)
    st.markdown("Overall result: **%s**" % screen.overall)
    st.dataframe(screen.to_frame(), hide_index=True)
    flags = list(screen.flags) + [f for f in pte.chemistry_flags(oxides, traces, {p.name.split(" ")[0]: p.wt_pct for p in phases}) if f not in screen.flags]
    for flag in flags:
        note(flag, strong=True)
    assumptions_box(screen.assumptions, extra="'not reported' is not a pass. 'needs speciation' means a total chromium value cannot be compared with a hexavalent chromium limit.")

    st.subheader("Mineralogy")
    if phase_error:
        st.error("The mineralogy could not be built: %s" % phase_error)
    elif phases:
        st.dataframe(phases_frame(phases), hide_index=True)
        normative = any("normative" in p.basis for p in phases)
        box = ["Phases with no rate constants in the tool are treated as inert."]
        if normative:
            n = cipw_norm(oxides)
            box = ["This mineralogy is a simplified CIPW norm calculated from the chemistry. It is not a measurement. "
                   "It cannot show glass, clay, serpentine or carbonate."] + list(n.assumptions) + list(n.warnings) + box
        assumptions_box(box)
    else:
        note("No mineralogy yet.", strong=True)

    st.subheader("Reactivity score")
    if phases:
        try:
            score = reactivity.reactivity_score(phases, glass_wt_pct=glass, d50_um=d50, d90_um=d90)
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Score (0 to 100)", "%.0f" % score.score)
            c2.metric("Mineral term M", "%.2f" % score.mineral_term)
            c3.metric("Glass term G", "%.2f" % score.glass_term)
            c4.metric("Size term S", "%.2f" % score.size_term)
            st.caption("A screening indicator for ranking rocks. It is not a dissolution rate and not a prediction.")
            st.markdown("**Formula and weights**")
            st.code(
                "score = 100 x (%.1f x (M + G) + %.1f x S)\n"
                "M = sum over minerals of mass fraction x rate factor\n"
                "rate factor = (log10 rate - (%g)) / (%g - (%g)), clipped to 0..1, rate at pH %.1f and %g C\n"
                "G = glass mass fraction x %.2f\n"
                "S = 1 at %g um or finer, 0 at %g um or coarser, linear in log10(diameter)"
                % (reactivity.W_CHEM, reactivity.W_SIZE, reactivity.LOG_R_SLOW, reactivity.LOG_R_FAST, reactivity.LOG_R_SLOW,
                   reactivity.REF_PH, reactivity.REF_TEMP_C, reactivity.F_GLASS, reactivity.D_FINE_UM, reactivity.D_COARSE_UM),
                language=None)
            st.dataframe(score.breakdown, hide_index=True)
            assumptions_box(score.assumptions, extra="The weights, the two ends of each scale and the glass factor are choices made in this tool, not published values.")
        except Exception as exc:
            st.error("The score could not be calculated: %s" % exc)
    else:
        note("A mineralogy is needed for the score.", strong=True)

# ---------------------------------------------------------------- 2. Sampling
with tab_sampling:
    st.subheader("How much sample is enough?")
    st.markdown("Gy's formula for the fundamental sampling error: the error that remains even when the sample is taken perfectly, "
                "because the rock is made of different grains.")
    c1, c2, c3 = st.columns(3)
    top_mm = c1.number_input("Top particle size (mm)", min_value=0.001, value=5.0, step=1.0, key="gy_top",
                             help="The sieve size that about 95% of the material passes.")
    target = c2.number_input("Target relative error (%)", min_value=0.1, max_value=100.0, value=5.0, step=1.0, key="gy_target",
                             help="One standard deviation, relative to the grade of the constituent.") / 100.0
    lot_kg = c3.number_input("Lot mass (kg, optional, 0 = very large)", min_value=0.0, value=0.0, step=1000.0, key="gy_lot")
    how = st.radio("Heterogeneity", ["Describe the constituent of interest", "Enter the sampling constant K directly"], horizontal=True, key="gy_how")
    kwargs = {}
    if how.startswith("Describe"):
        c1, c2, c3 = st.columns(3)
        frac = c1.number_input("Mass fraction of the constituent (%)", min_value=0.0001, max_value=99.99, value=1.0, step=0.5, key="gy_frac") / 100.0
        rho_i = c2.number_input("Density of the constituent (g/cm3)", min_value=0.5, value=4.5, step=0.1, key="gy_rho_i")
        rho_r = c3.number_input("Density of the rest (g/cm3)", min_value=0.5, value=2.9, step=0.1, key="gy_rho_r")
        c1, c2, c3 = st.columns(3)
        lib = c1.number_input("Liberation size (mm, 0 = fully liberated)", min_value=0.0, value=0.0, step=0.1, key="gy_lib",
                              help="Grain size of the constituent. 0 takes the cautious case of free grains.")
        shape = c2.number_input("Shape factor f", min_value=0.05, max_value=1.0, value=0.5, step=0.05, key="gy_f")
        g = c3.selectbox("Size range factor g", [0.25, 0.5, 0.75, 1.0], index=0, key="gy_g",
                         help="0.25 for unsized material, 0.5 or 0.75 for closely sized material, 1 for uniform grains.")
        kwargs = dict(fraction_of_interest=frac, density_of_interest=rho_i, density_of_rest=rho_r,
                      liberation_size_mm=lib if lib > 0 else None, shape_factor=shape, size_range_factor=g)
    else:
        kwargs = dict(heterogeneity_constant=st.number_input("Sampling constant K (g/cm3)", min_value=0.0001, value=50.0, step=5.0, key="gy_k"))
    increments = st.number_input("Increments", min_value=1, value=sampling.MIN_INCREMENTS, step=1, key="gy_inc")
    try:
        plan = sampling.gy_sample_mass(top_mm, target, lot_mass_kg=lot_kg if lot_kg > 0 else None, increments=int(increments), **kwargs)
        st.session_state["sampling_plan"] = plan
        c1, c2, c3 = st.columns(3)
        mass = plan.min_sample_mass_g
        c1.metric("Minimum sample mass", "%.3g kg" % (mass / 1000.0) if mass >= 1000 else "%.3g g" % mass)
        c2.metric("Increments", "%d" % plan.increments)
        c3.metric("Mass per increment", "%.3g g" % plan.increment_mass_g)
        st.caption("Sampling constant K = %.4g g/cm3. Factors: %s" % (plan.sampling_constant_k, ", ".join("%s = %.3g" % kv for kv in plan.factors.items())))
        if increments < sampling.MIN_INCREMENTS:
            note("Fewer than %d increments. Guidance for incremental sampling recommends at least %d to control grouping and segregation error."
                 % (sampling.MIN_INCREMENTS, sampling.MIN_INCREMENTS), strong=True)
        note(plan.segregation_note, strong=True)
        assumptions_box(plan.assumptions)
    except Exception as exc:
        st.error("The sample mass could not be calculated: %s" % exc)

# ---------------------------------------------------------------- 3. Traceability
with tab_trace:
    st.subheader("Sample IDs")
    c1, c2, c3, c4 = st.columns(4)
    site = c1.text_input("Site code", "DEMO", key="tr_site")
    pile = c2.text_input("Stockpile code", "SP1", key="tr_pile")
    day = c3.date_input("Sampling date", dt.date.today(), key="tr_date")
    count = c4.number_input("How many samples", min_value=1, max_value=200, value=6, step=1, key="tr_count")
    try:
        ids = traceability.make_sample_ids(site, pile, int(count), date=day)
    except Exception as exc:
        ids = []
        st.error(str(exc))
    if ids:
        st.code("\n".join(ids), language=None)
        st.caption("Format: SITE-STOCKPILE-YYYYMMDD-NNN. The ID is printed in the QR code and under it.")
        c1, c2 = st.columns(2)
        c1.download_button("Download QR label sheet (PDF)", traceability.label_sheet_pdf(ids, subtitle=fs_name), "rockcheck_labels.pdf", "application/pdf", key="dl_labels_pdf")
        c2.download_button("Download QR label sheet (PNG)", traceability.label_sheet_png(ids, subtitle=fs_name), "rockcheck_labels.png", "image/png", key="dl_labels_png")
        st.image(traceability.label_sheet_png(ids[:6], subtitle=fs_name, rows=2), caption="Preview of the first labels", width=520)

    st.subheader("Chain of custody")
    st.markdown("One row per hand-over. The flow is: " + " → ".join(traceability.STAGES) + ".")
    if "custody" not in st.session_state:
        st.session_state["custody"] = traceability.ChainOfCustody()
    coc = st.session_state["custody"]
    with st.form("custody_form", clear_on_submit=False):
        c1, c2, c3 = st.columns(3)
        ev_id = c1.selectbox("Sample ID", ids or [""], key="ev_id")
        ev_stage = c2.selectbox("Stage", traceability.STAGES, key="ev_stage")
        ev_loc = c3.text_input("Location", "", key="ev_loc")
        c1, c2, c3 = st.columns(3)
        ev_by = c1.text_input("Handed over by", "", key="ev_by")
        ev_to = c2.text_input("Received by", "", key="ev_to")
        ev_mass = c3.number_input("Mass (kg, 0 = not recorded)", min_value=0.0, value=0.0, step=0.5, key="ev_mass")
        ev_ref = st.text_input("Reference (lab report number, field batch, bag seal)", "", key="ev_ref")
        submitted = st.form_submit_button("Add event")
    if submitted:
        try:
            coc.add_event(ev_id, ev_stage, location=ev_loc, handled_by=ev_by, received_by=ev_to,
                          mass_kg=ev_mass if ev_mass > 0 else None, reference=ev_ref)
            note("Event added.")
        except Exception as exc:
            st.error(str(exc))
    c1, c2 = st.columns(2)
    if c1.button("Fill in a worked example", key="tr_example") and ids:
        coc = traceability.ChainOfCustody()
        t0 = dt.datetime.combine(day, dt.time(9, 0))
        steps = [("stockpile", "Stockpile " + pile, "Field sampler", "", 0, None, "30 increments"),
                 ("sample", "Site store", "Field sampler", "Courier", 1, 5.0, "Bag seal 0001"),
                 ("lab", "Laboratory", "Courier", "Lab reception", 3, 5.0, "Lab job 0001"),
                 ("result", "Laboratory", "Lab analyst", "Project file", 12, None, "Report 0001"),
                 ("field batch", "Field block A", "Project file", "Spreading contractor", 20, None, "Batch 0001")]
        for stage, loc, by, to, add_days, mass_kg, ref in steps:
            coc.add_event(ids[0], stage, location=loc, handled_by=by, received_by=to, mass_kg=mass_kg, reference=ref,
                          timestamp=t0 + dt.timedelta(days=add_days))
        st.session_state["custody"] = coc
    if c2.button("Clear the table", key="tr_clear"):
        coc = traceability.ChainOfCustody()
        st.session_state["custody"] = coc
    frame = coc.to_frame()
    if len(frame):
        st.dataframe(frame, hide_index=True)
        st.download_button("Download chain of custody (CSV)", coc.to_csv(), "rockcheck_chain_of_custody.csv", "text/csv", key="dl_coc")
        st.markdown("**Where each sample is now**")
        st.dataframe(coc.status_table(), hide_index=True)
    else:
        st.caption("No events yet. Add one above or fill in the worked example.")
    assumptions_box([
        "The table is a record kept by the person using the tool. It does not prove custody. Signatures, sealed bags and lab receipts do that.",
        "Stages must follow the order of the flow. A sample cannot reach the lab before it was taken.",
        "Nothing is stored on a server. Download the CSV to keep the record.",
    ], label="What this record is and is not")

# ---------------------------------------------------------------- 4. Weathering simulator
with tab_sim:
    st.subheader("Batch weathering in soil water")
    st.markdown("One kilogram of soil water, open to soil air at a fixed CO2 level, with the rock dissolving at laboratory rates. "
                "Engine: **%s** with **%s**." % (simulate.ENGINE, simulate.DATABASE))
    c1, c2, c3, c4 = st.columns(4)
    rate = c1.number_input("Application rate (t/ha)", min_value=0.1, max_value=500.0, value=20.0, step=5.0, key="sim_rate")
    size = c2.number_input("Particle diameter (µm)", min_value=0.5, max_value=5000.0, value=float(d50), step=5.0, key="sim_size")
    ph0 = c3.number_input("Soil water pH at the start", min_value=3.0, max_value=9.0, value=5.5, step=0.1, key="sim_ph")
    pco2 = c4.number_input("Soil air CO2 (µatm)", min_value=400.0, max_value=50000.0, value=4000.0, step=500.0, key="sim_pco2")
    c1, c2, c3, c4 = st.columns(4)
    temp = c1.number_input("Temperature (°C)", min_value=0.0, max_value=40.0, value=15.0, step=1.0, key="sim_temp")
    wr_mode = c2.selectbox("Water to rock ratio from", ["Drainage (mm per year)", "Direct entry"], key="sim_wr_mode")
    duration = c4.number_input("Duration (days)", min_value=1.0, max_value=3650.0, value=365.0, step=30.0, key="sim_days")
    if wr_mode.startswith("Drainage"):
        drain = c3.number_input("Water passing the rock (mm per year)", min_value=10.0, max_value=10000.0, value=1500.0, step=100.0, key="sim_drain")
        wr = simulate.water_rock_ratio_from_drainage(drain * duration / 365.25, rate)
        st.caption("Water to rock ratio used: %.0f kg water per kg rock (drainage over the run divided by the application rate)." % wr)
    else:
        wr = c3.number_input("Water to rock ratio (kg/kg)", min_value=1.0, max_value=100000.0, value=750.0, step=50.0, key="sim_wr")

    if not phases or not any(p.reactive for p in phases):
        note("This feedstock has no mineral with rate constants, so there is nothing to simulate.", strong=True)
    else:
        potential = both_pathways(oxides, subtract_inorganic_carbon=True)["bicarbonate"].t_co2_per_t_rock if oxides else None
        if st.button("Run simulation", type="primary", key="sim_run"):
            try:
                inputs = simulate.SimulationInputs(
                    phases=phases, application_rate_t_ha=rate, particle_diameter_um=size, soil_ph=ph0, pco2_uatm=pco2, temp_c=temp,
                    water_rock_ratio=wr, duration_days=duration, theoretical_potential_t_per_t=potential)
                with st.spinner("Running PHREEQC"):
                    st.session_state["simulation"] = simulate.run_simulation(inputs)
                    st.session_state["simulation_for"] = fs_name
            except Exception as exc:
                st.session_state.pop("simulation", None)
                st.error("The simulation failed: %s" % exc)
        res = st.session_state.get("simulation")
        if res is not None and st.session_state.get("simulation_for") != fs_name:
            st.caption("The result below is for %s. Run again for the feedstock now in use." % st.session_state.get("simulation_for"))
        if res is not None:
            s, ts = res.summary, res.timeseries
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("CO2 taken up (kg per t rock)", "%.3g" % s["CO2_uptake_kg_per_t_rock"])
            c2.metric("CO2 taken up (t per ha)", "%.3g" % s["CO2_uptake_t_per_ha"])
            c3.metric("Final pH", "%.2f" % s["final_pH"])
            c4.metric("Final alkalinity (meq per kg water)", "%.3g" % s["final_alkalinity_meq_kgw"])
            bounded_caption()
            if s.get("pct_of_theoretical_potential") is not None:
                st.caption("That is %.2g%% of the theoretical bicarbonate potential of this rock, before any losses." % s["pct_of_theoretical_potential"])
            si = s.get("max_SI_calcite")
            if si is not None and pd.notna(si) and si > 0:
                note("Calcite became supersaturated (saturation index up to %.2f). The model does not let it form. In a soil some calcium "
                     "would precipitate as carbonate, which holds half the CO2 per calcium. The figure above is too high for that reason too." % si, strong=True)

            fig, axes = plt.subplots(2, 3, figsize=(11, 5.6))
            x = ts["time_months"]
            panels = [
                (axes[0, 0], [("Ca_mmol_kgw", "Ca", ACCENT, "-"), ("Mg_mmol_kgw", "Mg", BLACK, "--")], "Ca and Mg (mmol per kg water)"),
                (axes[0, 1], [("alkalinity_meq_kgw", "alkalinity", ACCENT, "-")], "alkalinity (meq per kg water)"),
                (axes[0, 2], [("pH", "pH", BLACK, "-")], "pH"),
                (axes[1, 0], [("DIC_mmol_kgw", "DIC", BLACK, "-")], "dissolved inorganic carbon (mmol per kg water)"),
                (axes[1, 1], [("CO2_uptake_kg_per_t_rock", "CO2", ACCENT, "-")], "CO2 taken up as alkalinity (kg per t rock)"),
            ]
            for ax, series, ylabel in panels:
                for col, label, colour, ls in series:
                    ax.plot(x, ts[col], color=colour, ls=ls, lw=2, label=label)
                ax.set_xlabel("months")
                ax.set_ylabel(ylabel)
                if len(series) > 1:
                    ax.legend(frameon=False)
            ax = axes[1, 2]
            for i, col in enumerate([c for c in ts.columns if c.startswith("dissolved_pct: ")]):
                ax.plot(x, ts[col], color=[ACCENT, BLACK, GREY, LIGHT][i % 4], ls=LINE_STYLES[i % 4], lw=2, label=col.replace("dissolved_pct: ", ""))
            ax.set_xlabel("months")
            ax.set_ylabel("mineral dissolved (%)")
            ax.legend(frameon=False, fontsize=7)
            axes[1, 1].set_title("upper bound, before losses", fontsize=8, color=GREY, loc="left")
            fig.tight_layout()
            st.pyplot(fig)
            plt.close(fig)

            if len(res.milestones):
                st.markdown("**At 1, 6 and 12 months**")
                st.dataframe(res.milestones.round(4), hide_index=True)
            st.markdown("**Mineral by mineral**")
            st.dataframe(res.phase_table, hide_index=True)
            st.download_button("Download the time series (CSV)", ts.to_csv(index=False), "rockcheck_simulation.csv", "text/csv", key="dl_sim")
            assumptions_box(res.assumptions)
            assumptions_box(res.not_modelled, label="Soil processes that are not modelled")
            with st.expander("Next steps"):
                st.markdown(res.next_steps)
            with st.expander("PHREEQC input file used for this run"):
                st.code(res.phreeqc_input, language=None)
        else:
            st.caption("Set the inputs and press Run simulation.")
            assumptions_box(simulate.NOT_MODELLED, label="Soil processes that are not modelled")

# ---------------------------------------------------------------- 4b. Soil column
with tab_column:
    st.subheader("Soil column: where the cations and alkalinity go")
    st.markdown(
        "The same rock and rate laws, now in a column of soil that water drains through. Rock is mixed into the top layer; "
        "every layer holds exchange sites (cation exchange capacity) that start partly loaded with aluminium. "
        "The column is run with and without rock, like a treated and a control plot. "
        "Engine: **PHREEQC TRANSPORT** with **phreeqc.dat**.")
    c1, c2, c3, c4 = st.columns(4)
    col_rate = c1.number_input("Application rate (t/ha)", min_value=0.1, max_value=500.0, value=20.0, step=5.0, key="col_rate")
    col_size = c2.number_input("Particle diameter (µm)", min_value=0.5, max_value=5000.0, value=float(d50), step=5.0, key="col_size")
    col_ph = c3.number_input("Soil water pH", min_value=3.5, max_value=7.0, value=5.5, step=0.1, key="col_ph",
                             help="Below about 5 the soil water carries more dissolved aluminium, so more of the exchanger holds Al.")
    col_pco2 = c4.number_input("Soil air CO2 (µatm)", min_value=400.0, max_value=50000.0, value=4000.0, step=500.0, key="col_pco2")
    c1, c2, c3, c4 = st.columns(4)
    col_drain = c1.number_input("Drainage (mm per year)", min_value=50.0, max_value=5000.0, value=1500.0, step=100.0, key="col_drain")
    col_years = c2.number_input("Years", min_value=0.25, max_value=5.0, value=2.0, step=0.25, key="col_years")
    col_cec = c3.number_input("CEC (cmol(+) per kg soil)", min_value=0.0, max_value=80.0, value=15.0, step=1.0, key="col_cec",
                              help="Design value. Andosol charge varies with pH; here it is fixed.")
    col_mix = c4.number_input("Mixing depth (cm)", min_value=2.5, max_value=50.0, value=10.0, step=2.5, key="col_mix")
    with st.expander("Soil and column settings"):
        c1, c2, c3, c4 = st.columns(4)
        col_theta = c1.number_input("Water content (m3 per m3)", min_value=0.1, max_value=0.8, value=0.5, step=0.05, key="col_theta")
        col_bd = c2.number_input("Bulk density (g per cm3)", min_value=0.2, max_value=1.8, value=0.8, step=0.05, key="col_bd",
                                 help="FAO: Andosol bulk density is typically below 0.9 Mg per m3.")
        col_depth = c3.number_input("Column depth (cm)", min_value=10.0, max_value=200.0, value=50.0, step=10.0, key="col_depth")
        col_temp = c4.number_input("Temperature (°C)", min_value=0.0, max_value=40.0, value=15.0, step=1.0, key="col_temp")
    if not phases or not any(p.reactive for p in phases):
        note("This feedstock has no mineral with rate constants, so there is nothing to simulate.", strong=True)
    else:
        if st.button("Run soil column", type="primary", key="col_run"):
            try:
                cin = column.ColumnInputs(
                    phases=phases, application_rate_t_ha=col_rate, particle_diameter_um=col_size, soil_ph=col_ph, pco2_uatm=col_pco2,
                    temp_c=col_temp, drainage_mm_per_year=col_drain, years=col_years, column_depth_cm=col_depth,
                    mixing_depth_cm=min(col_mix, col_depth), water_content=col_theta, bulk_density_g_cm3=col_bd, cec_cmol_kg=col_cec)
                with st.spinner("Running PHREEQC: %d pulses of water through %d layers, treated and control" % (cin.shifts, cin.n_cells)):
                    st.session_state["column"] = column.run_column(cin)
                    st.session_state["column_for"] = fs_name
            except Exception as exc:
                st.session_state.pop("column", None)
                st.error("The column run failed: %s" % exc)
        cres = st.session_state.get("column")
        if cres is not None and st.session_state.get("column_for") != fs_name:
            st.caption("The result below is for %s. Run again for the feedstock now in use." % st.session_state.get("column_for"))
        if cres is not None:
            s, b = cres.summary, cres.budget
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Charge released by the rock (keq per ha)", "%.3g" % (b["released_eq_ha"] / 1000.0))
            c2.metric("Held on the exchanger (%)", "%.0f" % s["pct_released_held_on_exchanger"])
            c3.metric("Drained out of the base (%)", "%.0f" % s["pct_released_drained"])
            c4.metric("Extra DIC drained (t CO2 per ha)", "%.3g" % s["extra_DIC_drained_t_CO2_ha"])
            bounded_caption()
            if s["pct_released_held_on_exchanger"] > 50:
                note("Most of what the rock released is still in the soil, on the exchanger, where it replaced aluminium and other "
                     "cations. Displaced aluminium precipitates and releases acid, which consumes alkalinity. Until that store is "
                     "full, little alkalinity, and so little carbon, leaves the soil.", strong=True)
            fig = column.heatmap_figure(cres)
            st.pyplot(fig)
            plt.close(fig)
            st.caption("Each heat map is depth (down) against time (across). The dashed line is the base of the layer the rock was mixed into. "
                       "The third map is the change from the control column, so it shows only what the rock did.")
            fig = column.budget_figure({fs_name: cres})
            st.pyplot(fig)
            plt.close(fig)
            st.markdown("**Budget at the end of the run (per hectare)**")
            st.dataframe(pd.DataFrame([
                ("Base cation charge released by the rock (eq)", b["released_eq_ha"]),
                ("Held on the exchanger (eq)", b["on_exchanger_eq_ha"]),
                ("In the soil water (eq)", b["in_soil_water_eq_ha"]),
                ("Drained out of the base (eq)", b["drained_eq_ha"]),
                ("Not accounted for (eq), numerical error", b["unaccounted_eq_ha"]),
                ("Extra alkalinity drained (eq)", s["extra_alkalinity_drained_eq_ha"]),
                ("Extra dissolved inorganic carbon drained (t CO2)", s["extra_DIC_drained_t_CO2_ha"]),
                ("Extra gibbsite formed (mol)", s["extra_gibbsite_mol_ha"]),
                ("Highest calcite saturation index", s["max_SI_calcite"]),
            ], columns=["quantity", "value"]).round(3), hide_index=True)
            st.download_button("Download the treated column, every layer and pulse (CSV)", cres.treated.to_csv(index=False),
                               "rockcheck_column.csv", "text/csv", key="dl_col")
            assumptions_box(cres.assumptions)
            assumptions_box(cres.not_modelled, label="What this column leaves out")
            with st.expander("PHREEQC input file used for this run"):
                st.code(cres.phreeqc_input, language=None)
        else:
            st.caption("Set the inputs and press Run soil column. A two-year run takes about ten seconds.")
            assumptions_box(column.NOT_MODELLED, label="What this column leaves out")
    with st.expander("Research models that go further: SCEPTER and MIN3P"):
        st.markdown(
            "**SCEPTER** (Kanzaki et al. 2022) is a one-dimensional reactive transport model built for enhanced weathering in "
            "managed soils: water flow, gas diffusion, tilling and bioturbation, and particle size distributions. Its Fortran "
            "source is public under the GNU GPL v3 at github.com/ese-laboratory/SCEPTER. Its readme says there is no support "
            "outside joint collaborations.\n\n"
            "**MIN3P** (University of British Columbia) simulates flow and reactive transport in variably saturated media in up "
            "to three dimensions, with ion exchange and surface complexation. Its executable, examples and manual are sent "
            "after a request form on min3p.com; the source code is not public.\n\n"
            "See `docs/models.md` in the repository for what each adds over this column and how to start with them.")

# ---------------------------------------------------------------- 5. Compare
with tab_compare:
    st.subheader("Compare feedstocks side by side")
    picks = st.multiselect("Library feedstocks", list(names), default=list(names), format_func=lambda k: names[k], key="cmp_picks")
    include_current = st.checkbox("Include the custom feedstock from the sidebar", value=(choice == CUSTOM), key="cmp_custom", disabled=(choice != CUSTOM))
    run_sims = st.checkbox("Also run the simulator for each one (uses the settings of the Weathering simulator tab)", value=False, key="cmp_sim")
    entries = []
    for fid in picks:
        f = get_feedstock(fid)
        entries.append((f["name"], f["oxides"], f["traces"], feedstock_phases(fid)))
    if include_current and choice == CUSTOM and oxides:
        entries.append((fs_name, oxides, traces, phases))
    rows = []
    for label, ox, tr, ph in entries:
        co2 = both_pathways(ox, subtract_inorganic_carbon=True)
        scr = pte.screen(tr, framework=st.session_state.get("framework", "EU_FPR_PFC3B"))
        try:
            sc = reactivity.reactivity_score(ph, d50_um=d50, d90_um=d90).score
        except Exception:
            sc = None
        row = {
            "feedstock": label,
            "CO2 potential, bicarbonate (t/t)": round(co2["bicarbonate"].t_co2_per_t_rock, 3),
            "CO2 potential, carbonate (t/t)": round(co2["carbonate"].t_co2_per_t_rock, 3),
            "reactivity score": sc,
            "PTE screen": scr.overall,
            "failing": ", ".join(r.element for r in scr.results if r.status == "fail") or "none",
            "not reported": ", ".join(r.element for r in scr.results if r.status == "not reported") or "none",
            "basis of mineralogy": "; ".join(sorted({p.basis for p in ph})),
        }
        if run_sims and any(p.reactive for p in ph):
            try:
                r = simulate.run_simulation(simulate.SimulationInputs(
                    phases=ph, application_rate_t_ha=rate, particle_diameter_um=size, soil_ph=ph0, pco2_uatm=pco2, temp_c=temp,
                    water_rock_ratio=wr, duration_days=duration))
                row["simulated CO2 uptake (kg/t)"] = round(r.summary["CO2_uptake_kg_per_t_rock"], 2)
                row["final alkalinity (meq/kgw)"] = round(r.summary["final_alkalinity_meq_kgw"], 3)
            except Exception as exc:
                row["simulated CO2 uptake (kg/t)"] = None
                st.error("%s: %s" % (label, exc))
        rows.append(row)
    if rows:
        table = pd.DataFrame(rows)
        st.dataframe(table, hide_index=True)
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.2))
        xs = range(len(table))
        axes[0].bar([i - 0.2 for i in xs], table["CO2 potential, bicarbonate (t/t)"], 0.4, color=GREY, edgecolor=BLACK, label="bicarbonate")
        axes[0].bar([i + 0.2 for i in xs], table["CO2 potential, carbonate (t/t)"], 0.4, color="white", edgecolor=BLACK, hatch="///", label="carbonate")
        axes[0].set_ylabel("t CO2 per t rock (upper bound)")
        axes[0].legend(frameon=False, fontsize=8)
        axes[1].bar(list(xs), table["reactivity score"].fillna(0), 0.5, color=ACCENT, edgecolor=BLACK)
        axes[1].set_ylim(0, 100)
        axes[1].set_ylabel("reactivity score at d50 = %g µm" % d50)
        for ax in axes:
            ax.set_xticks(list(xs))
            ax.set_xticklabels([str(t)[:22] for t in table["feedstock"]], rotation=20, ha="right", fontsize=8)
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
        bounded_caption()
        assumptions_box([
            "CO2 potential: stoichiometric upper bound, carbonate carbon in the rock subtracted.",
            "Reactivity score: same particle size for every rock (the d50 and d90 in the sidebar), no glass.",
            "Library mineralogy is a calculated norm unless the basis column says measured.",
            "A high potential says how much a rock could ever capture. It says nothing about how fast.",
            "Simulated uptake, if shown, is a closed beaker upper bound at laboratory rates.",
        ])
    else:
        st.caption("Pick at least one feedstock.")

# ---------------------------------------------------------------- 6. Report
with tab_report:
    st.subheader("PDF report")
    st.markdown("One PDF in the order a registry reviewer reads: " + ", ".join(report.SECTION_ORDER) + ".")
    c1, c2 = st.columns(2)
    rep_sample = c1.text_input("Sample ID", ids[0] if ids else "", key="rep_sample")
    rep_site = c2.text_input("Site or stockpile", "", key="rep_site")
    rep_by = c1.text_input("Prepared by", "", key="rep_by")
    rep_notes = c2.text_input("Notes", "", key="rep_notes")
    c1, c2, c3 = st.columns(3)
    with_plan = c1.checkbox("Include the sampling plan", value=True, key="rep_plan")
    with_coc = c2.checkbox("Include the chain of custody", value=True, key="rep_coc")
    with_sim = c3.checkbox("Include the last simulation", value=True, key="rep_sim")
    sim_res = st.session_state.get("simulation") if (with_sim and st.session_state.get("simulation_for") == fs_name) else None
    if with_sim and sim_res is None:
        st.caption("No simulation for this feedstock yet. Run one in the Weathering simulator tab to include it.")
    custody_frame = st.session_state["custody"].to_frame() if with_coc else None
    if custody_frame is not None and len(custody_frame):
        keep = [c for c in ["sample_id", "stage", "timestamp", "location", "handled_by", "received_by", "reference"] if c in custody_frame.columns]
        custody_frame = custody_frame[keep]
    record = report.ReportRecord(
        name=fs_name, rock_type=rock_type, sample_id=rep_sample, site=rep_site, source=source, prepared_by=rep_by, notes=rep_notes,
        oxides=oxides, traces=traces, phases=phases, glass_wt_pct=glass, d50_um=d50, d90_um=d90,
        framework=st.session_state.get("framework", "EU_FPR_PFC3B"), cr_vi=cr_vi,
        sampling_plan=st.session_state.get("sampling_plan") if with_plan else None, custody=custody_frame, simulation=sim_res)
    try:
        pdf = report.build_report(record)
        st.download_button("Download the PDF report", pdf, "rockcheck_report_%s.pdf" % "".join(ch if ch.isalnum() else "_" for ch in fs_name)[:40],
                           "application/pdf", type="primary", key="dl_report")
        st.caption("%d kB. Built from what is on the other tabs right now." % (len(pdf) // 1024 + 1))
    except Exception as exc:
        st.error("The report could not be built: %s" % exc)
    assumptions_box(report.GENERAL_LIMITATIONS, label="Limitations printed in the report")

st.divider()
st.caption("RockCheck %s. Code: MIT. Docs: CC BY 4.0. Data sources and reuse terms: data/SOURCES.md. "
           "Screening tool. No result here is a verified carbon removal." % rockcheck.__version__)
