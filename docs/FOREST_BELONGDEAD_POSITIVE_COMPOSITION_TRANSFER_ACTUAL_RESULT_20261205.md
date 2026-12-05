# BELongDead: actual held-combination conditional observed composition result (2026-12-05)

Run [47505552692](https://github.com/zuizui0223/Structural/actions/runs/47505552692), job 145628891532, completed SUCCESS, code commit a2eb06247158ebd4e989155b05ba8e801cab5ee3. Aggregate artifact 15926661424, 3454 bytes, SHA256 02aabe50b7b03257ff2b6b5a4ec8662888c7e86ca0726bd7609fdfb49586d9df. Actual job log and artifact metadata checked; archive not independently replayed. Source BExIS31123 original 8,103,493-byte SHA256 73f759e8ce8b2e302dbbc5bddc947252caeb5b0b1fb15aa0280e732f7a31617e (CC BY4, previous source gate); original study Seibold et al. 2023 DOI 10.1111/1365-2656.13843. All 59850 rows positive named adult records, 134420 recorded adults, 1332 literal SpeciesID labels, 379 nested logs, 13 offered host labels, 30 plots in three German regions, 8 years 2010–2017. Source method exactly TEK in all rows; source column Saproxylic exists but flags NOT yet audited. Counts exceed original paper's filtered 66199 saproxylic adults/481 species; do NOT label this result a saproxylic-only or Scolytinae result. All 2935 actually positive plot-host-year-method cells meet both >=2 positive reference-cell arms. 237 plot-years, 24 region-years, matched reference counts sum 25778 across target cells. No empty samples invented; prior sampling opportunity and 31123/31124 crosswalk holds remain. Each host-year cell held out from same-year same-region predictors. Synthetic checks passed. This new conditional composition estimand differs from Weiss binary detection; independent study from Weiss, not new independent replication of other BELongDead studies. No causal interpretation, no p-values or biological absence inferred.

| Region-equal summary | Taxon equal (primary) | Adult weighted (secondary) |
|---|---:|---:|
| Same host in other plots, matched references | 5.72473377246392 | 5.00646273502179 |
| Other hosts in same plot, matched references | 5.455519967481313 | 4.835246043699746 |
| All other same-region/year/method positive cells (not matched reference count) | 5.054174163854087 | 4.5467002003533405 |
| Equal mixture of full host and recipient arms (not matched count) | 5.0700772066003745 | 4.388828020765592 |
| Host minus recipient loss | .2692138049826074 | .1712166913220443 |
| Host Hellinger² | .6392092349699204 | .5832019626988417 |
| Recipient Hellinger² | .5980504628271344 | .549381581801247 |
| Target mass outside reference roster (other category) | .057716926524068554 | .03694567887291728 |
| Recipient-positive plot-years | 187/237 | 156/237 |

Relative loss reductions for recipient vs host ~4.70% and ~3.42%; both weights favor recipient in all three regions (AEW .2506497062/.1329064811, HEW .2332938251/.1153572967, SEW .3236978836/.2653862961). These plot-years reuse physical logs/sites and are not independent trials. Global full reference beats matched host and recipient across both weightings; cannot conclude local pool is the best model. Full mixture beats full region background for adult-weighted response by .1578721795877485, but reference count and composition differ, and mixture is slightly worse for taxon equal. No evidence of synergy or mechanistic interaction from this benchmark.

| Year | Taxon-equal host minus recipient logloss | Adult-weighted host minus recipient logloss |
|---|---:|---:|
| 2010 | .032381527893683426 | -.25131852798636434 |
| 2011 | .19551167768870314 | -.2085613303927536 |
| 2012 | .2807344392960358 | .09571652956012855 |
| 2013 | .370214143379501 | .40670062891997016 |
| 2014 | .2834833069706857 | .16280961097714464 |
| 2015 | .4045611412146952 | .5136003167581409 |
| 2016 | .31219215997004834 | .3532750094949364 |
| 2017 | .27463204344750913 | .2975112932451527 |

Positive favors same-plot other host; negative favors same host other plot. Taxon equal positive 8/8 years; adult weighted negative initial 2 and positive remaining 6. Temporal pattern is descriptive and calendar year/decomposition age confounded, not a newly established succession mechanism or statistically identified change point. Original authors already report decreasing host phylogenetic association during decomposition. Our distinction is out-of-combination relative prediction conditional on positive recorded assemblages and weighting. Need verify source Saproxylic field definition and categories to judge taxonomic scope. New scope sensitivity is separately declared post-outcome, prior result remains fixed. No post-hoc choice of a year, species, cutoff, penalty or outcome to strengthen pattern. No raw identifiers exported. Prior workflow retired. No eBird/TinyFish.