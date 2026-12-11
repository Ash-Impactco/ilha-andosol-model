# Decisions

This file logs the choices made while building RockCheck, and what was skipped and why. It was
written as the work went, in the order the questions came up. Built on 10 December 2026.

## Scope and ground rules

**D1. Public data only, fetched and read in the build session.** No composition, limit or rate
constant was written from memory. Each number is in `data/SOURCES.md` with its address, the date,
how it was read and its reuse terms. Where a source could not be fetched the gap is stated and the
number is left out.

**D2. No private data and no names.** The repository holds no site, quarry, landowner, partner or
project data. Two open-access papers that were used name commercial suppliers or quarries; those
names are not repeated here. The case study scenario is generic.

**D3. No carbon claims.** Every CO2 figure is labelled as a theoretical or simulated upper bound, in
the code output, the app, the PDF and the case study.

**D4. Plain English, no em-dashes, one accent colour.** The app and all figures use black, white,
grey and one accent (#0B7A75). Series in figures are told apart by line style and hatch as well as
colour. Streamlit's coloured info and warning boxes are replaced by grey notes. Streamlit's red error
box is kept for real failures only, which do not appear in normal use.

## Data

**D5. Feedstock library: four published analyses.** Two USGS basalt reference materials (BHVO-2,
BCR-2), one USGS dunite reference material (DTS-1) and one commercial wollastonite skarn product
from an open-access paper. Reference materials were chosen because their analyses are public domain
and well characterised. The cost is that they are single powders, not quarry products, and none has a
published mineral analysis.

**D6. DTS-1 instead of DTS-2b.** The current dunite sheet could not be fetched. The 1995 certificate
of the older material was read from a web archive copy.

**D7. Blank means not reported.** A missing trace metal is never treated as zero. The PTE screen
returns "not reported" and the overall result cannot be "pass" while a limit has no value to compare.

**D8. Trace metal limits: EU Fertilising Products Regulation 2019/1009.** It is public, numeric and
close to the use case. Two product categories are offered: inorganic soil improver (PFC 3(B)) and
liming material (PFC 2). A second, independent framework was planned (the Sewage Sludge Directive)
but its limit tables could not be read reliably, so it was left out. The regulation was read in its
original version; later amendments were not checked.

**D9. Chromium needs its own state.** The limit is for hexavalent chromium and rock analyses report
total chromium. The screen returns "needs speciation" unless a Cr(VI) value is entered. The labelling
rule for total chromium above 200 mg/kg is reported as a flag.

**D10. Cobalt has no limit in the regulation.** It is listed with "no limit" so that the value is
still seen.

## Methods

**D11. CO2 potential after Renforth (2019).** Bicarbonate pathway with 2 mol CO2 per mol of CaO, MgO,
Na2O and K2O. Carbonate pathway with 1 mol per mol of CaO and MgO. The factor can be changed (Renforth
used 1.5). Sulfur and phosphorus corrections are optional and off by default, because their
coefficients were read from a graph. Carbonate carbon in the rock can be subtracted.

**D12. Mineralogy by CIPW norm when no XRD exists.** The reference materials have no mineral
analysis. Rather than invent one, the tool calculates a simplified CIPW norm from the chemistry and
labels it "normative (calculated)" everywhere. A norm cannot see glass, clay, serpentine or
carbonate. With no FeO value, 15% of the iron is taken as ferric (a tool choice).

**D13. Solid solutions use end-member rate constants.** Normative plagioclase uses the rate constants
of the Palandri and Kharaka plagioclase nearest in composition. Olivine uses forsterite, and
clinopyroxene and orthopyroxene use diopside and enstatite. Iron is assumed to stay in secondary
oxides and aluminium in secondary solids, so neither is released to solution.

**D14. Reactivity score is transparent and labelled as a tool choice.** score = 100 x (0.6 x (M + G)
+ 0.4 x S). The weights, the ends of the rate scale and of the size scale, and the glass factor are
choices, not published values. They are constants at the top of `reactivity.py`, printed in the app
and listed in `data/SOURCES.md`. The case study shows where the score misleads (it ranks a 95%
olivine rock above a 49% wollastonite product).

**D15. Glass counts in the score but is not simulated.** No rate law for basaltic glass could be
fetched, so none was written. The simulator has no glass phase. The score takes a glass content from
the user and applies a tool-chosen factor of 0.75.

**D16. Gy's formula from Minnitt et al. (2007).** Fully liberated grains are the default (liberation
factor 1), which gives the largest and therefore the cautious sample mass. At least 30 increments is
the default, from ITRC (2020), which was read only as a search excerpt.

**D17. Traceability stays simple.** Sample IDs are SITE-STOCKPILE-YYYYMMDD-NNN. The chain of custody
is a table with ordered stages (stockpile, sample, lab, result, field batch) that exports to CSV.
QR labels are an A4 sheet as PNG or PDF. Nothing is stored on a server. The tool records custody; it
does not prove it.

## Simulator

**D18. PHREEQC through phreeqpython.** It installed and ran, so the Reaktoro fallback was not
needed and **was not implemented**. If phreeqpython cannot be imported the simulator raises a clear
error instead of switching engine.

**D19. No hand-written thermodynamic data.** The bundled `phreeqc.dat` has no forsterite, diopside or
wollastonite. Instead of typing solubility constants from memory, each mineral dissolves through a
KINETICS block with its oxide stoichiometry and **no affinity term**. Dissolution therefore does not
slow down near equilibrium, which overstates release in concentrated water. Amorphous silica from
the database is allowed to precipitate.

**D20. Surface area is geometric.** Smooth spheres of one diameter, 6 / (density x diameter), with a
shrinking-sphere correction. No roughness factor and no size distribution. BET areas are higher.

**D21. Open to soil air at fixed CO2.** The water stays in equilibrium with a fixed CO2 pressure. CO2
uptake is the rise in dissolved inorganic carbon.

**D22. Starting pH by adding strong acid or base.** If the chosen soil water pH is below the pH of
water with CO2 alone, the gap is closed with chloride (a strong acid). If above, with sodium. This is
how non-carbonic acid enters the model.

**D23. No soil buffering (no pH-stat mode).** A mode that holds the pH at the soil value was
considered and left out for time. The model therefore understates the carbon penalty of acid soils.
The case study shows the sensitivity to starting pH and says this plainly. (The batch simulator
still has no buffering; the soil column added later has it, as exchangeable aluminium, D39.)

**D24. Carbonate minerals in the rock are not dissolved, and calcite is not allowed to form.** The
calcite saturation index is reported and the app warns when it goes above zero.

**D25. The list of what is not modelled is part of the output.** Thirteen soil processes are printed
with every run. The next-step note points to SCEPTER and MIN3P; neither licence was confirmed.

## Case study

**D26. Scenario values are design values.** Soil pH, temperature and evapotranspiration for an
Azorean Andosol were not found in an open source during the build. The scenario uses the ranges given
in the brief and labels them as design values. The only island-specific number is a rainfall range
from an encyclopedia entry, flagged as a weak source.

**D27. Same particle size for all three rocks.** The comparison is about the rock, not the mill. The
wollastonite product is much finer in its source paper; that is noted but not used.

**D28. Ranges from the corners of the scenario box.** Sixteen runs per rock (two values each of pH,
CO2, water and particle size) plus the base case. Results are reported as base value and range.

**D29. The illustrative accessory phase.** The sample mass for trace metals uses an invented 1% phase
of density 4.5 g/cm3, marked as an illustration in the notebook, the figure and the text.

## App and report

**D30. The app is one file and keeps no data.** State lives in the browser session.

**D31. The dev server was started by hand, not through an editor launch file.** The session that
built this was opened in a different repository that must not be touched, so the app was run from
this folder directly.

**D32. reportlab below 5 on Python 3.9.** reportlab 5 needs Python 3.10. The dependency is pinned by
Python version in `pyproject.toml`.

**D33. Two licence files.** `LICENSE` is the plain MIT text so that hosting sites recognise it.
`LICENSE-docs.md` states CC BY 4.0 for the documentation.

**D34. `requirements.txt` holds `-e .`** so that Streamlit Community Cloud installs the package from
the repository. This was **not tested**: nothing was deployed.

**D35. Checked in a clean environment.** The build environment also held tools used only to read
sources. To make sure the repository stands on its own, it was copied without its environment, a new
virtual environment was made, `pip install -e ".[dev]"` was run, and the tests and the notebook were
run there. `nbconvert` was added to the dev extras because the documented notebook command needs it.

**D36. One file was written outside this folder during the build, and removed.** An early notebook run
registered a Jupyter kernel for the user account (`~/Library/Jupyter/kernels/python3`), pointing at
this project's environment. The folder `~/Library/Jupyter` did not exist before that command (it was
created in the same second), so the kernel folder and its two empty parent folders were removed. The
notebook does not need it.

**D37. Case study length.** The brief asked for 2 to 4 pages. The text is about 2,400 words including
its tables, which is at or just over the upper end. The base case time series figure is linked rather
than embedded to keep it shorter.

**D38. Published as a branch of an existing repository, by the owner's decision.** After the build the
owner chose to publish RockCheck as the branch `rockcheck` of one of their existing public GitHub
repositories, rather than as a new repository. The branch has its own history, unrelated to that
repository's main branch, and shares no files with it. Before the push the committed tree and commit
message were checked with that repository's confidentiality scan, and GitHub's visibility setting was
read and matched the owner's decision on record.

**D39. A soil column inside RockCheck, built on PHREEQC TRANSPORT.** The owner asked why RockCheck
had no depth pictures like those of the research models, and to look at SCEPTER and MIN3P. The
batch simulator cannot say where the released cations go, which is the main question for an
Andosol. A one-dimensional column in PHREEQC answers it with the engine already in use, so it needs
no new dependency, runs in seconds, and shows its input file. It adds water flow, dispersion and a
cation exchanger in every layer, with exchangeable aluminium set by gibbsite solubility as the
soil's acid reserve. It is run with and without rock, as a field trial would be. Choices made: a
fixed CEC (no pH-dependent charge); background soil water balanced on chloride, because balancing
on sodium failed to converge when the needed sodium was close to zero; PHREEQC's default
Runge-Kutta integrator for the rock kinetics, which gave the same result to six figures as CVODE in
a quarter of the time. A test checks that the cation budget closes within 2%.

**D40. SCEPTER and MIN3P were looked at, not installed.** SCEPTER's source is public under the GNU
GPL v3 at a new address (the one in its paper no longer resolves). Building it needs a Fortran
compiler and OpenBLAS, which are not on this machine, and its makefile has to be edited. Installing
them through Homebrew is the owner's call, so it was left as a suggestion. MIN3P's executable is sent
after a request form that asks for the requester's own details; only the owner can fill it in.
`docs/models.md` records what each code does, how to get it and how to start. Because SCEPTER is
GPL, none of its code may be copied into RockCheck, which is MIT; calling it as a separate program
would be fine.

**D41. The case study grew.** The soil column section adds about 600 words and three figures. With
it the case study is beyond the 4 pages of the brief. The column result changes the main message for
acid soils, so it was kept.

## Not done

- **Not deployed.** The code is committed and pushed as a branch (D38). Nothing was deployed to
  Streamlit Community Cloud or anywhere else.
- **Reaktoro fallback**: not implemented (D18).
- **Secondary clays, carbonate precipitation, pH-dependent charge, gas transport, plants**: not
  modelled. Soil buffering, cation exchange and transport are in the soil column only (D39).
- **SCEPTER and MIN3P**: described, not installed or run (D40).
- **Basaltic glass kinetics**: not included (D15).
- **A second independent PTE framework**: not included (D8).
- **Particle size distribution in the simulator**: one diameter only (D20). The score accepts d50 and
  d90 or a full distribution.
- **Deployment test**: the app was run and tested locally only.
- **LinkedIn address**: not known. The README has a marked placeholder.
- **Five reuse terms are unconfirmed** (EU legal texts, the SAIMM paper, the FAO notes, ITRC, CIAAW).
  See `data/SOURCES.md`, section 8.
