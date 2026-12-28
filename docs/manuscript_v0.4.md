# Source-fitted abstention rules for ECG rhythm classification did not hold their error target from PTB-XL to Chapman-Shaoxing/Ningbo: a pre-registered audit

**Draft v0.4, 25 Nov 2026. Not for circulation.** British English. Revised after three independent hostile reviews (docs/reviews/); the third returned READY WITH MINOR FIXES, and those fixes are applied here. Every number comes from a logged run named in the text, table or caption. Square brackets mark placeholders that need an author decision or a check.

Author: Ayodele Kolawole [AFFILIATION], ORCID [ORCID]. Pre-registration: doi 10.17605/OSF.IO/F726T. Code, lock files and weights: [REPOSITORY URL], tags p5-prereg-v1.0, p5-lock1, p5-lock2.

---

## Abstract

**Background.** ECG classifiers are often deployed with an abstention rule: records the model is unsure about go to a human reader. The rule's threshold is set on development data. It is not known how far its coverage and error targets hold on data from elsewhere.

**Methods.**
- **Model.** A five-seed ensemble of one-dimensional residual networks was trained on PTB-XL to classify five rhythms: sinus rhythm (SR), sinus bradycardia (SB), sinus tachycardia (ST), sinus arrhythmia (SA) and atrial fibrillation (AF).
- **Abstention rules.** Three rules were fitted on a held-out PTB-XL fold and frozen: a source-percentile rule that rejects 10% of source records, an empirical rule targeting 5% selective risk, and a Clopper-Pearson upper-bound rule with the same 5% target.
- **Evaluation.** Coverage and selective risk were measured on the PTB-XL internal test fold and on 34,325 records from Chapman-Shaoxing/Ningbo.
- **Pre-registration and locks.** Hypotheses, margins, the bootstrap and the decision rules were frozen before training. Analysis code was locked with pushed git tags before any held-out inference.

**Results.**
- **Error without abstention.** 6.55% internally and 49.41% on Chapman.
- **Source-percentile rule.** Coverage fell by 4.91 percentage points (95% CI −7.15 to −2.93). The pre-registered test of a fall of more than 5 points was inconclusive.
- **Error-target rule, registered test.** Not estimable, because the rule did not bind in 6.15% of bootstrap replicates of the source data. This was known before unblinding.
- **Error-target rule, deviation decided before held-out inference.** The rule accepted 95.20% of Chapman records with 48.84% selective risk, exceeding its 5% target by 43.84 points (42.90 to 44.89). Even a threshold chosen with Chapman's own labels met 5% risk only at 14.3% coverage, which means referring 86% of records.
- **Where the errors were.** SB recall on Chapman was 8.8%, and 86.1% of errors were SR/SB/ST confusions. In a heart-rate audit that uses no model output, 99% of sampled Chapman SR/SB/ST records at 50–60 beats per minute were labelled SB, against 4.4–8.5% in PTB-XL.
- **Three-class task with SR, SB and ST merged** (pre-registered secondary task, α = 2%). Coverage of the error-target rule was 87.69% internally and 87.69% on Chapman, with selective risk 1.39% and 1.31%. A coverage fall of more than 5 points for the source-percentile rule was contradicted (−0.51, −2.57 to 1.29). Whether the risk target held was inconclusive (V −0.69 points, −1.92 to 1.15).
- **Weighting to the source class mix.** The excess risk fell to 1.79 points (0.95 to 2.71; plain interval).

**Conclusions.** In the five-class task, source-fitted abstention rules did not protect against a large rise in disagreement with the external reference labels. The disagreement was confident and mostly concentrated at the SR/SB boundary, where the two datasets' labels appear to follow different heart-rate cut-offs. Confidence-based abstention did not detect this disagreement in this setting. Where the boundary was removed, the results were compatible with preserved coverage (a fall of more than 5 points was excluded). Class definitions should be compared with local practice, and thresholds validated on locally labelled data, before relying on them. The models are research artefacts and are not clinically validated.

**Keywords:** electrocardiogram; selective prediction; abstention; dataset shift; external validation; label definition; PTB-XL.

---

## 1. Introduction

[NHS PROBLEM STATEMENT: verified source needed, author decision. Until then, the frozen default applies: workload framing only, no NHS statistic. A trust that pilots automated ECG interpretation receives abstention thresholds and error figures set on another organisation's data. It needs to know whether those figures hold on its own patients, and what referral workload abstention would create.]

Deep learning classifiers of the 12-lead ECG perform well on the dataset they were trained on, but often worse on data from another institution, device or labelling team. A common safeguard is selective prediction [1,2]. The model outputs a label only when its confidence passes a threshold, and otherwise abstains and passes the record to a human reader. A threshold chosen to meet an error target on development data is an implicit promise about error at deployment. That promise holds only if the relation between confidence and correctness carries over.

Earlier ECG work found that rejection rates rise on external data when the rejection threshold is fixed on training data [3,4]. Two recent studies trained on PTB-XL and tested on Chapman-Shaoxing found that conformal coverage guarantees weakened under that shift [5,6]. Both are known to us from their abstracts only (see Limitations). We do not claim these findings as new. Our aims are narrower:
- to compare, in a pre-registered design, source-frozen abstention rules on both realised coverage and realised selective risk for five-class rhythm classification;
- to quantify how much of the failure is associated with class mix and with one class boundary;
- to report who the rules abstain on.

The question is: **when an abstention rule is fitted on the development dataset and applied unchanged to ECGs from other hospitals, do its coverage and its error target hold?** Before seeing any held-out data, we pre-registered two hypotheses:
- **H1:** the coverage of a source-percentile rule falls by more than 5 percentage points;
- **H2:** a rule with a nominal 5% risk target exceeds that target on external data by more than 2 points.

Registered results come first, then one deviation decided after registration but before held-out inference, then exploratory analyses. Each is labelled.

## 2. Methods

Reporting follows TRIPOD+AI [7], as applied to the evaluation of a classification pipeline (checklist: Supplement S1 [TO COMPLETE]). A risk-of-bias note following PROBAST+AI is in Supplement S2. CLAIM is not applicable. The study plan was frozen on 23 Nov 2026 as v1.0 and tagged in git (p5-prereg-v1.0), before any model was trained. It was submitted to OSF the same day and approved as a public registration on 24 Nov 2026 (doi 10.17605/OSF.IO/F726T). Training began on 24 Nov. The pre-registration discloses one point: before the freeze, label counts, headers, signal hashes and a crude heart-rate check had been inspected for both datasets, including Chapman, but no model output had been seen. All changes after the freeze are listed in the deviations log (Supplement S3).

### 2.1 Data

**Source dataset: PTB-XL v1.0.3** [8,9].
- 21,799 ten-second 12-lead ECGs from 18,869 patients, recorded from October 1989 to June 1996 with Schiller devices.
- Distributed by PhysioNet [10] under CC BY 4.0.
- We used the 100 Hz signals and the recommended patient-level folds: training on folds 1 to 7, early stopping and temperature fitting on fold 8, rule fitting on fold 9, internal testing on fold 10.

**External dataset: Chapman-Shaoxing/Ningbo v1.0.0** [11,12].
- 45,152 ten-second ECGs at 500 Hz, collected by Chapman University, Shaoxing People's Hospital and Ningbo First Hospital, China.
- Distributed by PhysioNet under CC BY 4.0.
- Signals were resampled to 100 Hz (polyphase, factor 1/5). Both datasets were z-scored per record and lead.
- The records carry no patient identifier.

**Labels.** Records were mapped to SR, SB, ST, SA or AF by a label map fixed in the pre-registration. The analysis set is records with exactly one of these classes.
- PTB-XL: 20,487 of 21,799 records qualify (Table 1).
- Chapman flow:
  - 45,152 records;
  - minus 9,813 with no in-scope rhythm label (including flutter-coded records) and 927 with more than one: 34,412 single-class records;
  - minus 86 records in identical-signal pairs: 34,326 (duplicate removal also removed records outside the closed set, which are counted under S1);
  - minus one record with a malformed header (JS01052): 34,325.
- Excluded records were analysed separately (S1 and sensitivity analyses).

**Licences.** Both datasets are CC BY 4.0, which permits commercial reuse with attribution. Trained weights and logits are released with the code.

*Table 1 (docs/tables/table1_datasets.md).*

### 2.2 Model

- **Architecture.** A one-dimensional residual network: four stages of two blocks, global average pooling and dropout 0.2.
- **Training.** AdamW, with early stopping on fold-8 log-loss. Hyper-parameters were chosen by a 20-configuration random search (run P5-20261124-002).
- **Confirmatory model: ensemble A.** Five networks, seeds 0 to 4 (run -003). The members' softmax outputs were averaged after temperature scaling [13] fitted on fold 8 (T = 1.015).
- **Ensemble B.** Seeds 100 to 104 (run -005, T = 0.977), used only to show training variance.
- **Confidence.** The primary confidence score is the maximum class probability.
- All choices were pinned in a hashed configuration before training.

### 2.3 Abstention rules

Each rule chooses a confidence threshold on fold 9, is frozen, and is applied unchanged to fold 10 and Chapman.

- **(a) Source percentile.** The threshold is the 10th percentile of fold-9 confidence, so about 10% of source records are rejected. This mirrors fixed-rejection-rate designs in earlier ECG work [3,4].
- **(b) Empirical target risk.** On a fixed grid from 0.99 down to 0.40, the loosest threshold whose empirical selective risk on fold 9 is at most α, with at least 100 records accepted.
- **(c) Clopper-Pearson upper bound.** As (b), but the one-sided 90% Clopper-Pearson upper bound [14] on selective risk must be at most α. This gives a nominal guarantee on the source distribution.

Rules (b) and (c) are fitted on one record per patient. Two terms describe their outcomes:
- **Not binding:** even the loosest threshold (0.40) meets the criterion, so the rule constrains nothing.
- **Not attainable:** no threshold that accepts at least 100 records meets the criterion.

The registered α is 5%. A pre-registered ladder lowers α to 2% (and the margin Y from 2 to 0.8 points) only if rule (c) does not bind at 5% on the frozen fit. For the five-class task it bound at threshold 0.61 (on the one-record-per-patient fitting subsample, 1,768 of 1,833 records accepted: coverage 96.45%, risk 4.13%; on all fold-9 records, 96.6% and 4.05%; run -004), so α stayed at 5%.

### 2.4 Outcomes, hypotheses and decision rules

**Definitions.** Coverage is the share of records accepted. Selective risk is the error rate among accepted records. Δcov is coverage on Chapman minus coverage on fold 10. Target violation is V = selective risk − α.

- **H1.** Δcov(a) < −5 points (X = 5).
  - Supported if the upper limit of the confirmatory interval is below −5.
  - Contradicted if the lower limit is above −5.
  - Otherwise inconclusive.
- **H2.** Rule (c) exceeds its target on Chapman by more than Y = 2 points.
  - A gate first checks fold 10. If the plain interval of V10(c) lies wholly above 0, H2 uses V(c) − V10(c) instead of V(c).
  - H2 is "not estimable" if more than 2.5% of bootstrap replicates give rule (c) as not binding or not attainable.
- **C1 (descriptive).** V(b) − V(c) and coverage(b) − coverage(c) on Chapman. Rules on one score are points on one risk-coverage curve, so they are never ranked on risk alone.
- **Multiplicity.** H1 and H2 are each assessed at one-sided level 0.025, giving a nominal family-wise error of at most 0.05 (union bound).

**Bootstrap.**
- Percentile bootstrap, B = 2,000, seeded with SeedSequence(2000).
- Each replicate resamples fold 9, fold 10 and Chapman, redraws the fold-9 patient subsample, refits the rules and applies them. The interval therefore covers the whole procedure.
- The ensemble is held fixed, so intervals exclude training variance. Ensemble B shows that variance.
- Chapman has no patient identifiers, and its documentation does not rule out repeat recordings (87 identical-signal pairs were found). So, as registered, the confirmatory interval is the bootstrap interval widened by √2 about its median. The plain interval is reported beside it.

### 2.5 Deviation D1

**The problem.** Before any fold-10 or Chapman inference, we ran the registered bootstrap on fold 9 alone. Rule (c) was not binding in 123 of 2,000 replicates (6.15%). The registered H2 was therefore bound to be "not estimable", whatever the external data showed. The cause is that the model's fold-9 error (5.23%) is close to α.

**The decision.** On 24 Nov 2026, after the freeze but before any held-out inference, the author decided:
- to keep the registered H2 and report it first;
- to add a deviation analysis (D1) in which not-binding replicates keep the procedure's own output (threshold 0.40) instead of being dropped.

Everything else is unchanged. D1 affects only whether H2 can be evaluated and the interval around it. The frozen-threshold point estimate of V(c) does not depend on D1.

### 2.6 Lock procedure

Analysis code, configuration, manifests, checkpoints and frozen thresholds were hashed into a lock file and pushed as git tag p5-lock1 before fold-10 inference. They were locked again as p5-lock2 before Chapman inference. The data loader refuses any held-out split unless both locks verify against the pushed tag.

### 2.7 Secondary, exploratory and sensitivity analyses

Each analysis below carries one of three labels:
- **(R)** pre-registered, and its code is in the locked commit;
- **(R\*)** pre-registered, but its code was written after unblinding;
- **(P)** post hoc.

**Secondary outcomes (R\*; run P5-20261125-008).** These follow the definitions frozen in the pre-registration. A first version (run -005) restricted the oracle to the rule grid (strictest value 0.99). The registration defines the oracle as meeting α exactly, so it was corrected to a continuous threshold (run -008); the grid-restricted values are reported beside it. All other values are identical between the two runs.
- Discrimination: per-class AUROC and AUPRC.
- Calibration: 15-bin reliability, ECE, Brier score, and calibration slope and intercept of correctness on logit confidence.
- AURC, and AUGRC [15] normalised by each dataset's no-abstention error, for the primary score and for two secondary scores (single-model maximum probability, ensemble mutual information).
- An oracle threshold chosen on each dataset's own labels: the largest coverage (cuts only where the score changes, at least 100 accepted) with realised selective risk at most α. It is not deployable.
- Referral workload per 1,000 ECGs.
- Per-class coverage and risk.
- Bootstrap intervals for these use B = 1,000.

**Pre-registered secondary and exploratory analyses (no error-rate claims).**
- **H3 (R; differences R\*):** abstention and selective risk of rules (a) to (c) by age band and sex. Abstention is standardised to the fold-10 class mix (run -028). The registered subgroup differences (F − M; each age band − 40–64) with bootstrap intervals were computed in run P5-20261125-009 (PTB-XL resampled by patient, Chapman by record, B = 2,000). That run also adds class-standardised selective risk (P).
- **S1 (R):** abstention on records outside the analysis set.
- **S2 (R):** rule (b) refitted on 100, 250 or 500 labelled Chapman records.
- **S3 (R, pre-registered secondary task; intervals R\*):**
  - (i) three-class task: SR, SB and ST merged into "regular sinus";
  - (ii) AF against the rest;
  - rules are refitted on fold 9; intervals come from the registered bootstrap (run P5-20261125-003).
- **Mechanism.**
  - Confusion matrices and per-class recall (R\*).
  - Predicted SB by measured heart rate (P, Figure 3).
  - A label-only analysis (P, Figure 4): the share of SR/SB/ST records labelled SB in each heart-rate bin. It uses the heart-rate audit sample drawn before unblinding (run P5-20261121-006; 400 records per class and dataset, weighted to each dataset's class mix) and no model output.
- **Sensitivities (R):**
  - temperature scaling off;
  - α of 2% and 10%;
  - importance weighting of Chapman to the fold-10 class mix;
  - adding multi-class records (label-set-correct);
  - duplicate handling;
  - two training variants, class-weighted loss and training on human-validated PTB-XL labels only, each with its own search and five-seed ensemble.
  - The registered confirmatory code was run unchanged on the variants (runs P5-20261125-001, -002).

### 2.8 Compute and reproducibility

- **Hardware and software.** Training and inference ran on one rented RTX 4090 GPU (PyTorch 2.8.0, CUDA 12.8). A determinism check on synthetic data (same seed, 3 epochs) gave bit-identical weights.
- **Run records.** Each run records its git commit, the SHA-256 hashes of its inputs and outputs, and library versions.
- **Two environments.** The confirmatory analyses ran under Python 3.12.3, numpy 2.1.2 and pandas 3.1.1 (runs -026, -027). They were then rerun from a clean checkout of tag p5-lock2 under Python 3.13.18, numpy 2.5.3 and pandas 3.0.5 (runs P5-20261125-006, -007). Every output value was identical. The locked exploratory analyses (run -028) were rerun the same way (run P5-20261125-010), also with identical output. Runs that used code written after unblinding (P5-20261125-001 to -005, -008, -009) ran from committed scripts in the second environment.
- **Container.** [CONTAINER IMAGE TAG].

## 3. Results

### 3.1 Registered results (ensemble A, run P5-20261124-026)

Without abstention, ensemble A's error was 6.55% on fold 10 and 49.41% on Chapman.

*Table 2. Frozen rules, five-class task (α = 5%) and three-class task (α = 2%).*

| Rule | Threshold | Coverage fold 10, % | Coverage Chapman, % | Δcov, points | Selective risk fold 10, % | Selective risk Chapman, % | Referrals per 1,000, fold 10 / Chapman |
|---|---|---|---|---|---|---|---|
| (a) source percentile | 0.824 | 90.43 | 85.51 | −4.91 | 3.62 | 47.97 | 95.7 / 144.9 |
| (b) empirical target risk | 0.50 | 99.51 | 98.72 | −0.79 | 6.43 | 49.16 | 4.9 / 12.8 |
| (c) Clopper-Pearson | 0.61 | 97.31 | 95.20 | −2.11 | 5.42 | 48.84 | 26.9 / 48.0 |
| *Three-class task (SR+SB+ST merged), α = 2% (pre-registered secondary task S3 i; run P5-20261125-003)* | | | | | | | |
| (a) source percentile | 0.879 | 90.72 | 90.21 | −0.51 | 1.78 | 1.88 | 92.8 / 97.9 |
| (b) empirical target risk | 0.87 | 91.60 | 90.58 | −1.02 | 1.92 | 1.98 | 84.0 / 94.2 |
| (c) Clopper-Pearson | 0.92 | 87.69 | 87.69 | 0.00 | 1.39 | 1.31 | 123.1 / 123.1 |

Referral figures cover in-scope records only, so they understate deployment workload.

*Table 3. Hypothesis tests across the four models. Registered H2 excludes replicates where rule (c) does not bind; D1 keeps them at threshold 0.40. Confirmatory (√2-widened) 95% intervals.*

| Model | Δcov(a) [CI] | H1 | Replicates excluded | V(c) registered [CI] | Registered H2 | V(c) under D1 [CI] | H2 under D1 | Run |
|---|---|---|---|---|---|---|---|---|
| A (confirmatory) | −4.91 [−7.15, −2.93] | inconclusive | 6.15% | — | not estimable | 43.84 [42.90, 44.89] | supported | -026 |
| B (training variance) | −3.95 [−5.80, −1.72] | inconclusive | 2.25% | 44.25 [43.43, 45.14] | supported | 44.25 [43.42, 45.16] | supported | -027 |
| Class-weighted (sensitivity) | −3.58 [−6.00, −1.66] | inconclusive | 0.0% | 31.68 [26.80, 35.53] | supported | same (no exclusions) | supported | P5-20261125-001 |
| Validated-only (sensitivity) | −6.27 [−8.50, −4.04] | inconclusive | 2.9% | — | not estimable | 45.03 [43.05, 46.54] | supported | P5-20261125-002 |

The point estimate of V(c) uses the frozen threshold and is the same under both analyses; only the interval and the estimability verdict differ.

**H1: inconclusive.** Rule (a) coverage fell by 4.91 points (confirmatory interval −7.15 to −2.93; plain interval −6.50 to −3.52). The fall is clearly above zero, but the interval contains the registered margin of −5.

**Registered H2: not estimable.** 6.15% of replicates were excluded, above the 2.5% limit. This was known from fold 9 before unblinding (Section 2.5).

**Gate.** The plain interval of V10(c) was −0.87 to 2.16 points, which contains 0. The gate did not fire, so H2 uses V(c) on Chapman.

**H2 under deviation D1: supported.** On Chapman, rule (c) accepted 95.20% of records with 48.84% selective risk. It exceeded its 5% target by 43.84 points (confirmatory interval 42.90 to 44.89).

**Robustness of H2.** Across the four models, the share of excluded replicates ranged from 0% to 6.15% (Table 3). Whether the registered test was estimable therefore depended on small differences in in-distribution error. Where it was estimable (B and class-weighted), it was supported. Given a violation of more than 30 points, the 2-point margin carries little information. The informative quantity is the size of the violation.

**C1 (descriptive; frozen thresholds, with plain intervals from the 1,877 replicates where both rules were defined).** Rule (b) accepted 3.52 points more Chapman records than rule (c) (0.45 to 5.61), with a target violation 0.32 points higher (0.04 to 0.59). Both rules accepted nearly everything on Chapman, and both had selective risk near 49%.

### 3.2 Discrimination, calibration and the oracle (secondary, R\*)

*Table 4. Secondary outcomes, ensemble A (run P5-20261125-008; 95% CI from B = 1,000).*

| Measure | PTB-XL fold 10 | Chapman |
|---|---|---|
| Macro AUROC | 0.964 [0.953, 0.974] | 0.956 [0.955, 0.958] |
| AUROC SR / SB / ST / SA / AF | 0.952 / 0.964 / 0.996 / 0.927 / 0.984 | 0.879 / 0.951 / 0.997 / 0.955 / 0.999 |
| AUPRC SR / SB / ST / SA / AF | 0.986 / 0.724 / 0.945 / 0.469 / 0.959 | 0.745 / 0.910 / 0.991 / 0.631 / 0.986 |
| Recall SR / SB / ST / SA / AF, % | 98.1 / 51.6 / 95.1 / 26.3 / 92.1 | 97.8 / 8.8 / 85.8 / 18.3 / 99.5 |
| ECE (15 bins) | 0.013 [0.009, 0.025] | 0.414 [0.408, 0.419] |
| Brier score (multiclass) | 0.105 [0.089, 0.122] | 0.865 [0.855, 0.874] |
| Calibration slope / intercept | 0.94 / −0.07 | 0.49 / −1.63 |
| AUGRC / no-abstention error: ensemble maximum probability | 0.169 [0.140, 0.200] | 0.390 [0.387, 0.393] |
| AUGRC / error: single-model maximum probability | 0.211 | 0.435 |
| AUGRC / error: ensemble mutual information | 0.215 | 0.456 |
| Oracle threshold, α = 5% (continuous) | 0.663: coverage 95.9%, risk 4.99% | 0.992: coverage 14.3%, risk 5.00% |
| Oracle threshold, α = 2% (continuous) | 0.946: coverage 76.9%, risk 1.97% | 0.996: coverage 6.7%, risk 1.97% |
| Oracle restricted to the rule grid (0.99 to 0.40) | 5%: 0.67 (95.7%); 2%: 0.95 (75.9%) | not attainable at 5% or 2% |

- **Discrimination fell less than calibration.** Per-class AUROC on Chapman was 0.88 to 1.00 (SB 0.951), though SR fell from 0.952 to 0.879 and SR AUPRC from 0.986 to 0.745. Calibration collapsed: ECE went from 0.013 to 0.414, and the calibration slope from 0.94 to 0.49.
- **Scores.** The ensemble's maximum probability had the lowest normalised AUGRC on both datasets. The single-model score is one member (seed 0), and no paired test was done, so this is descriptive.
- **The target is met on Chapman only at very low coverage.** Even with a threshold chosen on Chapman's own labels, 5% risk was reached only at 14.3% coverage (threshold 0.992) and 2% at 6.7% (0.996). A deployable rule fitted on the source cannot do better than this oracle. Within the registered grid (strictest 0.99) neither target was attainable.

### 3.3 What the external errors were associated with (exploratory)

**Confusions (Figure 2; R\*).** On Chapman, 86.1% of all errors were confusions among SR, SB and ST. Among records accepted by rule (c), the figure was 88.9%. Of 15,823 Chapman SB records, 14,336 were predicted SR (SB recall 8.8%). Per-class selective risk under rule (c) was 92.0% for SB and 84.5% for SA, against 1.2% for SR, 9.8% for ST and 0.2% for AF. Two other confusions are large: 1,279 of 1,626 SA records were predicted SR, and 794 ST records (11%) were predicted AF.

**Labels by heart rate, no model (Figure 4; P).** In PTB-XL, records labelled SB dominate below 50 beats per minute. At 50–55 and 55–60 beats per minute, only 8.5% and 4.4% of weighted SR/SB/ST records are labelled SB. In Chapman the corresponding shares are 100% and 98.9%, falling to 13.2% at 60–65. In the sample, 19.3% of PTB-XL SR records had a measured rate below 60 beats per minute, against 1.3% of Chapman SR records. This is consistent with PTB-XL labelling sinus bradycardia at a lower rate cut-off (near 50 beats per minute) than Chapman (near 60).

Some caveats:
- Heart rate here comes from our own R-peak detector on a sample.
- We did not check either dataset's labelling protocol.
- The lowest bin (< 45 beats per minute) contains few records and is likely affected by detector error.
- The pre-registration had read a cruder version of this check as "consistent with a cohort difference rather than an obvious label-construct failure". The finer binning reported here was done after unblinding.

**Predictions by heart rate (Figure 3; P).** Model behaviour matches the label pattern. Ensemble A predicted SB for most Chapman SB records below 50 beats per minute (25 of 32 in the sample). It rarely did so at 50–60 beats per minute. Only 15 PTB-XL fold-10 SB records fall at 50–60 beats per minute, so the PTB-XL side of Figure 3 is imprecise.

**Weighting to the source class mix (R).** Chapman is 46.1% SB against 3.1% in PTB-XL. With weights re-estimated in each bootstrap replicate (plain, unwidened interval), V(c) was 1.79 points (0.95 to 2.71) and Δcov(a) +1.46 (0.20 to 2.79). Read against the registered table as a sensitivity analysis, V(c) is inconclusive against Y = 2. Under the source mix, SB (3.1% weight, 92.0% risk among accepted) and SA (3.7% weight, 84.5%) contribute similarly to the residual weighted risk. The size of the unweighted five-class violation is associated mainly with the combination of SB disagreement and Chapman's high SB share.

### 3.4 Tasks without the rate boundary (S3, pre-registered secondary; exploratory, no error-rate claim)

**Three-class task (S3 i).** SR, SB and ST were merged into "regular sinus", and the rules were refitted on fold 9. Rule (c) did not bind at 5%, so the ladder set α = 2% (Y = 0.8 points). Results (Figure 1, right; run P5-20261125-003):
- Rule (c) coverage was 87.69% on both fold 10 and Chapman, with selective risk 1.39% and 1.31%.
- V(c) on Chapman was −0.69 points (confirmatory interval −1.92 to 1.15): inconclusive against Y = 0.8.
- Rule (a): Δcov −0.51 (−2.57 to 1.29). By the registered table this contradicts a fall of more than 5 points.

So, on this task, the data are compatible with rule (a)'s coverage being preserved. They are also compatible with the risk target holding, but do not establish it.

**AF against the rest (S3 ii).** Rule (c) did not bind at 5% or at 2%, so H2 is not estimable. Rule (a) coverage fell by 6.00 points (−8.33 to −3.83; H1 inconclusive), while its selective risk fell from 0.33% to 0.01%. Coverage loss under a percentile rule therefore appeared on a task with no rate boundary too. For rule (a), the extra abstentions came with fewer errors, not more, which looks like conservatism rather than a safety failure. Rules (b) and (c) did not bind, accepted every record, and their error rose from 1.03% on fold 10 to 2.55% on Chapman, above α = 2%.

### 3.5 Who the rules abstain on (H3, exploratory)

*Table 5 (docs/tables/table5_h3_subgroups.md; differences from run P5-20261125-009).* In fold 10 almost every age and sex cell has fewer than 50 records of at least one class, so fold-10 subgroup estimates are imprecise and their percentile intervals are unstable.

Rule (c), differences with 95% bootstrap intervals:
- **Fold 10.** Class-standardised abstention: women minus men 0.07 points (−1.29 to 1.50); 65–89 minus 40–64 2.28 (0.81 to 3.89); under 40 minus 40–64 0.41 (−0.92 to 2.03). The 90-and-over band (28 records) is not interpreted.
- **Chapman, abstention.** Women minus men −0.94 points (−1.43 to −0.41); under 40 minus 40–64 4.77 (3.88 to 5.73); 65–89 minus 40–64 1.41 (0.92 to 1.93). No closed-set Chapman records are aged 90 or over.
- **Chapman, selective risk.** The crude difference between women and men was −10.90 points (−11.97 to −9.87). Standardised to the fold-10 class mix (post hoc), it was −0.33 (−0.79 to 0.10). SB made up 52.2% of men's records and 38.3% of women's. Within classes (post hoc, run P5-20261125-011), women had higher selective risk than men for SB (94.45% vs 90.63%; difference 3.82 points, 3.00 to 4.65) and similar risk for SA (difference 1.70, −2.53 to 5.62). The crude sex gap is therefore largely associated with class mix. The fold-10 standardisation down-weights SB, where most errors are, so it does not show that within-class accuracy is the same. Abbasi and colleagues also report lower conformal coverage in Chinese men [5]. Whether that gap has the same explanation cannot be judged from their abstract. The under-40 band had higher class-standardised risk than 40–64 (4.18 points, 3.32 to 5.03).

Rules (a) and (b) are in the supplement table (run -009).

### 3.6 Other sensitivity analyses (R; run -028 unless stated)

- **Temperature scaling off:** rule (c) Chapman risk 48.87%.
- **α = 2%:** rule (c) Chapman coverage 58.3%, risk 38.2%.
- **α = 10%:** rule (c) did not bind.
- **Label-set-correct** (adding 927 multi-class records): rule (c) risk 49.0%.
- **Duplicate handling** (both records kept, or one per pair): 48.8% in each case.
- **S1:** rule (c) abstained on 4.8% of in-scope, 5.3% of flutter-coded, 21.4% of multi-class and 26.5% of no-class records. So 94.7% of flutter-coded records were accepted.
- **S2:** rule (b) was refitted on 100, 250 or 500 labelled Chapman records.
  - The rule bound on the labelled calibration sample in 29%, 21.5% and 11.5% of draws, always at the strictest grid threshold (0.99). Coverage was then about 20.2% and Chapman risk about 8.3%, above α in every such draw.
  - In the other draws no threshold was attainable.
  - The registered grid stops at 0.99, which on Chapman gives 20.2% coverage at 8.3% risk. The oracle shows the 5% target needs a threshold of about 0.992 (14.3% coverage), so S2's failure is partly a property of the grid floor. Even with a finer grid, a recalibrated rule would still need to refer at least about 86% of records.

## 4. Discussion

### 4.1 Main findings

An abstention rule fitted on PTB-XL and applied unchanged to Chapman did not keep its error target.
- **Coverage.** The source-percentile rule lost about 5 points of coverage. This agrees in direction with earlier ECG studies [3,4] but is much smaller than the rises in rejection they reported (to roughly 32% to 51% in [3] and from about 21% to 32–39% in [4], with different datasets and scores). Our registered margin test was inconclusive.
- **Error.** The risk-target rules accepted almost every record while selective risk rose from about 5% to about 49%. The registered test of this was not estimable. Under a deviation fixed before unblinding, and in the two models where the registered test was estimable, the target was exceeded by more than 30 points.
- **Calibration.** Discrimination fell less than calibration (SB AUROC 0.95), but calibration collapsed. Even a threshold chosen on Chapman labels met the 5% target only by referring 86% of records.
- **In-distribution.** Rules (b) and (c) already slightly exceeded the 5% target on fold 10 (risk 6.43% and 5.42%), within the uncertainty of fitting on about 1,800 records. The gate did not fire, but the nominal guarantee is fragile even without shift.

Most excess error consisted of confident SR predictions for records Chapman labels SB, at 50–60 beats per minute. In a label-only analysis, the two datasets appear to assign that heart-rate range to different classes. A rule that uses only the model's confidence did not detect errors the model was confident about; the score retained some ranking ability (SB AUROC 0.951), but only at very strict thresholds.

The result splits into parts:
- Removing the SR/SB/ST boundary was compatible with preserved coverage. Re-weighting to the source class mix brought the risk violation close to the margin.
- What remains (an inconclusive risk test in the three-class task, and a 6-point coverage fall for AF against the rest) shows that boundary and class mix are not the whole story.

We present the label-definition explanation as consistent with the evidence, not as proven.

### 4.2 Relation to earlier work

Two PTB-XL to Chapman studies report that conformal guarantees weaken under this shift, and we agree in direction (both known to us from their abstracts). Abbasi and colleagues evaluated a four-class classifier on 2,289 Chapman records and 1,990 Georgia records. Split-conformal coverage fell from 0.901 to 0.758 and 0.722, and expected calibration error rose. Local AF risk control certified auto-clearing of 68% of held-out ECGs in China but abstained in the US cohort [5]. El Allam and Hamlich controlled per-class false-negative rates with exact binomial bounds; macro class coverage fell from 94.3% to 45.5% under the shift [6]. Both studies control coverage or false-negative rates for diagnostic sets, often with local labels. Our focus is different: the selective risk of source-frozen rules for single-label rhythm classification, on the full 34,325-record closed set. Our additions:
- a pre-registered comparison of source-frozen rules on realised selective risk;
- a decomposition in which most of the five-class failure is associated with one class boundary and the external class mix, supported by a label-only heart-rate analysis;
- an oracle analysis showing that, with this score, the 5% target can be met on Chapman only by referring about 86% of records.

Abbasi and colleagues report that local recalibration with about 50 labelled ECGs restored conformal coverage, with wide variability [5]. Our S2 analysis does not contradict this: coverage recalibration and risk targets are different problems. It does show that, here, recalibrating a risk target on a small labelled sample did not recover useful coverage when the target is met only at a very strict threshold. [CHECK against the full texts of [5] and [6] before submission; revise this paragraph if needed.]

Rules (b) and (c) behaved almost identically (C1). In practice the comparison is between a fixed rejection rate and a risk target, rather than among three distinct rules.

### 4.3 Implications

For anyone evaluating an ECG classifier for a new setting:
1. **Source figures transfer poorly.** An abstention threshold and its source-site error rate say little about error where label definitions or the class mix differ.
2. **Compare class definitions first.** The class definitions behind the labels, such as the heart-rate cut-off for bradycardia, should be compared with local practice before any figures are trusted. A simple check is to plot predicted class against measured heart rate on local data.
3. **Validate locally.** Local validation on the deploying site's own labelled data is needed. It should include an attainability check: at what coverage, if any, a threshold meets the target.

These findings come from public research data and describe no product. The models are research artefacts and are not clinically validated or suitable for patient care.

### 4.4 Limitations

- **One pair of datasets, one direction.** Germany 1989–1996 to China, so era, country, device and labelling team are all confounded. Other pairings may behave differently. [Exploratory third dataset (CPSC2018 or Georgia): author decision.]
- **The headline is a disagreement with a reference label.** The five-class excess measures disagreement with Chapman's labels, which appear to follow a different convention; it is not evidence about clinical accuracy. The pre-registration anticipated an excess and did not treat it as a discovery. The three-class task is reported alongside it for this reason.
- **Label definitions are inferred.** The heart-rate cut-off explanation rests on our own heart-rate measurement in a sample and on model behaviour, not on either dataset's labelling protocol. The finer analysis was post hoc, and it reverses the pre-registration's preliminary reading.
- **No patient identifiers in Chapman.** We used a widened interval, as registered, which may be too wide or too narrow.
- **Registered H2 not estimable.** The supported H2 for the confirmatory model depends on D1, which was decided after registration but before unblinding. Estimability varied across models (Table 3).
- **Secondary outcomes were not in the locked code.** They were computed after unblinding by code that follows the registered definitions.
- **Label noise.** PTB-XL labels were partly machine-generated, which is why the validated-only variant was included.
- **One model family.** We used one architecture and three confidence scores. Other uncertainty methods were not tested.
- **Subgroups.** Only age and sex were available. Small cells are imprecise, and Chapman subgroup risks are crude.
- **Literature.** The two closest papers [5,6] had been read at abstract level only when this draft was written.

## 5. Conclusion

Abstention thresholds fitted on PTB-XL did not hold their error target on Chapman-Shaoxing/Ningbo. The excess error was large and confident. It was concentrated where the two datasets appear to draw the sinus rhythm/bradycardia boundary at different heart rates, and it was amplified by how common bradycardia labels are at the external sites. Confidence-based abstention did not detect it here. Before an abstention threshold is relied on in a new setting, its class definitions should be compared with local practice, and whether it can meet its target should be checked on locally labelled data.

---

## Declarations

- **Pre-registration:** frozen 23 Nov 2026 (git tag p5-prereg-v1.0); OSF doi 10.17605/OSF.IO/F726T (submitted 23 Nov, public 24 Nov 2026). Deviations: Supplement S3.
- **Data availability:** PTB-XL [8,9] and Chapman-Shaoxing/Ningbo [11] are openly available from PhysioNet under CC BY 4.0. No new patient data were collected.
- **Code availability:** [REPOSITORY URL], tags p5-prereg-v1.0, p5-lock1, p5-lock2. Weights and logits are a release asset (SHA-256 88c6ee2b…). [Repository licence: author decision.]
- **Ethics:** secondary analysis of de-identified public data. [ETHICS STATEMENT per venue.]
- **Funding:** [FUNDING].
- **Competing interests:** [DECLARE: the author intends to develop a commercial clinical-AI evidence platform from this pipeline.]
- **Use of AI tools:** an AI assistant (Claude, Anthropic) was used for code, analysis scripting, literature searching, drafting and internal review. The author checked all content and is responsible for it. [Match venue policy.]
- **Author contributions:** A.K. designed the study, ran the analyses and wrote the paper.

## Model card (summary; full card Supplement S4)

- **Intended use:** research on selective prediction under dataset shift. Not for clinical use; not clinically validated.
- **Input and output:** a 10-second 12-lead ECG at 100 Hz, z-scored per lead. Output is probabilities for SR, SB, ST, SA and AF.
- **Training data:** PTB-XL folds 1 to 7 (14,347 single-class records; Germany, 1989–1996).
- **Performance:** Tables 2 to 5. Calibrated on PTB-XL (ECE 0.013) but not on Chapman (ECE 0.414).
- **Known limits:**
  - its predictions follow PTB-XL's SR/SB labelling: sinus rhythms at 50–60 bpm are mostly predicted SR;
  - accepts out-of-scope rhythms such as flutter (S1);
  - on Chapman the 5% risk target is met only at 14.3% coverage, even with an oracle threshold.
- **Licence:** trained on CC BY 4.0 data. Commercial reuse is permitted with attribution, subject to the repository licence.

## Failure modes and detection (seed for a hazard log)

| Failure mode | Evidence here | How it could be detected locally |
|---|---|---|
| Class-definition mismatch (bradycardia cut-off) | 86.1% of Chapman errors were SR/SB/ST confusions; label-by-rate curves differ (Fig 4) | Compare local definitions with training labels; plot predicted class against measured heart rate |
| Confident errors pass the abstention rule | Rule (c) accepted 95.20% of Chapman records at 48.84% risk; ECE 0.414 | Audit a labelled local sample of accepted records; check calibration locally |
| Risk target met only at very low coverage at the new site | Oracle: 5% risk only at 14.3% coverage (2% at 6.7%) | Attainability and coverage check on local labels before go-live |
| Out-of-scope rhythms accepted | 94.7% of flutter-coded records accepted (S1) | Track the share of accepted records with rhythms outside the label set |
| Small-label recalibration fails | S2: met only at the grid floor 0.99 (20.2% coverage), and risk still about 8.3% | Report the coverage at which the bound is met, not only the point risk |
| Class-mix shift | Weighting to the source mix cut V(c) from 43.8 to 1.8 points | Compare the local class mix with the training mix |
| Subgroup differences | Chapman crude sex gap in risk −10.9 points (class mix); within SB women 3.8 points higher | Report class-standardised subgroup risk on local data |

## Figures

1. Risk-coverage curves, five-class and three-class (fig1_risk_coverage).
2. Confusion matrices (fig2_confusion).
3. Share predicted SB by measured heart rate, post hoc (fig3_heart_rate).
4. Share labelled SB by measured heart rate, no model, post hoc (fig4_hr_labels).

Each caption names its source runs.

## Supplement S2. PROBAST+AI risk-of-bias note (draft)

- **Participants and data:** both datasets are convenience collections of routine ECGs.
  - In Chapman, 24% of records are excluded by the closed-set restriction (no in-scope rhythm, more than one rhythm, duplicates). This is an analysis-population bias.
  - No device or site subgroups are available.
- **Predictors and outcome:** the outcome (rhythm label) is an interpretation of the same ECG used as input, so predictor and outcome are not independent.
  - PTB-XL labels are partly automated with cardiologist validation.
  - Chapman labelling conventions appear to differ (Section 3.3).
- **Analysis:**
  - Patient-level splits for PTB-XL.
  - No preprocessing fitted on data.
  - Thresholds chosen on a separate fold.
  - No external data used for any choice, apart from the labelled, non-deployable oracle and S2.
  - Class imbalance was not handled in the primary analysis (class-weighted variant reported).
  - No sample-size calculation beyond the planning simulations.
- **Overall:** high risk of bias for any claim of clinical performance; this study makes none. Low to moderate risk for the methodological comparison it reports.

## References

1. Geifman Y, El-Yaniv R. Selective classification for deep neural networks. Advances in Neural Information Processing Systems 30 (NeurIPS 2017). arXiv:1705.08500.
2. Lakshminarayanan B, Pritzel A, Blundell C. Simple and scalable predictive uncertainty estimation using deep ensembles. Advances in Neural Information Processing Systems 30 (NeurIPS 2017). arXiv:1612.01474.
3. Simão R, Barandas M, Belo D, Gamboa H. Study of uncertainty quantification using multi-label ECG in deep learning models. Proceedings of BIOSTEC 2023, vol 4 (BIOSIGNALS), pp 252–259.
4. Barandas M, Famiglini L, Campagner A, Folgado D, Simão R, Cabitza F, Gamboa H. Evaluation of uncertainty quantification methods in multi-label classification: a case study with automatic diagnosis of electrocardiogram. Information Fusion. 2024;101:101978.
5. Abbasi T, Abbas A, Mehmood UH. Local conformal auditing exposes and restores reliability of AI-ECG atrial fibrillation detection under external deployment shift. Heart Rhythm. 2026 (e-pub 5 Nov). doi:10.1016/j.hrthm.2026.10.064. PMID 42982386. (Abstract read; full text not yet read.)
6. El Allam O, Hamlich M. Per-class conformal risk control for multi-label ECG classification: achieving clinically-justified false negative rate guarantees. Physiological Measurement. 2026;47(10). doi:10.1088/1361-6579/aeb3c6. PMID 42869077. (Abstract read; full text not yet read.)
7. Collins GS, Moons KGM, Dhiman P, et al. TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. BMJ. 2024;385:e078378. doi:10.1136/bmj-2023-078378. [Complete author list.]
8. Wagner P, Strodthoff N, Bousseljot R-D, Kreiseler D, Lunze FI, Samek W, Schaeffter T. PTB-XL, a large publicly available electrocardiography dataset. Scientific Data. 2020;7:154. doi:10.1038/s41597-020-0495-6.
9. Wagner P, Strodthoff N, Bousseljot R, Samek W, Schaeffter T. PTB-XL, a large publicly available electrocardiography dataset (version 1.0.3). PhysioNet. 2022. doi:10.13026/kfzx-aw45.
10. [Required PhysioNet citation as listed on the PTB-XL and Chapman dataset pages, read 25 Nov 2026.] Pollard T, Moody BE, Lehman L, Gow B, Fernandes C, Xie C, Johnson A, Mark RG, Heldt T. PhysioNet as a global platform for biomedical research. Nature Health. 2026. doi:10.1038/s44360-026-00096-z.
11. Zheng J, Guo H, Chu H. A large scale 12-lead electrocardiogram database for arrhythmia study (version 1.0.0). PhysioNet. 2022. doi:10.13026/wgex-er52.
12. Zheng J, Chu H, Struppa D, Zhang J, Yacoub SM, El-Askary H, Chang A, Ehwerhemuepha L, Abudayyeh I, Barrett AS, Fu G, Yao H, Li D, Guo H, Rakovski C. Optimal multi-stage arrhythmia classification approach. Scientific Reports. 2020;10. doi:10.1038/s41598-020-59821-7.
13. Guo C, Pleiss G, Sun Y, Weinberger KQ. On calibration of modern neural networks. Proceedings of the 34th International Conference on Machine Learning. PMLR. 2017;70:1321–1330.
14. Clopper CJ, Pearson ES. The use of confidence or fiducial limits illustrated in the case of the binomial. Biometrika. 1934;26(4):404–413. doi:10.1093/biomet/26.4.404.
15. Traub J, et al. [AUGRC paper: title, venue and authors CHECK]. arXiv:2407.01032.
