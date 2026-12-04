# Decisions log

Each entry records a modelling or data decision, what it rests on (file and line where possible), and what was rejected. Assumptions that are guesses (no source) live in ASSUMPTIONS.md; this file holds decisions taken from evidence, conflicts between sources, and the build status.

## Build status (kept current so work can resume after an interruption)

| Phase | Status | Main files |
|---|---|---|
| 0 Setup | done; venv, git (local only, no remote), folders | requirements.txt, .gitignore, config.yaml |
| 1 Protocol | done: table, fact check, feedstock-module score, 10 questions | report/protocol_requirements.md |
| 2 Parameters | done: tables, private overlay, config.yaml priors, loader and sampler | models/phase2_parameters.py, data/*.csv, config.yaml |
| 3 Model 1 | done: sweep, contrast classes, prior power, sensitivity, Appendix 3 sample numbers, tests | models/model1_detectability.py |
| 4 Model 2 | done: PHREEQC column, scenarios, 300-run hypercube, emulator with cross-validation, Methods B and C | models/model2_cation_fate.py |
| 5 Model 3 | done: river mixing, ocean factor, eta samples | models/model3_downstream.py |
| 6 Model 4 | done: Monte Carlo, Sobol, tornado, value of information with noise floor; updater and templates | models/model4_net_removal.py, models/update_with_field_data.py |
| 6A Rock-char and trial statistics | done: PHREEQC cases, proton-budget ledger, power, ANOVA, MANOVA, mixed models | models/rockchar.py, models/trial_statistics.py |
| 6B Lab simulator | done: batch, columns, mesocosms, test plan, recalibration self-test | models/lab_simulator.py, report/lab_test_plan.md |
| 6C Explorer | done: offline, black and white, seven tabs | models/build_explorer.py, report/interactive/explorer.html |
| 7 Report | in progress | models/build_report.py, report/Andosol_Isometric_Assessment.md and .pdf |
| 8 Verify | not started | tests/ |

## D1. Scope of the second brief

The second brief (received during Phase 2) replaces the first. It keeps everything from the first and adds config.yaml priors, a fourth model (net removal with Sobol and value of information), a field-data updater, a lab simulator, an offline explorer, pytest checks and commits after each phase. A third message asked for (a) biochar and rock-char parameters in the model and (b) ANOVA, MANOVA and other variance-based statistics. Both are built as separate modules: rock-char in models/rockchar.py (PHREEQC cases in the Model 2 column, a proton-budget ledger and a check of soil mass balance bias, also shown in the explorer) and trial statistics in models/trial_statistics.py (see A20 for how the request was read).

## D2. Reuse of existing local work

- `~/model---phreeqc/ilha_erw_model` (the user's own trial model, 19 Nov 2026). Reused, with credit in the report:
  - plot geometry (80 m x 80 m plots, 0.64 ha gross, 8 m alleys, 8 m sampling inset), 4 blocks, 15 cores per composite, 6 individually analysed cores per plot, depth intervals 0-10, 10-20, 20-30 cm;
  - mineral kinetic parameters (Palandri and Kharaka 2004 values as entered there for olivine Fo80, augite, labradorite An60; basaltic glass after Gislason and Oelkers 2003);
  - mesocosm design (15 cm columns, 30 cm soil, 4 replicates, 12 months);
  - the structure of its power analysis (OLS dose model with blocks, MANOVA with Pillai's trace, Holm-corrected contrasts, mixed model for repeated rounds);
  - its benchmark list of published trials, re-checked against the papers where retrieved.
- Not reused: its placeholder emission factors without sources (given ranges instead), and anything naming the quarry or people.

## D3. Feedstock data and the NDA

One rule: tracked files carry feedstock information only as CO2 potentials, ratios or fractions. Oxide wt%, trace element ppm, sieve data and the supplier's declared values stay in `data/raw/` (gitignored) and are read at run time. A gitignored list of forbidden strings (`data/raw/private/forbidden_strings.txt`) and the raw oxide values are used by `tests/test_nda.py` to scan every tracked file, the explorer and the PDF. Matching is on the full quarry name, not a surname (a Silva et al. 2025 co-author shares a surname).

## D4. Soil mass balance method (Model 1)

- Dissolution fraction: Suhrhoff et al. (2025) simplified three-endmember SOMBA (`2025_Suhrhoff_EST_SOMBA.txt`, page 4, eqs 3-14). Our closed form, derived from their eqs 5-9 with [j]wf = [j]s, rho_wf = rho_s and [i]wf = [i]s + (rho_f/rho_s)[i]f:
  tau = (dj_s*di_f - dj_f*di_s) / (di_s*(j_f - j_s) + dj_s*i_s), where dx_s = x_mix - x_s and dx_f = x_mix - x_f.
  It matches their numerator form in eq 13 and is invariant to densities, as they state. It is tested by forward-simulating mixtures and inverting.
- Signal-to-noise: their Table 1 soil heterogeneity (log-normal sigma of field-normalised concentrations): Ca 0.355-0.582, Mg 0.218-0.687, Na 0.072-0.630, Ti 0.120-0.288 (samples pooled from 2 to 12 cores). Paired post-weathering variance 100% or 50% of baseline sigma. tau is computed from population means, never as the mean of per-sample tau (their section 3.2).
- Protocol detection test: one-tailed, alpha 0.05. Power formulas differ inside the protocol (lines 1029 and 1632 use z(1-alpha/2) + z(1-beta); line 2369 uses z_alpha = 1.645, z_beta = 0.84). We report both and use simulation as the primary answer.

## D5. Published numbers used as known-answer tests

- Dietzen et al. (2026) Biogeosciences 23:7727, Tables 2 and 3 (`2026_Dietzen_BG.txt` lines 466-490): predicted post-application Mg 1436 ppm, treated 987, control 639. Suhrhoff eq 1-2 gives tau = (1436 - 987)/(1436 - 639) = 0.563; published tau(Mg) = 0.56 +/- 0.06. Test tolerance 0.02.
- Dietzen et al. (2026) Table 1 (line 223): CO2Max = 252 kg/t for their rock flour composition (MgO 5.07, CaO 3.85, Na2O 3.38, K2O 3.56 wt%), which our Steinour function reproduces with eta = 2 and no P or S deduction. Test tolerance 2 kg/t.
- Method B factor (Dietzen and Rosing 2023, updated in Dietzen et al. 2026, lines 385-440 and 574-576): in-situ pH 4.60-5.62 with pCO2 1,000-40,000 ppm gives a factor of 0.45-0.69 (3.2-4.9 t CO2/ha). The 2023 paper itself could not be retrieved (publisher and repository both behind bot checks, which we did not bypass). The factor is implemented as the open-system carbonate capture efficiency X/(1+X), X = K * pCO2 / [H+]^2. One constant, log10 K = -7.89, reproduces both published end points (0.45 and 0.69) to 0.01; standard 25 C constants (log10 KH*K1 = -7.82) give 0.52 and 0.73. We use the published-consistent constant as default (it is the more conservative) and the 25 C value as a sensitivity.

## D6. Water balance

- Rainfall: Silva et al. (2025) station means are 1,524-2,277 mm at 290-580 m (Table 1). Their altitude regressions give 1,365-2,564 mm/yr at 290-660 m, central 1,975 (code result, A21). The brief quotes 196 mm per 100 m; that is the gradient of Silva's oldest sub-dataset (1978/79-2009/10). The full record gives 180 mm per 100 m and the latest decade 144. We use the full record as central and the other two as the range, so the brief's figure sets the high end. Silva et al. also report declining trends, which favours the lower values.
- Actual evapotranspiration: 581 mm/yr, archipelago mean (Cruz, Coutinho, Antunes and Freire 2009, EGU General Assembly abstract EGU2009-11726, `2009_Cruz_EGU_Azores_recharge.txt` line 20). Used as the central value with 500-700 mm as range (A13).
- Drainage below the root zone: 392-1,935 mm/yr, central 1,157 (code result).

## D7. Biochar and rock-char

- Persistence: Woolf et al. (2021) EST 55:14795, Table 3 (`2021_Woolf_EST_biochar.txt` lines 536-560): 100-year F_perm at 10 C is 0.72, 0.79 and 0.88 (low, medium, high pyrolysis temperature) and at 15 C 0.63, 0.71 and 0.82. Over 1,000 years it falls to 0.08-0.37 at 10-15 C, so biochar and rock carbon have very different durability; they are reported separately, never summed into one certificate figure.
- Effect on weathering: te Pas et al. (2026, Geoderma 466:117668) found biochar only slightly enhanced dunite weathering on clayey soil and not on sandy soil in 2 months; Vorrath et al. (2025, Front. Clim. 7:1592454) found no clear acceleration from co-application; Vienne et al. (2026, Biogeosciences 23:1681) saw no detectable rock weathering with or without biochar in an alkaline urban soil. The model therefore treats a biochar effect on weathering as a sensitivity (multiplier 1.0, range 0.9-1.3), not a central gain.

## D8. Statistics requested by the user

ANOVA (one- and two-way with blocks), MANOVA (Pillai's trace on several cations together), linear mixed models (block or plot as random effect), Holm-corrected contrasts and a variance-components breakdown are run by simulation on the planned plot layout, alongside the protocol's one-tailed t-test. Sobol indices (a functional ANOVA of the Monte Carlo output) are used for the parameter ranking.

## D9. Local data against literature (precedence check, Phase 2)

The brief says local data override literature, with the literature kept as a sensitivity case. Each local file was checked:
- `quarry_oxides.txt` (NDA analysis) is the feedstock composition used everywhere. `sao_miguel_basalt_chemistry.csv` holds an "indicative quarry" column that is the same analysis rounded to one decimal, so it adds nothing; it is treated as NDA data too, and the NDA test now also looks for oxide names next to rounded raw values.
- `basalt_properties.txt` (technical sheet for an olivine basalt): volumetric weight 2.85-3.0 g/cm3 is used as feedstock particle density in Model 1 (no literature value needed).
- `sao_miguel_climate.csv` and `sao_miguel_soils_rocks.md`: temperatures (CLIMAAT) are used as before. Rainfall there is "about 1,000-1,500 mm/yr" for Ribeira Grande municipality, from a University of the Azores study, flagged in the file itself for refinement. This conflicts with the altitude-specific station data (D6). The municipal figure covers mostly lower coastal ground and is not a measurement at the site, so the station-based range stays central and 1,000-1,500 mm is run as a low-rainfall sensitivity case. This is the one place where a local value is not made central; the reason is that it is a secondary literature figure for a different (lower) area, not site data.
- `prior_model_config.json` (the user's earlier trial model): grain size (0-4 mm fines), kinetic constants and design structure are reused (D2). Its rates (0, 20, 40, 80 t/ha) and 30-month horizon are replaced by the second brief's rates (1, 40, 100 t/ha) and 1-30 year horizon, because the brief is the later instruction; 20 and 80 t/ha remain available in the explorer.
- `sem_eds.txt` (SEM-EDS spot analyses of the feedstock): element concentrations only, no mineral mode. Not used for numbers; it supports the XRF analysis qualitatively.
- `quarry_dop.txt` (supplier declaration): only the declared organic carbon is read, at run time, for the carbon deduction (A18).

## D10. Git history rewritten once (Phase 2)

The first two local commits held feedstock-derived equivalents per kilogram and a hard-coded supplier value in code. The user's rule covers git history, so before the Phase 2 commit the history was replaced by one root commit holding the cleaned files, and unreachable objects were pruned. There was never a remote. `tests/test_nda.py` now scans every blob reachable in git history and all commit messages, as well as the working tree, the explorer and the PDF.

## D11. Element-resolved outputs and the NDA

Numbers that are individually harmless can be combined to recover the raw analysis (for example a Ca+Mg CO2 potential plus the share of charge carried by Mg gives MgO and CaO). Rule for tracked files, figures, the explorer and the report: feedstock results are given as sums over cations (equivalents or CO2), as the already-public Na+K share of charge (rounded to 0.01), or as rounded percentile bands. Element-resolved detail (per-cation release, leachate composition, mineral norms from the quarry analysis) stays in `data/derived/private/` or is computed with the published 513DS-1 composition as a stand-in and labelled as such.

Addendum (Phase 6): the raw-value scan in tests/test_nda.py now flags distinctive raw values (1.0 and above) anywhere, and smaller ones only when written next to their oxide name (the gas CO2 excepted, since "t CO2" appears throughout). A bare two-decimal number below 1.0 had matched a simulated statistical power; such short numbers reveal nothing unless tied to an oxide. Second addendum (Phase 6C): the explorer embeds about 80,000 unlabelled model numbers, and three collided by chance with raw values (mantissas of very small export shares, and a pore-water pH). Inside that one JSON data block the scan now uses the name and oxide-context patterns and rejects any oxide-like key; the rest of the explorer, every other file, the PDF and the git history keep the exact-value scan.

## D12. Planning percentiles are not protocol percentiles

Protocol line 2926 issues certificates at the 30th percentile of the bootstrapped distribution of measured removal (P40 if the optional validation check passes). Percentiles of our prior Monte Carlo are planning percentiles: they spread over what we do not yet know about the site and the rock. They are labelled "planning P30" etc., with P30 below the median and P90 above. To link the two, Model 4 carries a measurement term: the standard error of the dissolution fraction from Model 1 (tracer contrast, soil heterogeneity, number of samples). The expected certificate volume is then roughly the true removal minus 0.52 standard errors (P30 of a normal distribution), and value of information is measured as the gain in expected planning P30 per euro of measurement.

## D13. Method B conventions

Following protocol lines 1955-1977: the efficiency factor is computed for each pH value and then averaged (pH values are never averaged first); pH values from the start and end of each reporting period are used. The pCO2 input is 4,000 ppm, the protocol default for unsaturated systems; 10,000 and 30,000 ppm are run only as "if soil gas is measured" cases (and 50,000 ppm is the saturated default). Whether the factor should be computed at the laboratory pH or at an in-situ pH recalculated for soil pCO2 (as Dietzen et al. 2026 did) changes the result a lot, so both are run as a switch and the question is added to the list for Isometric.

## D14. Model 2 inflow at steady state, and the export-share emulator

- The no-rock, no-nitrogen column first drifted by about -0.02 pH units per year, because the measured exchanger composition was not in equilibrium with sea-salt rain. Rain is now equilibrated with the topsoil exchanger before it enters the column (and the subsoil constant is fitted to that water), so an untreated, unfertilised column stays where it starts (test_model2). The control's acidification is then due to nitrate leaching alone.
- Export below 60 cm is tiny (median 0.7% of release at year 30 across the 300-run hypercube) and heavy-tailed. On held-out runs the 13-input interpolator reproduced its mean but over-predicted its median by about half once negative values were clipped. Export share is therefore interpolated in log space: on held-out runs at year 30 the mean is 0.0122 against 0.0136 and the median 0.0056 against 0.0069 (slightly low, the conservative side). Skill for single draws stays weak (correlation about 0.25), so the spread of the export term in Model 4 is partly emulator scatter; the term is below 2% of release, so no conclusion depends on it. Eight direct PHREEQC runs at random Monte Carlo draws are compared with the emulator every time Model 4 runs (model4_emulator_check.csv).
- Lime cases revealed that the cation conservation check left out dissolved calcite; it is now included (closure better than 0.3% in all amendment runs).

## D15. What the soil mass balance can see on these soils

A total-element soil mass balance (SOMBA) sees rock dissolution only when the released cations leave the sampled layer. Model 2 keeps almost all of them on the exchange sites of the 0-10 cm cell for years: the share of the rock visible as cation loss in 0-10 cm is about 1% at 40 t/ha and 3% at 100 t/ha by year 10 (stats_visible_dissolution.csv). The trial statistics therefore treat the protocol's base-cation decrease test as the primary test but also report exchangeable base saturation and pH, which do respond. Model 1's detectability results (which ask what dissolution fraction could be detected) still hold; what changes is how much of the true dissolution is visible to the method.

## D16. Second perspective and biochar

At the user's request (third message), biochar and rock-char parameters and "another perspective" were added. The perspective chosen is a proton budget (how much acidity the soil must lose before carbonic alkalinity can leave 60 cm) together with a carbon ledger that keeps rock alkalinity and biochar carbon apart, each with its own durability (D7). It needs no PHREEQC and is checked against direct PHREEQC runs with lime, biochar and a rock-char blend in the Model 2 column.

## D17. How field data update the model

The updater (models/update_with_field_data.py) works in two stages. Observations of a single prior (baseline soil, subsoil, feedstock ratio, soil heterogeneity, a lab or mesocosm rate) update that prior exactly on a 4,001-point grid in probability space; because the priors are independent these posteriors factorise, so they cannot collapse however precise the data. Observations that need the soil model (drainage, treated-minus-control pH change, dissolution visible to soil mass balance, cation export) then reweight the sample through the Model 2 emulator, and the effective sample size is reported. The updater writes proposed prior overrides for review and never applies them itself. A batch dissolution rate enters only through the wide lab-to-field factor, so by design it barely moves the field rate (lab_batch_design.csv); mesocosms are the lab route to the field rate. The self-test on synthetic data recovers the synthetic truth for every directly observed input, but leaves net removal almost unchanged, because net removal at 40 t/ha is dominated by monitoring emissions, which only the trial's own logistics records can inform.

## D18. Value of information: noise floor and targets

The value-of-information estimator (D12) bins the Monte Carlo sample by the inputs a measurement informs and averages the P30 within bins. With 10 bins and 10,000 draws this has a positive bias: random inputs that do nothing also show a small gain. Each target is therefore given a noise floor, the largest gain the same estimator finds for five sets of random dummy inputs of the same dimension, and a measurement is ranked only if it clears that floor (model4_voi.csv, column above_floor). Two further changes followed. First, net removal at 40 t/ha is dominated by the monitoring-emissions prior (Sobol first-order share about 0.95), and no soil measurement can move it; a first-year monitoring logistics log (trips, distances, sample shipping; indicative cost 200 EUR, A28) was added to the menu because it is the only measurement that informs that prior. Second, the first measurements are ranked on the targets that carry signal: the net balance after the measurement penalty at year 30 (dominated by the soil heterogeneity term), the fraction of rock dissolved at year 10 and the physical removal at year 30. The ranking on net removal itself is reported, with the note that most measurements on it do not clear the floor.
