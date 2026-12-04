# Enhanced weathering on Azorean Andosols: planning model against Isometric EW in Agriculture v1.3

**Planning model only.** No rock has been spread and no field data exist. Nothing in this repository is
measured or creditable removal, and nothing in it should be quoted as a carbon claim. Its purpose is to
decide what to measure at the Lomba da Maia trial (São Miguel), how many samples to take, and what the
first field results are likely to mean. The feedstock is São Miguel quarry basalt (anonymised); its
analysis is under a non-disclosure agreement and is not in this repository.

## Where to start

| Read this | For |
|---|---|
| `report/Andosol_Isometric_Assessment.pdf` (or `.md`) | The assessment: five headline findings, answers to the five questions, every number tagged to its source |
| `report/summary.md` | The first measurements ranked by value of information, and the file list |
| `report/interactive/explorer.html` | Offline explorer (open in any browser; black and white; no network needed) |
| `report/lab_test_plan.md` | What batch reactors, soil columns and mesocosms would show, and what each teaches |
| `report/protocol_requirements.md` | Protocol requirements with section numbers, and 14 questions for Isometric |
| `ASSUMPTIONS.md`, `DECISIONS.md` | Every assumption and decision, with its reason |

## The three assumptions that matter most

1. **Monitoring emissions of 0.005 to 0.05 t CO2e/ha/yr (A26).** A placeholder with no site record behind
   it. It explains nearly all of the variance of net removal at year 30, so the size of the negative net
   is an assumption and not a finding. A logistics log from the first year replaces it.
2. **The Andosol's exchange capacity and how it grows with pH (A10, A11, A31).** No table of CEC at pH 7,
   effective CEC or variable charge was obtained for the site's soils; Model 2 uses one exchanger per
   layer calibrated to literature ranges. The finding that released cations stay sorbed for 30 years
   rests on this capacity. Baseline CEC, base saturation and subsoil profiles replace it.
3. **Soil tracer level and soil heterogeneity (A15, A16, A29, A33).** Whether the trial soils are closer
   to the basaltic or the trachytic endmember decides whether a soil mass balance can work at all, and
   soil heterogeneity sets the measurement penalty. Neither has been measured at the site. A 30-core
   pilot replaces both.

The numbers behind these statements are in section 10 of the report.

## How to run

Python 3.9 with the pinned packages in `requirements.txt` (a virtual environment in `.venv`).

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python run_all.py              # everything in order, fixed seeds, then the tests (about 15 minutes)
    .venv/bin/python run_all.py --quick      # coarse run for checking that the code works (not for the report)
    .venv/bin/python run_all.py model4 first report    # named steps only
    .venv/bin/python -m pytest -q            # tests alone
    .venv/bin/python tools/check_dois.py     # reference check against Crossref and DataCite (needs network)

The private inputs must be in `data/raw` (not in git): the feedstock analysis, the user's local notes and
the literature copies. Without them most steps cannot run and the tests that need them are
skipped. The report builder refuses to build from a `--quick` run.

Steps of `run_all.py`: `phase2` (parameters), `model1` (soil mass balance detectability), `model2`
(PHREEQC column and emulator), `model3` (river and ocean), `model4` (Monte Carlo, Sobol, value of
information), `first` (merged list of first measurements), `rockchar`, `ledgercheck`, `stats` (trial
statistics), `lab` (lab simulator), `update` (field-data updater self-test), `explorer`, `report`.

## When data arrive

Fill a template from `data/field/templates`, save it in `data/field` under the name given in
`data/field/README.md`, and run `.venv/bin/python run_all.py update`. The updater writes prior and updated
percentiles of every input and of net removal, and a file of proposed prior overrides that a person must
review before it is applied. It never changes the priors itself.

## Layout

| Path | Contents |
|---|---|
| `config.yaml` | All priors, design choices, costs and lab settings, each with units and source |
| `models/` | Models 1 to 4, rock-char, ledger check, trial statistics, lab simulator, updater, explorer and report builders |
| `data/derived/` | Every table behind the report; `results.json` holds the headline numbers of each module; `report_numbers.csv` maps each tag in the report to its source |
| `data/field/` | Templates and instructions for field and lab data |
| `figures/` | Figures, black and white |
| `tests/` | pytest checks: mass balance, PHREEQC conservation, published values, Equation 4 identities, report spot-checks, non-disclosure scan |
| `tools/` | Reference lookup, DOI check, and the pre-commit hook that runs the non-disclosure scan |

## Rules this repository keeps

- The quarry is never named and its raw analysis values never appear in tracked files, figures, the
  report, the explorer or the git history (`tests/test_nda.py` checks all of them).
- That scan runs before every commit once the hook is installed: `cp tools/pre-commit .git/hooks/pre-commit`.
  It is installed in this copy; a fresh clone needs the command once.
- Never give a number as an example of something the scan found, in a note, a comment or a commit
  message: that is how a value gets out (DECISIONS D11, fourth addendum).
- `data/raw` is not in git. There is no git remote, and none should be added: do not push.
- Every number in the report is either cited or read from `data/derived` at build time; ranges are given,
  not single values; planning percentiles are not the protocol's percentiles of measured removal (D12).

## Private site

`site/` is a static copy of the deliverables for private hosting: a landing page, the guide, the explorer, the report as web pages with the PDF, methods, parameters, results, validation, the logs, the lab plan with the field templates, the protocol checklist and the references. `models/build_site.py` builds it (`.venv/bin/python run_all.py site`, and at the end of every full run) only from files that git can see, and the build fails if the non-disclosure scan finds anything. `site/` itself is not tracked. Open `site/index.html` in a browser to read it locally.

Hosting: a Vercel project named `ilha-andosol-model` in the owner's team, with Vercel Authentication covering all deployments (only signed-in members of the team can open any address), no custom domain, and robots noindex on every page and as a response header.

    cd site && vercel link --yes --project ilha-andosol-model --scope <team-slug>
    tools/deploy_site.sh --first
    tools/deploy_site.sh

The first line is needed once per machine; delete any `.env` file it writes into `site/`. Vercel assigns a project's first deployment to production, so `--first` (one time only) deploys an empty placeholder page as that deployment and the real site only as a preview. Without an argument the script makes a new preview deployment of the same project; run it after every rerun. It requests every address without cookies afterwards and removes the deployment if one answers without the login wall. Do not add a custom domain and do not promote a preview to production. Vercel's Hobby plan is meant for non-commercial use; check that the plan fits before relying on it.

Status on 4 December 2026: the project exists with protection on and `site/` is linked to it. No deployment has been made, because the first one is a production deployment and that step waits for the owner's approval. `tools/deploy_site.sh` has not been run end to end.

## Remote copies (rule changed on 4 December 2026)

The original rule was never to push anywhere. The owner has since asked for two private copies, both named `ilha-andosol-model`: a new private GitHub repository and the Vercel project above. No other remote is allowed: never push to an existing or a public repository. As of this build no git remote is configured and nothing has been pushed. `tests/test_nda.py` fails while any remote exists; when the private repository is created, change that test so that it allows this one remote and no other.

