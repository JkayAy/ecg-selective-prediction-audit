# Novelty summary (Paper 5), 20 Nov 2026

Source: the novelty search note in the Clinical AI Publication Programme project (`claude/paper5_novelty_search_v0.1.md`, v0.2). Search was limited (web search, alphaXiv, PhysioNet pages); it is not exhaustive. Items 3 to 5 are known from abstracts or snippets only.

## Closest papers

1. Simão R, Barandas M, Belo D, Gamboa H. Study of Uncertainty Quantification Using Multi-Label ECG in Deep Learning Models. BIOSIGNALS 2023 (BIOSTEC), vol 4, pp 252-259. Read. Threshold set to reject 10% of training data, applied unchanged to external data, where rejection rates rose to roughly 32% to 51%. No subgroup analysis; no formal calibration; patient-level splitting not reported.
2. Barandas M, Famiglini L, Campagner A, Folgado D, Simão R, Cabitza F, Gamboa H. Evaluation of uncertainty quantification methods in multi-label classification: a case study with automatic diagnosis of electrocardiogram. Information Fusion 2024, vol 101, 101978. Read (first 100,000 of 131,808 characters). Threshold set to reject 15% of training data; external rejection rates higher (DeepEnsemble 0.207 internal vs 0.385 and 0.317 external). No AUGRC; no age or sex subgroup analysis.
3. Hong et al., arXiv 2203.00512 (Mar 2022). Bayesian network with rejection for ECG. Abstract or snippet only.
4. Pham et al., preprint, conformal risk control for ECG (venue and status UNVERIFIED). Snippet only.
5. Methods: Liang H, Peng L, Sun J, arXiv 2405.05160; Traub J et al., arXiv 2407.01032 (AUGRC).

## Gap (provisional)

Prior ECG work reports that a fixed-threshold rejection rule loses coverage under shift. No study found that (a) uses PTB-XL as source with a clean external set from another institution, (b) compares threshold rules on realised selective risk and AUGRC with bootstrap CIs, and (c) reports abstention by age and sex. This gap is narrower than first stated. It is not established that this is enough for a given venue.
