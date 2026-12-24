# Supplementary material for "Source-fitted abstention rules for ECG rhythm classification did not hold their error target from PTB-XL to Chapman–Shaoxing/Ningbo: a pre-registered audit"

S1. TRIPOD+AI checklist: see P5_TRIPOD-AI_checklist.md.

## S2. PROBAST+AI risk-of-bias note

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


## S3. Deviations from the pre-registration

The complete, dated deviations log is prereg/deviations_log.md in the repository (tag p5-submission-v1); it is reproduced unchanged in the submitted supplementary file.

## S4. Model card

- **Intended use:** research on selective prediction under dataset shift. Not for clinical use; not clinically validated.
- **Input and output:** a 10-second 12-lead ECG at 100 Hz, z-scored per lead. Output is probabilities for SR, SB, ST, SA and AF.
- **Training data:** PTB-XL folds 1 to 7 (14,347 single-class records; Germany, 1989–1996).
- **Performance:** Tables 2 to 5. Calibrated on PTB-XL (ECE 0.013) but not on Chapman (ECE 0.414).
- **Known limits:**
  - its predictions follow PTB-XL's SR/SB labelling: sinus rhythms at 50–60 bpm are mostly predicted SR;
  - accepts out-of-scope rhythms such as flutter (S1);
  - on Chapman the 5% risk target is met only at 14.3% coverage, even with an oracle threshold.
- **Licence:** trained on CC BY 4.0 data. Commercial reuse is permitted with attribution, subject to the repository licence.

## S5. Failure modes and how each would be detected

| Failure mode | Evidence here | How it could be detected locally |
|---|---|---|
| Class-definition mismatch (bradycardia cut-off) | 86.1% of Chapman errors were SR/SB/ST confusions; label-by-rate curves differ (Figure 3) | Compare local definitions with training labels; plot predicted class against measured heart rate |
| Confident errors pass the abstention rule | Rule (c) accepted 95.20% of Chapman records at 48.84% risk; ECE 0.414 | Audit a labelled local sample of accepted records; check calibration locally |
| Risk target met only at very low coverage at the new site | Oracle: 5% risk only at 14.3% coverage (2% at 6.7%) | Attainability and coverage check on local labels before go-live |
| Out-of-scope rhythms accepted | 94.7% of flutter-coded records accepted (S1) | Track the share of accepted records with rhythms outside the label set |
| Small-label recalibration fails | S2: met only at the grid floor 0.99 (20.2% coverage), and risk still about 8.3% | Report the coverage at which the bound is met, not only the point risk |
| Class-mix shift | Weighting to the source mix cut V(c) from 43.8 to 1.8 points | Compare the local class mix with the training mix |
| Subgroup differences | Chapman crude sex gap in risk −10.9 points (class mix); within SB women 3.8 points higher | Report class-standardised subgroup risk on local data |


## S6. PTB-XL fold 10, age 90 and over (28 records; below the 30-subject guideline, not interpreted)

| Dataset | Variable | Level | n | Abstention, class-standardised % [95% CI] | Selective risk % [95% CI] | Classes with < 50 records |
|---|---|---|---|---|---|---|
| PTB-XL fold 10 | age band | 90+ | 28 | 12.0 [0.0, 28.9] | 8.0 [0.0, 20.0] | SR, SB, ST, SA, AFIB |

Source: run P5-20261124-028 (rule (c)). Difference from 40–64 in run P5-20261125-009.
