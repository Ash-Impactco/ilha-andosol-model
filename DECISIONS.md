# Decisions log

Each entry records a modelling or data decision, what it rests on (file and line where possible), and what was rejected. Assumptions that are guesses (no source) live in ASSUMPTIONS.md; this file holds decisions taken from evidence, conflicts between sources, and the build status.

## Build status (kept current so work can resume after an interruption)

| Phase | Status | Main files |
|---|---|---|
| 0 Setup | done; venv, git (local only until 4 December 2026; since then one remote, private at first, D24, and public by the owner's decision, D28), folders | requirements.txt, .gitignore, config.yaml |
| 1 Protocol | done: table, fact check, feedstock-module score, 10 questions | report/protocol_requirements.md |
| 2 Parameters | done: tables, private overlay, config.yaml priors, loader and sampler | models/phase2_parameters.py, data/*.csv, config.yaml |
| 3 Model 1 | done: sweep, contrast classes, prior power, sensitivity, Appendix 3 sample numbers, tests | models/model1_detectability.py |
| 4 Model 2 | done: PHREEQC column, scenarios, 300-run hypercube, emulator with cross-validation, Methods B and C | models/model2_cation_fate.py |
| 5 Model 3 | done: river mixing, ocean factor, eta samples | models/model3_downstream.py |
| 6 Model 4 | done: Monte Carlo, Sobol, tornado, value of information with noise floor; updater and templates | models/model4_net_removal.py, models/update_with_field_data.py |
| 6A Rock-char and trial statistics | done: PHREEQC cases, proton-budget ledger, power, ANOVA, MANOVA, mixed models | models/rockchar.py, models/trial_statistics.py |
| 6B Lab simulator | done: batch, columns, mesocosms, test plan, recalibration self-test with small-sample widening (D19) | models/lab_simulator.py, report/lab_test_plan.md |
| 6C Explorer | done: offline, black and white, seven tabs | models/build_explorer.py, report/interactive/explorer.html |
| 7 Report | done: one list of blocks rendered to Markdown and PDF; every number tagged to its source file; guards on the claims the text makes | models/build_report.py, models/report_render.py, report/Andosol_Isometric_Assessment.md and .pdf, report/summary.md |
| 9 Review | done, 4 December 2026 (fix log in REVIEW.md; hosting and push approved and carried out the same day, D24; the built site tracked and deployments left to the owner, D25; a gate for deployments made from the repository, D26; commits under the owner's identity from D27; the repository public by the owner's decision, D28; the gate removed and the hosted site open to anyone by the owner's decision, D29) | REVIEW.md, models/model2_cation_fate.py, models/model4_net_removal.py, models/first_measurements.py, models/build_guide.py, models/build_site.py |
| 8 Verify | done: pytest (mass balance, PHREEQC conservation, Method B factor, published numbers, Equation 4 identities, value-of-information rule, ten spot-checked report numbers, non-disclosure scan), DOI check | tests/, tools/check_dois.py, data/derived/pytest_summary.json, data/derived/doi_check.csv |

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

Numbers that are individually harmless can be combined to recover the raw analysis (for example a Ca+Mg CO2 potential plus the share of charge carried by Mg gives MgO and CaO). Rule for tracked files, figures, the explorer and the report: feedstock results are given as sums over cations (equivalents or CO2), as the Na+K share of charge (rounded to 0.01), or as rounded percentile bands. Element-resolved detail (per-cation release, leachate composition, mineral norms from the quarry analysis) stays in `data/derived/private/` or is computed with the published 513DS-1 composition as a stand-in and labelled as such.

Addendum (Phase 6): the raw-value scan in tests/test_nda.py now flags distinctive raw values (1.0 and above) anywhere, and smaller ones only when written next to their oxide name (the gas CO2 excepted, since "t CO2" appears throughout). A bare two-decimal number below 1.0 had matched a simulated statistical power; such short numbers reveal nothing unless tied to an oxide. Second addendum (Phase 6C): the explorer embeds about 80,000 unlabelled model numbers, and three collided by chance with raw values (mantissas of very small export shares, and a pore-water pH). Inside that one JSON data block the scan now uses the name and oxide-context patterns and rejects any oxide-like key; the rest of the explorer, every other file, the PDF and the git history keep the exact-value scan.

Third addendum (Phase 8): `results.json` held the Na+K share of charge with three decimals; the parameter step now rounds it to 0.01 as this rule says, and nothing else in the results changed. The three-decimal value remains in the two earlier commits of that file. It is a ratio of two sums over cations, not a value of the analysis, and no single oxide can be worked out from it together with the CO2 potentials, so those commits were left as they are.

Fourth addendum (Phase 8): the full test run of the verification phase failed on this file. The two addenda above, written to explain false alarms of the scan, had each quoted the number that caused the alarm, and a comment in `tests/test_nda.py` did the same. A number quoted in that way tells the reader that it occurs in the analysis, even without its oxide. The scan caught the one that is 1.0 or larger, which also shows that the scan had not been run between the writing of that addendum and this phase; the other two are below 1.0, which the scan passes by design, and were found by reading. What was done:

- The three sentences were reworded without numbers, in the working files and in the four local commits that held them. Those commits were rewritten in place: author, date and message are unchanged, their hashes are new, and the older three commits are untouched. The old objects were pruned, and every object left in the store was scanned for the three sentences.
- Nothing had left this machine: the repository has no remote and has never been pushed.
- The scan now also rejects any value of the analysis, however small, on a line that talks about the analysis values or about the scan. A failure prints the file, the line and the kind of match, never the matched text.
- `tools/pre-commit` runs the scan before every commit once it is installed (`cp tools/pre-commit .git/hooks/pre-commit`; done in this copy). The rule for prose is simple: never give a number as an example of something the scan found.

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

The updater (models/update_with_field_data.py) works in two stages. Observations of a single prior (baseline soil, subsoil, feedstock ratio, soil heterogeneity, a lab or mesocosm rate) update that prior exactly on a 4,001-point grid in probability space; because the priors are independent these posteriors factorise, so they cannot collapse however precise the data. Observations that need the soil model (drainage, treated-minus-control pH change, dissolution visible to soil mass balance, cation export) then reweight the sample through the Model 2 emulator, and the effective sample size is reported. The updater writes proposed prior overrides for review and never applies them itself. The model error given to a lysimeter export flux includes the emulator's cross-validated error of the cumulative export share applied to a single year's flux, which overstates it: an upper bound, chosen so that an early lysimeter result cannot over-tighten the posterior. A batch dissolution rate enters only through the wide lab-to-field factor, so by design it barely moves the field rate (lab_batch_design.csv); mesocosms are the lab route to the field rate. The self-test on synthetic data recovers the synthetic truth for every directly observed input, but leaves net removal almost unchanged, because net removal at 40 t/ha is dominated by monitoring emissions, which only the trial's own logistics records can inform.

## D18. Value of information: noise floor, targets and the merged list

The value-of-information estimator (D12) bins the Monte Carlo sample by the inputs a measurement informs and averages the P30 within bins. With 10 bins and 10,000 draws it is noisy and slightly biased: random inputs that do nothing also show a small gain. Each target is therefore given a noise floor, the largest gain the same estimator finds for twenty sets of random dummy inputs of the same dimension, and a measurement is ranked on a target only if it clears that floor (model4_voi.csv, column above_floor). Because a P30 is not an expectation the quantity can also be negative: resolving an input can lower the expected P30 where the prior P30 was favourable with respect to it. Negative values are reported as they are and never ranked.

Two changes followed from the results. First, net removal at 40 t/ha is dominated by the monitoring-emissions prior (first-order Sobol share about 0.95), and no soil measurement can move it; a first-year monitoring logistics log (trips, distances, sample shipping; indicative cost 200 EUR, A28) was added to the menu because it is the only measurement that informs that prior. Second, the targets carry signal at very different scales, so one merged list is built by a fixed rule in models/first_measurements.py and used by the report, the explorer and the summary:

1. Targets in priority order: net after the measurement penalty at year 30, net removal at year 30, physical removal at year 30, fraction of rock dissolved at year 10.
2. A gain counts on a target only if it clears the noise floor and is material, at least 1% of the largest gain resolvable on that target (its mean minus its P30). The materiality test was added after the first full run, in which a one-year lysimeter programme costing about 49,000 EUR ranked second on a gain of 0.005 t CO2e/ha that was detectable but negligible.
3. Clear rows before marginal rows (gain under twice the floor); within a target by gain per euro; each measurement once; no padding to five.

Gain per euro is a ranking index and not a return: at 40 t/ha the net balance is negative from planning P30 to P90, so no measurement changes the credits a trial would earn. The estimator also assumes a measurement removes all uncertainty of its inputs, which flatters the laboratory rate tests (see the lab simulator, A36).

## D19. Corrections made when the report was read back

Reading the built report against its sources turned up five points, fixed in code and not in the text alone:

1. Lab self-test. The coverage figures of the batch recalibration were for a nominal 95% interval (+/-1.96 standard errors) and were 80 to 88% for the pH order: the reactor bootstrap from nine reactors has only 6 replicate degrees of freedom, so its standard error is unbiased (it matches the spread of the fitted order across data sets) but uncertain. `observations_from_batch` now widens the standard error by t(0.975, 6)/1.96 = 1.25 before it reaches the updater; coverage becomes 84 to 100% for the order and 96% for the rate (25 data sets per truth, sampling error about 4 points). The bootstrap now resamples within the target pH and not the measured pH, so that replicates whose measured pH differs slightly still count as replicates. Rejected: leaving the standard error as it was and only reporting the shortfall.
2. Smallest detectable fraction. The headline now reads the same table as Table 4 (values to the nearest 0.05, the step of the simulated grid) and not the interpolated value, which differed in the second decimal.
3. Power at "that number" of samples. The sweep has 30 samples, not the 35 that Appendix 3 implies; the text now says so. The prior-power share does use 35.
4. Stored against physical removal. The gap between the two is the biomass and carbonate terms of Equation 4 subtracted from the unsorbed share (new assumption A38); the report now says so and gives the net with the physical removal in its place.
5. Ledger against PHREEQC. "Fast bound" was too strong. At 60 to 100 t/ha the ledger overstates dissolution and so brings export forward; at 1 to 10 t/ha PHREEQC dissolves more rock than the ledger and leaks a little alkalinity before the exchange sites are full, where the piston rule leaks none. The ledger is described as a quick screen for the onset of export at high rates.

Two smaller points from the verification step:

6. DOI check. Two of 33 DOIs did not match at first, and neither was a wrong DOI. The PHREEQC manual was cited by its main title only; the reference now carries the full registered title. One Portuguese journal article is registered with DataCite, whose publication year is the year the journal put the article online (2018), not the year of the printed volume (2009); the checker now reads the volume year from the series information of the same record and says so in a `note` column. A DOI is counted as matching only if the registered title and the year both agree with our citation.
7. Explorer. The first-measurements table of the explorer was built from numbers already rounded to three significant figures and then rounded again for display, so three cells differed from the report in the last digit. The explorer now carries six significant figures for these rows and rounds once.

## D20. Two accounting depths, and what was rerun (review of 4 December 2026)

The first report counted removal where alkalinity leaves the 60 cm model column. The protocol counts it where base cations leave the near-field zone (NFZ), which it recommends to be the deeper of 20 cm or tillage depth plus 5 to 10 cm, and asks only for a reported estimate of the delay below that depth, which is not used for certificates (Section 8.3, guidance G-3HE8-0, and Section 10.4.5.4; REVIEW.md C1). On untilled pasture the NFZ is 20 cm. Decisions:

1. Two readings, both labelled, neither called creditable. "Protocol arithmetic at a 20 cm near-field zone" takes the charge that has crossed 20 cm, found by balance of the subsoil (gain on subsoil exchange sites plus subsoil pore water plus export past 60 cm) and checked against the summed flux across the 20 cm plane (`nfz_flux_vs_balance_max_abs_diff` in results.json). "Alkalinity past 60 cm" is the first report's reading. The report leads with the first because it is what the protocol text says, and keeps the second because cations held between 20 and 60 cm have not yet carried bicarbonate out of the soil. Rejected: replacing one by the other.
2. Acid correction under the 20 cm reading. Headline variant: Method B with in-situ pH, applied to the flux that leaves the zone (`B_insitu_net`), because a total-digestion mass balance measures the loss from the sampled layer and the protocol names Method B. Upper variant: no deduction (`A_net`). Stricter variant, not a protocol method: only the bicarbonate that the column itself carries across 20 cm (`column_hco3`). Method B is not the strictest non-zero reading: its factor rises with the pH of the treated topsoil, while a large part of the extra cation flux in the column is balanced by less acidity (H and Al) leaving and not by bicarbonate. Three literal readings leave nothing at the planning median (`A_absolute`, `B_insitu_gross`, `C`) and are reported as such.
3. Emulator. The shares past 20 cm are heavy-tailed, so they are interpolated in log space. A check of the emulator against direct column runs on Monte Carlo draws showed that it damped the upper tail at 100 t/ha: the hypercube samples the rate log-uniformly from 1 to 100 t/ha, so few runs sit near 100 t/ha and none at it. 360 extra training runs at the three design rates were added (200 at 100 t/ha, 120 at 40 t/ha, 40 at 1 t/ha; fertiliser at 50, 50, 0 and 150 kg N/ha in rotation), cross-validation is reported per design rate, and Model 4 now reruns the column directly on a sample of its own draws (`direct_check` in results.json). Where the emulator still differs from the direct runs the report gives both. Rejected: reporting the 100 t/ha percentiles from the first emulator with a caveat.
4. Monotone amounts. The cumulative amount past 20 cm is made non-decreasing in time (running maximum of the emulated value); the amount past 60 cm is left as modelled (REVIEW.md m5).
5. Measurement penalty. Under the 20 cm reading the penalty of the soil mass balance is computed for a 0 to 20 cm sample layer, and the penalised balance is floored at zero before emissions are taken off (`cert_nfz`), which is how certificates work (D12).
6. Ranking targets. First measurements are ranked on `cert_nfz` at year 30, then on net removal under the 20 cm reading, then on alkalinity past 60 cm, then on the fraction dissolved at year 10 (REVIEW.md M3). The first report's targets are kept as a comparison file (`model4_first_measurements_first_report_targets.csv`).
7. Updater. Lysimeters at or above 30 cm are read as the flux across 20 cm; deeper ones as export past 60 cm.
8. Not redone at 20 cm. Model 1's main tables and the trial statistics stay at 0 to 10 cm sampling (shallower sampling gives the stronger signal; the report says what 20 cm sampling costs). The proton-budget ledger of the second perspective stays a 0 to 60 cm screen.

## D21. Outward-facing steps (request of 4 December 2026)

The first brief said never to push and to keep everything local. The user has since asked for (a) a private site on Vercel with Vercel Authentication on, no custom domain and noindex on every page, and (b) a push to a new private GitHub repository, never to an existing or public one. The same message also carried the review brief's line "Do not push anywhere". Decisions:

1. Vercel. A preview deployment only, to a project created for this model, after deployment protection is confirmed on the project; every URL is then fetched without cookies and must return the login page. If any page is public the deployment is removed.
2. `site/` is built only from files that git does not ignore, so nothing under `data/raw` or `data/derived/private` can reach it, and the non-disclosure test scans it.
3. GitHub. The push is held until the user confirms it in chat: the two instructions conflict, and a pushed history cannot be recalled with the access this machine has. `README.md` and the no-remote test are updated only if the push is approved.


## D22. Avoided acid export is not counted at 60 cm (4 December 2026)

A consistency test written for the review failed on the direct column runs. In a minority of the hypercube runs the alkalinity past 60 cm at year 30, rock plot minus control, is larger than the base-cation charge that has crossed 20 cm (share of runs and largest difference: results keys `model2.lhs_share_runs_alk_past60_above_base_past20_y30` and `model2.lhs_max_alk_past60_minus_base_past20_y30`). One such run was rerun and read year by year. The fertiliser acid strips the control topsoil of its own base cations; they move into the subsoil and displace acidity there, and that acidity leaves at 60 cm. The rock plot keeps its topsoil cations, so less acidity leaves. The alkalinity difference at 60 cm therefore holds avoided acid export, which the protocol notes and does not credit (Isometric EW protocol v1.3, Section 10.4.5.7).

1. The emulator no longer forces the share past 20 cm, a cation charge, to be at least the share past 60 cm, an alkalinity.
2. Model 4 caps what is counted at 60 cm at the cation charge that crossed 20 cm. The uncapped alkalinity is still reported as the physical flux (`physical`).
3. The direct check of the 60 cm reading applies the same cap to the PHREEQC side.
4. The test now checks the order like for like (bicarbonate past 60 cm against bicarbonate past 20 cm) and bounds the size of the effect.

Both changes can only lower what is counted, so they are conservative. The first version of the report counted the whole alkalinity difference at 60 cm.

## D23. Private hosting and the private repository: prepared, not carried out (4 December 2026)

The owner asked for a private technical site on Vercel (project `ilha-andosol-model`, Vercel Authentication on, noindex, no custom domain, a preview deployment) and for a push to a new private GitHub repository of the same name. Two things stood in the way, and in both cases the conservative reading was taken.

1. Vercel. The project was created and Vercel Authentication was set to cover all deployments; the setting was read back from the API. The CLI then refused to make a preview the project's first deployment: the first deployment is assigned to production, and the CLI marks a production deployment as needing the owner's approval. A production deployment is not what was asked for, and a stored protection setting is not proof that a production address shows the login wall on this plan; only a request without cookies shows that. So nothing was deployed. The prepared route is `tools/deploy_site.sh --first`: an empty placeholder page as the production deployment, a check of every address without cookies, then `site/` as a preview.
2. GitHub. The same message asked for the push and said not to push anywhere. Nothing was pushed and no remote was added. The pre-push checks were made (`data/raw` ignored; non-disclosure scan on tracked files, history, PDF and `site/`).

Both steps need one word from the owner. The link step of the CLI wrote a token file into `site/`; it was deleted, the site builder now deletes any such file, and the upload ignores them.

Superseded the same day by D24: the owner approved both steps.

## D24. Private repository pushed and first deployment made, after the owner's approval (4 December 2026)

The owner answered the question left open by D23 with a yes to both steps. They were carried out in this order, each checked before the next.

1. Before anything left this machine. The tracked files and the whole git history were searched once more. Nothing under `data/raw`, `site/` or the private overlay is tracked, and no token or environment file. No local folder path, account name, e-mail address or hosting identifier appears in a tracked file, in the raw bytes of a tracked binary file or in any commit, and every commit carries the same neutral author. The non-disclosure scan passed with no test skipped.
2. GitHub. The test that forbade any remote now allows one: `origin` at the private repository `ilha-andosol-model`. The repository was created as private without a push. GitHub reported it as private and empty, and a request without a login got HTTP 404. `tools/pre-push` was installed and `main` was pushed through it; the remote branch and the local branch then pointed at the same commit.
3. Vercel, the first deployment. The protection setting was read back once more (login protection on all deployments). `tools/deploy_site.sh --first` deployed one empty placeholder page as the production deployment. The hosting tool listed three addresses for it: the project address, the team alias and the deployment's own address. Each answered a request without cookies with a redirect to Vercel's login page, also for a path that does not exist, and following the redirect ended on that login page with none of the placeholder's text. So on this plan the setting does cover the production address, which D23 had left unproven.
4. Vercel, the site. A first upload from inside `site/` was blocked by Vercel before it was built: inside a git repository the hosting tool attaches the last commit's author, and on this plan a deployment whose commit author is not the account's owner is refused (TEAM_ACCESS_REQUIRED). The commits carry a neutral author on purpose (the owner's e-mail address stays out of the history), so the script now uploads a copy of `site/` placed outside the repository, as it already did for the placeholder. The second upload was built as a preview. Its address answered every request without cookies (landing page, guide, explorer, report, a data file, `robots.txt`) with the redirect to Vercel's login page. The blocked deployment serves nothing and was left in place; removing it is the owner's call.

What the checks do not show: the pages as a signed-in member sees them. That needs the owner's own login. The only other route is a share link, which is a way through the login wall, and none was made. The hosting tool reports the preview as ready, and its file list holds every file of `site/`.

What changed in the tooling, and why.

- A skipped scan is not a pass. On a copy without the private inputs the non-disclosure tests are skipped and pytest still reports success, so the push guard and the deploy script refuse when any test is skipped.
- An unclear answer is neither a breach nor a pass. The deploy script used to remove a deployment whenever an address gave anything other than the login wall. An answer that is neither the wall nor content (not found, a timeout, a server error) proves nothing, so the script now stops there without removing anything and without reporting success. Only content served without a login removes a deployment.
- `--first` uploads the placeholder and nothing else; the site has its own run.
- The addresses to check come from the hosting tool's listing of the deployment and from the project's domain list. If either cannot be read the script stops, so an unreadable listing cannot pass as "every address checked".

Rules from here on. Push only to that repository and only through the guard. Deploy the site only with the script and only as a preview. No custom domain, no promotion to production, no share link and no option that creates another way through the login wall. The owner's yes of 4 December covered the first push and the first deployment; for later reruns the owner's instruction is to redeploy to the same project.

One thing to avoid: importing the GitHub repository into Vercel. The repository is a modelling project and Vercel cannot build it as a web application (it stops with `PYTHON_ENTRYPOINT_NOT_FOUND`); the site is the generated folder `site/`, which is not in git. An import made on 4 December created a second project whose builds failed in that way. It serves nothing and is not part of this set-up. Changed the same day by D25: `site/` is now in git.

## D25. The built site is tracked in git, and the owner makes the deployments (4 December 2026)

After D24 the owner wrote that they will make the deployments themselves and asked for the material to be put into git for now. Two things follow.

1. `site/` is no longer ignored. The pages as last built are committed with the code that builds them, so the private repository holds everything a deployment needs. The link to a hosting project (`site/.vercel`) stays ignored and no environment file is tracked. Most of the folder's weight is copies of files that were already tracked (the data tables, the figures, the PDF, the guide and the explorer). Git stores identical content once, so the repository grows by little more than the web pages.
2. Deployments are the owner's. From this decision on nothing is deployed, removed or changed on Vercel from here unless the owner asks for it. `tools/deploy_site.sh` stays as the checked way to upload a preview to the first project, for the owner to use or to ask for.

What this costs. A generated folder in git can fall behind its sources. After any rerun `site/` has to be committed together with the outputs it was built from: `run_all.py` rebuilds it at the end of every full run and `git status` then shows it as changed. The non-disclosure scan covered `site/` while it was ignored and covers it now, as tracked files and as history.

## D26. A gate for deployments made from the repository itself, and one commit under the owner's identity (4 December 2026)

Once `site/` is in git, an import of the repository into Vercel can serve it. Two facts make that unsafe without a gate. First, the login wall is a setting of the hosting project, not of the repository, and a project created by an import starts with Vercel's Standard Protection, which by Vercel's documentation covers every address except the production one. The first project was set to protect all deployments (D23, D24); the project made by the import of 4 December has the default. Second, a push can start a build there by itself (see the last paragraph). A top-level configuration that simply served `site/` would therefore have put the pages on an address open to anyone.

So the repository deploys through a gate.

- `vercel.json` at the top sets no framework and no install step, carries the same noindex headers as `site/vercel.json`, and runs `tools/vercel_build.sh`. Without that file Vercel takes the repository for a Python application, because of `requirements.txt`, and stops with `PYTHON_ENTRYPOINT_NOT_FOUND`.
- The script copies `site/` to the output folder only if the hosting project has the environment variable `SITE_LOGIN_WALL_CONFIRMED` set to `yes`. In every other case the output is one page that says the site is private and lists the owner's steps: Deployment Protection with Vercel Authentication on All Deployments, then the variable, then a new deployment and a look at the address from a browser that is not signed in.
- The script stops if `data/raw` or `data/derived/private` is in the build folder.

What the gate is and is not. The variable is the owner's statement that the login wall covers every address. It is not a check: nothing in a build can read the protection setting. It turns a silent default, pages open on the production address, into a deliberate step. One route goes round it: a project whose Root Directory is set to `site` serves the folder directly, so that setting is to be left empty. This decision replaces the rule of D24 that the site reaches Vercel only through `tools/deploy_site.sh`: the owner may also deploy from the repository, through the gate.

What was tested, and what was not. The hosting tool's local build (`vercel build`, which builds on this machine and deploys nothing) was run on a copy of the tracked files outside the repository, with the stored settings of an imported project (framework preset `python`) written by hand. Without the top-level `vercel.json` it stopped with `PYTHON_ENTRYPOINT_NOT_FOUND`, the error the import had given. With it, the install step was skipped and the output was the closed page and `robots.txt` only, for a preview build and for a production build. With the variable set to `yes` the output was every file of `site/` except its two configuration files. The noindex headers were in the build's routing table in each case. `tests/test_site.py` runs the script on a stand-in folder for the same cases and for a build folder that holds private inputs. Not tested: a build on Vercel itself, which only a deployment can show, and starting a deployment from the dashboard. The local build is the hosting tool's own, but it is not Vercel's build machine.

One commit under the owner's identity. Until D25 every commit carried a neutral author, set by an option on each commit command. The commit that put `site/` into git (D25) was made without that option and so carries the identity from the machine's git settings, the owner's name and e-mail address. It was pushed to the private repository before this was noticed. The address is the repository owner's own and the repository is private, but it contradicts what D24 says about the history, so it is recorded here. Taking it out again means rewriting a pushed commit (a forced push), which is the owner's decision and was not done. The neutral author is now set in this repository's own git settings, so a commit no longer depends on an option being typed.

What the push of that commit showed. Vercel built it: a push whose commit author is the account's owner is accepted, whereas the push of D24, with the neutral author, was refused as blocked. The build stopped with the same Python error, because the gate was not in the repository yet, and the project's address kept answering HTTP 404. Had a top-level configuration served `site/` directly at that point, the push would have published the pages.

## D27. Commits carry the owner's identity from here on (4 December 2026)

Asked after D26 whether commits should carry their identity from now on, so that a push builds on Vercel by itself, the owner answered yes.

- The neutral author is removed from this repository's git settings again. Commits take the identity from the machine's git settings, the owner's. Earlier commits keep the neutral author and are not rewritten, and the one commit of D26 that already carried the owner's identity stays as it is.
- The owner's name and e-mail address are therefore in the history of the private repository from that commit on, by the owner's decision. They stay out of the files: `README.md`, the report, the site and the other tracked files name no person, account or address.
- A push to `main` now starts a build on a hosting project connected to the repository, and Vercel accepts it. What such a build publishes is decided by the gate of D26. The first such push was refused for another reason (D28). Before it was tried again the settings of both hosting projects were read, since both were by then connected to the repository and a push starts a build on each: on neither was the variable or a Root Directory set, so each build can publish only the page that says the site is private.

This changes D24's statement that every commit carries the same neutral author: true up to D24, not after.

## D28. The repository is public, by the owner's decision (4 December 2026)

When the first push after D27 was attempted, `tools/pre-push` refused it: GitHub reported the repository as public. It had reported private before the push of D26 (13:57 UTC), and GitHub's record of the last change to the repository's settings was 16:40 UTC. No command run from here changed the visibility. Asked whether it should be set back to private, the owner answered that they had made it public themselves. That answer is read here as: the repository is public on purpose, go on and push to it. The reading is recorded as a reading; if the owner meant something else, this decision is the one to revisit. So:

- The rule never to push to a public repository (D23, D24) no longer holds for this repository. It was the owner's rule and the owner changed it. The remote is still the only one allowed.
- The guard no longer asks for a private repository. It asks that GitHub reports the visibility on record in `tools/repository_visibility`, now `public`. A repository found in the other state stops the push, as it did here, because then someone changed it and whether that is intended is the owner's to say. The guard asks twice, before and after the scan: the scan takes about two minutes and the answer can change meanwhile.
- Every push is now a publication. The scan therefore also looks, in every tracked file, in the PDFs and in the whole history, for the owner's account names and address, folder paths of the machine and hosting identifiers. They are read from git and from the machine at run time, so none is written in the test. The commit author is not part of that check: it is the owner's own choice (D27).
- What is public: everything in the history, which means the code, the derived data, the report, the logs and the built site in `site/`. The login wall and the gate of D26 now cover the hosted addresses only. They keep nothing confidential that the repository already shows. The pages no longer call themselves private: the note at the foot of each page now says that the hosted copy is meant to sit behind a login and that the repository is public.

What was checked before the first push to the public repository. The whole history (every text blob and the commit messages) and every tracked file, PDF text included, were searched for those identifiers: none was found. A search for other details that could point at the quarry found none either: no coordinates, no supplier document numbers, and the haul distance in `config.yaml` is an assumed range, not the real one.

What the checks say and do not say. The non-disclosure scan passed on every commit that was pushed: no name on the private list and none of the analysis figures, in the files, the PDFs or the history. That is the standard the owner set for this work at the start: no name, none of those figures, the feedstock called "São Miguel quarry basalt (anonymised)". It is not a legal reading of the agreement with the quarry. The report gives feedstock results as sums and shares (D3, D11) and names the trial's location; whether that is acceptable in public under the agreement is the owner's judgement, made by publishing.


What the first push to the public repository did (17:12 UTC, 4 December 2026; written down with D29). Before it the settings of both hosting projects were read once more and were unchanged. The push carried four commits, and GitHub then showed the same head as the local copy. It started a production build on each hosting project and both builds finished. Each build log holds the gate's line saying that only the page that says the site is private is served. Requested without cookies, the address of the project made first answered with a redirect to Vercel's login page. The address of the project made by the import served that one page, where it had answered HTTP 404 before, and `/guide.html` gave HTTP 404 there. What sits behind the login wall of the first project was not requested; it rests on the build log. On GitHub, Vercel puts one status mark per connected project on the head commit of each push: two on that head, one on each of four earlier heads, none on the commits beneath a head. On that head their links were checked to hold the names of the hosting account and of the projects, so those names can be read on the repository's pages.

## D29. The hosted site is open to anyone, by the owner's decision; the gate is removed (4 December 2026)

After the push of D28 the owner was asked: "Should the hosted site be open to anyone too (I would remove the gate, so the next push serves the site on both projects), or stay behind the Vercel login?" The owner answered: "Open to anyone". So:

- The gate of D26 is removed. `tools/vercel_build.sh` now always copies `site/` into the output folder. The environment variable by which the owner confirmed the login wall, and the page that said the site was private, are gone. The build still stops if `data/raw` or `data/derived/private` is in the build folder or if `site/index.html` is missing. `vercel.json` is unchanged.
- What this changes on the two hosting projects. Both were read before the push and neither was changed from here. The project made by the import has Vercel's Standard Protection, which leaves its production address open: a build there now puts the site on that address for anyone. The project made first still has Vercel Authentication on all deployments: it builds the same pages, but its addresses keep asking for a login. So the words of the question, "on both projects", hold for what is built and not for who can open it. Switching that protection off is a change to a protection setting of the owner's hosting. The question did not name it, so it is not done from here without the owner's word.
- The pages still ask search engines not to index them: the tag on every page, `robots.txt`, and the response header set in `vercel.json`. The owner's decision was about who can open the address, not about listing in search engines.
- The note at the foot of each page now says that the pages are public by the owner's decision. The original request asked for a private site behind Vercel Authentication (D23, D24); the owner has withdrawn that for the hosted copy, as D28 withdrew it for the repository.
- `tools/deploy_site.sh` does what it did. It belongs to the private route of D24: it checks for a login wall and removes a deployment that is served without one, so it fits only a hosting project whose wall is on. The site is published by a push, not by that script.
- One change beyond the removal: if the output folder is already there, the script replaces it when it runs on the hosting service and stops anywhere else. A hosting build starts from a fresh checkout, so a folder of that name there could only be a leftover restored from the build cache. Whether Vercel's cache can restore such a folder was not established (the documentation that was read names dependency folders); the case is handled so that it cannot fail a production build.

What was tested before the push. The script was run on a stand-in for `site/` with the old variable absent, set to `no` and set to `yes`: each time the output folder held the site without the hosting files. A build folder holding private inputs was refused. A leftover output folder was replaced on the hosting service and refused elsewhere (`tests/test_site.py`). Vercel's own build step was then run locally, without deploying, on a copy of the tracked files with the settings of a project made by an import: the install step was skipped, the static output held 102 files, the same as `site/` less its two hosting files, and the routing table held the three response headers. A second run in the same copy, with the output folder of the first still there, gave the same result.

What is not claimed. Nothing here says who has opened the address or will. The non-disclosure scan says what D28 says it does: no name on the private list and none of the analysis figures. Whether the pages are fit to be public under the agreement with the quarry is the owner's judgement, made by this decision as it was by D28.

Addendum to D29 (written on 5 December 2026). The push after D29 went out at 17:42 UTC on 4 December 2026. Both hosting builds finished, and each build log says that the site is served, 102 files. The open production address of the imported project served all 102 files of `site/` byte for byte, with the three response headers, and answered 404 for `vercel.json`, `.vercelignore` and paths outside the site folder. The address of the first project answered with a redirect to the hosting service's login. Asked the same evening "Should I switch off Vercel Authentication on the first project as well, so that its address also shows these already public pages to anyone?", the owner answered: "No, keep the login". The first project therefore keeps its login; this is not to be changed or asked again. The README said that addresses are left out because they contain the account's name. That was tested: the open production address does not contain it; the deployment and team addresses do. The README now gives the reason as it is. No address is written into a tracked file: the scan knows no hostnames.

## D30. A tab on other carbon removal options for Azorean land (5 December 2026)

The owner asked: "also research what other cdr types would work in context to azorean lands in a seperate tab with case study an nd interactive explanation". The site therefore has a new page, `other-options.html` ("Other options"), built by `models/build_site.py` from `data/derived/cdr_options.json`, which `models/cdr_options.py` computes from `data/cdr_options.yaml`.

What it is. A desk screening, kept apart from the model (A39). Nine options are screened: enhanced weathering as the reference, biochar from invasive wood and forestry residues, native forest restoration, production forestry, peatland rewetting, soil carbon in pasture, trees and hedgerows in pasture, storing the geothermal plants' own CO2 in basalt, and direct air capture with storage in basalt. Each has a kind (removal or avoided emission), a statement of how long the carbon stays put, ranges with their sources, caveats and a verdict that is this study's judgement. The interactive part is a cross-section of the island that shows where each option sits, and an area tool that multiplies areas and tonnages by the ranges, row by row, without a sum.

Evidence rule. No figure or citation was taken from memory. Each was read in fetched text on 5 December 2026 and written into `models/references.py` and the data file when read. Sources read as an abstract only, or quoted through another source, are marked so. 77 evidence entries and 38 new sources came out of it. Sources seen in passing but not written down at the time are not used.

The case study was chosen by the evidence: São Miguel has published figures for forest by species, the yearly growth of the invasive Pittosporum undulatum, the geothermal plants and a documented restoration, that of Serra da Tronqueira and the Graminhais plateau. Terceira, with the only island-wide peat map, is the comparison for peat.

What the screening shows, in ranges computed by the code: biochar from wood stores 0.39 to 0.64 t CO2 per tonne of dry wood after 100 years, gross (A40); rewetting degraded peat avoids 3.2 to 21.5 t CO2e/ha/yr with default factors, and is not a removal (A41); native forest on former pasture gains 5.7 t CO2/ha/yr at the planning figure (A42); the restoration already done replaced invasive woodland and cryptomeria, so no carbon gain is claimed for it. These are screening figures, not measured and not creditable.

What rests on thin ground, and is said so on the page. The uptake of cryptomeria is quoted through secondary sources. Two Azorean wood-supply papers and the Canary Islands carbon map were read as abstracts. Peat factors, the forest growth rate, the pasture and agroforestry rates and the mineral storage evidence are not Azorean (A41 to A44). The areas of forest and of Pittosporum differ between sources; each statement on the page names its basis.

What was not found or not read. No greenhouse gas flux measured on Azorean peat; no growth rate for Azorean native forest; no study of CO2 storage in Azorean basalt; no pasture area for São Miguel alone. National and European carbon market rules were not read, so the page says nothing about eligibility for credits. Ocean methods, bioenergy with capture and biomass burial were not screened. Costs were not assessed.

Review before building. An independent check of the design led to these choices: both readings of the biochar yield equation are carried instead of one; the forest growth rate is applied only to a scenario labelled as former pasture; the worst case for peat with the highest methane factor is computed and shown; the non-native upper bound for forest growth is labelled as such; the grouping of the agroforestry rows is stated as this study's reading; the reference row for enhanced weathering quotes the report's own findings instead of retyping figures.

`data/references_used.csv` is now written by one function, `write_used` in `models/references.py`, called by `models/phase2_parameters.py` and `models/cdr_options.py`. The report's own reference list is unchanged: it prints only the sources the report cites.
