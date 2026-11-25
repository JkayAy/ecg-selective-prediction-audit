# Independent hostile review of manuscript v0.1 (25 Nov 2026)

Reviewer: independent agent that had not seen the work being produced; read-only access to the repo. Verdict: **NOT READY**. Condensed record; responses are in prereg/deviations_log.md (25 Nov) and manuscript v0.2.

## Objections (ranked)
1. MAJOR. Headline may be a label/prevalence artefact. Importance weighting gives V(c) +1.79 [0.95, 2.71] (inconclusive vs Y = 2) and flips delta_cov(a) to +1.46; "none changed the direction" was false; SB recall 8.8% unreported. -> v0.2: statement removed, IW result in abstract and results, SB recall reported, contribution reframed as decomposition.
2. MAJOR. Label-definition mechanism post hoc and reverses the prereg's preliminary reading; PTB-XL side of Fig 3 rests on 15 records. -> model-free label-by-HR analysis added (Fig 4), labelled post hoc, prereg reading cited, "likely" changed to "consistent with".
3. MAJOR. S3 "transfer" claim breaks the permitted-sentence rule; S3 at alpha 2%; AF-vs-rest delta_cov(a) -6.00 omitted. -> corrected and reported.
4. MAJOR. Pre-registered secondary outcomes missing (calibration, AUROC/AUPRC, AUGRC/AURC, secondary scores, oracle, workload, PROBAST+AI). -> computed (run P5-20261125-005), PROBAST+AI note drafted.
5. MAJOR. D1 wording ("pre-specified"), dependence of headline on D1, estimability knife edge, class-weighted mislabelled as D1. -> Table 3 across four models; wording fixed.
6. MAJOR. S2 misreported (binding only at threshold 0.99, coverage ~20.2%; otherwise attainability failure). -> corrected; oracle reported (not attainable).
7. MAJOR (submission gate). Novelty vs [5,6] unverified; rules (b) and (c) nearly identical. -> OPEN: full-text reads needed; C1 discussed.
8. MINOR. C1 medians reported as points; FWER "nominal"; fixed-ensemble intervals. -> fixed.
9. MINOR. Subgroups: non-monotone age trend, small cells, crude Chapman risks. -> fixed in text; class-standardised risk OPEN.
10. MINOR. TRIPOD+AI checklist, flow diagram, pre-freeze inspection disclosure, title, git_dirty runs, two environments. -> flow and disclosure added, title changed, clean reruns identical (P5-20261125-006/-007), environments stated; checklist and container tag OPEN.

## Numbers not matched in v0.1 (all corrected in v0.2)
Per-class accuracies (SR 97.8, ST 85.8, SA 18.3); "76%" -> 25 of 32; C1 points 3.52 / 0.32; S2 coverage; class-weighted H2 registered-estimable; ensemble B registered interval 43.43-45.14; "registered before training" timing; "bit-identical" only on synthetic data; PTB-XL years/country and licences now verified from PhysioNet pages; reference 11 replaced.
