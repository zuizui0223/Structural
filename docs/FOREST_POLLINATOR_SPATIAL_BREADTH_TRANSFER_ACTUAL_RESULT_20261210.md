# Cross-resource-system spatial aggregation test: plant–flower visitor data (2026-12-10)

## Executed decision
The fixed annual comparison has **zero scored contexts**. The separately frozen seasonal comparison has four source labels and four scored contexts; mean attenuation is positive but **does not exceed the fixed positive-record exchangeability benchmark on average**. The current result therefore does not support a general excess attenuation beyond the chosen benchmark. It is not evidence that all aggregation effects are statistical artifacts or that biological specialization is absent.

[Run 48481371241](https://github.com/zuizui0223/Structural/actions/runs/48481371241), job 148929519727, code commit 25026e184f4afb4a9ed4cabdfc2b34f2280ccb04, completed SUCCESS. Original source OIK-07303_database.csv (Zenodo 4744654, Dryad 10.5061/dryad.qz612jmbp) 18,989,528 bytes; fixed MD5 7a70c3e2356611b0871c163a2f9aed4a and SHA256 9a9d865501d80312b0d856cc023956020fb99f744dba2b6c3192aa1540e20a3f verified by the source reader. Six synthetic checks passed. Exact original data 150,914 rows / 30 source labels; 114,965 valid positive daily-grain rows / 23 source labels / 186,950 recorded visits. 43,251 distinct positive visitor×plant×site×date incidence records used in design. 316 compiled site keys are not physical-site independence counts. Source dates are compiled and some sites aggregated by authors. No taxon names or raw records exported.

Artifact 16370891535, 4358 bytes, SHA256 e06852dd99458667d7c93c4987bd46191f67bb2053937558ccbda58921811804. Actual job log and artifact metadata inspected; ZIP not independently replayed. Saved log-derived aggregate analysis/forest_macro_global/results/pollinator_spatial_breadth_verified_log_receipt_20261210.json includes all six metadata-eligible context records and final macro summaries; full metadata exclusion flow remains in original artifact. Fixed design FOREST_POLLINATOR_SPATIAL_BREADTH_TRANSFER_FROZEN_20261210.md. Retrospective separate endpoint in the same published compilation used by adaptive-gain PR70; independent interaction system from BELongDead, not a fresh external confirmation of all prior research or taxon-stratified non-beetle test.

## Actual support
| Source label | Phase | Compiled sites | Positive matched site-days per phase | Qualified draws/24 | Status |
|---|---|---:|---:|---:|---|
| Benadi2014 | 2010 seasonal | 5 | 30 | 24 | scored |
| LeBuhnYY | 2002–03 annual | 9 | 56 | 0 | shared-label support STOP |
| LeBuhnYY | 2002 seasonal | 4 | 19 | 24 | scored |
| Simanonok2014 | 2012 seasonal | 9 | 36 | 0 | shared-label support STOP |
| Vazquez2003 | 2000 seasonal | 8 | 65 | 18 | scored, conditional on qualified draws |
| WinfreeYYd | 2016 seasonal | 6 | 38 | 24 | scored |
Only six contexts had sufficient site/day support to attempt a score. One annual context is nonestimable, not zero attenuation or a non-significant result. Seasonal means are equal-source-label summaries (four labels, 23 compiled site contexts, not 23 independent studies). Draws reuse sites and dates. No claim source labels are independent or representative.

## Result: same locally supported visitor rosters
D is the probability of different plant labels in two distinct observed positive day-incidence records. L_s is the same visitor label's mean local temporal change across its matched sites; P_s is its change after pooling the sites. A=mean(|L_s|-|P_s|), positive means attenuation, negative amplification. Conditional random label benchmark preserves phase-positive incidence counts and plant totals within visitor×site strata; 39 draws per qualified date subset. It does not preserve within-day dependence, actual observation effort, availability or physiology; no calibrated hypothesis tests.
| Source | A observed | A benchmark | Excess |
|---|---:|---:|---:|
| Benadi2014 | +0.0810591 | +0.0420668 | +0.0389923 |
| LeBuhnYY | -0.0394829 | +0.0467523 | -0.0862352 |
| Vazquez2003 | +0.1337631 | +0.1341541 | -0.0003910 |
| WinfreeYYd | +0.0923978 | +0.0893239 | +0.0030739 |
| Equal-source | +0.0669343 | +0.0780743 | -0.0111400 |
Mean |L_s| .1995813 vs |P_s| .1326470, 33.54% smaller ratio-of-means. Raw A positive 3/4, excess positive 2/4 (WinfreeYYd near zero). Opposite signs among paired nonzero changes 25.64% vs conditional null 29.94%; difference -4.30 percentage points. Directional loss .1275588 vs benchmark .1329456 (excess -.0053868). No p-values.

Signed same-roster mean local change -.1158648 vs pooled -.0463891; all pooled shared -.0055599. But LeBuhnYY local -.0714899 vs pooled +.0564292, so pooled change can also amplify or reverse, not universally attenuate. Mean pooled-only eligibility fraction 29.54%. Equal-site local mean -.0381503; five-term BELongDead decomposition not re-run in this source; three-term bridge here: pooled-only eligibility +.0408293, same-roster pooling +.0694757, species-vs-site weighting -.0777145, sum +.0325904 exact (source means). No universal signed or biological interpretation.

## What advances and what remains
1. Cross-system descriptive evidence: geographic pooling changes temporal resource-breadth estimates even on a common locally supported visitor roster, with both amplification and attenuation.
2. Nontrivial benchmark: seasonal pooled changes tend to attenuate, but the record-exchangeability benchmark produces an even larger mean attenuation. Excess attenuation is not established. Scale dependence and apparent reversal alone cannot identify ecological specialization or changing resource access.
3. Do not replace the failed annual support gate, retune thresholds, select the best seasonal source, or claim four labels independently verify the beetle mechanism. Preserve BELongDead's earlier small retrospective effect accounting and strict source/code limitations.
4. Next scientific test requires a genuinely independent repeated multi-site, time-resolved interaction cohort with documented resource sampling opportunities, and an explicit within-site temporal comparison plus reference that preserves survey-event dependence. Compare observed versus expected aggregation distortion rather than searching for stronger raw attenuation. Distinguish local species change, support selection, resource/environment changes and geographic occurrence allocation. The existing annual source is inadequate.
Prior art: Schwarz et al. (2020), DOI 10.1111/oik.07303 already studied effects of temporal network aggregation; DOI 10.1007/s11829-022-09925-w already demonstrates scale-sensitive urbanisation conclusions. Local/regional specialization and temporal scale dependence are not new by themselves. Potential novelty is explicit matched-roster temporal-change accounting and a justified reference, not a universal law. No eBird/TinyFish. No changes to previous frozen source results. Retire one-pass empirical workflow, retain synthetic tests.