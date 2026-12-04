# Summary for hand-over (planning model, not a carbon claim)

No rock has been spread and no field data exist. Nothing below is measured or creditable removal. Percentiles are planning percentiles of what is not yet known about the site and the rock (D12).

## Five headline findings

1. **The rock dissolves, but the Andosol keeps the charge.** At 40 t/ha the model has 15% / 21% / 36% of the rock dissolved by year 10 and 34% / 43% / 63% by year 30 (planning P30 / P50 / P90). In the central PHREEQC column 99.3% of the base-cation charge released by year 30 is still on exchange sites in the top 60 cm and 0.6% has left as alkalinity. Across the 300-run hypercube the share that has left by year 30 is 0.0% / 0.7% / 3.0% (P10 / P50 / P90). The protocol counts cations held on exchange sites as a temporary loss (Isometric EW protocol v1.3, Equation 4), and the model also deducts cations taken off in grazed biomass (A38), so the creditable fraction of what dissolves is 0.0% / 0.0% / 0.3% at year 30.
2. **Net removal per hectare is negative at planning P30 in every year from 1 to 30.** At 40 t/ha it is -0.34 t CO2e/ha at year 1 and -1.36 at year 30 (planning P90: -0.20 and -0.55). With almost nothing stored in the protocol's sense, the net is the project's own emissions with a minus sign. One assumed input, monitoring emissions of 0.005 to 0.05 t CO2e/ha/yr (A26), explains 0.95 of the variance at year 30, so the size of the negative number is an assumption and not a finding. The physical removal behind it, alkalinity that has left 60 cm and survives river and ocean, is 0.011 / 0.019 / 0.056 t CO2e/ha by year 30.
3. **The protocol's soil test is unlikely to see the weathering on these soils, for two separate reasons.** First, tracer contrast: on basaltic tephra soils the rock and the soil hold about the same titanium (median contrast 1.2), and with 30 samples per treatment no dissolution fraction can be detected at 40 t/ha, while at 100 t/ha the smallest detectable fraction is 0.50 (to the nearest 0.05). On trachytic soils (contrast 4.0) it is 0.45 at 40 t/ha. Second, even with a perfect tracer the released cations stay in the sampled layer: by year 10 only 1.2% of the rock shows as cation loss from 0-10 cm. The protocol's one-tailed test for a fall in base cations then has power 0.06 at year 3 and 0.07 at year 10, no better than its false-positive rate of 0.05. Exchangeable base saturation and pH do respond: their contrasts against control reach power 1.00 and 0.94 by year 3 in the planned layout.
4. **Losses after the soil are small and well constrained.** The river step keeps 0.99 of the alkalinity and the ocean step 0.839 (planning P50), giving a total efficiency of 0.827 to 0.834 (P5 to P95). The module's worked example has a median of 0.836 (Isometric River and Ocean Losses Module v1.0). The uncertainty that matters is in the soil, not downstream.
5. **The first euros belong to soil heterogeneity, baseline soil chemistry and a monitoring log; in the lab, mesocosms teach the field rate and batch reactors do not.** The first five measurements by value of information are: (1) soil heterogeneity pilot (30 cores, tracers); (2) monitoring logistics log (first year: trips, distances, sample shipping); (3) topsoil CEC, base saturation and pH (24 composite samples); (4) bulk density and field water content (20 rings); (5) subsoil 20-60 cm CEC and bases (8 profiles x 2 depths). A batch reactor series narrows the pH order of dissolution (prior SD 0.115, after 0.049) but hardly narrows the field rate (SD of log10 rate 0.289, after 0.258), because a wide lab-to-field factor sits between them (A36). Four mesocosms at 100 t/ha narrow it to 0.136.

## First measurements ranked by value of information

Source: data/derived/model4_first_measurements.csv; rule in models/first_measurements.py (D18). The gain is the rise in the planning P30 of the named quantity if the measurement were made. Quantities are taken in priority order and, within one quantity, measurements are ordered by gain per euro, which is why a cheaper measurement can stand above one with a larger gain. The ranking is not a financial return: at 40 t/ha the net balance stays negative from planning P30 to P90, so no measurement changes what a trial would be issued. It ranks what each euro teaches.

1. Soil heterogeneity pilot (30 cores, tracers): gain 1.2 t CO2e/ha on "Net after measurement penalty, year 30" (noise floor 0.0026 t CO2e/ha; 78.3% of the resolvable gain), indicative cost 1,800 EUR
2. Monitoring logistics log (first year: trips, distances, sample shipping): gain 0.22 t CO2e/ha on "Net removal, year 30" (noise floor 0.0016 t CO2e/ha; 81.5% of the resolvable gain), indicative cost 200 EUR
3. Topsoil CEC, base saturation and pH (24 composite samples): gain 0.0022 t CO2e/ha on "Physical removal (alkalinity leaving 60 cm), year 30" (noise floor 0.00006 t CO2e/ha; 14.3% of the resolvable gain), indicative cost 1,260 EUR
4. Bulk density and field water content (20 rings): gain 0.00029 t CO2e/ha on "Physical removal (alkalinity leaving 60 cm), year 30" (noise floor 0.00009 t CO2e/ha; 1.9% of the resolvable gain), indicative cost 300 EUR
5. Subsoil 20-60 cm CEC and bases (8 profiles x 2 depths): gain 0.00066 t CO2e/ha on "Physical removal (alkalinity leaving 60 cm), year 30" (noise floor 0.00009 t CO2e/ha; 4.3% of the resolvable gain), indicative cost 720 EUR

## Main files

- report/Andosol_Isometric_Assessment.md and report/Andosol_Isometric_Assessment.pdf
- report/protocol_requirements.md
- report/lab_test_plan.md
- report/interactive/explorer.html
- models/ (run_all.py runs them in order)
- data/derived/ (tables and results.json)
- data/field/ (templates for field and lab data)
- ASSUMPTIONS.md, DECISIONS.md, README.md
- tests/ and tools/
