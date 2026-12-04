# Review of the Andosol planning model

Reviewed state: commit `c62ddb7` (4 December 2026). This file has two parts: the audit (Step 1, written
before any file was changed) and the fix log (Step 2, added afterwards).

## Who reviewed, and how

The review was asked for as an independent one. It was not fully independent: the same assistant session
that built the project carried it out, because no second reviewer was available. To offset that, every
check below was made against primary material (the protocol and module texts in `data/raw/protocols`, the
papers in `data/raw/literature`, the code and its output), and not against the project's own logs or tests.
Where a check rests on the project's own test, it says so.

The brief file `ilha_andosol_isometric_prompt.md` is not in the folder. The brief was reconstructed from
`README.md`, `ASSUMPTIONS.md`, `DECISIONS.md` and `report/protocol_requirements.md`: a planning model (never
a carbon claim) of Isometric "Enhanced Weathering in Agriculture" v1.3 on Azorean Andosols under grazed
pasture, answering (a) detectability and sample numbers, (b) the creditable fraction after soil losses,
(c) net removal per hectare at P30 over 1 to 30 years, (d) which field measurements to make first, and
(e) a forward model that updates as data arrive.

## Verdict in brief

The project runs from a clean state, its numbers are produced by its code, its references resolve, and the
non-disclosure scan passes. Nothing was found that is faked or hardcoded in place of a result.

One issue is critical. The model deducts cations held anywhere in the top 60 cm and the report presents
that as the protocol's rule. The protocol deducts sorption only inside its near-field zone, which it
recommends setting at 20 cm, and it does not use the delay below that depth for certificates. In the
model's own central runs, 4% (40 t/ha) to 23% (100 t/ha) of the released charge is past 20 cm by year 30,
against about 0.5% past 60 cm. So the answers to questions (b) and (c) understate what the protocol as
written would count, by roughly a factor of ten at 40 t/ha and more at 100 t/ha, and the statement that
net removal is negative in every year may not hold at the highest rate. The conservative physical picture
(almost nothing leaves 60 cm in 30 years) stands; what is wrong is calling it the protocol's answer.

Four issues are major and all are tied to the first: how biomass and carbonate are deducted, the zero
non-carbonic deduction in the headline case, the target on which the first measurements are ranked, and
the missing statement of the protocol's pH screen.

## Step 1: audit

### A. Brief against deliverables

| Phase of the brief | What exists | Status |
|---|---|---|
| Protocol requirements with section numbers | `report/protocol_requirements.md`, built from the fetched protocol and module texts | Complete. Its rows on the near-field zone are right; the model does not follow them (issue C1) |
| Parameters and priors | `config.yaml`, `data/andosol_parameters.csv`, `data/feedstock_parameters.csv` | Complete. Several priors are assumptions and say so (monitoring emissions, stream chemistry, soil water content) |
| Model 1: detectability | `models/model1_detectability.py`, power and sample-number tables | Complete. Uses a 0 to 10 cm sample layer, not the 20 cm zone (part of C1) |
| Model 2: cation fate (PHREEQC) | `models/model2_cation_fate.py`, 54 scenario runs, 300-run hypercube, emulator | Complete, with stated simplifications (one exchanger per layer, six 10 cm cells, no plants) |
| Model 3: river and ocean | `models/model3_downstream.py` | Complete as a planning estimate; stream chemistry assumed |
| Model 4: net removal, Sobol, value of information | `models/model4_net_removal.py`, `models/first_measurements.py` | Complete, but see C1, M1, M2, M3 |
| Biochar, rock-char, variance methods | `models/rockchar.py`, `models/trial_statistics.py` | Complete as a simplification: rock-char is a blend of rock and biochar, no co-pyrolysed product |
| Lab simulator and field-data updater | `models/lab_simulator.py`, `models/update_with_field_data.py`, templates in `data/field` | Complete; the updater has only been run on its own synthetic self-test |
| Report, explorer, lab plan | `report/` | Complete |

Simplified, and said to be so in the logs: the Monte Carlo uses an emulator of the PHREEQC column and not
the column itself; the ocean step is the module's default option computed locally, not Isometric's own
figure; Dietzen and Rosing (2023) could not be fetched (publisher bot check, not bypassed), so Method B
follows Dietzen et al. (2026) and the protocol text.

Placeholders, stubs, numbers not produced by code: none found. Constants written into the code (rain and
stream composition, the diesel emission factor, the feedstock endmember error) are assumptions with an
entry in `ASSUMPTIONS.md` or `config.yaml`; they are inputs, not results.

### B. Run from a clean state, and tests

A fresh `git clone` with `data/raw` copied in and every generated file deleted was run with `run_all.py`.

- All 13 steps finished (932 s; Model 2 took 853 s).
- Every table in `data/derived` came out identical to the committed copy, except
  `update_selftest_outputs.csv`, which differs in the sixteenth significant figure (floating-point order
  of operations), and the lines that are expected to differ (build time, code state, character counts).
- `pytest`: 37 passed, 1 failed. The failure is `tests/test_nda.py::test_raw_data_is_ignored_and_no_remote`
  and is an artefact of the audit method: a clone has a remote called `origin` that points at the local
  folder. In the project folder itself all 38 tests pass.
  (The test was renamed on 4 December 2026 and now allows one remote, the private repository: decision D24.)
- Two rows of the report's verification table read "not yet run for this build" after a clean run, because
  the report is built before `pytest` and the DOI check is a separate network step (issue m1).
- `data/derived/doi_check.csv` is not produced by `run_all.py` (network step, by design).

### C. Science checks

| Check asked for | Result |
|---|---|
| Soil mass balance against Suhrhoff et al. (2025) | Model 1 implements the paper's equations 1 to 2 and 3 to 9 and the project's test reproduces published values. The equations were not re-derived line by line in this review (see "Not checked") |
| Non-carbonic acid, Method B (Dietzen and Rosing 2023; protocol 10.4.5.7) | Passes. `models/carbonate.py` reproduces both end points reported by Dietzen et al. (2026), and gives a factor of one half at pH 5.14 with 4,000 µatm, which agrees with the protocol's note that below pH 5.2 non-carbonic acid may dominate. The defaults of 4,000 µatm (unsaturated) and 50,000 µatm (saturated) match the text, as does the rule to compute per pH value and then average |
| pH 5.2 rule | The protocol text is a guidance note and a validation screen, not a calculation trigger. The model treats it correctly, but the report never states it (issue M4) |
| Net sorption as change in CEC times base saturation | The quantity is right; the depth over which it is deducted is not the protocol's (issue C1) |
| Certificates at P30 | Passes. Protocol 8.3.1.2 issues at the 30th percentile of the primary distribution (40th if the validation check passes); the model uses z = 0.5244. The report is clear that its planning percentiles are not percentiles of measured removal (D12). The target used for ranking is not floored at zero (issue M3) |
| River degassing only if pH is below 6 | Passes with a wording fix (issue m3). The module requires quantification when the effluent or the mixture is below pH 6. The model re-equilibrates every mixture with the stream's pCO2 in PHREEQC, so the effect is quantified in all cases and the river step keeps 0.99 |
| PHREEQC mass conservation | Passes. The largest closure error over all runs is 0.023 of inputs. Export below 60 cm is taken from the outflow and not as a residual, so it does not inherit that error. Any quantity taken as a residual would (relevant to the fix for C1) |
| Units | No error found: eq/ha, t CO2e/ha with 44.0095e-6 t per equivalent, mm of drainage. Two definitions of the CO2 potential are used side by side without a joint explanation (issue m2) |

### D. Numbers in the report

The report is built from `data/derived` at build time; each number carries a tag that
`data/derived/report_numbers.csv` maps to its source (295 tagged numbers). The clean run rebuilt the report
with no change other than the three expected lines, which is the strongest available evidence that no
number is typed in by hand. Sentences that state a conclusion in words are literal text, and one of them
("negative at planning P30 in every year") is not guarded by a check on the data (part of C1).

### E. References

`tools/check_dois.py` was rerun before this review: 33 of 33 DOIs resolve at Crossref or DataCite to the
cited title and year. Dietzen and Rosing (2023) is cited through Dietzen et al. (2026) and is marked so.

### F. Non-disclosure

`tests/test_nda.py` passes on the tracked files, the PDF and the git history, and the pre-commit hook runs
it. `data/raw` is ignored and no remote is configured. The explorer is built only from derived tables. No
quarry or company name was found by the scan. Nothing further was found by reading.

### G. Explorer

The explorer opens offline and its sliders respond (checked in a browser earlier in this session against
the report's numbers). The builder reports that 6.8% of the precomputed grid points lie outside the range
of the Model 2 runs and are clamped (issue m4). The sliders themselves cannot leave the grid.

### Issues

#### Critical

**C1. Sorption is deducted over 60 cm; the protocol deducts it over the near-field zone (20 cm).**
- Files: `models/model4_net_removal.py` (`forward`: net sorption is the whole-column share from Model 2),
  `models/model2_cation_fate.py` (`with_shares`), `models/build_report.py` (headline findings 1 and 2,
  answers to questions b and c), `models/model1_detectability.py` (0 to 10 cm sample layer).
- Evidence, protocol: the near-field zone "is defined as the depth of deepest soil sampling"; the
  recommended depth is the deeper of 20 cm or tillage depth plus a buffer (G-3HE8-0); with soil
  quantification "removal [has] occurred when base cations are exported from the NFZ"; section 10.4.5.4
  asks for an estimate of the delay below the sampling depth and says these time estimates "will not be
  used for Certificate generation".
- Evidence, model (central pasture column, 50 kg N/ha, share of released charge at year 30): at 40 t/ha
  0.956 is held in 0 to 20 cm, 0.037 in 20 to 60 cm and 0.0055 has left 60 cm; at 100 t/ha the figures
  are 0.773, 0.220 and 0.0048. At 100 t/ha the charge past 20 cm is about 2 t CO2e/ha before other
  deductions, the same order as the project's emissions.
- Consequence: answers (b) and (c) are understated relative to the protocol as written, and the report
  attributes the 60 cm deduction to the protocol. The gap between the two depths is itself a finding the
  report misses: under v1.3 a project could be credited for cations that the model keeps in the subsoil
  for decades.
- Fix: record in Model 2 the treated-minus-control flux of base cations and of alkalinity across 20 cm (a
  flux, not a residual), emulate it with its own cross-validation, and carry two labelled readings through
  Model 4, the report and the explorer: "protocol arithmetic at a 20 cm near-field zone" and "alkalinity
  past 60 cm". Call neither creditable. Re-derive the sign of net removal per rate and guard the sentence
  with a check. Log the zone depth as a design choice and add it to the questions for Isometric.

#### Major

**M1. Biomass and carbonate are subtracted from the unsorbed share although the column has no plants (A38).**
- File: `models/model4_net_removal.py` (`stored`, `credit_frac`).
- Evidence: the biomass prior (mode 1% of released charge) is larger than the median share leaving 60 cm
  (0.7%), so stored removal is zero at the median by construction, whatever Model 2 predicts. The logs
  call this the conservative reading and the report gives the physical removal beside it, so it is
  disclosed; but headline (b) quotes only the lower figure.
- Fix: deduct biomass and carbonate in proportion (multiply the exported share by one minus their sum),
  which conserves mass, and keep the additive form as a labelled sensitivity.

**M2. The headline case has a zero non-carbonic deduction.**
- File: `models/model4_net_removal.py` (accounting `A_net`).
- Evidence: Method A as written (Equation 29) sums anion charge times water flux and has no control
  subtraction; the model's treated-minus-control reading gives zero because rock adds no anions. At 60 cm
  nothing was stored, so the choice did not matter. At 20 cm and a soil pH near 5 it does: cations can
  leave the zone balanced by strong-acid anions in place of acid cations.
- Fix: record cation and alkalinity fluxes separately at 20 cm; show Method B beside the zero-deduction
  case wherever the 20 cm reading is reported, and say which is the stricter.

**M3. The first measurements are ranked on a target that cannot occur.**
- Files: `models/model4_net_removal.py` (`cert`), `models/first_measurements.py` (target order).
- Evidence: "net after measurement penalty" is stored removal minus 0.52 standard errors minus emissions,
  with no floor. Its P30 at year 30 is about -8.9 t CO2e/ha, although certificates cannot be negative.
  The top-ranked measurement (the soil heterogeneity pilot) earns its place by shrinking that penalty.
- Fix: rank on the floored balance under the 20 cm reading, where measurement precision changes what
  would be counted; report whether the order of the first five changes.

**M4. The report does not state the protocol's pH screen.**
- File: `models/build_report.py`.
- Evidence: protocol 10.4.5.7 flags soils below pH 5.2 (soil-water slurry) and screens pH at validation.
  The site prior runs from 5.2 upward and the central topsoil is 5.4 to 5.6, just above it. The report's
  text has no sentence on this.
- Fix: add the statement, with the share of prior draws at or below the screen.

#### Minor

- **m1.** After a clean run the verification table says the tests were "not yet run for this build"
  (`run_all.py`). Fix: rebuild the report once after `pytest`.
- **m2.** Two CO2 potentials are used: one with a phosphate and sulfate deduction (Model 1, feedstock
  table) and the gross cation charge (Model 4). They differ by about 4%. Fix: one sentence in the report.
- **m3.** `config.yaml` justifies leaving out river degassing from the stream's pH, while the drainage
  itself is below pH 6. The calculation already includes it. Fix: wording only.
- **m4.** 6.8% of the explorer's grid points are outside the range of the Model 2 runs and clamped
  (`models/build_explorer.py`). Fix: say so in the explorer, or trim the grid.
- **m5.** The emulated export share is not monotone in time for some draws (the P30 of physical removal
  is zero at year 10 and positive at year 1) and its mean is about a quarter above eight direct runs.
  The effect is below 0.001 t CO2e/ha. Fix: enforce a running maximum, as is done for dissolution.
- **m6.** The code state printed in the report header is the commit before the one that contains the
  report. Inherent to building before committing; no fix.

### Not checked, or not checked independently

- The soil mass balance equations were not re-derived from Suhrhoff et al. (2025); the check rests on the
  project's own test against published values.
- Dietzen and Rosing (2023) itself was not read (see above).
- Individual report numbers were not traced by hand beyond the build mechanism and the clean rerun.
- The explorer was not re-opened for this review; it is re-checked after the fixes.

## Step 2: fix log

Written on 4 December 2026 after the fixes, a full rerun from a clean state and the tests. Every number below is
produced by the code (`data/derived/model4_summary.csv` and `data/derived/results.json`) unless a source is named.
All figures are model projections; none is measured or creditable removal.

### Fixes to the issues of step 1

- **C1 (critical), fixed.** Model 2 now records, rock column minus control column, the base cations, the alkalinity
  and the bicarbonate that cross 20 cm, and the same at 60 cm. Model 4, the report, the summary, the explorer and
  the guide carry two labelled readings: "counted at the 20 cm near-field zone" (the protocol's arithmetic on
  untilled land, decision D20) and "counted where alkalinity leaves 60 cm" (the first report's depth). Neither is
  called creditable. The report takes the sign of net removal per rate from the data, and the build stops if a
  sentence and the numbers disagree. The zone depth is logged as a design choice and put to Isometric in questions
  15 and 16 of `report/protocol_requirements.md`. Files: `models/model2_cation_fate.py`,
  `models/model4_net_removal.py`, `models/build_report.py`, `models/build_explorer.py`, `tests/test_model2.py`,
  `tests/test_model4.py`.
- **M1 (major), fixed.** Biomass uptake and new carbonate now scale what leaves the zone: keep = 1 minus their sum
  (planning P30 / P50 / P90 of keep: 0.967 / 0.974 / 0.988). The additive rule of the first report is kept as a
  labelled sensitivity (assumption A38, decision D21).
- **M2 (major), fixed.** Eight readings of the acid correction are run at 40 t/ha. The headline is Method B at
  in-situ pH applied to the flux that leaves 20 cm; beside it stand the case with no deduction and a stricter case
  that counts only the bicarbonate the column itself carries past 20 cm (not a protocol method). Method B counts
  about twice what the column's own bicarbonate counts at the planning median, and the report says so. Three
  literal readings (Method A on all anions, Method B on gross weathering, Method C) leave nothing at the planning
  median; the report lists them.
- **M3 (major), fixed, with a finding.** The ranking now uses, in order: net after the soil-balance penalty at
  20 cm floored at zero, net at 20 cm, alkalinity leaving 60 cm, fraction dissolved. With 30 samples of 0 to 20 cm
  the penalty exceeds what is counted in 99.98% of draws at 40 t/ha and 96% at 100 t/ha, so the first target is
  minus the emissions in nearly every draw and the monitoring log ranks first by construction. The order of the
  first five changed: (1) monitoring logistics log, (2) topsoil CEC, base saturation and pH, (3) batch reactor
  series, (4) rock in soil columns, (5) subsoil 20 to 60 cm CEC and bases. The soil heterogeneity pilot, first in
  the first report, no longer qualifies; it stays a baseline requirement of the protocol.
- **M4 (major), fixed.** The report states the pH 5.2 slurry screen of section 10.4.5.7 with the share of draws
  at or below it: none at baseline; on control plots 14% at year 1, 64% at year 10 and 91% at year 30 as
  fertiliser acid accumulates; on plots with 40 t/ha of rock 5%, 2% and 0.4%.
- **m1, fixed.** `run_all.py` rebuilds the report, the guide and the site once more after the tests, so the
  verification table states the result of the same run.
- **m2, fixed.** The report says which potential is used where. The 15.01 t CO2e/ha at 40 t/ha (planning median)
  counts all four base cations at one mole of CO2 per mole of charge, before river and ocean losses.
- **m3, fixed.** The note in `config.yaml` was reworded.
- **m4, fixed.** The explorer states that 4.3% of its grid points (52 of 1,215) lie outside the range of the
  column runs and greys them out; the sliders move only between grid points.
- **m5, partly fixed.** A running maximum is enforced on the charge and the bicarbonate past 20 cm. It is not
  enforced on the alkalinity leaving 60 cm, because the direct column runs show that this difference can fall
  (29 of 300 hypercube runs, by at most 0.0008 of the release); see D22 below.
- **m6, not fixed.** The commit printed in the report header is the one before the commit that holds the report.

### Found and fixed during the fix phase

- **Emulator at high application rates.** The first retrained emulator, fitted to the 300 hypercube runs alone,
  damped the share past 20 cm at 100 t/ha. 360 column runs at the design rates were added (200 at 100 t/ha, 120
  at 40 t/ha, 40 at 1 t/ha; 660 training runs in all), the heavy-tailed shares are fitted in log space, and the
  cross-validation is also reported per design rate. A direct PHREEQC check on 40 draws at 100 t/ha shows that the
  cure is partial: at year 30 the P90 of net removal with no acid deduction is 2.80 t CO2e/ha in the direct runs
  against 1.36 from the emulator, and 13 against 12 draws are positive (13 against 7 with the column's own
  bicarbonate; 3 against 0 under the 60 cm reading). The medians agree. The report therefore calls the upper
  tails of both readings lower bounds.
- **Export past 60 cm.** The emulator reproduces the median of held-out runs (0.0069 against 0.0072 of the
  release at year 30) and understates their mean (0.0310 against 0.0183; correlation 0.70). The report now says
  so; it had claimed that the mean was reproduced.
- **Avoided acid export at 60 cm (decision D22).** A consistency test written for this review failed: in 5.7% of
  the hypercube runs the alkalinity leaving 60 cm, rock minus control, was larger than the cation charge that had
  crossed 20 cm (by up to 0.034 of the release). One such run was examined year by year: fertiliser acid strips
  the control topsoil of its own base cations, they displace acidity in the subsoil, and that acidity leaves at
  60 cm, while the rock plot keeps its topsoil cations. The protocol notes avoided acid export and does not credit
  it, so what is counted at 60 cm is now capped at the charge that crossed 20 cm, a forced order between the two
  shares was taken out of the emulator, and the test compares like with like. The first report counted the whole
  alkalinity difference. The cap moves the planning percentiles of net removal at 40 t/ha by about 0.0001
  t CO2e/ha or less.
- **Mass-balance row of the verification table.** The first report quoted the error of the scenario runs as if it
  covered all runs. The training runs reach 0.077 of the release in year 1, when the release is smallest, and
  0.0079 from year 10 on (median 0.00046). The row now says this, and a test bounds it.
- **Statements that the rebuilt numbers did not support** were corrected in the report: the share of positive
  draws under the 60 cm reading (0.2%, which had been shown as 0%), a share still sorbed that rounded to 100.0%,
  and "in every draw" for the penalised balance (it is 99.98% of draws).
- **Rounding.** The explorer's About tab showed the headline P30 as -1.13 where the report has -1.12 (the value is
  -1.1245), because the embedded numbers were rounded twice. They now carry five or six significant figures.
- **Guide checklist.** The guide's parser read a second table of the requirements file; it now reads only the
  requirements table.

### Not redone, simplified or still open

- Model 1 (the tracer mass balance) still uses a 0 to 10 cm sample layer; the 0 to 20 cm balance enters only
  through the measurement penalty in Model 4.
- All eight readings of the acid correction were run at 40 t/ha with 50 kg N/ha. Other rates and fertiliser levels
  have three: no deduction, Method B in situ on the flux that leaves, and the column's own bicarbonate.
- The upper tail at 100 t/ha is understated by the emulator (see above); the medians and the sign are not affected.
- The review was done by the session that built the project, not by a separate reviewer (see the top of this
  file), and the points under "Not checked, or not checked independently" remain open.

### Headline numbers before and after

40 t/ha, 50 kg N/ha, net removal in t CO2e/ha, planning P30 / P50 / P90 unless one value is given.

| Quantity | First report (60 cm, additive rule) | Now: 20 cm, Method B (headline) | Now: 20 cm, column bicarbonate | Now: 60 cm |
|---|---|---|---|---|
| Net removal, year 1, P30 | -0.34 | -0.34 | -0.34 | -0.34 |
| Net removal, year 10, P30 | -0.64 | -0.62 | -0.63 | -0.64 |
| Net removal, year 30 | -1.36 / -1.10 / -0.55 | -1.12 / -0.83 / -0.09 | -1.22 / -0.93 / -0.33 | -1.33 / -1.06 / -0.51 |
| Counted before emissions, year 30 | 0 / 0 / 0.015 | 0.085 / 0.172 / 0.833 | 0.042 / 0.087 / 0.507 | 0.009 / 0.018 / 0.111 |

The headline P30 at year 30 moved from -1.36 to -1.12 t CO2e/ha (0.24 less negative) under the 20 cm reading with
Method B, to -1.22 (0.15 less negative) with the column's own bicarbonate, and to -1.33 (0.04 less negative) at
the first report's depth. At year 10 the change is 0.02 or less, and at year 1 there is none. The sign did not
change: at 40 t/ha net removal is negative at planning P30 and P50 in every year from 1 to 30 under every reading,
and 8.2%, 3.8% and 0.2% of draws are positive at year 30 under the three readings of the table. At 100 t/ha the
20 cm reading with Method B gives -1.09 / -0.59 / 3.88 at year 30: positive at planning P90 from year 14, with 36%
of draws positive, while P30 and P50 stay negative.

### What still needs real data

Nothing in this model has been tested against the site: no rock has been spread and no field or lab data exist.
In the order the model ranks them, followed by what else the protocol and the model need:

1. A log of monitoring logistics (trips, distances, sample shipping). Monitoring emissions are a placeholder (A26)
   and one of the two largest terms in the variance of net removal.
2. CEC, base saturation and pH of the topsoil (0 to 20 cm) and of 20 to 60 cm. They decide how much charge crosses
   20 cm and how much the subsoil then holds.
3. The rock's dissolution rate in this soil: a batch series for the pH dependence, and columns or mesocosms for the
   rate itself.
4. Tracer concentrations of the soil and their spread across the plots. They decide whether a soil mass balance
   can detect anything (basaltic against trachytic parent material).
5. Water and solutes leaving 20 cm (lysimeters): cations, alkalinity, the bicarbonate share and strong-acid anions.
   These settle the reading of the acid correction and test the avoided-acid finding of D22.
6. Rainfall and drainage at the site, and the fertiliser regime.
7. Answers from Isometric to the questions listed in `report/protocol_requirements.md`, including the two added by
   this review (15 and 16) on where removal is counted.

The templates in `data/field/templates` take these data, and `run_all.py update` reruns the model with them.

### Steps 4 and 5

- **Guide (step 4).** `report/interactive/guide.html` is one offline file built from the same data files as the
  explorer and from the report's own findings. Both files were opened in a browser after the last build: no console
  errors, no requests to other hosts, and all 1,215 slider combinations of the explorer stay on the grid.
- **Site (step 5).** `models/build_site.py` writes `site/` (17 pages) from files that git can see; the folder passes
  the non-disclosure scan and `tests/test_site.py`, and every page carries a robots noindex tag. A Vercel project
  named `ilha-andosol-model` was created with Vercel Authentication covering all deployments, and `site/` is linked
  to it. The Vercel CLI refuses a preview as a project's first deployment (the first one is assigned to
  production) and marks a production deployment as needing the owner's approval, so the step was held and not
  worked around (decision D23). The owner approved it on 4 December 2026 and it was carried out that day (decision
  D24). An empty placeholder page is the production deployment, and each of its three addresses answered a request
  without cookies with a redirect to Vercel's login page. The site is deployed as a preview by
  `tools/deploy_site.sh`, and every address requested on it gave the same redirect. Not checked: the pages as a
  signed-in member sees them, which needs the owner's own login.
- **Site, later the same day (D25).** At the owner's request `site/` is now tracked in git and the owner makes the
  deployments. Nothing further was deployed, removed or changed on Vercel from here. A deployment made from the repository itself
  goes through a gate (D26): it serves one page saying that the site is private until the hosting project's owner
  confirms the login wall. One commit of that day carries the owner's identity instead of the neutral author (D26).
  From D27 on, by the owner's decision, every new commit does. The owner made the repository public that day (D28);
  the push guard and the scan were adapted to that. The owner then decided that the hosted site is open to anyone
  as well (D29): the gate was removed, and the pages still ask search engines not to index them.
- **GitHub.** The request asked for a push to a new private repository and also said not to push anywhere, so the
  push was held (decision D23). The owner approved it on 4 December 2026 (decision D24). Checked before the push:
  `data/raw` is ignored by git; the non-disclosure scan passes, with no test skipped, on the tracked files, the git
  history, the PDF and `site/`; no account name, e-mail address or local folder path is in a tracked file or in
  the history. The repository was created as private, GitHub confirmed that before the push, and a request
  without a login got HTTP 404. `tools/pre-push` repeats these checks before every push.

### Verdict after the fixes

The critical issue and the four major issues are fixed and logged above; one minor issue is partly fixed for a
stated reason and one is inherent. The conclusions did not change in sign: at 40 t/ha net removal is negative at
planning P30 and P50 in every year, wherever it is counted. What changed is the size (the headline P30 at year 30
is 0.24 t CO2e/ha less negative), the framing (two readings of where removal is counted and eight of the acid
correction), the ranking of the first measurements, and three statements of the first report that were wrong: the
depth it attributed to the protocol, the mass-balance row, and the emulator's mean export.
