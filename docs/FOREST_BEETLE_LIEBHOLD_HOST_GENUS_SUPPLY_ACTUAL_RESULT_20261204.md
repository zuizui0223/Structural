# Introduced host genera missing from native regional tree flora — actual result (2026-12-04)

## Provenance and executed scope

Run [47277070670](https://github.com/zuizui0223/Structural/actions/runs/47277070670), job 144853300980 completed SUCCESS. Input code commit 58a4ad0940c6d872649baee30b56484f28532ae6. Artifact 15813988040, 5055 bytes, SHA256 2e7f4e65bfebb0a5dd39b92ac327a635943caa5e0abc7d6eb234260759aebf14; aggregate from actual job log and artifact metadata checked, ZIP not independently replayed. Original user-supplied archive reopened locally: ZIP 110723 bytes SHA256 02f955137700234de565409cbb7ed9f8f21e84d4cf8d4cf0e637e464ef731d65, inner Excel 110475 bytes SHA256 1ae05cb72fc5179fc54a9e413e90a71d2591922c9a004a9a4beebde691c347a2. Exact 422-name /636-record Curculionidae projection regenerated from workbook; 7705 bytes SHA256 c41cbd229cf63b810b5bf74d52f9de883054976f7353d93a80d6536c37e5306a, identical to frozen input. Published CC0 data: Liebhold et al. 2021, DOI 10.1111/ddi.13381; Dryad 10.5061/dryad.tx95x69z1. Four original host association sources and WCVP v16 unchanged. Regression tests pass. 108 matched host-bearing species, 83 eligibility-passing species, 142 recorded species-domain combinations, 134 with positive known-host overlap (8 zeros excluded from fractions); 23 same-species pairs across five island and three continental-scale botanical proxies. 57236 tree species reference universe; 1624 matched recorded host tree species. Each region within species/category equal weight, then species equal weight. Previous results not re-adjudicated. This is an additional post-outcome diagnostic, not independent replication.

## Exact four-class partition of known available host trees

| Class | Islands | Continental-scale | Difference (island minus continent) |
|---|---:|---:|---:|
| Native host | .10613210616716928 | .4097255066687466 | -.3035934005015773 |
| Introduced-only host, genus with no native tree recorded in domain | .8235135339486215 | .4118281316653345 | +.411685402283287 |
| Introduced-only host, native tree genus but no known native host | .07035435988420927 | .14768837565725057 | -.07733401577304132 |
| Introduced-only host, genus with a known native host | 0 | .03075798600866838 | -.03075798600866838 |
| Total introduced-only host fraction | .8938678938328307 | .5902744933312534 | +.3035934005015773 |

Primary exploratory partition contrast +.411685402283287, signs 17 positive / 1 negative / 5 ties. All eight leave-one-region-out comparisons positive, +.3713218105093779 to +.48344751262850166; paired n changes (11–23), not independent tests. Species with at least one domain containing a known introduced host of a genus not represented natively in the regional tree checklist: 22/23 island, 20/23 continental. Presence of any such host is therefore common on both sides; fractional composition is the distinguishing outcome.

## Background and denominator diagnostics

Full-tree flora share of introduced-only trees in genera lacking native trees, matched weights: islands .39940229705672, continents .1479766871538976, difference +.25142560990282237. Subtraction from host fraction gives .4241112368919015 vs .26385144451143683, difference +.16025979238046462 (16 positive, 7 negative, no ties). LOO positive .05014142753880324–.23765404311052474. This is an algebraic comparison against the unweighted tree-species background, not a matched null, causal model or evidence for selection. Since a genus lacking native trees mechanically cannot contribute a native host, and continental proxies contain far larger native tree species pools, opportunity/grain confounding remains.

For the same class divided by each species' fixed global documented mapped host count, averaging only positive-host domains: islands .1143716604417992, continents .0860878829699688, difference +.028283777471830397. Excluding Hawaii changes this difference to -.0015363641606940441. Thus the robust result is conditional composition, not a robust larger absolute/global repertoire gain. Prior all-introduced/global primary difference -.014200293048679062 remains unsupported. No claim that entire host repertoires are increased by island introductions or that introduced plants enabled establishment.

## Regional diagnostic (positive-host records, not equal-weight independent domains)

| Region | n | Native | Introduced/no native tree genus | Introduced/native genus, no native host | Introduced/known native host genus | Background no-native-genus introduced fraction |
|---|---:|---:|---:|---:|---:|---:|
| Australia |23|.511345|.431242|.057414|0|.042191|
| Europe |18|.346317|.236966|.321458|.095259|.266592|
| Galapagos |7|.142857|.857143|0|0|.463918|
| Hawaii |20|.062508|.838625|.098868|0|.391231|
| New Zealand |5|.022222|.977778|0|0|.391566|
| North America |58|.382728|.290845|.248095|.078332|.202232|
| Ogasawara |2|.066667|.900000|.033333|0|.268817|
| Okinawa |1|.677419|.258065|.064516|0|.056667|

## Biological interpretation and boundary

Established alien scolytines on island proxies disproportionately have *documented potential host species* represented by plant genera absent from the mapped native tree flora. This is consistent with introduced trees complementing taxonomic resource deficits. Genus is not a measured trait or phylogenetic distance; absence from native checklist is not confirmed ecological absence, and native non-tree congeners are excluded. Global documented host associations can be learned after insect introduction and include imperfect hosts; plant records are not local abundance or forest deadwood, nor do they establish prior availability, realized breeding or causal facilitation. Some geographic proxies are much larger and include island territories; area and plant richness potentially create the difference. The repeated diagnoses use the same 23 species, not multiple independent studies. No p-values or population-level generalization. Original source executed once; retire workflow's empirical step and retain tests.

## Next identification requirement

Do not continue subdividing the same 23-species outcome to find favorable patterns. Next independent step requires either actual local plant–beetle host/breeding records on islands and mainland with defined effort, or georeferenced established-population records at a comparable geographic grain and independent local plant lists. A matched native-flora richness counterfactual could quantify denominator geometry but cannot by itself demonstrate local ecological selection. Freeze new source and response before analysis; distinguish prior research on nonnative tree facilitation and host shifts from a new test of genus-level opportunity. No eBird/TinyFish.
