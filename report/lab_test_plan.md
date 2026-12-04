# Lab test plan (planning model output)

PLANNING DOCUMENT. No lab test has been run and no rock has been spread. Every number below is a model prediction from `models/lab_simulator.py` (run with `run_all.py lab`) under the priors in `config.yaml`; none is a measurement. The feedstock is São Miguel quarry basalt (anonymised); its composition stays private.

## What each test can and cannot tell us

| Test | Informs | Cannot inform | Planning verdict |
|---|---|---|---|
| Batch reactors (pH-stat) | pH order of dissolution; relative reactivity of size fractions | Field dissolution rate (the lab-to-field factor spans 10 to 1,000; white2003, A36) | Cheap; run once for the order |
| Soil columns (60 cm, synthetic rain) | Where released charge goes: exchanger versus effluent; pH and base saturation response by depth | Field rate (repacked, wet, no plants) | Run to fix the endpoints the field trial must measure |
| Mesocosms (30 cm, 12 months, outdoors) | Field-relevant rate by mass balance; size of the base saturation and pH signal | Subsoil fate below 30 cm | Highest value lab test |

## Batch reactors

Design simulated: pH-stat at pH 4, 5, 6; sampling at days 1, 3, 7, 14, 28; 10 g/L; analytical CV 5%, replicate CV 10%; values below the ICP limit of quantification dropped.

| Design | Reactors | Samples | SE of pH order | Order SD before -> after | Field log10 rate SD before -> after | Indicative cost (EUR) |
|---|---|---|---|---|---|---|
| 2 pH x 2 replicates | 4 | 20 | 0.023 | 0.115 -> 0.050 | 0.289 -> 0.258 | 1,220 |
| 3 pH x 3 replicates | 9 | 45 | 0.020 | 0.115 -> 0.049 | 0.289 -> 0.258 | 2,750 |
| 4 pH x 3 replicates | 12 | 60 | 0.013 | 0.115 -> 0.047 | 0.289 -> 0.258 | 3,670 |

Reading: batch reactors pin down the pH order but leave the field rate almost as uncertain as before, because the lab-to-field factor is wider than the prior on the field rate itself. Do not use a batch rate as a field rate.

Self-test of the recalibration path (synthetic data, three known truths, 25 data sets each): mean fitted pH order 0.303, 0.402, 0.551 against true 0.30, 0.40, 0.55; the nominal 95% interval built from the plain reactor-bootstrap SE (+/-1.96 SE) covered the true order in 80%, 84%, 88% of data sets and the true lab rate in 88%, 92%, 96%. With 25 data sets a coverage figure has a sampling error of about 4 points, so the plain interval is too narrow for the order: 9 reactors leave only 6 replicate degrees of freedom. The SE handed to the updater is therefore widened by 1.25 (t multiplier over 1.96); with it the interval covered the true order in 84%, 100%, 92% and the true lab rate in 96%, 96%, 96% of data sets. The spread of the fitted order across data sets (0.021, 0.019, 0.019) is close to the mean bootstrap SE (0.018, 0.019, 0.021), so the SE itself is not biased; it is only uncertain. Report lab intervals with the t multiplier.

## Soil columns

Simulated: Model 2's 60 cm Andosol column (topsoil 0-20 cm over subsoil), rock mixed into 0-10 cm, irrigated with synthetic rain equal to 3 years of field drainage over 16 weeks, pCO2 1000 ppm, no fertiliser.

| Rate (t/ha) | Field rate quantile | Released (share of charge) | Held on exchanger | In effluent | pH change 0-10 cm | Base saturation change 0-10 cm |
|---|---|---|---|---|---|---|
| 40 | P10 | 0.0038 | 1.000 | 0.0000 | 0.015 | 0.009 |
| 40 | P50 | 0.0095 | 1.000 | 0.0000 | 0.037 | 0.022 |
| 40 | P90 | 0.0230 | 1.000 | 0.0000 | 0.090 | 0.054 |
| 100 | P10 | 0.0038 | 1.000 | 0.0000 | 0.037 | 0.022 |
| 100 | P50 | 0.0092 | 1.000 | 0.0000 | 0.090 | 0.054 |
| 100 | P90 | 0.0217 | 1.000 | 0.0000 | 0.216 | 0.128 |

Reading: nearly all released charge stays on the exchanger, so effluent chemistry alone would miss the dissolution. End-of-test destructive sampling by depth (exchangeable Ca, Mg, Na, K, Al and pH) is the measurement that matters.

## Mesocosms

Simulated: Model 2 at central field conditions for 12 months; leachate collected at 30 cm; rock in 0-10 cm. Between-mesocosm SD for homogenised soil: base saturation 0.02, pH 0.05 (A36).

| Rate (t/ha) | Field rate quantile | Released after 12 months | Held in 0-30 cm | Leached past 30 cm | pH change 0-10 cm | Base saturation change 0-10 cm |
|---|---|---|---|---|---|---|
| 40 | P10 | 0.0131 | 1.000 | 0.0000 | 0.052 | 0.031 |
| 40 | P50 | 0.0316 | 1.000 | 0.0000 | 0.127 | 0.075 |
| 40 | P90 | 0.0717 | 1.000 | 0.0000 | 0.296 | 0.169 |
| 100 | P10 | 0.0127 | 1.000 | 0.0000 | 0.127 | 0.075 |
| 100 | P50 | 0.0292 | 1.000 | 0.0000 | 0.301 | 0.172 |
| 100 | P90 | 0.0601 | 1.000 | 0.0000 | 0.728 | 0.354 |

| Rate (t/ha) | Mesocosms per treatment | Power, base saturation (homogenised / field-core SD) | Power, pH (homogenised / field-core SD) | Field log10 rate SD before -> after |
|---|---|---|---|---|
| 40 | 3 | 0.98 / 0.45 | 0.81 / 0.22 | 0.289 -> 0.151 |
| 40 | 4 | 1.00 / 0.59 | 0.93 / 0.28 | 0.289 -> 0.147 |
| 40 | 6 | 1.00 / 0.78 | 0.99 / 0.39 | 0.289 -> 0.143 |
| 40 | 8 | 1.00 / 0.88 | 1.00 / 0.48 | 0.289 -> 0.141 |
| 40 | 12 | 1.00 / 0.97 | 1.00 / 0.64 | 0.289 -> 0.138 |
| 100 | 3 | 1.00 / 0.96 | 1.00 / 0.65 | 0.289 -> 0.137 |
| 100 | 4 | 1.00 / 1.00 | 1.00 / 0.80 | 0.289 -> 0.136 |
| 100 | 6 | 1.00 / 1.00 | 1.00 / 0.94 | 0.289 -> 0.135 |
| 100 | 8 | 1.00 / 1.00 | 1.00 / 0.98 | 0.289 -> 0.135 |
| 100 | 12 | 1.00 / 1.00 | 1.00 / 1.00 | 0.289 -> 0.134 |

## Recommended sequence

1. Feedstock characterisation first (replicate oxides, XRD, particle size): it sets the denominator of every rate. Results go to `data/raw/private/feedstock_analyses.csv` only (NDA).
2. Batch reactors, 3 pH x 3 replicates: for the pH order. Indicative cost 2,750 EUR.
3. Mesocosms at 100 t/ha equivalent plus controls, at least 3 per treatment, sampled destructively at 12 months: the main lab route to the field rate.
4. Two to four soil columns (indicative 5,500 EUR per series) to confirm the exchanger-first behaviour and the depth profile.
5. Enter results in the templates under `data/field/templates/`, run `update_with_field_data.py`, review `data/field/overrides_proposed.yaml`, then rename it `overrides.yaml` and rerun `run_all.py`.

## Measurements and quality control

- Solutions: Ca, Mg, Na, K, Si by ICP-OES; alkalinity by titration; pH; blanks and a certified reference water in every run.
- Soils: exchangeable Ca, Mg, Na, K (NH4OAc pH 7) and exchangeable Al (1 M KCl); pH in water and CaCl2; total digest Ca, Mg, Ti, Zr for the mass balance.
- Mass balance closure target: released charge accounted for within 10% (solution plus exchanger plus leachate).

Costs are indicative 2026 assumptions (config.yaml costs_eur, A28), not quotes.
