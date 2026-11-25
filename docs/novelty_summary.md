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

## Addendum 21 Nov 2026 (v0.3): independent literature check

Verified in PubMed (abstract level): 
- Abbasi T, Abbas A, Mehmood UH. Heart Rhythm, e-pub 5 Nov 2026. DOI 10.1016/j.hrthm.2026.10.064 (PMID 42982386). PTB-XL-trained 4-class rhythm model tested on Chapman-Shaoxing (n=2289) and Georgia (n=1990); 90% split-conformal coverage fell 0.901 to 0.758 and 0.722; coverage lower in men than women in the Chinese cohort; local recalibration with about 50 labelled ECGs restored mean coverage with wide variability. CLOSEST PAPER. Full text not yet read.
- El Allam O, Hamlich M. Physiol Meas 47(10), 30 Oct 2026. DOI 10.1088/1361-6579/aeb3c6 (PMID 42869077). Per-class conformal risk control (FNR), PTB-XL to Chapman, macro class coverage fell 94.3% to 45.5%. Full text not yet read.

Corrections: arXiv 2203.00512 authors are Zhang, Di, Wei, Geng, Fu, Hong (not "Hong et al."); CPSC2018 only, no external validation. arXiv 2405.05160 is Liang, Peng, Sun, TMLR 2024, non-ECG. Pham et al. verified as IEEE EMBC 2026 (PTB-XL only; proceedings DOI UNVERIFIED).

Consequence: "coverage guarantees fail under PTB-XL to Chapman shift" is now published twice and is a confirmatory baseline, not a discovery. Revised gap: no study compares source-frozen abstention rules (source-percentile, target-risk, conformal risk control, oracle) on realised coverage, selective risk and AUGRC for five-class rhythm PTB-XL to Chapman, or audits who is abstained on by age and sex. Use "to our knowledge"; never "first". Add a small-label recalibration comparator arm. Read both full texts before the freeze.

## Addendum 25 Nov 2026 (v0.4): abstract-level detail from PubMed records
- Abbasi et al. 2026 (doi 10.1016/j.hrthm.2026.10.064), title "Local conformal auditing exposes and restores reliability of AI-ECG atrial fibrillation detection under external deployment shift": 4-class PTB-XL model (7,831 ECGs) tested on Chapman-Shaoxing (n = 2,289) and Georgia (n = 1,990); ECE rose from 0.051 to 0.197 and 0.237; local AF risk control certified auto-clearing of 68% of held-out ECGs in China but abstained in the US cohort; coverage lower in Chinese men (0.707 vs 0.822).
- El Allam and Hamlich 2026 (doi 10.1088/1361-6579/aeb3c6), title "Per-class conformal risk control for multi-label ECG classification: achieving clinically-justified false negative rate guarantees": per-class FNR control with exact binomial bounds; macro class coverage fell 94.3% to 45.5% under PTB-XL to Chapman shift.
- Full texts still unread (paywalled; author to obtain).
