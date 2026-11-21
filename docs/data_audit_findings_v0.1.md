# Paper 5 data audit findings v0.1 (21 Nov 2026)

All numbers come from Paper 5's own code (src/p5, label map v0.1) run on the raw PhysioNet archives. No Paper 1 manifest was used. Runs: P5-20261121-001 (PTB-XL), -004 (Chapman headers), -005 (Chapman duplicates). Runs -002 and -003 failed on a bug (ambiguous RECORDS file name in the Chapman zip) and produced no outputs; the fix is in the deviations log.

## PTB-XL 1.0.3 (run -001)
- 21,799 records, 18,869 patients; patients in more than one fold: 0 (patient-level folds are intact). Split: folds 1-8 train, 9 validation, 10 test.
- Five-class labels (single class only): SR 16,746; AFIB 1,514; SA 767; SB 634; ST 826. 5 records carry more than one class; 1,307 (6.0%) carry none of the five (769 have no rhythm statement at all; the rest carry only other rhythm codes such as PACE 294, BIGU 82, SVARR 157, AFLT 73).
- Test fold (fold 10): SR 1,673; AFIB 152; ST 82; SA 76; SB 64; multi 1; none 150.
- Age outside 0-120 in 293 records (counted, not altered). Sex: 10,445 F, 11,354 M. No missing age or sex.

## Chapman-Shaoxing/Ningbo 1.0.0 (runs -004, -005)
- 45,152 records; 94 distinct SNOMED codes (matches the register); no patient IDs; age missing 55; sex Unknown 22.
- Exact duplicate signals (SHA-256 of the 12 x 5000 int16 array): 87 pairs, 174 records, 43 pairs with conflicting Dx code sets, 12 pairs with conflicting five-class label. This reproduces the earlier count from another code base.
- Five-class counts after dropping both copies of every duplicate pair (44,978 records remain): SB 15,823; SR 7,880; ST 7,233; AFIB 1,764; SA 1,626 = 34,326 single-class records. 927 records (2.1%) carry more than one of the five classes (SB+SA 709, SR+SA 208, ST+SA 10, SR+SB 6). 9,725 (21.6%) carry none.
- Atrial flutter code 164890007 appears in 8,060 records (17.9%). Only 32 of them also carry one of the five classes. This count is high and is UNVERIFIED against the dataset paper and the header acronyms; treat as a possible labelling issue until checked.

## Consequences for the design
1. Prevalence shift is extreme: SR is 76.8% of PTB-XL labelled records but about 23% of Chapman's single-class records; SB is 3% vs 46%. The registered prevalence-resampling sensitivity analysis is essential, and per-class results must be shown.
2. Closed-set scope removes 31.6% of Chapman records (multi plus none, before dedup the same order). The excluded records are mostly other rhythms (flutter etc.), which is exactly what a deployed model would meet. Add a pre-registered secondary analysis: do the rules abstain more on excluded other-rhythm records (flutter, others) than on in-scope records? Keep it secondary and state that it is not a validated out-of-distribution detector.
3. PTB-XL test fold has only 64 SB and 76 SA; subgroup analyses by age and sex will have fewer than 50 positives for several class-by-subgroup cells and must be flagged unreliable per the protocol. External (Chapman) subgroups are well powered.
4. PTB-XL ages above 89 are top-coded; define the age bands before freeze (propose <40, 40-64, 65-89, 90+ merged/flagged) and do not use age as a continuous covariate without handling this.
5. Duplicate removal changes the Chapman SR/SB/ST/AFIB counts by under 0.3%; run it as the primary and report the no-dedup sensitivity analysis.
