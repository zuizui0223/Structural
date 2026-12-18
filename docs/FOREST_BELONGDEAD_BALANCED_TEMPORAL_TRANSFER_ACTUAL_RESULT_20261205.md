# Balanced physical-log temporal comparison — actual result (2026-12-05)

Run [47506130191](https://github.com/zuizui0223/Structural/actions/runs/47506130191), job 145630710239, SUCCESS, code f765815df40349d582eb1a89d8e8b053349d3440. Aggregate artifact 15927265409, 4606 bytes, SHA256 305a2cf466f12203d288d30772624580b3cdc0415a0c6724fd97d9870881ae7e. Actual aggregate job log read and artifact metadata checked; ZIP not independently replayed. Synthetic known-truth tests passed. Exact published BExIS31123 source digest, original field identity and affirmative Saproxylic flag invariants reproduced; no re-adjudication of consumed analyses.

## Fixed support

255 of 379 physical logs with positive affirmative-classified records in every 2010–2017 year; 59986 of 87517 recorded affirmative-class adults retained. 254 fixed plot-host combinations, 249 eligible with at least two fixed reference cells per arm, 1992 target cell-years, 27 physical plots (AEW8, HEW11, SEW8), three regions. Complete logs by region 85/119/51; fixed reference counts matched, sum per arm 1615 per year over target combinations. This is conditional complete-case selection, not an unbiased sampling-opportunity ledger. Same entire target combination held out across all years; fixed reference IDs/subsets and common roster from non-target complete cells across all years. Retrospective prediction of composition with same-year reference counts, not prospective forecasting. No biological absence inferred.

## Annual relative diagnostic

| Calendar year | Adult-weighted host-minus-recipient loss | Taxon-equal difference | Adult-weighted host loss | Adult-weighted recipient loss |
|---|---:|---:|---:|---:|
|2010|-0.30298123614302236|-0.08007644211644216|4.182005152970904|4.484986389113926|
|2011|-0.3768559893170344|0.1026629910612266|3.9966665983905583|4.373522587707592|
|2012|-0.14979345111272724|0.030369057117523617|4.88408305374638|5.033876504859108|
|2013|0.1411888026513444|0.1879899708127506|5.4425374623609875|5.301348659709643|
|2014|0.05371086494798646|0.186154392925307|4.839136266910123|4.7854254019621365|
|2015|-0.15727876356122458|-0.1825205452379103|5.7329364394908895|5.890215203052113|
|2016|0.0840241933896621|0.14654594300584947|5.2997683264877455|5.215744133098084|
|2017|0.18164921695664868|0.1643854103720667|5.250705281053883|5.069056064097234|

Adult-weighted relative slope 0.06651047869264677 per calendar year, first-last change 0.484630453099671; 22 positive /5 negative plot slopes, region slopes AEW 0.05889629721121911, HEW 0.1514520555661513, SEW -0.010816916699430018. Thus overall direction persists with fixed support, but 2015 reverses again, and one of three regions has negative slope. No monotonic/universal switch or statistically identified breakpoint. Taxon-equal slope 0.015358849311772988, first-last change 0.24446185248850885; 17/10 positive/negative plot slopes and two positive regional slopes. Full-period adult-weighted host better than matched recipient (4.953479822676434 vs 5.019271867949979), taxon-equal recipient slightly better (5.535926288163481 vs 5.466487440920935). Full-region reference not matched in reference count and best aggregate for both weightings (4.1513571549838755 adult, 4.487511013879985 taxon equal); do not claim local reference globally optimal.

## Absolute error trend — crucial interpretation

Direct arithmetic linear slopes across all 8 annual region-equal score values in the actual receipt (no new model or refit):
```json
{
  "adult_weighted": {
    "overall": {
      "combined_logloss": 4.158017693288277,
      "global_logloss": 4.1513571549838755,
      "host_h2": 0.6132502274228354,
      "host_logloss": 4.953479822676434,
      "host_minus_recipient": -0.06579204527354499,
      "recipient_h2": 0.6136069099840682,
      "recipient_logloss": 5.019271867949979,
      "recipient_minus_global": 0.8679147129661038,
      "unseen_target_fraction": 0.009042809287646534
    },
    "slopes": {
      "host_logloss": 0.1897567678434458,
      "recipient_logloss": 0.12324628915079915,
      "global_logloss": 0.10136193251293517,
      "combined_logloss": 0.1475990627236371,
      "host_h2": 0.02330093225254339,
      "recipient_h2": 0.011500062504717246
    }
  },
  "taxon_equal_secondary": {
    "overall": {
      "combined_logloss": 4.685577460496876,
      "global_logloss": 4.487511013879985,
      "host_h2": 0.651819863966183,
      "host_logloss": 5.535926288163481,
      "host_minus_recipient": 0.06943884724254623,
      "recipient_h2": 0.6390395222682261,
      "recipient_logloss": 5.466487440920935,
      "recipient_minus_global": 0.9789764270409504,
      "unseen_target_fraction": 0.013138741896181777
    },
    "slopes": {
      "host_logloss": 0.0927887177226369,
      "recipient_logloss": 0.07742986841086384,
      "global_logloss": 0.05149427082034111,
      "combined_logloss": 0.07417973394911972,
      "host_h2": 0.014594357765948444,
      "recipient_h2": 0.00923600812248347
    }
  }
}
```
Adult-weighted host loss increases by .1897567678434458/year; recipient loss increases by .12324628915079915/year. Difference .06651047869264665/year reproduces relative slope. Both raw cross-entropies increase; same-host reference loses relative predictive advantage because its error rises faster, not because the recipient model becomes absolutely more accurate. Changes in target composition entropy and other unmeasured context may contribute to both trends, so absolute loss slopes are not isolated ecological process effects. The two references share the same target distribution within a given year; its entropy cancels from their log-loss difference. No inference of increased local environmental filtering, species selection, dispersal limitation, or priority effect.

## Prior art and interpretation ceiling

Seibold et al. (2023), J Anim Ecol DOI 10.1111/1365-2656.13843, on the SAME BELongDead experiment, explicitly report weaker tree phylogenetic-distance association with beta diversity over succession, while spatial, climate and forest-structure effects were relatively constant; this is prior art, not our novel mechanism. This retrospective held-combination diagnostic provides a different predictive estimand and shows increasing relative loss of same-host transferability in two of three regions under fixed positive physical-log support. Original study uses closed emergence traps moved along logs each year; calendar year and decay progression remain confounded, no stable sampled-zero ledger and no external source pool census. Earlier original study's filtered sample is not assumed identical to our source flags. Positive directions are not independent 27-plot confirmations or p-values. Keep as descriptive supporting evidence, not globally generalizable or causal. The fixed-support choice was explicitly post-outcome. No more subdivision or model selection on this cohort. Future independent, replicated, staggered-age experiments are needed to separate temporal environment from resource age and test transportability. No changes to Weiss, island genus supply, prior non-support or source holds. Retire this empirical workflow, retain known-truth test. No eBird/TinyFish.
