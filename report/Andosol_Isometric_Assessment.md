# Enhanced weathering of basalt on Azorean Andosols under grazed pasture: a planning assessment against Isometric Enhanced Weathering in Agriculture v1.3

Lomba da Maia trial, São Miguel. Prepared for Ilha Carbon. Built on 4 December 2026 from the code in this repository (code state eb5a060 plus uncommitted code changes). Feedstock: São Miguel quarry basalt (anonymised).

> Planning model only. No rock has been spread and no field data exist. Nothing in this report is measured or creditable removal, and nothing in it should be quoted as a carbon claim. Its purpose is to decide what to measure, how many samples to take and what the first field results are likely to mean.

How to read the numbers. A tag such as [m12] marks a number produced by the code; Appendix A gives the file and key behind every tag. A name and year in brackets marks a number taken from a source in the reference list. Labels such as A26 and D15 point to `ASSUMPTIONS.md` and `DECISIONS.md` in the repository. Unless stated otherwise, ranges are planning percentiles of the Monte Carlo over what is not yet known about the site and the rock (P30 is below the median, P90 above). They are not the protocol's percentiles of measured removal (D12).

This is the second version of the report. A review of the first version (`REVIEW.md` in the repository) found one critical and four major issues. The fixes change where removal is counted (section 2), how biomass offtake is charged (A38), how the acid correction is read (section 4.2) and what the first measurements are ranked on (section 6). `REVIEW.md` lists each fix and compares the headline numbers of the two versions.

## 1. Summary

### Five headline findings

1. **The rock dissolves, but the Andosol keeps the charge, most of it within the top 20 cm.** At 40 t/ha the model has 16% / 21% / 35% [m3] of the rock dissolved by year 10 and 34% / 42% / 62% [m4] by year 30 (planning P30 / P50 / P90). Of the base-cation charge released by year 30, 2.3% / 3.8% / 13.2% [m5] has crossed 20 cm, the depth at which the protocol counts removal on untilled land (Isometric EW protocol v1.3, Section 8.3), and 0.19% / 0.38% / 1.79% [m6] is counted where alkalinity leaves the 60 cm column (section 4.2 explains the cap applied there); nearly all of the rest is on exchange sites. Only part of what crosses 20 cm is carried by bicarbonate (0.40 / 0.48 / 0.68 [m7] of the extra cation flux at year 30); the remainder is balanced by less acidity leaving the topsoil, which the protocol notes and does not credit.
2. **Net removal at 40 t/ha is negative at planning P30 and P50 in every year from 1 to 30, wherever removal is counted.** Counted at the 20 cm near-field zone with Method B it is -1.12 / -0.83 / -0.09 [m8] t CO2e/ha at year 30 (planning P30 / P50 / P90); with only the bicarbonate that the column itself carries past 20 cm, -1.22 / -0.93 / -0.33 [m9]; counted where alkalinity leaves 60 cm, -1.33 / -1.06 / -0.51 [m10]. Between 4% [m11] and 8% [m12] of draws are positive at year 30 under the 20 cm reading and 0.2% [m13] under the 60 cm reading. Three literal readings of the acid correction leave nothing at all (section 4.2). At 100 t/ha net removal turns positive at planning P90 from year 14 [m1] under the 20 cm reading and 36% [m2] of draws are positive at year 30, while P30 and P50 stay negative. Emissions over 30 years are 0.84 / 1.11 / 1.64 [m14] t CO2e/ha at 40 t/ha, and monitoring, an assumed 0.005 to 0.05 t CO2e/ha/yr (A26), is the largest term. None of these figures is creditable removal: they are what the protocol's arithmetic would give if the model were right, and the model has not yet seen site data.
3. **The protocol's soil test is unlikely to see the weathering on these soils, for three reasons.** First, tracer contrast: on basaltic tephra soils the rock and the soil hold about the same titanium (median contrast 1.2 [m15]), and with 30 samples per treatment no dissolution fraction can be detected at 40 t/ha, while at 100 t/ha the smallest detectable fraction is 0.50 [m16] (to the nearest 0.05). On trachytic soils (contrast 4.0 [m17]) it is 0.45 [m18] at 40 t/ha. Second, even with a perfect tracer the released cations stay in the sampled layer: by year 10 only 1.2% [m19] of the rock shows as cation loss from 0-10 cm. The protocol's one-tailed test for a fall in base cations then has power 0.06 [m20] at year 3 and 0.07 [m21] at year 10, no better than its false-positive rate of 0.05. Exchangeable base saturation and pH do respond: their contrasts against control reach power 1.00 [m22] and 0.94 [m23] by year 3 in the planned layout. Third, sampling the whole near-field zone does not help: over 0-20 cm the measurement penalty of the soil mass balance exceeds the amount counted in 99.98% [m24] of draws at 40 t/ha and 96% [m25] at 100 t/ha, so a soil-based balance would report zero.
4. **Losses after the soil are small and well constrained.** The river step keeps 0.99 [m26] of the alkalinity and the ocean step 0.839 [m27] (planning P50), giving a total efficiency of 0.827 [m28] to 0.834 [m29] (P5 to P95). The module's worked example has a median of 0.836 (Isometric River and Ocean Losses Module v1.0). The uncertainty that matters is in the soil, not downstream.
5. **Measure first: a monitoring log, baseline topsoil chemistry and the rock's dissolution rate in soil; the soil heterogeneity pilot no longer ranks.** The first five measurements by value of information are: (1) monitoring logistics log (first year: trips, distances, sample shipping); (2) topsoil CEC, base saturation and pH (24 composite samples); (3) rock dissolution: batch reactor series; (4) rock in soil columns (rate and pH feedback); (5) subsoil 20-60 cm CEC and bases (8 profiles x 2 depths) [m30]. The log ranks first by construction: at 40 t/ha the penalised balance at 20 cm is minus the emissions in nearly every draw, so only emission inputs move it. The pilot drops out because no heterogeneity inside the prior lifts a 0-20 cm soil balance above its own penalty; it stays a baseline requirement of the protocol and still decides whether soil-based quantification is worth attempting. The rate tests rank because the estimate assumes a measurement removes all uncertainty in its inputs, which flatters the batch series: it narrows the pH order of dissolution (prior SD 0.115 [m31], after 0.049 [m32]) but hardly the field rate (SD of log10 rate 0.289 [m33], after 0.258 [m34]), because a wide lab-to-field factor sits between them (A36). Four mesocosms at 100 t/ha narrow it to 0.136 [m35], so rock in soil is the rate test to buy.

### Answers to the five questions of the brief

Table 1. The five questions of the brief and where they are answered. Sources as tagged; Model 4 rows are for 40 t/ha, 50 kg N/ha. Neither reading is creditable removal.

| Question | Short answer | Section |
|---|---|---|
| (a) Detectability and sample numbers | Appendix 3 of the protocol implies 35 [m36] samples per control or treatment plot group. With about that number a dissolved fraction of 0.40 [m37] or more is detectable on trachytic soils at 80 t/ha, and nothing is detectable on basaltic soils at 40 t/ha. Detectability of dissolution is in any case not the binding limit: the cations do not leave the sampled layer. | 3 |
| (b) Fraction counted after Andosol losses | Counted at 20 cm, the protocol's near-field zone: 0.1% / 0.3% / 1.8% [m38] of dissolved cations at year 10 and 1.8% / 3.3% / 12.6% [m39] at year 30 with Method B; 0.9% / 1.7% / 7.6% [m40] at year 30 with the column's own bicarbonate. Counted at 60 cm: 0.18% / 0.37% / 1.74% [m41] at year 30 (P30 / P50 / P90). | 4 |
| (c) Net removal per ha at P30, years 1 to 30 | -0.34 [m42], -0.62 [m43] and -1.12 [m44] t CO2e/ha at years 1, 10 and 30 under the 20 cm reading with Method B, and -1.33 [m45] at year 30 under the 60 cm reading (40 t/ha). Negative because emissions exceed what leaves the soil. | 5 |
| (d) Value of information of first measurements | 7 of 10 candidate measurements give a gain that clears the noise floor and is material on at least one target. Ranked list in Table 11. | 6 |
| (e) Forward model that updates as data arrive | Built and tested on synthetic data: `models/update_with_field_data.py` with templates in `data/field/templates`. A lab simulator and test plan cover the steps before the field. | 7 |

## 2. Scope, method and inputs

The brief asks how the Isometric protocol (Isometric EW protocol v1.3) would play out on allophanic Andosols under grazed pasture at 290 to 660 m on São Miguel, with basalt fines from a local quarry spread at 1, 40 and 100 t/ha. Four linked models answer it. Model 1 simulates the soil mass balance with immobile tracers (Reershemius et al. 2023; Suhrhoff et al. 2025) and asks what dissolution could be detected. Model 2 is a one-dimensional PHREEQC column (Parkhurst and Appelo 2013) of 0-60 cm with two exchangers whose charge depends on pH, first-order rock dissolution that slows as pH rises, nitrate acidity and sea-salt inputs; an emulator fitted to 660 [m46] runs carries it into the Monte Carlo. Model 3 applies the river and ocean loss terms (Isometric River and Ocean Losses Module v1.0) with PyCO2SYS (Humphreys et al. 2022). Model 4 puts Equation 4 of the protocol together with project emissions and a measurement term from Model 1, and runs 10,000 [m47] Monte Carlo draws, Sobol indices (Saltelli et al. 2010; Herman and Usher 2017) and value of information. Around these sit a field-data updater, a lab simulator, trial statistics, a second perspective (a proton budget with biochar and rock-char) and an offline explorer.

Data precedence followed the brief: local data first, then literature. The feedstock analysis is under a non-disclosure agreement, so the rock is called São Miguel quarry basalt (anonymised), its raw values stay outside the repository, and only derived quantities appear here. Soil inputs are priors from the Azores literature because no site soil data exist yet; the conflicts found between local notes and literature are logged in D9.

Table 2. Main site and rock inputs. The full list of 25 priors with sources is in `config.yaml` and `data/parameters_*.csv`.

| Input | Range used | Basis |
|---|---|---|
| Rainfall at 290 to 660 m (mm/yr) | 1,365 / 1,975 / 2,564 [m48] | Low / central / high from altitude regressions on station records (Silva et al. 2025; A12, A21) |
| Drainage below the root zone (mm/yr) | 392 / 1,157 / 1,935 [m49] | Rainfall minus evapotranspiration of 500 to 700 mm/yr and runoff (A13); low / central / high |
| Topsoil CEC at pH 7 (cmolc/kg) | 8.7 / 17.9 / 43.1 [m50] | Derived from Azores Andosol data (Madruga et al. 2015; Madeira et al. 2003; A10); low / central / high |
| Effective CEC at soil pH (cmolc/kg) | 6.7 / 10.0 / 16.7 [m51] | Derived as above (A10) |
| Bulk density (g/cm3) | 0.7 to 1.1 | Madruga et al. 2015; changes on drying (Fontes et al. 2004) |
| Maximum CO2 potential of the rock (t CO2 per t) | 0.27 [m52] at 1.5 mol CO2 per mol of divalent-equivalent cation; 0.36 [m53] at the protocol ceiling of 2 | Adjusted Steinour formula of the Isometric Feedstock Module v1.2 on the private analysis; a ceiling, not an expected removal (Renforth 2019) |
| Share of the rock's cation charge carried by Na and K | 0.18 [m54] | Private analysis; matters because Na and K need an interference check under the protocol |
| Potential at 40 t/ha (t CO2e/ha) | 15.0 [m55] | Model 4 median: all four cations, 1 mol CO2 per mol of charge, before river and ocean losses |

The protocol requirements were tabulated first (`report/protocol_requirements.md`, 33 rows with section numbers, plus 16 questions for Isometric). The rows rated high difficulty on Andosols are: the export route to the ocean on a small island with short streams and groundwater discharge; the choice of soil-based quantification where bulk density, organic carbon and tracer contrast are all awkward; the significance test on base cations; the rule that removal counts only when cations leave the near-field zone; and bulk density on allophanic soils that change when dried.

### Where removal is counted: two readings

The protocol counts removal when base cations are exported from the near-field zone (NFZ). In practice the NFZ is the depth of the deepest soil sampling, and the protocol recommends the deeper of 20 cm or the depth of tillage plus 5 to 10 cm (Isometric EW protocol v1.3, Section 8.3, guidance G-3HE8-0). Below that depth it asks for an estimate of how long the cations take to reach surface water, to be reported, and states that the estimate is not used to generate certificates (Section 10.4.5.4). On untilled pasture the NFZ is therefore 20 cm. The first version of this report counted removal only where alkalinity leaves the 60 cm model column, which is stricter than the protocol's text (`REVIEW.md`, issue C1). This version gives two readings side by side (D20).

- **Protocol arithmetic at a 20 cm near-field zone.** The charge that has crossed 20 cm, less the shares taken off in grazed biomass and held as new carbonate, less the non-carbonic deduction, times the river and ocean efficiency. Three treatments of the deduction are carried: none (Method A as rock minus control); Method B with in-situ pH applied to the flux that leaves the zone, which is the headline variant; and only the bicarbonate that the PHREEQC column itself carries across 20 cm, which is stricter and is not a protocol method.
- **Alkalinity past 60 cm.** The same arithmetic applied to what leaves the model column: the first version's reading.

Neither reading is creditable removal. The first is what the protocol's wording would count if the model were right. Whether Isometric would issue on it when the subsoil is expected to hold the cations for decades is question 15 of `report/protocol_requirements.md`, and the second reading is the answer if it would not. Model 1's detectability tables and the trial statistics of section 3 still assume sampling of 0-10 cm, where the signal is strongest.

## 3. Question (a): detectability and sample numbers

### 3.1 What the soil mass balance could detect (Model 1)

Model 1 simulates composite soil samples before and after spreading, with soil heterogeneity, application unevenness (coefficient of variation 0.15 [m56]), analytical error and a 0.10 [m57] relative error on the rock's own composition, and applies the protocol's one-tailed test at alpha 0.05. The result depends first on tracer contrast, the ratio of the tracer in the rock to the tracer in the soil. Two soil parents bracket the site (A15): basaltic tephra and trachytic pumice.

Table 3. Rock-to-soil concentration ratio for candidate tracers and for Ca+Mg [m58]. A ratio near 1 means the rock cannot be told from the soil with that element.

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

Table 4. Smallest dissolved fraction detectable with 80% power, by number of composite samples per treatment and round (titanium tracer, soil CV 15%, 0-10 cm sampling) [m59]. "none" means that even complete dissolution would not reach 80% power.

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

Appendix 3 of the protocol suggests one sample per 0.075 ha in the control and treatment plots of a 3-plot design (Isometric EW protocol v1.3), which for the planned plot groups gives 35 [m60] samples per treatment. At 30 samples, the nearest number in the simulated sweep, the power to detect a dissolved fraction of 0.25 at 40 t/ha is 0.03 [m61] on basaltic soils and 0.37 [m62] on trachytic soils; the power to detect 0.5 at 100 t/ha is 0.81 [m63] and 0.99 [m64]. Across the prior for the soil's tracer level, the share of plausible soils on which 35 samples reach 80% power for a fraction of 0.25 at 40 t/ha is 0.00 [m65] (basaltic) and 0.00 [m66] (trachytic). Sensitivity runs on the correlation between tracer and cations, spreading unevenness and feedstock error move the detectable fraction at 100 t/ha and 30 samples over the range 0.40 to 0.65 [m67] (basaltic) and 0.20 to 0.35 [m68] (trachytic). The 1 t/ha rate cannot be detected with any number of samples tested (up to 100).

### 3.2 What the soil mass balance can see on these soils

Detecting a dissolved fraction assumes the dissolved cations have left the sampled layer. In Model 2 they have not: they sit on exchange sites in the top 10 cm. The share of the rock that shows as cation loss from 0-10 cm is 0.1% [m69], 0.3% [m70] and 1.2% [m71] at years 3, 5 and 10 for 40 t/ha, and 3.4% [m72] at year 10 for 100 t/ha (D15). These are far below the detectable fractions in the table above. On high-CEC variable-charge soils the method therefore measures the export of cations from the layer, which is slow, and not the dissolution of the rock, which is not. This is the cation-storage control described by Kanzaki et al. 2025, in a strong form.

Sampling the whole near-field zone, 0-20 cm, does not help. Cations that leave the top 10 cm are caught again between 10 and 20 cm, and the deeper sample dilutes the tracer signal. In Model 4 the standard error of a soil-based balance over 0-20 cm at 40 t/ha and year 30 is 15.9 [m73] t CO2e/ha on basaltic soils and 7.5 [m74] on trachytic soils (medians), against 0.09 / 0.17 / 0.83 [m75] t CO2e/ha counted at 20 cm (planning P30 / P50 / P90).

### 3.3 Trial design and statistics

The trial statistics module treats the plot as the experimental unit and cores as subsamples (A35), simulates the planned layout (5 treatments in 4 blocks, 80 m plots, 6 analysed cores per plot; the user's earlier trial-design model) 400 [m76] times per case, and applies the tests the user asked about: t-tests, analysis of variance in randomised blocks, multivariate analysis of variance with Pillai's trace, Holm-adjusted contrasts (Holm 1979), mixed models and variance components.

Table 5. Power (share of simulated trials significant at alpha 0.05) in the planned layout, with plot-to-plot variance at a quarter of core-to-core variance. A power near 0.05 means the test fires no more often than by chance.

| Test (rock 40 t/ha against control) | Year 1 | Year 3 | Year 5 | Year 10 |
|---|---|---|---|---|
| Protocol: one-tailed test for a fall in Ca+Mg | 0.06 [m77] | 0.06 [m78] | 0.06 [m79] | 0.07 [m80] |
| Same test, rock 100 t/ha | 0.06 [m81] | 0.06 [m82] | 0.04 [m83] | 0.04 [m84] |
| Same test, 48 m plots in 6 blocks | 0.05 [m85] | 0.05 [m86] | 0.06 [m87] | 0.07 [m88] |
| Holm-adjusted contrast, exchangeable base saturation | 0.60 [m89] | 1.00 [m90] | 1.00 [m91] | 1.00 [m92] |
| Holm-adjusted contrast, soil pH | 0.35 [m93] | 0.94 [m94] | 0.99 [m95] | 1.00 [m96] |
| MANOVA (Ca+Mg, pH, base saturation), all treatments | 0.76 [m97] | 0.97 [m98] | 1.00 [m99] | 1.00 [m100] |

![Figure 2. Trial statistics: power against years after spreading for the protocol test and for the responses that do move.](../figures/fig_stats_power.png)

Figure 2. Trial statistics: power against years after spreading for the protocol test and for the responses that do move.

The planned layout does not fit the land: 20 plots of 80 m with alleys need 15.5 [m101] ha against 10 ha available, and at most 12 [m102] such plots fit. Two layouts fit: 4 treatments in 3 blocks of 80 m plots (9.3 [m103] ha) or 5 treatments in 6 blocks of 48 m plots (9.4 [m104] ha). Blocks buy more power than cores (`data/derived/stats_allocation.csv`), so the smaller plots in more blocks are the better use of 10 ha. A rock by biochar factorial in 4 blocks of 48 m plots needs 5.0 [m105] ha.

Three further points for the analysis plan. Pooling cores as if they were independent plots (pseudo-replication) inflates significance and is not used. A signed-rank test on 4 plot pairs cannot reach significance at all (maximum power 0.00 [m106]), so non-parametric fall-backs need more blocks. And a mixed model with plots as random effects gave the same decision as the simpler test on plot means in 90% [m107] of checked simulations, so plot means are an adequate primary analysis. With 20 plots the between-plot share of variance is poorly estimated: when its true value is 0.20 [m108], the estimate spans 0.00 to 0.38 [m109] (P10 to P90).

Answer to (a). On basaltic soils no feasible number of samples detects dissolution at 40 t/ha by titanium mass balance, and on any soil the protocol's test looks for a cation loss that the Andosol delays for decades. The trial should still take the protocol's samples, because the baseline and the tracer data are needed, but its primary evidence in the first years will be exchangeable bases, pH and porewater, not the total-element mass balance. Whether Isometric accepts that evidence is question 14 in the list for Isometric.

## 4. Question (b): the fraction the protocol would count after Andosol losses

### 4.1 Where the cations go (Model 2)

In the central run at 40 t/ha the rock releases 3.2% [m110] of its base-cation charge in year 1, 21.1% [m111] by year 10 and 37.9% [m112] by year 30. Pore-water pH in the top 10 cm rises from 5.08 [m113] to 5.44 [m114] at year 10 and 5.72 [m115] at year 30, while the no-rock plot with 50 kg N/ha drifts down to 4.56 [m116]. The dissolution slows as pH rises, which is why 100 t/ha dissolves a smaller fraction than 40 t/ha. Almost all of the released charge displaces acidity on exchange sites: the sorbed share is 99.9% [m117] at year 10 and 99.3% [m118] at year 30. The share exported below 60 cm as alkalinity by year 30 is 0.6% [m119] at 40 t/ha, 0.5% [m120] at 100 t/ha and 1.5% [m121] at 1 t/ha.

The protocol counts removal at the base of the near-field zone, 20 cm here (section 2). In the central column the share of the released charge that has crossed 20 cm is 0.4% [m122] at year 10 and 4.3% [m123] at year 30 at 40 t/ha, and 22.5% [m124] at year 30 at 100 t/ha, where the exchange acidity of the topsoil is closer to being used up. Nearly all of it is caught again between 20 and 60 cm. Across the 300-run hypercube the share past 20 cm at year 30 is 0.7% / 2.3% / 12.5% [m125] (P10 / P50 / P90). The extra cations that cross 20 cm on the rock plot are not all matched by bicarbonate: in the central column bicarbonate carries 0.40 [m126] of the extra flux at 40 t/ha and 0.89 [m127] at 100 t/ha by year 30 (0.09 / 0.38 / 0.85 [m128] across the hypercube). The rest is balanced by less H and Al leaving the topsoil, an avoided export of acidity that the protocol mentions and does not credit (Isometric EW protocol v1.3, Section 10.4.5.7). The summed flux across 20 cm agrees with the balance of the subsoil to within 0.038 [m129] of the release in every run.

The reason is capacity. The exchange acidity that must be neutralised before the soil stops holding cations is about 144,000 [m130] eq/ha in 0-20 cm and 146,200 [m131] eq/ha in 20-60 cm in the central case, against 10,800 [m132] eq/ha released in year 1 at 40 t/ha. The 300-run hypercube over soil, rock and water inputs gives the same picture: sorbed share at year 30 96.8% / 99.2% / 99.9% [m133] and exported share 0.0% / 0.7% / 3.0% [m134] (P10 / P50 / P90). Rainfall at the low end does not change it (0.2% [m135] exported at year 30). Calcite never approaches saturation in the column (highest saturation index -2.91 [m136]), so no carbonate forms in the soil.

![Figure 3. Model 2 (PHREEQC): where rock-derived cations go in 0-60 cm, by application rate, as shares of the cations released so far.](../figures/fig_m2_cation_fate.png)

Figure 3. Model 2 (PHREEQC): where rock-derived cations go in 0-60 cm, by application rate, as shares of the cations released so far.

![Figure 4. Model 2: profiles of pore-water pH and exchanger base saturation at 40 t/ha.](../figures/fig_m2_profiles.png)

Figure 4. Model 2: profiles of pore-water pH and exchanger base saturation at 40 t/ha.

### 4.2 Strong acids and the choice of accounting method

The protocol deducts weathering by acids other than carbonic acid (Isometric EW protocol v1.3, Methods A, B and C). On this site the three methods diverge. Method A uses anions in porewater: sea spray alone carries about 6,020 [m137] eq/ha/yr of chloride and sulfate through the no-rock column, of the same order as the rock's release in year 1, so Method A is workable only as rock minus control (question 11 for Isometric). Method B uses the efficiency factor of Dietzen and Rosing 2023 with pH at the start and end of each period: computed at in-situ pH the factor at 40 t/ha is 0.41 [m138] in year 1 and 0.94 [m139] in year 30, but computed at laboratory pH it is 0.81 [m140] and 1.00 [m141] (D13, question 10 for Isometric). Method C deducts 1 to 2 mol of acidity per mol of fertiliser nitrogen (A24).

The protocol screens soil pH first: below pH 5.2 in a soil-water slurry, acids other than carbonic acid may dominate (Isometric EW protocol v1.3, Section 10.4.5.7). The prior for the baseline slurry pH starts at 5.2, so no draw is below it at baseline by construction; the first soil samples will show whether that holds. The screen matters on the control plots, which acidify under fertiliser: 64% [m142] of draws are at or below pH 5.2 by year 10 and 91% [m143] by year 30, against 2% [m144] and 0.4% [m145] on the plots with 40 t/ha of rock.

Two points decide how much the deduction takes. The first is what the Method B factor multiplies. The text gives no equation (question 12 for Isometric). Applied to gross weathering it deducts cations that were already deducted as net sorption and leaves nothing. Applied to the flux that leaves the zone, which is the quantity a soil mass balance measures, it deducts little, because the factor follows the pH of the treated topsoil and rises as the rock works: planning median 0.51 [m146] in year 1, 0.85 [m147] at year 10 and 0.95 [m148] at year 30. The second is that the column is stricter than Method B: only 0.40 / 0.48 / 0.68 [m149] (P30 / P50 / P90) of the extra cation flux across 20 cm at 40 t/ha is carried by bicarbonate at year 30. Bicarbonate measured in porewater at 20 cm, rock plot minus control, would measure that share directly (question 16 for Isometric). The table carries both; Method B on the flux that leaves is the headline variant because it is a protocol method (D20).

The 60 cm reading needs a caution of its own. Alkalinity leaving 60 cm, rock plot minus control, also holds acid that the control column exports and the rock column does not. In 5.7% [m150] of the hypercube runs that makes the alkalinity past 60 cm larger than the cation charge that crossed 20 cm (by more than 0.01 of the release, and by at most 0.034 [m151] of it). In the run that was examined year by year, the fertiliser acid strips the control topsoil of its own base cations, they displace acidity from the subsoil, and that acidity leaves at 60 cm; the rock plot keeps its topsoil cations and exports less of it. The protocol notes avoided acid export and does not credit it (Isometric EW protocol v1.3, Section 10.4.5.7), so what is counted at 60 cm is capped at the cation charge that crossed 20 cm (D22). The first version of this report counted the whole alkalinity difference.

Table 6. Share of dissolved cations that the protocol's arithmetic would count, and net removal, at 40 t/ha under each reading of the non-carbonic deduction and at both accounting depths (planning P30 / P50 / P90). Model projections, not creditable removal.

| Reading of the non-carbonic deduction | Share counted at 20 cm, year 10 | Share counted at 20 cm, year 30 | Share counted at 60 cm, year 30 | Net at 20 cm, year 30 (t CO2e/ha) | Net at 60 cm, year 30 (t CO2e/ha) |
|---|---|---|---|---|---|
| A, rock minus control anions: no deduction | 0.2% / 0.4% / 1.9% [m152] | 2.3% / 3.7% / 12.8% [m153] | 0.18% / 0.37% / 1.74% [m154] | -1.11 / -0.81 / -0.08 [m155] | -1.33 / -1.06 / -0.51 [m156] |
| B, in-situ pH, on the flux that leaves (headline) | 0.1% / 0.3% / 1.8% [m157] | 1.8% / 3.3% / 12.6% [m158] | 0.15% / 0.31% / 1.63% [m159] | -1.12 / -0.83 / -0.09 [m160] | -1.33 / -1.06 / -0.52 [m161] |
| B, laboratory pH, on the flux that leaves | 0.2% / 0.4% / 1.9% [m162] | 2.2% / 3.7% / 12.8% [m163] | 0.18% / 0.36% / 1.73% [m164] | -1.11 / -0.81 / -0.08 [m165] | -1.33 / -1.06 / -0.51 [m166] |
| Bicarbonate the column carries (stricter; not a protocol method) | 0.1% / 0.2% / 1.0% [m167] | 0.9% / 1.7% / 7.6% [m168] | 0.08% / 0.14% / 0.70% [m169] | -1.22 / -0.93 / -0.33 [m170] | -1.35 / -1.09 / -0.54 [m171] |
| B, laboratory pH, on gross weathering | 0.0% / 0.0% / 0.9% [m172] | 0.0% / 1.6% / 12.0% [m173] | 0.00% / 0.00% / 0.89% [m174] | -1.19 / -0.89 / -0.15 [m175] | -1.35 / -1.09 / -0.54 [m176] |
| B, in-situ pH, on gross weathering | 0.0% / 0.0% / 0.0% [m177] | 0.0% / 0.0% / 4.2% [m178] | 0.00% / 0.00% / 0.00% [m179] | -1.32 / -1.04 / -0.46 [m180] | -1.37 / -1.11 / -0.56 [m181] |
| A, absolute anions on the rock plot | 0.0% / 0.0% / 0.0% [m182] | 0.0% / 0.0% / 0.0% [m183] | 0.00% / 0.00% / 0.00% [m184] | -1.38 / -1.11 / -0.56 [m185] | -1.38 / -1.11 / -0.56 [m186] |
| C, fertiliser acidity | 0.0% / 0.0% / 0.0% [m187] | 0.0% / 0.0% / 0.0% [m188] | 0.00% / 0.00% / 0.00% [m189] | -1.38 / -1.11 / -0.56 [m190] | -1.38 / -1.11 / -0.56 [m191] |

![Figure 5. Model 4: share of weathered cations that the protocol's arithmetic would count, over time, by reading of the acid correction (40 t/ha).](../figures/fig_m4_creditable_fraction.png)

Figure 5. Model 4: share of weathered cations that the protocol's arithmetic would count, over time, by reading of the acid correction (40 t/ha).

### 4.3 River and ocean (Model 3)

For the alkalinity that does leave the soil, the single mixing point river model keeps 0.990 [m192]: with drainage alkalinity raised by only 0.013 [m193] meq/L the stream stays undersaturated in calcite (highest saturation index in the mix -1.34 [m194]). An upper-bound case, all of year 1 release at 100 t/ha leaving in the lowest drainage, does precipitate calcite and keeps only 0.31 [m195]; it shows what would matter if the soil released its cations quickly. The ocean factor is 0.835 [m196] to 0.842 [m197] (P5 to P95), 0.819 [m198] in the warmest month and 0.852 [m199] with atmospheric pCO2 70 ppm higher. Whether groundwater and spring discharge to short coastal streams counts as riverine transport at all is questions 1, 6 and 7 for Isometric (A7).

![Figure 6. Model 3: calcite saturation at the river mixing point and the distribution of the ocean retention factor.](../figures/fig_m3_downstream.png)

Figure 6. Model 3: calcite saturation at the river mixing point and the distribution of the ocean retention factor.

Answer to (b). Counted where the protocol counts it, at 20 cm, the share of dissolved cations that the arithmetic would count at 40 t/ha is 0.01% / 0.01% / 0.01% [m200] at year 1, 0.1% / 0.3% / 1.8% [m201] at year 10 and 1.8% / 3.3% / 12.6% [m202] at year 30 with Method B (planning P30 / P50 / P90), and 0.9% / 1.7% / 7.6% [m203] at year 30 if only the column's own bicarbonate is counted. Counted where alkalinity leaves 60 cm it is 0.18% / 0.37% / 1.74% [m204] at year 30. The loss is sorption, which the protocol calls temporary: the cations are expected to leave eventually, but not within the 30 years modelled. At the planning median 99.6% of the released charge is still inside the 60 cm column at year 30 [m205]. Neither figure is creditable removal: both are projections of a model that has not yet seen site data.

## 5. Question (c): net removal per hectare, years 1 to 30

Table 7. Model 4 at 40 t/ha, pasture, 50 kg N/ha, basaltic soil parent for the measurement term: planning P30 / P50 / P90 of each quantity's own distribution. Model projections, not creditable removal.

| Quantity (cumulative) | Year 1 | Year 5 | Year 10 | Year 20 | Year 30 |
|---|---|---|---|---|---|
| Fraction of rock dissolved | 0.020 / 0.031 / 0.068 [m206] | 0.093 / 0.127 / 0.229 [m207] | 0.160 / 0.209 / 0.347 [m208] | 0.261 / 0.328 / 0.509 [m209] | 0.342 / 0.420 / 0.624 [m210] |
| Share of the released charge past 20 cm | 0.0001 / 0.0002 / 0.0002 [m211] | 0.0005 / 0.0008 / 0.0035 [m212] | 0.0023 / 0.0040 / 0.0196 [m213] | 0.0107 / 0.0182 / 0.0750 [m214] | 0.0234 / 0.0383 / 0.1321 [m215] |
| Counted at 20 cm, Method B (t CO2e/ha) | 0.000 / 0.000 / 0.000 [m216] | 0.000 / 0.001 / 0.006 [m217] | 0.003 / 0.007 / 0.062 [m218] | 0.028 / 0.060 / 0.380 [m219] | 0.085 / 0.172 / 0.833 [m220] |
| Counted at 20 cm, column bicarbonate only (t CO2e/ha) | 0.000 / 0.000 / 0.000 [m221] | 0.000 / 0.000 / 0.004 [m222] | 0.002 / 0.004 / 0.034 [m223] | 0.015 / 0.032 / 0.223 [m224] | 0.042 / 0.087 / 0.507 [m225] |
| Counted at 60 cm, no acid deduction (t CO2e/ha) | 0.000 / 0.000 / 0.000 [m226] | 0.000 / 0.000 / 0.000 [m227] | 0.000 / 0.000 / 0.002 [m228] | 0.001 / 0.003 / 0.022 [m229] | 0.009 / 0.018 / 0.111 [m230] |
| Project emissions (t CO2e/ha) | 0.26 / 0.30 / 0.40 [m231] | 0.36 / 0.41 / 0.54 [m232] | 0.46 / 0.55 / 0.75 [m233] | 0.65 / 0.83 / 1.19 [m234] | 0.84 / 1.11 / 1.64 [m235] |
| Net, 20 cm reading, Method B (t CO2e/ha) | -0.34 / -0.30 / -0.20 [m236] | -0.46 / -0.41 / -0.28 [m237] | -0.62 / -0.53 / -0.32 [m238] | -0.90 / -0.71 / -0.27 [m239] | -1.12 / -0.83 / -0.09 [m240] |
| Net, 20 cm reading, column bicarbonate only (t CO2e/ha) | -0.34 / -0.30 / -0.20 [m241] | -0.46 / -0.41 / -0.28 [m242] | -0.63 / -0.54 / -0.33 [m243] | -0.94 / -0.75 / -0.36 [m244] | -1.22 / -0.93 / -0.33 [m245] |
| Net, 60 cm reading (t CO2e/ha) | -0.34 / -0.30 / -0.20 [m246] | -0.47 / -0.41 / -0.28 [m247] | -0.64 / -0.55 / -0.35 [m248] | -1.00 / -0.82 / -0.45 [m249] | -1.33 / -1.06 / -0.51 [m250] |
| Net after the penalty of a 0-20 cm soil balance, floored at zero (t CO2e/ha) | -0.34 / -0.30 / -0.20 [m251] | -0.47 / -0.41 / -0.28 [m252] | -0.64 / -0.55 / -0.35 [m253] | -1.01 / -0.83 / -0.46 [m254] | -1.38 / -1.11 / -0.56 [m255] |

![Figure 7. Model 4: fan charts of net removal under the 20 cm reading (Method B) and the 60 cm reading at 40 t/ha, and under the 20 cm reading at 100 t/ha.](../figures/fig_m4_fan.png)

Figure 7. Model 4: fan charts of net removal under the 20 cm reading (Method B) and the 60 cm reading at 40 t/ha, and under the 20 cm reading at 100 t/ha.

Table 8. Project emissions at 40 t/ha by term. All factors are placeholders with ranges (A26): they must be replaced by documented factors under the GHG Accounting Module.

| Emission term (t CO2e/ha, cumulative to year 30) | P30 / P50 / P90 |
|---|---|
| Road haulage of rock | 0.074 / 0.098 / 0.170 [m256] |
| Loading and spreading | 0.055 / 0.070 / 0.100 [m257] |
| Quarry emissions allocated to fines | 0.060 / 0.100 / 0.179 [m258] |
| Monitoring (sampling trips, shipping, analysis) | 0.565 / 0.835 / 1.368 [m259] |
| Total | 0.840 / 1.109 / 1.642 [m260] |

Net removal is what the arithmetic counts minus emissions. At 40 t/ha and year 30 the amount counted at 20 cm is 0.085 / 0.172 / 0.833 [m261] t CO2e/ha with Method B and 0.042 / 0.087 / 0.507 [m262] with the column's own bicarbonate; counted at 60 cm it is 0.009 / 0.018 / 0.111 [m263]. All are small beside the potential of 15.0 [m264] t CO2e/ha if every cation dissolved and left the soil with bicarbonate (1 mol CO2 per mol of charge, before river and ocean losses; the feedstock ceiling in the inputs table is the same quantity per tonne of rock from the module's formula). Cations taken off in grazed biomass and any new carbonate are deducted in proportion from what leaves (median share kept 0.974 [m265], A38). The first version of this report subtracted both in full from the small share that leaves 60 cm, which made the stored figure 0.000 / 0.000 / 0.386 [m266] t CO2e/ha for a reason that was an accounting artefact; that rule is kept as a sensitivity and changes no sign. Emissions reach 0.84 / 1.11 / 1.64 [m267] t CO2e/ha, most of it monitoring, which accrues every year while the one-off haulage and spreading do not. Under the 20 cm reading the net at planning P30 therefore falls from -0.34 [m268] at year 1 to -1.12 [m269] at year 30.

Table 9. Sobol variance shares, at 40 t/ha unless stated [m270, m271, m272, m273, m274, m275]. The first-order index is the share of output variance explained by the input alone; the total index adds its interactions.

| Output | Input | First-order index | Total index |
|---|---|---|---|
| Net removal, 20 cm reading, year 30 | Rock dissolution rate | 0.19 | 0.36 |
| Net removal, 20 cm reading, year 30 | Monitoring emissions | 0.36 | 0.35 |
| Net removal, 20 cm reading, year 30 | Topsoil CEC at pH 7 | 0.08 | 0.15 |
| Net removal, 20 cm reading, year 30 | pH order of dissolution | 0.05 | 0.14 |
| Net removal, 20 cm reading, year 30 | Topsoil base saturation | 0.04 | 0.09 |
| Counted at 20 cm, year 30 | Rock dissolution rate | 0.32 | 0.58 |
| Counted at 20 cm, year 30 | Topsoil CEC at pH 7 | 0.13 | 0.24 |
| Counted at 20 cm, year 30 | pH order of dissolution | 0.09 | 0.23 |
| Counted at 20 cm, year 30 | Topsoil base saturation | 0.07 | 0.15 |
| Net removal, 20 cm reading, 100 t/ha, year 30 | Rock dissolution rate | 0.39 | 0.65 |
| Net removal, 20 cm reading, 100 t/ha, year 30 | pH order of dissolution | 0.14 | 0.30 |
| Net removal, 20 cm reading, 100 t/ha, year 30 | Topsoil CEC at pH 7 | 0.08 | 0.17 |
| Net removal, 20 cm reading, 100 t/ha, year 30 | Topsoil base saturation | 0.06 | 0.13 |
| Net removal, 60 cm reading, year 30 | Monitoring emissions | 0.87 | 0.88 |
| Net removal, 60 cm reading, year 30 | Rock dissolution rate | 0.02 | 0.07 |
| 60 cm reading after an unfloored soil-balance penalty, year 30 | Soil heterogeneity (CV) | 0.93 | 0.94 |
| 60 cm reading after an unfloored soil-balance penalty, year 30 | Monitoring emissions | 0.03 | 0.03 |
| Alkalinity past 60 cm, year 10 | Subsoil variable charge | 0.06 | 0.44 |
| Alkalinity past 60 cm, year 10 | pH order of dissolution | 0.09 | 0.39 |
| Alkalinity past 60 cm, year 10 | Topsoil CEC at pH 7 | 0.09 | 0.37 |

![Figure 8. Model 4: Sobol indices and tornado chart for net removal at year 30 under the 20 cm reading (40 t/ha, Method B).](../figures/fig_m4_sensitivity.png)

Figure 8. Model 4: Sobol indices and tornado chart for net removal at year 30 under the 20 cm reading (40 t/ha, Method B).

Different inputs drive different outputs. Under the 20 cm reading net removal at 40 t/ha follows rock dissolution rate (total index 0.36 [m276]), monitoring emissions (0.35 [m277]) and topsoil CEC at pH 7 (0.15 [m278]); the amount counted at 20 cm follows rock dissolution rate (0.58 [m279]) and topsoil CEC at pH 7 (0.24 [m280]). Under the 60 cm reading the net is the emission placeholders with a minus sign (0.88 [m281]). A soil-based balance over 0-20 cm can see none of it: its standard error at year 30 is 15.9 [m282] t CO2e/ha on a basaltic soil and 7.5 [m283] on a trachytic soil (medians), so the penalised balance is zero in 99.98% [m284] of draws at 40 t/ha.

Table 10. The three rates of the brief at year 30 (t CO2e/ha, planning P30 / P50 / P90, 50 kg N/ha). Model projections, not creditable removal.

| Rate (t/ha) | Fraction dissolved | Counted at 20 cm, Method B | Emissions | Net, 20 cm, Method B | Draws with positive net | Net, 20 cm, column bicarbonate | Net, 60 cm |
|---|---|---|---|---|---|---|---|
| 1 | 0.57 / 0.71 / 1.00 [m285] | 0.00 / 0.00 / 0.00 [m286] | 0.57 / 0.84 / 1.37 [m287] | -1.11 / -0.84 / -0.29 [m288] | 0% [m289] | -1.11 / -0.84 / -0.29 [m290] | -1.11 / -0.84 / -0.29 [m291] |
| 40 | 0.34 / 0.42 / 0.62 [m292] | 0.09 / 0.17 / 0.83 [m293] | 0.84 / 1.11 / 1.64 [m294] | -1.12 / -0.83 / -0.09 [m295] | 8% [m296] | -1.22 / -0.93 / -0.33 [m297] | -1.33 / -1.06 / -0.51 [m298] |
| 100 | 0.21 / 0.27 / 0.46 [m299] | 0.36 / 0.81 / 5.42 [m300] | 1.25 / 1.52 / 2.09 [m301] | -1.09 / -0.59 / 3.88 [m302] | 36% [m303] | -1.25 / -0.82 / 3.46 [m304] | -1.66 / -1.36 / -0.67 [m305] |

At 100 t/ha the exchange acidity of the topsoil is used up sooner and the upper tail of the 20 cm reading opens: net removal turns positive at planning P90 from year 14 [m1] under the 20 cm reading and 36% [m2] of draws are positive at year 30, and 29% [m306] with the column's own bicarbonate. That tail is where an emulator is weakest, so Model 4 reruns the PHREEQC column directly on a sample of its own draws. At 100 t/ha (40 [m307] draws, no acid deduction) the direct runs give a net of -1.49 / -1.14 / 2.80 [m308] t CO2e/ha at year 30 against -1.50 / -1.15 / 1.36 [m309] from the emulator on the same draws, with 13 [m310] and 12 [m311] positive draws (13 [m312] and 7 [m313] with the column's own bicarbonate). At 40 t/ha (20 [m314] draws) they give -1.02 / -0.84 / -0.16 [m315] against -1.00 / -0.81 / -0.25 [m316], with 2 [m317] and 1 [m318] positive draws. Under the 60 cm reading the same direct runs give -1.76 / -1.61 / -0.39 [m319] at 100 t/ha against -1.74 / -1.62 / -0.79 [m320] from the emulator, with 3 [m321] and 0 [m322] positive draws, and -1.29 / -1.06 / -0.42 [m323] against -1.29 / -1.05 / -0.43 [m324] at 40 t/ha, with 0 [m325] and 0 [m326]. The first emulator of this revision damped the 100 t/ha tail and was retrained with 360 [m327] extra column runs at the three design rates (D20). On this sample the emulator still understates the upper tail at 100 t/ha, most of all with the column's own bicarbonate, so the P90 values and the shares of positive draws in the table for that rate are read as lower bounds and the direct runs are the better guide to them. The 100 t/ha result rests on the exchange capacity of the topsoil and on the field dissolution rate, neither measured at the site, and on the 20 cm reading being accepted (question 15 for Isometric).

Answer to (c). At 40 t/ha net removal per hectare is negative at planning P30 and P50 in every year to 30 under both readings and under all three treatments of acidity, and under the 60 cm reading it is negative at planning P90 as well. At 100 t/ha the 20 cm reading has a positive upper tail, with planning P90 above zero from year 14 [m328], while its P30 and P50 stay negative. This is a statement about timing on a high-capacity soil and about project emissions, not evidence that the rock fails to weather. Nothing here is creditable removal, and at planning P30, the level the protocol issues on, the model gives no year within its 30-year horizon at which the balance turns positive at any of the three rates.

## 6. Question (d): value of information of the first measurements

Value of information is the expected gain in the planning P30 of a target if a measurement removed the uncertainty of the inputs it informs (D12). The estimator is noisy, so each target carries a noise floor: the largest gain the same estimator finds for twenty sets of random inputs that do nothing. A measurement is ranked only where it clears the floor (D18). Because a P30 is not an average, the quantity can also be negative, which means that resolving the input would lower the expected P30; negative values are shown and never ranked. Ten candidate first measurements were tested on four targets. Number clearing the floor: 1 [m329] for the net after the penalty of a 0-20 cm soil balance, floored at zero, under the 20 cm reading at year 30; 5 [m330] for net removal under the 20 cm reading at year 30; 6 [m331] for alkalinity past 60 cm at year 30; and 3 [m332] for the fraction dissolved at year 10.

Table 11. First measurements, merged across targets by one rule (D18): a gain counts if it clears the noise floor and is at least 1% of the resolvable gain of the target (its mean minus its P30); target priority (penalised balance at 20 cm floored at zero, net at 20 cm, alkalinity past 60 cm, fraction dissolved), then gain per euro; each measurement once; no padding. At 40 t/ha the first target is minus the emissions in nearly every draw, because the penalty of the soil balance exceeds what is counted, so only the monitoring log can move it and it ranks first by construction [m333]. The floor depends on how many inputs a measurement informs, so it differs between rows of one target. Costs are indicative (A28). The index is in percentage points of the resolvable gain per 1,000 EUR; it ranks within a target and is not a return.

| Rank | Measurement | Target on which it counts | Gain in planning P30 | Noise floor | Share of the resolvable gain | Indicative cost (EUR) | Ranking index (share per 1,000 EUR) | Note |
|---|---|---|---|---|---|---|---|---|
| 1 | Monitoring logistics log (first year: trips, distances, sample shipping) | Net after the measurement penalty (floored at zero), 20 cm reading, year 30 | 0.22 t CO2e/ha | 0.0036 | 83.1% | 200 | 415.3 |  |
| 2 | Topsoil CEC, base saturation and pH (24 composite samples) | Net removal, 20 cm reading, year 30 | 0.015 t CO2e/ha | 0.0030 | 4.3% | 1,260 | 3.4 |  |
| 3 | Rock dissolution: batch reactor series | Net removal, 20 cm reading, year 30 | 0.031 t CO2e/ha | 0.0031 | 8.8% | 2,750 | 3.2 |  |
| 4 | Rock in soil columns (rate and pH feedback) | Net removal, 20 cm reading, year 30 | 0.044 t CO2e/ha | 0.0050 | 12.3% | 5,500 | 2.2 |  |
| 5 | Subsoil 20-60 cm CEC and bases (8 profiles x 2 depths) | Alkalinity leaving 60 cm, year 30 | 0.0019 t CO2e/ha | 0.00013 | 4.6% | 720 | 6.3 |  |
| 6 | Lysimeters: drainage and nitrate (32, one year) | Alkalinity leaving 60 cm, year 30 | 0.0018 t CO2e/ha | 0.00014 | 4.3% | 49,280 | 0.1 |  |
| 7 | Bulk density and field water content (20 rings) | Net removal, 20 cm reading, year 30 | 0.0066 t CO2e/ha | 0.0050 | 1.9% | 300 | 6.2 | marginal |

![Figure 9. Model 4: value of information for net removal under the 20 cm reading at year 30, before and after the measurement penalty; the dotted marks are the noise floor.](../figures/fig_m4_voi.png)

Figure 9. Model 4: value of information for net removal under the 20 cm reading at year 30, before and after the measurement penalty; the dotted marks are the noise floor.

Table 12. Gain in planning P30 for every candidate measurement on every target, with whether it clears that target's noise floor [m334]. Units are t CO2e/ha except the last column, a fraction.

| Measurement | Penalised balance, 20 cm, y30 | Net, 20 cm, Method B, y30 | Net, 20 cm, column bicarbonate, y30 | Net, 20 cm, 100 t/ha, y30 | Past 60 cm, y30 | Fraction dissolved, y10 |
|---|---|---|---|---|---|---|
| Monitoring logistics log (first year: trips, distances, sample shipping) | 0.22 (yes) | 0.11 (yes) | 0.16 (yes) | -0.031 (no) | 0.00005 (no) | 0.00011 (no) |
| Grazing offtake from farm records | 0.0023 (no) | 0.00016 (no) | -0.00084 (no) | -0.00080 (no) | 0.00005 (no) | 0.00002 (no) |
| Bulk density and field water content (20 rings) | 0.0020 (no) | 0.0066 (yes) | 0.00020 (no) | 0.0078 (yes) | 0.00036 (yes) | 0.00043 (no) |
| Subsoil 20-60 cm CEC and bases (8 profiles x 2 depths) | 0.0014 (no) | 0.0015 (no) | 0.0023 (no) | 0.0056 (no) | 0.0019 (yes) | 0.00011 (no) |
| Topsoil CEC, base saturation and pH (24 composite samples) | 0.00087 (no) | 0.015 (yes) | 0.0060 (yes) | 0.057 (yes) | 0.0025 (yes) | 0.0013 (yes) |
| Rock dissolution: batch reactor series | 0.0014 (no) | 0.031 (yes) | 0.013 (yes) | 0.37 (yes) | 0.0042 (yes) | 0.050 (yes) |
| Feedstock replicate analyses and XRD (3 each) | 0.00054 (no) | -0.00093 (no) | 0.0020 (no) | 0.0039 (no) | 0.00005 (no) | 0.00000 (no) |
| Rock in soil columns (rate and pH feedback) | 0.0023 (no) | 0.044 (yes) | 0.019 (yes) | 0.56 (yes) | 0.0055 (yes) | 0.045 (yes) |
| Lysimeters: drainage and nitrate (32, one year) | 0.0018 (no) | 0.0023 (no) | 0.0020 (no) | 0.0036 (no) | 0.0018 (yes) | 0.00028 (no) |
| Soil heterogeneity pilot (30 cores, tracers) | -0.00014 (no) | -0.00057 (no) | 0.0021 (no) | 0.00026 (no) | 0.00006 (no) | -0.00025 (no) |

Three cautions apply. First, the gain per euro is a ranking index and not a return: at 40 t/ha the net balance is negative at planning P30 and P50 under every reading, so no measurement changes the credits a trial would earn. Second, the estimate assumes each measurement removes all uncertainty in its inputs, which flatters the laboratory rate tests: the lab simulator in section 7 shows that a batch series leaves most of the field-rate uncertainty in place, so rock in soil columns or mesocosms is the rate test to prefer. Third, costs are indicative.

The list differs from the first version of this report, which ranked on the 60 cm reading and on a penalty balance without the floor. On those targets the first five were: soil heterogeneity pilot (30 cores, tracers); monitoring logistics log (first year: trips, distances, sample shipping); subsoil 20-60 cm CEC and bases (8 profiles x 2 depths); topsoil CEC, base saturation and pH (24 composite samples); rock dissolution: batch reactor series [m335]. The soil heterogeneity pilot led that list because heterogeneity sets the size of an unfloored penalty. With the floor, and with the penalty larger than what is counted in nearly every draw at 40 t/ha, the pilot cannot change the planning numbers. It remains a baseline requirement of the protocol, and its tracer result still decides whether a soil mass balance is worth attempting at all. At 100 t/ha, where the upper tail of the 20 cm reading is positive, the largest gains come from rock in soil columns (rate and pH feedback) (0.56 t CO2e/ha) and rock dissolution: batch reactor series (0.37 t CO2e/ha) [m336]. The practical reading: start the monitoring log and the baseline soil chemistry at once, put rock into soil columns or mesocosms rather than buying a batch series alone, and ask Isometric questions 15 and 16 before choosing between a soil-based and a porewater-based design, because the model says a soil-based balance over 0-20 cm cannot resolve the removal on these soils.

## 7. Question (e): a forward model that updates as data arrive

### 7.1 The updater

`models/update_with_field_data.py` reads field and lab results from `data/field` (templates in `data/field/templates`, instructions in `data/field/README.md`) and updates the model in two stages (D17). Measurements of a single input, such as baseline CEC, base saturation, pH, bulk density, subsoil bases, feedstock analyses, soil heterogeneity or a mesocosm rate, update that input's prior exactly on a fine grid. Measurements that need the soil model, such as drainage, the pH change against control, the dissolution visible to soil mass balance or cation export from lysimeters, then reweight the Monte Carlo sample through the Model 2 emulator. The script writes the prior and updated percentiles of every input and of net removal, and a file of proposed prior overrides that a person must review before it is applied. It never changes the priors itself.

No real observations exist (0 [m337] on disk), so the updater was tested on synthetic data drawn from a known truth (A37). It updated 10 [m338] inputs; the 90% interval of each narrowed to a median of 0.19 [m339] of its prior width, and the truth lay inside the updated 90% interval for 100% [m340] of them. The effective sample size after the model-based stage was 2,237 [m341] of 10,000 [m342] draws. Net removal at year 30 under the 20 cm reading: prior -1.11 / -0.81 / -0.09 [m343], updated -1.33 / -1.05 / -0.52 [m344] (P30 / P50 / P90; synthetic truth -1.06 [m345]). Under the 60 cm reading: prior -1.32 / -1.05 / -0.51 [m346], updated -1.37 / -1.09 / -0.55 [m347] (truth -1.09 [m348]). The synthetic soil and rock data sharpen the soil terms; the level of the net is still set by monitoring emissions, which only a logistics record can inform. Lysimeters at or above 30 cm are read as the flux across 20 cm, deeper ones as export past 60 cm (D20).

![Figure 10. Updater self-test on synthetic data (not field results): priors and updated distributions of the inputs, and net removal.](../figures/fig_update_selftest.png)

Figure 10. Updater self-test on synthetic data (not field results): priors and updated distributions of the inputs, and net removal.

### 7.2 Lab tests before the field

`models/lab_simulator.py` predicts what batch reactors, soil columns and mesocosms would show before they are run, and `report/lab_test_plan.md` turns that into a plan. Batch reactors (pH-stat, three pH values, five sampling times, three replicates) recover the pH order of dissolution with a standard error near 0.020 [m349] in the reactor. With an allowance of 0.05 for the step from a stirred reactor to soil (config `lab.lab_order_extra_sd`), the order's SD narrows from 0.115 [m350] to 0.049 [m351]. Batch reactors inform the field rate only through the lab-to-field factor (White and Brantley 2003; A36). Soil columns flushed with three years of drainage in 16 weeks retain 100.0% [m352] of the released charge at 40 t/ha and leach 0.0% [m353]: a column test confirms retention and will not show alkalinity export. Mesocosms run for 12 months release 3.2% [m354] of the rock at 40 t/ha and 2.9% [m355] at 100 t/ha and raise base saturation in 0-10 cm by 0.075 and 0.172 [m356] and pH by 0.13 and 0.30 [m357]. The smallest number of mesocosms per treatment that gives 80% power on base saturation at 40 t/ha is 3 [m358].

Table 13. Mesocosms after 12 months with homogenised soil: power at alpha 0.05 and what the test would teach about the field rate (prior SD of log10 rate 0.289) [m359].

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

The recalibration path was tested by simulating 25 [m360] batch data sets at each of three true parameter sets and fitting them. The largest bias was 0.004 [m361] in the order and 0.004 [m362] in log10 of the lab rate. The nominal 95% interval from the plain reactor-level bootstrap covered the truth in 80% to 88% [m363] of sets for the order and 88% to 96% [m364] for the rate (lowest to highest of the three truths). A coverage figure from 25 sets has a sampling error of about 4 points. The interval for the order is therefore too narrow: 9 reactors leave only 6 [m365] replicate degrees of freedom. The standard error passed to the updater is widened by 1.25 [m366] (the t multiplier over 1.96), which gives coverage of 84% to 100% [m367] for the order and 96% [m368] for the rate. The spread of the fitted order across sets (0.019 to 0.021 [m369]) is close to the mean bootstrap standard error (0.018 to 0.021 [m370]), so the standard error is unbiased and only uncertain. In the update itself the allowance for the step from reactor to soil is larger than either.

Answer to (e). The forward model exists, runs from one command and has been shown to recover a known truth from synthetic data. The order of work it supports is: baseline soil and feedstock replicates, then mesocosms for the field rate, then lysimeters and repeated soil rounds, with the updater run after each.

## 8. A second perspective: proton budget, biochar and rock-char

At the user's request the model was given biochar and rock-char parameters and a second way of looking at the problem (D16). The second view is a proton budget: rock alkalinity, less the acidity from nitrate leaching, fills the soil's exchange acidity like a piston, and carbonic alkalinity leaves 60 cm only once the fill passes 70 to 100% of the capacity. It needs no PHREEQC, runs in seconds, and keeps rock alkalinity and biochar carbon in separate ledgers with separate durability (D7).

Table 14. Proton-budget ledger: onset of alkalinity export below 60 cm [m371]. A quick screen, not a forecast: see text.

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

The ledger and PHREEQC seem to disagree: at 100 t/ha the ledger has export under way by year 30 in 76% [m372] of draws, while the PHREEQC column at 100 t/ha has exported 0.5% [m373] of the released charge. They measure different things (onset against amount), so the ledger's rule was applied to the 300 PHREEQC runs themselves (`models/ledger_check.py`). For the 34 [m374] runs at 60 to 100 t/ha, the ledger's own release, first order with no dependence on pH, dissolves 65% [m375] of the rock by year 30 where PHREEQC dissolves 32% [m376] (medians), because in PHREEQC the rising pH slows the rock. Fed with the PHREEQC release, the ledger has export begun by year 30 in 12% [m377] of those runs, against 53% [m378] with its own release, and its exported share at year 30 is 0.0% / 0.6% [m379] (P50 / P90) beside PHREEQC's 0.2% / 2.6% [m380]; with its own release it would be 3.6% / 44.7% [m381]. Most of the disagreement is therefore about how much rock dissolves, not about storage.

Two differences remain, and they point in opposite directions. At high rates the ledger brings export forward because it leaves out the slowing of dissolution as pH rises, so its breakthrough years are the earliest plausible and not the expected. At 1 to 10 t/ha the soil stays acid, PHREEQC dissolves more rock than the ledger (75% [m382] against 63% [m383] by year 30), and exchange equilibrium lets a little alkalinity through before the sites are full (1.3% [m384] of the release at the median) where the piston rule lets none. The ledger is a quick screen for when export could begin at high rates; it is not a bound on the amount exported at any rate.

Table 15. Ledger against PHREEQC on the same 300 hypercube runs, fill fraction 0.85 [m385]. The fill ratio is net alkalinity added divided by the exchange acidity of 0-60 cm.

| Rates | Runs | Dissolved by year 30: PHREEQC / ledger | Fill ratio at year 30 with PHREEQC release (P50 / P90) | Same with ledger release | Export share, PHREEQC (P50 / P90) | Export share, ledger rule on PHREEQC release (P50 / P90) |
|---|---|---|---|---|---|---|
| 1-10 t/ha | 150 | 0.75 / 0.63 | -0.05 / 0.04 | -0.06 / 0.04 | 0.013 / 0.032 | 0.000 / 0.000 |
| 10-60 t/ha | 116 | 0.48 / 0.58 | 0.19 / 0.50 | 0.25 / 0.79 | 0.004 / 0.026 | 0.000 / 0.000 |
| 60-100 t/ha | 34 | 0.32 / 0.65 | 0.45 / 0.85 | 0.88 / 1.60 | 0.003 / 0.026 | 0.000 / 0.006 |

The proton budget is a screen for when alkalinity starts to leave the whole 0-60 cm profile, so it speaks to the 60 cm reading only; it has no 20 cm plane (D20).

### Biochar and rock-char

In the PHREEQC amendment runs, co-applied lime or alkaline biochar raises soil pH and so slows the rock: at 40 t/ha the fraction dissolved by year 30 is 0.38 [m386] for rock alone, 0.31 [m387] with 2 t/ha of lime, 0.36 [m388] with central biochar, and 0.41 [m389] for a rock-char blend (which carries less rock). Exported shares at year 30 stay between 0.5% and 0.8% in every amendment run [m390], so no tested amendment unlocks export within 30 years. Biochar does bring its own carbon: 10 t/ha holds 13.8 [m391] to 31.8 [m392] t CO2/ha after 100 years (P10 to P90, gross of production emissions; Woolf et al. 2021; A34), and by simple extrapolation 2.6 [m393] to 10.4 [m394] after 1,000 years. That is a different pool with a different durability and a different protocol; it must not be added to the weathering ledger.

Biochar also interferes with the soil mass balance. Its ash carries base cations without the rock's tracer, so a mass balance that ignores it misreads them: the bias is 3.2% [m395] of the rock's cations at 40 t/ha and 126% [m396] at 1 t/ha (medians). Any co-applied amendment must be analysed like the feedstock (question 13 for Isometric). In the trial statistics, a rock by biochar interaction is hard to detect even in the best case: power at year 10 is 0.35 [m397] for pH and 0.01 [m398] for base saturation.

![Figure 13. Carbon ledger at 40 t/ha of product: rock alkalinity and biochar carbon kept as separate pools.](../figures/fig_rc_carbon_ledger.png)

Figure 13. Carbon ledger at 40 t/ha of product: rock alkalinity and biochar carbon kept as separate pools.

## 9. The explorer and the guide

`report/interactive/explorer.html` is a single offline file in black and white with seven tabs: soil profile over time, a what-if panel on the Model 2 emulator, net removal under both readings (with the first-measurements list of section 6 as the default view of its value-of-information panel), rock-char and biochar, lab mode, trial statistics and an About tab. It embeds 54 [m399] PHREEQC scenarios and a 1,215 [m400]-point emulator grid; 4.3% [m401] of grid points lie outside the range the emulator was trained on and are flagged as such in the page. `report/interactive/guide.html` is a companion for readers who are not specialists, built from the same data in the same run: the five findings with the evidence behind each, the path of one tonne of rock, the protocol checklist, a comparison of two scenarios, the measurement ranking, the planned lab tests with their predicted results, and a glossary. Neither file carries raw feedstock values. `site/` holds a copy of both with a landing page, for private hosting.

## 10. The three assumptions that matter most

1. **Where removal is counted, and the exchange capacity above and below 20 cm (D20, A10, A11, A31).** The 20 cm reading counts cations that the model then holds between 20 and 60 cm for decades; whether certificates would be issued on that is question 15 for Isometric. How much crosses 20 cm depends most on rock dissolution rate, topsoil CEC at pH 7 and pH order of dissolution (total Sobol indices 0.58 [m402], 0.24 [m403] and 0.23 [m404] for the amount counted at 20 cm). No table of CEC at pH 7, effective CEC or variable charge was obtained for the site's soils; Model 2 uses one exchanger per layer calibrated to literature ranges (Madeira et al. 2003; Auxtero et al. 2004). In the proton budget the subsoil's variable charge carries a total Sobol index of 0.70 [m405] for the year export begins. Baseline CEC, base saturation and subsoil profiles replace it.
2. **Monitoring emissions of 0.005 to 0.05 t CO2e/ha/yr (A26).** A placeholder with no site record behind it. It carries a total Sobol index of 0.35 [m406] for net removal at year 30 under the 20 cm reading and 0.88 [m407] under the 60 cm reading, and sets how negative the net is. A logistics log from the first year replaces it.
3. **Soil tracer level and soil heterogeneity (A15, A16, A29, A33).** Whether the trial soils are closer to the basaltic or the trachytic endmember decides whether a soil mass balance can work at all, and soil heterogeneity explains 0.94 [m408] of the variance of the 60 cm reading after an unfloored penalty. Under the 20 cm reading the model says a soil balance cannot resolve the removal at 40 t/ha for any heterogeneity inside the prior, so this assumption decides the quantification method more than the amount. Neither has been measured at the site. A 30-core pilot replaces both.

Other limits to keep in mind: the reading of the non-carbonic deduction, where Method B and the column's own bicarbonate differ by about a factor of two in what they count; the dissolution rate, a field-scale prior spanning more than an order of magnitude; the emulator, which predicts the share past 20 cm of a held-out run to within a typical factor of 1.52 [m409] at 40 t/ha and 1.71 [m410] at 100 t/ha; for the small export past 60 cm it reproduces the median of held-out runs (0.0069 against 0.0072 [m411]) but understates their mean (0.0310 against 0.0183 [m412]) and does not reproduce single draws (correlation 0.70 [m413], D14), so the upper tails of both readings are lower bounds; organic acids, preferential flow and secondary clay formation, which are not modelled (A31); and the documents not fetched, listed in A5.

## 11. Verification

Table 16. Checks run on this build. Test names refer to the `tests` folder.

| Check | Result |
|---|---|
| pytest | 44 passed, 0 failed, 0 skipped (last full run before this build: 4 December 2026, 06:23) |
| Forward and inverse soil mass balance (`test_model1.py`) | Exact round trip; density-invariant; reproduces the published Mg-based dissolved fraction of Dietzen et al. 2026 and the consistency of Suhrhoff et al. 2025 Table 2 |
| PHREEQC base-cation conservation (`test_model2.py`) | Error of the base-cation balance relative to the cations added so far. Scenario runs: at most 0.023 [m414] in any year and 0.0025 [m415] from year 10 on. The 660 [m416] emulator training runs: at most 0.077 [m417], in year 1 [m418] when the cations added so far are smallest, 0.0079 [m419] from year 10 on and a median of 0.0005 [m420]. Amendment runs: 0.0029 [m421]. The first version quoted the scenario runs alone as all runs |
| Efficiency factor of Method B (`test_model2.py`) | End points and the laboratory to in-situ pH pair published in Dietzen et al. 2026 for the factor of Dietzen and Rosing 2023 reproduced |
| Equation 4, value of information and ledger (`test_model4.py`) | Net equals stored minus emissions; the measurement penalty is never negative; the 60 cm reading is capped at the 20 cm reading; the proportional rule for biomass keeps at least as much as the additive rule; no acid reading counts more than no deduction; a dummy measurement stays under the noise floor; the merged list follows its rule; the piston conserves charge |
| Report (`test_report.py`) | Ten tagged numbers re-read from their source files; Markdown, PDF, summary, lab plan, README and explorer scanned for long dashes and local paths |
| Emulator against direct PHREEQC runs at random Monte Carlo draws | Largest error in the dissolved fraction at year 30: 0.054 [m422]; mean exported share PHREEQC against emulator 0.0238 / 0.0098 [m423]; share past 20 cm at year 30 (P30 / P50 / P90), PHREEQC 0.020 / 0.032 / 0.193 [m424] against emulator 0.024 / 0.033 / 0.118 [m425] at 40 t/ha, and 0.040 / 0.086 / 0.491 [m426] against 0.046 / 0.075 / 0.368 [m427] at 100 t/ha; amount counted at 60 cm at 100 t/ha, year 30 (mean, t CO2e/ha), PHREEQC against emulator 0.316 / 0.110 [m428] |
| Charge past 20 cm (`test_model2.py`) | Summed flux across 20 cm against the balance of the subsoil: largest difference 0.038 [m429] of the release; the bicarbonate part never above the whole. Alkalinity past 60 cm above the cation charge past 20 cm (by more than 0.01 of the release) in 5.7% [m430] of hypercube runs, by at most 0.034 [m431]: avoided acid export, not counted (D22); bicarbonate past 60 cm above bicarbonate past 20 cm in 0.0% [m432]. Central column against the emulator at 100 t/ha, year 30: 0.225 / 0.172 [m433] |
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
| `report/interactive/guide.html` | Offline guide for readers who are not specialists; same data as the explorer. |
| `site/` | Landing page, guide and explorer for private hosting; built from files in git only. |
| `REVIEW.md` | Review of the first version: issues, evidence, fixes, and the change in the headline numbers. |
| `ASSUMPTIONS.md`, `DECISIONS.md` | Every assumption (A1 to A38) and decision (D1 to D22) with its reason. |
| `README.md` | How to run, what is where, and the three assumptions that matter most. |
| `tests/` | pytest checks, including the non-disclosure scan of files, history and this PDF. |

To rerun everything: `.venv/bin/python run_all.py`. To update with field data: fill a template in `data/field`, then `.venv/bin/python run_all.py update`.

## Appendix A. Source of every tagged number

Table 18. Every number tagged in the text, with the file and key it was read from at build time.

| Tag | File in data/derived | Key, or row filter and columns | As shown |
|---|---|---|---|
| m1 | `results.json` | model4 > net_nfz_first_positive_year > 100t_B_insitu_net > P90 | 14 |
| m2 | `results.json` | model4 > net_nfz_share_of_draws_positive_y30 > 100t_B_insitu_net | 36% |
| m3 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=tau; year=10 \| P30, P50, P90 | 16% / 21% / 35% |
| m4 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=tau; year=30 \| P30, P50, P90 | 34% / 42% / 62% |
| m5 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=nfz_share; year=30 \| P30, P50, P90 | 2.3% / 3.8% / 13.2% |
| m6 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=exp_share; year=30 \| P30, P50, P90 | 0.19% / 0.38% / 1.79% |
| m7 | `results.json` | model4 > nfz_hco3_part_of_flux_p30_p50_p90_y30 > 40t | 0.40 / 0.48 / 0.68 |
| m8 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=30 \| P30, P50, P90 | -1.12 / -0.83 / -0.09 |
| m9 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=net_nfz; year=30 \| P30, P50, P90 | -1.22 / -0.93 / -0.33 |
| m10 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P30, P50, P90 | -1.33 / -1.06 / -0.51 |
| m11 | `results.json` | model4 > net_nfz_share_of_draws_positive_y30 > 40t_column_hco3 | 4% |
| m12 | `results.json` | model4 > net_nfz_share_of_draws_positive_y30 > 40t_A_net | 8% |
| m13 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| share_positive | 0.2% |
| m14 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=emissions; year=30 \| P30, P50, P90 | 0.84 / 1.11 / 1.64 |
| m15 | `results.json` | model1 > ti_contrast_p50_basaltic | 1.2 |
| m16 | `model1_min_detectable_tau.csv` | parent=basaltic; rate_t_ha=100; cv=0.15; depth_m=0.1; post_add=1.0; n=30 \| mdtau | 0.50 |
| m17 | `results.json` | model1 > ti_contrast_p50_trachytic | 4.0 |
| m18 | `model1_min_detectable_tau.csv` | parent=trachytic; rate_t_ha=40; cv=0.15; depth_m=0.1; post_add=1.0; n=30 \| mdtau | 0.45 |
| m19 | `results.json` | trial_statistics > visible_dissolution_0_10cm_rock40 > 10 | 1.2% |
| m20 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 3 | 0.06 |
| m21 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 10 | 0.07 |
| m22 | `results.json` | trial_statistics > holm_bs_power_planned_rock40 > 3 | 1.00 |
| m23 | `results.json` | trial_statistics > holm_ph_power_planned_rock40 > 3 | 0.94 |
| m24 | `results.json` | model4 > cert_nfz_share_of_draws_penalised_to_zero_y30 > 40t | 99.98% |
| m25 | `results.json` | model4 > cert_nfz_share_of_draws_penalised_to_zero_y30 > 100t | 96% |
| m26 | `results.json` | model3 > eta_river_used | 0.99 |
| m27 | `results.json` | model3 > eta_ocean_p5_p30_p50_p95 > 2 | 0.839 |
| m28 | `results.json` | model3 > eta_total_p5_p30_p50_p95 > 0 | 0.827 |
| m29 | `results.json` | model3 > eta_total_p5_p30_p50_p95 > 3 | 0.834 |
| m30 | `model4_first_measurements.csv` | first five rows | table |
| m31 | `results.json` | lab > batch_order_sd_prior_after > 0 | 0.115 |
| m32 | `results.json` | lab > batch_order_sd_prior_after > 1 | 0.049 |
| m33 | `results.json` | lab > batch_field_log10k_sd_prior_after > 0 | 0.289 |
| m34 | `results.json` | lab > batch_field_log10k_sd_prior_after > 1 | 0.258 |
| m35 | `results.json` | lab > mesocosm_field_log10k_sd_after_100t_n4 | 0.136 |
| m36 | `results.json` | model1 > appendix3_samples_per_treatment | 35 |
| m37 | `model1_min_detectable_tau.csv` | parent=trachytic; rate_t_ha=80; cv=0.15; depth_m=0.1; post_add=1.0; n=30 \| mdtau | 0.40 |
| m38 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=credit_frac_nfz; year=10 \| P30, P50, P90 | 0.1% / 0.3% / 1.8% |
| m39 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 1.8% / 3.3% / 12.6% |
| m40 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 0.9% / 1.7% / 7.6% |
| m41 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac; year=30 \| P30, P50, P90 | 0.18% / 0.37% / 1.74% |
| m42 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=1 \| P30 | -0.34 |
| m43 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=10 \| P30 | -0.62 |
| m44 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=30 \| P30 | -1.12 |
| m45 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P30 | -1.33 |
| m46 | `results.json` | model2 > training_runs | 660 |
| m47 | `results.json` | model4 > n_mc | 10,000 |
| m48 | `results.json` | phase2 > rain_mm | 1,365 / 1,975 / 2,564 |
| m49 | `results.json` | phase2 > drainage_mm | 392 / 1,157 / 1,935 |
| m50 | `results.json` | phase2 > cec7_range | 8.7 / 17.9 / 43.1 |
| m51 | `results.json` | phase2 > ecec_range | 6.7 / 10.0 / 16.7 |
| m52 | `results.json` | phase2 > q_eta15_all > 0 | 0.27 |
| m53 | `results.json` | phase2 > q_eta2_all > 0 | 0.36 |
| m54 | `results.json` | phase2 > na_k_share_of_charge | 0.18 |
| m55 | `results.json` | model4 > potential_t_co2_ha_40t_p50 | 15.0 |
| m56 | `results.json` | model1 > app_cv | 0.15 |
| m57 | `results.json` | model1 > fs_rel_err | 0.10 |
| m58 | `model1_tracer_contrast.csv` | all rows | table |
| m59 | `model1_min_detectable_tau.csv` | cv 0.15, depth 0.1 m, post_add 1.0 | table |
| m60 | `results.json` | model1 > appendix3_samples_per_treatment | 35 |
| m61 | `results.json` | model1 > power_tau025_basaltic_40t_n30 | 0.03 |
| m62 | `results.json` | model1 > power_tau025_trachytic_40t_n30 | 0.37 |
| m63 | `results.json` | model1 > power_tau05_basaltic_100t_n30 | 0.81 |
| m64 | `results.json` | model1 > power_tau05_trachytic_100t_n30 | 0.99 |
| m65 | `results.json` | model1 > prior_power_share_ge80_basaltic | 0.00 |
| m66 | `results.json` | model1 > prior_power_share_ge80_trachytic | 0.00 |
| m67 | `results.json` | model1 > mdtau_100t_basaltic_range_sens | 0.40 to 0.65 |
| m68 | `results.json` | model1 > mdtau_100t_trachytic_range_sens | 0.20 to 0.35 |
| m69 | `results.json` | trial_statistics > visible_dissolution_0_10cm_rock40 > 3 | 0.1% |
| m70 | `results.json` | trial_statistics > visible_dissolution_0_10cm_rock40 > 5 | 0.3% |
| m71 | `results.json` | trial_statistics > visible_dissolution_0_10cm_rock40 > 10 | 1.2% |
| m72 | `results.json` | trial_statistics > visible_dissolution_0_10cm_rock100 > 10 | 3.4% |
| m73 | `results.json` | model4 > se_stored_nfz_40t_basaltic_p50_y30 | 15.9 |
| m74 | `results.json` | model4 > se_stored_nfz_40t_trachytic_p50_y30 | 7.5 |
| m75 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=stored_nfz; year=30 \| P30, P50, P90 | 0.09 / 0.17 / 0.83 |
| m76 | `results.json` | trial_statistics > n_sim | 400 |
| m77 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 1 | 0.06 |
| m78 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 3 | 0.06 |
| m79 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 5 | 0.06 |
| m80 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock40 > 10 | 0.07 |
| m81 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock100 > 1 | 0.06 |
| m82 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock100 > 3 | 0.06 |
| m83 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock100 > 5 | 0.04 |
| m84 | `results.json` | trial_statistics > protocol_ttest_power_planned_rock100 > 10 | 0.04 |
| m85 | `results.json` | trial_statistics > protocol_ttest_power_small_plots_rock40 > 1 | 0.05 |
| m86 | `results.json` | trial_statistics > protocol_ttest_power_small_plots_rock40 > 3 | 0.05 |
| m87 | `results.json` | trial_statistics > protocol_ttest_power_small_plots_rock40 > 5 | 0.06 |
| m88 | `results.json` | trial_statistics > protocol_ttest_power_small_plots_rock40 > 10 | 0.07 |
| m89 | `results.json` | trial_statistics > holm_bs_power_planned_rock40 > 1 | 0.60 |
| m90 | `results.json` | trial_statistics > holm_bs_power_planned_rock40 > 3 | 1.00 |
| m91 | `results.json` | trial_statistics > holm_bs_power_planned_rock40 > 5 | 1.00 |
| m92 | `results.json` | trial_statistics > holm_bs_power_planned_rock40 > 10 | 1.00 |
| m93 | `results.json` | trial_statistics > holm_ph_power_planned_rock40 > 1 | 0.35 |
| m94 | `results.json` | trial_statistics > holm_ph_power_planned_rock40 > 3 | 0.94 |
| m95 | `results.json` | trial_statistics > holm_ph_power_planned_rock40 > 5 | 0.99 |
| m96 | `results.json` | trial_statistics > holm_ph_power_planned_rock40 > 10 | 1.00 |
| m97 | `results.json` | trial_statistics > manova_power_planned > 1 | 0.76 |
| m98 | `results.json` | trial_statistics > manova_power_planned > 3 | 0.97 |
| m99 | `results.json` | trial_statistics > manova_power_planned > 5 | 1.00 |
| m100 | `results.json` | trial_statistics > manova_power_planned > 10 | 1.00 |
| m101 | `stats_feasibility.csv` | layout=planned_5x4_80m \| area_needed_ha | 15.5 |
| m102 | `results.json` | trial_statistics > plots_fit_10ha_by_side > 80 | 12 |
| m103 | `stats_feasibility.csv` | layout=fits_10ha_4x3_80m \| area_needed_ha | 9.3 |
| m104 | `stats_feasibility.csv` | layout=small_plots_5x6_48m \| area_needed_ha | 9.4 |
| m105 | `stats_feasibility.csv` | layout=biochar_2x2_4blocks_48m \| area_needed_ha | 5.0 |
| m106 | `results.json` | trial_statistics > wilcoxon_4_plots_max_power | 0.00 |
| m107 | `results.json` | trial_statistics > mixed_vs_plot_mean_same_decision | 90% |
| m108 | `stats_variance_components.csv` | layout=planned_5x4_80m; year=5; var_ratio=0.25 \| true_between_plot_share | 0.20 |
| m109 | `stats_variance_components.csv` | layout=planned_5x4_80m; year=5; var_ratio=0.25 \| est_share_p10, est_share_p90 | 0.00 to 0.38 |
| m110 | `results.json` | model2 > release_frac_40t > 1 | 3.2% |
| m111 | `results.json` | model2 > release_frac_40t > 10 | 21.1% |
| m112 | `results.json` | model2 > release_frac_40t > 30 | 37.9% |
| m113 | `results.json` | model2 > ph_top_insitu_start | 5.08 |
| m114 | `results.json` | model2 > ph_top_insitu_40t > 10 | 5.44 |
| m115 | `results.json` | model2 > ph_top_insitu_40t > 30 | 5.72 |
| m116 | `results.json` | model2 > ph_top_insitu_ctrl_y30 | 4.56 |
| m117 | `results.json` | model2 > sorb_share_40t > 10 | 99.9% |
| m118 | `results.json` | model2 > sorb_share_40t > 30 | 99.3% |
| m119 | `results.json` | model2 > export_share_40t > 30 | 0.6% |
| m120 | `results.json` | model2 > export_share_100t > 30 | 0.5% |
| m121 | `results.json` | model2 > export_share_1t_y30 | 1.5% |
| m122 | `results.json` | model2 > nfz_share_40t > 10 | 0.4% |
| m123 | `results.json` | model2 > nfz_share_40t > 30 | 4.3% |
| m124 | `results.json` | model2 > nfz_share_100t > 30 | 22.5% |
| m125 | `results.json` | model2 > lhs_nfz_share_y30_p10_p50_p90 | 0.7% / 2.3% / 12.5% |
| m126 | `results.json` | model2 > nfz_hco3_part_of_flux_y30 > 40 | 0.40 |
| m127 | `results.json` | model2 > nfz_hco3_part_of_flux_y30 > 100 | 0.89 |
| m128 | `results.json` | model2 > lhs_nfz_hco3_part_y30_p10_p50_p90 | 0.09 / 0.38 / 0.85 |
| m129 | `results.json` | model2 > nfz_flux_vs_balance_max_abs_diff | 0.038 |
| m130 | `results.json` | model2 > acid_capacity_top_eq_ha_central | 144,000 |
| m131 | `results.json` | model2 > acid_capacity_sub_eq_ha_central | 146,200 |
| m132 | `results.json` | model2 > release_40t_y1_eq_ha | 10,800 |
| m133 | `results.json` | model2 > lhs_sorb_share_y30_p10_p50_p90 | 96.8% / 99.2% / 99.9% |
| m134 | `results.json` | model2 > lhs_export_share_y30_p10_p50_p90 | 0.0% / 0.7% / 3.0% |
| m135 | `results.json` | model2 > low_rain_export_share_40t_y30 | 0.2% |
| m136 | `results.json` | model2 > si_calcite_max | -2.91 |
| m137 | `results.json` | model2 > marine_anion_flux_eq_ha_yr_control | 6,020 |
| m138 | `results.json` | model2 > method_b_insitu_40t > 1 | 0.41 |
| m139 | `results.json` | model2 > method_b_insitu_40t > 30 | 0.94 |
| m140 | `results.json` | model2 > method_b_lab_40t > 1 | 0.81 |
| m141 | `results.json` | model2 > method_b_lab_40t > 30 | 1.00 |
| m142 | `results.json` | model4 > share_draws_ph_slurry_at_or_below_5p2 > control_y10 | 64% |
| m143 | `results.json` | model4 > share_draws_ph_slurry_at_or_below_5p2 > control_y30 | 91% |
| m144 | `results.json` | model4 > share_draws_ph_slurry_at_or_below_5p2 > treated_40t_y10 | 2% |
| m145 | `results.json` | model4 > share_draws_ph_slurry_at_or_below_5p2 > treated_40t_y30 | 0.4% |
| m146 | `results.json` | model4 > method_b_insitu_40t_p30_p50_p90 > 1 > 1 | 0.51 |
| m147 | `results.json` | model4 > method_b_insitu_40t_p30_p50_p90 > 10 > 1 | 0.85 |
| m148 | `results.json` | model4 > method_b_insitu_40t_p30_p50_p90 > 30 > 1 | 0.95 |
| m149 | `results.json` | model4 > nfz_hco3_part_of_flux_p30_p50_p90_y30 > 40t | 0.40 / 0.48 / 0.68 |
| m150 | `results.json` | model2 > lhs_share_runs_alk_past60_above_base_past20_y30 | 5.7% |
| m151 | `results.json` | model2 > lhs_max_alk_past60_minus_base_past20_y30 | 0.034 |
| m152 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac_nfz; year=10 \| P30, P50, P90 | 0.2% / 0.4% / 1.9% |
| m153 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 2.3% / 3.7% / 12.8% |
| m154 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac; year=30 \| P30, P50, P90 | 0.18% / 0.37% / 1.74% |
| m155 | `model4_summary.csv` | case=40t_N50_A_net; metric=net_nfz; year=30 \| P30, P50, P90 | -1.11 / -0.81 / -0.08 |
| m156 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P30, P50, P90 | -1.33 / -1.06 / -0.51 |
| m157 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=credit_frac_nfz; year=10 \| P30, P50, P90 | 0.1% / 0.3% / 1.8% |
| m158 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 1.8% / 3.3% / 12.6% |
| m159 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=credit_frac; year=30 \| P30, P50, P90 | 0.15% / 0.31% / 1.63% |
| m160 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=30 \| P30, P50, P90 | -1.12 / -0.83 / -0.09 |
| m161 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net; year=30 \| P30, P50, P90 | -1.33 / -1.06 / -0.52 |
| m162 | `model4_summary.csv` | case=40t_N50_B_lab_net; metric=credit_frac_nfz; year=10 \| P30, P50, P90 | 0.2% / 0.4% / 1.9% |
| m163 | `model4_summary.csv` | case=40t_N50_B_lab_net; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 2.2% / 3.7% / 12.8% |
| m164 | `model4_summary.csv` | case=40t_N50_B_lab_net; metric=credit_frac; year=30 \| P30, P50, P90 | 0.18% / 0.36% / 1.73% |
| m165 | `model4_summary.csv` | case=40t_N50_B_lab_net; metric=net_nfz; year=30 \| P30, P50, P90 | -1.11 / -0.81 / -0.08 |
| m166 | `model4_summary.csv` | case=40t_N50_B_lab_net; metric=net; year=30 \| P30, P50, P90 | -1.33 / -1.06 / -0.51 |
| m167 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=credit_frac_nfz; year=10 \| P30, P50, P90 | 0.1% / 0.2% / 1.0% |
| m168 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 0.9% / 1.7% / 7.6% |
| m169 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=credit_frac; year=30 \| P30, P50, P90 | 0.08% / 0.14% / 0.70% |
| m170 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=net_nfz; year=30 \| P30, P50, P90 | -1.22 / -0.93 / -0.33 |
| m171 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=net; year=30 \| P30, P50, P90 | -1.35 / -1.09 / -0.54 |
| m172 | `model4_summary.csv` | case=40t_N50_B_lab_gross; metric=credit_frac_nfz; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.9% |
| m173 | `model4_summary.csv` | case=40t_N50_B_lab_gross; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 0.0% / 1.6% / 12.0% |
| m174 | `model4_summary.csv` | case=40t_N50_B_lab_gross; metric=credit_frac; year=30 \| P30, P50, P90 | 0.00% / 0.00% / 0.89% |
| m175 | `model4_summary.csv` | case=40t_N50_B_lab_gross; metric=net_nfz; year=30 \| P30, P50, P90 | -1.19 / -0.89 / -0.15 |
| m176 | `model4_summary.csv` | case=40t_N50_B_lab_gross; metric=net; year=30 \| P30, P50, P90 | -1.35 / -1.09 / -0.54 |
| m177 | `model4_summary.csv` | case=40t_N50_B_insitu_gross; metric=credit_frac_nfz; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m178 | `model4_summary.csv` | case=40t_N50_B_insitu_gross; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 4.2% |
| m179 | `model4_summary.csv` | case=40t_N50_B_insitu_gross; metric=credit_frac; year=30 \| P30, P50, P90 | 0.00% / 0.00% / 0.00% |
| m180 | `model4_summary.csv` | case=40t_N50_B_insitu_gross; metric=net_nfz; year=30 \| P30, P50, P90 | -1.32 / -1.04 / -0.46 |
| m181 | `model4_summary.csv` | case=40t_N50_B_insitu_gross; metric=net; year=30 \| P30, P50, P90 | -1.37 / -1.11 / -0.56 |
| m182 | `model4_summary.csv` | case=40t_N50_A_absolute; metric=credit_frac_nfz; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m183 | `model4_summary.csv` | case=40t_N50_A_absolute; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m184 | `model4_summary.csv` | case=40t_N50_A_absolute; metric=credit_frac; year=30 \| P30, P50, P90 | 0.00% / 0.00% / 0.00% |
| m185 | `model4_summary.csv` | case=40t_N50_A_absolute; metric=net_nfz; year=30 \| P30, P50, P90 | -1.38 / -1.11 / -0.56 |
| m186 | `model4_summary.csv` | case=40t_N50_A_absolute; metric=net; year=30 \| P30, P50, P90 | -1.38 / -1.11 / -0.56 |
| m187 | `model4_summary.csv` | case=40t_N50_C; metric=credit_frac_nfz; year=10 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m188 | `model4_summary.csv` | case=40t_N50_C; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 0.0% / 0.0% / 0.0% |
| m189 | `model4_summary.csv` | case=40t_N50_C; metric=credit_frac; year=30 \| P30, P50, P90 | 0.00% / 0.00% / 0.00% |
| m190 | `model4_summary.csv` | case=40t_N50_C; metric=net_nfz; year=30 \| P30, P50, P90 | -1.38 / -1.11 / -0.56 |
| m191 | `model4_summary.csv` | case=40t_N50_C; metric=net; year=30 \| P30, P50, P90 | -1.38 / -1.11 / -0.56 |
| m192 | `results.json` | model3 > eta_river_used | 0.990 |
| m193 | `results.json` | model3 > drainage_alk_meq_l > 40 t/ha, year 30 (Model 2) | 0.013 |
| m194 | `results.json` | model3 > max_si_calcite_mix_model2_cases | -1.34 |
| m195 | `results.json` | model3 > eta_river_by_case > upper bound: all of year-1 release at 100 t/ha, 392 mm drainage | 0.31 |
| m196 | `results.json` | model3 > eta_ocean_p5_p30_p50_p95 > 0 | 0.835 |
| m197 | `results.json` | model3 > eta_ocean_p5_p30_p50_p95 > 3 | 0.842 |
| m198 | `results.json` | model3 > eta_ocean_warmest_month_p50 | 0.819 |
| m199 | `results.json` | model3 > eta_ocean_pco2_plus70_p50 | 0.852 |
| m200 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=credit_frac_nfz; year=1 \| P30, P50, P90 | 0.01% / 0.01% / 0.01% |
| m201 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=credit_frac_nfz; year=10 \| P30, P50, P90 | 0.1% / 0.3% / 1.8% |
| m202 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 1.8% / 3.3% / 12.6% |
| m203 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=credit_frac_nfz; year=30 \| P30, P50, P90 | 0.9% / 1.7% / 7.6% |
| m204 | `model4_summary.csv` | case=40t_N50_A_net; metric=credit_frac; year=30 \| P30, P50, P90 | 0.18% / 0.37% / 1.74% |
| m205 | `model4_summary.csv` | one minus exp_share, P50, year 30, 40 t/ha | table |
| m206 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=tau; year=1 \| P30, P50, P90 | 0.020 / 0.031 / 0.068 |
| m207 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=tau; year=5 \| P30, P50, P90 | 0.093 / 0.127 / 0.229 |
| m208 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=tau; year=10 \| P30, P50, P90 | 0.160 / 0.209 / 0.347 |
| m209 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=tau; year=20 \| P30, P50, P90 | 0.261 / 0.328 / 0.509 |
| m210 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=tau; year=30 \| P30, P50, P90 | 0.342 / 0.420 / 0.624 |
| m211 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=nfz_share; year=1 \| P30, P50, P90 | 0.0001 / 0.0002 / 0.0002 |
| m212 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=nfz_share; year=5 \| P30, P50, P90 | 0.0005 / 0.0008 / 0.0035 |
| m213 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=nfz_share; year=10 \| P30, P50, P90 | 0.0023 / 0.0040 / 0.0196 |
| m214 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=nfz_share; year=20 \| P30, P50, P90 | 0.0107 / 0.0182 / 0.0750 |
| m215 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=nfz_share; year=30 \| P30, P50, P90 | 0.0234 / 0.0383 / 0.1321 |
| m216 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=stored_nfz; year=1 \| P30, P50, P90 | 0.000 / 0.000 / 0.000 |
| m217 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=stored_nfz; year=5 \| P30, P50, P90 | 0.000 / 0.001 / 0.006 |
| m218 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=stored_nfz; year=10 \| P30, P50, P90 | 0.003 / 0.007 / 0.062 |
| m219 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=stored_nfz; year=20 \| P30, P50, P90 | 0.028 / 0.060 / 0.380 |
| m220 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=stored_nfz; year=30 \| P30, P50, P90 | 0.085 / 0.172 / 0.833 |
| m221 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=stored_nfz; year=1 \| P30, P50, P90 | 0.000 / 0.000 / 0.000 |
| m222 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=stored_nfz; year=5 \| P30, P50, P90 | 0.000 / 0.000 / 0.004 |
| m223 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=stored_nfz; year=10 \| P30, P50, P90 | 0.002 / 0.004 / 0.034 |
| m224 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=stored_nfz; year=20 \| P30, P50, P90 | 0.015 / 0.032 / 0.223 |
| m225 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=stored_nfz; year=30 \| P30, P50, P90 | 0.042 / 0.087 / 0.507 |
| m226 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=1 \| P30, P50, P90 | 0.000 / 0.000 / 0.000 |
| m227 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=5 \| P30, P50, P90 | 0.000 / 0.000 / 0.000 |
| m228 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=10 \| P30, P50, P90 | 0.000 / 0.000 / 0.002 |
| m229 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=20 \| P30, P50, P90 | 0.001 / 0.003 / 0.022 |
| m230 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=30 \| P30, P50, P90 | 0.009 / 0.018 / 0.111 |
| m231 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=emissions; year=1 \| P30, P50, P90 | 0.26 / 0.30 / 0.40 |
| m232 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=emissions; year=5 \| P30, P50, P90 | 0.36 / 0.41 / 0.54 |
| m233 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=emissions; year=10 \| P30, P50, P90 | 0.46 / 0.55 / 0.75 |
| m234 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=emissions; year=20 \| P30, P50, P90 | 0.65 / 0.83 / 1.19 |
| m235 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=emissions; year=30 \| P30, P50, P90 | 0.84 / 1.11 / 1.64 |
| m236 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=1 \| P30, P50, P90 | -0.34 / -0.30 / -0.20 |
| m237 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=5 \| P30, P50, P90 | -0.46 / -0.41 / -0.28 |
| m238 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=10 \| P30, P50, P90 | -0.62 / -0.53 / -0.32 |
| m239 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=20 \| P30, P50, P90 | -0.90 / -0.71 / -0.27 |
| m240 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=30 \| P30, P50, P90 | -1.12 / -0.83 / -0.09 |
| m241 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=net_nfz; year=1 \| P30, P50, P90 | -0.34 / -0.30 / -0.20 |
| m242 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=net_nfz; year=5 \| P30, P50, P90 | -0.46 / -0.41 / -0.28 |
| m243 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=net_nfz; year=10 \| P30, P50, P90 | -0.63 / -0.54 / -0.33 |
| m244 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=net_nfz; year=20 \| P30, P50, P90 | -0.94 / -0.75 / -0.36 |
| m245 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=net_nfz; year=30 \| P30, P50, P90 | -1.22 / -0.93 / -0.33 |
| m246 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=1 \| P30, P50, P90 | -0.34 / -0.30 / -0.20 |
| m247 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=5 \| P30, P50, P90 | -0.47 / -0.41 / -0.28 |
| m248 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=10 \| P30, P50, P90 | -0.64 / -0.55 / -0.35 |
| m249 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=20 \| P30, P50, P90 | -1.00 / -0.82 / -0.45 |
| m250 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P30, P50, P90 | -1.33 / -1.06 / -0.51 |
| m251 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=cert_nfz; year=1 \| P30, P50, P90 | -0.34 / -0.30 / -0.20 |
| m252 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=cert_nfz; year=5 \| P30, P50, P90 | -0.47 / -0.41 / -0.28 |
| m253 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=cert_nfz; year=10 \| P30, P50, P90 | -0.64 / -0.55 / -0.35 |
| m254 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=cert_nfz; year=20 \| P30, P50, P90 | -1.01 / -0.83 / -0.46 |
| m255 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=cert_nfz; year=30 \| P30, P50, P90 | -1.38 / -1.11 / -0.56 |
| m256 | `model4_summary.csv` | case=40t_N50_A_net; metric=e_haulage; year=30 \| P30, P50, P90 | 0.074 / 0.098 / 0.170 |
| m257 | `model4_summary.csv` | case=40t_N50_A_net; metric=e_spreading; year=30 \| P30, P50, P90 | 0.055 / 0.070 / 0.100 |
| m258 | `model4_summary.csv` | case=40t_N50_A_net; metric=e_feedstock; year=30 \| P30, P50, P90 | 0.060 / 0.100 / 0.179 |
| m259 | `model4_summary.csv` | case=40t_N50_A_net; metric=e_monitoring; year=30 \| P30, P50, P90 | 0.565 / 0.835 / 1.368 |
| m260 | `model4_summary.csv` | case=40t_N50_A_net; metric=emissions; year=30 \| P30, P50, P90 | 0.840 / 1.109 / 1.642 |
| m261 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=stored_nfz; year=30 \| P30, P50, P90 | 0.085 / 0.172 / 0.833 |
| m262 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=stored_nfz; year=30 \| P30, P50, P90 | 0.042 / 0.087 / 0.507 |
| m263 | `model4_summary.csv` | case=40t_N50_A_net; metric=stored; year=30 \| P30, P50, P90 | 0.009 / 0.018 / 0.111 |
| m264 | `results.json` | model4 > potential_t_co2_ha_40t_p50 | 15.0 |
| m265 | `results.json` | model4 > keep_p30_p50_p90 > 1 | 0.974 |
| m266 | `results.json` | model4 > stored_additive_40t_A_net_p30_p50_p90_y30 | 0.000 / 0.000 / 0.386 |
| m267 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=emissions; year=30 \| P30, P50, P90 | 0.84 / 1.11 / 1.64 |
| m268 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=1 \| P30 | -0.34 |
| m269 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=30 \| P30 | -1.12 |
| m270 | `model4_sobol_net_nfz_y30.csv` | top 5 by total index | table |
| m271 | `model4_sobol_stored_nfz_y30.csv` | top 4 by total index | table |
| m272 | `model4_sobol_net_nfz_100t_y30.csv` | top 4 by total index | table |
| m273 | `model4_sobol_y30.csv` | top 2 by total index | table |
| m274 | `model4_sobol_cert_y30.csv` | top 2 by total index | table |
| m275 | `model4_sobol_physical_y10.csv` | top 3 by total index | table |
| m276 | `results.json` | model4 > sobol_top5_net_nfz_y30 > 0 > 1 | 0.36 |
| m277 | `results.json` | model4 > sobol_top5_net_nfz_y30 > 1 > 1 | 0.35 |
| m278 | `results.json` | model4 > sobol_top5_net_nfz_y30 > 2 > 1 | 0.15 |
| m279 | `results.json` | model4 > sobol_top5_stored_nfz_y30 > 0 > 1 | 0.58 |
| m280 | `results.json` | model4 > sobol_top5_stored_nfz_y30 > 1 > 1 | 0.24 |
| m281 | `results.json` | model4 > sobol_top5_net_y30 > 0 > 1 | 0.88 |
| m282 | `results.json` | model4 > se_stored_nfz_40t_basaltic_p50_y30 | 15.9 |
| m283 | `results.json` | model4 > se_stored_nfz_40t_trachytic_p50_y30 | 7.5 |
| m284 | `results.json` | model4 > cert_nfz_share_of_draws_penalised_to_zero_y30 > 40t | 99.98% |
| m285 | `model4_summary.csv` | case=1t_N50_B_insitu_net; metric=tau; year=30 \| P30, P50, P90 | 0.57 / 0.71 / 1.00 |
| m286 | `model4_summary.csv` | case=1t_N50_B_insitu_net; metric=stored_nfz; year=30 \| P30, P50, P90 | 0.00 / 0.00 / 0.00 |
| m287 | `model4_summary.csv` | case=1t_N50_B_insitu_net; metric=emissions; year=30 \| P30, P50, P90 | 0.57 / 0.84 / 1.37 |
| m288 | `model4_summary.csv` | case=1t_N50_B_insitu_net; metric=net_nfz; year=30 \| P30, P50, P90 | -1.11 / -0.84 / -0.29 |
| m289 | `results.json` | model4 > net_nfz_share_of_draws_positive_y30 > 1t_B_insitu_net | 0% |
| m290 | `model4_summary.csv` | case=1t_N50_column_hco3; metric=net_nfz; year=30 \| P30, P50, P90 | -1.11 / -0.84 / -0.29 |
| m291 | `model4_summary.csv` | case=1t_N50_A_net; metric=net; year=30 \| P30, P50, P90 | -1.11 / -0.84 / -0.29 |
| m292 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=tau; year=30 \| P30, P50, P90 | 0.34 / 0.42 / 0.62 |
| m293 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=stored_nfz; year=30 \| P30, P50, P90 | 0.09 / 0.17 / 0.83 |
| m294 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=emissions; year=30 \| P30, P50, P90 | 0.84 / 1.11 / 1.64 |
| m295 | `model4_summary.csv` | case=40t_N50_B_insitu_net; metric=net_nfz; year=30 \| P30, P50, P90 | -1.12 / -0.83 / -0.09 |
| m296 | `results.json` | model4 > net_nfz_share_of_draws_positive_y30 > 40t_B_insitu_net | 8% |
| m297 | `model4_summary.csv` | case=40t_N50_column_hco3; metric=net_nfz; year=30 \| P30, P50, P90 | -1.22 / -0.93 / -0.33 |
| m298 | `model4_summary.csv` | case=40t_N50_A_net; metric=net; year=30 \| P30, P50, P90 | -1.33 / -1.06 / -0.51 |
| m299 | `model4_summary.csv` | case=100t_N50_B_insitu_net; metric=tau; year=30 \| P30, P50, P90 | 0.21 / 0.27 / 0.46 |
| m300 | `model4_summary.csv` | case=100t_N50_B_insitu_net; metric=stored_nfz; year=30 \| P30, P50, P90 | 0.36 / 0.81 / 5.42 |
| m301 | `model4_summary.csv` | case=100t_N50_B_insitu_net; metric=emissions; year=30 \| P30, P50, P90 | 1.25 / 1.52 / 2.09 |
| m302 | `model4_summary.csv` | case=100t_N50_B_insitu_net; metric=net_nfz; year=30 \| P30, P50, P90 | -1.09 / -0.59 / 3.88 |
| m303 | `results.json` | model4 > net_nfz_share_of_draws_positive_y30 > 100t_B_insitu_net | 36% |
| m304 | `model4_summary.csv` | case=100t_N50_column_hco3; metric=net_nfz; year=30 \| P30, P50, P90 | -1.25 / -0.82 / 3.46 |
| m305 | `model4_summary.csv` | case=100t_N50_A_net; metric=net; year=30 \| P30, P50, P90 | -1.66 / -1.36 / -0.67 |
| m306 | `results.json` | model4 > net_nfz_share_of_draws_positive_y30 > 100t_column_hco3 | 29% |
| m307 | `results.json` | model4 > direct_check > 100t > n | 40 |
| m308 | `results.json` | model4 > direct_check > 100t > y30 > A_net > net_p30_p50_p90_phreeqc | -1.49 / -1.14 / 2.80 |
| m309 | `results.json` | model4 > direct_check > 100t > y30 > A_net > net_p30_p50_p90_emulator | -1.50 / -1.15 / 1.36 |
| m310 | `results.json` | model4 > direct_check > 100t > y30 > A_net > net_positive_phreeqc | 13 |
| m311 | `results.json` | model4 > direct_check > 100t > y30 > A_net > net_positive_emulator | 12 |
| m312 | `results.json` | model4 > direct_check > 100t > y30 > column_hco3 > net_positive_phreeqc | 13 |
| m313 | `results.json` | model4 > direct_check > 100t > y30 > column_hco3 > net_positive_emulator | 7 |
| m314 | `results.json` | model4 > direct_check > 40t > n | 20 |
| m315 | `results.json` | model4 > direct_check > 40t > y30 > A_net > net_p30_p50_p90_phreeqc | -1.02 / -0.84 / -0.16 |
| m316 | `results.json` | model4 > direct_check > 40t > y30 > A_net > net_p30_p50_p90_emulator | -1.00 / -0.81 / -0.25 |
| m317 | `results.json` | model4 > direct_check > 40t > y30 > A_net > net_positive_phreeqc | 2 |
| m318 | `results.json` | model4 > direct_check > 40t > y30 > A_net > net_positive_emulator | 1 |
| m319 | `results.json` | model4 > direct_check > 100t > y30 > p60_A_net > net_p30_p50_p90_phreeqc | -1.76 / -1.61 / -0.39 |
| m320 | `results.json` | model4 > direct_check > 100t > y30 > p60_A_net > net_p30_p50_p90_emulator | -1.74 / -1.62 / -0.79 |
| m321 | `results.json` | model4 > direct_check > 100t > y30 > p60_A_net > net_positive_phreeqc | 3 |
| m322 | `results.json` | model4 > direct_check > 100t > y30 > p60_A_net > net_positive_emulator | 0 |
| m323 | `results.json` | model4 > direct_check > 40t > y30 > p60_A_net > net_p30_p50_p90_phreeqc | -1.29 / -1.06 / -0.42 |
| m324 | `results.json` | model4 > direct_check > 40t > y30 > p60_A_net > net_p30_p50_p90_emulator | -1.29 / -1.05 / -0.43 |
| m325 | `results.json` | model4 > direct_check > 40t > y30 > p60_A_net > net_positive_phreeqc | 0 |
| m326 | `results.json` | model4 > direct_check > 40t > y30 > p60_A_net > net_positive_emulator | 0 |
| m327 | `results.json` | model2 > design_rate_runs_total | 360 |
| m328 | `results.json` | model4 > net_nfz_first_positive_year > 100t_B_insitu_net > P90 | 14 |
| m329 | `results.json` | model4 > voi_above_floor_count > cert_nfz_y30 | 1 |
| m330 | `results.json` | model4 > voi_above_floor_count > net_nfz_y30 | 5 |
| m331 | `results.json` | model4 > voi_above_floor_count > physical_y30 | 6 |
| m332 | `results.json` | model4 > voi_above_floor_count > tau_y10 | 3 |
| m333 | `model4_first_measurements.csv` | all rows | table |
| m334 | `model4_voi.csv` | six targets, all measurements | table |
| m335 | `model4_first_measurements_first_report_targets.csv` | first five rows | table |
| m336 | `model4_voi.csv` | target net_nfz_y30_100t, two largest gains | table |
| m337 | `results.json` | update > real_observations | 0 |
| m338 | `results.json` | update > selftest_inputs_updated | 10 |
| m339 | `results.json` | update > selftest_median_width_ratio | 0.19 |
| m340 | `results.json` | update > selftest_truth_in_post90_share | 100% |
| m341 | `results.json` | update > selftest_ess_stage2 | 2,237 |
| m342 | `results.json` | update > selftest_n | 10,000 |
| m343 | `results.json` | update > selftest_net_nfz_y30_prior_p30_p50_p90 | -1.11 / -0.81 / -0.09 |
| m344 | `results.json` | update > selftest_net_nfz_y30_post_p30_p50_p90 | -1.33 / -1.05 / -0.52 |
| m345 | `results.json` | update > selftest_net_nfz_y30_truth | -1.06 |
| m346 | `results.json` | update > selftest_net_y30_prior_p30_p50_p90 | -1.32 / -1.05 / -0.51 |
| m347 | `results.json` | update > selftest_net_y30_post_p30_p50_p90 | -1.37 / -1.09 / -0.55 |
| m348 | `results.json` | update > selftest_net_y30_truth | -1.09 |
| m349 | `lab_batch_design.csv` | design=3 pH x 3 replicates \| se_order_lab | 0.020 |
| m350 | `results.json` | lab > batch_order_sd_prior_after > 0 | 0.115 |
| m351 | `results.json` | lab > batch_order_sd_prior_after > 1 | 0.049 |
| m352 | `results.json` | lab > column_retained_share_40_100_p50 > 0 | 100.0% |
| m353 | `results.json` | lab > column_leached_share_40_100_p50 > 0 | 0.0% |
| m354 | `results.json` | lab > mesocosm_release_frac_40_100_p50 > 0 | 3.2% |
| m355 | `results.json` | lab > mesocosm_release_frac_40_100_p50 > 1 | 2.9% |
| m356 | `results.json` | lab > mesocosm_d_bs_0_10cm_40_100_p50 | 0.075 and 0.172 |
| m357 | `results.json` | lab > mesocosm_d_ph_0_10cm_40_100_p50 | 0.13 and 0.30 |
| m358 | `results.json` | lab > mesocosm_n_for_power80_bs_40t | 3 |
| m359 | `lab_mesocosm_power.csv` | replicates 3, 4, 6, 8 | table |
| m360 | `results.json` | lab > batch_selftest_n_sets | 25 |
| m361 | `results.json` | lab > batch_selftest_max_abs_bias_order | 0.004 |
| m362 | `results.json` | lab > batch_selftest_max_abs_bias_log10k | 0.004 |
| m363 | `results.json` | lab > batch_selftest_coverage_order_plain_min_max | 80% to 88% |
| m364 | `results.json` | lab > batch_selftest_coverage_log10k_plain_min_max | 88% to 96% |
| m365 | `results.json` | lab > batch_selftest_dof | 6 |
| m366 | `results.json` | lab > batch_selftest_widening | 1.25 |
| m367 | `results.json` | lab > batch_selftest_coverage_order_widened_min_max | 84% to 100% |
| m368 | `results.json` | lab > batch_selftest_coverage_log10k_widened_min_max > 0 | 96% |
| m369 | `results.json` | lab > batch_selftest_sd_fitted_order_min_max | 0.019 to 0.021 |
| m370 | `results.json` | lab > batch_selftest_mean_se_order_min_max | 0.018 to 0.021 |
| m371 | `rockchar_ledger_mc.csv` | rates 40 and 100 t/ha | table |
| m372 | `rockchar_ledger_mc.csv` | scenario=rock; product_t_ha=100 \| p_breakthrough_by_30 | 76% |
| m373 | `results.json` | rockchar > phreeqc_y30_export_share > rock_100 | 0.5% |
| m374 | `results.json` | ledger_check > runs_60_100t | 34 |
| m375 | `results.json` | ledger_check > release_frac_y30_60_100t_phreeqc_vs_ledger_p50 > 1 | 65% |
| m376 | `results.json` | ledger_check > release_frac_y30_60_100t_phreeqc_vs_ledger_p50 > 0 | 32% |
| m377 | `results.json` | ledger_check > p_breakthrough_y30_60_100t_f85_phreeqc_vs_ledger_release > 0 | 12% |
| m378 | `results.json` | ledger_check > p_breakthrough_y30_60_100t_f85_phreeqc_vs_ledger_release > 1 | 53% |
| m379 | `results.json` | ledger_check > export_share_y30_60_100t_ledger_f85_phreeqc_release_p50_p90 | 0.0% / 0.6% |
| m380 | `results.json` | ledger_check > export_share_y30_60_100t_phreeqc_p50_p90 | 0.2% / 2.6% |
| m381 | `results.json` | ledger_check > export_share_y30_60_100t_ledger_f85_ledger_release_p50_p90 | 3.6% / 44.7% |
| m382 | `rockchar_ledger_vs_phreeqc.csv` | rates=1-10 t/ha \| release_frac_y30_phreeqc_p50 | 75% |
| m383 | `rockchar_ledger_vs_phreeqc.csv` | rates=1-10 t/ha \| release_frac_y30_ledger_p50 | 63% |
| m384 | `rockchar_ledger_vs_phreeqc.csv` | rates=1-10 t/ha \| export_share_y30_phreeqc_p50 | 1.3% |
| m385 | `rockchar_ledger_vs_phreeqc.csv` | all rows | table |
| m386 | `results.json` | rockchar > phreeqc_y30_release_frac > rock_40 | 0.38 |
| m387 | `results.json` | rockchar > phreeqc_y30_release_frac > rock_lime_40 | 0.31 |
| m388 | `results.json` | rockchar > phreeqc_y30_release_frac > rock_biochar_40 | 0.36 |
| m389 | `results.json` | rockchar > phreeqc_y30_release_frac > rockchar_40 | 0.41 |
| m390 | `rockchar_phreeqc.csv` | year 30, all scenarios | table |
| m391 | `results.json` | rockchar > biochar_co2_t_ha_10t_100yr > 10 | 13.8 |
| m392 | `results.json` | rockchar > biochar_co2_t_ha_10t_100yr > 90 | 31.8 |
| m393 | `results.json` | rockchar > biochar_co2_t_ha_10t_1000yr > 10 | 2.6 |
| m394 | `results.json` | rockchar > biochar_co2_t_ha_10t_1000yr > 90 | 10.4 |
| m395 | `results.json` | rockchar > somba_bias_rock_biochar > 40 | 3.2% |
| m396 | `results.json` | rockchar > somba_bias_rock_biochar > 1 | 126% |
| m397 | `results.json` | trial_statistics > biochar_interaction_power_y10 > d_ph | 0.35 |
| m398 | `results.json` | trial_statistics > biochar_interaction_power_y10 > d_bs | 0.01 |
| m399 | `results.json` | explorer > scenarios | 54 |
| m400 | `results.json` | explorer > grid_points | 1,215 |
| m401 | `results.json` | explorer > grid_out_of_range_share | 4.3% |
| m402 | `results.json` | model4 > sobol_top5_stored_nfz_y30 > 0 > 1 | 0.58 |
| m403 | `results.json` | model4 > sobol_top5_stored_nfz_y30 > 1 > 1 | 0.24 |
| m404 | `results.json` | model4 > sobol_top5_stored_nfz_y30 > 2 > 1 | 0.23 |
| m405 | `rockchar_ledger_sobol.csv` | largest total index | table |
| m406 | `results.json` | model4 > sobol_top5_net_nfz_y30 > 1 > 1 | 0.35 |
| m407 | `results.json` | model4 > sobol_top5_net_y30 > 0 > 1 | 0.88 |
| m408 | `results.json` | model4 > sobol_top3_cert_y30 > 0 > 1 | 0.94 |
| m409 | `results.json` | model2 > emulator_at_design_rate_y30 > 40 > nfz_share > error_factor | 1.52 |
| m410 | `results.json` | model2 > emulator_at_design_rate_y30 > 100 > nfz_share > error_factor | 1.71 |
| m411 | `results.json` | model2 > emulator_export_share_y30_median_true_pred | 0.0069 against 0.0072 |
| m412 | `results.json` | model2 > emulator_export_share_y30_mean_true_pred | 0.0310 against 0.0183 |
| m413 | `results.json` | model2 > emulator_export_share_y30_corr | 0.70 |
| m414 | `results.json` | model2 > max_abs_mass_balance_rel | 0.023 |
| m415 | `results.json` | model2 > max_abs_mass_balance_rel_y10_on | 0.0025 |
| m416 | `results.json` | model2 > training_runs | 660 |
| m417 | `results.json` | model2 > max_abs_mass_balance_rel_training_runs | 0.077 |
| m418 | `results.json` | model2 > mass_balance_rel_training_runs_worst_year | 1 |
| m419 | `results.json` | model2 > max_abs_mass_balance_rel_training_runs_y10_on | 0.0079 |
| m420 | `results.json` | model2 > median_abs_mass_balance_rel_training_runs | 0.0005 |
| m421 | `results.json` | rockchar > max_mass_balance_rel | 0.0029 |
| m422 | `results.json` | model4 > emulator_check_y30_abs_err_release_frac_max | 0.054 |
| m423 | `results.json` | model4 > emulator_check_y30_export_share_phreeqc_vs_emulator_mean | 0.0238 / 0.0098 |
| m424 | `results.json` | model4 > direct_check > 40t > y30 > nfz_share_p30_p50_p90_phreeqc | 0.020 / 0.032 / 0.193 |
| m425 | `results.json` | model4 > direct_check > 40t > y30 > nfz_share_p30_p50_p90_emulator | 0.024 / 0.033 / 0.118 |
| m426 | `results.json` | model4 > direct_check > 100t > y30 > nfz_share_p30_p50_p90_phreeqc | 0.040 / 0.086 / 0.491 |
| m427 | `results.json` | model4 > direct_check > 100t > y30 > nfz_share_p30_p50_p90_emulator | 0.046 / 0.075 / 0.368 |
| m428 | `results.json` | model4 > direct_check > 100t > y30 > p60_A_net > stored_mean_phreeqc_emulator | 0.316 / 0.110 |
| m429 | `results.json` | model2 > nfz_flux_vs_balance_max_abs_diff | 0.038 |
| m430 | `results.json` | model2 > lhs_share_runs_alk_past60_above_base_past20_y30 | 5.7% |
| m431 | `results.json` | model2 > lhs_max_alk_past60_minus_base_past20_y30 | 0.034 |
| m432 | `results.json` | model2 > lhs_share_runs_hco3_past60_above_hco3_past20_y30 | 0.0% |
| m433 | `results.json` | model2 > emulator_central_direct_vs_emulator > 100 > nfz_share > 30 | 0.225 / 0.172 |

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
