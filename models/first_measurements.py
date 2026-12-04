"""Merge Model 4's value-of-information tables into one ranked list of first measurements (D18).

The rule lives here so that the report, the explorer and the summary all use the same list:

1. Targets in priority order, all at 40 t/ha: the net balance after the measurement penalty at year 30,
   floored at zero, under the 20 cm reading (closest to what certificates are issued on, D12, D20); net
   removal at year 30 under the 20 cm reading; alkalinity leaving 60 cm at year 30; and the fraction of rock
   dissolved at year 10. The first report ranked on the penalty balance without the floor and under the
   60 cm reading (REVIEW.md M3, C1); that list is still produced, as a comparison, by OLD_TARGETS.
2. A measurement qualifies on a target only if its gain clears that target's noise floor (D18) and is
   material: at least 1% of the largest gain any measurement could give on that target, which is the mean
   of the target minus its P30 (with everything known, the P30 of each draw is the draw itself). Without
   the second test a detectable but negligible gain on a high-priority target would outrank real gains
   lower down. A qualifying row is "marginal" if the gain is less than twice the floor.
3. First pass: rows that clear the floor clearly, target by target in priority order and, within a target,
   by gain per euro. Each measurement is listed once, under the first target where it qualifies. Second
   pass: marginal rows, in the same order.
4. The list is not padded. If fewer than five measurements qualify, fewer are listed.

Gain per euro is a ranking index, not a return. At 40 t/ha the net balance is negative from planning P30
to P90 under both readings, so no measurement changes the credits a trial would earn; the index ranks what
each euro of measurement teaches about the quantity in question.

PLANNING MODEL ONLY: no rock has been spread and no field data exist.
"""
from __future__ import annotations

import pandas as pd

from common import OUT, update_results

TARGETS = [   # target in model4_voi.csv, label, unit, (metric, year) in model4_summary.csv
    ("cert_nfz_y30", "Net after the measurement penalty (floored at zero), 20 cm reading, year 30", "t CO2e/ha", ("cert_nfz", 30)),
    ("net_nfz_y30", "Net removal, 20 cm reading, year 30", "t CO2e/ha", ("net_nfz", 30)),
    ("physical_y30", "Alkalinity leaving 60 cm, year 30", "t CO2e/ha", ("physical", 30)),
    ("tau_y10", "Fraction of rock dissolved, year 10", "fraction", ("tau", 10)),
]
CASE = "40t_N50_B_insitu_net"
OLD_TARGETS = [   # the first report's targets (60 cm reading, penalty balance not floored), kept as a comparison
    ("cert_y30_A_net", "Net after measurement penalty (not floored), 60 cm reading, year 30", "t CO2e/ha", ("cert", 30)),
    ("net_y30_A_net", "Net removal, 60 cm reading, year 30", "t CO2e/ha", ("net", 30)),
    ("physical_y30", "Alkalinity leaving 60 cm, year 30", "t CO2e/ha", ("physical", 30)),
    ("tau_y10", "Fraction of rock dissolved, year 10", "fraction", ("tau", 10)),
]
OLD_CASE = "40t_N50_A_net"
MARGINAL_RATIO = 2.0
MATERIAL_SHARE = 0.01


def resolvable_gain(targets=None, case=None):
    """Largest possible gain in planning P30 per target: mean minus P30 (Model 4 summary, central case)."""
    targets, case = targets or TARGETS, case or CASE
    s = pd.read_csv(OUT / "model4_summary.csv")
    out = {}
    for t, _, _, (metric, year) in targets:
        r = s[(s.case == case) & (s.metric == metric) & (s.year == year)].iloc[0]
        out[t] = float(r["mean"] - r["P30"])
    return out


def first_measurements(voi: pd.DataFrame | None = None, targets=None, case=None) -> pd.DataFrame:
    TARGETS = targets or globals()["TARGETS"]       # noqa: N806  (the rule below reads the list it is given)
    voi = pd.read_csv(OUT / "model4_voi.csv") if voi is None else voi.copy()
    voi["above_floor"] = voi["above_floor"].astype(str).str.lower().isin(["true", "1"])
    res = resolvable_gain(targets, case) if (targets or case) else resolvable_gain()
    voi = voi[voi.target.isin(res)].copy()
    voi["ratio"] = voi.voi_t_ha / voi.noise_floor_t_ha.where(voi.noise_floor_t_ha > 0)
    voi["share"] = voi.voi_t_ha / voi.target.map(res)
    voi["counts"] = voi.above_floor & (voi.share >= MATERIAL_SHARE)
    voi["marginal"] = voi.ratio < MARGINAL_RATIO
    clears = {m: [t for t, *_ in TARGETS if ((voi.measurement == m) & (voi.target == t) & voi.counts).any()]
              for m in voi.measurement.unique()}
    rows, seen = [], set()
    for want_marginal in (False, True):
        for t, label, unit, _ in TARGETS:
            h = voi[(voi.target == t) & voi.counts & (voi.marginal == want_marginal)]
            h = h.sort_values("voi_per_eur", ascending=False)
            for r in h.itertuples():
                if r.measurement in seen:
                    continue
                seen.add(r.measurement)
                rows.append(dict(measurement=r.measurement, informs=r.informs, target=t, target_label=label, unit=unit,
                                 gain=r.voi_t_ha, noise_floor=r.noise_floor_t_ha, gain_over_floor=r.ratio,
                                 resolvable_gain=res[t], share_of_resolvable=r.share,
                                 marginal=bool(r.marginal), cost_eur=r.cost_eur,
                                 share_per_keur=r.share / r.cost_eur * 1000.0,
                                 also_clears=", ".join(x for x in clears[r.measurement] if x != t)))
    d = pd.DataFrame(rows)
    if len(d):
        d.insert(0, "rank", range(1, len(d) + 1))
    return d


def main():
    d = first_measurements()
    d.to_csv(OUT / "model4_first_measurements.csv", index=False)
    old = first_measurements(targets=OLD_TARGETS, case=OLD_CASE)
    old.to_csv(OUT / "model4_first_measurements_first_report_targets.csv", index=False)
    five = lambda x: [[int(r["rank"]), r.measurement, r.target, round(float(r.gain), 5), round(float(r.noise_floor), 5),  # noqa: E731
                       bool(r.marginal), float(r.cost_eur)] for _, r in x.head(5).iterrows()]
    new5, old5 = list(d.head(5).measurement), list(old.head(5).measurement)
    res = dict(n_qualifying=int(len(d)), n_clear=int((~d.marginal).sum()) if len(d) else 0,
               first_five=five(d),
               first_five_on_first_report_targets=five(old),
               first_five_same_set_as_first_report_targets=bool(set(new5) == set(old5)),
               first_five_same_order_as_first_report_targets=bool(new5 == old5),
               dropped_from_first_five=[m for m in old5 if m not in new5], new_in_first_five=[m for m in new5 if m not in old5],
               rule="a gain counts if it clears the noise floor and is at least 1% of the resolvable gain (mean minus P30) of "
                    "the target; target priority (penalty balance floored at zero under the 20 cm reading, net removal under "
                    "the 20 cm reading, alkalinity leaving 60 cm, fraction dissolved at year 10), then gain per euro; clear rows "
                    "before marginal rows (gain under twice the floor); each measurement once; no padding")
    update_results("first_measurements", res, replace=True)
    print("First measurements:", res["first_five"])
    return d


if __name__ == "__main__":
    main()
