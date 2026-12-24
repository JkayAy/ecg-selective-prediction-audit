# Source-fitted abstention rules for ECG rhythm classification did not hold their error target from PTB-XL to Chapman–Shaoxing/Ningbo: a pre-registered audit

**Ayodele Kolawole**¹

¹ [AFFILIATION: author to supply. If independent, use "Independent researcher, Durham, United Kingdom".]

Corresponding author: Ayodele Kolawole, [EMAIL: info@ayokolawole.co.uk or jkay.com@gmail.com, author to choose]. ORCID: [ORCID iD].

Article type: Research paper. Peer review model requested: single-anonymous (the study is publicly pre-registered under the author's name).

## Abstract

*Objective.* To test whether abstention rules for ECG rhythm classifiers, fitted on development data, hold their coverage and error targets on ECGs from other hospitals.

*Approach.* A five-seed residual-network ensemble was trained on PTB-XL to classify sinus rhythm (SR), sinus bradycardia (SB), sinus tachycardia, sinus arrhythmia and atrial fibrillation. A percentile rule (10% rejection) and two rules targeting 5% selective risk (empirical; Clopper–Pearson bound) were fitted on a held-out PTB-XL fold, frozen, and evaluated internally and on 34 325 Chapman–Shaoxing/Ningbo records. Hypotheses, margins and code were pre-registered and locked before held-out inference.

*Main results.* Error without abstention was 6.55% internally and 49.41% externally. Percentile-rule coverage fell by 4.91 points (95% CI −7.15 to −2.93); the pre-registered test of a fall above 5 points was inconclusive. The registered test of the bound-based rule was not estimable; under a deviation fixed before unblinding, the rule accepted 95.20% of external records with 48.84% selective risk, 43.84 points (42.90 to 44.89) above target. Even a threshold chosen with external labels met 5% risk only at 14.3% coverage. Most errors were confident SR predictions for records labelled SB (SB recall 8.8%). In a model-free audit, 99% of sampled Chapman sinus records at 50–60 beats/min were labelled SB, against 4.4–8.5% in PTB-XL. With SR, SB and tachycardia merged, coverage was compatible with being preserved.

*Significance.* Confidence-based abstention did not detect a between-dataset difference in label definitions. Class definitions and attainable error targets should be checked on locally labelled data before relying on an abstention threshold.

**Keywords:** electrocardiography, selective prediction, abstention, dataset shift, external validation, label definition, sinus bradycardia

## 1. Introduction

In the NHS, automated ECG analysis already sits upstream of human review. NICE has recommended an ambulatory ECG monitoring service, Zio XT, as an option for people with suspected cardiac arrhythmias. In that service, proprietary software analyses and sorts the recordings, overseen by accredited cardiographic technicians, with the stated intention of reducing the time NHS staff need to analyse the data (NICE 2020). Government guidance for data-driven health technologies states that a product must be validated, usually by being tested in a setting that represents the intended population and/or environment (Department of Health and Social Care 2021). A trust adopting automated ECG interpretation therefore needs to know whether the thresholds that decide which ECGs a human sees, and the error rates quoted for them, hold on its own patients and under its own labelling conventions. This paper addresses that question with public 12-lead resting ECG datasets. It does not evaluate Zio XT or any other commercial product.

Deep learning classifiers of the 12-lead ECG perform well on the dataset they were trained on, but often worse on data from another institution, device or labelling team. A common safeguard is selective prediction (Geifman and El-Yaniv 2017, Lakshminarayanan et al 2017). The model outputs a label only when its confidence passes a threshold, and otherwise abstains and passes the record to a human reader. A threshold chosen to meet an error target on development data is an implicit promise about error at deployment. That promise holds only if the relation between confidence and correctness carries over. In a clinical simulation, referring the most uncertain ECGs to a physician raised the accuracy of the remaining automated classifications (Vranken et al 2021); whether such thresholds keep their error targets when moved between datasets is the question here.

Earlier ECG work found that rejection rates rise on external data when the rejection threshold is fixed on training data (Simão et al 2023, Barandas et al 2024). Two recent studies trained on PTB-XL and tested on Chapman-Shaoxing found that conformal coverage guarantees weakened under that shift (Abbasi et al 2026, El Allam and Hamlich 2026). We do not claim these findings as new. Our aims are narrower:

- to compare, in a pre-registered design, source-frozen abstention rules on both realised coverage and realised selective risk for five-class rhythm classification;
- to quantify how much of the failure is associated with class mix and with one class boundary;
- to report who the rules abstain on.

The question is: **when an abstention rule is fitted on the development dataset and applied unchanged to ECGs from other hospitals, do its coverage and its error target hold?** Before seeing any held-out data, we pre-registered two hypotheses:

- **H1:** the coverage of a source-percentile rule falls by more than 5 percentage points;
- **H2:** a rule with a nominal 5% risk target exceeds that target on external data by more than 2 points.

Registered results come first, then one deviation decided after registration but before held-out inference, then exploratory analyses. Each is labelled.

## 2. Methods

Reporting follows TRIPOD+AI (Collins et al 2024), as applied to the evaluation of a classification pipeline (checklist: supplementary material S1). A risk-of-bias note following PROBAST+AI is in supplementary material S2. CLAIM is not applicable. The study plan was frozen on 23 Nov 2026 as v1.0 and tagged in git (p5-prereg-v1.0), before any model was trained. It was submitted to OSF the same day and approved as a public registration on 24 Nov 2026 (doi 10.17605/OSF.IO/F726T). Training began on 24 Nov. The pre-registration discloses one point: before the freeze, label counts, headers, signal hashes and a crude heart-rate check had been inspected for both datasets, including Chapman, but no model output had been seen. All changes after the freeze are listed in the deviations log (supplementary material S3).

### 2.1 Data

**Source dataset: PTB-XL v1.0.3** (Wagner et al 2020, 2022).

- 21,799 ten-second 12-lead ECGs from 18,869 patients, recorded from October 1989 to June 1996 with Schiller devices.
- Distributed by PhysioNet (Pollard et al 2026) under CC BY 4.0.
- We used the 100 Hz signals and the recommended patient-level folds: training on folds 1 to 7, early stopping and temperature fitting on fold 8, rule fitting on fold 9, internal testing on fold 10.

**External dataset: Chapman-Shaoxing/Ningbo v1.0.0** (Zheng et al 2022, 2020a).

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

*Table 1. Analysis sets.*

| Set | Records | Patients | SR, n (%) | SB, n (%) | ST, n (%) | SA, n (%) | AFIB, n (%) | Age, median (IQR)* | Male, % |
|---|---|---|---|---|---|---|---|---|---|
| PTB-XL folds 1-7 (training) | 14,347 | 12,500 | 11,731 (81.8) | 442 (3.1) | 578 (4.0) | 537 (3.7) | 1,059 (7.4) | 61 (49-71) | 51.4 |
| PTB-XL fold 8 (tuning, temperature) | 2,048 | 1,790 | 1,672 (81.6) | 64 (3.1) | 83 (4.1) | 77 (3.8) | 152 (7.4) | 61 (49-72) | 51.8 |
| PTB-XL fold 9 (rule fitting) | 2,045 | 1,833 | 1,670 (81.7) | 64 (3.1) | 83 (4.1) | 77 (3.8) | 151 (7.4) | 62 (49-72) | 51.7 |
| PTB-XL fold 10 (internal test) | 2,047 | 1,782 | 1,673 (81.7) | 64 (3.1) | 82 (4.0) | 76 (3.7) | 152 (7.4) | 62 (50-73) | 51.7 |
| Chapman-Shaoxing/Ningbo (external) | 34,325 | n/a (no patient IDs) | 7,880 (23.0) | 15,823 (46.1) | 7,232 (21.1) | 1,626 (4.7) | 1,764 (5.1) | 58 (45-69) | 55.9 |

*PTB-XL ages above 89 are top-coded as 300 and are excluded from the median; Chapman ages outside 0-120 excluded. Sources: manifests/ptbxl_manifest.csv, manifests/chapman_manifest.csv (pinned by SHA-256 in configs/pipeline_v1.0.json), runs P5-20261124-001 (array build) and P5-20261124-018 (Chapman analysis set, 34,325 records).

### 2.2 Model

- **Architecture.** A one-dimensional residual network: four stages of two blocks, global average pooling and dropout 0.2.
- **Training.** AdamW, with early stopping on fold-8 log-loss. Hyper-parameters were chosen by a 20-configuration random search (run P5-20261124-002).
- **Confirmatory model: ensemble A.** Five networks, seeds 0 to 4 (run -003). The members' softmax outputs were averaged after temperature scaling (Guo et al 2017) fitted on fold 8 (T = 1.015).
- **Ensemble B.** Seeds 100 to 104 (run -005, T = 0.977), used only to show training variance.
- **Confidence.** The primary confidence score is the maximum class probability.
- All choices were pinned in a hashed configuration before training.

### 2.3 Abstention rules

Each rule chooses a confidence threshold on fold 9, is frozen, and is applied unchanged to fold 10 and Chapman.

- **(a) Source percentile.** The threshold is the 10th percentile of fold-9 confidence, so about 10% of source records are rejected. This mirrors fixed-rejection-rate designs in earlier ECG work (Simão et al 2023, Barandas et al 2024).
- **(b) Empirical target risk.** On a fixed grid from 0.99 down to 0.40, the loosest threshold whose empirical selective risk on fold 9 is at most α, with at least 100 records accepted.
- **(c) Clopper-Pearson upper bound.** As (b), but the one-sided 90% Clopper-Pearson upper bound (Clopper and Pearson 1934) on selective risk must be at most α. This gives a nominal guarantee on the source distribution.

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
- AURC, and AUGRC (Traub et al 2024) normalised by each dataset's no-abstention error, for the primary score and for two secondary scores (single-model maximum probability, ensemble mutual information).
- An oracle threshold chosen on each dataset's own labels: the largest coverage (cuts only where the score changes, at least 100 accepted) with realised selective risk at most α. It is not deployable.
- Referral workload per 1,000 ECGs.
- Per-class coverage and risk.
- Bootstrap intervals for these use B = 1,000.

**Pre-registered secondary and exploratory analyses (no error-rate claims).**

- **H3 (R; differences R\*):** abstention and selective risk of rules (a) to (c) by age band and sex. Abstention is standardised to the fold-10 class mix (run -028). The registered subgroup differences (F − M; each age band − 40–64) with bootstrap intervals were computed in run P5-20261125-009 (PTB-XL resampled by patient, Chapman by record, B = 2,000). That run also adds class-standardised selective risk (P).
- **S1 (R):** abstention on records outside the analysis set.
- **S2 (R):** rule (b) refitted on 100, 250 or 500 labelled Chapman records.
- **S3 (R, pre-registered secondary task; intervals R\*):**
  - \(i) three-class task: SR, SB and ST merged into "regular sinus";
  - \(ii) AF against the rest;
  - rules are refitted on fold 9; intervals come from the registered bootstrap (run P5-20261125-003).
- **Mechanism.**
  - Confusion matrices and per-class recall (R\*).
  - A label-only analysis (P, Figure 3): the share of SR/SB/ST records labelled SB in each heart-rate bin. It uses the heart-rate audit sample drawn before unblinding (run P5-20261121-006; 400 records per class and dataset, weighted to each dataset's class mix) and no model output.
  - Predicted SB by measured heart rate (P, Figure 4).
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
- **Container.** The analysis environment is defined in container/Dockerfile with pinned library versions; the published image is [IMAGE: ghcr.io/jkayay/ecg-selective-prediction-audit:p5-submission-v1, digest to be recorded after the build workflow runs].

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

**H2 under deviation D1: supported.** On Chapman, rule (c) accepted 95.20% of records with 48.84% selective risk (Figure 1, left). It exceeded its 5% target by 43.84 points (confirmatory interval 42.90 to 44.89).

![**Figure 1.** Risk-coverage curves of ensemble A on PTB-XL fold 10 (blue, solid) and Chapman (orange, dashed), for the five-class task (left) and the three-class task with SR, SB and ST merged (right). Markers show the thresholds frozen on fold 9 for rule (a) (circle) and rule (c) (square). Sources: runs P5-20261124-014, P5-20261124-018, P5-20261124-004, P5-20261125-003.](../figures/fig1_risk_coverage.png){width=16cm}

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

![**Figure 2.** Row-normalised confusion matrices of ensemble A (no abstention) on PTB-XL fold 10 and Chapman; cells show the row proportion and the count. Sources: runs P5-20261124-014, P5-20261124-018.](../figures/fig2_confusion.png){width=16cm}

**Labels by heart rate, no model (Figure 3; P).** In PTB-XL, records labelled SB dominate below 50 beats per minute. At 50–55 and 55–60 beats per minute, only 8.5% and 4.4% of weighted SR/SB/ST records are labelled SB. In Chapman the corresponding shares are 100% and 98.9%, falling to 13.2% at 60–65. In the sample, 19.3% of PTB-XL SR records had a measured rate below 60 beats per minute, against 1.3% of Chapman SR records. This is consistent with PTB-XL labelling sinus bradycardia at a lower rate cut-off (near 50 beats per minute) than Chapman (near 60).

![**Figure 3.** Share of records labelled sinus bradycardia among records labelled SR, SB or ST, by measured heart rate, in the heart-rate audit sample (quality-filtered; manifests/hr_check_records.csv, run P5-20261121-006) weighted to each dataset's class mix. No model output is used. Bins with fewer than 5 sampled records are not shown. Post hoc (written after unblinding). Source: run P5-20261125-005.](../figures/fig4_hr_labels.png){width=16cm}

Some caveats:

- Heart rate here comes from our own R-peak detector on a sample.
- We did not check either dataset's labelling protocol.
- The lowest bin (< 45 beats per minute) contains few records and is likely affected by detector error.
- The pre-registration had read a cruder version of this check as "consistent with a cohort difference rather than an obvious label-construct failure". The finer binning reported here was done after unblinding.

**Predictions by heart rate (Figure 4; P).** Model behaviour matches the label pattern. Ensemble A predicted SB for most Chapman SB records below 50 beats per minute (25 of 32 in the sample). It rarely did so at 50–60 beats per minute. Only 15 PTB-XL fold-10 SB records fall at 50–60 beats per minute, so the PTB-XL side of Figure 4 is imprecise.

![**Figure 4.** Share of records predicted SB by ensemble A against measured heart rate, among records labelled SR or SB in the heart-rate audit sample (quality-filtered; manifests/hr_check_records.csv, run P5-20261121-006) that fall in PTB-XL fold 10 or the Chapman analysis set. Bins with fewer than 5 records are not shown. Sources: runs P5-20261124-014, P5-20261124-018. Post hoc (written after unblinding).](../figures/fig3_heart_rate.png){width=16cm}

**Weighting to the source class mix (R).** Chapman is 46.1% SB against 3.1% in PTB-XL. With weights re-estimated in each bootstrap replicate (plain, unwidened interval), V(c) was 1.79 points (0.95 to 2.71) and Δcov(a) +1.46 (0.20 to 2.79). Read against the registered table as a sensitivity analysis, V(c) is inconclusive against Y = 2. Under the source mix, SB (3.1% weight, 92.0% risk among accepted) and SA (3.7% weight, 84.5%) contribute similarly to the residual weighted risk. The size of the unweighted five-class violation is associated mainly with the combination of SB disagreement and Chapman's high SB share.

### 3.4 Tasks without the rate boundary (S3, pre-registered secondary; exploratory, no error-rate claim)

**Three-class task (S3 i).** SR, SB and ST were merged into "regular sinus", and the rules were refitted on fold 9. Rule (c) did not bind at 5%, so the ladder set α = 2% (Y = 0.8 points). Results (Figure 1, right; run P5-20261125-003):

- Rule (c) coverage was 87.69% on both fold 10 and Chapman, with selective risk 1.39% and 1.31%.
- V(c) on Chapman was −0.69 points (confirmatory interval −1.92 to 1.15): inconclusive against Y = 0.8.
- Rule (a): Δcov −0.51 (−2.57 to 1.29). By the registered table this contradicts a fall of more than 5 points.

So, on this task, the data are compatible with rule (a)'s coverage being preserved. They are also compatible with the risk target holding, but do not establish it.

**AF against the rest (S3 ii).** Rule (c) did not bind at 5% or at 2%, so H2 is not estimable. Rule (a) coverage fell by 6.00 points (−8.33 to −3.83; H1 inconclusive), while its selective risk fell from 0.33% to 0.01%. Coverage loss under a percentile rule therefore appeared on a task with no rate boundary too. For rule (a), the extra abstentions came with fewer errors, not more, which looks like conservatism rather than a safety failure. Rules (b) and (c) did not bind, accepted every record, and their error rose from 1.03% on fold 10 to 2.55% on Chapman, above α = 2%.

### 3.5 Who the rules abstain on (H3, exploratory)

*Table 5. Abstention and selective risk of rule (c) by subgroup (run P5-20261124-028; differences in the text from run P5-20261125-009).*

| Dataset | Variable | Level | n | Abstention, class-standardised % [95% CI] | Selective risk % [95% CI] | Classes with < 50 records |
|---|---|---|---|---|---|---|
| PTB-XL fold 10 | age band | 40-64 | 823 | 1.4 [0.6, 2.3] | 5.3 [3.7, 6.9] | SB, ST, SA, AFIB |
| PTB-XL fold 10 | age band | 65-89 | 919 | 3.7 [2.5, 4.9] | 4.8 [3.5, 6.3] | SB, ST, SA |
| PTB-XL fold 10 | age band | <40 | 277 | 1.8 [0.7, 3.3] | 7.5 [4.5, 10.6] | SB, ST, SA, AFIB |
| PTB-XL fold 10 | sex | F | 989 | 2.7 [1.7, 3.7] | 5.3 [3.9, 6.8] | SB, ST, SA |
| PTB-XL fold 10 | sex | M | 1,058 | 2.6 [1.7, 3.6] | 5.5 [4.2, 7.0] | SB, ST, SA |
| Chapman | age band | 40-64 | 15,947 | 1.2 [0.9, 1.4] | 53.3 [52.5, 54.0] | none |
| Chapman | age band | 65-89 | 11,915 | 2.6 [2.1, 3.0] | 45.6 [44.7, 46.5] | none |
| Chapman | age band | <40 | 6,461 | 5.9 [5.1, 6.8] | 43.3 [42.0, 44.6] | AFIB |
| Chapman | sex | F | 15,124 | 2.3 [2.0, 2.6] | 42.8 [42.0, 43.5] | none |
| Chapman | sex | M | 19,197 | 3.2 [2.8, 3.7] | 53.7 [52.9, 54.4] | none |

Source: run P5-20261124-028 (rule (c), frozen threshold). Class-standardised to the fold-10 class mix. Exploratory. The PTB-XL fold-10 band aged 90 and over (28 records) is below the journal's 30-subject guideline and is reported only in supplementary material S6.

 In fold 10 almost every age and sex cell has fewer than 50 records of at least one class, so fold-10 subgroup estimates are imprecise and their percentile intervals are unstable.

Rule (c), differences with 95% bootstrap intervals:

- **Fold 10.** Class-standardised abstention: women minus men 0.07 points (−1.29 to 1.50); 65–89 minus 40–64 2.28 (0.81 to 3.89); under 40 minus 40–64 0.41 (−0.92 to 2.03). The 90-and-over band (28 records) is reported only in supplementary material S6 and is not interpreted.
- **Chapman, abstention.** Women minus men −0.94 points (−1.43 to −0.41); under 40 minus 40–64 4.77 (3.88 to 5.73); 65–89 minus 40–64 1.41 (0.92 to 1.93). No closed-set Chapman records are aged 90 or over.
- **Chapman, selective risk.** The crude difference between women and men was −10.90 points (−11.97 to −9.87). Standardised to the fold-10 class mix (post hoc), it was −0.33 (−0.79 to 0.10). SB made up 52.2% of men's records and 38.3% of women's. Within classes (post hoc, run P5-20261125-011), women had higher selective risk than men for SB (94.45% vs 90.63%; difference 3.82 points, 3.00 to 4.65) and similar risk for SA (difference 1.70, −2.53 to 5.62). The crude sex gap is therefore largely associated with class mix. The fold-10 standardisation down-weights SB, where most errors are, so it does not show that within-class accuracy is the same. Abbasi and colleagues also report lower conformal coverage in Chinese men (Abbasi et al 2026). Whether that gap has the same explanation cannot be judged from their abstract. The under-40 band had higher class-standardised risk than 40–64 (4.18 points, 3.32 to 5.03).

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

- **Coverage.** The source-percentile rule lost about 5 points of coverage. This agrees in direction with earlier ECG studies (Simão et al 2023, Barandas et al 2024) but is much smaller than the rises in rejection they reported (to roughly 32% to 51% in (Simão et al 2023) and from about 21% to 32–39% in (Barandas et al 2024), with different datasets and scores). Our registered margin test was inconclusive.
- **Error.** The risk-target rules accepted almost every record while selective risk rose from about 5% to about 49%. The registered test of this was not estimable. Under a deviation fixed before unblinding, and in the two models where the registered test was estimable, the target was exceeded by more than 30 points.
- **Calibration.** Discrimination fell less than calibration (SB AUROC 0.95), but calibration collapsed. Even a threshold chosen on Chapman labels met the 5% target only by referring 86% of records.
- **In-distribution.** Rules (b) and (c) already slightly exceeded the 5% target on fold 10 (risk 6.43% and 5.42%), within the uncertainty of fitting on about 1,800 records. The gate did not fire, but the nominal guarantee is fragile even without shift.

Most excess error consisted of confident SR predictions for records Chapman labels SB, at 50–60 beats per minute. In a label-only analysis, the two datasets appear to assign that heart-rate range to different classes. A rule that uses only the model's confidence did not detect errors the model was confident about; the score retained some ranking ability (SB AUROC 0.951), but only at very strict thresholds.

The result splits into parts:

- Removing the SR/SB/ST boundary was compatible with preserved coverage. Re-weighting to the source class mix brought the risk violation close to the margin.
- What remains (an inconclusive risk test in the three-class task, and a 6-point coverage fall for AF against the rest) shows that boundary and class mix are not the whole story.

We present the label-definition explanation as consistent with the evidence, not as proven.

### 4.2 Relation to earlier work

Two PTB-XL to Chapman studies report that conformal guarantees weaken under this shift, and we agree in direction. Abbasi and colleagues evaluated a four-class classifier on 2,289 Chapman records and 1,990 Georgia records. Split-conformal coverage fell from 0.901 to 0.758 and 0.722, and expected calibration error rose. Local AF risk control certified auto-clearing of 68% of held-out ECGs in China but abstained in the US cohort (Abbasi et al 2026). El Allam and Hamlich controlled per-class false-negative rates with exact binomial bounds; macro class coverage fell from 94.3% to 45.5% under the shift (El Allam and Hamlich 2026). Both studies control coverage or false-negative rates for prediction sets, often with local labels, and both cite the earlier 10 646-patient Chapman database (Zheng et al 2020b) rather than the 45 152-record database used here (Zheng et al 2022). A third recent study transferred ECG models from PTB-XL to Chapman–Ningbo with label-efficient fine-tuning and deliberately left isolated rate-only findings such as sinus bradycardia unmapped (Wang and Lu 2026); it did not evaluate abstention. Our focus is different: the selective risk of source-frozen rules for single-label rhythm classification, on the full 34,325-record closed set. Our additions:

- a pre-registered comparison of source-frozen rules on realised selective risk;
- a decomposition in which most of the five-class failure is associated with one class boundary and the external class mix, supported by a label-only heart-rate analysis;
- an oracle analysis showing that, with this score, the 5% target can be met on Chapman only by referring about 86% of records.

Abbasi and colleagues report that local recalibration with about 50 labelled ECGs restored conformal coverage, with wide variability (Abbasi et al 2026). Our S2 analysis does not contradict this: coverage recalibration and risk targets are different problems. It does show that, here, recalibrating a risk target on a small labelled sample did not recover useful coverage when the target is met only at a very strict threshold. [AUTHOR: confirm this paragraph against the full texts of Abbasi et al (2026) and El Allam and Hamlich (2026) before submission.]

Rules (b) and (c) behaved almost identically (C1). In practice the comparison is between a fixed rejection rate and a risk target, rather than among three distinct rules.

### 4.3 Implications

For anyone evaluating an ECG classifier for a new setting:

1. **Source figures transfer poorly.** An abstention threshold and its source-site error rate say little about error where label definitions or the class mix differ.
2. **Compare class definitions first.** The class definitions behind the labels, such as the heart-rate cut-off for bradycardia, should be compared with local practice before any figures are trusted. A simple check is to plot predicted class against measured heart rate on local data.
3. **Validate locally.** Local validation on the deploying site's own labelled data is needed. It should include an attainability check: at what coverage, if any, a threshold meets the target.

These findings come from public research data and describe no product. The models are research artefacts and are not clinically validated or suitable for patient care.

### 4.4 Limitations

- **One pair of datasets, one direction.** Germany 1989–1996 to China, so era, country, device and labelling team are all confounded. Other pairings may behave differently.
- **The headline is a disagreement with a reference label.** The five-class excess measures disagreement with Chapman's labels, which appear to follow a different convention; it is not evidence about clinical accuracy. The pre-registration anticipated an excess and did not treat it as a discovery. The three-class task is reported alongside it for this reason.
- **Label definitions are inferred.** The heart-rate cut-off explanation rests on our own heart-rate measurement in a sample and on model behaviour, not on either dataset's labelling protocol. The finer analysis was post hoc, and it reverses the pre-registration's preliminary reading.
- **No patient identifiers in Chapman.** We used a widened interval, as registered, which may be too wide or too narrow.
- **Registered H2 not estimable.** The supported H2 for the confirmatory model depends on D1, which was decided after registration but before unblinding. Estimability varied across models (Table 3).
- **Secondary outcomes were not in the locked code.** They were computed after unblinding by code that follows the registered definitions.
- **Label noise.** PTB-XL labels were partly machine-generated, which is why the validated-only variant was included.
- **One model family.** We used one architecture and three confidence scores. Other uncertainty methods were not tested.
- **Subgroups.** Only age and sex were available. Small cells are imprecise, and Chapman subgroup risks are crude.

## 5. Conclusion

Abstention thresholds fitted on PTB-XL did not hold their error target on Chapman-Shaoxing/Ningbo. The excess error was large and confident. It was concentrated where the two datasets appear to draw the sinus rhythm/bradycardia boundary at different heart rates, and it was amplified by how common bradycardia labels are at the external sites. Confidence-based abstention did not detect it here. Before an abstention threshold is relied on in a new setting, its class definitions should be compared with local practice, and whether it can meet its target should be checked on locally labelled data.

---

## Acknowledgements

The author thanks the creators of PTB-XL and the Chapman–Shaoxing/Ningbo database, and PhysioNet, for making the data openly available.

*AI disclosure.* During the preparation of this manuscript, the author used Claude (Anthropic; Claude Opus 5.5) to support analysis code writing, literature searching, drafting and internal critical review of the manuscript. The author reviewed, validated and critically assessed all AI-assisted outputs and takes full responsibility for the content of the manuscript. Every number in the paper comes from a logged analysis run in the public repository, and every cited source was checked against the original.

## Ethical statement

This study is a secondary analysis of two openly available, de-identified ECG datasets distributed by PhysioNet under the Creative Commons Attribution 4.0 licence. No new data were collected from human participants, and no attempt was made to identify individuals. [AUTHOR: confirm that no institutional ethics approval was sought or required for secondary analysis of public de-identified data, and add the institution's wording if you have one.]

*Sex and gender (SAGER).* Sex as recorded in each dataset (female or male) was considered as a biological variable: abstention and selective risk are reported by sex, with class-standardised estimates and bootstrap intervals (section 3.5). Gender was not recorded in either dataset and was not studied. The analysis sets were 51.5% male (PTB-XL) and 55.9% male (Chapman–Shaoxing/Ningbo; sex missing for 4 records); this reflects the source datasets.

*Patient and public involvement.* There was no patient or public involvement in this study.

## Data availability statement

The data that support the findings of this study are openly available at the following URL/DOI: PTB-XL, https://doi.org/10.13026/kfzx-aw45; Chapman–Shaoxing/Ningbo, https://doi.org/10.13026/wgex-er52. Model outputs (per-record scores and logits), trained weights and all run records are openly available at [REPOSITORY URL] (git tags p5-prereg-v1.0, p5-lock1, p5-lock2 and p5-submission-v1).

## Code availability

All code, configuration, lock files and the container definition are available at [REPOSITORY URL] under the [LICENCE: Apache-2.0 recommended] licence. The pre-registration is at https://doi.org/10.17605/OSF.IO/F726T.

## Funding

This research received no specific grant from any funding agency or commercial organisation. The author paid for all cloud compute personally.

## Conflict of interest

The author declares no competing interests. No company, product or funder had any role in the design, analysis or reporting of this study, and no commercial product was evaluated.

## Author contributions (CRediT)

Ayodele Kolawole: conceptualisation, methodology, software, formal analysis, investigation, data curation, writing (original draft, review and editing), visualisation, project administration.

## References

Abbasi T, Khan A A and Mehmood U H 2026 Local conformal auditing exposes and restores reliability of AI-ECG atrial fibrillation detection under external deployment shift *Heart Rhythm* (online ahead of print) https://doi.org/10.1016/j.hrthm.2026.10.064 [AUTHOR: second author's name is "Ali Abbas Khan" on the publisher page and "Abbas A" in PubMed; follow the publisher]

Barandas M, Famiglini L, Campagner A, Folgado D, Simão R, Cabitza F and Gamboa H 2024 Evaluation of uncertainty quantification methods in multi-label classification: a case study with automatic diagnosis of electrocardiogram *Inf. Fusion* **101** 101978

Clopper C J and Pearson E S 1934 The use of confidence or fiducial limits illustrated in the case of the binomial *Biometrika* **26** 404–13 https://doi.org/10.1093/biomet/26.4.404

Collins G S *et al* 2024 TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods *BMJ* **385** e078378 https://doi.org/10.1136/bmj-2023-078378

Department of Health and Social Care 2021 A guide to good practice for digital and data-driven health technologies (first published 5 September 2018, updated 19 January 2021) https://www.gov.uk/government/publications/code-of-conduct-for-data-driven-health-and-care-technology/initial-code-of-conduct-for-data-driven-health-and-care-technology (accessed 28 November 2026)

El Allam O and Hamlich M 2026 Per-class conformal risk control for multi-label ECG classification: achieving clinically-justified false negative rate guarantees *Physiol. Meas.* **47** 105021 https://doi.org/10.1088/1361-6579/aeb3c6

Geifman Y and El-Yaniv R 2017 Selective classification for deep neural networks *Advances in Neural Information Processing Systems 30 (NeurIPS 2017)* (arXiv:1705.08500)

Guo C, Pleiss G, Sun Y and Weinberger K Q 2017 On calibration of modern neural networks *Proc. 34th Int. Conf. on Machine Learning (PMLR vol 70)* pp 1321–30

Lakshminarayanan B, Pritzel A and Blundell C 2017 Simple and scalable predictive uncertainty estimation using deep ensembles *Advances in Neural Information Processing Systems 30 (NeurIPS 2017)* (arXiv:1612.01474)

NICE 2020 Zio XT for detecting cardiac arrhythmias. HealthTech guidance HTG562 (published 1 December 2020) https://www.nice.org.uk/guidance/htg562 (accessed 28 November 2026)

Pollard T, Moody B E, Lehman L, Gow B, Fernandes C, Xie C, Johnson A, Mark R G and Heldt T 2026 PhysioNet as a global platform for biomedical research *Nature Health* https://doi.org/10.1038/s44360-026-00096-z

Simão R, Barandas M, Belo D and Gamboa H 2023 Study of uncertainty quantification using multi-label ECG in deep learning models *Proc. 16th Int. Joint Conf. on Biomedical Engineering Systems and Technologies (BIOSTEC 2023) vol 4: BIOSIGNALS* pp 252–9

Traub J, Bungert T J, Lüth C T, Baumgartner M, Maier-Hein K H, Maier-Hein L and Jaeger P F 2024 Overcoming common flaws in the evaluation of selective classification systems (arXiv:2407.01032)

Vranken J F, van de Leur R R, Gupta D K, Juarez Orozco L E, Hassink R J, van der Harst P, Doevendans P A, Gulshad S and van Es R 2021 Uncertainty estimation for deep learning-based automated analysis of 12-lead electrocardiograms *Eur. Heart J. Digit. Health* **2** 401–15 https://doi.org/10.1093/ehjdh/ztab045

Wagner P, Strodthoff N, Bousseljot R-D, Kreiseler D, Lunze F I, Samek W and Schaeffter T 2020 PTB-XL, a large publicly available electrocardiography dataset *Sci. Data* **7** 154 https://doi.org/10.1038/s41597-020-0495-6

Wagner P, Strodthoff N, Bousseljot R, Samek W and Schaeffter T 2022 PTB-XL, a large publicly available electrocardiography dataset (version 1.0.3) *PhysioNet* https://doi.org/10.13026/kfzx-aw45

Wang Y and Lu Y 2026 Label-efficient cross-population transfer learning for electrocardiographic risk stratification: evaluation across German, Chinese and US cohorts *Front. Cardiovasc. Med.* https://doi.org/10.3389/fcvm.2026.1928354

Zheng J, Chu H, Struppa D, Zhang J, Yacoub S M, El-Askary H, Chang A, Ehwerhemuepha L, Abudayyeh I, Barrett A S, Fu G, Yao H, Li D, Guo H and Rakovski C 2020a Optimal multi-stage arrhythmia classification approach *Sci. Rep.* **10** 2898 https://doi.org/10.1038/s41598-020-59821-7

Zheng J, Zhang J, Danioko S, Yao H, Guo H and Rakovski C 2020b A 12-lead electrocardiogram database for arrhythmia research covering more than 10,000 patients *Sci. Data* **7** 48 https://doi.org/10.1038/s41597-020-0386-x

Zheng J, Guo H and Chu H 2022 A large scale 12-lead electrocardiogram database for arrhythmia study (version 1.0.0) *PhysioNet* https://doi.org/10.13026/wgex-er52
