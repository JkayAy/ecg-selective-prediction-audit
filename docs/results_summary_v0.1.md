# Paper 5: results summary v0.1 (24 Nov 2026)

All figures below come from logged runs on the training pod (run folders still on the pod; to be copied into this repo). Percentages are percentage points where they are differences. Confirmatory interval = sqrt(2)-widened bootstrap percentile interval (B = 2,000), as registered.

## Locks and timeline
Pre-registration DOI 10.17605/OSF.IO/F726T (tag p5-prereg-v1.0). Lock 1 (tag p5-lock1, lock1.json 0eedd955...) before any held-out inference; fold-10 inference (runs -014 to -017); Lock 2 (tag p5-lock2, lock2.json c7d4bc7a...) before Chapman inference; Chapman inference (runs -018 to -025); analyses (runs -026 ensemble A confirmatory, -027 ensemble B confirmatory, -028 exploratory A).

## Confirmatory (ensemble A, run P5-20261124-026; alpha 5%, Y = 2 points)
Frozen thresholds and point values (fold 10 -> Chapman):
| Rule | Threshold | Coverage fold 10 | Coverage Chapman | delta_cov | Risk fold 10 | Risk Chapman |
|---|---|---|---|---|---|---|
| (a) source percentile | 0.824 | 90.43 | 85.51 | -4.91 | 3.62 | 47.97 |
| (b) empirical target-risk | 0.50 | 99.51 | 98.72 | -0.79 | 6.43 | 49.16 |
| (c) Clopper-Pearson | 0.61 | 97.31 | 95.20 | -2.11 | 5.42 | 48.84 |

- H1 (delta_cov(a) < -5): INCONCLUSIVE. Point -4.91; confirmatory interval [-7.15, -2.93] (plain [-6.50, -3.52]).
- H2 (registered): NOT ESTIMABLE. 6.15% of bootstrap replicates excluded (rule (c) not binding on resampled fold 9) > 2.5%; known from fold-9 data before unblinding (deviations log, 24 Nov).
- H2, deviation D1 (decided before held-out inference): SUPPORTED, "risk exceeded the target by more than 2 points". Statistic V(c) (gate not fired: plain V10 interval [-0.87, 2.16]); point +43.84; confirmatory interval [42.90, 44.89].
- C1 (descriptive): V(b) - V(c) median 0.26 [0.04, 0.59]; coverage(b) - coverage(c) 2.48 [0.45, 5.61].

## Training-variance replicate (ensemble B, run P5-20261124-027)
- H1: INCONCLUSIVE, point -3.95, confirmatory [-5.80, -1.72].
- H2 registered: SUPPORTED (excluded share 2.25% <= 2.5%); D1: SUPPORTED; V(c) point +44.25, confirmatory [43.42, 45.16].
- A and B differ on registered H2 estimability (6.15% vs 2.25% exclusions): stated in the paper as registered (section 2, step 4); no decision rests on B.

## Mechanism (exploratory, run -028 and confusion matrices from runs -014/-018)
- No-abstention error: fold 10 6.55%, Chapman 49.41%.
- 86.1% of all Chapman errors are SR/SB/ST rate-boundary confusions (88.9% of errors among records accepted by rule (c)); 14,336 of 15,823 Chapman SB records are predicted SR. Per class, Chapman SR 98.0% correct, AFIB 99.5%, ST 86.1%, SA 18.4%.
- Heart-rate check (hr_check sample, quality-filtered): the model predicts SB for 76% of Chapman SB records under 50 bpm but for 2% at 50-55 bpm and 0% at 55-60 bpm; PTB-XL SB records at 50-60 bpm are likewise predicted SR. Interpretation (hypothesis, not proven): the SR/SB boundary is drawn near 50 bpm in PTB-XL labels and near 60 bpm in Chapman labels, so the five-class transfer gap is dominated by a label-definition difference.

## S3 (i) three-class task (regular sinus SR+SB+ST vs SA vs AFIB; rules refitted on fold 9; ladder gave alpha 2%)
| Rule | Coverage fold 10 | Coverage Chapman | delta_cov | Risk fold 10 | Risk Chapman |
|---|---|---|---|---|---|
| (a) | 90.72 | 90.21 | -0.51 | 1.78 | 1.88 |
| (b) | 91.60 | 90.58 | -1.02 | 1.92 | 1.98 |
| (c) | 87.69 | 87.69 | 0.00 | 1.39 | 1.31 |
On the boundary-free task the frozen rules keep their coverage and risk on Chapman (point estimates; intervals not yet computed for S3). S3 (ii) AFIB vs rest: rule (c) not estimable (not binding at 5% and 2%).

## Other sensitivities (run -028)
- Importance-weighted to the fold-10 class mix: V(c) +1.79 [0.95, 2.71]; delta_cov(a) +1.46 [0.20, 2.79].
- Temperature off: essentially unchanged (rule (c) Chapman risk 48.87%).
- alpha 2%: rule (c) Chapman coverage 58.3%, risk 38.2%; alpha 10%: rule (c) not binding.
- Label-set-correct (adds 927 multi-class records): rule (c) risk 49.0%.
- Duplicates kept (both, or one per pair): rule (c) risk 48.8% in both.
- S1 abstention (rule (c)): in-scope 4.8%; flutter-coded 5.3%; multi-class 21.4%; other none 26.5%.
- S2 small-label recalibration of rule (b): binding in 29%/22%/12% of draws at n = 100/250/500; when binding, Chapman risk about 8.3% (above alpha in every binding draw).

## Still to do
H3 tables (computed in run -028, not yet summarised); class-weighted and validated-only variant analyses (inference done, runs -022 to -025); S3 bootstrap intervals; figures; copy run folders into the repo.
