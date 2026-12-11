"""Loaders for the public data files in the data/ folder."""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Optional

import pandas as pd

OXIDES = ["SiO2", "TiO2", "Al2O3", "Fe2O3T", "FeO", "MnO", "MgO", "CaO", "Na2O", "K2O", "P2O5", "SO3", "CO2"]
PTE_ELEMENTS = ["Ni", "Cr", "Co", "As", "Cd", "Pb", "Cu", "Zn", "Hg"]


def data_dir() -> str:
    """Folder that holds the CSV files. Override with the ROCKCHECK_DATA variable."""
    env = os.environ.get("ROCKCHECK_DATA")
    if env:
        return env
    here = os.path.dirname(os.path.abspath(__file__))
    beside_package = os.path.join(os.path.dirname(here), "data")
    if os.path.isdir(beside_package):
        return beside_package
    # Installed without the repository around it: look in the folder the program was started from.
    return os.path.join(os.getcwd(), "data")


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(os.path.join(data_dir(), name))


@lru_cache(maxsize=None)
def load_feedstocks() -> pd.DataFrame:
    return _read("feedstocks.csv")


@lru_cache(maxsize=None)
def load_feedstock_minerals() -> pd.DataFrame:
    return _read("feedstock_minerals.csv")


@lru_cache(maxsize=None)
def load_pte_limits() -> pd.DataFrame:
    return _read("pte_limits.csv")


@lru_cache(maxsize=None)
def load_rate_constants() -> pd.DataFrame:
    return _read("rate_constants.csv")


@lru_cache(maxsize=None)
def load_minerals() -> pd.DataFrame:
    return _read("minerals.csv")


def _clean(row: pd.Series, keys) -> dict:
    out = {}
    for k in keys:
        v = row.get(k)
        if v is not None and not pd.isna(v):
            out[k] = float(v)
    return out


def get_feedstock(feedstock_id: str) -> dict:
    """One feedstock as a plain dict: identity, oxides (wt%) and trace metals (mg/kg).

    Values that the source does not report are left out, not set to zero.
    """
    df = load_feedstocks()
    hit = df[df["id"] == feedstock_id]
    if hit.empty:
        raise KeyError("Unknown feedstock id: %s" % feedstock_id)
    row = hit.iloc[0]
    return {
        "id": row["id"],
        "name": row["name"],
        "rock_type": row["rock_type"],
        "source_key": row["source_key"],
        "notes": "" if pd.isna(row["notes"]) else str(row["notes"]),
        "oxides": _clean(row, OXIDES),
        "traces": _clean(row, PTE_ELEMENTS),
    }


def get_measured_minerals(feedstock_id: str) -> Optional[pd.DataFrame]:
    """Measured mineralogy for a feedstock, or None when the source reports none."""
    df = load_feedstock_minerals()
    hit = df[df["feedstock_id"] == feedstock_id]
    return None if hit.empty else hit.reset_index(drop=True)
