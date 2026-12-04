# Field and lab data: how results update the model

No field or lab data exist yet. This folder holds empty templates and, once results arrive, the files the
updater reads. Nothing here is a measurement until you put one here.

## Workflow

1. Copy a template from `templates/` to this folder under the name below and fill it, one row per sample.
2. Run `.venv/bin/python models/update_with_field_data.py` (or `run_all.py update`).
3. Read `data/derived/update_posterior_inputs.csv` and `update_posterior_outputs.csv` (prior against updated
   P5, P30, P50, P90, P95 for every input and for net removal at years 1, 3, 5, 10 and 30).
4. Review `overrides_proposed.yaml`. To apply it in every model, rename it `overrides.yaml` and run `run_all.py`.

| File the updater reads | Template | What it gives the model |
|---|---|---|
| `observations.csv` | `observations_template.csv` | Any summary observation (allowed names and units are listed in the template) |
| `soil_cores.csv` | `soil_cores_template.csv` | Baseline 0-10 cm CEC, base saturation, pH and bulk density (plot means, then field mean) |
| `lysimeters.csv` | `lysimeters_template.csv` | Annual drainage; treated minus control base-cation export per year and rate. Lysimeters at 30 cm or shallower (column `depth_cm`) are read as the flux leaving the 20 cm near-field zone, deeper ones as the flux leaving 60 cm |
| `lab_batch.csv` | `lab_batch_template.csv` | pH order of dissolution and a field-equivalent rate (wide: the lab-to-field factor, A36) |
| `../raw/private/feedstock_analyses.csv` | `feedstock_analyses_template.csv` | Feedstock cation content relative to the planning value (NDA: private folder only) |

Column, mesocosm and later soil rounds are entered as summary rows in `observations.csv`:

- Mesocosm rate: release fraction F after t years from the mass balance (exchangeable gain in all layers plus
  leachate, treated minus control, as a share of the rock's charge). Enter `log10_diss_rate_per_yr` =
  log10(-ln(1 - F) / t), its standard error as `sd` with `n = 1`, and `extra_sd = 0.15` for the
  mesocosm-to-field difference (config `lab.mesocosm_field_log10_sd`).
- Field pH response: `delta_ph_0_20cm` (treated minus control change since spreading, 0-20 cm, with year and rate).
- Soil mass balance: `tau_visible_0_10cm` (dissolved fraction from total Ca+Mg against an immobile tracer). The
  model knows this sees only cations that left the sampled layer (DECISIONS D15), so a small value is expected.

## Rules

- Feedstock analyses are under NDA: keep them in `data/raw/private/` only. Never paste raw values into
  `observations.csv`; the updater uses only a ratio to the planning value.
- Keep one units system: the template headers state them.
- The updater never writes `overrides.yaml` itself. A person decides when the model's priors change.
- Planning outputs stay planning outputs: an updated distribution is still a model, not measured removal.
