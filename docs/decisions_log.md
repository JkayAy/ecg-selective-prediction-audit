# Decisions log (Paper 5)

Decisions by the author. Dated entries; later entries do not rewrite earlier ones.

## 20 Nov 2026

1. **Chapman-Shaoxing/Ningbo duplicates.** Drop both copies of every identical-ECG pair (87 pairs, 174 records, 0.4%; 43 pairs carried conflicting diagnoses). To be written into the pre-registration and logged in `logs/provenance_log.jsonl` when executed.
2. **Question reframed.** From "does abstention improve cross-dataset ECG classification" to "does an abstention rule fixed on PTB-XL still deliver its intended coverage and error rate externally, which rules transfer best, and who is abstained on". Reason: prior ECG work already shows that fixed-threshold rejection loses coverage under shift (`docs/novelty_summary.md`).
3. **Primary outcome changed** from external AUROC to AUGRC with realised coverage and selective risk at frozen thresholds. Reason: abstaining does not change the model's AUROC, and AUROC on retained cases is selection-biased.
4. **External sets (awaiting author confirmation).** Earlier recommendation: CPSC2018 primary, Chapman secondary. REVISED the same day after the local files were counted: Chapman is already local, large and has age and sex, so it is now proposed as primary for a five-class rhythm task (see `docs/label_mapping_draft_v0.1.md`); CPSC2018, not yet downloaded or verified, becomes an optional secondary set for morphology classes.
5. **Repo created** (private, separate from Papers 1 to 4).

## Open decisions before the pre-registration is frozen

- Primary external set (CPSC2018 vs Chapman) and the shared label table (needs the local files).
- Unit of abstention: whole record vs per label, and the matching definition of risk.
- Numeric success thresholds (to be set before any experiment).
- Licence for this repo.
- Two target venues, after checking scope, indexing, fees, review times and preprint policy on each venue's own pages.
