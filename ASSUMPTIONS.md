# Assumptions and decisions

Each entry says what was assumed, why, and whether it is conservative. "Conservative" means it lowers expected creditable removal or raises the effort needed to detect it. Entries are grouped by phase. Numbered IDs (A1, A2, ...) are referenced from code comments and the report.

## General

- **A1. Planning model only.** No rock has been spread and no field data exist. Every result is a model estimate for planning.
- **A2. Quarry data under NDA.** The feedstock is called "São Miguel quarry basalt (anonymised)". Its raw oxide and sieve values stay in `data/raw/` (excluded from git) and are read by the code at run time. Only derived quantities (CO2 potential, tracer contrast ratios) are written to tracked files or the report.
- **A3. Published comparison basalt.** Where a published São Miguel alkali basalt is needed, sample 513DS-1 of Beier et al. (2008) is used. It is a dredged, primitive basalt (MgO about 12 wt%, Cr about 1,000 ppm, Ni about 320 ppm) and is therefore an upper bracket for CaO+MgO and for Cr and Ni, not a stand-in for quarry fines.
- **A4. Ranges, not single values.** Central values are used only to draw figures; results are reported as ranges from scenario sweeps or Monte Carlo percentiles.

## Phase 1: protocol

- **A5. Documents not fetched.** The Isometric Standard (parent document) and the Energy Use Accounting Module v1.3 were not fetched. Uncertainty rules come from the EW protocol v1.3 text. The DIC Storage in Oceans Module v1.0 was read on the registry on 3 Dec 2026 but not archived; only its durability statement (10,000 to 100,000 years) and the 0% buffer pool are used.
- **A6. Glass content.** The Feedstock Module v1.2 does not mention amorphous or glass content. We treat this as an open question for Isometric, not as a requirement.
- **A7. Downstream eligibility.** Whether groundwater and spring discharge on São Miguel meets the "riverine transport" condition (EW protocol Sec 4.0) is unknown. Model 3 treats it as a yes/no gate shown next to the results, not as a fractional loss.

## Phase 2: parameters

- **A8. Citation correction.** The brief listed "Fontes, Gonçalves & Pereira 2004 Geoderma 121". The paper found is Fontes, J.C., Gonçalves, M.C., Pereira, L.S. (2004) *Catena* 56, 145-154, doi:10.1016/j.catena.2003.10.008 (Terceira Andosols, hydraulic properties). The Catena reference is used.
- **A9. Madruga et al. (2015) Table 1.** The column printed after Na+ is the sum of exchangeable bases (2.7 + 0.8 + 0.9 + 0.7 = 5.1 for the first row), not phosphorus. Organic carbon units in that table look inconsistent between pedons (24 g/kg versus 5.8 g/kg in an Andosol Ap horizon), so organic carbon from that table is not used.
- **A10. CEC and ECEC.** No full-text table of CEC at pH 7 or effective CEC for São Miguel Andosols was obtained. CEC at pH 7 is therefore derived in code as sum of bases (Madruga et al. 2015, NH4OAc pH 7) divided by base saturation (26 to 77%, preliminary indicative data from another São Miguel farm, 11 samples, 2024; used once, not as a baseline). This gives a wide range and is flagged.
- **A11. Variable charge.** No cited value of the change in CEC per pH unit (dCEC/dpH) was obtained for São Miguel soils. Model 2 treats it as a flagged sensitivity range (see A20). Qualitative behaviour (low pH0 and large negative charge in organic-rich surface horizons; high pH0 and positive charge in allophane-rich subsoils) follows Auxtero, Madeira & Sousa (2004).
- **A12. Rainfall.** Mean annual rainfall at 290 to 580 m on São Miguel stations is 1,524 to 2,277 mm (Silva et al. 2025, Table 1: Salga 290 m, Lameiro 308 m, Algarvia 340 m, Lomba da Erva 379 m, Salto do Fojo 480 m, Lombo 580 m). The trial spans 290 to 660 m; we use 1,500 to 2,400 mm.
- **A13. Evapotranspiration and drainage.** Actual evapotranspiration of grazed pasture is assumed to be 500 to 700 mm/yr (our assumption; no site value found). Surface runoff is assumed to be 5 to 20% of rainfall on Andosols with high infiltration. Drainage below 30 cm is computed in code from these, and checked against the published range of recharge on the Azores, 8.5 to 62.1% of rainfall (Cruz et al. 2015, Environmental Earth Sciences 73:2763-2777; Cruz et al. 2009, EGU abstract EGU2009-11726). The archipelago mean actual evapotranspiration of 581 mm/yr (Cruz et al. 2009) is now the central value; 500 to 700 mm is the range.
- **A14. Temperature.** Soil temperature at 290 to 660 m is taken as 12 to 15 °C, from island mean air temperature 15.6 °C and highest points 10 °C (CLIMAAT/CIELO) and the lapse rate of about 0.9 °C per 100 m below about 600 m (Madruga et al. 2015).
- **A15. Soil parent materials.** Two scenarios: (i) basaltic tephra soils, using São Miguel basalt chemistry (Beier et al. 2008, 513DS-1) as the parent; (ii) trachytic pumice soils, using São Miguel evolved lavas (Beier et al. 2008, 515DS-1, trachyandesite) and Sete Cidades Pepom trachyte pumice (Ellis et al. 2022, Zr range) as the parent. Pepom is from Sete Cidades in the west, not the NE; both are proxies.
- **A16. Rock to soil tracer translation.** Soil tracer concentration = parent rock concentration x residual enrichment (1.0 to 1.6, from mass loss during weathering) x (1 - organic matter fraction, 0.08 to 0.25). Both factors are our assumptions and are swept.

## Phase 2 additions (second brief)

- **A17. Missing feedstock oxides.** The quarry analysis has no P2O5 or SO3. P2O5 is taken as 0.48 to 0.76 wt% (range of São Miguel alkali basalts, Beier et al. 2008) and SO3 as 0 to 0.1 wt%. Both are deducted in the Steinour potential (Isometric Feedstock Module R-GREH-0), so the assumption lowers the potential slightly (conservative). Total S must be measured (it also matters for Method C).
- **A18. Feedstock carbon deduction.** Feedstock carbon in the potential = measured inorganic CO2 plus the supplier's declared total organic carbon counted as CO2. Counting organic C is stricter than the module requires (conservative); both values are read at run time from data/raw.
- **A19. "Run until 85%".** The instruction "only stop when its 85% in the total model" is read two ways and both are honoured: keep building until at least 85% of the brief's deliverables exist and run end to end, and check the account's usage limit at phase boundaries, wrapping up with everything saved and committed if usage passes about 85%.
- **A20. "Strixie models".** Read as the user's existing statistical tests (t-tests) and, possibly, the SCEPTER reactive transport model (Kanzaki et al.). We add ANOVA, MANOVA, mixed models and variance components for the trial design (D8), and compare the PHREEQC column with published SCEPTER-based results.
- **A21. Rainfall at the trial.** From the altitude regressions in Silva et al. (2025) applied at 290 and 660 m: full record (1,120 mm + 180 mm per 100 m) for the central value, latest decade (947 + 144 per 100 m) for the low end and oldest sub-dataset (1,270 + 196 per 100 m) for the high end. Code result (models/phase2_parameters.py): 1,365 to 2,564 mm/yr, central 1,975. Drainage (rainfall minus evapotranspiration minus runoff): 392 to 1,935 mm/yr, central 1,157. The brief's 196 mm per 100 m is Silva's oldest sub-dataset; the full record gives 180 (DECISIONS D6).

- **A22. Feedstock trace elements and analytical uncertainty.** The quarry analysis has no Zr, Nb or Th. Priors (triangular, ppm): Zr 250-300-400, Nb 45-60-85, Th 3.5-5.0-8.0, from São Miguel basalts (Beier et al. 2008, 513DS-1 at the low end; the quarry rock is more evolved, so values are likely higher). Relative uncertainty of the feedstock major-element analysis plus stockpile representativeness is taken as 5% (1 sigma). Both are guesses until the Feedstock Module trace-element analysis is done.

- **A23. Soil water content.** Volumetric water content near field capacity 0.45-0.65 m3/m3 for Andosol topsoils (our assumption; Andosols hold much water, Fontes et al. 2004 give hydraulic properties for Terceira but we did not take a number from them). It sets pore-water volume and so the travel time of cations through the 0-60 cm column.
- **A24. Acidity from nitrogen fertiliser.** 1-2 mol H+ per mol N applied (2 if all ammonium is nitrified and the nitrate leaches; less where plants take up nitrate). Our assumption from standard soil chemistry, used for Method C and the N scenarios.
- **A25. Coastal ocean inputs.** Azores surface water 15-24 degC and salinity 35.9-36.5, atmospheric pCO2 420-440 uatm for 2026-2030. Our assumptions pending the OceanSODA-ETHZ grid cell that the River and Ocean Losses Module names; ocean total alkalinity comes from the Lee et al. (2006) salinity-temperature relation as written in models/model3_downstream.py, flagged there as not re-checked against the paper.
- **A26. Emission factors.** Road haulage 0.06-0.15 kg CO2e per t km including the empty return, loading and spreading 0.3-1.0 L diesel per t, diesel 2.68 kg CO2 per L, quarry fines 0-5 kg CO2e per t by allocation, monitoring 0.005-0.05 t CO2e per ha per yr. All are placeholders to be replaced by factors from the database chosen under the GHG Accounting Module v1.1, which requires documented sources.
- **A27. Biochar soil effects.** Extra exchange capacity 0-0.05 cmolc/kg soil per t/ha of biochar and liming value 0-0.10 t CaCO3-eq per t biochar. Our assumptions; both are swept.
- **A28. Costs.** Laboratory and installation costs in config.yaml (costs_eur) are indicative ranges we set for planning, not quotes. Value of information per euro uses the mid-points and is only as good as these.

## Phase 3 onwards

Added as models are built.
