"""One-dimensional soil column: where the rock's cations and alkalinity go with depth and time.

The batch simulator (simulate.py) dissolves rock in one closed beaker. This module puts the same
rock and rate laws into a column of soil that water drains through, using PHREEQC's TRANSPORT
keyword (advection and dispersion between cells). Two processes are added that the beaker lacks:

- Water flow. Each year the drainage depth of water passes down the column. Rock sits only in the
  top layer, mixed in to the mixing depth; the soil below has none.
- Cation exchange. Every cell holds an exchanger (X-) sized from the soil's cation exchange
  capacity and bulk density. It starts in equilibrium with the soil water, which carries some
  dissolved aluminium (set by gibbsite solubility), so part of the exchanger holds Al. When rock
  cations reach a cell they displace Al and other cations; displaced Al can precipitate as
  gibbsite, which releases acid and consumes alkalinity. This is the mechanism that delays and
  reduces the alkalinity signal in acidic soils.

The column is run twice, with and without rock, and the results are compared, as a field trial
compares treated and control plots. Everything is per hectare of land surface.

It is a teaching and screening model. The list NOT_MODELLED says what it leaves out.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from .constants import M_CO2, SECONDS_PER_DAY
from .minerals import Phase
from .simulate import _RATE_BASIC, _engine, _parms, _selected, co2_water_ph, geometric_surface_area

DAYS_PER_YEAR = 365.25
BASE_OXIDES = ("CaO", "MgO", "Na2O", "K2O")
CHARGE_PER_OXIDE = 2.0

NOT_MODELLED = [
    "Variable charge. In Andosols the exchange capacity rises with pH; here it is fixed.",
    "Unsaturated flow. Water moves down in equal pulses at a steady rate; no wetting and drying, no preferential flow.",
    "Gas transport. Soil air CO2 is fixed in every cell instead of diffusing from roots and microbes to the surface.",
    "Plant uptake of cations, root acidity and organic acids.",
    "Seasonal rainfall, temperature and CO2.",
    "Secondary minerals other than gibbsite and amorphous silica: no clays, no calcite (its saturation index is reported).",
    "Iron chemistry and surface complexation on allophane and Al and Fe oxides.",
    "Glass, a particle size distribution, surface ageing and the laboratory-to-field rate gap (as in the batch model).",
    "Anything below the base of the column: groundwater, rivers and the ocean.",
]


@dataclass
class ColumnInputs:
    phases: List[Phase]
    application_rate_t_ha: float = 20.0
    particle_diameter_um: float = 50.0
    soil_ph: float = 5.5
    pco2_uatm: float = 4000.0
    temp_c: float = 15.0
    drainage_mm_per_year: float = 1500.0
    years: float = 2.0
    column_depth_cm: float = 50.0
    n_cells: int = 20
    mixing_depth_cm: float = 10.0
    water_content: float = 0.5  # volumetric, m3 water per m3 soil (design value)
    bulk_density_g_cm3: float = 0.8  # FAO: Andosols typically below 0.9 Mg/m3
    cec_cmol_kg: float = 15.0  # design value; Andosol charge varies with pH
    dispersivity_m: float = 0.005
    roughness: float = 1.0
    background_mmol_kgw: Dict[str, float] = field(
        default_factory=lambda: {"Ca": 0.10, "Mg": 0.05, "K": 0.02, "Na": 0.20}
    )
    with_rock: bool = True

    def validate(self) -> None:
        if not 3.0 <= self.soil_ph <= 9.0:
            raise ValueError("Soil water pH must be between 3 and 9")
        if not 100.0 <= self.pco2_uatm <= 200000.0:
            raise ValueError("pCO2 must be between 100 and 200,000 uatm")
        if self.drainage_mm_per_year <= 0 or self.years <= 0 or self.application_rate_t_ha <= 0:
            raise ValueError("Drainage, duration and application rate must be positive")
        if not 0.05 <= self.water_content <= 0.9:
            raise ValueError("Water content must be between 0.05 and 0.9")
        if self.bulk_density_g_cm3 <= 0 or self.cec_cmol_kg < 0:
            raise ValueError("Bulk density must be positive and CEC not negative")
        if not 4 <= self.n_cells <= 60:
            raise ValueError("Use between 4 and 60 cells")
        if not 0 < self.mixing_depth_cm <= self.column_depth_cm:
            raise ValueError("The mixing depth must be within the column")
        if self.shifts > 3000:
            raise ValueError("Too many water pulses (%d): use fewer cells, less drainage or fewer years" % self.shifts)

    # derived quantities -------------------------------------------------------------
    @property
    def cell_m(self) -> float:
        return self.column_depth_cm / 100.0 / self.n_cells

    @property
    def pore_water_mm_per_cell(self) -> float:
        return self.water_content * self.cell_m * 1000.0

    @property
    def shifts(self) -> int:
        return max(1, int(round(self.years * self.drainage_mm_per_year / self.pore_water_mm_per_cell)))

    @property
    def time_step_s(self) -> float:
        return self.years * DAYS_PER_YEAR * SECONDS_PER_DAY / self.shifts

    @property
    def rock_cells(self) -> int:
        return max(1, min(self.n_cells, int(round(self.mixing_depth_cm / 100.0 / self.cell_m))))

    @property
    def rock_g_per_kgw(self) -> float:
        """Rock in the mixed layer per kg of its water: (t/ha * 0.1 kg/m2) / (water content * depth * 1000 kg/m3)."""
        mixed_m = self.rock_cells * self.cell_m
        return self.application_rate_t_ha * 0.1 * 1000.0 / (self.water_content * mixed_m * 1000.0)

    @property
    def exchanger_mol_per_kgw(self) -> float:
        """Exchange sites per kg of pore water: CEC (mol/kg soil) * bulk density (kg/L) / water content (L/L)."""
        return self.cec_cmol_kg / 100.0 * self.bulk_density_g_cm3 / self.water_content

    @property
    def water_kg_per_ha_per_cell(self) -> float:
        return self.water_content * self.cell_m * 1000.0 * 1.0e4


@dataclass
class ColumnResult:
    treated: pd.DataFrame  # one row per cell per water pulse
    control: pd.DataFrame
    budget: Dict[str, float]
    summary: Dict[str, float]
    assumptions: List[str]
    inputs: ColumnInputs
    not_modelled: List[str] = field(default_factory=lambda: list(NOT_MODELLED))
    phreeqc_input: str = ""


def _charge_per_mol(p: Phase) -> float:
    """Equivalents of base cation charge released per mol of mineral."""
    # each of these oxides carries two units of positive charge per formula unit
    return sum(CHARGE_PER_OXIDE * p.release.get(oxide, 0.0) for oxide in BASE_OXIDES)


def _reactive(inputs: ColumnInputs) -> List[Phase]:
    return [p for p in inputs.phases if p.reactive and p.wt_pct > 0 and sum(p.release.values()) > 0]


def build_column_input(inputs: ColumnInputs, ph_co2_water: float) -> str:
    """PHREEQC input text for one column run."""
    n = inputs.n_cells
    log_p = math.log10(inputs.pco2_uatm * 1.0e-6)
    bg = inputs.background_mmol_kgw
    lines = [
        "TITLE RockCheck soil column",
        "SOLUTION 0 soil water, also the water entering the top",
        "  temp %.3f" % inputs.temp_c,
        "  pH %.3f" % inputs.soil_ph,
        "  units mmol/kgw",
        "  C(4) 1.0 CO2(g) %.5f" % log_p,
        "  Al 1.0e-3 Gibbsite 0.0",
    ]
    for el in ("Ca", "Mg", "K", "Na"):
        lines.append("  %s %.6g" % (el, bg.get(el, 0.0)))
    lines.append("  Cl 0.3 charge")
    lines += [
        "  water 1",
        "COPY solution 0 1-%d" % n,
        "EQUILIBRIUM_PHASES 1-%d" % n,
        "  CO2(g) %.5f 10" % log_p,
        "  Gibbsite 0 0",
        "  SiO2(a) 0 0",
    ]
    if inputs.exchanger_mol_per_kgw > 0:
        lines += [
            "EXCHANGE 1-%d" % n,
            "  X %.6g" % inputs.exchanger_mol_per_kgw,
            "  -equilibrate 0",
        ]
    reactive = _reactive(inputs) if inputs.with_rock else []
    if reactive:
        lines.append("RATES")
        for i in range(len(reactive)):
            lines += ["Phase%d" % (i + 1), _RATE_BASIC]
        lines.append("KINETICS 1-%d" % inputs.rock_cells)
        for i, p in enumerate(reactive):
            m0 = inputs.rock_g_per_kgw * p.wt_pct / 100.0 / p.molar_mass
            ssa = geometric_surface_area(inputs.particle_diameter_um, p.density, inputs.roughness)
            formula = " ".join("%s %.6f" % (ox, v) for ox, v in p.release.items() if v > 0)
            lines += [
                "Phase%d" % (i + 1),
                "  -formula %s" % formula,
                "  -m0 %.8e" % m0,
                "  -m %.8e" % m0,
                "  -parms " + " ".join("%.6g" % v for v in _parms(p, ssa * p.molar_mass)),
                "  -tol 1e-10",
            ]
    lines += [
        "SELECTED_OUTPUT 1",
        "  -reset false",
        "  -state true",
        "  -time true",
        "  -distance true",
        "  -step true",
        "  -ph true",
        "  -alkalinity true",
        "  -totals C(4) Ca Mg Na K Al Si",
        "  -molalities CaX2 MgX2 NaX KX AlX3 AlOHX2",
        "  -saturation_indices Calcite",
        "  -equilibrium_phases Gibbsite",
    ]
    if reactive:
        lines.append("  -kinetic_reactants " + " ".join("Phase%d" % (i + 1) for i in range(len(reactive))))
    lines += [
        "END",
        "TRANSPORT",
        "  -cells %d" % n,
        "  -lengths %d*%.6g" % (n, inputs.cell_m),
        "  -shifts %d" % inputs.shifts,
        "  -time_step %.6g" % inputs.time_step_s,
        "  -flow_direction forward",
        "  -boundary_conditions flux flux",
        "  -dispersivities %d*%.6g" % (n, inputs.dispersivity_m),
        "  -correct_disp true",
        "  -diffusion_coefficient 0.3e-9",
        "  -punch_cells 1-%d" % n,
        "  -punch_frequency 1",
        "  -print_frequency %d" % (inputs.shifts + 1),
        "END",
    ]
    return "\n".join(lines) + "\n"


def _frame(raw: pd.DataFrame, inputs: ColumnInputs, reactive: List[Phase]) -> pd.DataFrame:
    df = raw[raw["state"].astype(str).str.strip() == "transp"].copy()
    num = [c for c in df.columns if c != "state"]
    df[num] = df[num].apply(pd.to_numeric, errors="coerce")
    df = df[df["step"] > 0]
    x = inputs.exchanger_mol_per_kgw
    out = pd.DataFrame(
        {
            "pulse": df["step"].astype(int).to_numpy(),
            "time_days": df["time"].to_numpy() / SECONDS_PER_DAY,
            "depth_cm": df["dist_x"].to_numpy() * 100.0,
            "pH": df["pH"].to_numpy(),
            "alkalinity_meq_kgw": df["Alk(eq/kgw)"].to_numpy() * 1000.0 if "Alk(eq/kgw)" in df else df["Alk"].to_numpy() * 1000.0,
        }
    )
    def tot(el):
        for c in ("%s(mol/kgw)" % el, el):
            if c in df:
                return df[c].to_numpy()
        raise KeyError(el)
    def mol(sp):
        for c in ("m_%s(mol/kgw)" % sp, "m_%s" % sp):
            if c in df:
                return df[c].to_numpy()
        return np.zeros(len(df))
    out["DIC_mmol_kgw"] = tot("C(4)") * 1000.0
    for el in ("Ca", "Mg", "Na", "K", "Al", "Si"):
        out["%s_mmol_kgw" % el] = tot(el) * 1000.0
    out["base_cations_meq_kgw"] = (2 * tot("Ca") + 2 * tot("Mg") + tot("Na") + tot("K")) * 1000.0
    ex_base = 2 * mol("CaX2") + 2 * mol("MgX2") + mol("NaX") + mol("KX")
    ex_al = 3 * mol("AlX3") + 2 * mol("AlOHX2")
    out["exch_base_meq_kgw"] = ex_base * 1000.0
    out["exch_CaMg_pct_CEC"] = 100.0 * (2 * mol("CaX2") + 2 * mol("MgX2")) / x if x > 0 else 0.0
    out["exch_Al_pct_CEC"] = 100.0 * ex_al / x if x > 0 else 0.0
    out["SI_calcite"] = df["si_Calcite"].where(df["si_Calcite"] > -900).to_numpy()
    out["gibbsite_mmol_kgw"] = df["Gibbsite"].to_numpy() * 1000.0 if "Gibbsite" in df else 0.0
    charge_left = np.zeros(len(df))
    m0_total = np.zeros(len(df))
    in_rock = out["depth_cm"].to_numpy() <= inputs.rock_cells * inputs.cell_m * 100.0 + 1e-9
    for i, p in enumerate(reactive):
        m0 = inputs.rock_g_per_kgw * p.wt_pct / 100.0 / p.molar_mass
        k = df["k_Phase%d" % (i + 1)].to_numpy()
        charge_left += np.where(in_rock, k, 0.0) * _charge_per_mol(p)
        m0_total += np.where(in_rock, m0, 0.0) * _charge_per_mol(p)
    out["rock_charge_released_meq_kgw"] = (m0_total - charge_left) * 1000.0
    return out.reset_index(drop=True)


def _last_pulse(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["pulse"] == df["pulse"].max()].sort_values("depth_cm")


def _base_outflow(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["depth_cm"] == df["depth_cm"].max()].sort_values("pulse")


def run_column(inputs: ColumnInputs, include_control: bool = True) -> ColumnResult:
    """Run the treated column and, by default, a control column without rock, and compare them."""
    inputs.validate()
    reactive = _reactive(inputs)
    if inputs.with_rock and not reactive:
        raise ValueError("None of the phases has rate constants and releasable cations, so nothing can dissolve.")
    pp = _engine()
    ph_eq = co2_water_ph(inputs.pco2_uatm, inputs.temp_c, pp)
    text = build_column_input(inputs, ph_eq)
    treated = _frame(_selected(pp, text), inputs, reactive)
    ctrl_inputs = ColumnInputs(**{**inputs.__dict__, "with_rock": False})
    control = _frame(_selected(_engine(), build_column_input(ctrl_inputs, ph_eq)), ctrl_inputs, [])

    w = inputs.water_kg_per_ha_per_cell
    t_end, c_end = _last_pulse(treated), _last_pulse(control)
    t_out, c_out = _base_outflow(treated), _base_outflow(control)
    released = t_end["rock_charge_released_meq_kgw"].sum() / 1000.0 * w
    on_exchanger = (t_end["exch_base_meq_kgw"].to_numpy() - c_end["exch_base_meq_kgw"].to_numpy()).sum() / 1000.0 * w
    in_water = (t_end["base_cations_meq_kgw"].to_numpy() - c_end["base_cations_meq_kgw"].to_numpy()).sum() / 1000.0 * w
    exported = (t_out["base_cations_meq_kgw"].to_numpy() - c_out["base_cations_meq_kgw"].to_numpy()).sum() / 1000.0 * w
    alk_out = (t_out["alkalinity_meq_kgw"].to_numpy() - c_out["alkalinity_meq_kgw"].to_numpy()).sum() / 1000.0 * w
    dic_out = (t_out["DIC_mmol_kgw"].to_numpy() - c_out["DIC_mmol_kgw"].to_numpy()).sum() / 1000.0 * w
    dic_store = (t_end["DIC_mmol_kgw"].to_numpy() - c_end["DIC_mmol_kgw"].to_numpy()).sum() / 1000.0 * w
    gibbsite = (t_end["gibbsite_mmol_kgw"].to_numpy() - c_end["gibbsite_mmol_kgw"].to_numpy()).sum() / 1000.0 * w
    closure = released - (on_exchanger + in_water + exported)

    budget = {
        "released_eq_ha": released,
        "on_exchanger_eq_ha": on_exchanger,
        "in_soil_water_eq_ha": in_water,
        "drained_eq_ha": exported,
        "unaccounted_eq_ha": closure,
    }
    years = inputs.years
    summary = {
        "years": years,
        "water_pulses": inputs.shifts,
        "days_per_pulse": inputs.time_step_s / SECONDS_PER_DAY,
        "rock_g_per_kgw_in_mixed_layer": inputs.rock_g_per_kgw,
        "exchanger_mol_per_kgw": inputs.exchanger_mol_per_kgw,
        "pct_released_held_on_exchanger": 100.0 * on_exchanger / released if released > 0 else float("nan"),
        "pct_released_drained": 100.0 * exported / released if released > 0 else float("nan"),
        "extra_alkalinity_drained_eq_ha": alk_out,
        "extra_DIC_drained_mol_ha": dic_out,
        "extra_DIC_drained_t_CO2_ha": dic_out * M_CO2 / 1.0e6,
        "extra_DIC_stored_in_water_t_CO2_ha": dic_store * M_CO2 / 1.0e6,
        "released_as_t_CO2_ha_if_all_bicarbonate": released * M_CO2 / 1.0e6,
        "extra_gibbsite_mol_ha": gibbsite,
        "max_SI_calcite": float(np.nanmax(treated["SI_calcite"])) if treated["SI_calcite"].notna().any() else float("nan"),
        "top_pH_end": float(t_end["pH"].iloc[0]),
        "control_top_pH_end": float(c_end["pH"].iloc[0]),
        "budget_closure_pct": 100.0 * closure / released if released > 0 else float("nan"),
    }
    balance_note = (
        "The soil water pH %.2f is below the pH of water holding CO2 only (%.2f), so it carries a strong acid "
        "(chloride in excess of the base cations), renewed with every pulse of water entering the top." % (inputs.soil_ph, ph_eq)
        if inputs.soil_ph <= ph_eq
        else "The soil water pH %.2f is above the pH of water holding CO2 only (%.2f), so it carries a little background "
        "alkalinity (base cations in excess of chloride)." % (inputs.soil_ph, ph_eq)
    )
    assumptions = [
        "Engine: PHREEQC via phreeqpython, phreeqc.dat database, TRANSPORT keyword (advection and dispersion between cells).",
        "Column %g cm deep in %d cells of %.1f cm. Rock is mixed into the top %.1f cm (%d cells): %.1f g of rock per kg of pore water there."
        % (inputs.column_depth_cm, inputs.n_cells, inputs.cell_m * 100.0, inputs.rock_cells * inputs.cell_m * 100.0, inputs.rock_cells, inputs.rock_g_per_kgw),
        "Water: %g mm drains through each year, in %d equal pulses over %g years (one pulse every %.1f days). Volumetric water content %.2f (design value)."
        % (inputs.drainage_mm_per_year, inputs.shifts, years, inputs.time_step_s / SECONDS_PER_DAY, inputs.water_content),
        "Exchanger: CEC %g cmol(+)/kg (design value) at bulk density %.2f g/cm3 = %.3f mol of sites per kg of pore water, fixed (no pH-dependent charge)."
        % (inputs.cec_cmol_kg, inputs.bulk_density_g_cm3, inputs.exchanger_mol_per_kgw),
        "Exchange constants for Ca, Mg, Na, K and Al are those of the phreeqc.dat database (Gaines-Thomas convention).",
        balance_note,
        "Background soil water (design values, mmol/kg): " + ", ".join("%s %g" % kv for kv in inputs.background_mmol_kgw.items())
        + ", with chloride balancing the charge. Dissolved Al is set by gibbsite solubility, so the exchanger starts partly loaded with Al.",
        "Every cell stays in equilibrium with soil air at %g uatm CO2. Gibbsite and amorphous silica may precipitate; calcite may not." % inputs.pco2_uatm,
        "Rock: same rate laws and geometric surface area as the batch simulator (%g um spheres)." % inputs.particle_diameter_um,
        "All differences are treated minus control: the same column run without rock.",
        "Budget: base cation charge released by the rock, split into charge held on the exchanger, in the soil water and drained out of the base of the column.",
    ]
    return ColumnResult(
        treated=treated,
        control=control,
        budget=budget,
        summary=summary,
        assumptions=assumptions,
        inputs=inputs,
        phreeqc_input=text,
    )


def grid(df: pd.DataFrame, variable: str, minus: Optional[pd.DataFrame] = None):
    """Depth by time grid of one variable, for heat maps: returns (days, depth_cm, values[depth, time])."""
    piv = df.pivot_table(index="depth_cm", columns="time_days", values=variable)
    if minus is not None:
        piv = piv - minus.pivot_table(index="depth_cm", columns="time_days", values=variable).to_numpy()
    return piv.columns.to_numpy(), piv.index.to_numpy(), piv.to_numpy()


# ---------------------------------------------------------------------------- figures
ACCENT = "#0B7A75"
HEATMAP_PANELS = [
    ("pH", None, "soil water pH"),
    ("alkalinity_meq_kgw", None, "alkalinity (meq per kg water)"),
    ("exch_CaMg_pct_CEC", "control", "Ca + Mg on the exchanger,\nchange from control (% of CEC)"),
    ("exch_Al_pct_CEC", None, "Al on the exchanger (% of CEC)"),
]


def colour_map():
    """White to the accent colour to black: one hue, readable in greyscale."""
    from matplotlib.colors import LinearSegmentedColormap

    return LinearSegmentedColormap.from_list("rockcheck", ["#ffffff", ACCENT, "#111111"])


def heatmap_figure(result: ColumnResult, title: Optional[str] = None):
    """Four depth by time heat maps of the treated column. Returns a matplotlib figure."""
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(10, 6.4), sharex=True, sharey=True)
    mix = result.inputs.rock_cells * result.inputs.cell_m * 100.0
    for ax, (var, minus, label) in zip(axes.ravel(), HEATMAP_PANELS):
        days, depth, z = grid(result.treated, var, result.control if minus == "control" else None)
        months = days / (DAYS_PER_YEAR / 12.0)
        mesh = ax.pcolormesh(months, depth, z, shading="nearest", cmap=colour_map())
        cb = fig.colorbar(mesh, ax=ax, pad=0.02)
        cb.ax.tick_params(labelsize=8)
        ax.axhline(mix, color="#777777", ls="--", lw=1)
        ax.text(months[-1], mix, " rock layer above ", va="bottom", ha="right", fontsize=7, color="#555555",
                bbox=dict(facecolor="white", edgecolor="none", pad=0.5, alpha=0.8))
        ax.set_title(label, fontsize=9, loc="left")
    for ax in axes[:, 0]:
        ax.set_ylabel("depth (cm)")
        ax.invert_yaxis() if not ax.yaxis_inverted() else None
    for ax in axes[1, :]:
        ax.set_xlabel("months after spreading")
    if title:
        fig.suptitle(title, fontsize=10, x=0.01, ha="left")
    fig.tight_layout()
    return fig


BUDGET_PARTS = [
    ("on_exchanger_eq_ha", "held on the exchanger", ACCENT, None),
    ("in_soil_water_eq_ha", "in the soil water", "#bbbbbb", None),
    ("drained_eq_ha", "drained out of the base", "#111111", None),
]


def budget_figure(results: Dict[str, ColumnResult]):
    """Horizontal bars: where the base cation charge released by the rock ended up, one bar per run."""
    import matplotlib.pyplot as plt

    labels = list(results)
    fig, axes = plt.subplots(1, 2, figsize=(10, 0.55 * len(labels) + 1.4), gridspec_kw={"width_ratios": [1.3, 1]})
    ax = axes[0]
    for i, name in enumerate(labels):
        b = results[name].budget
        total = b["released_eq_ha"]
        left = 0.0
        for key, label, colour, hatch in BUDGET_PARTS:
            share = 100.0 * max(b[key], 0.0) / total if total > 0 else 0.0
            ax.barh(i, share, left=left, color=colour, edgecolor="white", label=label if i == 0 else None)
            left += share
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("share of the base cation charge released by the rock (%)")
    ax = axes[1]
    vals = [results[n].budget["released_eq_ha"] / 1000.0 for n in labels]
    ax.barh(range(len(labels)), vals, color="#777777")
    ax.set_xscale("log")
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels([])
    ax.invert_yaxis()
    ax.set_xlabel("charge released by the rock (keq per ha, log scale)")
    fig.tight_layout()
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, frameon=False, fontsize=8, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.0))
    return fig
