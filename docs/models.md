# Models for weathering in soil: what RockCheck uses and where to go next

RockCheck is a screening tool. This page sets out the ladder of models from the simplest to the
research codes, what each rung can and cannot tell you, and how to get access to the two research
codes most used for enhanced weathering in soils, SCEPTER and MIN3P. Facts about those two codes come
from their own pages, read on 11 December 2026 (see `data/SOURCES.md`).

## The ladder

| Rung | Question it answers | In RockCheck | What it cannot see |
|---|---|---|---|
| 1. Stoichiometry | How much CO2 could this rock ever capture? | Feedstock check tab, `co2_potential.py` | Time, soil, losses |
| 2. Batch kinetics | How fast does it release cations into soil water? | Weathering simulator tab, `simulate.py` | Where the cations go |
| 3. Soil column | Where do the cations and alkalinity go, with depth and time? | Soil column tab, `column.py` | Gas transport, variable charge, plants, seasons |
| 4. Research reactive transport | The same, with the soil processes that matter, calibrated to data | Not in RockCheck: SCEPTER, MIN3P | Only what the data cannot constrain |
| 5. Field and mesocosm data | What actually happened | Sampling and Traceability tabs plan it | Nothing a model replaces |

Each rung keeps the one below honest. The case study shows why: the wollastonite product ranks below
dunite on paper (rung 1), far above it in the beaker (rung 2), and in an acid column (rung 3) neither
gets any alkalinity out of the soil in two years.

## Rung 3 in RockCheck: the soil column

`rockcheck/column.py` builds a PHREEQC input with the TRANSPORT keyword: a stack of cells, each with
one kilogram of pore water, that water moves down through in equal pulses, with dispersion between
cells. Each cell has:

- the soil water, in equilibrium with soil air at a fixed CO2 level;
- an exchanger (X-) sized from CEC, bulk density and water content, that starts in equilibrium with
  the soil water and so holds Ca, Mg, Na, K and some Al;
- gibbsite and amorphous silica, which may precipitate;
- in the top layers only, the rock, dissolving with the same rate laws as the batch simulator.

A second run without rock is the control. The budget splits the cation charge the rock released into
what is held on the exchanger, what is in the soil water and what drained out of the base, and checks
that the three add up. The output is one row per cell per pulse, which the app and the case study
draw as depth against time heat maps.

What to try in the app: run the same rock at soil water pH 5.5 and then 4.6, and watch the third and
fourth heat maps. At the lower pH the rock first replaces aluminium on the exchanger, and a front of
neutralised soil moves down; almost no alkalinity drains in that time.

## Rung 4: SCEPTER

**What it is.** SCEPTER (Soil Cycles of Elements simulator for Predicting TERrestrial regulation of
greenhouse gases) is a one-dimensional reactive transport model built for enhanced weathering in
managed soils (Kanzaki et al. 2022, Geoscientific Model Development 15:4959). Its paper lists four aims:
mechanistic weathering with dissolution and precipitation of minerals, advection and diffusion of
dissolved species and diffusion of gases; adding solids such as organic matter and crushed rock at the
surface; soil mixing by fauna and by tilling; and mineral surface area from particle size
distributions with a shrinking core.

**What it adds over RockCheck's column.** Gas transport (soil CO2 is calculated, not fixed), a water
saturation profile with a water table, mixing and tilling, particle size distributions, organic
matter, and a set of benchmarks.

**Access and licence.** The Fortran source (`scepter.f90`), Python driver scripts and makefiles are
public at https://github.com/ese-laboratory/SCEPTER under the GNU General Public License v3. The
address given in the paper, github.com/lithos-erw/SCEPTER, no longer resolves; the paper also archives
the code on Zenodo (doi:10.5281/zenodo.5835413). The repository readme says that outside joint
collaborations there is no support for download, setup, development or application.

**What it needs to run.** A Fortran compiler (the makefiles use `gfortran`, or `ifort`), the OpenBLAS
library (`-lopenblas`) and Python 3 for the driver scripts. The default makefile points at include
folders on its authors' machines, so it has to be edited before it builds. The readme lists three
benchmarks with their own makefiles: soil hydrology (`makefile_RE`, which needs a second repository),
cation exchange (`makefile_ex11` with `test_phreeqc_ex11.py`, which, as its name says, is checked
against PHREEQC) and acid rock drainage (`makefile_AMD`). The cation exchange benchmark is the natural
first run after RockCheck's column, because both are built on the same idea.

**Licence consequence for RockCheck.** RockCheck is MIT. It may call a separately installed SCEPTER as
an external program, but SCEPTER's GPL code must not be copied into the RockCheck package.

**Suggested first steps on a Mac** (not run for this project):

```bash
brew install gcc openblas
git clone https://github.com/ese-laboratory/SCEPTER.git
cd SCEPTER
make --file=makefile_ex11 clean
make --file=makefile_ex11
```

Then edit `outdir` in `test_phreeqc_ex11.py`, set `runtype = 'init'`, run it with `python3`, set
`runtype = 'rstrt'` and run it again, as the readme describes. If the build cannot find OpenBLAS, add
its Homebrew folders to `LDFLAGS` and `INC` in the makefile.

## Rung 4: MIN3P

**What it is.** MIN3P is a general-purpose flow and reactive transport code for variably saturated
porous media, in up to three dimensions, first written by U. Mayer at the University of Waterloo in
1999 and developed since at the University of British Columbia. Its website lists advective-diffusive
transport in water, diffusive transport in gas, aqueous complexation, gas partitioning, redox, ion
exchange, surface complexation and kinetically controlled dissolution and precipitation, with the
reaction network defined through a database. Later versions added multicomponent gas transport,
density coupling, Pitzer activity corrections, multisite ion exchange, parallel and unstructured-mesh
versions (MIN3P-HPC, 2018) and a dynamic root architecture model (2019).

**What it adds over RockCheck's column.** Variably saturated flow in 1, 2 or 3 dimensions, gas
transport, surface complexation (relevant to the allophane and oxide surfaces that FAO describes in
Andosols), an energy balance and roots.

**Access and licence.** The source code is not public. The website offers a download link, sent after
a request form, containing the executable for Linux, Windows or OS X, examples and the user manual;
the form asks about prior experience with reactive transport modelling. General enquiries go to
Prof. Uli Mayer at the University of British Columbia. The licence terms are not on the website; read
them in the download before using MIN3P for anything published.

**How to start.** Fill in the form at https://www.min3p.com/contact-us yourself (it asks for your own
details). When the package arrives, run the verification examples it ships with before building a
model of your own.

## Which to learn first

1. RockCheck's column: change one input at a time and see what moves. It runs in seconds.
2. PHREEQC itself: the TRANSPORT and EXCHANGE keywords are what the column uses; the PHREEQC input
   file for every run is shown in the app.
3. SCEPTER's cation exchange benchmark: the same physics in a research code, then its basalt examples.
4. MIN3P: when the question needs unsaturated flow, more than one dimension or surface complexation.

None of these replaces field data. A model that is not calibrated to measurements from the site is a
hypothesis about the site.
