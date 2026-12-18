# Recorded novel visits and modeled access in deforested EPHI sites

[Locked plan](FOREST_EPHI_TRANSFER_PLAN_20261218.md) · [Run](https://github.com/zuizui0223/Structural/actions/runs/50252494721) · [Site receipt](../analysis/forest_macro_global/results/ephi_transfer_20261218.json)

**NOT_SUPPORTED** under the locked joint-win rule. All seven target sites were in Ecuador. Across 40 later campaigns, 932 candidate campaign–bird–plant rows had complete traits (118 missing), including 72 detections. Forest-only training used 137 positives in 1,694 rows from 29 sites. The three deterministic rankings each selected 89 of 604 site-specific pairs. Selection used concurrent counts and effort. All seven ranking hashes match the pre-label log.

| Ranking | Detected campaign pairs selected | Mean gain, pp of demand | % of all-detected gain |
| --- | ---: | ---: | ---: |
| P | 34 | 0.743 | 48.4 |
| D | 9 | 0.995 | 64.8 |
| PD | 16 | 1.241 | 80.8 |
| Random (999/site) | — | 0.296 | 19.3 |
| All eligible detections, unconstrained | 72 | 1.536 | 100 |

Gains are maximum-flow increments over historical links with only campaign-specific eligible detections added. Percentages are ratios of site means. PD and D shared 67 of 89 selections. PD beat both P and D at sites 1 and 3 only (required 5). It tied at least one of them at the remaining five. Site 7 had six detections and zero gain even without the budget constraint. PD exceeded random at six sites and tied at one.

Post hoc check: dropping each site in turn, the smallest PD advantage was +0.351 pp vs P, +0.132 vs D and +0.811 vs random. This does not change the locked decision. More detections need not resolve supply bottlenecks. The observed increment is small in absolute terms and conditional on detection, historic network persistence and flower-based supply. No measured intake, habitat effect, or independent geographic replication. Retain the original forest result. A distinct region with repeated effort-matched observations would be required to test generality.
