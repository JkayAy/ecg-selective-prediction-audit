# Paper 5: pre-registration note v0.4 (DRAFT, NOT FROZEN)

Drafted 20 Nov 2026; v0.2 (real-data label and duplicate audit); v0.3 after a first independent hostile review; v0.4 after a second review (all 21 Nov 2026), which found H2 not well posed (rules on one score are points on one risk-coverage curve and sit at different coverages), selection bias in the anticipated values, hypothesis tests that ignored their margins, an ill-defined bootstrap, and gaps in the threshold-rule specification. Author: Ayodele Kolawole. Items in [BRACKETS] need the author's decision before freezing; items marked CHECK must be resolved before freezing. No model has been trained and no prediction exists on any data. **Disclosure of pre-freeze inspection:** the label map, duplicate removal, the closed-set restriction, the age bands and S3 were informed by label counts, headers, signal hashes and a crude heart-rate check on both datasets, including the external one (Chapman). No model output on any data has been seen.

## 1. Working title

Does an abstention rule fixed on PTB-XL still hold on Chapman-Shaoxing/Ningbo? A comparison of source-frozen abstention rules by coverage, selective risk and who is abstained on (provisional).

## 2. Research question, position and hypotheses

**Question.** If a selective ECG classifier's abstention rule is fixed on PTB-XL data, does it still deliver its anticipated coverage and error rate on independent external ECG data? Which rule transfers best? Who is abstained on by age and sex?

**Position against prior work.** Coverage guarantees and rejection rates are already reported to degrade from PTB-XL to Chapman-Shaoxing (Abbasi et al., Heart Rhythm 2026, DOI 10.1016/j.hrthm.2026.10.064; El Allam and Hamlich, Physiol Meas 2026, DOI 10.1088/1361-6579/aeb3c6; abstracts read, full texts CHECK before freeze). Both also report recalibration with small labelled samples or sex gaps in part. Paper 5 does not claim these findings. Its contribution is a head-to-head comparison of rules frozen on the source by realised coverage and selective risk for a five-class rhythm task, with matched-coverage regret and an audit of who is abstained on by age and sex. Paper wording: "to our knowledge", never "first". This is one source-target pair; generality is not claimed.

**Definitions.** Selective risk = P(misclassified | accepted) at a fixed threshold (population quantity; samples estimate it); coverage = P(accepted). Each rule produces one frozen threshold on the primary score. Reference values come from PTB-XL fold 10 (internal test), which is not used to choose anything: it is the unbiased in-distribution reference. Transfer gaps: delta_cov = Chapman coverage minus fold-10 coverage; delta_risk = Chapman selective risk minus fold-10 selective risk. Selection gap (descriptive) = fold-10 value minus fold-9 value, which isolates the optimism from choosing thresholds on fold 9. For rules (b) and (c) the target violation is V = Chapman selective risk minus alpha. Realised coverage is always shown next to every risk figure, and the paper states that all rules are points on one risk-coverage curve of one score, so rules are never ranked on risk alone.

**H1 (confirmatory replication, not a novelty claim).** For rule (a), delta_cov is below -5 percentage points: the upper limit of the one-sided 97.5% interval for delta_cov is below -5. [Margin X = 5; earlier studies report 14 to 40 points. Author to confirm.]

**H2 (primary; AUTHOR DECISION on framing, recommended default below).** The error guarantee of rule (c) does not hold on the external set: the lower limit of the one-sided 97.5% interval for V(c) is above +2 percentage points. [Margin Y = 2. Simulation before freeze must confirm the interval half-width: fold-10 and fold-9 noise (about 2,000 records each, roughly 1,500 accepted) contributes about 1.1 points and Chapman about 0.3, so the combined half-width for delta_risk is about 1.2 points, and a 2-point margin is the smallest workable.] The comparison of (c) with (b) (V(b) minus V(c)) is secondary, because with about 2,000 fold-9 records the two thresholds are expected to be close; if they are, this is reported. Rule (a) is descriptive for risk because it has no risk target. H1 and H2 are the only confirmatory tests; each uses a one-sided 97.5% bound, which keeps the family-wise error at or below 2.5% for the pair (Bonferroni, simpler than Holm and no less valid).

**H3 (descriptive).** Abstention rates by age band and sex on the external set and on PTB-XL test, class-standardised so that class mix does not drive differences. Age bands (fixed): under 40, 40 to 64, 65 to 89, 90 and over (PTB-XL ages above 89 are top-coded; 293 records have a value outside 0 to 120 and go in the 90-and-over band). No hypothesis test; differences with CIs, a minimum detectable difference stated per cell, and Benjamini-Hochberg FDR if p-values are shown. Cells with fewer than 50 positives are flagged unreliable. PTB-XL test has only 64 SB and 76 SA records, so those cells will mostly be unreliable; the external set is well powered.

**S1 (secondary, descriptive).** Abstention rate on Chapman records whose only rhythm labels fall outside the five classes (8,012 of 9,725 unscored records carry the atrial flutter code 164890007), compared with in-scope records. Descriptive; no out-of-distribution detector claim.

**S2 (secondary, exploratory).** Small-label recalibration: refit rule (b) with n = 100, 250, 500 randomly drawn labelled external records (200 repeats), evaluated on the remaining records. Compared with the published ~50-label recalibration result.

**S3 (secondary tasks, label-construct robustness).** (i) Three-class task: regular sinus (SR+SB+ST) vs SA vs AFIB; (ii) AFIB vs rest. Reported because SR, SB and ST are rate-threshold categories and labelling practice may differ between datasets (see section 5).

## 3. NHS problem addressed

[VERIFIED SOURCE REQUIRED; AUTHOR DECISION on the exact statement.] Candidate framing: a selective ECG tool that says "not sure, refer to a clinician" fits human-in-the-loop use, but a trust needs to know whether the stated abstention rate and error rate hold on its own patients, and what referral workload abstention creates (referrals per 1,000 ECGs at each rule's realised external coverage; this is reported as workload, with no NHS figures unless sourced). No NHS statistic or policy is cited unless verified and recorded. Local validation on the deploying trust's own data is required. Nothing here is a diagnostic claim.

## 4. Datasets (registers/dataset_register.csv)

| Role | Dataset | Status |
| --- | --- | --- |
| Training, tuning, rule fitting, internal test | PTB-XL v1.0.3 | CC BY 4.0 (PhysioNet page, archive LICENSE) |
| Primary external, five-class rhythm task | Chapman-Shaoxing/Ningbo v1.0.0 | CC BY 4.0; multi-site; no patient IDs |
| Optional second external | CPSC2018 (UNVERIFIED) or Georgia (as used by Abbasi et al.; licence and labels UNVERIFIED) | [AUTHOR DECISION: CPSC2018 lacks SB, ST and SA classes, so it cannot replicate a five-class task; if used it covers SR and AFIB only. Georgia is a candidate. If neither is verified by about 4 Dec 2026, one external set is a stated limitation.] |

Limitation: external data are from China and training data from Germany; acquisition, population and labelling practice are confounded.

## 5. Labels

Fixed in configs/label_map_v0.1.json (five classes SR, SB, ST, SA, AFIB; PTB-XL via the scp_statements rhythm flag, Chapman via SNOMED 426783006, 426177001, 427084000, 427393009, 164889003). PTB-XL likelihood values are not used for rhythm statements [CHECK: report their distribution; sensitivity analysis on human-validated records]. Atrial flutter (PTB-XL AFLT, Chapman 164890007, acronym AF) is never merged into a class.

Audit results (docs/data_audit_findings_v0.2.md, manifests/closed_set_counts.json): PTB-XL single-class records 20,487 of 21,799 (5 multi, 1,307 none; SR 81.7%, SB 3.1%, ST 4.0%, SA 3.7%, AFIB 7.4% of single-class records). Chapman after duplicate removal: 44,978 records, single-class 34,326 (SR 22.96%, SB 46.1%, ST 21.1%, SA 4.7%, AFIB 5.1%), 927 multi (2.1%), 9,725 none (21.6%); 23.7% of records are therefore not scored. Task: one label per record, closed set, risk = misclassification; records with none of the five are not scored in the primary analysis.

**Label-construct check (run P5-20261121-006, crude R-peak detector on lead II, 400 random single-class records per class per dataset, quality-filtered; src/p5/hr_check.py, manifests/hr_check_summary.json).** Measured median rate by label, Chapman / PTB-XL: SB 55.7 / 48.8 bpm (98.7% / 96.2% under 60); ST 110.7 / 109.1 (98.0% / 96.1% over 100); SR 74.4 / 68.6 (96.7% / 80.4% in 60 to 100; 1.3% / 19.3% under 60); SA 73.6 / 70.6; AFIB 91.3 / 87.0. Rate-defined labels are therefore consistent with measured rate in both datasets, so the SB 3.1% vs 46.1% difference is mainly a cohort difference and not an obvious label-construct failure. One difference remains: PTB-XL SR includes about 19% of records below 60 bpm while Chapman SR does not, so the SR/SB boundary is applied differently. This is stated as a limitation, and S3(i) (regular sinus SR+SB+ST merged) is retained as a robustness analysis and [AUTHOR DECISION: whether it becomes co-primary; recommended default: no, five-class stays primary with S3(i) reported beside it]. The detector is crude (no validation against real annotations; noisy records can read fast; irregular rhythms fail the quality filter more often), so these are consistency checks, not proof.

**Flutter-coded Chapman records (code 164890007).** Of the 8,012 unscored records carrying it, a 400-record sample has median rate 90.9 bpm (IQR 76 to 114; 36.8% over 100), close to AFIB (91.3) and unlike SR (74.4). So the code is not obviously a mislabelled sinus rhythm. It cannot be verified further without a clinician (none is available), so S1 is kept as a descriptive secondary analysis, with the wording "records carrying the dataset's atrial-flutter annotation, not independently verified", and no claim is made about flutter itself.

Reweighting sensitivity: importance weights w_y = p_PTB-XL(y) / p_Chapman(y) with a weighted bootstrap; per-class coverage and risk are always reported.

## 6. Splits and preprocessing

- PTB-XL (single-class records by role, from manifests/ptbxl_manifest.csv: train 14,347; tune 2,048; rule-fit 2,045; test 2,047; the rule-fit and test folds hold SB 64, SA 76 to 77, ST 82 to 83, AFIB 151 to 152 each, so rare-class results are descriptive only): training folds 1 to 7; tuning, early stopping and temperature scaling on fold 8; rule fitting (thresholds, anticipated coverage and risk) on fold 9 only; fold 10 is the internal test and an in-distribution sanity check of each rule. No fold is used for two purposes. Folds 9 and 10 are human-reviewed; fold 8 is not, so tuning and temperature scaling use noisier labels than rule-fitting and test, and anticipated values from fold 9 may be optimistic relative to a population with unreviewed labels; stated as a limitation. The "human-validated records only" sensitivity is therefore not run on PTB-XL (folds 9 and 10 already are); instead a training-label-noise sensitivity trains on folds 1 to 7 restricted to human-validated records. Splits saved as hashed files. Each patient is in one fold (verified, run -001).
- Preprocessing fitted on training folds only. External data are never used for training, tuning, early stopping, calibration or threshold selection (oracle and S2 are the labelled exceptions, reported separately).
- Chapman: both copies of every identical-signal pair removed (run -005: 87 pairs, 174 records; 43 pairs conflict in Dx sets, 12 in the five-class label, a sign of label noise). No patient IDs; repeat recordings exist; byte-different near-duplicates are not detected and remain a limitation.
- Missing data: PTB-XL has no missing age or sex; its 293 ages outside 0 to 120 all have the value 300 (verified: the top-coded 90-and-over code) and go in the 90-and-over band. Chapman has 55 missing ages and 22 unknown sexes: kept in all overall analyses, excluded from the subgroup analysis for the missing variable, counts reported.
- Chapman repeat recordings of the same patient may exist (UNVERIFIED: the dataset documentation was not checked; the 87 identical-signal pairs show that duplicated content exists). Treat records as possibly clustered (see section 8).
- Leakage checks before training (protocol section 4) as in the evaluation protocol.

## 7. Model, score, rules (primary configuration pinned)

- One lightweight 1D CNN, 5 seeds (never fewer than 3). The classifier is the 5-seed ensemble (mean of softmax probabilities), temperature scaling on fold 8. Primary score: maximum of the ensemble mean probability. Secondary scores (reported, not used for H1 and H2): single-model MSP; ensemble mutual information (entropy of the mean minus mean entropy of members). Temperature scaling on/off is a sensitivity analysis.
- Baseline (registered): same classifier without abstention. Literature comparator: source-percentile confidence rejection.
- Architecture, tuning: one 1D CNN architecture family fixed before training (residual blocks, 12 leads, 100 Hz input, global pooling); hyperparameter search limited to learning rate, weight decay and width, 20 random configurations, same budget for every variant, selected on fold-8 log-loss; temperature scaling fitted on the fold-8 logits of the ensemble mean (one scalar), not per member. [Exact architecture to be written into the configs file and hashed before the first run.]
- Rules, all fitted on PTB-XL fold 9 only, one threshold each on the primary score, using one threshold grid fixed now: tau in {0.99, 0.98, ..., 0.40} (60 values), ordered strict to loose. (a) source-percentile: the threshold that rejects the 10% lowest-score records of fold 9 (anticipated coverage 90%). (b) empirical target-risk: moving from strict to loose, stop at the first grid threshold whose fold-9 selective risk exceeds alpha = 5% and use the previous one (no choice among noisy points after the first failure). (c) upper-bound rule: the same strict-to-loose sequence with a one-sided 90% Clopper-Pearson upper bound on selective risk computed on fold 9; stop at the first grid threshold whose bound exceeds alpha and use the previous one. Both (b) and (c) require the strictest grid threshold to leave at least 100 accepted fold-9 records and to pass; otherwise the rule accepts nothing and this is reported. Stated guarantee for (c): if fold-9 records and future records are exchangeable draws, then with probability at least 0.90 over fold 9 the population selective risk P(error | accepted) at the chosen threshold is at most alpha. Fixed-sequence testing makes this valid without multiplicity correction. It is not a guarantee on Chapman: the external set is a stress test outside the assumption, and fold 10 is the in-distribution check. Conformal risk control is not used because selective risk is a ratio and not a bounded expected loss of the kind that method controls.
- Fallback: if alpha = 5% is not attainable (strictest threshold fails), alpha is replaced by half the fold-8 no-abstention error (fold 8, not fold 9, so the guarantee is not voided) and this is logged before any external result is viewed. Sensitivity: q = 20%, alpha = 2%.

## 8. Metrics

- **Primary:** the transfer gaps delta_cov and delta_risk per rule on Chapman, with 95% CIs, and the H2 contrast.
- **Secondary:** AUGRC (normalised by the no-abstention error of each dataset) and AURC, used only to compare scores and calibration settings, since rules on one score share an AUGRC; per-class coverage and risk; risk-coverage curves; abstention rates by subgroup (H3); referral workload per 1,000 ECGs.
- Discrimination without abstention: AUROC and AUPRC per class. Calibration: 15-bin reliability diagram, ECE, Brier, slope and intercept.
- Uncertainty: the primary ensemble is treated as fixed. Bootstrap, 2,000 replicates, in each replicate resample fold 9, fold 10 and Chapman independently (PTB-XL by patient; Chapman by record), refit every rule on the resampled fold 9, and recompute the gaps. Seed variation: train a second disjoint 5-seed ensemble, repeat the pipeline, and report the difference between the two ensembles' results as the training-variance estimate. Chapman has no patient IDs and repeat recordings may exist, so the record bootstrap may understate uncertainty; a cluster sensitivity assumes Chapman clusters of size 2 and recomputes the intervals (the factor is a bound, not an estimate). Intervals are percentile intervals; one-sided 97.5% bounds for confirmatory tests. Before freezing, a simulation with the real fold sizes and a plausible error rate confirms the interval half-widths.
- Confirmatory tests: H1, H2 only, one-sided 97.5% bounds (Bonferroni). Everything else is labelled exploratory and every comparison made is listed.

## 9. Success criteria

H1 and H2 as in section 2. If H1 fails, the paper reports transfer without coverage loss. If H2 fails, the paper reports that the rules transfer no differently. The framing may change, the claims may not.

## 10. Planned analyses and what would change the plan

Sensitivity (all reported next to the primary result): importance-weighted H1 and H2 (weights re-estimated inside each bootstrap replicate); a Chapman multi-class analysis in which a prediction counts as correct if it is in the record's label set (917 of the 927 multi-class records are SA with SR, SB or ST, so SA may act as a modifier in Chapman but is a standalone class in PTB-XL); a decomposition of Chapman errors into rate-boundary confusions (SR/SB/ST) and other errors, given that PTB-XL SR includes 19% of records under 60 bpm; SR handling; with and without temperature scaling; with and without duplicate removal (dedup lowers the SR record count by 0.4% and AFIB by 0.9%; class prevalences move by under 0.1 point); importance-weighted Chapman; single-label restriction; human-validated PTB-XL records only; S3 three-class task. Labels with too few positives externally are dropped and reported. Any change after freezing goes in prereg/deviations_log.md with date and reason before affected results are used.

## 11. Reporting and deliverables

TRIPOD+AI checklist (current version checked before citing), PROBAST+AI risk-of-bias note, CLAIM stated as not applicable, model card, calibration and subgroup tables, dataset licence and commercial-use record, failure-mode list with detection, containerised reproducible pipeline, data and code availability, AI-use disclosure per venue policy. [AUTHOR DECISION: register this note publicly with a timestamp (for example OSF) at freeze.] Positioned as research and decision-support evidence, not a diagnostic.

## 12. Target venues

[TWO VENUES TO BE CHOSEN after checking scope, indexing, fees, review times and preprint policy on each venue's own pages. Not yet checked.]

## 13. Timeline

CHECKs (the heart-rate and flutter checks are done; remaining: full-text reads of the two closest papers, PTB-XL likelihood distribution) and second-external-set decision by about 4 Dec 2026; freeze after the author approves; experiments Dec 2026 to Jan 2027; draft Feb 2027; hostile review early Mar 2027; submit by 31 Mar only if no unresolved major objection.
