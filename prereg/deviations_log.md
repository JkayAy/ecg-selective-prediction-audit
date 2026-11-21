# Deviations and incidents log (Paper 5)

Entries are append-only. Before the freeze these are development incidents, not deviations from a frozen plan.

- 2026-11-21 P5-20261121-002 and -003: failed. Cause: the Chapman zip contains many files named RECORDS, so the file lookup raised an ambiguity error. Fix: prefer a unique shallowest match (zipio.find_member), test added. No outputs from these runs are used.
- 2026-11-21 P5-20261121-004 onwards: first full Chapman run. 
- 2026-11-21 duplicates smoke runs (limit 300 and 1000, outputs in a scratch folder, not logged as results): the .mat reader fell back to hashing raw bytes with method raw_region and found 0 duplicates. Cause: the real files are MATLAB level 4, not level 5. Fix: level-4 reader added and tested on a real file (type 30, int16, 12 x 5000, name val). The full run -005 used method int16_array for all 45,152 records. The smoke outputs are discarded.
- 2026-11-21 P5-20261121-006: heart-rate consistency check (audit only). A 5-record smoke run wrote to manifests/ first and was overwritten by the full run; smoke run logs went to a scratch folder.
- 2026-11-21 Pre-registration v0.2 -> v0.3 after hostile review: primary outcome changed from AUGRC to transfer gaps (rules on one score share an AUGRC); conformal risk control replaced by a binomial upper-bound rule; fold 9 no longer reused (train 1-7, tune 8, rule-fit 9); 31.6% corrected to 23.7%. Pre-freeze, so these are design revisions, not deviations.
