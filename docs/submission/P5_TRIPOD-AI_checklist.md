# TRIPOD+AI checklist: Paper 5 (supplementary material S1)

The item wording below is abridged from the official TRIPOD+AI expanded checklist (Collins *et al* 2024, BMJ 385 e078378; supplement downloaded from tripod-statement.org on 28 Nov 2026).

This is an **evaluation (E)** study. The model was developed on PTB-XL and evaluated on internal and external data. Items marked D apply to the development of the model that is evaluated here. "§" refers to sections of P5_manuscript_PMEA_v1.0.md; "S" refers to the supplementary material.

| Item | D/E | Checklist item (abridged) | Where reported |
|---|---|---|---|
| 1 | D;E | Title identifies development/evaluation, target population, outcome | Title: abstention rules for ECG rhythm classification, PTB-XL to Chapman–Shaoxing/Ningbo |
| 2 | D;E | Abstract per TRIPOD+AI for Abstracts | Structured abstract (Objective, Approach, Main results, Significance) |
| 3a | D;E | Healthcare context and rationale, existing models | §1 paragraphs 1–3 |
| 3b | D;E | Target population, intended purpose in the care pathway, intended users | §1 (NHS context; decision support for ECG review). §4.3; model card S4 (intended use: research only) |
| 3c | D;E | Known health inequalities between groups | §1 and §3.5 cite lower coverage in men in Abbasi *et al* (2026). [AUTHOR: optional sentence on known sex differences in resting heart rate, only if a verified source is added] |
| 4 | D;E | Objectives, development vs validation | §1 final paragraphs (H1, H2) |
| 5a | D;E | Data sources for development and evaluation, rationale, representativeness | §2.1; Table 1 |
| 5b | D;E | Dates of data collection | §2.1 (PTB-XL: October 1989 to June 1996). Chapman: dates not stated in the database documentation; stated as a limitation [AUTHOR: confirm wording] |
| 6a | D;E | Setting, number and location of centres | §2.1 (PTB-XL: Germany; Chapman: Chapman University, Shaoxing People's Hospital, Ningbo First Hospital) |
| 6b | D;E | Eligibility criteria | §2.1 Labels and Chapman flow (single-class records of the five classes) |
| 6c | D;E | Treatments received | Not applicable (cross-sectional ECG labels; no treatment data) |
| 7 | D;E | Data pre-processing and quality checking, similar across groups | §2.1 (resampling, z-scoring, malformed header exclusion, duplicate removal); provenance log in the repository |
| 8a | D;E | Outcome definition, how and when assessed, consistency across groups | §2.1 Labels (dataset rhythm labels mapped by a pre-registered label map); §3.3 and limitations on differing label conventions |
| 8b | D;E | Qualifications of outcome assessors | §2.1 and §4.4: PTB-XL labels partly automated with cardiologist validation; Chapman labels by the database's clinicians. Demographics of assessors not reported by either dataset |
| 8c | D;E | Blinding of outcome assessment | Not applicable (labels pre-exist); the analysis was blinded by the two-step lock (§2.6) |
| 9a | D | Choice of initial predictors | Raw 12-lead signals (§2.1, §2.2) |
| 9b | D;E | Define predictors, how and when measured | 10-second 12-lead ECG at 100 Hz (§2.1) |
| 9c | D;E | Subjective predictor assessment | Not applicable |
| 10 | D;E | Study size justification | §2.4 and pre-registration (interval-width simulations; prereg section on sample size) [AUTHOR: one sentence with the planning simulation result is recommended; source run in prereg/] |
| 11 | D;E | Missing data | §2.1 (unreadable record excluded; ages outside 0–120 set missing; 4 Chapman records without sex excluded from sex subgroups) |
| 12a | D | How data were used, partitioning | §2.1 fold roles (train 1–7, tune 8, rule fit 9, test 10) |
| 12b | D | Handling of predictors (rescaling, standardisation) | §2.1 (per-record, per-lead z-scoring) |
| 12c | D | Model type, building steps, hyperparameter tuning, internal validation | §2.2 (ResNet1d, 20-configuration search, five-seed ensemble, temperature scaling) |
| 12d | D;E | Heterogeneity across clusters | §2.4 (√2-widened interval for possible repeat recordings); dataset-level comparison only |
| 12e | D;E | Performance measures and plots | §2.4 and §2.7 (coverage, selective risk, AUROC, AUPRC, ECE, Brier, slope, AURC, AUGRC, risk–coverage curves) |
| 12f | E | Model updating (recalibration) | §2.7 S2 (small-label recalibration); §3.6 |
| 12g | E | How predictions were calculated | §2.2; code and weights released (Data and code availability) |
| 13 | D;E | Class imbalance methods | §2.7 (class-weighted variant as sensitivity; primary model unweighted) |
| 14 | D;E | Approaches to fairness | §2.7 H3 (subgroup abstention and risk, class-standardised) |
| 15 | D | Model output and thresholds, how identified | §2.3 (three abstention rules fitted on fold 9) |
| 16 | D;E | Differences between development and evaluation data | §2.1, Table 1, §3.3 (class mix, label convention, country, era) |
| 17 | D;E | Ethics approval / waiver | Ethical statement [AUTHOR: confirm] |
| 18a | D;E | Funding | Funding statement (no specific funding; self-funded) |
| 18b | D;E | Conflicts of interest | Conflict of interest statement (none declared) |
| 18c | D;E | Protocol access | Pre-registration doi 10.17605/OSF.IO/F726T |
| 18d | D;E | Registration | OSF registration, doi 10.17605/OSF.IO/F726T |
| 18e | D;E | Data availability | Data availability statement |
| 18f | D;E | Code availability | Code availability statement; container/Dockerfile |
| 19 | D;E | Patient and public involvement | Ethical statement: none |
| 20a | D;E | Participant flow | §2.1 Chapman flow [optional: flow diagram figure] |
| 20b | D;E | Characteristics by data source | Table 1 |
| 20c | E | Comparison of evaluation vs development distributions | Table 1; §3.3 (class mix; heart-rate label audit, Figure 3) |
| 21 | D;E | Numbers of participants and events per analysis | Table 1; Table 2; §3.1 |
| 22 | D | Full model details for third-party use | Weights, logits and code released (Data and code availability) |
| 23a | D;E | Performance with CIs, including subgroups | Tables 2–5; §3.1–3.6 |
| 23b | D;E | Heterogeneity across clusters | Not applicable beyond the two datasets |
| 24 | E | Results of model updating | §3.6 S2 |
| 25 | D;E | Overall interpretation, including fairness | §4.1–4.3 |
| 26 | D;E | Limitations | §4.4 |
| 27a | D | Handling of poor-quality input when implementing | Model card S4 and failure modes S5 (out-of-scope rhythms; local audit) |
| 27b | D | User interaction and expertise required | §4.3; model card S4 (research use only; human review) |
| 27c | D;E | Next steps for future research | §4.3 and §4.4 |
