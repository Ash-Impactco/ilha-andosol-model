# Sources

Every number in the `data/` folder and every published value used in the code or the case study is
listed here with where it came from. Sources were fetched and read on **10 December 2026**, and those for the soil column and the
research models on **11 December 2026**. No
composition, limit, rate constant or other published value was written from memory. Reasoning and
design choices that are the author's own are labelled as such where they appear, and the numeric
choices are listed in section 7.

Each entry says **how the source was read**, because that differs:

- **in full**: the whole document was fetched and the value was read from it.
- **figure read by eye**: the value was read from a published graph, not a table.
- **abstract only**: only the abstract was available.
- **search excerpt only**: only a short excerpt returned by a search was read.
- **archived copy**: the original address no longer works; a web archive copy was read.

Each entry also gives the **reuse terms** as far as they could be confirmed. Where they could not be
confirmed, the entry says so. In those cases this repository uses only facts and numbers with a
citation, or short attributed quotations.

No private, unpublished or confidential data is used anywhere in this repository.

## 1. Feedstock compositions (`feedstocks.csv`, `feedstock_minerals.csv`)

### USGS_BHVO2

- **What**: major oxides and trace elements of basalt reference material BHVO-2.
- **Source**: U.S. Geological Survey, Reference Material Information Sheet, BHVO-2, Basalt, Hawaiian
  Volcano Observatory (revised June 2022).
- **Address**: https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/files/USGS-BHVO-2-IS_2022-508.pdf
- **How read**: in full.
- **Values taken** (wt%): SiO2 49.60, TiO2 2.731, Al2O3 13.44, Fe2O3T 12.39, MnO 0.1690, MgO 7.257,
  CaO 11.40, Na2O 2.219, K2O 0.5130, P2O5 0.2685. (mg/kg): Ni 119.8, Cr 287.2, Co 44.89, Cd 0.152,
  Pb 1.653, Cu 129.3, Zn 103.9. The sheet lists no value for As or Hg.
- **Note**: the sheet takes its values from Jochum et al. (2016), a journal paper that is not open
  access. The paper itself was not read. The values here are as printed on the USGS sheet.
- **Reuse**: work of the U.S. Government. The USGS copyright page describes USGS-authored information
  as public domain. Credit to the USGS is requested.

### USGS_BCR2

- **What**: major oxides and trace elements of basalt reference material BCR-2.
- **Source**: U.S. Geological Survey, Reference Material Information Sheet, BCR-2, Basalt, Columbia
  River (2022).
- **Address**: https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/files/USGS%20BCR-2%20IS_2022.pdf
- **How read**: in full.
- **Values taken** (wt%): SiO2 54.00, TiO2 2.265, Al2O3 13.48, Fe2O3T 13.77, MnO 0.1966, MgO 3.599,
  CaO 7.114, Na2O 3.120, K2O 1.774, P2O5 0.3593. (mg/kg): Ni 12.57, Cr 15.85, Co 37.33, Cd 0.69,
  Pb 10.59, Cu 19.66, Zn 129.5. No value for As or Hg.
- **Reuse**: as for USGS_BHVO2.

### USGS_DTS1

- **What**: major oxides and trace elements of dunite reference material DTS-1.
- **Source**: U.S. Geological Survey, Certificate of Analysis, Dunite, DTS-1 (revised March 1995).
- **Address**: https://web.archive.org/web/2016id_/http://crustal.usgs.gov/geochemical_reference_standards/pdfs/dunite.pdf
- **How read**: archived copy, in full. The tables are images, so the values were read from the
  rendered pages by eye. They have not been checked by a second person.
- **Values taken**, recommended values (wt%): SiO2 40.41, Fe2O3 1.03, FeO 6.97, Fe2O3T 8.68, MnO 0.12,
  MgO 49.59, CaO 0.17. (mg/kg): Co 140, Cr 3990, Ni 2360, total C 220. From the second table of the
  certificate, which carries no heading in the copy read (wt%): Al2O3 0.19, K2O 0.001, Na2O 0.01,
  P2O5 0.002, TiO2 0.005. (mg/kg): As 0.034, Cd 0.01, Cu 7.1, Pb 12, Zn 46. No value for Hg.
- **Note**: total carbon (220 mg/kg) is not entered as CO2, because the certificate does not say in
  what form the carbon is. No carbonate correction is therefore made for the dunite. If all of it were
  carbonate it would be 0.08 wt% CO2 (calculated), a correction of less than 0.001 t CO2 per t. The
  current sheet for the successor material DTS-2b could not be fetched (address not found).
- **Reuse**: as for USGS_BHVO2.

### HAQUE_2020

- **What**: chemistry and mineralogy of a commercial wollastonite skarn product.
- **Source**: Haque, F., Santos, R. M. and Chiang, Y. W. (2020). Optimizing inorganic carbon
  sequestration and crop yield with wollastonite soil amendment in a microplot study. Frontiers in
  Plant Science 11:1012.
- **Address**: https://doi.org/10.3389/fpls.2020.01012
- **How read**: in full.
- **Values taken**: XRD 49.0 wt% wollastonite and 20.4 wt% diopside; calcite 3.8 wt% by calcimetry.
  XRF, normalised (wt%): SiO2 52.5, CaO 29.8, MgO 4.63, Al2O3 4.04, Fe2O3 3.17, K2O 1.61, Na2O 1.57,
  SO3 1.30, P2O5 0.74, TiO2 0.24. Sauter mean diameter 4.37 µm (not used as a default in the tool).
- **Notes**: the paper reports no trace metals, so all nine are blank ("not reported") in the tool.
  The remaining 26.8 wt% of the mineralogy is described only in general terms and is entered as
  "unspecified". The CO2 value in `feedstocks.csv` (1.67 wt%) is calculated from the calcite content
  (3.8 x 44.009 / 100.087). The supplier and mine are named in the paper and deliberately not named
  here.
- **Reuse**: Creative Commons Attribution (CC BY), as stated on the article.

## 2. Trace metal limits and hazard flags (`pte_limits.csv`, `rockcheck/pte.py`)

### EU_2019_1009

- **What**: limit values for contaminants in EU fertilising products.
- **Source**: Regulation (EU) 2019/1009 of the European Parliament and of the Council of 5 June 2019
  laying down rules on the making available on the market of EU fertilising products. OJ L 170,
  25.6.2019.
- **Address**: https://publications.europa.eu/resource/celex/32019R1009
- **How read**: in full, in the original version as published. **Later amendments were not
  checked.** Anyone who needs the limits in force should read the consolidated text.
- **Values taken** (mg/kg dry matter). PFC 3(B), inorganic soil improver: Cd 1.5, Cr(VI) 2, Hg 1,
  Ni 100, Pb 120, inorganic As 40, Cu 300, Zn 800. PFC 2, liming material: Cd 2, Cr(VI) 2, Hg 1, Ni 90,
  Pb 120, As 40, Cu 300, Zn 800. Annex III: where total chromium is above 200 mg/kg, the label must
  state the maximum quantity and exact source of total chromium.
- **Notes**: the regulation sets no limit for cobalt, so cobalt is reported with "no limit". Crushed
  silicate rock is not automatically a product under this regulation. The limits are used here as a
  public yardstick, not as a statement of which law applies.
- **Reuse**: **not confirmed in this session.** The legal notice page of EUR-Lex could not be read.
  Commission Decision 2011/833/EU on the reuse of Commission documents was fetched and read
  (https://publications.europa.eu/resource/celex/32011D0833). Its Article 2 applies to "public
  documents produced by the Commission or by public and private entities on its behalf". This
  regulation is an act of the Parliament and the Council, so that decision does not by its own words
  settle the question. Only the numeric limits are used, with this citation.

### EU_2017_2398 and EU_2009_148

- **What**: the occupational limit value for respirable crystalline silica dust (0.1 mg/m3) and the
  list of minerals that count as asbestos (actinolite, grunerite or amosite, anthophyllite,
  chrysotile, crocidolite, tremolite). Used only in the wording of two warnings.
- **Sources**: Directive (EU) 2017/2398 (https://publications.europa.eu/resource/celex/32017L2398)
  and Directive 2009/148/EC, Article 2 (https://publications.europa.eu/resource/celex/32009L0148).
- **How read**: in full, original versions. Later amendments were not checked.
- **Reuse**: not confirmed, as for EU_2019_1009.

## 3. Rate constants and mineral properties (`rate_constants.csv`, `minerals.csv`, `rockcheck/constants.py`)

### PK_2004

- **What**: dissolution rate parameters (log k at 25 °C and pH 0, activation energy, reaction order)
  for the acid, neutral and base mechanisms of albite, oligoclase, andesine, labradorite, bytownite,
  anorthite, K-feldspar, quartz, forsterite, augite, diopside, enstatite and wollastonite.
- **Source**: Palandri, J. L. and Kharaka, Y. K. (2004). A compilation of rate parameters of
  water-mineral interaction kinetics for application to geochemical modeling. U.S. Geological Survey
  Open File Report 2004-1068.
- **Address**: https://pubs.usgs.gov/of/2004/1068/pdf/OFR_2004_1068.pdf
- **How read**: in full. The text layer of the tables is unreliable, so the values were read from the
  rendered pages by eye. The table number of each mineral is in the `pk_table` column.
- **Reuse**: USGS report, public domain.

### ROBIE_1995

- **What**: molar volumes of the minerals, used to get density.
- **Source**: Robie, R. A. and Hemingway, B. S. (1995). Thermodynamic properties of minerals and
  related substances at 298.15 K and 1 bar pressure and at higher temperatures. U.S. Geological
  Survey Bulletin 2131.
- **Address**: https://pubs.usgs.gov/bul/2131/report.pdf
- **How read**: the relevant table pages, read from the rendered pages by eye.
- **Values taken** (cm3/mol): forsterite 43.65, diopside 66.09, enstatite 31.31, anorthite 100.79,
  albite 100.07, microcline 108.72, quartz 22.69, calcite 36.93, wollastonite 39.90.
- **Reuse**: USGS report, public domain.

### CIAAW

- **What**: atomic weights, from which every molar mass in the code is calculated.
- **Source**: IUPAC Commission on Isotopic Abundances and Atomic Weights, abridged standard atomic
  weights.
- **Address**: https://ciaaw.org/abridged-atomic-weights.htm
- **How read**: in full.
- **Values taken**: H 1.0080, C 12.011, O 15.999, Na 22.990, Mg 24.305, Al 26.982, Si 28.085, P 30.974,
  S 32.06, K 39.098, Ca 40.078, Ti 47.867, Mn 54.938, Fe 55.845.
- **Reuse**: site terms not checked. Atomic weights are facts.

### NOT_FETCHED (basaltic glass)

- `rate_constants.csv` has a row for basaltic glass with **no values**. Palandri and Kharaka (2004)
  do not cover it. The paper that was meant to supply a rate law (Heřmanská et al. 2022, Geochimica
  et Cosmochimica Acta) could not be fetched: the publisher and the repository copy both refused
  automated access. No glass rate law was written from memory. As a result the simulator has no
  glass, and the reactivity score treats glass with a factor chosen in the tool (see section 7).

## 4. Methods

### RENFORTH_2019

- **What**: the formula for carbonation and enhanced weathering potential from oxide chemistry.
- **Source**: Renforth, P. (2019). The negative emission potential of alkaline materials. Nature
  Communications 10:1401.
- **Address**: https://www.nature.com/articles/s41467-019-09475-5 (and its Supplementary Information)
- **How read**: in full. The coefficients for sulfur and phosphorus come from Supplementary Figure 9
  and are a **figure read by eye**: about -1 for SO3, and about -1 for P2O5 below pH 6 and about -2
  above pH 8.
- **Used for**: `rockcheck/co2_potential.py`. The paper states that the equations imply 2 mol CO2 per
  mol of divalent cation, that the value is between 1.4 and 1.7 for typical seawater chemistry, and
  that it used 1.5. The paper calls its projections a theoretical maximum potential.
- **Reuse**: CC BY 4.0, as stated on the article.

### MINNITT_2007

- **What**: Gy's formula for the fundamental sampling error and the values of its factors.
- **Source**: Minnitt, R. C. A., Rice, P. M. and Spangenberg, C. (2007). Part 1: Understanding the
  components of the fundamental sampling error: a key to good sampling practice. Journal of the
  Southern African Institute of Mining and Metallurgy 107:505-511.
- **Address**: https://www.saimm.co.za/Journal/v107n08p505.pdf
- **How read**: in full. The equations were read from the rendered pages.
- **Values taken**: variance = K d^3 / Ms with K = c f g l; shape factor f = 0.5 (0.1 for needles to
  1.0 for cubes); size range factor g = 0.25 where the ratio of top size to bottom size is above 4,
  0.5 between 2 and 4, 0.75 below 2, 1.0 for uniform grains; mineralogical factor
  c = ((1 - a) / a) ((1 - a) ρm + a ρg); liberation factor l = (dl / dN)^0.5, between 0 and 1.
- **Reuse**: **not confirmed.** The journal page carries an open access statement but the licence
  was not found. Only the formula and factor values are used, with this citation.

### ITRC_2020

- **What**: the default of at least 30 increments per composite sample.
- **Source**: Interstate Technology and Regulatory Council (2020). Incremental Sampling Methodology
  (ISM-2), section on the nature of soil sampling.
- **Address**: https://ism-2.itrcweb.org/nature-of-soil-sampling/
- **How read**: **search excerpt only.** The excerpt gives "a default of at least 30 increments" and
  quotes a USEPA (2003) guidance to the same effect. The USEPA document itself could not be fetched
  (access refused).
- **Reuse**: not confirmed. Only the number 30 is used.

### PHREEQC database

- The simulator uses the `phreeqc.dat` thermodynamic database as shipped inside the `phreeqpython`
  package (version 1.6.2 was used here; the package metadata gives its licence as Apache 2.0). The
  database is not copied into this repository.

## 5. Case study sources

### DIETZEN_2023

- Dietzen, C. and Rosing, M. T. (2023). Quantification of CO2 uptake by enhanced weathering of
  silicate minerals applied to acidic soils. International Journal of Greenhouse Gas Control
  125:103872. https://doi.org/10.1016/j.ijggc.2023.103872
- **How read**: **abstract only**, through the OpenAlex index. One sentence is quoted in the case
  study.
- **Reuse**: listed as CC BY in the index. Not confirmed on the article page.

### AMANN_2022

- Amann, T., Hartmann, J., Hellmann, R., Pedrosa, E. T. and Malik, A. (2022). Enhanced weathering
  potentials: the role of in situ CO2 and grain size distribution. Frontiers in Climate 4:929268.
  https://doi.org/10.3389/fclim.2022.929268
- **How read**: in full. One phrase on soil CO2 is quoted. (The published title uses a dash where a
  colon is printed here.)
- **Reuse**: CC BY, as stated on the article.

### AMANN_2020

- Amann, T., Hartmann, J., Struyf, E., de Oliveira Garcia, W., Fischer, E. K., Janssens, I., Meire, P.
  and Schoelynck, J. (2020). Enhanced weathering and related element fluxes: a cropland mesocosm
  approach. Biogeosciences 17:103-119. https://doi.org/10.5194/bg-17-103-2020
- **How read**: in full. One phrase on laboratory against mesocosm rates is quoted.
- **Reuse**: CC BY 4.0, as stated on the article.

### LEWIS_2021

- Lewis, A. L., Sarkar, B., Wade, P. et al. (2021). Effects of mineralogy, chemistry and physical
  properties of basalts on carbon capture potential and plant-nutrient element release via enhanced
  weathering. Applied Geochemistry 132:105023. Repository copy:
  https://eprints.whiterose.ac.uk/178259/
- **How read**: in full. Used only for the statement that weathering models give basaltic glass its
  own rate law. None of its rock data is used and none of its quarries is named.
- **Reuse**: CC BY, as stated on the repository copy.

### FAO_ANDOSOLS

- Food and Agriculture Organization of the United Nations. Lecture notes on the major soils of the
  world, chapter on Andosols. https://www.fao.org/4/y1899e/y1899e06.htm
- **How read**: the chapter page, in full. Three short passages are quoted.
- **Values taken**: bulk density of Andosols "typically less than 0.9 Mg/m3" (values down to 0.3
  Mg/m3 are also reported). The soil column uses 0.8 g/cm3 as its default, inside that range.
- **Reuse**: not confirmed. Short attributed quotations only.

### USGS_MCS_2025

- U.S. Geological Survey (2025). Mineral Commodity Summaries 2025. Wollastonite:
  https://pubs.usgs.gov/periodicals/mcs2025/mcs2025-wollastonite.pdf. Stone (crushed):
  https://pubs.usgs.gov/periodicals/mcs2025/mcs2025-stone-crushed.pdf
- **How read**: in full.
- **Values taken**: world wollastonite mine production 1,010,000 t in 2023 and an estimated
  1,100,000 t in 2024 (U.S. production withheld); world resources estimated to exceed 100 million
  tons. U.S. crushed stone 1.5 billion tons in 2024, of which about 6% traprock.
- **Reuse**: USGS, public domain.

### WIKIPEDIA_AZORES

- Wikipedia, "Azores", section on climate. https://en.wikipedia.org/wiki/Azores
- **How read**: the section, in full. One rainfall range is cited, as background only. This is a weak
  source and is flagged as such in the case study.
- **Reuse**: CC BY-SA 4.0. Only a figure is cited, with attribution.

### Soil column constants (`rockcheck/column.py`)

- Exchange constants (Gaines-Thomas) for Ca, Mg, Na, K, Al and AlOH, and the solubility of gibbsite
  (log K 8.11 for Al(OH)3 + 3H+ = Al+3 + 3H2O), are those of `phreeqc.dat` as shipped in phreeqpython
  1.6.2 (see "PHREEQC database" above). They were read from the database file on 11 December 2026
  and are not copied into this repository.
- The design values of the column (CEC, water content, background soil water, column depth and
  dispersivity) are listed in section 7.

### Research models (described in `docs/models.md`, not run)

- SCEPTER: Kanzaki, Y., Zhang, S., Planavsky, N. J. and Reinhard, C. T. (2022). Soil Cycles of
  Elements simulator for Predicting TERrestrial regulation of greenhouse gases: SCEPTER v0.9.
  Geoscientific Model Development 15:4959. CC BY. The code address in the paper,
  https://github.com/lithos-erw/SCEPTER, returned "not found" on 11 December 2026. The code is now at
  https://github.com/ese-laboratory/SCEPTER. Its licence, read through the GitHub API on 11 December
  2026, is the **GNU General Public License v3.0**. Its readme and default makefile were read in full.
  Nothing from it is copied into RockCheck.
- MIN3P: https://www.min3p.com/ and its pages "Contact & Download" (https://www.min3p.com/contact-us)
  and "Current Work" (https://www.min3p.com/current-work), read in full on 11 December 2026. The site
  describes the code and its development history, and offers the executable, examples and manual
  through a request form. **No licence text is on the site**; the terms are said to come with the
  download, which was not requested.

## 6. What could not be fetched

Stated plainly, so that nobody takes a gap for a finding.

| Wanted | What happened | Effect |
|---|---|---|
| A rate law for basaltic glass (Heřmanská et al. 2022) | Publisher and repository refused automated access | No glass in the simulator. Glass handled by a tool-chosen factor in the score. |
| A second, independent set of soil metal limits (Sewage Sludge Directive 86/278/EEC) | Fetched, but the limit tables are images that could not be read reliably | The second framework in the tool is another category (PFC 2) of the same EU regulation. |
| USEPA (2003) guidance on sampling particulate material | Access refused | The 30 increment rule rests on a search excerpt of ITRC (2020). |
| The full text of Dietzen and Rosing (2023) | Only the abstract was reachable | One sentence is quoted from the abstract. |
| USGS sheet for DTS-2b | Address not found | The older DTS-1 certificate is used. |
| Jochum et al. (2016), the origin of the BHVO-2 and BCR-2 values | Not open access | Values are taken as printed on the USGS sheets. |
| EUR-Lex legal notice (reuse of EU law) | Page returned no content. The Commission's reuse decision was read but covers Commission documents | Reuse terms for the EU texts are marked "not confirmed". |
| A sourced soil pH, temperature and evapotranspiration for an Azorean Andosol | Not found in an open source in this session | These are design values in the case study and are labelled as such. |
| Licence of MIN3P and of the SCEPTER code repository | Not found | Both are named as next steps only. |

## 7. Numbers that are choices made in this tool

These do not come from any source. They are design choices and are shown in the app next to the
result they affect.

| Where | Choice |
|---|---|
| Reactivity score | Weights 0.6 (minerals and glass) and 0.4 (particle size); rate scale from 10^-13 to 10^-8 mol/m2/s at pH 5.5 and 25 °C; glass factor 0.75; size scale from 1,000 µm (0) to 10 µm (1). |
| PTE screen | "warn" from 75% of a limit. |
| Ultramafic flag | MgO at or above 18 wt% together with any one of: SiO2 below 45 wt%, Ni at or above 500 mg/kg, Cr at or above 1,000 mg/kg. The 45 wt% SiO2 line follows the FAO range for basalt (55 to 45% SiO2); the other three numbers are tool choices. |
| Crystalline silica flag | Quartz at or above 1 wt%. |
| CIPW norm | 15% of the iron taken as ferric when FeO is not reported. |
| Simulator | Geometric surface area of smooth spheres (roughness 1); shrinking sphere; aluminium and iron kept out of solution; no approach to equilibrium. |
| Case study | Every scenario value (pH, CO2, temperature, rainfall, evapotranspiration, application rate, particle size) and the illustrative 1% accessory phase of density 4.5 g/cm3. |
| Soil column | CEC 15 cmol(+)/kg; volumetric water content 0.5; background soil water Ca 0.10, Mg 0.05, K 0.02, Na 0.20 mmol/kg with chloride balancing the charge; column 50 cm in 20 layers; rock mixed into the top 10 cm; dispersivity 5 mm; diffusion coefficient 0.3e-9 m2/s; steady drainage in equal pulses; soil CO2 the same in every layer. The second case study pH, 4.6, is also a design value. |

## 8. Reuse summary

| Source | Terms | Confirmed? |
|---|---|---|
| USGS sheets, reports and commodity summaries | Public domain | Yes, from the USGS copyright page |
| Renforth 2019; Haque et al. 2020; Amann et al. 2020 and 2022; Lewis et al. 2021; Kanzaki et al. 2022 | CC BY | Yes, on each article |
| Dietzen and Rosing 2023 | CC BY | From an index only |
| Wikipedia | CC BY-SA 4.0 | Yes |
| EU regulation and directives | Reuse of EU legal texts | **No** |
| Minnitt et al. 2007 | Open access statement, licence unknown | **No** |
| FAO lecture notes | Unknown | **No** |
| ITRC 2020 | Unknown | **No** |
| CIAAW atomic weights | Unknown (facts) | **No** |

For every "No", this repository uses only numbers and facts with a citation, or a short attributed
quotation. The owner should confirm these five before relying on them in a commercial setting.
