"""Reference list used by every model, table and figure (key -> full citation with DOI).

Status tags in square brackets say how each source was used:
  [read]      full text read by this study (copy kept in data/raw/literature, gitignored)
  [abstract]  only the abstract or a registry page was read
  [cited-via] not retrieved; value taken as quoted by another source named in the entry
"""

REF = {
    # --- Azores soils, geology and climate -------------------------------------------
    "madruga2015": "Madruga, J., Azevedo, E.B., Sampaio, J.F., Fernandes, F., Reis, F., Pinheiro, J. (2015). Analysis and definition of potential new areas for viticulture in the Azores (Portugal). SOIL 1, 515-526. doi:10.5194/soil-1-515-2015 [read]",
    "pintoricardo1977": "Ricardo, R.P., Madeira, M., Medina, J.M.B., Marques, M.M., Furtado, A.F.S. (1977). Esboço pedológico da ilha de S. Miguel (Açores). Anais do Instituto Superior de Agronomia 37, 275-385. [cited-via Madruga et al. 2015]",
    "madeira2003": "Madeira, M., Auxtero, E., Sousa, E. (2003). Cation and anion exchange properties of Andisols from the Azores, Portugal, as determined by the compulsive exchange and the ammonium acetate methods. Geoderma 117, 225-241. doi:10.1016/S0016-7061(03)00125-3 [abstract]",
    "auxtero2004": "Auxtero, E., Madeira, M., Sousa, E. (2004). Variable charge characteristics of selected Andisols from the Azores, Portugal. Catena 56, 111-125. doi:10.1016/j.catena.2003.10.006 [abstract]",
    "fontes2004": "Fontes, J.C., Gonçalves, M.C., Pereira, L.S. (2004). Andosols of Terceira, Azores: measurement and significance of soil hydraulic properties. Catena 56, 145-154. doi:10.1016/j.catena.2003.10.008 [abstract]",
    "auxtero2009": "Auxtero, E., Madeira, M. (2009). Phosphorus desorbability in soils with andic properties from the Azores, Portugal. Revista de Ciências Agrárias 32(1), 423-433. doi:10.19084/rca.15716 [read]",
    "bajouco2020": "Bajouco, R., Pinheiro, J., Pereira, B., Ferreira, R., Coutinho, J. (2020). Risk of phosphorus losses from Andosols under fertilized pasture. Environmental Science and Pollution Research 27, 19592-19602. doi:10.1007/s11356-020-08492-y [abstract]",
    "brief_cost622": "Value as stated in the project brief, attributed there to COST Action 622 proceedings citing Madeira et al. (2003). Not re-verified against the original table. [cited-via project brief]",
    "silva2025": "Silva, R.F., Marques, R., Zêzere, J.L., Fragoso, M. (2025). Rainfall patterns and trends on São Miguel Island (Azores, Portugal): a hierarchical clustering and trend analysis approach. Climate 13(11), 238. doi:10.3390/cli13110238 [read]",
    "cruz2009": "Cruz, J.V., Coutinho, R., Antunes, P., Freire, P. (2009). Hydrogeology of the Azores volcanic archipelago (Portugal). Geophysical Research Abstracts 11, EGU2009-11726, EGU General Assembly 2009. [read]",
    "cruz2015": "Cruz, J.V., Fontiela, J., Prada, S., Andrade, C. (2015). The chemical status of groundwater and pollution risk in the Azores archipelago (Portugal). Environmental Earth Sciences 73, 2763-2777. doi:10.1007/s12665-014-3407-2 [abstract]",
    "beier2008": "Beier, C., Haase, K.M., Abouchami, W., Krienitz, M.-S., Hauff, F. (2008). Magma genesis by rifting of oceanic lithosphere above anomalous mantle: Terceira Rift, Azores. Geochemistry, Geophysics, Geosystems 9, Q12013. doi:10.1029/2008GC002112 [read]",
    "ellis2022": "Ellis, B.S., Pimentel, A., Wolff, J.A., Etter, M., Cortes-Calderon, E.A., et al. (2022). Geochemistry of the Pepom tephra deposits: the most recent intracaldera volcanism of Sete Cidades volcano, São Miguel, Azores. Journal of Volcanology and Geothermal Research 432, 107673. doi:10.1016/j.jvolgeores.2022.107673 [read]",
    "freitas2009": "Freitas, M.C., Pacheco, A.M.G. (2009). Soils of Azores islands: elemental characterization with an emphasis on rare-earth elements. Journal of Radioanalytical and Nuclear Chemistry 283, 117-122. doi:10.1007/s10967-009-0130-7 [abstract]",
    "climaat": "CLIMAAT/CIELO island climate characterisation (University of the Azores), values as compiled in the project's site data file. [cited-via project files, not re-checked]",
    "farm2024": "Routine fertiliser tests from another São Miguel farm, 11 samples, 2024 (unpublished; indicative only, not a baseline).",
    # --- Enhanced weathering methods -------------------------------------------------
    "renforth2019": "Renforth, P. (2019). The negative emission potential of alkaline materials. Nature Communications 10, 1401. doi:10.1038/s41467-019-09475-5 [read]",
    "suhrhoff2025": "Suhrhoff, T.J., Reershemius, T., Jordan, J.S., Li, S., Zhang, S., Milliken, E., Kalderon-Asael, B., Ebert, Y., Nyateka, R., Thompson, J.T., Reinhard, C.T., Planavsky, N.J. (2025). An updated framework and signal-to-noise analysis of soil mass balance approaches for quantifying enhanced weathering on managed lands. Environmental Science & Technology 59, 26440-26453. doi:10.1021/acs.est.5c08303 [read]",
    "reershemius2023": "Reershemius, T., Kelland, M.E., Jordan, J.S., Davis, I.R., D'Ascanio, R., Kalderon-Asael, B., Asael, D., Suhrhoff, T.J., Epihov, D.Z., Beerling, D.J., Reinhard, C.T., Planavsky, N.J. (2023). Initial validation of a soil-based mass-balance approach for empirical monitoring of enhanced rock weathering rates. Environmental Science & Technology 57, 19497-19507. doi:10.1021/acs.est.3c03609 [read]",
    "dietzen2023": "Dietzen, C., Rosing, M.T. (2023). Quantification of CO2 uptake by enhanced weathering of silicate minerals applied to acidic soils. International Journal of Greenhouse Gas Control 125, 103872. doi:10.1016/j.ijggc.2023.103872 [cited-via Dietzen et al. 2026; publisher page behind a bot check, not bypassed]",
    "dietzen2026": "Dietzen, C., Rizzi, M., Suhrhoff, T.J., Rosing, M.T. (2026). Enhanced weathering of glacial rock flour drives coupled inorganic and organic carbon sequestration in a five-year field experiment. Biogeosciences 23, 7727-7742. doi:10.5194/bg-23-7727-2026 [read]",
    "vienne2026soil": "Vienne, A., Frings, P., Rijnders, J., Boito, L., Hartmann, J., Niron, H., Poetra, R., Portillo Estrada, M., Reershemius, T., Steinwidder, L., Suhrhoff, T.J., Vicca, S. (2026). Weathering without realizing inorganic CO2 removal revealed through base cation monitoring. SOIL 12, 421-440. doi:10.5194/soil-12-421-2026 [read]",
    "kanzaki2025": "Kanzaki, Y., Planavsky, N.J., Zhang, S., Jordan, J., Suhrhoff, T.J., Reinhard, C.T. (2025). Soil cation storage is a key control on the carbon removal dynamics of enhanced weathering. Environmental Research Letters 20, 074055. doi:10.1088/1748-9326/ade0d5 [read]",
    "beerling2024": "Beerling, D.J., Epihov, D.Z., Kantola, I.B., Masters, M.D., Reershemius, T., Planavsky, N.J., Reinhard, C.T., Jordan, J.S., Thorne, S.J., Weber, J., et al. (2024). Enhanced weathering in the U.S. Corn Belt delivers carbon removal with agronomic benefits. Proceedings of the National Academy of Sciences 121(9), e2319436121. doi:10.1073/pnas.2319436121 [read]",
    "zhang2025": "Zhang, S., Reinhard, C.T., Liu, S., Kanzaki, Y., Planavsky, N.J. (2025). A framework for modeling carbon loss from rivers following terrestrial enhanced weathering. Environmental Research Letters 20, 024014. doi:10.1088/1748-9326/ada398 [read]",
    "palandri2004": "Palandri, J.L., Kharaka, Y.K. (2004). A compilation of rate parameters of water-mineral interaction kinetics for application to geochemical modeling. U.S. Geological Survey Open-File Report 2004-1068. doi:10.3133/ofr20041068 [cited-via the user's earlier trial model]",
    "gislason2003": "Gislason, S.R., Oelkers, E.H. (2003). Mechanism, rates, and consequences of basaltic glass dissolution: II. An experimental study of the dissolution rates of basaltic glass as a function of pH and temperature. Geochimica et Cosmochimica Acta 67, 3817-3832. doi:10.1016/S0016-7037(03)00176-5 [cited-via the user's earlier trial model]",
    "white2003": "White, A.F., Brantley, S.L. (2003). The effect of time on the weathering of silicate minerals: why do weathering rates differ in the laboratory and field? Chemical Geology 202, 479-506. doi:10.1016/j.chemgeo.2003.03.001 [cited from memory; DOI checked in the reference check]",
    # --- Biochar and rock-char ----------------------------------------------------------
    "woolf2021": "Woolf, D., Lehmann, J., Ogle, S., Kishimoto-Mo, A.W., McConkey, B., Baldock, J. (2021). Greenhouse gas inventory model for biochar additions to soil. Environmental Science & Technology 55, 14795-14805. doi:10.1021/acs.est.1c02425 [read]",
    "tepas2026": "te Pas, E.E.E.M., Comans, R.N.J., Bisseling, S., Hagens, M. (2026). Enhanced weathering and biochar co-deployment boosts CO2 sequestration through changing soil properties. Geoderma 466, 117668. doi:10.1016/j.geoderma.2025.117668 [read]",
    "vorrath2025": "Vorrath, M.-E., Amann, T., Meyer zu Drewer, J., Hagemann, N., Aldrich, C., Börker, J., Seedtke, M., Becker, J.N., Hagens, M., Eschenbach, A., Hartmann, J. (2025). Pyrogenic carbon and carbonating minerals for carbon capture and storage (PyMiCCS) part II: organic and inorganic carbon dioxide removal in an Oxisol. Frontiers in Climate 7, 1592454. doi:10.3389/fclim.2025.1592454 [read]",
    "vienne2026bg": "Vienne, A., Newell, J., Roussard, J., Doherty, R., Cox, S.F., Lyons, G., Vicca, S. (2026). Effects of basalt and biochar addition on base cations and trace metals in plants and soil in an urban field trial. Biogeosciences 23, 1681-1695. doi:10.5194/bg-23-1681-2026 [read]",
    # --- Ocean, carbonate chemistry and software ---------------------------------------
    "humphreys2022": "Humphreys, M.P., Lewis, E.R., Sharp, J.D., Pierrot, D. (2022). PyCO2SYS v1.8: marine carbonate system calculations in Python. Geoscientific Model Development 15, 15-43. doi:10.5194/gmd-15-15-2022 [software]",
    "lee2006": "Lee, K., Tong, L.T., Millero, F.J., Sabine, C.L., Dickson, A.G., Goyet, C., Park, G.-H., Wanninkhof, R., Feely, R.A., Key, R.M. (2006). Global relationships of total alkalinity with salinity and temperature in surface waters of the world's oceans. Geophysical Research Letters 33, L19605. doi:10.1029/2006GL027207 [cited from memory of the published equation; check before any claim]",
    "gregor2021": "Gregor, L., Gruber, N. (2021). OceanSODA-ETHZ: a global gridded data set of the surface ocean carbonate system for seasonal to decadal studies of ocean acidification. Earth System Science Data 13, 777-808. doi:10.5194/essd-13-777-2021 [named by the River and Ocean Losses module; data not downloaded]",
    "parkhurst2013": "Parkhurst, D.L., Appelo, C.A.J. (2013). Description of input and examples for PHREEQC version 3: a computer program for speciation, batch-reaction, one-dimensional transport, and inverse geochemical calculations. U.S. Geological Survey Techniques and Methods 6-A43. doi:10.3133/tm6A43 [software]",
    "saltelli2010": "Saltelli, A., Annoni, P., Azzini, I., Campolongo, F., Ratto, M., Tarantola, S. (2010). Variance based sensitivity analysis of model output: design and estimator for the total sensitivity index. Computer Physics Communications 181, 259-270. doi:10.1016/j.cpc.2009.09.018 [method]",
    "herman2017": "Herman, J., Usher, W. (2017). SALib: an open-source Python library for sensitivity analysis. Journal of Open Source Software 2(9), 97. doi:10.21105/joss.00097 [software]",
    "holm1979": "Holm, S. (1979). A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics 6, 65-70. [method]",
    # --- Protocols ------------------------------------------------------------------------
    "isoEW": "Isometric (2026). Enhanced Weathering in Agriculture Protocol v1.3. Isometric registry, accessed 3 Dec 2026. [read]",
    "isoFS": "Isometric (2026). Rock and Mineral Feedstock Characterization Module v1.2. Isometric registry, accessed 3 Dec 2026. [read]",
    "isoRO": "Isometric (2026). River and Ocean Losses Module v1.0. Isometric registry, accessed 3 Dec 2026. [read]",
    "isoMQ": "Isometric (2026). Model and Measurement Based Quantification of Enhanced Weathering Module v1.0. Isometric registry, accessed 3 Dec 2026. [read]",
    "isoGHG": "Isometric (2026). GHG Accounting Module v1.1. Isometric registry, accessed 3 Dec 2026. [read]",
    # --- This project -----------------------------------------------------------------------
    "brief": "Project brief from Ilha Carbon (second brief, 3 Dec 2026): design choices and ranges requested for testing.",
    "usertrial": "The user's earlier trial-design model (local folder, 19 Nov 2026): plot geometry, kinetic constants and power-analysis structure reused with credit.",
    "localnote": "Project site notes in the user's local folder: municipal rainfall of about 1,000-1,500 mm/yr attributed there to a University of the Azores study and flagged for refinement. [local]",
    "localsheet": "Technical data sheet for an olivine basalt in the user's local folder (held privately, not named). [local]",
    "assume": "Assumption by this study (see ASSUMPTIONS.md).",
    "code": "Derived in code from the cited inputs.",
}


def cite(keys: str) -> str:
    """Expand 'a; b' into the full citations joined by ' | '."""
    return " | ".join(REF[k.strip()] for k in keys.split(";") if k.strip())
