# Paper 5 submission pack (prepared 28 Nov 2026)

**Target journal: *Physiological Measurement*** (IOP Publishing for IPEM). Research paper. Single-anonymous review.

Submission site: http://mc04.manuscriptcentral.com/pmea-ipem

## Files

| File | Purpose | Status |
|---|---|---|
| P5_manuscript_PMEA_v1.0.md | Manuscript in PMEA format: structured abstract (249 words with headings), Harvard references with titles, about 5,300-word body | Ready except the [AUTHOR] fields |
| P5_supplement_PMEA_v1.0.md | S1 to S5: TRIPOD+AI pointer, PROBAST+AI note, deviations, model card, failure modes | Ready; attach prereg/deviations_log.md as S3 |
| P5_TRIPOD-AI_checklist.md | All 27 TRIPOD+AI items with locations | Ready except items marked [AUTHOR] |
| P5_cover_letter_PMEA.md | Cover letter | Fill in date, affiliation, preprint ID |
| docs/figures/fig1 to fig4 (.pdf) | Figures; captions are in the manuscript | Ready |
| container/Dockerfile, .github/workflows/container.yml | Pinned analysis container; build, test and push on manual trigger | Run the workflow once (see below) |

## Why Physiological Measurement (checked on the journal's own pages, 28 Nov 2026)

| | Physiological Measurement | Computers in Biology and Medicine | IEEE JBHI |
|---|---|---|---|
| Indexing | Scopus, PubMed/Medline, Web of Science SCIE (journal page) | JCR Q1 per a third-party site (peeref); not verified on Elsevier's page | Scopus (EMBS statistics page) |
| Rolling submission | Yes | Yes | Yes |
| First decision | Median 49 days after peer review; 6 days overall (2025) | 5 days (mostly desk decisions) | About 27 (unit not shown; days assumed) |
| Time to acceptance | Median 112 days | 167 days | Not stated |
| Acceptance rate | 18% (desk rejection 73%) | 12% | 14.4% |
| Cost on the paywalled route | **Free** ("Publication on a subscription-access basis is free of charge") | Free on the subscription route (Elsevier hybrid) | **Mandatory overlength charges** above 8 pages: $250 per page for pages 9–10, $350 for page 11 onwards. This paper would run past 8 pages |
| Open-access APC | £2,410 (optional) | Optional | Optional |
| Preprints | Allowed anywhere, any time (IOP policy) | Allowed (Elsevier) [not re-checked today] | Allowed (IEEE) [not re-checked today] |
| Review model | Author's choice of single- or double-anonymous | Single-anonymous [not re-checked] | Single-anonymous [not re-checked] |
| Impact factor / CiteScore | 2.5 / 5.5 | CiteScore 13.1 | IF 6.8 |
| Fit | Core scope: ECG, AI and "rigorous large-scale validation of existing methods". El Allam and Hamlich (2026) appeared here, so editors know the topic | Broad scope | Prestige, but Paper 4 is already aimed here and the page charges break the no-fee rule |

**Recommendation: Physiological Measurement first, then Computers in Biology and Medicine if rejected.**
- PMEA passes every project criterion: indexed, rolling, about 7 weeks to a first decision after review, and free on the subscription route.
- The cost of choosing it is a lower impact factor than JBHI.
- Expect a first decision in roughly 2 to 3 months, and at least one revision round before acceptance.
- PMEA requires at least 30 human subjects per reported group. The one group below that (PTB-XL fold 10, aged 90 and over, 28 records) has been moved to supplementary S6 and is not interpreted.
- PMEA requires a SAGER statement; this is included.

**Preprint: post to arXiv (eess.SP, cross-listed to cs.LG) on the day of submission.** IOP allows this. It establishes priority, which matters with two closely related 2026 papers. The public OSF registration already identifies you, so there is nothing to lose on blinding.

## What only you can do before submitting

1. **Read the two closest papers in full.** Abbasi *et al* 2026 (Heart Rhythm) and El Allam and Hamlich 2026 (Physiol. Meas.) are paywalled; no preprint exists.
   - Ways to get them:
     - email the corresponding authors (drafts below);
     - use any library access you have, for example the British Library or an institutional login (alumni journal access is not guaranteed);
     - rent the El Allam paper through DeepDyve, which the IOP page links to.
   - Then confirm or edit the [AUTHOR] sentence in §4.2.
2. **Affiliation, email and ORCID** in the header and the cover letter.
3. **Ethics wording.** Confirm that no approval was needed for public de-identified data.
4. **Funding and competing interests.** The suggested COI wording discloses the commercial-platform plan; keep it.
5. **Licence.** Apache-2.0 is recommended for the code. It is permissive and includes a patent grant, which suits later commercial use. Weights and outputs are derived from CC BY 4.0 data and carry attribution to PTB-XL and Chapman.
6. **Make the code public and archive it.** The repository JkayAy/ecg-selective-prediction-audit is currently **private**, but the data and code statements say "openly available".
   - Merge scaffold-prereg into main.
   - Make the repository public. Before doing so, check that no token or secret was ever committed; a scan of the full git history for GitHub and RunPod token patterns on 28 Nov found none.
   - Optionally, connect it to Zenodo and create a release, which gives a citable DOI for the code statement.
7. **Container.** Manual workflows only run from the default branch, so merge to main first.
   - Then go to GitHub, Actions, "p5 container", Run workflow, with the tag p5-submission-v1.
   - Copy the printed digest into the manuscript (§2.8).
   - The workflow also re-runs the confirmatory analysis inside the container and fails if any value differs.
8. **Tag the submitted commit** as p5-submission-v1 after the final edits.
9. **Optional:** suggest 3 to 5 reviewers with no conflicts. Do not suggest the authors of refs 5 and 6 as your only choices.
10. **Convert and upload.** PMEA accepts any format. Convert the markdown to PDF or Word (pandoc works), with figures embedded in the text.

## Draft emails requesting full texts

**To:** elallamoussama7@gmail.com
**Subject:** Request for a copy of your Physiol. Meas. 2026 paper on per-class conformal risk control
Dear Dr El Allam, I am preparing a paper on abstention rules for ECG rhythm classifiers under PTB-XL to Chapman–Shaoxing shift and would like to cite and discuss your recent article (Physiol. Meas. 47 105021). Could you share an author copy? Many thanks, Ayodele Kolawole

**To:** 202422800072@mail.scut.edu.cn
**Subject:** Request for a copy of your Heart Rhythm 2026 paper on local conformal auditing of AI-ECG
Dear Mr Abbasi, I am preparing a paper on abstention rules for ECG rhythm classifiers under PTB-XL to Chapman–Shaoxing shift and would like to cite and discuss your article in Heart Rhythm (doi 10.1016/j.hrthm.2026.10.064). Could you share an author copy? Many thanks, Ayodele Kolawole

## Global Talent evidence note

A submission is not evidence. Add the paper to global_talent_evidence.csv as "submitted" only, and update it on acceptance.
