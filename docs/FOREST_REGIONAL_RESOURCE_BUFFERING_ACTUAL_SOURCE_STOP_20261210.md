# Iberian annual resource buffering — source diagnosis and scientific disposition (2026-12-10)

## Executed source checks
Author archive Zenodo v3 17362189, exact SHA256 42a0c2dc732e91506f7d23c28ab70dfea67d48c99b610a9b1f0bb7e2ab7623f2. Source gate 48483086090; annual schema audit 48483313219; full-cohort static provenance 48483509058. Author effort vector 7,9,7,9,8,10,12,9 for 2015–22. The permanent-species CSVs cannot define a future redetection cohort. Restricted decoder of pinned full matrices succeeded: 111 plant labels ×96 site-years and 300 visitor labels ×96 site-years. Published paper counts refer to its own taxonomic/analysis scope, not these literal matrix row counts.

## Fixed biological test stopped before fitting
Run [48483984493](https://github.com/zuizui0223/Structural/actions/runs/48483984493) completed technically but stopped scientifically: validation key missing. No held-site models fit and no effect or direction computed. Strict result remains STOP.

## Source-only diagnosis
Run [48484214464](https://github.com/zuizui0223/Structural/actions/runs/48484214464), job 148938965693, actual aggregate log verified, artifact 16372075704 SHA256 f1e5fc0f176c3bde93ba056c51f3dd6800352adddf2c88a95e6d5a27c5d8afb0. ZIP not independently replayed.
- Plant permanent-reference CSV: literal 0/605 rows match full-matrix keys; mechanical NFC/strip/delimiter/casefold representation yields 605/605 with no matrix key collisions. But only 86/605 direct numerical matches and 72/605 matches after dividing matrix values by author rounds.
- Visitor permanent-reference CSV: literal 1058/1058 key matches; neither direct nor simple per-round conversion matches any of the 1058 abundance values at fixed tolerance.
- 3285 annual link rows: visitor keys and positive counts match 3285/3285. Plant after mechanical representation 3239/3285 key matches, 46 missing; 2926/3285 positive plant matrix entries, hence 313 matched keys without positive measured flower counts. These are interaction rows, not independent species or samples. Zero/missing measured flowers at a visited plant could reflect census scope, timing, aggregation or taxonomy, not true resource absence. No claim that published analyses are erroneous.
- No ecological model, causal conclusion, support adjudication or endpoint substitution.

## Decision
The strict measured-resource buffering test is not estimable from the present verified crosswalk. Do not loosen the gate, convert unmatched species to zero, restrict to favorable taxa or infer an unverified abundance conversion. Required next input is the author-defined transformation/crosswalk linking the full rarefaction matrices to annual effort-normalized flower counts (ideally original site×round flower census, corresponding visitor surveys and taxonomic mapping). The alternative-resource-by-loss protocol remains fixed but unscored. Existing beetle decomposition and Schwarz non-support unchanged. No main merge, no eBird/TinyFish.
