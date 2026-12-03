"""Shared paths, plotting style, result store and NDA-safe feedstock loader.

Planning model only: no field data exist; nothing here is measured removal.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
OUT = DATA / "derived"
FIG = ROOT / "figures"
REPORT = ROOT / "report"
PRIVATE = OUT / "private"  # gitignored: anything that could reveal NDA feedstock values
for _d in (OUT, PRIVATE, FIG, REPORT):
    _d.mkdir(exist_ok=True)

RESULTS = OUT / "results.json"

# Molar masses (g/mol)
M = {
    "CaO": 56.077, "MgO": 40.304, "Na2O": 61.979, "K2O": 94.196,
    "SO3": 80.06, "SO4": 96.06, "P2O5": 141.94, "CO2": 44.009,
    "TiO2": 79.866, "SiO2": 60.08, "Al2O3": 101.96, "Fe2O3": 159.69,
}
# Equivalents of base cation charge per mole of oxide
EQ = {"CaO": 2, "MgO": 2, "Na2O": 2, "K2O": 2}

FEEDSTOCK_LABEL = "São Miguel quarry basalt (anonymised)"

# --- plotting: plain black and white -------------------------------------
LINESTYLES = ["-", "--", ":", "-."]
MARKERS = ["o", "s", "^", "D", "v", "x"]
GREYS = ["0.0", "0.35", "0.6", "0.8"]


def style():
    plt.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.facecolor": "white", "axes.edgecolor": "black",
        "axes.prop_cycle": matplotlib.cycler(color=["black"]),
        "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
        "legend.fontsize": 8, "legend.frameon": False,
        "axes.grid": True, "grid.color": "0.85", "grid.linewidth": 0.5,
        "lines.linewidth": 1.3, "lines.markersize": 4, "image.cmap": "Greys",
    })


def savefig(fig, name):
    path = FIG / name
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path


# --- result store --------------------------------------------------------
def load_results() -> dict:
    if RESULTS.exists():
        return json.loads(RESULTS.read_text())
    return {}


def update_results(section: str, values: dict, replace: bool = False):
    res = load_results()
    if replace:
        res[section] = {}
    res.setdefault(section, {}).update(values)
    RESULTS.write_text(json.dumps(res, indent=2, sort_keys=True, default=float))


# --- feedstock (NDA) -----------------------------------------------------
def load_quarry_oxides() -> dict:
    """Read the anonymised quarry oxide analysis from data/raw (not in git).

    Returns wt% values. Missing oxides (P2O5, SO3) are returned as None so the
    caller can decide on a conservative default. Values must never be written
    to tracked files: publish derived quantities only (ASSUMPTIONS A2).
    """
    path = RAW / "local" / "quarry_oxides.txt"
    if not path.exists():
        raise FileNotFoundError(
            "data/raw/local/quarry_oxides.txt missing: copy the NDA feedstock file "
            "into data/raw/local/ (see README)")
    txt = path.read_text()
    first_table = txt.split("| **Oxide Name**")[1]
    vals = {}
    for formula, value in re.findall(r"\|\s*[^|]+\|\s*([A-Za-z0-9]+)\s*\|\s*([<\d.]+)\s*\|", first_table):
        if formula in vals:
            break
        try:
            vals[formula] = float(value.replace("<", ""))
        except ValueError:
            continue
    out = {k: vals.get(k) for k in ["SiO2", "Al2O3", "Fe2O3", "CaO", "MgO", "TiO2", "Na2O", "K2O", "CO2"]}
    out["P2O5"] = vals.get("P2O5")
    out["SO3"] = vals.get("SO3")
    return out


def oxide_eq_per_kg(oxides: dict, keys=("CaO", "MgO", "Na2O", "K2O")) -> float:
    """Base cation charge (eq/kg) from oxide wt%."""
    return sum((oxides.get(k) or 0.0) * 10.0 / M[k] * EQ[k] for k in keys)


def steinour_isometric(oxides: dict, eta: float, include_na_k=True, c_feedstock_kg_t=0.0) -> float:
    """Adjusted Steinour potential (kg CO2 per t), Isometric Feedstock Module v1.2 Eq 1.

    E = (1000/100) * (CaO/M + MgO/M + Na2O/M + K2O/M - SO4/M - P2O5/M) * M_CO2 * eta - C
    """
    s = (oxides.get("CaO") or 0) / M["CaO"] + (oxides.get("MgO") or 0) / M["MgO"]
    if include_na_k:
        s += (oxides.get("Na2O") or 0) / M["Na2O"] + (oxides.get("K2O") or 0) / M["K2O"]
    so4 = (oxides.get("SO3") or 0) * M["SO4"] / M["SO3"]  # SO3 wt% expressed as SO4
    s -= so4 / M["SO4"] + (oxides.get("P2O5") or 0) / M["P2O5"]
    return 10.0 * s * M["CO2"] * eta - c_feedstock_kg_t


# --- configuration and priors ------------------------------------------------
CONFIG = ROOT / "config.yaml"
FIELD_OVERRIDES = DATA / "field" / "overrides.yaml"
PRIVATE_FEEDSTOCK = RAW / "private" / "feedstock_private.json"


def _table_row(table: str, parameter: str) -> dict:
    import csv
    path = DATA / ("andosol_parameters.csv" if table == "andosol" else "feedstock_parameters.csv")
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            if row["parameter"] == parameter:
                return row
    raise KeyError(f"{parameter!r} not found in {path.name}")


def load_config(with_overrides: bool = True) -> dict:
    """config.yaml with from_table priors filled in, plus field-data overrides if present."""
    import yaml
    cfg = yaml.safe_load(CONFIG.read_text())
    for name, spec in cfg["priors"].items():
        if "from_table" in spec:
            table, parameter = spec["from_table"].split("|", 1)
            row = _table_row(table, parameter)
            lo, mo, hi = float(row["low"]), float(row["value"]), float(row["high"])
            spec.setdefault("low", lo)
            spec.setdefault("high", hi)
            if spec["dist"] == "triangular":
                spec.setdefault("mode", min(max(mo, lo), hi))
    if with_overrides and FIELD_OVERRIDES.exists():
        over = yaml.safe_load(FIELD_OVERRIDES.read_text()) or {}
        for name, spec in (over.get("priors") or {}).items():
            cfg["priors"][name] = spec
        cfg["_field_overrides"] = sorted((over.get("priors") or {}).keys())
    return cfg


def load_private_feedstock() -> dict:
    """NDA feedstock values (gitignored). Never write these to tracked files."""
    if not PRIVATE_FEEDSTOCK.exists():
        raise FileNotFoundError("data/raw/private/feedstock_private.json missing: run models/phase2_parameters.py")
    return json.loads(PRIVATE_FEEDSTOCK.read_text())


def prior_ppf(spec: dict, u):
    """Inverse CDF of a prior: maps uniform u in (0,1) to the prior. One function serves plain
    Monte Carlo and Sobol (SALib samples unit-uniform inputs that are passed through here)."""
    import numpy as np
    from scipy import stats
    u = np.asarray(u, dtype=float)
    d = spec["dist"]
    if d == "fixed":
        return np.full_like(u, float(spec["value"]))
    if d == "uniform":
        return spec["low"] + u * (spec["high"] - spec["low"])
    if d == "loguniform":
        a, b = np.log(spec["low"]), np.log(spec["high"])
        return np.exp(a + u * (b - a))
    if d == "triangular":
        lo, mo, hi = spec["low"], spec["mode"], spec["high"]
        if hi <= lo:
            return np.full_like(u, lo)
        return stats.triang(c=(mo - lo) / (hi - lo), loc=lo, scale=hi - lo).ppf(u)
    if d == "normal":
        m, s = spec["mean"], spec["sd"]
        a = (spec.get("low", -np.inf) - m) / s
        b = (spec.get("high", np.inf) - m) / s
        return stats.truncnorm(a, b, loc=m, scale=s).ppf(u)
    if d == "lognormal":
        mu, sg = np.log(spec["median"]), np.log(spec["gsd"])
        a = (np.log(spec["low"]) - mu) / sg if "low" in spec else -np.inf
        b = (np.log(spec["high"]) - mu) / sg if "high" in spec else np.inf
        return np.exp(stats.truncnorm(a, b, loc=mu, scale=sg).ppf(u))
    raise ValueError(f"unknown distribution {d!r}")


def sample_priors(cfg: dict, names, n: int, rng) -> dict:
    """Independent Monte Carlo draws for the named priors."""
    return {k: prior_ppf(cfg["priors"][k], rng.random(n)) for k in names}


def salib_problem(names) -> dict:
    """SALib problem on unit-uniform inputs; transform each column with prior_ppf."""
    return {"num_vars": len(names), "names": list(names), "bounds": [[1e-9, 1 - 1e-9]] * len(names)}
