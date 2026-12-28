# Paper 5 data audit findings v0.2 (21 Nov 2026, corrected after review)

All numbers come from Paper 5's own code (src/p5, label map v0.1) run on the raw PhysioNet archives. No Paper 1 manifest was used. Runs: P5-20261121-001 (PTB-XL), -004 (Chapman headers), -005 (Chapman duplicates). Runs -002 and -003 failed on a bug (ambiguous RECORDS file name in the Chapman zip) and produced no outputs; the fix is in the deviations log.

## PTB-XL 1.0.3 (run -001)
- 21,799 records, 18,869 patients; patients in more than one fold: 0 (patient-level folds are intact). Fold roles (pre-registration v0.4 onwards; run P5-20261122-001): folds 1-7 train, 8 tune, 9 rule-fit, 10 test. The first audit run used folds 1-8 train, 9 validation, 10 test (superseded).
- Five-class labels (single class only): SR 16,746; AFIB 1,514; SA 767; SB 634; ST 826. 5 records carry more than one class; 1,307 (6.0%) carry none of the five (769 have no rhythm statement at all; the rest carry only other rhythm codes such as PACE 294, BIGU 82, SVARR 157, AFLT 73).
- Test fold (fold 10): SR 1,673; AFIB 152; ST 82; SA 76; SB 64; multi 1; none 150.
- Age outside 0-120 in 293 records (counted, not altered). Sex: 10,445 F, 11,354 M. No missing age or sex.

## Chapman-Shaoxing/Ningbo 1.0.0 (runs -004, -005)
- 45,152 records; 94 distinct SNOMED codes (matches the register); no patient IDs; age missing 55; sex Unknown 22.
- Exact duplicate signals (SHA-256 of the 12 x 5000 int16 array): 87 pairs, 174 records, 43 pairs with conflicting Dx code sets, 12 pairs with conflicting five-class label. This reproduces the earlier count from another code base.
- Five-class counts after dropping both copies of every duplicate pair (44,978 records remain; derived by src/p5/derive_counts.py from the logged manifests, manifests/closed_set_counts.json): SB 15,823; SR 7,880; ST 7,233; AFIB 1,764; SA 1,626 = 34,326 single-class records. 927 records (2.1%) carry more than one of the five classes (pair counts SB+SA 709, SR+SA 208, ST+SA 10, SR+SB 6 sum to 933, more than 927 because a few records carry three classes). 9,725 (21.6%) carry none.
- Atrial flutter code 164890007 appears in 8,060 records (17.9%). Only 32 of them also carry one of the five classes. This count is high and is UNVERIFIED against the dataset paper and the header acronyms; treat as a possible labelling issue until checked.

## Consequences for the design
1. Prevalence shift is extreme among single-class records: SR is 81.7% in PTB-XL vs 23.0% in Chapman; SB is 3.1% vs 46.1%. This may be label-construct shift (rate-threshold categories), not only prevalence; see the heart-rate check. The registered prevalence-resampling sensitivity analysis is essential, and per-class results must be shown.
2. Closed-set scope leaves 23.7% of Chapman records unscored (927 multi plus 9,725 none = 10,652 of 44,978 after dedup; 8,012 of the 9,725 none are flutter-coded; flutter reconciliation: 8,060 coded in the dataset, 32 with one of the five classes, 16 in removed duplicate pairs). An earlier version of this note said 31.6%; that was an arithmetic error. The excluded records are mostly other rhythms (flutter etc.), which is exactly what a deployed model would meet. Add a pre-registered secondary analysis: do the rules abstain more on excluded other-rhythm records (flutter, others) than on in-scope records? Keep it secondary and state that it is not a validated out-of-distribution detector.
3. PTB-XL test fold has only 64 SB and 76 SA; subgroup analyses by age and sex will have fewer than 50 positives for several class-by-subgroup cells and must be flagged unreliable per the protocol. External (Chapman) subgroups are well powered.
4. PTB-XL ages above 89 are top-coded; define the age bands before freeze (propose <40, 40-64, 65-89, 90+ merged/flagged) and do not use age as a continuous covariate without handling this.
5. Duplicate removal changes Chapman SR by 0.4% and AFIB by 0.9% (SB, ST by under 0.2%); run it as the primary and report the no-dedup sensitivity analysis.

## Heart-rate consistency check (run P5-20261121-006)
Crude lead-II R-peak detector, 400 random single-class records per class and dataset. Median bpm Chapman / PTB-XL: SB 55.7 / 48.8; SR 74.4 / 68.6; ST 110.7 / 109.1; SA 73.6 / 70.6; AFIB 91.3 / 87.0. Rate labels agree with measured rate in both datasets (SB under 60 in 96 to 99%, ST over 100 in 96 to 98%). PTB-XL SR has 19.3% under 60 bpm vs 1.3% in Chapman, so the SR/SB boundary is applied differently. Flutter-coded Chapman records (sample of 400) have median 90.9 bpm, close to AFIB, so the code is not obviously a mislabelled sinus rhythm; not verifiable further without a clinician. Detector limits: no validation against annotations; noise can read as fast; irregular rhythms fail quality filtering more often.


## Addendum 22 Nov 2026
- PTB-XL: all 293 records with age outside 0 to 120 have the value 300 (checked against the manifest), the dataset's top-coded 90-and-over code; they are placed in the 90-and-over band.
- PTB-XL fold 9 (rule-fit) single-class records: 2,045 records from 1,833 patients; fold 10: 2,047 records from 1,782 patients.
