"""Proton-budget ledger against PHREEQC, like with like (rock only, no amendment).

The ledger in rockchar.py gives the onset of export below 60 cm (breakthrough year). Model 2 gives its size
(export share of the released charge). The two are not the same quantity, so this check applies the
ledger's piston-fill rule to each of the 300 Model 2 hypercube runs, using that run's own exchange capacity
(cap_top + cap_sub), nitrate acidity and rock release, with the fill fraction at the low, middle and high
end of its prior. Two releases are used:

* the PHREEQC release of the run (dissolution slows as the soil pH rises: rate x 10^(-order x dpH));
* the release the ledger itself assumes for the same rate constant (first order, no pH slow-down).

Differences between the ledger and PHREEQC then split into a release term (how much rock dissolves) and a
storage term (piston fill against exchange equilibrium with variable charge). Results are grouped by rate.

PLANNING MODEL ONLY: no rock has been spread and no field data exist.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from common import OUT, load_config, update_results

FILL = (0.7, 0.85, 1.0)
BINS = [(0.0, 10.0, "1-10 t/ha"), (10.0, 60.0, "10-60 t/ha"), (60.0, 101.0, "60-100 t/ha")]


def piston(net, cap):
    """Ledger piston fill: cumulative export (eq/ha) for cumulative net alkalinity `net` (runs x years+1)."""
    inflow = np.diff(net, axis=1, prepend=0.0)
    store, out = np.zeros(net.shape[0]), np.zeros_like(net)
    for j in range(net.shape[1]):
        store = store + inflow[:, j]
        over = np.maximum(store - cap, 0.0)
        store -= over
        out[:, j] = (out[:, j - 1] if j else 0.0) + over
    return out


def per_run():
    d = pd.read_csv(OUT / "model2_lhs_runs.csv").sort_values(["run", "year"])
    runs = d.run.unique()
    years = np.sort(d.year.unique())
    rel = d.pivot(index="run", columns="year", values="release").loc[runs, years].to_numpy()
    rf = d.pivot(index="run", columns="year", values="release_frac").loc[runs, years].to_numpy()
    first = d[d.year == years[-1]].set_index("run").loc[runs]
    t = np.concatenate([[0], years]).astype(float)
    rel = np.concatenate([np.zeros((len(runs), 1)), rel], axis=1)
    pot = first.release.to_numpy() / np.maximum(first.release_frac.to_numpy(), 1e-12)          # eq/ha of the rock
    acid = first.n_kg_ha.to_numpy() * 1000.0 / 14.007 * first.n_leach_frac.to_numpy()        # eq/ha/yr
    cap = (first.cap_top + first.cap_sub).to_numpy()
    k = first.k_per_yr.to_numpy()
    rel_led = pot[:, None] * (1.0 - np.exp(-k[:, None] * t[None, :]))
    rows = dict(run=runs, rate_t_ha=first.rate_t_ha.to_numpy(), k_per_yr=k, ph_order=first.ph_order.to_numpy(),
                cap_eq_ha=cap, acid_eq_ha_yr=acid,
                release_frac_y30_phreeqc=rf[:, -1], release_frac_y30_ledger=rel_led[:, -1] / pot,
                export_share_y30_phreeqc=first.export_share.to_numpy())
    for name, r in (("phreeqc", rel), ("ledger", rel_led)):
        net = r - acid[:, None] * t[None, :]
        rows[f"fill_ratio_y30_{name}_release"] = net[:, -1] / cap
        for f in FILL:
            out = piston(net, f * cap)
            rows[f"export_share_y30_ledger_f{int(f * 100)}_{name}_release"] = out[:, -1] / np.maximum(r[:, -1], 1e-9)
    return pd.DataFrame(rows)


def summarise(p):
    out = []
    for lo, hi, lab in BINS:
        h = p[(p.rate_t_ha > lo) & (p.rate_t_ha <= hi)]
        row = dict(rates=lab, runs=len(h),
                   release_frac_y30_phreeqc_p50=h.release_frac_y30_phreeqc.median(),
                   release_frac_y30_ledger_p50=h.release_frac_y30_ledger.median(),
                   fill_ratio_y30_phreeqc_release_p50=h.fill_ratio_y30_phreeqc_release.median(),
                   fill_ratio_y30_phreeqc_release_p90=h.fill_ratio_y30_phreeqc_release.quantile(0.9),
                   fill_ratio_y30_ledger_release_p50=h.fill_ratio_y30_ledger_release.median(),
                   fill_ratio_y30_ledger_release_p90=h.fill_ratio_y30_ledger_release.quantile(0.9),
                   export_share_y30_phreeqc_p50=h.export_share_y30_phreeqc.median(),
                   export_share_y30_phreeqc_p90=h.export_share_y30_phreeqc.quantile(0.9))
        for name in ("phreeqc", "ledger"):
            for f in FILL:
                c = f"export_share_y30_ledger_f{int(f * 100)}_{name}_release"
                row[f"p_breakthrough_y30_f{int(f * 100)}_{name}_release"] = float((h[c] > 1e-6).mean())
                row[f"{c}_p50"] = h[c].median()
                row[f"{c}_p90"] = h[c].quantile(0.9)
        out.append(row)
    return pd.DataFrame(out)


def main():
    load_config()
    p = per_run()
    s = summarise(p)
    p.to_csv(OUT / "rockchar_ledger_vs_phreeqc_runs.csv", index=False)
    s.to_csv(OUT / "rockchar_ledger_vs_phreeqc.csv", index=False)
    hi = s[s.rates == "60-100 t/ha"].iloc[0]
    res = {
        "runs_60_100t": int(hi.runs),
        "release_frac_y30_60_100t_phreeqc_vs_ledger_p50": [round(float(hi.release_frac_y30_phreeqc_p50), 3),
                                                            round(float(hi.release_frac_y30_ledger_p50), 3)],
        "fill_ratio_y30_60_100t_phreeqc_release_p50_p90": [round(float(hi.fill_ratio_y30_phreeqc_release_p50), 3),
                                                            round(float(hi.fill_ratio_y30_phreeqc_release_p90), 3)],
        "fill_ratio_y30_60_100t_ledger_release_p50_p90": [round(float(hi.fill_ratio_y30_ledger_release_p50), 3),
                                                           round(float(hi.fill_ratio_y30_ledger_release_p90), 3)],
        "p_breakthrough_y30_60_100t_f85_phreeqc_vs_ledger_release": [
            round(float(hi.p_breakthrough_y30_f85_phreeqc_release), 3), round(float(hi.p_breakthrough_y30_f85_ledger_release), 3)],
        "export_share_y30_60_100t_phreeqc_p50_p90": [round(float(hi.export_share_y30_phreeqc_p50), 4),
                                                     round(float(hi.export_share_y30_phreeqc_p90), 4)],
        "export_share_y30_60_100t_ledger_f85_phreeqc_release_p50_p90": [
            round(float(hi.export_share_y30_ledger_f85_phreeqc_release_p50), 4),
            round(float(hi.export_share_y30_ledger_f85_phreeqc_release_p90), 4)],
        "export_share_y30_60_100t_ledger_f85_ledger_release_p50_p90": [
            round(float(hi.export_share_y30_ledger_f85_ledger_release_p50), 4),
            round(float(hi.export_share_y30_ledger_f85_ledger_release_p90), 4)],
    }
    update_results("ledger_check", res, replace=True)
    print("Ledger check:", res)
    return s


if __name__ == "__main__":
    main()
