# Enhanced weathering of basalt on Azorean Andosols under grazed pasture: a planning assessment against Isometric Enhanced Weathering in Agriculture v1.3

Lomba da Maia trial, São Miguel. Prepared for Ilha Carbon. Built on 4 December 2026 from the code in this repository (code state 219ab93 plus uncommitted code changes). Feedstock: São Miguel quarry basalt (anonymised).

> Planning model only. No rock has been spread and no field data exist. Nothing in this report is measured or creditable removal, and nothing in it should be quoted as a carbon claim. Its purpose is to decide what to measure, how many samples to take and what the first field results are likely to mean.

How to read the numbers. A tag such as [m12] marks a number produced by the code; Appendix A gives the file and key behind every tag. A name and year in brackets marks a number taken from a source in the reference list. Labels such as A26 and D15 point to `ASSUMPTIONS.md` and `DECISIONS.md` in the repository. Unless stated otherwise, ranges are planning percentiles of the Monte Carlo over what is not yet known about the site and the rock (P30 is below the median, P90 above). They are not the protocol's percentiles of measured removal (D12).

## 1. Summary

### Five headline findings

1. **The rock dissolves, but the Andosol keeps the charge.** At 40 t/ha the model has 15% / 21% / 36% [m1] of the rock dissolved by year 10 and 34% / 43% / 63% [m2] by year 30 (planning P30 / P50 / P90). In the central PHREEQC column 99.3% [m3] of the base-cation charge released by year 30 is still on exchange sites in the top 60 cm and 0.6% [m4] has left as alkalinity. Across the 300-run hypercube the share that has left by year 30 is 0.0% / 0.7% / 3.0% [m5] (P10 / P50 / P90). The protocol counts cations held on exchange sites as a temporary loss (Isometric EW protocol v1.3, Equation 4), and the model also deducts cations taken off in grazed biomass (A38), so the creditable fraction of what dissolves is 0.0% / 0.0% / 0.3% [m6] at year 30.
2. **Net removal per hectare is negative at planning P30 in every year from 1 to 30.** At 40 t/ha it is -0.34 [m7] t CO2e/ha at year 1 and -1.36 [m8] at year 30 (planning P90: -0.20 [m9] and -0.55 [m10]). With almost nothing stored in the protocol's sense, the net is the project's own emissions with a minus sign. One assumed input, monitoring emissions of 0.005 to 0.05 t CO2e/ha/yr (A26), explains 0.95 [m11] of the variance at year 30, so the size of the negative number is an assumption and not a finding. The physical removal behind it, alkalinity that has left 60 cm and survives river and ocean, is 0.011 / 0.019 / 0.056 [m12] t CO2e/ha by year 30.
3. **The protocol's soil test is unlikely to see the weathering on these soils, for two separate reasons.** First, tracer contrast: on basaltic tephra soils the rock and the soil hold about the same titanium (median contrast 1.2 [m13]), and with 30 samples per treatment no dissolution fraction can be detected at 40 t/ha, while at 100 t/ha the smallest detectable fraction is 0.50 [m14] (to the nearest 0.05). On trachytic soils (contrast 4.0 [m15]) it is 0.45 [m16] at 40 t/ha. Second, even with a perfect tracer the released cations stay in the sampled layer: by year 10 only 1.2% [m17] of the rock shows as cation loss from 0-10 cm. The protocol's one-tailed test for a fall in base cations then has power 0.06 [m18] at year 3 and 0.07 [m19] at year 10, no better than its false-positive rate of 0.05. Exchangeable base saturation and pH do respond: their contrasts against control reach power 1.00 [m20] and 0.94 [m21] by year 3 in the planned layout.
4. **Losses after the soil are small and well constrained.** The river step keeps 0.99 [m22] of the alkalinity and the ocean step 0.839 [m23] (planning P50), giving a total efficiency of 0.827 [m24] to 0.834 [m25] (P5 to P95). The module's worked example has a median of 0.836 (Isometric River and Ocean Losses Module v1.0). The uncertainty that matters is in the soil, not downstream.
5. **The first euros belong to soil heterogeneity, baseline soil chemistry and a monitoring log; in the lab, mesocosms teach the field rate and batch reactors do not.** The first five measurements by value of information are: (1) soil heterogeneity pilot (30 cores, tracers); (2) monitoring logistics log (first year: trips, distances, sample shipping); (3) topsoil CEC, base saturation and pH (24 composite samples); (4) bulk density and field water content (20 rings); (5) subsoil 20-60 cm CEC and bases (8 profiles x 2 depths) [m26]. A batch reactor series narrows the pH order of dissolution (prior SD 0.115 [m27], after 0.049 [m28]) but hardly narrows the field rate (SD of log10 rate 0.289 [m29], after 0.258 [m30]), because a wide lab-to-field factor sits between them (A36). Four mesocosms at 100 t/ha narrow it to 0.136 [m31].

### Answers to the five questions of the brief

Table 1. The five questions of the brief and where they are answered. Sources as tagged; Model 4 rows are for 40 t/ha, 50 kg N/ha, Method A.

| Question | Short answer | Section |
|---|---|---|
| (a) Detectability and sample numbers | Appendix 3 of the protocol implies 35 [m32] samples per control or treatment plot group. With about that number a dissolved fraction of 0.40 [m33] or more is detectable on trachytic soils at 80 t/ha, and nothing is detectable on basaltic soils at 40 t/ha. Detectability of dissolution is in any case not the binding limit: the cations do not leave the sampled layer. | 3 |
| (b) Creditable fraction after Andosol losses | 0.0% / 0.0% / 0.0% [m34] of dissolved cations at year 10 and 0.0% / 0.0% / 0.3% [m35] at year 30 (P30 / P50 / P90, Method A). | 4 |
| (c) Net removal per ha at P30, years 1 to 30 | -0.34 [m36], -0.64 [m37] and -1.36 [m38] t CO2e/ha at years 1, 10 and 30 (40 t/ha). Negative because emissions exceed what is stored; the size depends on the monitoring prior. | 5 |
| (d) Value of information of first measurements | 8 of 10 candidate measurements give a gain that clears the noise floor and is material on at least one target. Ranked list in Table 11. | 6 |
| (e) Forward model that updates as data arrive | Built and tested on synthetic data: `models/update_with_field_data.py` with templates in `data/field/templates`. A lab simulator and test plan cover the steps before the field. | 7 |

## 2. Scope, method and inputs

The brief asks how the Isometric protocol (Isometric EW protocol v1.3) would play out on allophanic Andosols under grazed pasture at 290 to 660 m on São Miguel, with basalt fines from a local quarry spread at 1, 40 and 100 t/ha. Four linked models answer it. Model 1 simulates the soil mass balance with immobile tracers (Reershemius et al. 2023; Suhrhoff et al. 2025) and asks what dissolution could be detected. Model 2 is a one-dimensional PHREEQC column (Parkhurst and Appelo 2013) of 0-60 cm with two exchangers whose charge depends on pH, first-order rock dissolution that slows as pH rises, nitrate acidity and sea-salt inputs; an emulator fitted to 300 runs carries it into the Monte Carlo. Model 3 applies the river and ocean loss terms (Isometric River and Ocean Losses Module v1.0) with PyCO2SYS (Humphreys et al. 2022). Model 4 puts Equation 4 of the protocol together with project emissions and a measurement term from Model 1, and runs 10,000 [m39] Monte Carlo draws, Sobol indices (Saltelli et al. 2010; Herman and Usher 2017) and value of information. Around these sit a field-data updater, a lab simulator, trial statistics, a second perspective (a proton budget with biochar and rock-char) and an offline explorer.

Data precedence followed the brief: local data first, then literature. The feedstock analysis is under a non-disclosure agreement, so the rock is called São Miguel quarry basalt (anonymised), its raw values stay outside the repository, and only derived quantities appear here. Soil inputs are priors from the Azores literature because no site soil data exist yet; the conflicts found between local notes and literature are logged in D9.

Table 2. Main site and rock inputs. The full list of 25 priors with sources is in `config.yaml` and `data/parameters_*.csv`.

| Input | Range used | Basis |
|---|---|---|
| Rainfall at 290 to 660 m (mm/yr) | 1,365 / 1,975 / 2,564 [m40] | Low / central / high from altitude regressions on station records (Silva et al. 2025; A12, A21) |
| Drainage below the root zone (mm/yr) | 392 / 1,157 / 1,935 [m41] | Rainfall minus evapotranspiration of 500 to 700 mm/yr and runoff (A13); low / central / high |
| Topsoil CEC at pH 7 (cmolc/kg) | 8.7 / 17.9 / 43.1 [m42] | Derived from Azores Andosol data (Madruga et al. 2015; Madeira et al. 2003; A10); low / central / high |
| Effective CEC at soil pH (cmolc/kg) | 6.7 / 10.0 / 16.7 [m43] | Derived as above (A10) |
| Bulk density (g/cm3) | 0.7 to 1.1 | Madruga et al. 2015; changes on drying (Fontes et al. 2004) |
| Maximum CO2 potential of the rock (t CO2 per t) | 0.27 [m44] at 1.5 mol CO2 per mol of divalent-equivalent cation; 0.36 [m45] at the protocol ceiling of 2 | Adjusted Steinour formula of the Isometric Feedstock Module v1.2 on the private analysis; a ceiling, not an expected removal (Renforth 2019) |
| Share of the rock's cation charge carried by Na and K | 0.18 [m46] | Private analysis; matters because Na and K need an interference check under the protocol |
| Potential at 40 t/ha (t CO2e/ha) | 15.0 [m47] | Model 4 median, all four cations after river and ocean efficiency |

The protocol requirements were tabulated first (`report/protocol_requirements.md`, 33 rows with section numbers, plus 14 questions for Isometric). The rows rated high difficulty on Andosols are: the export route to the ocean on a small island with short streams and groundwater discharge; the choice of soil-based quantification where bulk density, organic carbon and tracer contrast are all awkward; the significance test on base cations; the rule that removal counts only when cations leave the near-field zone; and bulk density on allophanic soils that change when dried.

## 3. Question (a): detectability and sample numbers

### 3.1 What the soil mass balance could detect (Model 1)

Model 1 simulates composite soil samples before and after spreading, with soil heterogeneity, application unevenness (coefficient of variation 0.15 [m48]), analytical error and a 0.10 [m49] relative error on the rock's own composition, and applies the protocol's one-tailed test at alpha 0.05. The result depends first on tracer contrast, the ratio of the tracer in the rock to the tracer in the soil. Two soil parents bracket the site (A15): basaltic tephra and trachytic pumice.

Table 3. Rock-to-soil concentration ratio for candidate tracers and for Ca+Mg [m50]. A ratio near 1 means the rock cannot be told from the soil with that element.

| Soil parent | Element | Contrast P5 | Contrast P50 | Contrast P95 |
|---|---|---|---|---|
| basaltic | Ti | 0.9 | 1.2 | 1.6 |
| basaltic | Ca+Mg | 1.6 | 2.3 | 3.9 |
| basaltic | Zr | 0.7 | 1.0 | 1.3 |
| basaltic | Nb | 0.6 | 0.9 | 1.4 |
| basaltic | Th | 0.6 | 0.9 | 1.5 |
| trachytic | Ti | 2.6 | 4.0 | 7.0 |
| trachytic | Ca+Mg | 6.3 | 8.2 | 11.5 |
| trachytic | Zr | 0.2 | 0.4 | 0.7 |
| trachytic | Nb | 0.3 | 0.4 | 0.6 |
| trachytic | Th | 0.2 | 0.3 | 0.5 |

Table 4. Smallest dissolved fraction detectable with 80% power, by number of composite samples per treatment and round (titanium tracer, soil CV 15%, 0-10 cm sampling) [m51]. "none" means that even complete dissolution would not reach 80% power.

| Soil parent | Rate (t/ha) | n = 6 | n = 10 | n = 15 | n = 20 | n = 30 | n = 50 | n = 100 |
|---|---|---|---|---|---|---|---|---|
| basaltic | 40 | none | none | none | none | none | none | 0.75 |
| basaltic | 80 | none | none | none | none | 0.70 | 0.50 | 0.45 |
| basaltic | 100 | none | none | none | 0.65 | 0.50 | 0.45 | 0.40 |
| trachytic | 40 | 0.85 | 0.65 | 0.55 | 0.50 | 0.45 | 0.45 | 0.40 |
| trachytic | 80 | 0.50 | 0.45 | 0.40 | 0.40 | 0.40 | 0.40 | 0.35 |
| trachytic | 100 | 0.45 | 0.40 | 0.40 | 0.40 | 0.40 | 0.35 | 0.35 |

![Figure 1. Model 1: smallest detectable dissolution fraction against samples per treatment, for the two soil parents.](../figures/fig_m1_mdtau_vs_n.png)

Figure 1. Model 1: smallest detectable dissolution fraction against samples per treatment, for the two soil parents.

Appendix 3 of the protocol suggests one sample per 0.075 ha in the control and treatment plots of a 3-plot design (Isometric EW protocol v1.3), which for the planned plot groups gives 35 [m52] samples per treatment. At 30 samples, the nearest number in the simulated sweep, the power to detect a dissolved fraction of 0.25 at 40 t/ha is 0.03 [m53] on basaltic soils and 0.37 [m54] on trachytic soils; the power to detect 0.5 at 100 t/ha is 0.81 [m55] and 0.99 [m56]. Across the prior for the soil's tracer level, the share of plausible soils on which 35 samples reach 80% power for a fraction of 0.25 at 40 t/ha is 0.00 [m57] (basaltic) and 0.00 [m58] (trachytic). Sensitivity runs on the correlation between tracer and cations, spreading unevenness and feedstock error move the detectable fraction at 100 t/ha and 30 samples over the range 0.40 to 0.65 [m59] (basaltic) and 0.20 to 0.35 [m60] (trachytic). The 1 t/ha rate cannot be detected with any number of samples tested (up to 100).

### 3.2 What the soil mass balance can see on these soils

Detecting a dissolved fraction assumes the dissolved cations have left the sampled layer. In Model 2 they have not: they sit on exchange sites in the top 10 cm. The share of the rock that shows as cation loss from 0-10 cm is 0.1% [m61], 0.3% [m62] and 1.2% [m63] at years 3, 5 and 10 for 40 t/ha, and 3.4% [m64] at year 10 for 100 t/ha (D15). These are far below the detectable fractions in the table above. On high-CEC variable-charge soils the method therefore measures the export of cations from the layer, which is slow, and not the dissolution of the rock, which is not. This is the cation-storage control described by Kanzaki et al. 2025, in a strong form.

### 3.3 Trial design and statistics

The trial statistics module treats the plot as the experimental unit and cores as subsamples (A35), simulates the planned layout (5 treatments in 4 blocks, 80 m plots, 6 analysed cores per plot; the user's earlier trial-design model) 400 [m65] times per case, and applies the tests the user asked about: t-tests, analysis of variance in randomised blocks, multivariate analysis of variance with Pillai's trace, Holm-adjusted contrasts (Holm 1979), mixed models and variance components.

Table 5. Power (share of simulated trials significant at alpha 0.05) in the planned layout, with plot-to-plot variance at a quarter of core-to-core variance. A power near 0.05 means the test fires no more often than by chance.

| Test (rock 40 t/ha against control) | Year 1 | Year 3 | Year 5 | Year 10 |
|---|---|---|---|---|
| Protocol: one-tailed test for a fall in Ca+Mg | 0.06 [m66] | 0.06 [m67] | 0.06 [m68] | 0.07 [m69] |
| Same test, rock 100 t/ha | 0.06 [m70] | 0.06 [m71] | 0.04 [m72] | 0.04 [m73] |
| Same test, 48 m plots in 6 blocks | 0.05 [m74] | 0.05 [m75] | 0.06 [m76] | 0.07 [m77] |
| Holm-adjusted contrast, exchangeable base saturation | 0.60 [m78] | 1.00 [m79] | 1.00 [m80] | 1.00 [m81] |
| Holm-adjusted contrast, soil pH | 0.35 [m82] | 0.94 [m83] | 0.99 [m84] | 1.00 [m85] |
| MANOVA (Ca+Mg, pH, base saturation), all treatments | 0.76 [m86] | 0.97 [m87] | 1.00 [m88] | 1.00 [m89] |

![Figure 2. Trial statistics: power against years after spreading for the protocol test and for the responses that do move.](../figures/fig_stats_power.png)

Figure 2. Trial statistics: power against years after spreading for the protocol test and for the responses that do move.

The planned layout does not fit the land: 20 plots of 80 m with alleys need 15.5 [m90] ha against 10 ha available, and at most 12 [m91] such plots fit. Two layouts fit: 4 treatments in 3 blocks of 80 m plots (9.3 [m92] ha) or 5 treatments in 6 blocks of 48 m plots (9.4 [m93] ha). Blocks buy more power than cores (`data/derived/stats_allocation.csv`), so the smaller plots in more blocks are the better use of 10 ha. A rock by biochar factorial in 4 blocks of 48 m plots needs 5.0 [m94] ha.

Three further points for the analysis plan. Pooling cores as if they were independent plots (pseudo-replication) inflates significance and is not used. A signed-rank test on 4 plot pairs cannot reach significance at all (maximum power 0.00 [m95]), so non-parametric fall-backs need more blocks. And a mixed model with plots as random effects gave the same decision as the simpler test on plot means in 90% [m96] of checked simulations, so plot means are an adequate primary analysis. With 20 plots the between-plot share of variance is poorly estimated: when its true value is 0.20 [m97], the estimate spans 0.00 to 0.38 [m98] (P10 to P90).

Answer to (a). On basaltic soils no feasible number of samples detects dissolution at 40 t/ha by titanium mass balance, and on any soil the protocol's test looks for a cation loss that the Andosol delays for decades. The trial should still take the protocol's samples, because the baseline and the tracer data are needed, but its primary evidence in the first years will be exchangeable bases, pH and porewater, not the total-element mass balance. Whether Isometric accepts that evidence is question 14 in the list for Isometric.

## 4. Question (b): the creditable fraction after Andosol losses

### 4.1 Where the cations go (Model 2)

In the central run at 40 t/ha the rock releases 3.2% [m99] of its base-cation charge in year 1, 21.1% [m100] by year 10 and 37.9% [m101] by year 30. Pore-water pH in the top 10 cm rises from 5.08 [m102] to 5.44 [m103] at year 10 and 5.72 [m104] at year 30, while the no-rock plot with 50 kg N/ha drifts down to 4.56 [m105]. The dissolution slows as pH rises, which is why 100 t/ha dissolves a smaller fraction than 40 t/ha. Almost all of the released charge displaces acidity on exchange sites: the sorbed share is 99.9% [m106] at year 10 and 99.3% [m107] at year 30. The share exported below 60 cm as alkalinity by year 30 is 0.6% [m108] at 40 t/ha, 0.5% [m109] at 100 t/ha and 1.5% [m110] at 1 t/ha.

The reason is capacity. The exchange acidity that must be neutralised before the soil stops holding cations is about 144,000 [m111] eq/ha in 0-20 cm and 146,200 [m112] eq/ha in 20-60 cm in the central case, against 10,800 [m113] eq/ha released in year 1 at 40 t/ha. The 300-run hypercube over soil, rock and water inputs gives the same picture: sorbed share at year 30 96.8% / 99.2% / 99.9% [m114] and exported share 0.0% / 0.7% / 3.0% [m115] (P10 / P50 / P90). Rainfall at the low end does not change it (0.2% [m116] exported at year 30). Calcite never approaches saturation in the column (highest saturation index -2.91 [m117]), so no carbonate forms in the soil.

![Figure 3. Model 2 (PHREEQC): where rock-derived cations go in 0-60 cm, by application rate, as shares of the cations released so far.](../figures/fig_m2_cation_fate.png)

Figure 3. Model 2 (PHREEQC): where rock-derived cations go in 0-60 cm, by application rate, as shares of the cations released so far.

![Figure 4. Model 2: profiles of pore-water pH and exchanger base saturation at 40 t/ha.](../figures/fig_m2_profiles.png)

Figure 4. Model 2: profiles of pore-water pH and exchanger base saturation at 40 t/ha.

### 4.2 Strong acids and the choice of accounting method

The protocol deducts weathering by acids other than carbonic acid (Isometric EW protocol v1.3, Methods A, B and C). On this site the three methods diverge. Method A uses anions in porewater: sea spray alone carries about 6,020 [m118] eq/ha/yr of chloride and sulfate through the no-rock column, of the same order as the rock's release in year 1, so Method A is workable only as rock minus control (question 11 for Isometric). Method B uses the efficiency factor of Dietzen and Rosing 2023 with pH at the start and end of each period: computed at in-situ pH the factor at 40 t/ha is 0.41 [m119] in year 1 and 0.94 [m120] in year 30, but computed at laboratory pH it is 0.81 [m121] and 1.00 [m122] (D13, question 10 for Isometric). Method C deducts 1 to 2 mol of acidity per mol of fertiliser nitrogen (A24).

Table 6. Creditable fraction of dissolved cations and net removal at 40 t/ha under each reading of the protocol (planning P30 / P50 / P90). The method matters little while almost all cations are still sorbed.

| Reading of the non-carbonic deduction | Creditable fraction, year 10 | Creditable fraction, year 30 | Net removal, year 30 (t CO2e/ha) |
|---|---|---|---|
| A, rock minus control | 0.0% / 0.0% / 0.0% [m123] | 0.0% / 0.0% / 0.3% [m124] | -1.36 / -1.10 / -0.55 [m125] |
| A, absolute anions on the rock plot | 0.0% / 0.0% / 0.0% [m126] | 0.0% / 0.0% / 0.0% [m127] | -1.38 / -1.11 / -0.56 [m128] |
| B, in-situ pH, applied after sorption | 0.0% / 0.0% / 0.0% [m129] | 0.0% / 0.0% / 0.3% [m130] | -1.36 / -1.10 / -0.55 [m131] |
| B, in-situ pH, applied to gross weathering | 0.0% / 0.0% / 0.0% [m132] | 0.0% / 0.0% / 0.0% [m133] | -1.38 / -1.11 / -0.56 [m134] |
| B, laboratory pH, applied after sorption | 0.0% / 0.0% / 0.0% [m135] | 0.0% / 0.0% / 0.3% [m136] | -1.36 / -1.10 / -0.55 [m137] |
| B, laboratory pH, applied to gross weathering | 0.0% / 0.0% / 0.0% [m138] | 0.0% / 0.0% / 0.0% [m139] | -1.37 / -1.10 / -0.56 [m140] |
| C, fertiliser acidity | 0.0% / 0.0% / 0.0% [m141] | 0.0% / 0.0% / 0.0% [m142] | -1.38 / -1.11 / -0.56 [m143] |

![Figure 5. Model 4: creditable share of weathered cations over time under each accounting reading (medians).](../figures/fig_m4_creditable_fraction.png)

Figure 5. Model 4: creditable share of weathered cations over time under each accounting reading (medians).

### 4.3 River and ocean (Model 3)

For the alkalinity that does leave the soil, the single mixing point river model keeps 0.990 [m144]: with drainage alkalinity raised by only 0.013 [m145] meq/L the stream stays undersaturated in calcite (highest saturation index in the mix -1.34 [m146]). An upper-bound case, all of year 1 release at 100 t/ha leaving in the lowest drainage, does precipitate calcite and keeps only 0.31 [m147]; it shows what would matter if the soil released its cations quickly. The ocean factor is 0.835 [m148] to 0.842 [m149] (P5 to P95), 0.819 [m150] in the warmest month and 0.852 [m151] with atmospheric pCO2 70 ppm higher. Whether groundwater and spring discharge to short coastal streams counts as riverine transport at all is questions 1, 6 and 7 for Isometric (A7).

![Figure 6. Model 3: calcite saturation at the river mixing point and the distribution of the ocean retention factor.](../figures/fig_m3_downstream.png)

Figure 6. Model 3: calcite saturation at the river mixing point and the distribution of the ocean retention factor.

Answer to (b). After Andosol losses the creditable fraction of dissolved cations is 0.0% / 0.0% / 0.0% [m152] at year 1, 0.0% / 0.0% / 0.0% [m153] at year 10 and 0.0% / 0.0% / 0.3% [m154] at year 30 (planning P30 / P50 / P90, 40 t/ha, Method A). The loss is sorption, which the protocol calls temporary: the cations are expected to leave eventually, but not within the 30 years modelled. Median sorbed share in Model 4 is 99.2% [m155] at year 30.

## 5. Question (c): net removal per hectare, years 1 to 30

Table 7. Model 4 at 40 t/ha, pasture, 50 kg N/ha, Method A, basaltic soil parent for the measurement term: planning P30 / P50 / P90 of each quantity's own distribution.

| Quantity (cumulative) | Year 1 | Year 3 | Year 5 | Year 10 | Year 30 |
|---|---|---|---|---|---|
| Fraction of rock dissolved | 0.019 / 0.031 / 0.068 [m156] | 0.055 / 0.082 / 0.166 [m157] | 0.087 / 0.124 / 0.237 [m158] | 0.154 / 0.208 / 0.358 [m159] | 0.337 / 0.428 / 0.627 [m160] |
| Stored under Equation 4 (t CO2e/ha) | 0.000 / 0.000 / 0.000 [m161] | 0.000 / 0.000 / 0.000 [m162] | 0.000 / 0.000 / 0.000 [m163] | 0.000 / 0.000 / 0.000 [m164] | 0.000 / 0.000 / 0.015 [m165] |
| Physical removal: alkalinity past 60 cm, after river and ocean (t CO2e/ha) | 0.000 / 0.000 / 0.000 [m166] | 0.000 / 0.000 / 0.000 [m167] | 0.000 / 0.000 / 0.000 [m168] | 0.000 / 0.000 / 0.001 [m169] | 0.011 / 0.019 / 0.056 [m170] |
| Project emissions (t CO2e/ha) | 0.26 / 0.30 / 0.40 [m171] | 0.31 / 0.36 / 0.47 [m172] | 0.36 / 0.41 / 0.54 [m173] | 0.46 / 0.55 / 0.75 [m174] | 0.84 / 1.11 / 1.64 [m175] |
| Net removal (t CO2e/ha) | -0.34 / -0.30 / -0.20 [m176] | -0.40 / -0.36 / -0.25 [m177] | -0.47 / -0.41 / -0.28 [m178] | -0.64 / -0.55 / -0.35 [m179] | -1.36 / -1.10 / -0.55 [m180] |
| Net with issuance at the protocol P30 of the measurement, floored at zero (t CO2e/ha) | -0.34 / -0.30 / -0.20 [m181] | -0.40 / -0.36 / -0.25 [m182] | -0.47 / -0.41 / -0.28 [m183] | -0.64 / -0.55 / -0.35 [m184] | -1.38 / -1.11 / -0.56 [m185] |
| Same, not floored: shows the size of the measurement penalty (t CO2e/ha) | -10.37 / -9.94 / -4.25 [m186] | -9.97 / -9.34 / -4.05 [m187] | -9.61 / -8.84 / -3.81 [m188] | -8.98 / -8.32 / -3.50 [m189] | -8.88 / -8.21 / -3.46 [m190] |

![Figure 7. Model 4: fan charts at 40 t/ha of the net after the measurement penalty and of the physical removal net of emissions.](../figures/fig_m4_fan.png)

Figure 7. Model 4: fan charts at 40 t/ha of the net after the measurement penalty and of the physical removal net of emissions.

Table 8. Project emissions at 40 t/ha by term. All factors are placeholders with ranges (A26): they must be replaced by documented factors under the GHG Accounting Module.

| Emission term (t CO2e/ha, cumulative to year 30) | P30 / P50 / P90 |
|---|---|
| Road haulage of rock | 0.074 / 0.098 / 0.170 [m191] |
| Loading and spreading | 0.055 / 0.070 / 0.100 [m192] |
| Quarry emissions allocated to fines | 0.060 / 0.100 / 0.179 [m193] |
| Monitoring (sampling trips, shipping, analysis) | 0.565 / 0.835 / 1.368 [m194] |
| Total | 0.840 / 1.109 / 1.642 [m195] |

Net removal is stored removal minus emissions. Stored removal under Equation 4 is 0.000 / 0.000 / 0.015 [m196] t CO2e/ha at year 30, against a potential of 15.0 [m197] t CO2e/ha if every cation dissolved and reached the ocean. It is smaller than the physical removal of 0.011 / 0.019 / 0.056 [m198] because Equation 4 also deducts cations taken off in grazed biomass and any new carbonate, and the model subtracts both from the small share that is not sorbed although its PHREEQC column has no plant uptake (A38). That is the conservative reading; with the physical removal in its place the net at year 30 would be -1.35 / -1.08 / -0.54 [m199], which is hardly different. Emissions reach 0.84 / 1.11 / 1.64 [m200] t CO2e/ha, most of it monitoring, which accrues every year while the one-off haulage and spreading do not. The net at planning P30 therefore falls from -0.34 [m201] at year 1 to -1.36 [m202] at year 30.

Table 9. Sobol variance shares at 40 t/ha [m203, m204, m205]. The first-order index is the share of output variance explained by the input alone; the total index adds its interactions.

| Output | Input | First-order index | Total index |
|---|---|---|---|
| Net removal, year 30 | Monitoring emissions | 0.95 | 0.95 |
| Net removal, year 30 | Quarry fines allocation | 0.02 | 0.02 |
| Net removal, year 30 | Haul distance | 0.01 | 0.01 |
| Net removal, year 30 | Subsoil variable charge | 0.00 | 0.01 |
| Net removal, year 30 | Rock dissolution rate | 0.00 | 0.01 |
| Net after measurement penalty, year 30 | Soil heterogeneity (CV) | 0.93 | 0.94 |
| Net after measurement penalty, year 30 | Monitoring emissions | 0.03 | 0.03 |
| Net after measurement penalty, year 30 | Rock dissolution rate | 0.01 | 0.02 |
| Physical removal, year 10 | Subsoil exchangeable bases | 0.23 | 0.49 |
| Physical removal, year 10 | Nitrate leaching share | 0.09 | 0.35 |
| Physical removal, year 10 | Topsoil CEC at pH 7 | 0.09 | 0.25 |
| Physical removal, year 10 | Rock dissolution rate | 0.06 | 0.18 |
| Physical removal, year 10 | Subsoil variable charge | 0.00 | 0.10 |

![Figure 8. Model 4: Sobol indices and tornado chart for net removal at year 30.](../figures/fig_m4_sensitivity.png)

Figure 8. Model 4: Sobol indices and tornado chart for net removal at year 30.

Three different things drive three different outputs. Net removal follows the emission placeholders. The net after the measurement penalty follows soil heterogeneity, because the standard error of the soil mass balance on a basaltic soil is 13.7 [m206] t CO2e/ha (median, year 30) against 2.5 [m207] on a trachytic soil. The physical removal follows the soil's exchange chemistry and the nitrate leaching share. A reader who wants the single most honest summary of (c) should take the physical removal and the creditable fraction, and treat the net as a statement about monitoring logistics.

Table 10. The three rates of the brief at year 30 (t CO2e/ha, planning P30 / P50 / P90, 50 kg N/ha, Method A).

| Rate (t/ha) | Fraction dissolved, year 30 | Physical removal, year 30 | Emissions, year 30 | Net removal, year 30 |
|---|---|---|---|---|
| 1 | 0.59 / 0.73 / 1.00 [m208] | 0.001 / 0.001 / 0.003 [m209] | 0.57 / 0.84 / 1.37 [m210] | -1.11 / -0.84 / -0.29 [m211] |
| 40 | 0.34 / 0.43 / 0.63 [m212] | 0.011 / 0.019 / 0.056 [m213] | 0.84 / 1.11 / 1.64 [m214] | -1.36 / -1.10 / -0.55 [m215] |
| 100 | 0.21 / 0.28 / 0.47 [m216] | 0.017 / 0.030 / 0.098 [m217] | 1.25 / 1.52 / 2.09 [m218] | -1.76 / -1.49 / -0.89 [m219] |

Answer to (c). At planning P30 the net removal per hectare is negative at every rate and every year to 30, and it stays negative at planning P90. This is a statement about timing on a high-capacity soil and about project emissions, not evidence that the rock fails to weather. No certificate would be issued on these numbers, and the model gives no year within its 30-year horizon at which that changes at 40 t/ha.

## 6. Question (d): value of information of the first measurements

Value of information is the expected gain in the planning P30 of a target if a measurement removed the uncertainty of the inputs it informs (D12). The estimator is noisy, so each target carries a noise floor: the largest gain the same estimator finds for twenty sets of random inputs that do nothing. A measurement is ranked only where it clears the floor (D18). Because a P30 is not an average, the quantity can also be negative, which means that resolving the input would lower the expected P30; negative values are shown and never ranked. Ten candidate first measurements were tested on four targets. Number clearing the floor: 1 [m220] for the net after the measurement penalty at year 30, 1 [m221] for net removal at year 30, 6 [m222] for physical removal at year 30 and 3 [m223] for the fraction dissolved at year 10.

Table 11. First measurements, merged across targets by one rule (D18): a gain counts if it clears the noise floor and is at least 1% of the resolvable gain of the target (its mean minus its P30); target priority (net after penalty, net, physical, fraction dissolved), then gain per euro; each measurement once; no padding [m224]. The floor depends on how many inputs a measurement informs, so it differs between rows of one target. Costs are indicative (A28). The index is in percentage points of the resolvable gain per 1,000 EUR; it ranks within a target and is not a return.

| Rank | Measurement | Target on which it counts | Gain in planning P30 | Noise floor | Share of the resolvable gain | Indicative cost (EUR) | Ranking index (share per 1,000 EUR) |
|---|---|---|---|---|---|---|---|
| 1 | Soil heterogeneity pilot (30 cores, tracers) | Net after measurement penalty, year 30 | 1.2 t CO2e/ha | 0.0026 | 78.3% | 1,800 | 43.5 |
| 2 | Monitoring logistics log (first year: trips, distances, sample shipping) | Net removal, year 30 | 0.22 t CO2e/ha | 0.0016 | 81.5% | 200 | 407.5 |
| 3 | Topsoil CEC, base saturation and pH (24 composite samples) | Physical removal (alkalinity leaving 60 cm), year 30 | 0.0022 t CO2e/ha | 0.00006 | 14.3% | 1,260 | 11.3 |
| 4 | Bulk density and field water content (20 rings) | Physical removal (alkalinity leaving 60 cm), year 30 | 0.00029 t CO2e/ha | 0.00009 | 1.9% | 300 | 6.3 |
| 5 | Subsoil 20-60 cm CEC and bases (8 profiles x 2 depths) | Physical removal (alkalinity leaving 60 cm), year 30 | 0.00066 t CO2e/ha | 0.00009 | 4.3% | 720 | 6.0 |
| 6 | Rock dissolution: batch reactor series | Physical removal (alkalinity leaving 60 cm), year 30 | 0.0015 t CO2e/ha | 0.00004 | 9.7% | 2,750 | 3.5 |
| 7 | Rock in soil columns (rate and pH feedback) | Physical removal (alkalinity leaving 60 cm), year 30 | 0.0016 t CO2e/ha | 0.00009 | 10.2% | 5,500 | 1.9 |
| 8 | Lysimeters: drainage and nitrate (32, one year) | Physical removal (alkalinity leaving 60 cm), year 30 | 0.0020 t CO2e/ha | 0.00005 | 12.8% | 49,280 | 0.3 |

![Figure 9. Model 4: value of information for the net after the measurement penalty at year 30; the dotted marks are the noise floor.](../figures/fig_m4_voi.png)

Figure 9. Model 4: value of information for the net after the measurement penalty at year 30; the dotted marks are the noise floor.

Table 12. Gain in planning P30 for every candidate measurement on every target, with whether it clears that target's noise floor [m225]. Units are t CO2e/ha except the last column, a fraction.

| Measurement | Net after penalty, y30 | Net, y30 | Physical, y30 | Fraction dissolved, y10 |
|---|---|---|---|---|
| Monitoring logistics log (first year: trips, distances, sample shipping) | -0.0084 (no) | 0.22 (yes) | 0.00000 (no) | -0.00008 (no) |
| Feedstock replicate analyses and XRD (3 each) | -0.017 (no) | -0.0023 (no) | -0.00003 (no) | 0.00020 (no) |
| Bulk density and field water content (20 rings) | -0.00068 (no) | 0.0021 (no) | 0.00029 (yes) | 0.00060 (no) |
| Lysimeters: drainage and nitrate (32, one year) | 0.0045 (no) | 0.00024 (no) | 0.0020 (yes) | 0.00007 (no) |
| Topsoil CEC, base saturation and pH (24 composite samples) | 0.0024 (no) | 0.00046 (no) | 0.0022 (yes) | 0.0013 (yes) |
| Soil heterogeneity pilot (30 cores, tracers) | 1.2 (yes) | 0.00017 (no) | -0.00004 (no) | 0.00046 (no) |
| Rock in soil columns (rate and pH feedback) | 0.0022 (no) | 0.0013 (no) | 0.0016 (yes) | 0.049 (yes) |
| Rock dissolution: batch reactor series | 0.0011 (no) | 0.0011 (no) | 0.0015 (yes) | 0.055 (yes) |
| Subsoil 20-60 cm CEC and bases (8 profiles x 2 depths) | -0.0016 (no) | -0.00092 (no) | 0.00066 (yes) | 0.00007 (no) |
| Grazing offtake from farm records | 0.0014 (no) | 0.00066 (no) | 0.00004 (no) | 0.00037 (no) |

Three cautions apply. First, the gain per euro is a ranking index and not a return: at 40 t/ha the net balance is negative from planning P30 to P90, so no measurement changes the credits a trial would earn. Second, the estimate assumes each measurement removes all uncertainty in its inputs, which flatters the laboratory rate tests: the lab simulator in section 7 shows that a batch series leaves most of the field-rate uncertainty in place. Third, costs are indicative. The practical reading is that the cheap baseline measurements come first, that a pilot of soil heterogeneity and tracer levels decides whether a soil mass balance is worth attempting at all, and that a log of monitoring trips is the only way to replace the placeholder that drives the net.

## 7. Question (e): a forward model that updates as data arrive

### 7.1 The updater

`models/update_with_field_data.py` reads field and lab results from `data/field` (templates in `data/field/templates`, instructions in `data/field/README.md`) and updates the model in two stages (D17). Measurements of a single input, such as baseline CEC, base saturation, pH, bulk density, subsoil bases, feedstock analyses, soil heterogeneity or a mesocosm rate, update that input's prior exactly on a fine grid. Measurements that need the soil model, such as drainage, the pH change against control, the dissolution visible to soil mass balance or cation export from lysimeters, then reweight the Monte Carlo sample through the Model 2 emulator. The script writes the prior and updated percentiles of every input and of net removal, and a file of proposed prior overrides that a person must review before it is applied. It never changes the priors itself.

No real observations exist (0 [m226] on disk), so the updater was tested on synthetic data drawn from a known truth (A37). It updated 10 [m227] inputs; the 90% interval of each narrowed to a median of 0.19 [m228] of its prior width, and the truth lay inside the updated 90% interval for 100% [m229] of them. The effective sample size after the model-based stage was 1,618 [m230] of 10,000 [m231] draws. Net removal at year 30 hardly moved: prior -1.35 / -1.09 / -0.55 [m232], updated -1.39 / -1.11 / -0.57 [m233] (P30 / P50 / P90; synthetic truth -1.10 [m234]). That is the expected result: the synthetic soil and rock data sharpen the soil terms, but net removal is set by monitoring emissions, which only a logistics record can inform.

![Figure 10. Updater self-test on synthetic data (not field results): priors and updated distributions of the inputs, and net removal.](../figures/fig_update_selftest.png)

Figure 10. Updater self-test on synthetic data (not field results): priors and updated distributions of the inputs, and net removal.

### 7.2 Lab tests before the field

`models/lab_simulator.py` predicts what batch reactors, soil columns and mesocosms would show before they are run, and `report/lab_test_plan.md` turns that into a plan. Batch reactors (pH-stat, three pH values, five sampling times, three replicates) recover the pH order of dissolution with a standard error near 0.020 [m235] in the reactor. With an allowance of 0.05 for the step from a stirred reactor to soil (config `lab.lab_order_extra_sd`), the order's SD narrows from 0.115 [m236] to 0.049 [m237]. Batch reactors inform the field rate only through the lab-to-field factor (White and Brantley 2003; A36). Soil columns flushed with three years of drainage in 16 weeks retain 100.0% [m238] of the released charge at 40 t/ha and leach 0.0% [m239]: a column test confirms retention and will not show alkalinity export. Mesocosms run for 12 months release 3.2% [m240] of the rock at 40 t/ha and 2.9% [m241] at 100 t/ha and raise base saturation in 0-10 cm by 0.075 and 0.172 [m242] and pH by 0.13 and 0.30 [m243]. The smallest number of mesocosms per treatment that gives 80% power on base saturation at 40 t/ha is 3 [m244].

Table 13. Mesocosms after 12 months with homogenised soil: power at alpha 0.05 and what the test would teach about the field rate (prior SD of log10 rate 0.289) [m245].

| Rate (t/ha) | Mesocosms per treatment | Power, base saturation | Power, pH | SD of log10 field rate after the test |
|---|---|---|---|---|
| 40 | 3 | 0.98 | 0.81 | 0.151 |
| 40 | 4 | 1.00 | 0.93 | 0.147 |
| 40 | 6 | 1.00 | 0.99 | 0.143 |
| 40 | 8 | 1.00 | 1.00 | 0.141 |
| 100 | 3 | 1.00 | 1.00 | 0.137 |
| 100 | 4 | 1.00 | 1.00 | 0.136 |
| 100 | 6 | 1.00 | 1.00 | 0.135 |
| 100 | 8 | 1.00 | 1.00 | 0.135 |

![Figure 11. Lab simulator: predicted batch release curves, column mass balance and mesocosm power.](../figures/fig_lab_overview.png)

Figure 11. Lab simulator: predicted batch release curves, column mass balance and mesocosm power.

The recalibration path was tested by simulating 25 [m246] batch data sets at each of three true parameter sets and fitting them. The largest bias was 0.004 [m247] in the order and 0.004 [m248] in log10 of the lab rate. The nominal 95% interval from the plain reactor-level bootstrap covered the truth in 80% to 88% [m249] of sets for the order and 88% to 96% [m250] for the rate (lowest to highest of the three truths). A coverage figure from 25 sets has a sampling error of about 4 points. The interval for the order is therefore too narrow: 9 reactors leave only 6 [m251] replicate degrees of freedom. The standard error passed to the updater is widened by 1.25 [m252] (the t multiplier over 1.96), which gives coverage of 84% to 100% [m253] for the order and 96% [m254] for the rate. The spread of the fitted order across sets (0.019 to 0.021 [m255]) is close to the mean bootstrap standard error (0.018 to 0.021 [m256]), so the standard error is unbiased and only uncertain. In the update itself the allowance for the step from reactor to soil is larger than either.

Answer to (e). The forward model exists, runs from one command and has been shown to recover a known truth from synthetic data. The order of work it supports is: baseline soil and feedstock replicates, then mesocosms for the field rate, then lysimeters and repeated soil rounds, with the updater run after each.

## 8. A second perspective: proton budget, biochar and rock-char

At the user's request the model was given biochar and rock-char parameters and a second way of looking at the problem (D16). The second view is a proton budget: rock alkalinity, less the acidity from nitrate leaching, fills the soil's exchange acidity like a piston, and carbonic alkalinity leaves 60 cm only once the fill passes 70 to 100% of the capacity. It needs no PHREEQC, runs in seconds, and keeps rock alkalinity and biochar carbon in separate ledgers with separate durability (D7).

Table 14. Proton-budget ledger: onset of alkalinity export below 60 cm [m257]. A quick screen, not a forecast: see text.

| Scenario | Product (t/ha) | Chance export has begun by year 30 | By year 100 | Year export begins (P10 / P50 / P90) |
|---|---|---|---|---|
| Rock only | 40 | 0.21 | 0.33 | 16 / none in 300 years / none in 300 years |
| Rock only | 100 | 0.76 | 0.96 | 5 / 15 / 55 |
| Rock plus lime (2 t/ha) | 40 | 0.30 | 0.44 | 11 / none in 300 years / none in 300 years |
| Rock plus lime (2 t/ha) | 100 | 0.81 | 0.97 | 4 / 12 / 47 |
| Rock plus biochar (5-20 t/ha) | 40 | 0.24 | 0.36 | 14 / none in 300 years / none in 300 years |
| Rock plus biochar (5-20 t/ha) | 100 | 0.79 | 0.97 | 4 / 14 / 50 |
| Rock-char blend (10-30% biochar) | 40 | 0.13 | 0.19 | 24 / none in 300 years / none in 300 years |
| Rock-char blend (10-30% biochar) | 100 | 0.68 | 0.89 | 5 / 19 / 123 |

![Figure 12. Proton budget at 40 t/ha (median draw) and the PHREEQC amendment runs: fraction of rock dissolved with lime, biochar and a rock-char blend.](../figures/fig_rc_proton_budget.png)

Figure 12. Proton budget at 40 t/ha (median draw) and the PHREEQC amendment runs: fraction of rock dissolved with lime, biochar and a rock-char blend.

The ledger and PHREEQC seem to disagree: at 100 t/ha the ledger has export under way by year 30 in 76% [m258] of draws, while the PHREEQC column at 100 t/ha has exported 0.5% [m259] of the released charge. They measure different things (onset against amount), so the ledger's rule was applied to the 300 PHREEQC runs themselves (`models/ledger_check.py`). For the 34 [m260] runs at 60 to 100 t/ha, the ledger's own release, first order with no dependence on pH, dissolves 65% [m261] of the rock by year 30 where PHREEQC dissolves 32% [m262] (medians), because in PHREEQC the rising pH slows the rock. Fed with the PHREEQC release, the ledger has export begun by year 30 in 12% [m263] of those runs, against 53% [m264] with its own release, and its exported share at year 30 is 0.0% / 0.6% [m265] (P50 / P90) beside PHREEQC's 0.2% / 2.6% [m266]; with its own release it would be 3.6% / 44.7% [m267]. Most of the disagreement is therefore about how much rock dissolves, not about storage.

Two differences remain, and they point in opposite directions. At high rates the ledger brings export forward because it leaves out the slowing of dissolution as pH rises, so its breakthrough years are the earliest plausible and not the expected. At 1 to 10 t/ha the soil stays acid, PHREEQC dissolves more rock than the ledger (75% [m268] against 63% [m269] by year 30), and exchange equilibrium lets a little alkalinity through before the sites are full (1.3% [m270] of the release at the median) where the piston rule lets none. The ledger is a quick screen for when export could begin at high rates; it is not a bound on the amount exported at any rate.

Table 15. Ledger against PHREEQC on the same 300 hypercube runs, fill fraction 0.85 [m271]. The fill ratio is net alkalinity added divided by the exchange acidity of 0-60 cm.

| Rates | Runs | Dissolved by year 30: PHREEQC / ledger | Fill ratio at year 30 with PHREEQC release (P50 / P90) | Same with ledger release | Export share, PHREEQC (P50 / P90) | Export share, ledger rule on PHREEQC release (P50 / P90) |
|---|---|---|---|---|---|---|
| 1-10 t/ha | 150 | 0.75 / 0.63 | -0.05 / 0.04 | -0.06 / 0.04 | 0.013 / 0.032 | 0.000 / 0.000 |
| 10-60 t/ha | 116 | 0.48 / 0.58 | 0.19 / 0.50 | 0.25 / 0.79 | 0.004 / 0.026 | 0.000 / 0.000 |
| 60-100 t/ha | 34 | 0.32 / 0.65 | 0.45 / 0.85 | 0.88 / 1.60 | 0.003 / 0.026 | 0.000 / 0.006 |

### Biochar and rock-char

In the PHREEQC amendment runs, co-applied lime or alkaline biochar raises soil pH and so slows the rock: at 40 t/ha the fraction dissolved by year 30 is 0.38 [m272] for rock alone, 0.31 [m273] with 2 t/ha of lime, 0.36 [m274] with central biochar, and 0.41 [m275] for a rock-char blend (which carries less rock). Exported shares at year 30 stay between 0.5% and 0.8% in every amendment run [m276], so no tested amendment unlocks export within 30 years. Biochar does bring its own carbon: 10 t/ha holds 13.8 [m277] to 31.8 [m278] t CO2/ha after 100 years (P10 to P90, gross of production emissions; Woolf et al. 2021; A34), and by simple extrapolation 2.6 [m279] to 10.4 [m280] after 1,000 years. That is a different pool with a different durability and a different protocol; it must not be added to the weathering ledger.

Biochar also interferes with the soil mass balance. Its ash carries base cations without the rock's tracer, so a mass balance that ignores it misreads them: the bias is 3.2% [m281] of the rock's cations at 40 t/ha and 126% [m282] at 1 t/ha (medians). Any co-applied amendment must be analysed like the feedstock (question 13 for Isometric). In the trial statistics, a rock by biochar interaction is hard to detect even in the best case: power at year 10 is 0.35 [m283] for pH and 0.01 [m284] for base saturation.

![Figure 13. Carbon ledger at 40 t/ha of product: rock alkalinity and biochar carbon kept as separate pools.](../figures/fig_rc_carbon_ledger.png)

Figure 13. Carbon ledger at 40 t/ha of product: rock alkalinity and biochar carbon kept as separate pools.

## 9. The explorer

`report/interactive/explorer.html` is a single offline file in black and white with seven tabs: soil profile over time, a what-if panel on the Model 2 emulator, net removal (with the first-measurements list of section 6 as the default view of its value-of-information panel), rock-char and biochar, lab mode, trial statistics and an About tab. It embeds 54 [m285] PHREEQC scenarios and a 1,215 [m286]-point emulator grid; 6.8% [m287] of grid points lie outside the range the emulator was trained on and are flagged as such in the page. It carries no raw feedstock values.

## 10. The three assumptions that matter most

1. **Monitoring emissions of 0.005 to 0.05 t CO2e/ha/yr (A26).** A placeholder with no site record behind it. It explains 0.95 [m288] of the variance of net removal at year 30 and sets how negative the net is. A logistics log from the first year replaces it.
2. **The Andosol's exchange capacity and how it grows with pH (A10, A11, A31).** No table of CEC at pH 7, effective CEC or variable charge was obtained for the site's soils; Model 2 uses one exchanger per layer calibrated to literature ranges (Madeira et al. 2003; Auxtero et al. 2004). The finding that cations stay sorbed for 30 years rests on this capacity. In the proton budget the subsoil's variable charge carries a total Sobol index of 0.70 [m289] for the year export begins. Baseline CEC, base saturation and subsoil profiles replace it.
3. **Soil tracer level and soil heterogeneity (A15, A16, A29, A33).** Whether the trial soils are closer to the basaltic or the trachytic endmember decides whether a soil mass balance can work at all, and soil heterogeneity explains 0.94 [m290] of the variance of the net after the measurement penalty. Neither has been measured at the site. A 30-core pilot replaces both.

Other limits to keep in mind: the dissolution rate is a field-scale prior spanning more than an order of magnitude; the emulator reproduces the mean of the small export term but not single draws (correlation 0.24 [m291] on held-out runs, D14); organic acids, preferential flow and secondary clay formation are not modelled (A31); and the documents not fetched are listed in A5. Each of these is smaller than the three above for the questions asked.

## 11. Verification

Table 16. Checks run on this build. Test names refer to the `tests` folder.

| Check | Result |
|---|---|
| pytest | 38 passed, 0 failed, 0 skipped (last full run before this build: 4 December 2026, 01:00) |
| Forward and inverse soil mass balance (`test_model1.py`) | Exact round trip; density-invariant; reproduces the published Mg-based dissolved fraction of Dietzen et al. 2026 and the consistency of Suhrhoff et al. 2025 Table 2 |
| PHREEQC base-cation conservation (`test_model2.py`) | Largest relative mass-balance error over all Model 2 runs 0.023 [m292]; amendment runs 0.0029 [m293] |
| Efficiency factor of Method B (`test_model2.py`) | End points and the laboratory to in-situ pH pair published in Dietzen et al. 2026 for the factor of Dietzen and Rosing 2023 reproduced |
| Equation 4, value of information and ledger (`test_model4.py`) | Net equals stored minus emissions; the measurement penalty is never negative; a dummy measurement stays under the noise floor; the merged list follows its rule; the piston conserves charge |
| Report (`test_report.py`) | Ten tagged numbers re-read from their source files; Markdown, PDF, summary, lab plan, README and explorer scanned for long dashes and local paths |
| Emulator against direct PHREEQC runs at random Monte Carlo draws | Largest error in the dissolved fraction at year 30: 0.053 [m294]; mean exported share PHREEQC against emulator 0.0021 / 0.0026 [m295] |
| Ocean factor (`test_model3.py`) | Equals the numerical derivative of DIC with respect to alkalinity; falls with temperature |
| Updater (`test_update_lab.py`) | Grid posterior matches the analytical answer; lysimeter units; synthetic truth recovered |
| DOI check against Crossref and DataCite (`tools/check_dois.py`) | 33 of 33 DOIs in the reference registry (`models/references.py`, which holds every source cited here) resolve to the cited title and year; none failed. For 1 of them the year comes from the series information of the record, because the registered year is the year the article was put online (see the `note` column of the file) |
| Non-disclosure scan (`test_nda.py`) | Tracked files, git history and this PDF scanned for names and raw feedstock values; the same scan runs before every commit (`tools/pre-commit`) |

A spot-check test (`tests/test_report.py`) draws ten tagged numbers from Appendix A at random with a fixed seed, reads each again from its source file and compares it with the text. The DOI check asks Crossref, or DataCite where the DOI is registered there, for the title and year of every DOI in the reference registry and compares them with ours (`data/derived/doi_check.csv`). Sources without a DOI (protocol documents, software manuals, the 1977 soil survey) are not covered by it.

## 12. Files and how to rerun

Table 17. Main files. Raw inputs, including the feedstock analysis, are in `data/raw`, which is not in git.

| File or folder | What it is |
|---|---|
| `run_all.py` | Runs every step in order with fixed seeds, then the tests. `--quick` gives a fast, coarse run. |
| `config.yaml` | All priors, design choices, costs and lab settings, each with units and source. |
| `models/` | Model 1 to 4, rock-char, trial statistics, lab simulator, updater, explorer and report builders. |
| `data/derived/` | Every table behind this report, and `results.json` with the headline numbers of each module. |
| `data/field/` | Templates and instructions for field and lab data; the updater reads from here. |
| `report/protocol_requirements.md` | Protocol requirements table and the questions for Isometric. |
| `report/lab_test_plan.md` | Lab test plan produced by the lab simulator. |
| `report/interactive/explorer.html` | Offline explorer. |
| `ASSUMPTIONS.md`, `DECISIONS.md` | Every assumption (A1 to A38) and decision (D1 to D19) with its reason. |
| `README.md` | How to run, what is where, and the three assumptions that matter most. |
| `tests/` | pytest checks, including the non-disclosure scan of files, history and this PDF. |

To rerun everything: `.venv/bin/python run_all.py`. To update with field data: fill a template in `data/field`, then `.venv/bin/python run_all.py update`.

## Appendix A. Source of every tagged number

Table 18. Every number tagged in the text, with the file and key it was read from at build time.

| Tag | File in data/derived | Key, or row filter and columns | As shown |
|---|---|---|---|
| m1 | `model4_summary.csv` | case=40t_N50_A_net; metric=tau; year=10 \| P30, P50, P90 | 15% / 21% / 36% |
| m2 | `model4_summary.csv` | case=40t_N50_A_net; metric=tau; year=30 \| P30, P50, P90 | 34% / 43% / 63% |
| m3 | `results.json` | model2 > sorb_share_40t > 30 | 99.3% |
| m4 | `results.json` | model2 > export_share_40t > 30 | 0.6% |
| m5 | `results.json` | model2 > lhs_export_share_y30_p10_p50_p90 | 0.0% / 0.7% / 3.0% |
| m6 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.3% |
| m7 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=1 \| P30 | -0.34 |
| m8 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P30 | -1.36 |
| m9 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=1 \| P90 | -0.20 |
| m10 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P90 | -0.55 |
| m11 | `results.json` | model4 > sobol_top5_net_y30 > 0 > 1 | 0.95 |
| m12 | `model4_summary.csv` | case=40t_N50_A_net; metric=physical; year=30 \| P30, P50, P90 | 0.011 / 0.019 / 0.056 |
| m13 | `results.json` | model1 > ti_contrast_p50_basaltic | 1.2 |
| m14 | `model1_min_detectable_tau.csv` | parent=basaltic; rate_t_ha=100; cv=0.15; depth_m=0.1; post_add=1.0; n=30 \| mdtau | 0.50 |
| m15 | `results.json` | model1 > ti_contrast_p50_trachytic | 4.0 |
| m16 | `model1_min_detectable_tau.csv` | parent=trachytic; rate_t_ha=40; cv=0.15; depth_m=0.1; post_add=1.0; n=30 \| mdtau | 0.45 |
| m17 | `results.json` | trial_statistics > visible_dissolution_0_10cm_rock40 > 10 | 1.2% |
| m18 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 3 | 0.06 |
| m19 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 10 | 0.07 |
| m20 | `results.json` | trial_statistics > holm_bs_power_planned_rock40 > 3 | 1.00 |
| m21 | `results.json` | trial_statistics > holm_ph_power_planned_rock40 > 3 | 0.94 |
| m22 | `results.json` | model3 > eta_river_used | 0.99 |
| m23 | `results.json` | model3 > eta_ocean_p5_p30_p50_p95 > 2 | 0.839 |
| m24 | `results.json` | model3 > eta_total_p5_p30_p50_p95 > 0 | 0.827 |
| m25 | `results.json` | model3 > eta_total_p5_p30_p50_p95 > 3 | 0.834 |
| m26 | `model4_first_measurements.csv` | first five rows | table |
| m27 | `results.json` | lab > batch_order_sd_prior_after > 0 | 0.115 |
| m28 | `results.json` | lab > batch_order_sd_prior_after > 1 | 0.049 |
| m29 | `results.json` | lab > batch_field_log10k_sd_prior_after > 0 | 0.289 |
| m30 | `results.json` | lab > batch_field_log10k_sd_prior_after > 1 | 0.258 |
| m31 | `results.json` | lab > mesocosm_field_log10k_sd_after_100t_n4 | 0.136 |
| m32 | `results.json` | model1 > appendix3_samples_per_treatment | 35 |
| m33 | `model1_min_detectable_tau.csv` | parent=trachytic; rate_t_ha=80; cv=0.15; depth_m=0.1; post_add=1.0; n=30 \| mdtau | 0.40 |
| m34 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m35 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.3% |
| m36 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=1 \| P30 | -0.34 |
| m37 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=10 \| P30 | -0.64 |
| m38 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P30 | -1.36 |
| m39 | `results.json` | model4 > n_mc | 10,000 |
| m40 | `results.json` | phase2 > rain_mm | 1,365 / 1,975 / 2,564 |
| m41 | `results.json` | phase2 > drainage_mm | 392 / 1,157 / 1,935 |
| m42 | `results.json` | phase2 > cec7_range | 8.7 / 17.9 / 43.1 |
| m43 | `results.json` | phase2 > ecec_range | 6.7 / 10.0 / 16.7 |
| m44 | `results.json` | phase2 > q_eta15_all > 0 | 0.27 |
| m45 | `results.json` | phase2 > q_eta2_all > 0 | 0.36 |
| m46 | `results.json` | phase2 > na_k_share_of_charge | 0.18 |
| m47 | `results.json` | model4 > potential_t_co2_ha_40t_p50 | 15.0 |
| m48 | `results.json` | model1 > app_cv | 0.15 |
| m49 | `results.json` | model1 > fs_rel_err | 0.10 |
| m50 | `model1_tracer_contrast.csv` | all rows | table |
| m51 | `model1_min_detectable_tau.csv` | cv 0.15, depth 0.1 m, post_add 1.0 | table |
| m52 | `results.json` | model1 > appendix3_samples_per_treatment | 35 |
| m53 | `results.json` | model1 > power_tau025_basaltic_40t_n30 | 0.03 |
| m54 | `results.json` | model1 > power_tau025_trachytic_40t_n30 | 0.37 |
| m55 | `results.json` | model1 > power_tau05_basaltic_100t_n30 | 0.81 |
| m56 | `results.json` | model1 > power_tau05_trachytic_100t_n30 | 0.99 |
| m57 | `results.json` | model1 > prior_power_share_ge80_basaltic | 0.00 |
| m58 | `results.json` | model1 > prior_power_share_ge80_trachytic | 0.00 |
| m59 | `results.json` | model1 > mdtau_100t_basaltic_range_sens | 0.40 to 0.65 |
| m60 | `results.json` | model1 > mdtau_100t_trachytic_range_sens | 0.20 to 0.35 |
| m61 | `results.json` | trial_statistics > visible_dissolution_0_10cm_rock40 > 3 | 0.1% |
| m62 | `results.json` | trial_statistics > visible_dissolution_0_10cm_rock40 > 5 | 0.3% |
| m63 | `results.json` | trial_statistics > visible_dissolution_0_10cm_rock40 > 10 | 1.2% |
| m64 | `results.json` | trial_statistics > visible_dissolution_0_10cm_rock100 > 10 | 3.4% |
| m65 | `results.json` | trial_statistics > n_sim | 400 |
| m66 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 1 | 0.06 |
| m67 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 3 | 0.06 |
| m68 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 5 | 0.06 |
| m69 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 10 | 0.07 |
| m70 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock100 > 1 | 0.06 |
| m71 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock100 > 3 | 0.06 |
| m72 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock100 > 5 | 0.04 |
| m73 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock100 > 10 | 0.04 |
| m74 | `results.json` | trial_statistics > protocol_ttest_power_small_plots_rock40 > 1 | 0.05 |
| m75 | `results.json` | trial_statistics > protocol_ttest_power_small_plots_rock40 > 3 | 0.05 |
| m76 | `results.json` | trial_statistics > protocol_ttest_power_small_plots_rock40 > 5 | 0.06 |
| m77 | `results.json` | trial_statistics > protocol_ttest_power_small_plots_rock40 > 10 | 0.07 |
| m78 | `results.json` | trial_statistics > holm_bs_power_planned_rock40 > 1 | 0.60 |
| m79 | `results.json` | trial_statistics > holm_bs_power_planned_rock40 > 3 | 1.00 |
| m80 | `results.json` | trial_statistics > holm_bs_power_planned_rock40 > 5 | 1.00 |
| m81 | `results.json` | trial_statistics > holm_bs_power_planned_rock40 > 10 | 1.00 |
| m82 | `results.json` | trial_statistics > holm_ph_power_planned_rock40 > 1 | 0.35 |
| m83 | `results.json` | trial_statistics > holm_ph_power_planned_rock40 > 3 | 0.94 |
| m84 | `results.json` | trial_statistics > holm_ph_power_planned_rock40 > 5 | 0.99 |
| m85 | `results.json` | trial_statistics > holm_ph_power_planned_rock40 > 10 | 1.00 |
| m86 | `results.json` | trial_statistics > manova_power_planned > 1 | 0.76 |
| m87 | `results.json` | trial_statistics > manova_power_planned > 3 | 0.97 |
| m88 | `results.json` | trial_statistics > manova_power_planned > 5 | 1.00 |
| m89 | `results.json` | trial_statistics > manova_power_planned > 10 | 1.00 |
| m90 | `stats_feasibility.csv` | layout=planned_5x4_80m \| area_needed_ha | 15.5 |
| m91 | `results.json` | trial_statistics > plots_fit_10ha_by_side > 80 | 12 |
| m92 | `stats_feasibility.csv` | layout=fits_10ha_4x3_80m \| area_needed_ha | 9.3 |
| m93 | `stats_feasibility.csv` | layout=small_plots_5x6_48m \| area_needed_ha | 9.4 |
| m94 | `stats_feasibility.csv` | layout=biochar_2x2_4blocks_48m \| area_needed_ha | 5.0 |
| m95 | `results.json` | trial_statistics > wilcoxon_4_plots_max_power | 0.00 |
| m96 | `results.json` | trial_statistics > mixed_vs_plot_mean_same_decision | 90% |
| m97 | `stats_variance_components.csv` | layout=planned_5x4_80m; year=5; var_ratio=0.25 \| true_between_plot_share | 0.20 |
| m98 | `stats_variance_components.csv` | layout=planned_5x4_80m; year=5; var_ratio=0.25 \| est_share_p10, est_share_p90 | 0.00 to 0.38 |
| m99 | `results.json` | model2 > release_frac_40t > 1 | 3.2% |
| m100 | `results.json` | model2 > release_frac_40t > 10 | 21.1% |
| m101 | `results.json` | model2 > release_frac_40t > 30 | 37.9% |
| m102 | `results.json` | model2 > ph_top_insitu_start | 5.08 |
| m103 | `results.json` | model2 > ph_top_insitu_40t > 10 | 5.44 |
| m104 | `results.json` | model2 > ph_top_insitu_40t > 30 | 5.72 |
| m105 | `results.json` | model2 > ph_top_insitu_ctrl_y30 | 4.56 |
| m106 | `results.json` | model2 > sorb_share_40t > 10 | 99.9% |
| m107 | `results.json` | model2 > sorb_share_40t > 30 | 99.3% |
| m108 | `results.json` | model2 > export_share_40t > 30 | 0.6% |
| m109 | `results.json` | model2 > export_share_100t > 30 | 0.5% |
| m110 | `results.json` | model2 > export_share_1t_y30 | 1.5% |
| m111 | `results.json` | model2 > acid_capacity_top_eq_ha_central | 144,000 |
| m112 | `results.json` | model2 > acid_capacity_sub_eq_ha_central | 146,200 |
| m113 | `results.json` | model2 > release_40t_y1_eq_ha | 10,800 |
| m114 | `results.json` | model2 > lhs_sorb_share_y30_p10_p50_p90 | 96.8% / 99.2% / 99.9% |
| m115 | `results.json` | model2 > lhs_export_share_y30_p10_p50_p90 | 0.0% / 0.7% / 3.0% |
| m116 | `results.json` | model2 > low_rain_export_share_40t_y30 | 0.2% |
| m117 | `results.json` | model2 > si_calcite_max | -2.91 |
| m118 | `results.json` | model2 > marine_anion_flux_eq_ha_yr_control | 6,020 |
| m119 | `results.json` | model2 > method_b_insitu_40t > 1 | 0.41 |
| m120 | `results.json` | model2 > method_b_insitu_40t > 30 | 0.94 |
| m121 | `results.json` | model2 > method_b_lab_40t > 1 | 0.81 |
| m122 | `results.json` | model2 > method_b_lab_40t > 30 | 1.00 |
| m123 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m124 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.3% |
| m125 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P30, P50, P90 | -1.36 / -1.10 / -0.55 |
| m126 | `model4_summary.csv` | case=40t_N50_A_absolute; metric=credit_frac; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m127 | `model4_summary.csv` | case=40t_N50_A_absolute; metric=credit_frac; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m128 | `model4_summary.csv` | case=40t_N50_A_absolute; metric=net; year=30 \| P30, P50, P90 | -1.38 / -1.11 / -0.56 |
| m129 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=credit_frac; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m130 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=credit_frac; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.3% |
| m131 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net; year=30 \| P30, P50, P90 | -1.36 / -1.10 / -0.55 |
| m132 | `model4_summary.csv` | case=40t_N50_B_insitu_gross; metric=credit_frac; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m133 | `model4_summary.csv` | case=40t_N50_B_insitu_gross; metric=credit_frac; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m134 | `model4_summary.csv` | case=40t_N50_B_insitu_gross; metric=net; year=30 \| P30, P50, P90 | -1.38 / -1.11 / -0.56 |
| m135 | `model4_summary.csv` | case=40t_N50_B_lab_net; metric=credit_frac; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m136 | `model4_summary.csv` | case=40t_N50_B_lab_net; metric=credit_frac; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.3% |
| m137 | `model4_summary.csv` | case=40t_N50_B_lab_net; metric=net; year=30 \| P30, P50, P90 | -1.36 / -1.10 / -0.55 |
| m138 | `model4_summary.csv` | case=40t_N50_B_lab_gross; metric=credit_frac; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m139 | `model4_summary.csv` | case=40t_N50_B_lab_gross; metric=credit_frac; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m140 | `model4_summary.csv` | case=40t_N50_B_lab_gross; metric=net; year=30 \| P30, P50, P90 | -1.37 / -1.10 / -0.56 |
| m141 | `model4_summary.csv` | case=40t_N50_C; metric=credit_frac; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m142 | `model4_summary.csv` | case=40t_N50_C; metric=credit_frac; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m143 | `model4_summary.csv` | case=40t_N50_C; metric=net; year=30 \| P30, P50, P90 | -1.38 / -1.11 / -0.56 |
| m144 | `results.json` | model3 > eta_river_used | 0.990 |
| m145 | `results.json` | model3 > drainage_alk_meq_l > 40 t/ha, year 30 (Model 2) | 0.013 |
| m146 | `results.json` | model3 > max_si_calcite_mix_model2_cases | -1.34 |
| m147 | `results.json` | model3 > eta_river_by_case > upper bound: all of year-1 release at 100 t/ha, 392 mm drainage | 0.31 |
| m148 | `results.json` | model3 > eta_ocean_p5_p30_p50_p95 > 0 | 0.835 |
| m149 | `results.json` | model3 > eta_ocean_p5_p30_p50_p95 > 3 | 0.842 |
| m150 | `results.json` | model3 > eta_ocean_warmest_month_p50 | 0.819 |
| m151 | `results.json` | model3 > eta_ocean_pco2_plus70_p50 | 0.852 |
| m152 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac; year=1 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m153 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m154 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.3% |
| m155 | `results.json` | model4 > ns_share_40t_p50 > 30 | 99.2% |
| m156 | `model4_summary.csv` | case=40t_N50_A_net; metric=tau; year=1 \| P30, P50, P90 | 0.019 / 0.031 / 0.068 |
| m157 | `model4_summary.csv` | case=40t_N50_A_net; metric=tau; year=3 \| P30, P50, P90 | 0.055 / 0.082 / 0.166 |
| m158 | `model4_summary.csv` | case=40t_N50_A_net; metric=tau; year=5 \| P30, P50, P90 | 0.087 / 0.124 / 0.237 |
| m159 | `model4_summary.csv` | case=40t_N50_A_net; metric=tau; year=10 \| P30, P50, P90 | 0.154 / 0.208 / 0.358 |
| m160 | `model4_summary.csv` | case=40t_N50_A_net; metric=tau; year=30 \| P30, P50, P90 | 0.337 / 0.428 / 0.627 |
| m161 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=1 \| P30, P50, P90 | 0.000 / 0.000 / 0.000 |
| m162 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=3 \| P30, P50, P90 | 0.000 / 0.000 / 0.000 |
| m163 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=5 \| P30, P50, P90 | 0.000 / 0.000 / 0.000 |
| m164 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=10 \| P30, P50, P90 | 0.000 / 0.000 / 0.000 |
| m165 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=30 \| P30, P50, P90 | 0.000 / 0.000 / 0.015 |
| m166 | `model4_summary.csv` | case=40t_N50_A_net; metric=physical; year=1 \| P30, P50, P90 | 0.000 / 0.000 / 0.000 |
| m167 | `model4_summary.csv` | case=40t_N50_A_net; metric=physical; year=3 \| P30, P50, P90 | 0.000 / 0.000 / 0.000 |
| m168 | `model4_summary.csv` | case=40t_N50_A_net; metric=physical; year=5 \| P30, P50, P90 | 0.000 / 0.000 / 0.000 |
| m169 | `model4_summary.csv` | case=40t_N50_A_net; metric=physical; year=10 \| P30, P50, P90 | 0.000 / 0.000 / 0.001 |
| m170 | `model4_summary.csv` | case=40t_N50_A_net; metric=physical; year=30 \| P30, P50, P90 | 0.011 / 0.019 / 0.056 |
| m171 | `model4_summary.csv` | case=40t_N50_A_net; metric=emissions; year=1 \| P30, P50, P90 | 0.26 / 0.30 / 0.40 |
| m172 | `model4_summary.csv` | case=40t_N50_A_net; metric=emissions; year=3 \| P30, P50, P90 | 0.31 / 0.36 / 0.47 |
| m173 | `model4_summary.csv` | case=40t_N50_A_net; metric=emissions; year=5 \| P30, P50, P90 | 0.36 / 0.41 / 0.54 |
| m174 | `model4_summary.csv` | case=40t_N50_A_net; metric=emissions; year=10 \| P30, P50, P90 | 0.46 / 0.55 / 0.75 |
| m175 | `model4_summary.csv` | case=40t_N50_A_net; metric=emissions; year=30 \| P30, P50, P90 | 0.84 / 1.11 / 1.64 |
| m176 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=1 \| P30, P50, P90 | -0.34 / -0.30 / -0.20 |
| m177 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=3 \| P30, P50, P90 | -0.40 / -0.36 / -0.25 |
| m178 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=5 \| P30, P50, P90 | -0.47 / -0.41 / -0.28 |
| m179 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=10 \| P30, P50, P90 | -0.64 / -0.55 / -0.35 |
| m180 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P30, P50, P90 | -1.36 / -1.10 / -0.55 |
| m181 | `model4_summary.csv` | case=40t_N50_A_net; metric=cert_floor; year=1 \| P30, P50, P90 | -0.34 / -0.30 / -0.20 |
| m182 | `model4_summary.csv` | case=40t_N50_A_net; metric=cert_floor; year=3 \| P30, P50, P90 | -0.40 / -0.36 / -0.25 |
| m183 | `model4_summary.csv` | case=40t_N50_A_net; metric=cert_floor; year=5 \| P30, P50, P90 | -0.47 / -0.41 / -0.28 |
| m184 | `model4_summary.csv` | case=40t_N50_A_net; metric=cert_floor; year=10 \| P30, P50, P90 | -0.64 / -0.55 / -0.35 |
| m185 | `model4_summary.csv` | case=40t_N50_A_net; metric=cert_floor; year=30 \| P30, P50, P90 | -1.38 / -1.11 / -0.56 |
| m186 | `model4_summary.csv` | case=40t_N50_A_net; metric=cert; year=1 \| P30, P50, P90 | -10.37 / -9.94 / -4.25 |
| m187 | `model4_summary.csv` | case=40t_N50_A_net; metric=cert; year=3 \| P30, P50, P90 | -9.97 / -9.34 / -4.05 |
| m188 | `model4_summary.csv` | case=40t_N50_A_net; metric=cert; year=5 \| P30, P50, P90 | -9.61 / -8.84 / -3.81 |
| m189 | `model4_summary.csv` | case=40t_N50_A_net; metric=cert; year=10 \| P30, P50, P90 | -8.98 / -8.32 / -3.50 |
| m190 | `model4_summary.csv` | case=40t_N50_A_net; metric=cert; year=30 \| P30, P50, P90 | -8.88 / -8.21 / -3.46 |
| m191 | `model4_summary.csv` | case=40t_N50_A_net; metric=e_haulage; year=30 \| P30, P50, P90 | 0.074 / 0.098 / 0.170 |
| m192 | `model4_summary.csv` | case=40t_N50_A_net; metric=e_spreading; year=30 \| P30, P50, P90 | 0.055 / 0.070 / 0.100 |
| m193 | `model4_summary.csv` | case=40t_N50_A_net; metric=e_feedstock; year=30 \| P30, P50, P90 | 0.060 / 0.100 / 0.179 |
| m194 | `model4_summary.csv` | case=40t_N50_A_net; metric=e_monitoring; year=30 \| P30, P50, P90 | 0.565 / 0.835 / 1.368 |
| m195 | `model4_summary.csv` | case=40t_N50_A_net; metric=emissions; year=30 \| P30, P50, P90 | 0.840 / 1.109 / 1.642 |
| m196 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=30 \| P30, P50, P90 | 0.000 / 0.000 / 0.015 |
| m197 | `results.json` | model4 > potential_t_co2_ha_40t_p50 | 15.0 |
| m198 | `model4_summary.csv` | case=40t_N50_A_net; metric=physical; year=30 \| P30, P50, P90 | 0.011 / 0.019 / 0.056 |
| m199 | `model4_summary.csv` | case=40t_N50_A_net; metric=physical_net; year=30 \| P30, P50, P90 | -1.35 / -1.08 / -0.54 |
| m200 | `model4_summary.csv` | case=40t_N50_A_net; metric=emissions; year=30 \| P30, P50, P90 | 0.84 / 1.11 / 1.64 |
| m201 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=1 \| P30 | -0.34 |
| m202 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P30 | -1.36 |
| m203 | `model4_sobol_y30.csv` | top 5 by total index | table |
| m204 | `model4_sobol_cert_y30.csv` | top 3 by total index | table |
| m205 | `model4_sobol_physical_y10.csv` | top 5 by total index | table |
| m206 | `results.json` | model4 > se_stored_40t_basaltic_p50_y30 | 13.7 |
| m207 | `results.json` | model4 > se_stored_40t_trachytic_p50_y30 | 2.5 |
| m208 | `model4_summary.csv` | case=1t_N50_A_net; metric=tau; year=30 \| P30, P50, P90 | 0.59 / 0.73 / 1.00 |
| m209 | `model4_summary.csv` | case=1t_N50_A_net; metric=physical; year=30 \| P30, P50, P90 | 0.001 / 0.001 / 0.003 |
| m210 | `model4_summary.csv` | case=1t_N50_A_net; metric=emissions; year=30 \| P30, P50, P90 | 0.57 / 0.84 / 1.37 |
| m211 | `model4_summary.csv` | case=1t_N50_A_net; metric=net; year=30 \| P30, P50, P90 | -1.11 / -0.84 / -0.29 |
| m212 | `model4_summary.csv` | case=40t_N50_A_net; metric=tau; year=30 \| P30, P50, P90 | 0.34 / 0.43 / 0.63 |
| m213 | `model4_summary.csv` | case=40t_N50_A_net; metric=physical; year=30 \| P30, P50, P90 | 0.011 / 0.019 / 0.056 |
| m214 | `model4_summary.csv` | case=40t_N50_A_net; metric=emissions; year=30 \| P30, P50, P90 | 0.84 / 1.11 / 1.64 |
| m215 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P30, P50, P90 | -1.36 / -1.10 / -0.55 |
| m216 | `model4_summary.csv` | case=100t_N50_A_net; metric=tau; year=30 \| P30, P50, P90 | 0.21 / 0.28 / 0.47 |
| m217 | `model4_summary.csv` | case=100t_N50_A_net; metric=physical; year=30 \| P30, P50, P90 | 0.017 / 0.030 / 0.098 |
| m218 | `model4_summary.csv` | case=100t_N50_A_net; metric=emissions; year=30 \| P30, P50, P90 | 1.25 / 1.52 / 2.09 |
| m219 | `model4_summary.csv` | case=100t_N50_A_net; metric=net; year=30 \| P30, P50, P90 | -1.76 / -1.49 / -0.89 |
| m220 | `results.json` | model4 > voi_above_floor_count > cert_y30 | 1 |
| m221 | `results.json` | model4 > voi_above_floor_count > net_y30 | 1 |
| m222 | `results.json` | model4 > voi_above_floor_count > physical_y30 | 6 |
| m223 | `results.json` | model4 > voi_above_floor_count > tau_y10 | 3 |
| m224 | `model4_first_measurements.csv` | all rows | table |
| m225 | `model4_voi.csv` | four targets, all measurements | table |
| m226 | `results.json` | update > real_observations | 0 |
| m227 | `results.json` | update > selftest_inputs_updated | 10 |
| m228 | `results.json` | update > selftest_median_width_ratio | 0.19 |
| m229 | `results.json` | update > selftest_truth_in_post90_share | 100% |
| m230 | `results.json` | update > selftest_ess_stage2 | 1,618 |
| m231 | `results.json` | update > selftest_n | 10,000 |
| m232 | `results.json` | update > selftest_net_y30_prior_p30_p50_p90 | -1.35 / -1.09 / -0.55 |
| m233 | `results.json` | update > selftest_net_y30_post_p30_p50_p90 | -1.39 / -1.11 / -0.57 |
| m234 | `results.json` | update > selftest_net_y30_truth | -1.10 |
| m235 | `lab_batch_design.csv` | design=3 pH x 3 replicates \| se_order_lab | 0.020 |
| m236 | `results.json` | lab > batch_order_sd_prior_after > 0 | 0.115 |
| m237 | `results.json` | lab > batch_order_sd_prior_after > 1 | 0.049 |
| m238 | `results.json` | lab > column_retained_share_40_100_p50 > 0 | 100.0% |
| m239 | `results.json` | lab > column_leached_share_40_100_p50 > 0 | 0.0% |
| m240 | `results.json` | lab > mesocosm_release_frac_40_100_p50 > 0 | 3.2% |
| m241 | `results.json` | lab > mesocosm_release_frac_40_100_p50 > 1 | 2.9% |
| m242 | `results.json` | lab > mesocosm_d_bs_0_10cm_40_100_p50 | 0.075 and 0.172 |
| m243 | `results.json` | lab > mesocosm_d_ph_0_10cm_40_100_p50 | 0.13 and 0.30 |
| m244 | `results.json` | lab > mesocosm_n_for_power80_bs_40t | 3 |
| m245 | `lab_mesocosm_power.csv` | replicates 3, 4, 6, 8 | table |
| m246 | `results.json` | lab > batch_selftest_n_sets | 25 |
| m247 | `results.json` | lab > batch_selftest_max_abs_bias_order | 0.004 |
| m248 | `results.json` | lab > batch_selftest_max_abs_bias_log10k | 0.004 |
| m249 | `results.json` | lab > batch_selftest_coverage_order_plain_min_max | 80% to 88% |
| m250 | `results.json` | lab > batch_selftest_coverage_log10k_plain_min_max | 88% to 96% |
| m251 | `results.json` | lab > batch_selftest_dof | 6 |
| m252 | `results.json` | lab > batch_selftest_widening | 1.25 |
| m253 | `results.json` | lab > batch_selftest_coverage_order_widened_min_max | 84% to 100% |
| m254 | `results.json` | lab > batch_selftest_coverage_log10k_widened_min_max > 0 | 96% |
| m255 | `results.json` | lab > batch_selftest_sd_fitted_order_min_max | 0.019 to 0.021 |
| m256 | `results.json` | lab > batch_selftest_mean_se_order_min_max | 0.018 to 0.021 |
| m257 | `rockchar_ledger_mc.csv` | rates 40 and 100 t/ha | table |
| m258 | `rockchar_ledger_mc.csv` | scenario=rock; product_t_ha=100 \| p_breakthrough_by_30 | 76% |
| m259 | `results.json` | rockchar > phreeqc_y30_export_share > rock_100 | 0.5% |
| m260 | `results.json` | ledger_check > runs_60_100t | 34 |
| m261 | `results.json` | ledger_check > release_frac_y30_60_100t_phreeqc_vs_ledger_p50 > 1 | 65% |
| m262 | `results.json` | ledger_check > release_frac_y30_60_100t_phreeqc_vs_ledger_p50 > 0 | 32% |
| m263 | `results.json` | ledger_check > p_breakthrough_y30_60_100t_f85_phreeqc_vs_ledger_release > 0 | 12% |
| m264 | `results.json` | ledger_check > p_breakthrough_y30_60_100t_f85_phreeqc_vs_ledger_release > 1 | 53% |
| m265 | `results.json` | ledger_check > export_share_y30_60_100t_ledger_f85_phreeqc_release_p50_p90 | 0.0% / 0.6% |
| m266 | `results.json` | ledger_check > export_share_y30_60_100t_phreeqc_p50_p90 | 0.2% / 2.6% |
| m267 | `results.json` | ledger_check > export_share_y30_60_100t_ledger_f85_ledger_release_p50_p90 | 3.6% / 44.7% |
| m268 | `rockchar_ledger_vs_phreeqc.csv` | rates=1-10 t/ha \| release_frac_y30_phreeqc_p50 | 75% |
| m269 | `rockchar_ledger_vs_phreeqc.csv` | rates=1-10 t/ha \| release_frac_y30_ledger_p50 | 63% |
| m270 | `rockchar_ledger_vs_phreeqc.csv` | rates=1-10 t/ha \| export_share_y30_phreeqc_p50 | 1.3% |
| m271 | `rockchar_ledger_vs_phreeqc.csv` | all rows | table |
| m272 | `results.json` | rockchar > phreeqc_y30_release_frac > rock_40 | 0.38 |
| m273 | `results.json` | rockchar > phreeqc_y30_release_frac > rock_lime_40 | 0.31 |
| m274 | `results.json` | rockchar > phreeqc_y30_release_frac > rock_biochar_40 | 0.36 |
| m275 | `results.json` | rockchar > phreeqc_y30_release_frac > rockchar_40 | 0.41 |
| m276 | `rockchar_phreeqc.csv` | year 30, all scenarios | table |
| m277 | `results.json` | rockchar > biochar_co2_t_ha_10t_100yr > 10 | 13.8 |
| m278 | `results.json` | rockchar > biochar_co2_t_ha_10t_100yr > 90 | 31.8 |
| m279 | `results.json` | rockchar > biochar_co2_t_ha_10t_1000yr > 10 | 2.6 |
| m280 | `results.json` | rockchar > biochar_co2_t_ha_10t_1000yr > 90 | 10.4 |
| m281 | `results.json` | rockchar > somba_bias_rock_biochar > 40 | 3.2% |
| m282 | `results.json` | rockchar > somba_bias_rock_biochar > 1 | 126% |
| m283 | `results.json` | trial_statistics > biochar_interaction_power_y10 > d_ph | 0.35 |
| m284 | `results.json` | trial_statistics > biochar_interaction_power_y10 > d_bs | 0.01 |
| m285 | `results.json` | explorer > scenarios | 54 |
| m286 | `results.json` | explorer > grid_points | 1,215 |
| m287 | `results.json` | explorer > grid_out_of_range_share | 6.8% |
| m288 | `results.json` | model4 > sobol_top5_net_y30 > 0 > 1 | 0.95 |
| m289 | `rockchar_ledger_sobol.csv` | largest total index | table |
| m290 | `results.json` | model4 > sobol_top3_cert_y30 > 0 > 1 | 0.94 |
| m291 | `results.json` | model2 > emulator_export_share_y30_corr | 0.24 |
| m292 | `results.json` | model2 > max_abs_mass_balance_rel | 0.023 |
| m293 | `results.json` | rockchar > max_mass_balance_rel | 0.0029 |
| m294 | `results.json` | model4 > emulator_check_y30_abs_err_release_frac_max | 0.053 |
| m295 | `results.json` | model4 > emulator_check_y30_export_share_phreeqc_vs_emulator_mean | 0.0021 / 0.0026 |

## Appendix B. References

- Auxtero, E., Madeira, M., Sousa, E. (2004). Variable charge characteristics of selected Andisols from the Azores, Portugal. Catena 56, 111-125. doi:10.1016/j.catena.2003.10.006 [abstract]
- Dietzen, C., Rizzi, M., Suhrhoff, T.J., Rosing, M.T. (2026). Enhanced weathering of glacial rock flour drives coupled inorganic and organic carbon sequestration in a five-year field experiment. Biogeosciences 23, 7727-7742. doi:10.5194/bg-23-7727-2026 [read]
- Dietzen, C., Rosing, M.T. (2023). Quantification of CO2 uptake by enhanced weathering of silicate minerals applied to acidic soils. International Journal of Greenhouse Gas Control 125, 103872. doi:10.1016/j.ijggc.2023.103872 [cited-via Dietzen et al. 2026; publisher page behind a bot check, not bypassed]
- Fontes, J.C., Gonçalves, M.C., Pereira, L.S. (2004). Andosols of Terceira, Azores: measurement and significance of soil hydraulic properties. Catena 56, 145-154. doi:10.1016/j.catena.2003.10.008 [abstract]
- Herman, J., Usher, W. (2017). SALib: an open-source Python library for sensitivity analysis. Journal of Open Source Software 2(9), 97. doi:10.21105/joss.00097 [software]
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics 6, 65-70. [method]
- Humphreys, M.P., Lewis, E.R., Sharp, J.D., Pierrot, D. (2022). PyCO2SYS v1.8: marine carbonate system calculations in Python. Geoscientific Model Development 15, 15-43. doi:10.5194/gmd-15-15-2022 [software]
- Isometric (2026). Enhanced Weathering in Agriculture Protocol v1.3. Isometric registry, accessed 3 Dec 2026. [read]
- Isometric (2026). River and Ocean Losses Module v1.0. Isometric registry, accessed 3 Dec 2026. [read]
- Isometric (2026). Rock and Mineral Feedstock Characterization Module v1.2. Isometric registry, accessed 3 Dec 2026. [read]
- Kanzaki, Y., Planavsky, N.J., Zhang, S., Jordan, J., Suhrhoff, T.J., Reinhard, C.T. (2025). Soil cation storage is a key control on the carbon removal dynamics of enhanced weathering. Environmental Research Letters 20, 074055. doi:10.1088/1748-9326/ade0d5 [read]
- Madeira, M., Auxtero, E., Sousa, E. (2003). Cation and anion exchange properties of Andisols from the Azores, Portugal, as determined by the compulsive exchange and the ammonium acetate methods. Geoderma 117, 225-241. doi:10.1016/S0016-7061(03)00125-3 [abstract]
- Madruga, J., Azevedo, E.B., Sampaio, J.F., Fernandes, F., Reis, F., Pinheiro, J. (2015). Analysis and definition of potential new areas for viticulture in the Azores (Portugal). SOIL 1, 515-526. doi:10.5194/soil-1-515-2015 [read]
- Parkhurst, D.L., Appelo, C.A.J. (2013). Description of input and examples for PHREEQC version 3: a computer program for speciation, batch-reaction, one-dimensional transport, and inverse geochemical calculations. U.S. Geological Survey Techniques and Methods 6-A43. doi:10.3133/tm6A43 [software]
- Reershemius, T., Kelland, M.E., Jordan, J.S., Davis, I.R., D'Ascanio, R., Kalderon-Asael, B., Asael, D., Suhrhoff, T.J., Epihov, D.Z., Beerling, D.J., Reinhard, C.T., Planavsky, N.J. (2023). Initial validation of a soil-based mass-balance approach for empirical monitoring of enhanced rock weathering rates. Environmental Science & Technology 57, 19497-19507. doi:10.1021/acs.est.3c03609 [read]
- Renforth, P. (2019). The negative emission potential of alkaline materials. Nature Communications 10, 1401. doi:10.1038/s41467-019-09475-5 [read]
- Saltelli, A., Annoni, P., Azzini, I., Campolongo, F., Ratto, M., Tarantola, S. (2010). Variance based sensitivity analysis of model output: design and estimator for the total sensitivity index. Computer Physics Communications 181, 259-270. doi:10.1016/j.cpc.2009.09.018 [method]
- Silva, R.F., Marques, R., Zêzere, J.L., Fragoso, M. (2025). Rainfall patterns and trends on São Miguel Island (Azores, Portugal): a hierarchical clustering and trend analysis approach. Climate 13(11), 238. doi:10.3390/cli13110238 [read]
- Suhrhoff, T.J., Reershemius, T., Jordan, J.S., Li, S., Zhang, S., Milliken, E., Kalderon-Asael, B., Ebert, Y., Nyateka, R., Thompson, J.T., Reinhard, C.T., Planavsky, N.J. (2025). An updated framework and signal-to-noise analysis of soil mass balance approaches for quantifying enhanced weathering on managed lands. Environmental Science & Technology 59, 26440-26453. doi:10.1021/acs.est.5c08303 [read]
- The user's earlier trial-design model (local folder, 19 Nov 2026): plot geometry, kinetic constants and power-analysis structure reused with credit.
- White, A.F., Brantley, S.L. (2003). The effect of time on the weathering of silicate minerals: why do weathering rates differ in the laboratory and field? Chemical Geology 202, 479-506. doi:10.1016/j.chemgeo.2003.03.001 [cited from memory; DOI checked in the reference check]
- Woolf, D., Lehmann, J., Ogle, S., Kishimoto-Mo, A.W., McConkey, B., Baldock, J. (2021). Greenhouse gas inventory model for biochar additions to soil. Environmental Science & Technology 55, 14795-14805. doi:10.1021/acs.est.1c02425 [read]
