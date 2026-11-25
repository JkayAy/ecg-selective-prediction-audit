# Do abstention thresholds for ECG rhythm classifiers survive a change of hospital? A pre-registered audit from PTB-XL to Chapman-Shaoxing/Ningbo

**Draft v0.1, 25 Nov 2026. Not for circulation.** British English. Every number below is taken from a logged run named in the text, table or figure caption. Items in square brackets are placeholders that need an author decision or a check.

Author: Ayodele Kolawole [AFFILIATION: author decision], ORCID [ORCID]. Pre-registration: doi 10.17605/OSF.IO/F726T. Code and lock files: [REPOSITORY URL, tag p5-lock2].

---

## Abstract

**Background.** Automated ECG classifiers are often deployed with an abstention rule: records the model is unsure about are passed to a human reader. The threshold for abstaining is set on data from the development site, and it is not known how far its coverage and error guarantees hold at a new site.

**Methods.** We trained a five-seed ensemble of one-dimensional residual networks on PTB-XL (folds 1 to 7) to classify five rhythm classes (sinus rhythm, sinus bradycardia, sinus tachycardia, sinus arrhythmia, atrial fibrillation). Three abstention rules were fitted on PTB-XL fold 9 and frozen: (a) a source percentile rule that rejects 10% of source records, (b) an empirical target-risk rule and (c) a one-sided Clopper-Pearson upper-bound rule, both targeting 5% selective risk. Their coverage and selective risk were measured on PTB-XL fold 10 (internal) and on 34,325 records from Chapman-Shaoxing/Ningbo (external). Hypotheses, margins, the bootstrap and the decision rules were pre-registered and frozen before any held-out inference; analysis code was locked with two pushed git tags.

**Results.** Without abstention, error was 6.55% on fold 10 and 49.41% on Chapman. Rule (a) coverage fell by 4.91 percentage points (95% CI −7.15 to −2.93), which leaves the pre-registered hypothesis of a fall of more than 5 points inconclusive. The registered test of rule (c) was not estimable, because the rule did not bind in 6.15% of bootstrap replicates of the source data, a fact known before unblinding. Under a deviation fixed before held-out inference, rule (c) exceeded its 5% risk target on Chapman by 43.84 points (95% CI 42.90 to 44.89); its selective risk was 48.84% at 95.20% coverage. Of all Chapman errors, 86.1% were confusions between sinus rhythm, bradycardia and tachycardia. In an exploratory three-class task that merges those classes, the frozen rules kept their coverage and risk (rule (c): 87.69% coverage at both sites; risk 1.39% and 1.31%).

**Conclusions.** In this audit, abstention rules fitted on the development site did not protect against a large rise in error at a new site. Most of the excess error was associated with a likely difference in how the two datasets define sinus bradycardia, which a confidence-based rule cannot detect. Local validation with locally labelled ECGs is needed before any abstention threshold is relied on at a new site. These are research findings on public data; the models are not clinically validated.

**Keywords:** electrocardiogram; selective prediction; abstention; dataset shift; external validation; label definition; PTB-XL.

---

## 1. Introduction

[NHS PROBLEM STATEMENT: one concrete problem an NHS trust, clinician or patient group faces that this paper informs, from a source the author has verified. Candidate framing (no statistic attached until sourced): trusts that buy or pilot automated ECG interpretation receive thresholds and performance figures set on someone else's data, and need to know whether "the model abstains when unsure" protects them at their own site.]

Deep learning classifiers of the 12-lead ECG perform well within the dataset they were trained on, but performance often falls when they are moved to data from another institution, recording system or labelling team. One common safeguard is selective prediction: the model outputs a label only when its confidence passes a threshold and otherwise abstains, passing the record to a human reader [1,2]. A threshold chosen to give a target error rate on development data is an implicit promise about error at the deployment site. That promise only holds if the relation between confidence and correctness carries over.

Earlier work on ECG uncertainty found that rejection rates rise on external data when a rejection threshold is fixed on training data [3,4]. Two recent studies trained on PTB-XL and tested on Chapman-Shaoxing found that conformal coverage guarantees fell under that shift [5,6] (both known to us at abstract level only; see Limitations). What has not, to our knowledge, been reported is a pre-registered comparison of several source-frozen abstention rules on both realised coverage and realised selective risk for five-class rhythm classification, together with an analysis of where the excess error comes from and who the rules abstain on.

This paper asks one question: **when an abstention rule for ECG rhythm classification is fitted on the development site and applied unchanged at another hospital, do its coverage and its error target hold?** We pre-registered two hypotheses before seeing any held-out data: that the coverage of a source-percentile rule would fall by more than 5 percentage points (H1), and that a rule with a nominal 5% risk guarantee would exceed that target at the external site by more than 2 points (H2). We report the registered results first, then one deviation decided before unblinding, then exploratory analyses, each labelled.

## 2. Methods

Reporting follows TRIPOD+AI [7] where it applies to an evaluation of an existing classification pipeline; the checklist is in Supplement S[n] [CHECKLIST: to be completed]. The study plan was registered on OSF before any training (doi 10.17605/OSF.IO/F726T, frozen as v1.0 on 23 Nov 2026). All changes after the freeze are listed in the deviations log (Supplement S[n]).

### 2.1 Data

**Source.** PTB-XL v1.0.3 [8], 21,799 ten-second 12-lead ECGs from 18,869 patients recorded in Germany between 1989 and 1996, distributed by PhysioNet [9] under CC BY 4.0. We used the 100 Hz signals and the dataset's recommended patient-level folds, so no patient appears in more than one fold. Folds 1 to 7 were used for training, fold 8 for early stopping and temperature fitting, fold 9 for fitting the abstention rules and fold 10 as the internal test set.

**External.** Chapman-Shaoxing/Ningbo, the "large scale 12-lead electrocardiogram database for arrhythmia study" v1.0.0 [10,11], 45,152 ten-second ECGs at 500 Hz from Shaoxing People's Hospital and Ningbo First Hospital, China, distributed by PhysioNet under CC BY 4.0. Signals were resampled to 100 Hz (polyphase, factor 1/5) and z-scored per lead in the same way as PTB-XL.

**Labels.** Each record was mapped to one of five rhythm classes (SR, SB, ST, SA, AFIB) by a label map fixed in the pre-registration (SNOMED codes for Chapman, SCP codes for PTB-XL). Records with no mapped class, more than one mapped class, or (Chapman) an identical-signal duplicate were excluded from the primary analysis set and analysed separately (S1 and sensitivity analyses). One Chapman record with a malformed header (JS01052) was excluded as unreadable. Table 1 describes the analysis sets.

**Licences and commercial use.** Both datasets are CC BY 4.0, which permits commercial use with attribution. The trained weights and logits are released with the code (release asset on tag p5-lock2, SHA-256 88c6ee2b…).

*Table 1 (docs/tables/table1_datasets.md) is inserted here.*

### 2.2 Model

A one-dimensional residual network (four stages of two residual blocks, global average pooling, dropout 0.2) was trained with AdamW and early stopping on fold-8 log-loss. Hyper-parameters were chosen by a 20-configuration random search on folds 1 to 7 and 8 (run P5-20261124-002). The confirmatory model is ensemble A: five networks with seeds 0 to 4 (run P5-20261124-003), whose averaged probabilities were temperature-scaled on fold 8 (T = 1.015) [13]. A second ensemble (B, seeds 100 to 104, run -005, T = 0.977) was trained only to show training variance. Every architecture and training choice was pinned in a hashed configuration file before training. Confidence is the maximum class probability.

### 2.3 Abstention rules

All three rules choose a confidence threshold on fold 9, are frozen, and are then applied without change to fold 10 and Chapman.

- **(a) Source percentile.** Threshold at the 10th percentile of fold-9 confidence, so about 10% of source records are rejected. This reproduces the common practice in earlier ECG studies [3,4].
- **(b) Empirical target risk.** Scanning a fixed grid from 0.99 down to 0.40, the loosest threshold whose empirical selective risk on fold 9 is at most α, with at least 100 accepted records.
- **(c) Clopper-Pearson upper bound.** As (b), but requiring the one-sided 90% Clopper-Pearson upper bound [12] on selective risk to be at most α. This gives a nominal guarantee on the source distribution.

A rule is "not binding" when even the loosest grid threshold (0.40) meets its criterion, so it constrains nothing, and "not attainable" when no threshold with at least 100 accepted records meets it.

Rules (b) and (c) were fitted on one record per patient of fold 9. The registered α was 5%; a pre-registered ladder lowers it to 2% (with the margin Y scaled from 2 to 0.8 points) only if rule (c) does not bind at 5% on the frozen fit. At 5% it bound at threshold 0.61 (fold-9 coverage 96.6%, risk 4.05%; run -004), so α stayed at 5% for the primary task.

### 2.4 Outcomes, hypotheses and decision rules

Coverage is the share of records accepted; selective risk is the error rate among accepted records. For each rule, the coverage gap is Δcov = coverage on Chapman − coverage on fold 10. Target violation is V = selective risk − α.

- **H1.** Δcov of rule (a) is below −5 points (margin X = 5). Supported if the upper 97.5% limit of the confirmatory interval is below −5; refuted if the lower limit is above −5; otherwise inconclusive.
- **H2.** Rule (c) exceeds its target on Chapman by more than Y = 2 points. A pre-registered gate first checks fold 10: if the plain interval of V10(c) lay wholly above 0, H2 would have used the transfer-specific statistic V(c) − V10(c). The gate did not fire (see Results), so H2 uses V(c) on Chapman.
- **H2 estimability.** H2 is "not estimable" if more than 2.5% of bootstrap replicates give rule (c) "not binding" or "not attainable".
- **C1 (descriptive).** V(b) − V(c), and coverage(b) − coverage(c), on Chapman.

H1 and H2 are each tested at one-sided 0.025, so the family-wise error is at most 0.05 by the union bound.

**Uncertainty.** Percentile bootstrap, B = 2,000, seeded with SeedSequence(2000). In each replicate fold 9, fold 10 and Chapman are resampled, the patient subsample of fold 9 is redrawn, the rules are refitted and then applied, so the interval covers the whole procedure, not just the evaluation. The ensemble is held fixed; ensemble B shows training variance. Chapman has no patient identifiers and the documentation does not rule out repeat recordings (87 identical-signal pairs were found), so, as registered, the confirmatory interval is the bootstrap interval widened by a factor of √2 about its median. The plain interval is reported beside it.

### 2.5 Deviation D1

Before any fold-10 or Chapman inference, running the registered bootstrap on fold 9 alone showed rule (c) "not binding" in 123 of 2,000 replicates (6.15%; scripts/fold9_exclusion_share.py). The registered H2 was therefore bound to be "not estimable", whatever the external data showed. The cause is that the frozen model's fold-9 error (5.23%) is close to α. On 24 Nov 2026, still before held-out inference, the author decided to keep the registered H2 and report it first, and to add a deviation analysis (D1) in which not-binding replicates keep the procedure's own output (threshold 0.40, the last grid value) instead of being dropped. Everything else is unchanged. The rationale is that "not binding" is a defined output of the registered procedure. D1 is labelled wherever it appears.

### 2.6 Lock procedure

Analysis code, configuration, manifests, checkpoints and frozen thresholds were hashed into a lock file and pushed as git tag p5-lock1 before fold-10 inference, and again as p5-lock2 before Chapman inference. The data loader refuses any held-out split unless both locks verify against the pushed tag.

### 2.7 Exploratory and sensitivity analyses

These were specified before unblinding, except where marked "written after unblinding".

- **H3 (subgroups).** Abstention and selective risk of rule (c) by age band and sex, with abstention standardised to the fold-10 class mix (run -028).
- **S1.** Abstention of rule (c) on records outside the analysis set: flutter-coded, multi-class and no-class records.
- **S2.** Refitting rule (b) on 100, 250 or 500 labelled Chapman records (small-label recalibration).
- **S3.** (i) A three-class task merging SR, SB and ST into "regular sinus", with rules refitted on fold 9; (ii) AFIB against the rest. Bootstrap intervals for S3 were computed by a script written after unblinding (run P5-20261125-003) that applies the registered bootstrap unchanged.
- **Mechanism.** Confusion matrices and the share of records predicted SB by measured heart rate, using a pre-unblinding heart-rate audit sample (run P5-20261121-006).
- **Sensitivities.** Temperature scaling off; α of 2% and 10%; importance weighting of Chapman to the fold-10 class mix; a label-set-correct analysis adding multi-class records; duplicate handling; and two training variants, class-weighted loss and training on human-validated PTB-XL labels only, each with its own search and five-seed ensemble. The registered confirmatory code was run unchanged on the variants (written after unblinding: the decision to run them was registered; running the confirmatory code on them was not).

### 2.8 Compute and reproducibility

Training and inference ran on one rented RTX 4090 GPU (PyTorch 2.8.0, CUDA 12.8). A GPU determinism check gave bit-identical weights for repeated seeds. Each run writes a run record with the git commit, input and output SHA-256 hashes and library versions. The full pipeline is containerised [CONTAINER: confirm image tag].

## 3. Results

### 3.1 Registered results

Ensemble A had a no-abstention error of 6.55% on fold 10 and 49.41% on Chapman (runs -014, -018). Table 2 gives the frozen thresholds and point values; Table 3 gives the hypothesis tests.

*Table 2. Frozen rules, ensemble A, five-class task, α = 5% (run P5-20261124-026).*

| Rule | Threshold | Coverage fold 10, % | Coverage Chapman, % | Δcov, points | Selective risk fold 10, % | Selective risk Chapman, % |
|---|---|---|---|---|---|---|
| (a) source percentile | 0.824 | 90.43 | 85.51 | −4.91 | 3.62 | 47.97 |
| (b) empirical target risk | 0.50 | 99.51 | 98.72 | −0.79 | 6.43 | 49.16 |
| (c) Clopper-Pearson | 0.61 | 97.31 | 95.20 | −2.11 | 5.42 | 48.84 |

*Table 3. Hypothesis tests (confirmatory intervals are √2-widened 95% bootstrap intervals).*

(docs/tables/table2_confirmatory.md is inserted here; ensemble A is the confirmatory row and the other rows are labelled as replicate or sensitivity.)

**H1: inconclusive.** Rule (a) coverage fell by 4.91 points (confirmatory interval −7.15 to −2.93; plain −6.50 to −3.52). The fall is clearly greater than zero, but the interval includes the registered margin of −5, so the data neither support nor refute a fall of more than 5 points.

**H2 as registered: not estimable.** 6.15% of replicates were excluded, above the 2.5% limit. This was known from fold 9 before unblinding (Section 2.5).

**Gate.** The plain interval of V10(c) on fold 10 was −0.87 to 2.16 points, which includes 0, so the gate did not fire and H2 uses V(c) on Chapman.

**H2 under deviation D1: supported.** On Chapman, rule (c) had a selective risk of 48.84% at 95.20% coverage, exceeding its 5% target by 43.84 points (confirmatory interval 42.90 to 44.89). By the registered decision table, this is "risk exceeded the target by more than 2 points".

**C1.** Rule (b) accepted 2.48 points more Chapman records than rule (c) (95% CI 0.45 to 5.61) with a target violation 0.26 points higher (0.04 to 0.59). The two risk-target rules behaved almost alike: both accepted nearly everything on Chapman and both had a selective risk near 49%.

**Ensemble B** (training-variance replicate, run -027) agreed in direction: Δcov(a) −3.95 (−5.80 to −1.72), H1 inconclusive; only 2.25% of replicates were excluded, so registered H2 was estimable and supported; V(c) +44.25 (43.42 to 45.16). No decision rests on ensemble B.

### 3.2 Where the external error came from (exploratory)

Figure 2 shows the confusion matrices. On Chapman, 86.1% of all errors, and 88.9% of errors among records accepted by rule (c), were confusions among SR, SB and ST. Of 15,823 Chapman records labelled SB, 14,336 were predicted SR. Per-class accuracy on Chapman was 98.0% for SR, 99.5% for AFIB, 86.1% for ST and 18.4% for SA.

Figure 3 relates the predicted class to the measured heart rate. Among Chapman SB records the model predicted SB for 76% below 50 beats per minute, 2% at 50 to 55 and 0% at 55 to 60; PTB-XL records labelled SB at 50 to 60 beats per minute were likewise mostly predicted SR. This pattern is consistent with the hypothesis that PTB-XL labels place the sinus rhythm/bradycardia boundary near 50 beats per minute and Chapman labels near 60. We did not test that hypothesis against either dataset's labelling protocol, and it is an association, not a demonstrated cause.

Because these errors were made with high confidence, the abstention rules did not catch them: at rule (c)'s threshold of 0.61, Chapman coverage was 95.20% and selective risk stayed near the no-abstention error.

### 3.3 Three-class task without the rate boundary (S3, exploratory)

When SR, SB and ST were merged into one class and the rules refitted on fold 9 (α ladder gave 2%, Y = 0.8 points), the frozen rules transferred (Figure 1, right; run P5-20261125-003). Rule (c) coverage was 87.69% on fold 10 and 87.69% on Chapman, with selective risk 1.39% and 1.31%; V(c) on Chapman was −0.69 points (95% CI −1.92 to 1.15). Rule (a) Δcov was −0.51 (−2.57 to 1.29), with risk 1.78% and 1.88%. For AFIB against the rest (S3 ii), rule (c) did not bind at 5% or 2%, so it is not estimable.

### 3.4 Who the rule abstains on (H3, exploratory)

*Table 4 (docs/tables/table4_h3_subgroups.md) is inserted here.*

On fold 10, class-standardised abstention of rule (c) was 2.7% for women and 2.6% for men, and rose with age from 1.4% (40 to 64 years) to 3.7% (65 to 89). The 90-and-over band had only 28 records, and its estimates (12.0% abstention, 95% CI 0.0 to 28.9) are too imprecise to interpret. On Chapman, abstention was low in every group (1.2% to 5.9%), while selective risk differed by sex (women 42.8%, men 53.7%) and by age. These risk differences are crude rather than class-standardised; given how much of the error comes from SB records, they may reflect differences in the class mix between groups rather than in the model's behaviour within a class, and we do not interpret them further.

### 3.5 Sensitivity analyses

None changed the direction of the primary findings (run -028 unless stated).

- **Temperature scaling off:** rule (c) Chapman risk 48.87% (essentially unchanged).
- **α = 2%:** rule (c) Chapman coverage 58.3%, risk 38.2%. At α = 10% rule (c) did not bind (the loosest threshold already met the target).
- **Importance weighting to the fold-10 class mix:** V(c) +1.79 (0.95 to 2.71); Δcov(a) +1.46 (0.20 to 2.79). Re-weighting removes most of the SB excess, so most of the violation depends on Chapman's class mix together with the SB confusion.
- **Label-set-correct** (adding 927 multi-class records): rule (c) risk 49.0%. **Duplicate handling** (keep both records or one per pair): 48.8% in both.
- **Class-weighted training** (run P5-20261125-001): Δcov(a) −3.58 (−6.00 to −1.66), H1 inconclusive; V(c) +31.68 (26.80 to 35.53) under D1.
- **Validated-only training** (run P5-20261125-002): Δcov(a) −6.27 (−8.50 to −4.04), H1 inconclusive; registered H2 not estimable (2.9% excluded); V(c) +45.03 (43.05 to 46.54) under D1.
- **S1, abstention on out-of-scope records** (rule (c)): 4.8% of in-scope, 5.3% of flutter-coded, 21.4% of multi-class and 26.5% of no-class records.
- **S2, small-label recalibration of rule (b):** with 100, 250 or 500 labelled Chapman records the rule bound in 29%, 22% and 12% of draws; when it bound, Chapman selective risk was about 8.3%, above α in every binding draw.

## 4. Discussion

### 4.1 Main findings

An abstention rule fitted on PTB-XL and moved unchanged to Chapman did not keep its promise. The source-percentile rule lost about 5 points of coverage, which matches the direction reported in earlier ECG studies [3,4], although our registered margin test was inconclusive. More importantly for safety, the rules that target an error rate let through almost every record while selective risk rose from about 5% to about 49%. Under the pre-specified deviation, the violation of the 5% target was more than 40 points, far beyond the registered margin.

The analyses of mechanism suggest why. Most external errors were confident SR predictions for records Chapman labels as SB, concentrated at heart rates between 50 and 60 beats per minute. A rule that uses only the model's confidence cannot detect an error the model is confident about. When the rate boundary was removed in the three-class task, the same procedure kept its coverage and its risk target. One reading is that this five-class transfer gap is driven more by a difference in label definition than by a change in the ECG signals themselves; we offer this as a hypothesis for testing, not as a conclusion.

### 4.2 Relation to earlier work

Two recent PTB-XL to Chapman studies report that conformal coverage falls under this shift [5,6]. Our results agree in direction and add three things: a pre-registered comparison of source-frozen abstention rules on realised selective risk, not only on coverage; evidence that most of the excess risk in this pairing is associated with one label boundary; and a demonstration that removing that boundary restores transfer. Abbasi and colleagues report that local recalibration with about 50 labelled ECGs restored conformal coverage, with wide variability [5]. Our S2 analysis points the same way for coverage, but it found that a small-label recalibration of a risk-target rule often failed to bind and, when it did, still exceeded the target. [CHECK against full texts of [5] and [6] before submission.]

### 4.3 Implications

For anyone evaluating an ECG classifier for a new site, three practical points follow. First, a vendor's abstention threshold and its source-site error rate say little about error at a site whose labelling conventions differ. Second, the definitions behind each class (here, the heart-rate cut-off for bradycardia) should be compared with local practice before any figures are trusted. Third, local validation on the deploying site's own labelled data is needed; a few hundred labels may not be enough to recalibrate a risk-target rule. These findings come from public research data and do not describe any product. The models here are research artefacts and are not clinically validated or suitable for use with patients.

### 4.4 Limitations

- **Two datasets, one direction.** We tested one source and one external dataset, from Germany and China. Other pairings may behave differently. [CPSC2018 or Georgia as an exploratory third set: author decision.]
- **Label definitions were not verified.** The bradycardia boundary hypothesis rests on the model's behaviour and the heart-rate audit, not on either dataset's labelling protocol.
- **No patient identifiers in Chapman.** Repeat recordings cannot be excluded; we used a widened interval as registered, which may be conservative or not conservative enough.
- **Registered H2 was not estimable.** The supported H2 result depends on deviation D1, decided before unblinding but after the registration. Ensemble B, where the registered H2 was estimable, gave the same conclusion.
- **Label noise.** Both datasets contain label errors; PTB-XL labels were partly machine-generated, which motivated the validated-only variant.
- **Single model family.** One architecture and one confidence score (maximum softmax probability) were studied; other uncertainty scores were not tested.
- **Subgroups.** Only age and sex were available; small bands (90 and over, n = 28) are imprecise, and Chapman subgroup risks are crude.
- **Literature.** Two of the closest papers [5,6] were read at abstract level only at the time of drafting.
- **Exploratory analyses** are labelled and not confirmatory; the S3 intervals and the variant confirmatory runs were computed by code written after unblinding.

## 5. Conclusion

Abstention thresholds fitted on PTB-XL did not hold their error target on Chapman-Shaoxing/Ningbo. The excess error was large, confident and mostly associated with a likely difference in how the datasets define sinus bradycardia, which confidence-based abstention cannot see. Before an abstention threshold is relied on at a new site, its class definitions should be compared with local practice and it should be validated on locally labelled data.

---

## Declarations

- **Pre-registration:** OSF, doi 10.17605/OSF.IO/F726T (v1.0, frozen 23 Nov 2026); deviations in Supplement S[n].
- **Data availability:** PTB-XL [8] and Chapman-Shaoxing/Ningbo [10] are openly available from PhysioNet under CC BY 4.0. No new patient data were collected.
- **Code availability:** [REPOSITORY URL], tags p5-prereg-v1.0, p5-lock1, p5-lock2; weights and logits as a release asset. [Repository licence: author decision.]
- **Ethics:** secondary analysis of de-identified public data; [ETHICS STATEMENT per venue].
- **Funding:** [FUNDING].
- **Competing interests:** [DECLARE: the author intends to develop a commercial clinical-AI evidence platform from this pipeline].
- **Use of AI tools:** An AI assistant (Claude, Anthropic) was used for code, analysis scripting, literature searching and drafting. The author checked all content and is responsible for it. [Wording to match venue policy.]
- **Author contributions:** A.K. designed the study, ran the analyses and wrote the paper.

## Model card (summary; full card in Supplement S[n])

- **Intended use:** research on selective prediction under dataset shift. Not for clinical use; not clinically validated.
- **Input / output:** 10-second 12-lead ECG at 100 Hz, z-scored per lead; probabilities for SR, SB, ST, SA, AFIB.
- **Training data:** PTB-XL folds 1 to 7 (14,347 single-class records).
- **Performance:** no-abstention error 6.55% (PTB-XL fold 10) and 49.41% (Chapman); rule-level figures in Table 2; subgroup figures in Table 4.
- **Known limits:** confident SR predictions for Chapman SB records at 50 to 60 bpm; out-of-scope rhythms (flutter, multi-class) often accepted (S1); trained on one German dataset from 1989 to 1996.
- **Licence:** trained on CC BY 4.0 data; commercial reuse permitted with attribution, subject to the repository licence.

## Failure modes and detection (seed for a hazard log)

| Failure mode | Evidence here | How it could be detected locally |
|---|---|---|
| Class-definition mismatch (e.g. bradycardia cut-off) | 86.1% of Chapman errors were SR/SB/ST confusions | Compare local class definitions with the training labels; check predicted class against measured heart rate |
| Confident errors pass the abstention rule | Rule (c) accepted 95.20% of Chapman with 48.84% risk | Audit a labelled local sample of accepted records before go-live |
| Out-of-scope rhythms accepted | 94.7% of flutter-coded records accepted (S1) | Track the share of accepted records with rhythms outside the label set |
| Small-label recalibration fails | S2: rule bound in 12% to 29% of draws, risk about 8.3% when bound | Use a labelled sample large enough for the bound to bind; report the bound, not only the point risk |
| Subgroup differences | Chapman selective risk differs by sex and age (crude) | Report class-standardised subgroup risk on local data |

## Figures

- **Figure 1.** Risk-coverage curves, five-class and three-class (docs/figures/fig1_risk_coverage).
- **Figure 2.** Confusion matrices (docs/figures/fig2_confusion).
- **Figure 3.** Share predicted SB by heart rate (docs/figures/fig3_heart_rate).

(Captions as in the caption files, each naming its source runs.)

## References

1. Geifman Y, El-Yaniv R. Selective classification for deep neural networks. In: Advances in Neural Information Processing Systems 30 (NeurIPS 2017). arXiv:1705.08500.
2. Lakshminarayanan B, Pritzel A, Blundell C. Simple and scalable predictive uncertainty estimation using deep ensembles. In: Advances in Neural Information Processing Systems 30 (NeurIPS 2017). arXiv:1612.01474.
3. Simão R, Barandas M, Belo D, Gamboa H. Study of uncertainty quantification using multi-label ECG in deep learning models. In: Proceedings of BIOSTEC 2023, vol 4 (BIOSIGNALS), pp 252–259.
4. Barandas M, Famiglini L, Campagner A, Folgado D, Simão R, Cabitza F, Gamboa H. Evaluation of uncertainty quantification methods in multi-label classification: a case study with automatic diagnosis of electrocardiogram. Information Fusion. 2024;101:101978.
5. Abbasi T, Abbas A, Mehmood UH. [Title: CHECK]. Heart Rhythm. 2026 (e-pub 5 Nov). doi:10.1016/j.hrthm.2026.10.064. PMID 42982386. (Abstract read; full text not yet read.)
6. El Allam O, Hamlich M. [Title: CHECK]. Physiological Measurement. 2026;47(10). doi:10.1088/1361-6579/aeb3c6. PMID 42869077. (Abstract read; full text not yet read.)
7. Collins GS, Moons KGM, Dhiman P, et al. TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. BMJ. 2024;385:e078378. doi:10.1136/bmj-2023-078378.
8. Wagner P, Strodthoff N, Bousseljot RD, et al. PTB-XL, a large publicly available electrocardiography dataset. Scientific Data. 2020;7:154. doi:10.1038/s41597-020-0495-6.
9. Pollard T, et al. [PhysioNet citation: CHECK title and author list]. Nature Health. 2026. doi:10.1038/s44360-026-00096-z.
10. Zheng J, Guo H, Chu H. A large scale 12-lead electrocardiogram database for arrhythmia study (version 1.0.0). PhysioNet. 2022. doi:10.13026/wgex-er52.
11. Zheng J, Zhang J, Danioko S, Yao H, Guo H, Rakovski C. A 12-lead electrocardiogram database for arrhythmia research covering more than 10,000 patients. Scientific Data. 2020;7:48. doi:10.1038/s41597-020-0386-x.
12. Clopper CJ, Pearson ES. The use of confidence or fiducial limits illustrated in the case of the binomial. Biometrika. 1934;26(4):404–413. doi:10.1093/biomet/26.4.404.
13. Guo C, Pleiss G, Sun Y, Weinberger KQ. On calibration of modern neural networks. In: Proceedings of the 34th International Conference on Machine Learning. PMLR. 2017;70:1321–1330.

[Author lists marked "et al." and titles marked CHECK must be completed from the source pages before submission.]
