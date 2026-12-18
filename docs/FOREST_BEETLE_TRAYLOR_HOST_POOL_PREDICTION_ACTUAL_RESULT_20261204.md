# Actual result: recorded host pool fails to improve held-tree emergence prediction (2026-12-04)

Run [47309436318](https://github.com/zuizui0223/Structural/actions/runs/47309436318), job 144960703369 SUCCESS, input commit c47599f3cb3b3225ebafc50002b2bf6c28a26c71. Artifact 15828815242, 2703 bytes, SHA256 3c4b62790df1d1410b9098e176968178f09297b067672bfbd9b4c84ec56b4eea. Aggregate from actual logs, artifact metadata checked; fold-level archive not independently replayed. Synthetic tests passed. Source Traylor et al. 2026 doi:10.1098/rspb.2026.1825, Zenodo exact version 19206037, original CSV SHA256 fffd8951665033fa1a4930bd33650e29e5a12d709f687700f9cbcd67bcdda6a4. All four published cohort totals reproduced (356 objects, 141 occupied; 2021 100 objects, 41 occupied, 165 native and 2110 alien individuals).

## Source coverage

43 native and 25 alien North American Scolytinae classified as ambrosia beetles by original regional checklist; 42 native and 25 alien have noncolliding documented exact-binomial host repertoires, using the unchanged 2709 host-bearing accepted-ID universe. Of 23 offered tree labels, 18 had positive documented exact-name host-pool support, accounting for 296/356 objects and 125/141 occupied objects. Excluded 5 offered labels: Camphora officinarum, Eucalyptus benthamii, Firmiana simplex, Ligustrum sinense, Morus rubra. Firmiana simplex failed the genus/species parser; other exclusions lack recorded literal matching host links in this restricted roster. These are not proven ecological absences, and taxonomic synonym reconciliation could matter. 16 occupied objects excluded, of which 7 in the 2021 cohort. Actual emergent individuals include Platypodinae, which are outside the predictor roster. No exact species-level missing-link estimate possible.

## Prespecified primary: 2021 within-cohort, held tree species

34 occupied objects across 12 tree species (6 native-origin, 6 alien-origin). Base origin, log volume, log exposure months, wood type; E1 same plus log smoothed documented alien/native beetle host counts. Fixed ridge and training-only scaling; each tree equal weight, held entire tree label. Fractional alien individual share per object, not individual-independent likelihood.

| Metric | Base | Host pool added |
|---|---:|---:|
| Tree-equal log loss | .523984559205133 | .5486259741925673 |
| Tree-equal MSE | .130506899204113 | .1402817314007568 |

E0 minus E1 log loss -.02464141498743433; relative reduction -.04702698687307605 (4.703% worse); 2 improved /10 worsened /0 ties. MSE increased approximately 7.49%. Primary predictive increment NOT supported. Do not tune or try alternate feature weights on consumed outcomes. The all-study secondary has 125 occupied eligible objects, 14 occupied tree species, but at least one held-tree fold contains a study level absent in training. Status UNSUPPORTED_HELD_STUDY_LEVEL, no secondary score. This is a design/support failure, not an ecological result. No rescue after outcome.

## Interpretation
Actual deadwood use cannot be predicted more accurately in this test by adding a simple count ratio of documented host-linked species to the baseline. Potential host association counts are not local abundance, occurrence, fungal suitability, wood condition, competition or fecundity. The source does not expose individual beetle species or field block IDs. Study and host geography are broad, known host lists may share some underlying literature with study, exact-name exclusions restrict inference, and occupied-object conditioning cannot address whether colonization occurred. No population p-values, no independent island-vs-mainland validation, no general claim of failure of host identity or physiological traits. Do not use source-ineligible objects as negative host records. Previous positive island conditional resource composition and negative global-repertoire gain remain frozen and separate. Prior Hawaii two documented native-host omissions remain direct species-level evidence but are not representative.

Next species-level audit requires explicit beetle-by-offered-host emergence matrix, preferably comparable island/mainland sampling with unit IDs. Weiss et al. 2024 doi:10.1111/btp.13316 identifies a five-Ficus rearing/transplant source; Dryad DOI 10.5061/dryad.d51c5b09c could not be opened in web attempts. Supplement Table S1 described as count per host/elevation with named species and morphospecies; not acquired. No claim of access or score. Original workflow's real-data step retired; retain tests. No eBird/TinyFish.
