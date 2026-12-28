# Decisions log (Paper 5)

Decisions by the author. Dated entries; later entries do not rewrite earlier ones.

## 20 Nov 2026

1. **Chapman-Shaoxing/Ningbo duplicates.** Drop both copies of every identical-ECG pair (87 pairs, 174 records, 0.4%; 43 pairs carried conflicting diagnoses). To be written into the pre-registration and logged in `logs/provenance_log.jsonl` when executed.
2. **Question reframed.** From "does abstention improve cross-dataset ECG classification" to "does an abstention rule fixed on PTB-XL still deliver its intended coverage and error rate externally, which rules transfer best, and who is abstained on". Reason: prior ECG work already shows that fixed-threshold rejection loses coverage under shift (`docs/novelty_summary.md`).
3. **Primary outcome changed** from external AUROC to AUGRC with realised coverage and selective risk at frozen thresholds. Reason: abstaining does not change the model's AUROC, and AUROC on retained cases is selection-biased.
4. **External sets (awaiting author confirmation).** Earlier recommendation: CPSC2018 primary, Chapman secondary. REVISED the same day after the local files were counted: Chapman is already local, large and has age and sex, so it is now proposed as primary for a five-class rhythm task (see `docs/label_mapping_draft_v0.1.md`); CPSC2018, not yet downloaded or verified, becomes an optional secondary set for morphology classes.
5. **Repo created** (private, separate from Papers 1 to 4).

## 21 Nov 2026 (author accepted the recommendations)

6. **Chapman-Shaoxing/Ningbo is the primary external set** for a five-class rhythm task (SR, SB, ST, SA, AFIB; see `docs/label_mapping_draft_v0.1.md`). Pre-register a sensitivity analysis that resamples Chapman to PTB-XL's class prevalence, to bound (not remove) the label-prevalence confound.
7. **CPSC2018 is conditional.** Verify its source, version, licence and labels by about 4 Dec 2026. If verified, include it as a pre-registered secondary replication on the classes that overlap with PTB-XL. If not, state the single external set as a limitation. It must not delay the pre-registration freeze.
8. **Task formulation (subject to a co-occurrence check):** one rhythm label per record, abstention on the whole record, risk defined as misclassification, so AUGRC is well defined. If many Chapman records carry more than one rhythm label, restrict to single-label records and report how many were dropped.

Next steps agreed: merge PR #1; write Paper 5's own manifest code from the raw archives (co-occurrence counts, duplicate check, removal of both copies of the 87 identical-ECG pairs); freeze the label table and the formulation; freeze the pre-registration; then experiments.

## Open decisions before the pre-registration is frozen

- Shared label table: five-class set drafted; freeze after the single-label co-occurrence check on Chapman and PTB-XL.
- Unit of abstention: decided in principle (record level, one rhythm label per record); final after the co-occurrence check.
- CPSC2018: verification outcome by about 4 Dec 2026.
- Numeric success thresholds (to be set before any experiment).
- Licence for this repo.
- Two target venues, after checking scope, indexing, fees, review times and preprint policy on each venue's own pages.

## 2026-11-23 Pre-registration frozen (v1.0)
- Author instruction: "Freeze". File prereg/preregistration_note_v1.0_FROZEN.md, SHA-256 34cb940b64d2ad4457815df8e0dee2ebc06af5fef78cf7de6b78883ba895087e. Tag p5-prereg-v1.0. Local freeze, not OSF-registered.
- Defaults in force as listed in section 14 of the note. Lock step (1) (weights, configs, code hashes) not yet done; no model trained.

## 2026-11-23 — External timestamps for the frozen pre-registration
- GitHub release and tag `p5-prereg-v1.0` created by the author on commit 6143600 (branch scaffold-prereg): https://github.com/JkayAy/ecg-selective-prediction-audit/releases/tag/p5-prereg-v1.0 . Release notes carry the SHA-256 of prereg/preregistration_note_v1.0_FROZEN.md (34cb940b64d2ad4457815df8e0dee2ebc06af5fef78cf7de6b78883ba895087e).
- OSF registration submitted 23 Nov 2026, public (no embargo), Open-Ended Registration template, licence CC-BY 4.0, subject Cardiology, foreknowledge level "Authors' limited observation of the data could not influence their analysis decisions". Attached file: the frozen note (35,941 bytes, same size as the hashed file). URL: https://osf.io/f726t . Status at submission: pending approval, no DOI yet. Record the DOI here once approved.

## 2026-11-23 — Training pipeline built (no training run yet)
- Pipeline config pinned: configs/pipeline_v1.0.json (details in prereg/deviations_log.md, entry of 23 Nov). Hash recorded in every run.
- Code: src/p5/{signals,build_arrays,splits,lock,model,train,rules,config,lead_order_check}.py. Held-out guard: fold 10 and Chapman arrays cannot be loaded until lock/lock1.json (and lock2.json for Chapman) exist and every hashed file still matches.
- Lead-order CHECK closed (runs P5-20261123-001/-002): canonical order in every record except two malformed Chapman headers; JS01052 (ST) excluded as unreadable.
- Tests: synthetic end-to-end smoke (search -> ensemble A -> temperature -> fold-9 scores -> rules) passes and is bit-for-bit deterministic on CPU.

## 2026-11-24 — OSF registration approved
- Approved by the author on 24 Nov 2026 (approval link sent to the OSF account email). Public registration https://osf.io/f726t, DOI 10.17605/OSF.IO/F726T. Cite this DOI in the manuscript (Methods, pre-registration) alongside the Git tag p5-prereg-v1.0.

## 2026-11-24 21:56 UTC — LOCK 1 (pre-registration section 9)
- Written on the training pod before any fold-10 or Chapman inference: lock/lock1.json (SHA-256 0eedd955549af19e50308b683752f12ca41365f019a5dc6e5e3d6de2a2626a5f), 86 files: frozen note, configs (pipeline, label map, sensitivity), manifests, all src/p5 code and scripts, run records of P5-20261124-001 to -013, every ensemble checkpoint (A, B, class-weighted, validated), fold-9 scores and logits, and all rule thresholds. Locked code commit 8c3c52f; the repo-side hashes were re-checked in the cloud workspace and match.
- Tag p5-lock1 to be pushed at the commit that adds lock/lock1.json. Fold-10 inference only after the tag exists; Chapman inference only after Lock 2 and its tag p5-lock2.

## 2026-11-24 21:59 UTC — fold-10 inference and LOCK 2
- After tag p5-lock1 was pushed and Lock 1 verified on the pod: fold-10 inference for ensembles A, B and both variants (runs P5-20261124-014 to -017). Ensemble A on fold 10 at the frozen thresholds: no-abstention error 6.55%; rule (a) coverage 90.4%, risk 3.6%; rule (b) coverage 99.5%, risk 6.4%; rule (c) coverage 97.3%, risk 5.4%. Nothing was changed after seeing these (section 9).
- LOCK 2 written before any Chapman inference: lock/lock2.json (SHA-256 c7d4bc7a61303140e18bb58bd1923132bb2b0d484181d5e225a1d07966b1b388), 90 files (Lock 1 contents plus the fold-10 run records); preprocessing harmonisation (none beyond the registered resampling and z-scoring) and all rule thresholds final. Tag p5-lock2 at the commit adding this file.

## 2026-11-24 22:00-22:07 UTC — Chapman inference and registered analyses
- After tag p5-lock2 and verification of Locks 1 and 2 on the pod: Chapman and chapman_other inference (runs -018 to -025); confirmatory analysis ensemble A (run -026) and B (run -027); exploratory analyses A (run -028). Summary: docs/results_summary_v0.1.md. Registered outcomes (ensemble A): H1 inconclusive; H2 not estimable (as known from fold 9); deviation D1 supported (V(c) about +44 points). Mechanism: 86% of Chapman errors are SR/SB/ST rate-boundary confusions; on the registered S3(i) three-class task the rules transfer with near-zero coverage and risk change.

## 2026-11-25 — Results copied off the pod
- Pod run records and results (runs P5-20261124-001 to -028; 58 files, about 30 MB: run.json, search/ensemble/rule summaries, fold-9, fold-10 and Chapman score tables, confirmatory and exploratory JSON) pushed from the pod to branch p5-results (commit 6fb2c2a) with a short-lived write token, then merged into scaffold-prereg.
- Ensemble weights, fold-9 logits, held-out member logits and both lock files archived as release asset p5_weights_logits_20261124.tar.gz on release p5-lock2 (183,460,846 bytes, SHA-256 88c6ee2b48202aad52545a126ff3ca9718e589c22084106263cc1f66d6b2a33c; GitHub-reported digest identical). Signal arrays are not archived; they are rebuilt from the PhysioNet zips by run P5-20261124-001's command.
- Pod restarted on CPU only (its GPU host was busy) for the copy, then stopped. It keeps a 60 GB disk at about $0.017/hour until terminated.
