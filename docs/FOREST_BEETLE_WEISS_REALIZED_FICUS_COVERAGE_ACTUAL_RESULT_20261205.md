# Actual result: named Ficus emergence link coverage (2026-12-05)

Run [47469628917](https://github.com/zuizui0223/Structural/actions/runs/47469628917), job 145514794608 completed SUCCESS, source commit 640f21867563f61d6379f82970739882ed1b8819. Artifact 15910414855 (2117 bytes), SHA256 8b7766dbc50e427e0fcb4254e074d1e5ebe2ffbe5d6e7bb7ef1fe090ef89b40f. Actual aggregate logs checked, artifact metadata verified, ZIP not independently replayed. Source user uploaded archive and workbook hashes documented in freeze. Source Weiss et al. 2024 DOI 10.1111/btp.13316, Dryad 10.5061/dryad.d51c5b09c. 86 taxon units, 32845 individuals, five Ficus species, 31 bait-replicate columns. 57 ambrosia and 29 bark units, 49 literal named taxa and 37 morphotaxa, 250 total positive taxon-host links including 160 named links. README states two transplanted species; workbook and article three, six _T columns. Source positive links are not independent or a full survey of host use.

## Executed match scope

49 named rows: 9 excluded Platypodinae, 11 unresolved Scolytinae literal labels, 29 unique accepted IDs, zero observed accepted ID collisions; 4 have no noncolliding exact-binomial repertoire; 25 eligible Scolytinae, 89 unique positive beetle-host links. Same frozen 2709 noncolliding host-bearing reference IDs and original checksums. No re-adjudication of island/Traylor results. All synthetic tests passed.

| Cohort | Beetle species | Positive links | Exact literal species | Other Ficus binomial | Referenced Ficus genus annotation only | No Ficus record in frozen source key |
|---|---:|---:|---:|---:|---:|---:|
| All eligible |25|89|0|40|16|33|
| At least 2 positive bait columns |21|65|0|29|12|24|
| Ambrosia |21|74|0|40|1|33|
| Bark |4|15|0|0|15|0|
| Natural-range only observed |23|49|0|19|11|19|
| Transplant-only observed |10|12|0|7|1|4|
| Both contexts |16|28|0|14|4|10|

56/89 (62.92%) links have same-genus support; species-equal fraction 16/25 (.64). 9/25 species have no recorded Ficus in frozen key, all in ambrosia guild, 33/89 links. Four named eligible bark species all have genus annotations despite no exact Ficus species record; this is taxonomy-resolution evidence, not guild-specific preference. Repeated positives: 41/65 genus supported, 24/65 absent, 8/21 species no Ficus. Species-equal support .619047619. No direct comparison of missingness rate with Hawaii 2/5: design, host genus, DB coverage, species and origin differ. No false-positive rate or prediction of negative links.

Host-level exact zero across all five: hispidoides 20 links, morobensis22, nodosa19, pungens16, umbrae12. Every observed exact name missing in current literal host list. Host synonym reconciliation remains outstanding; genus annotations can indicate precision rather than missing ecological knowledge; exact name zero is not a true missing-association claim or evidence of evolutionary rewiring. Nine species without Ficus annotation include Arixyleborus canaliculatus, Debus cyclopus, Euwallacea wallacei, Microperus fragosus/intermedius/parvus, Scolytoplatypus eutomoides, Streptocranus longispinis, Truncaudum agnatum. Species with small global documented repertoires are especially vulnerable to reporting sparsity. The positive emergence observations imply potential/realized association with offered wood, not necessarily breeding offspring proof or fitness.

## Local transplant overlap (direct from supplied workbook, descriptive)

Three transplanted host groups: hispidoides at 200m 29 taxa, 8 not observed on same host anywhere in sampled natural range (1 of those in both transplant replicates); morobensis 33, 9 (2); umbrae at1200m 24, 12 (4). Combined 29 taxon-host links observed only on transplanted baits, 7 on both transplant replicate columns. 57 links shared contexts, 164 natural-only, 250 total. Not evidence of species newly evolved, absent from all natural habitats, or equal sampling effort. Original article already reports transplant-unique taxa. Native bait columns may pool multiple wood baits, physical source trees repeated. None of these contrasts identify island-vs-mainland differences in missingness.

Prior macro island results untouched. New separate WCVP synonym diagnostic uses the official author-documented accepted_plant_name_id, species ranks only, unique explicit accepted species targets for accepted/synonym rows, reject ambiguous/unplaced and infraspecific mappings. Same 25/89 cohort and exact frozen categories as invariants, no optimization. No inferred name correction, genus annotations retained separately; unresolved names separately counted, no inference of true absence for any unrecovered link. No raw individual counts exported. Original onepass workflow retired.