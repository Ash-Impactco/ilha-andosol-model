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

### Status on 4 December 2026, 02:45 UTC: paused at the usage limit, resumes when it resets

Done so far:

- **C1, first part.** `models/model2_cation_fate.py` now records, treated minus control, the fluxes of base
  cations, alkalinity and bicarbonate across 20 cm, the bicarbonate that leaves 60 cm, and the share of
  released charge that is past 20 cm taken from the balance of the subsoil (`nfz_share`; the subsoil has no
  source of base cations, so this balance is exact and is not a residual of the inputs). `nfz_share` is a
  new emulator output and gets its own cross-validation row. The 300-run hypercube is being rerun.
- **First numbers, central pasture column (direct PHREEQC runs, not yet the Monte Carlo).** Share of
  released charge past 20 cm: at 40 t/ha 0.4% at year 10 and 4.3% at year 30; at 100 t/ha 1.3% and 22.5%.
  The advected flux agrees with the balance to within 0.03 of release; the difference is dispersive
  transport.
- **M2 confirmed.** Only part of the flux across 20 cm is carbonic. Bicarbonate is 40% of it at 40 t/ha and
  89% at 100 t/ha (year 30); the rest is base cations that took the place of acid cations beside the same
  strong-acid anions. Method B's factor at the in-situ pH (about 0.4) is close to the column's own carbonic
  share, so Method B is shown beside the zero-deduction case from here on. The same holds at 60 cm, where
  bicarbonate is 45% of the alkalinity gain: the "physical removal" of the first report is alkalinity in
  the wide sense, about twice the bicarbonate.

Pending, in this order:

1. Model 4: two labelled readings (protocol arithmetic at a 20 cm near-field zone; alkalinity past 60 cm),
   biomass and carbonate deducted in proportion with the additive form kept as a sensitivity (M1), Method B
   beside the zero-deduction case (M2), the floored balance and a new ranking of the first measurements
   (M3), and the sign of net removal re-derived for each rate.
2. Report and explorer rebuilt on the two readings; the pH screen (M4); minor issues m1 to m5.
3. Full rerun, tests, and the change in the headline P30 numbers against the first report.

Until item 3 is done, the committed report, summary and explorer are the unrevised ones. They give the
60 cm reading only and must be read with issue C1 in mind.
