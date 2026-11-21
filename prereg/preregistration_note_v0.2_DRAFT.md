# Paper 5: pre-registration note v0.2 (DRAFT, NOT FROZEN)

Date drafted: 20 Nov 2026; revised 21 Nov 2026 after the real-data label and duplicate audit (docs/data_audit_findings_v0.1.md) and an independent literature check (docs/novelty_summary.md). Author: Ayodele Kolawole. Items in [BRACKETS] still need the author's decision before freezing. No model has been trained and no prediction exists on any data. The audit used labels, headers and signal hashes only.

## 1. Working title

Does an abstention rule fixed on PTB-XL still hold on Chapman-Shaoxing/Ningbo? A comparison of source-frozen abstention rules by coverage, selective risk and who is abstained on (provisional).

## 2. Research question and hypotheses

**Question.** If a selective ECG classifier's abstention rule is fixed on PTB-XL validation data, does it still deliver its intended coverage and error rate on independent external ECG data? Which rule transfers best? Are abstention rates different by age band and sex?

**Position against prior work.** Coverage guarantees and rejection rates are already reported to degrade from PTB-XL to Chapman-Shaoxing (Abbasi et al., Heart Rhythm 2026, DOI 10.1016/j.hrthm.2026.10.064; El Allam and Hamlich, Physiol Meas 2026, DOI 10.1088/1361-6579/aeb3c6; both read at abstract level only, full texts to be read before freeze). Paper 5 therefore does not claim that finding. Its contribution is a head-to-head comparison of rules frozen on the source (source-percentile, target-risk, conformal risk control, oracle) by realised coverage, realised selective risk and AUGRC for a five-class rhythm task, plus an audit of who is abstained on by age and sex. Wording in the paper: "to our knowledge", never "first".

**H1 (confirmatory replication, not a novelty claim).** A source-percentile rule (reject the q% most uncertain PTB-XL validation records) yields realised external coverage below its nominal (1 - q) on the primary external set.

**H2 (primary).** Among rules deployable without external labels, conformal risk control (rule c) [author to confirm; rule b is then secondary] has smaller absolute difference between realised external selective risk and its source-validation target than the source-percentile rule, at the pre-specified nominal level.

**H3 (exploratory unless subgroup sizes allow).** Abstention rates differ between age bands and between sexes on the external set at the frozen thresholds, and the same holds on PTB-XL test. Age bands (fixed now): under 40, 40 to 64, 65 to 89, 90 and over (PTB-XL ages above 89 are top-coded, 293 records have a value outside 0 to 120; they are set to the 90 and over band). Subgroup cells with fewer than 50 positive cases are flagged unreliable and no conclusion is drawn from them. On the PTB-XL test fold SB has 64 and SA 76 records in total, so class-by-subgroup cells for these classes will mostly be unreliable; the external set is well powered.

**S1 (secondary, descriptive).** Do the frozen rules abstain more on records the model was not trained to recognise (Chapman records whose only rhythm labels are outside the five classes, notably atrial flutter, 8,060 records carry that code) than on in-scope records? Reported as abstention rate with CI. Not a validated out-of-distribution detector and no such claim is made.

**S2 (secondary comparator, answers the closest prior work).** Small-label recalibration: refit rule (b) using n = 100, 250 and 500 labelled external records drawn at random, 200 repeats, evaluated on the remaining external records. Shows how much local labelling restores the target risk. Exploratory.

An oracle rule (threshold tuned on external labels) is reported only as a non-deployable upper bound, after every deployable rule is frozen.

## 3. NHS problem addressed

[VERIFIED SOURCE REQUIRED.] Candidate framing: a selective ECG tool that says "not sure, refer to a clinician" fits human-in-the-loop use, but a trust needs to know whether the stated abstention rate holds on its own patients. No NHS statistic or policy is to be cited unless verified from a source recorded in the project. Local validation on the deploying trust's own data is required.

## 4. Datasets (see registers/dataset_register.csv)

| Role | Dataset | Status |
| --- | --- | --- |
| Training, validation, internal test | PTB-XL v1.0.3 | Open access, CC BY 4.0 per PhysioNet page |
| Primary external (author decision 21 Nov 2026), five-class rhythm task | Chapman-Shaoxing/Ningbo v1.0.0 | Open access, CC BY 4.0 per PhysioNet page and archive LICENSE.txt; multi-site; no patient IDs |
| Secondary external, conditional replication on overlapping classes | CPSC2018 | UNVERIFIED: source, version, licence, patient IDs. Verify by about 4 Dec 2026; if it fails, drop it and state the single external set as a limitation |

Limitation to state: the external set (and CPSC2018 if included) is from China and the training set is German; shifts in acquisition, population and label practice are confounded and cannot be separated.

## 5. Labels

The label set is fixed in configs/label_map_v0.1.json (five classes: SR, SB (SBRAD), ST (STACH), SA (SARRH), AFIB; PTB-XL via the scp_statements rhythm flag, Chapman via SNOMED 426783006, 426177001, 427084000, 427393009, 164889003). Atrial flutter (PTB-XL AFLT; Chapman 164890007, acronym AF) is never merged into a class. Draft rationale: docs/label_mapping_draft_v0.1.md. A PTB-XL to CPSC2018 table (precedent: nine classes NSR, AF, I-AVB, LBBB, RBBB, PAC, VEB, STD, STE in prior published work) CANNOT be built yet: CPSC2018 is not among the local files and its source, licence and labels are unverified. [Label table to be reviewed by the author and frozen with this note.] NSR definition differs across sources (PTB-XL merges NORM and SR) and the chosen handling is fixed here and reported with a sensitivity analysis. Task formulation (author decision 21 Nov 2026, subject to a co-occurrence check): one rhythm label per record, abstention on the whole record, selective risk defined as misclassification of that label. If many records carry more than one of the five rhythm labels, restrict to single-label records and report how many were dropped and their characteristics. Checked on the raw archives (runs P5-20261121-001, -004): PTB-XL has 5 multi-class records of 21,799 and 1,307 with none of the five; Chapman has 927 multi (2.1%, mostly SB+SA 709 and SR+SA 208) and 9,725 with none after duplicate removal (21.6%). Decision: restrict to single-class records, which is a closed-set evaluation; records with none of the five are not scored in the primary analysis and are used only for S1. Class prevalence differs sharply (SR 76.8% of PTB-XL labelled records, about 23% of Chapman single-class records; SB 3% vs 46%), so results are reported per class and with the prevalence-resampling sensitivity analysis.

## 6. Splits and preprocessing

- PTB-XL: official stratified folds (training 1 to 8, validation 9, test 10; each patient in one fold per the PhysioNet page). Folds 9 and 10 are human-reviewed. Splits saved as hashed files.
- Preprocessing (filtering, resampling, normalisation statistics) fitted on the training split only.
- External data are never used for training, tuning, early stopping, calibration or threshold selection (the oracle analysis is the only exception, labelled non-deployable).
- Leakage checks before any training (protocol section 4): no patient in two PTB-XL folds; near-duplicate check within and across datasets; site or device shortcut check; no label information in file names or metadata used as input.
- Chapman: both copies of every identical-ECG pair removed (Paper 5's own run P5-20261121-005 found 87 pairs, 174 records, 0.4%; 43 pairs have conflicting Dx sets and 12 conflicting five-class labels); no patient IDs, so treated as higher risk. Near-duplicates that are not byte-identical are not detected by this check and remain a stated limitation.
- CPSC2018: patient identifiers [UNVERIFIED].

## 7. Model, baselines, rules

- One lightweight 1D CNN. 5 seeds (never fewer than 3). Hyperparameters tuned on PTB-XL validation only, same budget for every variant.
- Baseline (registered): the same model without abstention. Comparator from prior work: confidence-based abstention with a source-percentile threshold.
- Scores: maximum softmax probability (single model); ensemble variance over the 5 seeds.
- Rules compared (all fitted on PTB-XL validation only): (a) source-percentile (reject q%); (b) target-risk rule (choose the loosest threshold whose validation selective risk is at or below a target); (c) conformal risk control at the same target. Nominal levels, fixed here: rule (a) q = 10% rejection (the level used in earlier ECG work, for comparability); rules (b) and (c) selective-risk target alpha = 5% with CRC confidence 90%. If alpha = 5% cannot be met at 30% coverage or more on PTB-XL validation, alpha is replaced by half the validation no-abstention error, and this is recorded in the deviations log before any external result is looked at. Sensitivity: q = 20%, alpha = 2%.
- Recalibration (temperature scaling) fitted on validation only; reported with and without.

## 8. Metrics

- **Primary:** AUGRC (area under the generalised risk-coverage curve) on each external set, with 95% CI.
- **Secondary:** realised coverage and realised selective risk at each frozen threshold, with the signed gap from nominal; coverage at a fixed risk level; AURC (reported for comparison with earlier work, with the known limitation of AURC noted); risk-coverage curves.
- Discrimination without abstention: AUROC per label and macro average, AUPRC for rare labels.
- Calibration: reliability diagram (15 equal-width bins), ECE, Brier score, calibration slope and intercept.
- Subgroups: age band and sex (from headers where available). Show subgroup size and positives; flag fewer than 50 positives as unreliable; report gaps with CIs.
- Uncertainty: patient-level bootstrap, 2,000 resamples, 95% percentile intervals; paired bootstrap for comparing rules on the same resamples; seed-to-seed variation reported separately. Where no patient ID exists (Chapman), state that the bootstrap resamples records and that dependence between records of one patient may understate uncertainty.
- Primary comparisons: H1 and H2 only. Everything else is labelled exploratory. All comparisons made are listed.

## 9. Success criteria (SET BEFORE ANY EXPERIMENT)

H1 is supported if realised external coverage of rule (a) is below nominal by at least 5 percentage points with the 95% CI excluding 0. [Proposed X = 5; author to confirm.]
H2 is supported if the absolute gap between realised external selective risk and alpha is smaller for rule (c) than for rule (a) by at least 2 percentage points, with the paired-bootstrap 95% interval of the difference excluding 0. Both rules are compared at their own nominal levels, and also at matched realised coverage to avoid comparing rules that abstain different amounts. [Proposed Y = 2; author to confirm.]
If neither is met, the paper reports the result as such; the framing changes, the claim does not.

## 10. Planned analyses and what would change the plan

- Sensitivity: SR handling (PTB-XL SR vs NORM definitions differ; here SR is the rhythm statement only); with and without temperature scaling; with and without the Chapman duplicate removal; Chapman resampled to PTB-XL's class prevalence (bounds, but does not remove, the label-prevalence confound); single-label-only vs all records if the restriction drops many.
- If the shared label set has too few positives externally, the affected labels are dropped and reported.
- Any change after freezing goes in prereg/deviations_log.md with the date and reason, before the affected results are used.

## 11. Reporting and deliverables

TRIPOD+AI checklist (check the current version before citing). Model card (intended use, data, performance by subgroup, known limits). Calibration and subgroup tables. Dataset licence and commercial-use record. Failure-mode list with detection methods (seed for a hazard log). Containerised, reproducible pipeline. Data and code availability statement. AI-use disclosure per the venue's policy. Positioned throughout as research and decision-support evidence, not a diagnostic.

## 12. Target venues

[TWO VENUES TO BE CHOSEN after checking scope, indexing, fees, review times and preprint policy on each venue's own pages. Not yet checked.]

## 13. Timeline (author's deadline: submit by 31 Mar 2027, quality gate permitting)

CPSC2018 verification decided by about 4 Dec 2026 (it must not delay the freeze); label table and note frozen by about 4 Dec 2026 (estimate); experiments Dec 2026 to Jan 2027; draft Feb 2027; hostile review early Mar 2027; submit by 31 Mar only if no unresolved major objection.
