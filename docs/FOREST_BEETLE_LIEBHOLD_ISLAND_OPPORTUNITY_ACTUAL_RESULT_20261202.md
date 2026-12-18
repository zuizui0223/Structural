# Liebhold 2021 island opportunity — actual frozen result (2026-12-02)

Run [46834942095](https://github.com/zuizui0223/Structural/actions/runs/46834942095), job 143300963314 SUCCESS, input/analysis commit 899b713131a06be2d8631df5f0c2ec56a58bf7df. Aggregate artifact 15582205355, 3401 bytes, SHA256 7c4aa9ea109ccbd51bccedae34babbe71cbf3f347cf05ddd5866b2cb055ffe18. Job aggregate read and artifact metadata checked; no independent artifact replay. Original workbook matches author publisher SHA256 per prior authenticated receipt. 422 Curculionidae literal keys, 636 records in ten original regions; 116 literal names routed to 113 accepted IDs, 3 synonym collapses; 108 IDs with host list in eight domains, 31 recorded in both types before plant coverage. 83 host-coverage eligible IDs, 1624 mapped host trees, 142 observed species-region records; 23 same-species pairs across five island and three continental-scale domains. Eligibility gate passed; descriptive, not inferential.

| Frozen primary or secondary | Island | Continental | Island minus continental |
|---|---:|---:|---:|
| Native host fraction of global mapped repertoire | .018029621387912233 | .11280607307959122 | -.09477645169167899 |
| Introduced-only fraction of global mapped repertoire (primary) | .1221565481005975 | .13635684114927657 | -.014200293048679062 |
| Total opportunity fraction | .14018616948850973 | .24916291422886777 | -.10897674474035804 |
| Introduced-only share among available known hosts, positive-total regions only (prespecified secondary) | .8938678938328307 | .5902744933312534 | +.3035934005015773 |
| Species-equal fraction of regions with only introduced hosts | .6884057971014492 | .2318840579710145 | +.4565217391304348 |
| Species-equal fraction of regions with zero known overlap | .021739130434782608 | 0 | +.021739130434782608 |

Primary added fraction 8 positive, 9 negative, 6 ties; direction NOT supported. Secondary conditional share 18 positive/1 negative/4 tied. Both types have >=1 positive-total region for all 23 pairs. At least one only-introduced region: 17/23 island vs 8/23 mainland-scale. No-known host record must not be taken as real host absence. All eight leave-one-region-out secondary differences positive (range +.22732008031609513 to +.35185371727038395; n=11–23); primary mixed, -.08064389507066118 to +.026008426266752982. LOO changes species pool, not independent replicates; do not treat these as p-values.

| Region | eligible species | native/global | introduced-only/global | only-introduced | no-known |
|---|---:|---:|---:|---:|---:|
| Australia |28|.0782051|.0818159|6/28|5/28|
| Europe |19|.1409158|.2215761|6/19|1/19|
| Galapagos |7|.0285714|.0766115|6/7|0|
| Hawaii |20|.0100878|.1954664|14/20|0|
| New Zealand |5|.0043956|.1529270|4/5|0|
| North America |59|.1960801|.2189148|13/59|1/59|
| Ogasawara |3|.0013605|.0564626|1/3|1/3|
| Okinawa |1|.0428571|.0204082|0|0|

Interpretation: documented native-host opportunity is smaller on island proxies, not an increase of introduced-host fraction of fixed global repertoire. The prespecified conditional share is larger. This can result from low native tree richness, regional area, taxonomic pool and introduced flora composition. No claim of actual feeding, plant-arrival chronology, causal establishment or general island effect. Conditional share is a mean of ratios, not ratio of mean added and total. Unequal botanical/administrative areas, shared host trees, records and taxonomy limit independence; Australia and other broad domains include islands, Japan/Korea excluded. Do not pool with earlier mainland or SInAS paired cohorts. Retire original real-data run, preserve regression tests.

## New separate diagnostic
To distinguish background flora from host composition, use full WCVP accepted tree flora at the same eight proxies. Freeze a separate post-outcome explanatory decomposition before opening the all-tree universe; no rescoring/re-adjudication of original hypotheses.
