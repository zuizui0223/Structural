# Drag 233-species trait-only habitat × decay niche × host affinity comparison (2026-12-06)

Actual locally executed analysis on the previously user-supplied original archive, not a GitHub Actions biological run. Original DOI 10.5061/dryad.f4qrfj707, Drag et al. 2022 DOI 10.1111/1365-2435.14188. Exact archive SHA256 d8925c3865e7a96d5213f84223b185e6ab3d69f47e14689470b845c6698d7914; Data_traits.csv SHA256 857fb2354c9dc04da45b4eb9897470161b7fbfd594b121056705de87f76c4858; README_traits.txt SHA256 4bcee33a698386adf1ad40b87fea52d45b29e65947c12d35ff80f620786e26ef. All 233 unique literal species names, exact complete Habitat, Host, Decay_niche and Log_body_length. Host vocabulary broadl 120, conifer 66, both 47. Source README describes preferred habitat (wood, mould, fungi, bark), preferred host tree category and continuous decay niche from alive to decomposed, rather than direct feeding observations, a full repertoire or an individual temporal change. Ecological traits compiled from Seibold et al. 2015 and Köhler 2000; morphological traits from Hagge et al. 2021. Source species conditioned on detection in >5 plots in original forest study; no claims of global representativeness or independent trait ascertainment.

New descriptive comparison fixed in local script before calculating full outcome summaries: bark vs fungi+mould pooled, wood reported separately; all four habitats reported; within-genus exact mixed-habitat support and within-habitat both-vs-single decay contrast secondary. No statistical null significance or new field experiment. Plot occurrence file unopened in this analysis, no rerun of consumed 384-plot canopy interaction. Synthetic check passed.

| Preferred Habitat | Species | Both host categories | Fraction both | Mean decay niche | Mean log body length |
|---|---:|---:|---:|---:|---:|
|bark|80|15|.1875|2.41061011905|1.38910590345|
|wood|66|10|.15151515151515152|3.0968614718636363|1.851175942090909|
|fungi|52|9|.17307692307692307|3.231730769230769|1.0341081106923078|
|mould|35|13|.37142857142857144|3.4735374150285714|1.7222733111142856|

Pooled fungi+mould: 87 taxa, 22 both (25.2874%), mean decay 3.3290093048965517. Relative to bark +.06537356321839083 dual-affinity fraction, +.9183991858465514 decay. BUT fungi alone has slightly lower dual-affinity fraction than bark and wood also lower; the pooled result must not be described as uniform later-stage generalism or independent of microhabitat. Within literal genus overlap only 2 genera (5 bark and 2 fungi/mould species); genus-equal differences +.5 dual-affinity fraction (1 positive/1 tie), +1.6875 decay (2 positive), far too little phylogenetic support. No broad phylogeny-adjusted conclusion.

| Habitat | Both n | Single-category n | Both mean decay | Single mean decay | Difference |
|---|---:|---:|---:|---:|---:|
|bark|15|65|3.057063492066667|2.2614285714307694|+.7956349206358975|
|wood|10|56|3.0949999999999998|3.0971938775535715|-.0021938775535716992|
|fungi|9|43|3.6444444444444444|3.145348837209302|+.49909560723514224|
|mould|13|22|3.5454212455384617|3.431060606090909|+.1143606394475527|

Descriptive dual affinity corresponds to later decay in three habitats but not wood, so uniform coupling of host and decay niches not supported. This comparison does NOT establish that individuals expand their host repertoire, host phylogenetic breadth, turnover mechanism, or change with decomposition within species. Habitat mould is the original source category, interpreted cautiously as wood mould; fungi does not prove fungal feeding guild. Existing prior literature (Chang et al. 2023 DOI 10.1111/1365-2745.14019, Ci et al. 2025 DOI 10.1111/1365-2745.70155) already distinguishes bark/wood effects and their time dependence; Wende et al. 2017 already addresses successional age, trophic level and network specialization. Here only an exploratory species-trait cross-tab in a selected German dataset is new work. The biologically stronger question is whether measured resource compartment turnover predicts temporal host-identity transfer loss across independent complete emergence cohorts. No claim of broad novelty or mediation.

Reproduce with python analysis/forest_macro_global/drag_tissue_host_affinity.py ORIGINAL_ZIP --out receipt.json. Full locally generated aggregate receipt available; no original taxon names/plot records exported. Previous endpoints frozen; no tuning after this comparison.

## Chang original archive source outcome

One exact bounded retry 47629500909 job 146018518444 stopped with HTTP504 at publisher_metadata, before raw file or species header reads. Artifact 15978574236, 661 bytes, SHA256 a09df2f6a0c7d913ecef529537aeceae7a26f845ea552736fbfbbbcca977dfff. Prior 47626506532 timeout; no further attempts at this route. Published contrast remains +.20475 at 1.5 months vs -.01625 at 13 months, major-clade descriptive prior art only. Public source 10.5061/dryad.7h44j0zxw. Retire original source workflow. No eBird/TinyFish.