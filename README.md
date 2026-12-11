# RockCheck

An open feedstock checker and weathering simulator for enhanced rock weathering.
Give it a rock analysis and it tells you what the rock could capture at most, what it carries, how fast it is likely to react, how much to sample, and what a simple geochemical model says it does in soil water.

![A tour of the six tabs of the RockCheck app](docs/screenshots/rockcheck_tour.gif)

RockCheck is a screening tool. Every CO2 figure it prints is a theoretical or simulated **upper
bound**. Nothing it produces is a measured or verified carbon removal.

## Quick start

```bash
git clone <repository address>
cd rockcheck
python -m venv .venv
source .venv/bin/activate
pip install -e .
streamlit run app/streamlit_app.py
```

Python 3.9 or newer. To run the tests and the case study notebook as well:

```bash
pip install -e ".[dev]"
pytest
jupyter nbconvert --to notebook --execute --inplace research/case-study-volcanic-soils/notebook.ipynb
```

Use it from Python:

```python
import rockcheck
from rockcheck import pte, sampling
from rockcheck.co2_potential import co2_potential

rock = rockcheck.get_feedstock("basalt_bhvo2")
print(co2_potential(rock["oxides"]).t_co2_per_t_rock)      # 0.374 t CO2 per t rock, an upper bound
print(pte.screen(rock["traces"]).overall)                  # fail (Ni is above the limit)
print(sampling.gy_sample_mass(5.0, 0.05, fraction_of_interest=0.01, density_of_interest=4.5).min_sample_mass_g)
```

## What is in the app

| Tab | What it does |
|---|---|
| **Feedstock check** | Theoretical CO2 potential, trace metal screen, hazard flags, mineralogy and a reactivity score |
| **Sampling** | Minimum sample mass and number of increments from Gy's formula |
| **Traceability** | Sample IDs, a chain of custody table that exports to CSV, and a sheet of QR labels |
| **Weathering simulator** | Batch dissolution in PHREEQC: Ca, Mg, alkalinity, pH, DIC and CO2 uptake over time |
| **Soil column** | The rock in a 50 cm soil column with water flow and cation exchange: depth by time heat maps and a budget of where the released cations went |
| **Compare** | Several feedstocks side by side |
| **Report** | One PDF in the order a registry reviewer reads |

Each result has a small expandable box under it with the assumptions behind it. Screenshots of every
tab are in [`docs/screenshots/`](docs/screenshots/).

The library holds four published analyses: two USGS basalt reference materials, one USGS dunite
reference material and one commercial wollastonite product from an open-access paper. You can also
enter your own analysis in the sidebar.

## Method, module by module

Full citations, addresses and reuse terms for every number are in [`data/SOURCES.md`](data/SOURCES.md).
The choices made along the way are in [`DECISIONS.md`](DECISIONS.md).

### `co2_potential.py`: theoretical CO2 uptake

A Renforth-type calculation from the oxide chemistry (Renforth 2019):

- **Bicarbonate pathway** (enhanced weathering): up to 2 mol CO2 per mol of CaO, MgO, Na2O and K2O.
- **Carbonate pathway** (mineral carbonation): 1 mol CO2 per mol of CaO and MgO.
- Optional: subtract the carbon already in the rock as carbonate; apply sulfur and phosphorus
  corrections; change the mol CO2 per mol factor (Renforth used 1.5 for seawater chemistry).

The result is an upper bound: it assumes every cation is released and stays balanced by carbon.

### `pte.py`: potentially toxic elements

Screens Ni, Cr, Co, As, Cd, Pb, Cu, Zn and Hg against the limits in `data/pte_limits.csv`, which hold
two product categories of the EU Fertilising Products Regulation (EU) 2019/1009. Each element gets one
of six words: **pass**, **warn** (from 75% of the limit), **fail**, **needs speciation** (total
chromium against a hexavalent chromium limit), **not reported** or **no limit**. A missing value is
never a pass.

It also raises three flags that chemistry alone cannot settle: ultramafic chemistry (possible
asbestiform minerals), crystalline silica (respirable dust), and the labelling rule for total
chromium.

### `norm.py` and `minerals.py`: mineralogy

Rate constants belong to minerals, not to oxides. If you have XRD phases, enter them. If you do not,
RockCheck calculates a simplified CIPW norm from the chemistry and labels it "normative
(calculated)". A norm is bookkeeping. It cannot see glass, clay or serpentine.

### `reactivity.py`: reactivity score

```
score = 100 x (0.6 x (M + G) + 0.4 x S)
```

- **M**: each mineral's mass fraction times a rate factor between 0 and 1, taken from its laboratory
  dissolution rate at pH 5.5 and 25 °C (Palandri and Kharaka 2004) on a log scale from 10^-13 to
  10^-8 mol/m2/s.
- **G**: glass mass fraction times 0.75.
- **S**: particle size, from 0 at 1,000 µm to 1 at 10 µm, linear in the log of the diameter. Takes a
  d50, a d50 and d90, or a full size distribution.

The weights and scale ends are choices made in this tool, shown in the app. The score ranks rocks. It
is not a rate and has not been calibrated against field data. The case study shows a case where it
misleads.

### `sampling.py`: sample mass

Gy's formula for the fundamental sampling error, as set out by Minnitt, Rice and Spangenberg (2007):

```
relative variance = K x d^3 / Ms,   K = c x l x f x g
```

Inputs: top particle size, target relative error, and either a sampling constant K or a description
of the constituent (its mass fraction and density). Outputs: minimum sample mass, number of
increments (30 by default) and mass per increment, with a note on segregation.

### `traceability.py`: sample IDs and chain of custody

Sample IDs of the form `SITE-STOCKPILE-YYYYMMDD-NNN`. A chain of custody table with one row per
hand-over through the stages stockpile, sample, lab, result and field batch, exported as CSV. QR
labels as an A4 sheet, PNG or PDF.

### `simulate.py`: weathering simulator

PHREEQC, run through `phreeqpython` with the `phreeqc.dat` database.

- One kilogram of soil water, open to soil air at a fixed CO2 pressure (400 to 50,000 µatm).
- Each mineral dissolves by the three-mechanism rate law of Palandri and Kharaka (2004), corrected
  for temperature, on a geometric surface area that comes from the particle diameter and shrinks as
  the grain shrinks.
- Inputs: feedstock, application rate, particle size, soil water pH, soil CO2, temperature, water to
  rock ratio and duration.
- Outputs over time: Ca, Mg, alkalinity, pH, dissolved inorganic carbon, and the CO2 taken up as
  alkalinity, which is an upper bound before any losses.

Not modelled, and printed with every run: cation sorption on exchange sites, secondary clays, oxides
and carbonates, plant uptake, acids other than carbonic acid produced during the run, water flow,
losses downstream, soil pH buffering, surface ageing, a particle size distribution, volcanic glass,
slowing near equilibrium, aluminium and iron chemistry, and seasonal change.

### `column.py`: soil column

The same rock and rate laws in a one-dimensional column of soil (PHREEQC TRANSPORT): 20 layers to
50 cm, rock mixed into the top 10 cm, the year's drainage passing down in equal pulses with
dispersion between layers. Every layer holds an exchanger sized from the cation exchange capacity,
bulk density and water content, which starts in equilibrium with the soil water and so holds some
aluminium (set by gibbsite solubility). Gibbsite and amorphous silica may precipitate. A control
column without rock runs alongside, and the results are differences between the two.

- Outputs for every layer and pulse: pH, alkalinity, DIC, cations, exchangeable Ca, Mg and Al, and
  rock dissolved. The app and case study draw them as depth by time heat maps.
- A budget of the base cation charge the rock released: held on the exchanger, in the soil water, or
  drained out of the base. A test checks that the three add up to the release within 2%.
- Design values, shown with every run: CEC 15 cmol(+)/kg, water content 0.5, background soil water.
  Bulk density 0.8 g/cm3 follows FAO's description of Andosols. Exchange and gibbsite constants come
  from `phreeqc.dat`.

Not modelled: pH-dependent charge, unsaturated and preferential flow, gas transport (soil CO2 is
fixed), plants, seasons, clays, carbonate precipitation, iron and surface complexation.

**Research models.** [`docs/models.md`](docs/models.md) sets out the ladder from stoichiometry to
research reactive transport codes, and how to get access to two of them: SCEPTER (source public under
the GNU GPL v3) and MIN3P (executable sent on request).

### `report.py`: PDF report

One click, eight sections in reviewer order: identity, chemistry, mineralogy, particle size,
potentially toxic elements, CO2 potential, sampling and chain of custody, limitations. Assumptions are
printed under each section.

## Case study

**[Which feedstock for a high-rainfall volcanic soil? A first-pass comparison of basalt, wollastonite
and dunite.](research/case-study-volcanic-soils/README.md)**

A desk study that runs the whole toolkit on three published rocks for a generic acidic Andosol. The
[notebook](research/case-study-volcanic-soils/notebook.ipynb) reproduces every figure and table from
scratch.

The short version: the rock with the highest potential on paper (dunite) is not the fastest, and it
fails the nickel limit by a factor of 24. The fastest (a wollastonite product) is a small industrial
mineral. The local basalt is abundant and slow: under 1% of its potential in the first simulated
year. At the acid end of the scenario, part of the weathering is done by acids other than carbonic
acid and captures no carbon. And in a soil column at pH 4.6, the cations every rock releases in two
years go to replacing aluminium on the exchange sites: almost no alkalinity drains out.

## Limitations

- **Screening only.** RockCheck helps decide which rocks deserve laboratory work. It does not replace
  that work, and it is not a monitoring, reporting and verification method.
- **Upper bounds.** The CO2 potential is stoichiometry. The simulator is a closed beaker at laboratory
  rates with no soil in it. Real uptake is lower and slower.
- **A simple soil.** Only the soil column has water flow, cation exchange and aluminium buffering, and
  its soil is sized by design values. Neither model has biology, clays or seasons.
- **No glass kinetics.** A rate law for basaltic glass could not be fetched, so none is included.
- **Normative mineralogy is not measured mineralogy.**
- **Limits are a yardstick, not legal advice.** The trace metal limits come from one EU regulation,
  read in its original version. Which rules apply to a given rock in a given country is a separate
  question.
- **The reactivity score is a tool choice**, not a published or calibrated index.
- **Four library rocks.** They are single published analyses, not rock types.
- **Some sources were read only in part**, and five reuse terms are unconfirmed. Both lists are in
  [`data/SOURCES.md`](data/SOURCES.md).

## Repository layout

```
rockcheck/     the Python package
app/           the Streamlit app
data/          public data files and SOURCES.md
research/      the case study: text, notebook, figures, results
tests/         unit tests, including hand-checked CO2 potential and Gy calculations
docs/          models.md (from this tool to research models) and screenshots
```

## References

- Kanzaki, Y., Zhang, S., Planavsky, N. J. and Reinhard, C. T. (2022). Soil Cycles of Elements simulator for Predicting TERrestrial regulation of greenhouse gases: SCEPTER v0.9. Geoscientific Model Development 15:4959.
- Minnitt, R. C. A., Rice, P. M. and Spangenberg, C. (2007). Part 1: Understanding the components of the fundamental sampling error: a key to good sampling practice. Journal of the Southern African Institute of Mining and Metallurgy 107:505-511.
- Palandri, J. L. and Kharaka, Y. K. (2004). A compilation of rate parameters of water-mineral interaction kinetics for application to geochemical modeling. U.S. Geological Survey Open File Report 2004-1068.
- Regulation (EU) 2019/1009 of the European Parliament and of the Council of 5 June 2019 laying down rules on the making available on the market of EU fertilising products. OJ L 170, 25.6.2019.
- Renforth, P. (2019). The negative emission potential of alkaline materials. Nature Communications 10:1401.
- PHREEQC is a program of the U.S. Geological Survey. RockCheck runs it through the `phreeqpython` package.

The data sources for the feedstock library and the case study are listed in
[`data/SOURCES.md`](data/SOURCES.md).

## Licence

Code: MIT, see [`LICENSE`](LICENSE). Documentation, figures and case study text: CC BY 4.0, see
[`LICENSE-docs.md`](LICENSE-docs.md). Values in `data/` remain under the terms of their sources.

## Built by

**Aswin Raj Sivaprakash**

LinkedIn: `<<< PLACEHOLDER: add your LinkedIn address here before publishing >>>`
