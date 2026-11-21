# Label mapping DRAFT v0.1 (Paper 5), 20 Nov 2026

Status: draft for author review. Not frozen. Counts are from the author's local PTB-XL 1.0.3 and Chapman-Shaoxing/Ningbo 1.0.0 archives (statement table and label counts read on 20 Nov 2026). They are counts of records carrying a label; records can carry several labels, and no duplicate removal has been applied yet.

**Separation note.** Chapman counts came from a manifest summary built earlier for another paper. That was used only for a quick look. Paper 5 must rebuild its own manifests, counts and duplicate check with its own code from the raw archives, and must not reuse code or results from other papers.

## 1. Proposed shared rhythm label set: PTB-XL to Chapman (five classes)

| Class | PTB-XL statement | PTB-XL records (share; test fold 10) | Chapman label (SNOMED-CT) | Chapman records (share) |
| --- | --- | --- | --- | --- |
| SR, sinus rhythm | SR | 16,748 (76.8%; 1,674) | SR (426783006) | 8,125 (18.0%) |
| SB, sinus bradycardia | SBRAD | 637 (2.9%; 64) | SB (426177001) | 16,559 (36.7%) |
| ST, sinus tachycardia | STACH | 826 (3.8%; 82) | ST (427084000) | 7,255 (16.1%) |
| SA, sinus arrhythmia / irregularity | SARRH | 772 (3.5%; 77) | SA (427393009) | 2,550 (5.6%) |
| AFIB, atrial fibrillation | AFIB | 1,514 (6.9%; 152) | AFIB (164889003) | 1,780 (3.9%) |

PTB-XL: 21,799 records; 21,030 carry at least one rhythm statement, so 769 have none and need an explicit exclusion rule. Chapman: 45,152 records.

**What this shows (descriptive, not a result):** class prevalence differs sharply between the two datasets (for example sinus bradycardia 2.9% vs 36.7%, sinus rhythm 76.8% vs 18.0%). The study is therefore under label-prevalence shift as well as covariate shift, and definitions of the same label may differ between sites. A source-fixed abstention rule will face both. This must be stated as a limitation: the two cannot be separated with these data.

## 2. Candidates not usable as evaluation classes now

- **Atrial flutter.** PTB-XL AFLT has 73 records (7 in test fold 10). Chapman code 164890007 (acronym AF in the condition-names file, named "Atrial Flutter") has 8,060 records. Note the acronym clash: Chapman "AF" is atrial flutter and "AFIB" is atrial fibrillation. The Chapman count is very large next to PTB-XL's; do not use until understood.
- **Supraventricular tachycardia group.** PTB-XL SVTAC 27, PSVT 24, SVARR 157 (test fold 10: 3, 2, 14). Too few for a test set (project rule: fewer than 50 positives is unreliable). Chapman SVT 724, AT 297.
- Other PTB-XL rhythm statements with fewer than 50 positives in test fold 10: BIGU (8), TRIGU (2). PACE (artificial pacemaker, 28 in fold 10) is excluded as not a rhythm of clinical interest here.

## 3. Morphology classes (secondary, only if the author wants them)

Mapping is ambiguous and carries risk:

| Concept | PTB-XL | Chapman |
| --- | --- | --- |
| Right bundle branch block | CRBBB 541, IRBBB 1,118 | RBBB (59118001) 649; complete vs incomplete not distinguished |
| Left bundle branch block | CLBBB 536, ILBBB 77 | LBBB (164909002) 240; the same code is shared by three acronyms (LBBB, LBBBB, LFBBB) |
| First-degree AV block | 1AVB 793 | 1AVB (270492004) 1,140 |
| Left ventricular hypertrophy | LVH 2,132 | LVH (164873001) 647 |
| WPW | 79 | 72 |

Earlier published work (not re-checked here) relabelled complete RBBB to RBBB when matching sets. If used, the handling is fixed in the pre-registration with a sensitivity analysis.

## 4. Gaps and unverified points

- **Chapman labels use 94 SNOMED-CT codes, but the condition-names file lists fewer** (several large codes have no name there, for example 55827005 with 5,401 records and 55930002 with 4,232). None is used in the proposed rhythm set, but the incompleteness is a provenance item to record.
- Not checked: how each site defined sinus bradycardia and tachycardia (heart-rate thresholds), whether Chapman rhythm labels are mutually exclusive, and how many Chapman records carry more than one rhythm.
- **CPSC2018 is not among the local files.** The PTB-XL to CPSC2018 table cannot be built until the data are downloaded and their source, version, licence and labels are verified.
- PTB-XL: rhythm statements are on 21,030 of 21,799 records; folds follow the dataset's own recommended patient-level assignment.

## 5. Decision needed

DECIDED 21 Nov 2026 (author): use the five-class rhythm set for the Chapman external evaluation, subject to a single-label co-occurrence check; freeze it with the pre-registration. CPSC2018 is a conditional secondary replication, to be verified by about 4 Dec 2026 (see `docs/decisions_log.md`, items 6 to 8).
