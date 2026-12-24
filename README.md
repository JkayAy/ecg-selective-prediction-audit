# ECG selective prediction audit (Paper 5)

Paper 5 of the Clinical AI Publication Programme. Working title: *Does an abstention rule fixed on one ECG dataset still hold on another? Coverage, selective risk and who is abstained on.* (title is provisional)

**Status:** pre-registration DRAFT (not frozen). No experiments have been run. No results exist.

## Question

If a selective ECG classifier's abstention rule is fixed on PTB-XL validation data, does it still deliver its intended coverage and error rate on independent external ECG data? Which rule transfers best, and are abstention rates different by age band and sex?

Prior ECG work already reports that a rejection threshold fixed on training data rejects more on external data (see `docs/novelty_summary.md`). This study does not claim that finding as new. It compares threshold rules on realised selective risk and AUGRC with bootstrap CIs, and reports abstention by subgroup.

## Scope and rules

- Research and decision-support evidence only. Nothing here is a diagnostic tool, clinically validated, or ready for patients. Local validation on a deploying trust's own data would be required.
- This paper is independent of Papers 1 to 4: own repo, own run IDs (`P5-YYYYMMDD-NNN`), own pre-registration, no shared code, no reuse of other papers' checkpoints or results.
- Splits by patient. Preprocessing fitted on training data only. The external data are never used for training, tuning, early stopping or threshold selection, except in the one analysis labelled non-deployable (oracle), which runs only after every deployable rule is frozen.
- Every number in the paper must come from a logged run. See the evaluation protocol in the Clinical AI Publication Programme project (v1.0, 1 Nov 2026).
- Data never enter this repo. Only manifests, split files (IDs only), configs and code do.

## Layout

| Path | Contents |
| --- | --- |
| `prereg/` | Pre-registration note and deviations log |
| `registers/` | Dataset register (source, version, licence, commercial use, access status) |
| `logs/` | Provenance log (every cleaning step: what changed, how many rows, why) |
| `docs/` | Decisions log and novelty summary |
| `manifests/`, `splits/`, `configs/`, `src/`, `runs/` | Empty until experiments begin; see `.gitkeep` files |

## Datasets (see `registers/dataset_register.csv`)

PTB-XL v1.0.3 (training), Chapman-Shaoxing/Ningbo v1.0.0 (primary external, five-class rhythm task), CPSC2018 (conditional secondary replication; verify by about 4 Dec 2026). Licence and access for CPSC2018 are not yet verified.

## Licence

Apache License 2.0 (see LICENSE). Trained weights and outputs derive from CC BY 4.0 datasets (PTB-XL, Chapman-Shaoxing/Ningbo); attribute them when reusing.
