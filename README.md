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
| `tools/` | Reference lookup, DOI check, the hooks that run the non-disclosure scan before a commit and before a push, and the script that deploys the private site |

## Rules this repository keeps

- The quarry is never named and its raw analysis values never appear in tracked files, figures, the
  report, the explorer or the git history (`tests/test_nda.py` checks all of them).
- That scan runs before every commit and before every push once the hooks are installed:
  `cp tools/pre-commit .git/hooks/pre-commit` and `cp tools/pre-push .git/hooks/pre-push`. Both are installed in
  this copy; a fresh clone needs the two commands once. On a clone without the private inputs in `data/raw` the
  scan is skipped: a commit then goes ahead, a push does not.
- Never give a number as an example of something the scan found, in a note, a comment or a commit
  message: that is how a value gets out (DECISIONS D11, fourth addendum).
- `data/raw` is not in git. The only remote allowed is `origin` at the private GitHub repository
  `ilha-andosol-model` (see Remote copies below): add no other and push nowhere else.
- Every number in the report is either cited or read from `data/derived` at build time; ranges are given,
  not single values; planning percentiles are not the protocol's percentiles of measured removal (D12).

## Private site

`site/` is a static copy of the deliverables for private hosting: a landing page, the guide, the explorer, the report as web pages with the PDF, methods, parameters, results, validation, the logs, the lab plan with the field templates, the protocol checklist and the references. `models/build_site.py` builds it (`.venv/bin/python run_all.py site`, and at the end of every full run) only from files that git can see, and the build fails if the non-disclosure scan finds anything. `site/` is tracked in git since 4 December 2026 (DECISIONS D25), so the repository holds the pages as last built; the link to a hosting project (`site/.vercel`) stays out of git. Open `site/index.html` in a browser to read it locally.

Hosting: a Vercel project named `ilha-andosol-model` in the owner's team, with Vercel Authentication covering all deployments (only signed-in members of the team can open any address), no custom domain, and robots noindex on every page and as a response header.

    cd site && vercel link --yes --project ilha-andosol-model --scope <team-slug>
    tools/deploy_site.sh --first
    tools/deploy_site.sh

The first line is needed once per machine; delete any `.env` file it writes into `site/`. Vercel makes a project's first deployment its production deployment, so `--first` deploys one empty placeholder page as that deployment and uploads nothing else. That was done once, on 4 December 2026, and is not needed again unless the project is recreated. Without an argument the script deploys `site/` as a new preview deployment of the same project; run it after every rerun. Before an upload it runs the non-disclosure scan and the site tests and refuses if one of them fails or is skipped. It uploads a copy of `site/` placed outside the repository: inside a git repository the hosting tool attaches the last commit's author, and on the owner's plan Vercel blocks a deployment whose commit author is not the account's owner (the commits here carry a neutral author on purpose). After the upload it requests every address of the deployment and of the project without cookies. The login wall is a pass. Content served without a login removes the deployment at once. Any other answer stops the script without a claim either way. Do not add a custom domain, do not promote a preview to production, and do not use the hosting tool's `--verify` option or a share link: each creates a way through the login wall. Vercel's Hobby plan is meant for non-commercial use; check that the plan fits before relying on it.

Do not import the GitHub repository into Vercel. The repository is a modelling project, not a web application: Vercel sees `requirements.txt`, looks for a Python entry file and stops with `PYTHON_ENTRYPOINT_NOT_FOUND`. The site is the generated folder `site/`. It is in git since D25, but nothing at the top of the repository tells Vercel to serve that folder, so an import still stops in the same way.

Status on 4 December 2026: the owner approved the first deployment and it was made that day (DECISIONS D24). The project's production deployment is the empty placeholder. Its three addresses (the project address, the team alias and the deployment's own address) each answered a request without cookies with a redirect to Vercel's login page. The site was then deployed as a preview, and every address requested on it (the landing page, the guide, the explorer, the report, a data file and `robots.txt`) gave the same redirect. One earlier attempt of that day sits in the project as a blocked deployment that serves nothing: it was uploaded from inside the repository (see above). Not checked: the pages as a signed-in member sees them, because that needs the owner's own login. The script prints the preview's address and the result of the wall check at every run. Addresses are not written into this repository because they contain the account's name; `vercel ls ilha-andosol-model` lists them.

## Remote copies (rule changed on 4 December 2026)

The original rule was never to push anywhere. The owner has since asked for two private copies, both named `ilha-andosol-model`: a new private GitHub repository and the Vercel project above. No other remote is allowed: never push to an existing or a public repository.

The repository was created as private on 4 December 2026 and `main` was pushed after the owner's approval (DECISIONS D24). GitHub reported the repository as private before the push, and a request without a login got HTTP 404. `tests/test_nda.py` allows exactly one remote, `origin` at that repository. `tools/pre-push` runs before every push and lets it through only if the address is that repository, GitHub confirms at that moment that it is private, and the non-disclosure scan passes with no test skipped. If git asks for a password when pushing, run `gh auth setup-git` once. Do not make the repository public: its history was checked against the non-disclosure list, which is not the same as being cleared for publication.
