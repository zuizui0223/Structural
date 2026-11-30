# Forest structure × functional donor pool: new independent design (2026-11-30 JST)

## Current source decision
The 39-study PREDICTS forest result and 31-study matched sensitivity are consumed: no rescoring. They lack contemporaneous measured 3D structure and independently measured functional donor pools. LandFrag v0.2 is terminal at 29/30 independent geographies; do not relax or reopen it. The candidate Drag et al. (2022), Functional Ecology DOI 10.1111/1365-2435.14188, Dryad DOI 10.5061/dryad.f4qrfj707, describes 384 original plots in five German regions, 2007/2008/2016, ALS vertical structure, vegetation/canopy density, elevation and roughness, measured conifer share/deadwood variables and beetle occurrence/traits. Original authors already tested trait-mediated response to structure; this is PRIOR ART. Official Dryad lists Data_sites.csv, Data_traits.csv, README_sites.txt, README_traits.txt; README file_stream URLs 1828033 and 1828034 returned HTTP403 in the current public retrieval. No original data/trait rows read. No identity overlap audit with Burner/Neff/other historical networks yet. The original archive is needed; no access workaround. Published plot count is not an audited denominator. Five regions cannot yield a two-sided exact signflip p<.05; no population significance claim.

## Hypothesis (prospective candidate, NOT established)
Does observed functional donor-pool composition condition the association of vertical structural complexity with local guild diversity, beyond the additive effects of both? Not simply more species in a larger pool. Distinguish regional donor supply from target response. A positive interaction is a biological prediction, not a mathematical necessity: saturation or alternative niche filtering may yield no gain or opposite sign.

## Source admission before outcomes
1. Authenticate official four files, license/version, hash, exact author field meanings, unique physical plot/region and method/year identity, sampling and observed zero frame, independently spatially separated donor/target blocks, exact species to trait names. Do not substitute inferred region or treat a missing trait as a new guild. Reject overlapping donor/target physical plots. Quantify parent-study overlap with previous German sources before calling it independent.
2. Fixed primary trait axis: author canopy niche categories, not morphology/host/decay alternatives selected after outcomes. Fixed structure variable: author's ALS vertical structure definition (not canopy height or percent forest cover). Confirm contemporaneity and direction in original codebook; STOP if ambiguous. Baseline controls: source elevation, conifer share, canopy density, deadwood amount, deadwood richness, deadwood structure, and source year/method where compatible; freeze exact encoding after metadata audit but before target outcome access. No invented columns.
3. Split each original region by documented physical spatial block using a fixed metadata-only rule, donor blocks vs target blocks. Minimum ten physically distinct donor and ten target plots per region, minimum five admitted regions. If only region labels with no verified spatial block identity exist, STOP rather than call random rows spatially independent. Same-method effort and time compatibility required. Donor trait coverage >=80% of observed taxa and target trait coverage >=80% independently; require >=2 trait-known detected species per target. Report attrition, never code missing or unsampled as zero. Fix donor counts by metadata-only choice (ten plots per region) before outcomes; if trait coverage fails report STOP, no postoutcome substitution.
4. Define observed donor functional balance P = 1-sum_g p_g^2 with p_g the mean across donor plots of the relative frequency of distinct detected trait-known species of guild g. Distinct species per plot, not capture abundance; this is a sampled donor proxy, NOT total regional functional richness. Target y = 1-sum_g n_g(n_g-1)/[n(n-1)] (probability two distinct detected species belong to different guilds). Trait-defined target guild diversity is independent of donor calculation; report taxon richness and missingness separately. Avoid false diversity gains driven by target-derived pool or changing sample coverage.

## Model and evaluation
E0: local measured vertical structure S + independent donor P + prespecified controls. E1: E0 + one S×P term. Fixed region-equal ridge regression with train-only scaling and fixed lambda=1, no tuning. Leave one entire region's target plots out; donor P from that region can be available as an explicit prediction input; never fit on its target outcomes. Region-equal MSE improvement E0-E1 is the primary transport diagnostic; report all region signs and direction of interaction in a later locked source adapter (this initial core does not expose coefficients). Improvement alone does NOT show positive interaction, mechanism, or causality. Report a negative signed interaction as counter-hypothesis even with predictive gain. Study has five regions within one country, exploratory only, not global evidence. Source adapter and full protocol freeze required before scoring. This is not a PREDICTS reanalysis and does not alter PR #469 or other frozen responses.

## Executed synthetic unit checks
The core below was executed in JS on deterministic continuous synthetic response fixtures (not simulated population inference or real observations). The lambda=.01 test fixture deliberately differs from fixed empirical lambda=1 to check known truth; no empirical tuning. No original biological response read. Results:
```json
{
  "tests_passed": [
    "guild diversity known truth",
    "positive interaction",
    "additive null",
    "held-region target-response leakage"
  ],
  "positive": {
    "regions": 12,
    "m0": 0.0019579455210649074,
    "m1": 7.347106800996101e-8,
    "gain": 0.001957872049996897,
    "positive": 12
  },
  "null": {
    "regions": 12,
    "m0": 5.277581618764191e-10,
    "m1": 8.220038401500048e-10,
    "gain": -2.9424567827358574e-10,
    "positive": 5
  }
}
```
Four checks: exact guild metrics, known positive interaction, additive null, held-region target-outcome perturbation leaves its predictions unchanged. Source harmonization/coverage/metadata split not implemented until codebook is available; this is a generic scorer, not a completed empirical model.
