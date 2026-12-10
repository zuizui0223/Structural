# Actual WCVP synonym audit and held-transplant prediction, 2026-12-05

## Synonym sensitivity result (consumed)
Run 47469926348, job 145515759260, input commit 2e57846f9616c1f5a5630e229f54ef9faca7f8c9, artifact 15910838058 (2917 bytes), SHA256 943e1bfe9a934083251de7764f49d623b2317ee503bf4de2bae7dda25917782a. Actual logged JSON and artifact metadata verified, ZIP not independently replayed. Frozen reference 25 Scolytinae/89 positive links reproduced. WCVP names pinned blob, SHA256 162f17d95d59fb1f36dbb8b2b123c65f6286db6f41a75cbc9126c69227180aad. 1258 unique reference/offered names, 1149 unique species routes, 97 ambiguous/unresolved and 12 no species rank name. Offered Ficus hispidoides unresolved, 20 links excluded from canonical comparison; F. nodosa routes to F. racemifera; F. morobensis, pungens, umbrae route to same named species. 69 eligible links /25 beetles, 0 recovered exact species, 24 accepted congeneric species, 20 literal Ficus genus annotation, 25 no recovered genus support. Repeated positive bait subset 48 links /18 species: 0 exact, 16 congeneric,14 genus annotation,18 no recovered genus support. 44/69=63.77% genus support. Name/reference uncertainty and limited scope remain; no assertion of universal missing associations. No automatic resolution of F. hispidoides or infraspecific names. Retire empirical workflow.

## Separate, locally executed held-transplant analysis
Source Weiss et al. 2024 DOI 10.1111/btp.13316, Dryad 10.5061/dryad.d51c5b09c, user-supplied archive verified locally against SHA256 9ef231698bc176ed467dbddea8c60c1a7717b506e22977ac7457763b971c59e4, workbook 4af1bd0b5c6d43af6287c8246483a02d6d525678c021f46865f335265e5c463f. 86 taxon rows, 31 author bait columns, 32845 individuals. 25 natural-range reference columns and 6 transplanted columns across three host/elevation groups. All six transplant columns excluded from predictors; 81 taxa observed in reference columns, 5 only on transplant columns outside reference roster. Morphospecies retained as labeled, all guilds as author, no inferred nativeness. Primary binary detection within admitted 81-taxon roster, not individuals or full fauna. Predict p=(k+0.5)/(n+1) from all native-range columns, same host at other elevations, or other host(s) at recipient elevation. Fourth model expit(logit(p_same_host)+logit(p_recipient)-logit(p_global)), a fixed heuristic not fitted. Source and recipient columns disjoint within group, no transplant input. Equal bait/taxon weights within group, then equal group weights. These model choices fixed before first local score, not externally preregistered. Code executed in current session on original attachment; Python scripts reproduced here from local execution; full JSON receipts retained locally with aggregate result tables below. No raw workbook/individual rows committed.

| Model | Log loss | Brier | Mean tie-aware bait AUC |
|---|---:|---:|---:|
| global |0.4312494668480043|0.13520436116589965|0.7907098692519318|
| same host |0.4792788087602829|0.15335522171831695|0.7307494564841944|
| recipient |0.3872303942527185|0.11780470456739318|0.8345334796007234|
| host plus recipient odds |0.42442235917744586|0.1302250833177505|0.8215054476947002|

Recipient-only reduces loss vs same-host by 19.206%, and wins in all three groups. Combined model does not improve over recipient-only overall (loss difference +.03719196492472737); improvement only on morobensis group. Do not reinterpret combined formula as mechanistic interaction test. Recipient-only also has best aggregate Brier and AUC. Original article's transplant turnover is prior work; our addition is the held-column predictive diagnostic.

| Host -> elevation | host ref columns | recipient ref columns | total target taxa | admitted target taxa | global | same host | recipient | combined |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hispidoides ->200 |4|4|29|26|.4184796539703171|.4851671109541917|.38527373398518033|.43848994435804595|
| morobensis ->200 |6|4|33|31|.4944769510308808|.5033276653686812|.43642354542211287|.41982051022036704|
| umbrae ->1200 |3|8|24|24|.38079179554281495|.44934164995797593|.3399939033508624|.4149566229539246|

Five target-positive detections from five taxa outside roster (3 hispidoides, 2 morobensis), 117/122 positive bait-taxon occurrences in roster. This is conditional prediction of observed taxon identities, not open-world prediction.

## Post-outcome equal reference-column count sensitivity (executed)
Retain same roster and heldout targets, same estimator, enumerate every subset of size min(n_host,n_recipient) separately for each reference type. No outcome-guided subset selection. Group averages:

| Host | matched columns | host subsets | recipient subsets | host loss | recipient loss | recipient wins among all paired subset scores |
|---|---:|---:|---:|---:|---:|---:|
| hispidoides |4|1|1|.4851671109541917|.38527373398518033|1/1|
| morobensis |4|15|1|.5155386908809078|.43642354542211287|15/15|
| umbrae |3|1|56|.44934164995797593|.40068065059631175|55/56|

Group-equal host loss .48334915059769173, recipient .40745931000120167, relative improvement .1570083251468374. 71/72 subset-pair comparisons positive; correlated subsets are NOT independent replicates or a p-value. One umbrae comparison favors same-host by .0006993945992526118. Equal column count is not equal physical wood effort, tree species diversity or environment; no causal separation of source/recipient filters.

Reference membership pooled over 3 dependent groups of 81 taxa (descriptive): both same-host and recipient observed 46/65 (70.8%) target positive; source only 11/51 (21.6%); recipient only 14/53 (26.4%); neither reference 10/74 (13.5%). Five transplant-only taxa outside roster excluded. These counts are not independent and both-pool occurrence is correlated with global prevalence; do not interpret differences as synergy. Three host treatments, two recipient elevations, two replicate columns per group; repeated host/source trees possible. Data pre-existed, not prospective experiment, conditional probabilities of detection, no independent test of forest-wide species occupancy or invasion/establishment. Host identity and elevation/environment reference sets differ in host richness, wood state and observation history. The main island macro results remain descriptive, and this dataset cannot test islands vs mainland or prove adaptation. The same host-only versus recipient comparison is a useful new direction for realized associations, not proof of host irrelevance. Stop further fitting to these six heldout columns; seek genuinely independent multi-host, cross-environment rearing data.

Reproduction (requires original public archive, not committed): python analysis/forest_macro_global/weiss_transplant_prediction.py ARCHIVE --output receipt.json ; python analysis/forest_macro_global/weiss_equal_effort.py ARCHIVE --output effort.json. Requires numpy and openpyxl. No eBird/TinyFish.
