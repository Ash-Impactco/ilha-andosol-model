# Which feedstock for a high-rainfall volcanic soil?

**A first-pass comparison of basalt, wollastonite and dunite.**

Aswin Raj Sivaprakash, December 2026. Text and figures: CC BY 4.0. Code: MIT.

This is a desk study built on published rock analyses, published rate constants and a simple
geochemical model. It holds no field data and no site, quarry or company data. Every CO2 figure is a
theoretical or simulated upper bound, not a measured or verified removal. [`notebook.ipynb`](notebook.ipynb)
reproduces every figure and table; the numbers quoted below are read from [`results/`](results/).

## The question

Enhanced rock weathering spreads crushed silicate rock on farmland. As the rock dissolves it releases
calcium and magnesium, and their charge is balanced by bicarbonate formed from CO2 in the soil air. A
wet volcanic island looks like a good place for it: plenty of water, plenty of basalt. But its soils
are acidic Andosols, which changes how much carbon is captured and how hard it is to measure. Which
rock would you screen first: the local basalt, a fast wollastonite, or a magnesium-rich dunite?

## Scenario and feedstocks

A generic acidic Andosol. These are design values for the exercise, not measurements from a site.

| Quantity | Base (range) | Status |
|---|---|---|
| Soil water pH at the start | 5.5 (5.2 to 5.8) | Design value, not sourced for any island. FAO notes that allophane is stable above about pH 5 and Al-humus complexes prevail in more acid Andosols [9]. |
| Soil air CO2 | 4,000 µatm (2,000 to 8,000) | Design value. Soil CO2 is "normally considerably higher than ambient atmospheric values" [8]. |
| Temperature | 15 °C | Design value, not sourced. |
| Rainfall | 2,000 mm/yr (1,500 to 2,500) | Design value. For scale, Azores rainfall is reported from 700 mm to above 5,000 mm depending on island and altitude [13], a weak source. |
| Water passing the rock | 1,500 mm/yr (1,000 to 2,000) | Assumption: rainfall minus 500 mm of evapotranspiration, not sourced. |
| Application rate, particle diameter | 20 t/ha, 50 µm (20 to 100) | Assumptions. The same particle size for all three rocks. |

| | Basalt | Wollastonite product | Dunite |
|---|---|---|---|
| Public source | USGS reference material BHVO-2 [1] | A commercial skarn product from an open-access microplot study [3] | USGS reference material DTS-1 [2] |
| CaO / MgO (wt%) | 11.4 / 7.3 | 29.8 / 4.6 | 0.2 / 49.6 |
| Mineralogy used | Calculated norm: plagioclase 44%, clinopyroxene 24%, orthopyroxene 18% | Measured XRD [3]: wollastonite 49.0%, diopside 20.4%, calcite 3.8%, rest unspecified | Calculated norm: olivine 95% |

The two reference materials have no published mineral analysis, so their mineralogy is a **norm**:
bookkeeping that turns chemistry into ideal minerals and cannot see glass or alteration. The
wollastonite is a mined product that is about half wollastonite.

## Method in brief

1. **Theoretical CO2 potential** from the oxides, after Renforth [4]: 2 mol CO2 per mol of CaO, MgO,
   Na2O and K2O (bicarbonate) or 1 mol per mol of CaO and MgO (carbonate), less carbonate already in
   the rock.
2. **Trace metal screen** against the EU limits for an inorganic soil improver [5].
3. **Reactivity score** (0 to 100) from laboratory dissolution rates [6] and particle size. Its
   weights are choices made in the tool.
4. **Weathering simulation** in PHREEQC: one kilogram of water open to soil air at fixed CO2, each
   mineral dissolving at its laboratory rate [6] on a geometric surface area. Sixteen runs per rock
   cover the corners of the scenario, plus a base run.
5. **Sample mass** from Gy's formula [7].
6. **Soil column** in PHREEQC: the same rocks in a 50 cm column of 20 layers that the drainage passes
   through, with cation exchange in every layer, run with and without rock for two years at soil
   water pH 5.5 and 4.6. Details below.

## Results

Base case, with the range over the scenario in brackets (`results/summary.csv`).

| | Basalt | Wollastonite product | Dunite |
|---|---|---|---|
| CO2 potential, bicarbonate / carbonate (t CO2/t, upper bound) | 0.37 / 0.17 | 0.57 / 0.27 | 1.09 / 0.54 |
| Reactivity score at 50 µm (100 to 20 µm) | 48 (42 to 56) | 62 (56 to 70) | 68 (62 to 76) |
| Trace metal screen | **Fail**: Ni 120 mg/kg, limit 100. Cr needs a Cr(VI) test. As, Hg not reported. | **Cannot be screened**: no trace metals in the source. | **Fail**: Ni 2,360 mg/kg, limit 100. Cr 3,990 mg/kg needs a Cr(VI) test. Hg not reported. |
| Other flags raised | Crystalline silica (normative quartz 1.3%). Total Cr above 200 mg/kg: labelling duty [5]. | None. That is an absence of data, not a clearance. | Ultramafic: test for asbestiform minerals. Total Cr above 200 mg/kg: labelling duty [5]. |
| Simulated alkalinity at 1 month (meq/kg water) | 0.022 (0.0007 to 0.095) | 0.71 (0.28 to 2.2) | 0.070 (0.023 to 0.24) |
| at 6 months | 0.035 (0.007 to 0.13) | 2.6 (1.1 to 7.7) | 0.23 (0.089 to 0.72) |
| at 12 months | 0.048 (0.013 to 0.18) | 4.2 (1.8 to 12) | 0.37 (0.15 to 1.2) |
| Simulated CO2 uptake at 12 months (kg CO2/t, before losses) | 0.9 (0.4 to 2.6) | 135 (66 to 278) | 11 (5 to 30) |
| Share of the bicarbonate potential reached | 0.2% (0.1 to 0.7%) | 24% (11 to 49%) | 1.0% (0.5 to 2.7%) |
| Sample mass, 5% relative error, 5 mm top size: main mineral / a 1% accessory phase | 22 g / 2.8 kg | 19 g / 2.8 kg | 0.9 g / 2.8 kg |

![CO2 potential and reactivity score](figures/fig1_potential_and_reactivity.png)

*Figure 1. Theoretical CO2 potential, and reactivity score at 50 µm with bars for 100 and 20 µm.*

![Ranges at 1, 6 and 12 months](figures/fig3_milestone_ranges.png)

*Figure 2. Simulated alkalinity and CO2 uptake. Boxes span the 16 scenario corners; the thick line is
the base case. Log scale. The base case time series is in `figures/fig2_base_case_timeseries.png`.*

![Carbon efficiency against starting pH](figures/fig4_ph_sensitivity.png)

*Figure 3. Moles of CO2 taken up per equivalent of cation charge released after 12 months, against
starting pH, at 2,000 µatm CO2. The grey line is the pH of water holding CO2 only (5.23, calculated).*

![Gy sample mass](figures/fig5_sample_mass.png)

*Figure 4. Minimum sample mass for a 5% relative fundamental sampling error.*

**The paper ranking and the kinetic ranking differ.** Dunite holds three times the potential of
basalt and twice that of the wollastonite product. In the simulation the wollastonite product takes
up about 12 times more CO2 in the first year than dunite and about 150 times more than basalt. A
potential says how much a rock could ever capture, not when.

**The score and the simulation disagree about dunite.** The score puts dunite (68) above the
wollastonite product (62); the simulation puts the wollastonite an order of magnitude ahead. The score
compares rates on a log scale but counts purity linearly, so a 95% olivine rock outscores a 49%
wollastonite product. It sorts a long list quickly. It is not a rate.

**Basalt is slow, and the model may be missing part of it.** Real basalt can contain glass, and
published models give basaltic glass its own rate law [14]. That law could not be fetched, so glass is
left out. How much a glassy basalt would differ is not known from this study.

**Wollastonite reaches calcite saturation.** After 12 months the water is supersaturated with calcite
in 13 of the 17 wollastonite runs, including the base case. The saturation index peaks at 1.6 where
the rock is finest, the water least and the soil CO2 lowest. The model does not let calcite form. In a
soil some calcium would precipitate as carbonate, which holds one CO2 per calcium rather than two.

**Both rocks with a trace metal analysis fail on nickel.** At 20 t/ha the basalt adds about 2.4 kg of
nickel per hectare and the dunite about 47 kg (calculated). The basalt is just over the limit and
another basalt may pass. The dunite is over by a factor of 24. "Not reported" for the wollastonite is
not a pass.

**Sample mass is set by the minor phases.** Tens of grams fix the main mineral at 5 mm top size. A
dense accessory phase at 1% of the mass, the kind of grain that often carries nickel and chromium,
needs 2.8 kg at 5 mm and about 178 kg at 20 mm (the phase is an illustration, not data). Crush before
you split, and size the primary sample for the trace metals.

### Where the alkalinity goes: a soil column

The batch runs say how fast each rock releases cations. They cannot say where the cations go. So the
same rocks were put into a 50 cm soil column of 20 layers (`rockcheck.column`, PHREEQC TRANSPORT).
The rock is mixed into the top 10 cm at 20 t/ha. The scenario's 1,500 mm of drainage passes down each
year. Every layer holds exchange sites, the soil's cation exchange capacity (CEC): 15 cmol(+)/kg at
a bulk density of 0.8 g/cm3 and a water content of 0.5. The bulk density follows FAO's "typically
less than 0.9" [9]; the CEC and water content are design values. The exchanger starts in equilibrium
with the soil water, whose aluminium is set by gibbsite solubility. A control column without rock
runs alongside, and every result below is treated minus control (`results/column_budget.csv`).

| Two years, 20 t/ha | Charge released by the rock (keq/ha) | Held on the exchanger | Drained out of the base | Extra DIC drained (t CO2/ha) |
|---|---|---|---|---|
| Basalt, pH 5.5 | 0.9 | 96% | 0.1% | 0.000 |
| Wollastonite product, pH 5.5 | 108 | 2% | 93% | 4.37 |
| Dunite, pH 5.5 | 10 | 16% | 77% | 0.34 |
| Basalt, pH 4.6 | 3.0 | 99.6% | 0.3% | 0.000 |
| Wollastonite product, pH 4.6 | 138 | 99% | 0.05% | 0.000 |
| Dunite, pH 4.6 | 51 | 100% | 0% | 0.000 |

The rest is in the soil water. The budget closes to within 0.5% in every run.

![Heat maps, wollastonite at pH 5.5](figures/fig6_column_wollastonite_ph55.png)

![Heat maps, wollastonite at pH 4.6](figures/fig7_column_wollastonite_ph46.png)

*Figures 5 and 6. The wollastonite product in the column at soil water pH 5.5 and 4.6: depth against
time. The dashed line is the base of the rock layer.*

![Where the released charge went](figures/fig8_column_budget.png)

*Figure 7. Where the base cation charge released by each rock ended up after two years.*

**In acid soil the rock neutralises the soil before any carbon leaves.** In the control column at pH
4.6, 48% of the exchange sites hold aluminium; at pH 5.5, 0.3% (model output). Cations from the rock
displace that aluminium. It precipitates as gibbsite and releases acid, which uses up the alkalinity.
At pH 4.6 the wollastonite product releases 138 keq/ha in two years and almost none of it drains out.
Figure 6 shows the front of neutralised soil moving down about 12 cm below the rock layer. At pH 5.5
the aluminium store is small (about 1.6 keq/ha over the 50 cm, calculated), so it is used up quickly
and most of the charge drains.

**The basalt does not get through even the small store in two years.** At pH 5.5 it releases 0.9 keq/ha
in two years, less than the 1.6 keq/ha of exchangeable aluminium, and 96% of it stays on the exchanger.
At pH 4.6 the store is about 286 keq/ha (calculated), roughly two centuries of the basalt's two-year
release rate, and the rain keeps adding acid. For a slow rock on an acid Andosol, the drainage water
would show nothing for years. What changes first is the exchange complex.

**These numbers move with the design values.** The size of the aluminium store depends on the CEC,
on the dissolved cations assumed in the soil water and on the database's exchange constants. The
column has no pH-dependent charge, no plants and no seasons. It shows the mechanism and the order of
magnitude, not a prediction for a field.

## Discussion

### Why Andosols complicate measurement

FAO describes the charge of Andosols as "strongly dependent on pH and electrolyte concentration" and
notes that their negative charge "can reach much higher values because of the high contents of soil
organic matter and allophane" [9]. What follows is my reasoning from that, not a cited result.
**Cations are held back**: calcium and magnesium released by the rock go to exchange sites first, so
alkalinity in drainage lags the weathering. Sampling only drainage under-reads early weathering;
measuring only the rock over-reads carbon export. **The store itself moves**: raising the pH with rock
dust creates new exchange sites, so exchangeable cations, pH and CEC have to be measured together,
over time, at field pH. And for basalt on a soil formed from basaltic ash, methods that compare the
feedstock with the soil chemically have little contrast to work with.

### Why a pH below about 5.2 matters

Bicarbonate forms when carbonic acid does the weathering. If a stronger acid does it, cations are
released and no CO2 is captured. Dietzen and Rosing conclude that soils "with a pH below 5.2 may not
be ideal candidates for mineral applications aimed at CO2 uptake, depending on the pCO2" [10].

The simulation shows the mechanism. Water holding only CO2 has a pH of 5.23 at 2,000 µatm, 5.08 at
4,000 and 4.93 at 8,000 µatm (calculated, 15 °C). Water more acid than that must hold another acid.
In Figure 3 the basalt captures 0.80 mol CO2 per equivalent of cations at pH 5.2, 0.69 at pH 5.0 and
0.25 at pH 4.4. Above the line there is no strong acid in the model; the basalt still reaches only
0.90 at pH 5.5 because it releases so few cations that the water's own acidity is a visible share.

The batch model understates the penalty. It holds one small dose of strong acid and never renews it,
so the faster rocks use it up within days and stay near 1. A real acid Andosol has a reserve of
exchangeable acidity that holds the pH down while the rock dissolves. The soil column above adds that
reserve as exchangeable aluminium and renews the acid with every pulse of water, and at pH 4.6 it
holds back nearly everything the rocks release for two years. The scenario range of pH 5.2 to 5.8 sits
on this edge; higher soil CO2 moves the edge down.

### Slow but abundant, fast but limited

The USGS puts world wollastonite production at about 1.1 million tonnes in 2024 and resources above
100 million tonnes [11]. At this product's theoretical potential, a full year of world production
could not exceed about 0.6 million tonnes of CO2 (calculated), and it would have to be shipped in. In
the United States alone, about 6% of 1.5 billion tonnes of crushed stone was traprock [12], the trade
name for basalt and similar dark rock (the source does not define it): about 90 million tonnes a year
(calculated), some 80 times world wollastonite output.

So the first-pass answer is not one rock:

- **Basalt** is the realistic bulk feedstock. The case for it rests on supply and transport, not
  speed. Its first-year signal would be very hard to detect in the drainage of an Andosol.
- **Wollastonite** suits a plot where a signal must be measurable within a season, for example a
  positive control. It is not a rock to scale on.
- **Dunite** should not go forward without a metals and mineralogy clearance that a desk study cannot
  give.

## Limitations

- **A beaker, then a simple column.** The batch runs have no flow and no exchange sites. The column
  adds both, but with a fixed CEC, steady flow, fixed soil CO2, no clays or carbonate precipitation, no
  plants and no seasons. Each tool prints its full list. For a research model see `docs/models.md`.
- **Laboratory rates.** In a cropland mesocosm experiment with dunite, olivine rates derived from
  drainage water were "about 3 orders of magnitude lower than theoretical optimum dissolution rates"
  [15]. Every simulated uptake here is an upper bound for that reason alone.
- **No slowing near equilibrium**, a geometric surface area from one particle diameter, and no glass.
- **Soil buffering is in the column only**, as exchangeable aluminium, sized by design values.
- **Normative mineralogy** for basalt and dunite; a quarter of the wollastonite product unidentified.
- **Scenario values are design values.** Soil pH, temperature and evapotranspiration are unsourced.
- **Three analyses are not three rock types.** Another basalt could pass the nickel limit.
- **The reactivity score is a tool choice**, not calibrated against field data.
- **Two sources were read only in part**: [10] from its abstract, and the 30 increment rule from a
  search excerpt. `data/SOURCES.md` lists how each source was read.

## What a field trial would need to measure

1. **The feedstock as delivered**: major oxides, the nine trace metals with Cr(VI), quantitative XRD
   with glass content, asbestiform screening for ultramafic rock, inorganic carbon, particle size
   distribution and BET surface area, from a documented sampling plan with a chain of custody.
2. **The soil before spreading**: pH, exchangeable cations and acidity, CEC at field pH, allophane and
   Al-humus indicators, organic and inorganic carbon, bulk density, baseline trace metals.
3. **Soil water over time**: alkalinity, DIC, pH, Ca, Mg, Na, K, Si and the strong-acid anions
   (nitrate, sulfate, chloride), in control and treated plots. Without the anions, carbonic and
   non-carbonic weathering cannot be separated.
4. **The water balance**: rainfall, drainage, evapotranspiration. A concentration without a water flux
   is not a carbon flux.
5. **Soil air CO2 and temperature** at the depth of the rock, through the seasons.
6. **The exchange complex**: change in exchangeable Ca and Mg and in CEC.
7. **The solid phase**: loss of feedstock cations, and a check for newly formed carbonate.
8. **Nickel and chromium** in soil, soil water and crop.
9. **Replication and controls**: untreated controls and, ideally, a fast-weathering positive control.
10. **Downstream fate** of the alkalinity between field and sea, none of which is covered here.

## References

Access dates, licences and how each source was read are in [`data/SOURCES.md`](../../data/SOURCES.md).

1. U.S. Geological Survey (2022). Reference material information sheet, BHVO-2, Basalt, Hawaiian Volcano Observatory.
2. U.S. Geological Survey (1995). Certificate of analysis, Dunite, DTS-1.
3. Haque, F., Santos, R. M. and Chiang, Y. W. (2020). Optimizing inorganic carbon sequestration and crop yield with wollastonite soil amendment in a microplot study. Frontiers in Plant Science 11:1012. doi:10.3389/fpls.2020.01012
4. Renforth, P. (2019). The negative emission potential of alkaline materials. Nature Communications 10:1401. doi:10.1038/s41467-019-09475-5
5. Regulation (EU) 2019/1009 of the European Parliament and of the Council of 5 June 2019 laying down rules on the making available on the market of EU fertilising products. OJ L 170, 25.6.2019.
6. Palandri, J. L. and Kharaka, Y. K. (2004). A compilation of rate parameters of water-mineral interaction kinetics for application to geochemical modeling. U.S. Geological Survey Open File Report 2004-1068.
7. Minnitt, R. C. A., Rice, P. M. and Spangenberg, C. (2007). Part 1: Understanding the components of the fundamental sampling error: a key to good sampling practice. Journal of the Southern African Institute of Mining and Metallurgy 107:505-511.
8. Amann, T., Hartmann, J., Hellmann, R., Pedrosa, E. T. and Malik, A. (2022). Enhanced weathering potentials: the role of in situ CO2 and grain size distribution. Frontiers in Climate 4:929268. doi:10.3389/fclim.2022.929268
9. Food and Agriculture Organization of the United Nations. Lecture notes on the major soils of the world, chapter on Andosols. https://www.fao.org/4/y1899e/y1899e06.htm
10. Dietzen, C. and Rosing, M. T. (2023). Quantification of CO2 uptake by enhanced weathering of silicate minerals applied to acidic soils. International Journal of Greenhouse Gas Control 125:103872. doi:10.1016/j.ijggc.2023.103872 (abstract only)
11. U.S. Geological Survey (2025). Mineral Commodity Summaries 2025: Wollastonite.
12. U.S. Geological Survey (2025). Mineral Commodity Summaries 2025: Stone (crushed).
13. Wikipedia, "Azores", section on climate (CC BY-SA 4.0), read 10 December 2026.
14. Lewis, A. L., Sarkar, B., Wade, P. et al. (2021). Effects of mineralogy, chemistry and physical properties of basalts on carbon capture potential and plant-nutrient element release via enhanced weathering. Applied Geochemistry 132:105023.
15. Amann, T., Hartmann, J., Struyf, E., de Oliveira Garcia, W., Fischer, E. K., Janssens, I., Meire, P. and Schoelynck, J. (2020). Enhanced weathering and related element fluxes: a cropland mesocosm approach. Biogeosciences 17:103-119. doi:10.5194/bg-17-103-2020
