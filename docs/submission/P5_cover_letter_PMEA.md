[Date]

The Editor-in-Chief
*Physiological Measurement*
IOP Publishing / Institute of Physics and Engineering in Medicine

Dear Editor,

**Submission: "Source-fitted abstention rules for ECG rhythm classification did not hold their error target from PTB-XL to Chapman–Shaoxing/Ningbo: a pre-registered audit" (Research paper)**

I submit this manuscript for consideration as a research paper in *Physiological Measurement*. The journal's scope includes rigorous large-scale validation of existing methods and AI for ECG analysis, and this paper fits there.

Automated ECG classifiers are increasingly deployed with an abstention rule. Records the model is unsure about are passed to a human reader, and the threshold is set to meet an error target on development data. We asked whether such thresholds keep their coverage and their error target when applied unchanged to ECGs from other hospitals. The hypotheses, margins, bootstrap and decision rules were pre-registered on OSF before any model was trained (doi 10.17605/OSF.IO/F726T). The analysis code was locked with pushed git tags before any held-out data were analysed.

The main findings are:

- A rule fitted on PTB-XL to give 5% selective risk accepted 95.20% of 34 325 Chapman–Shaoxing/Ningbo ECGs with 48.84% selective risk.
- Even a threshold chosen with the external labels met the 5% target only by referring about 86% of records.
- Most errors were confident disagreements at the sinus rhythm/sinus bradycardia boundary. A model-free heart-rate audit shows that the two datasets appear to label 50–60 beats/min sinus rhythms differently.
- When that boundary was removed, coverage was compatible with being preserved.

We report every registered result first, including one that was inconclusive and one that was not estimable. The single deviation is described as decided after registration but before unblinding.

These results matter to anyone adopting automated ECG interpretation, including NHS organisations. A vendor's threshold and error rate say little about error where label definitions or the class mix differ, and local validation is needed. The study uses public data only and evaluates no commercial product.

This paper differs from two recent articles on conformal guarantees under PTB-XL to Chapman shift: Abbasi *et al* (2026, *Heart Rhythm*) and El Allam and Hamlich (2026, *Physiological Measurement*). Both control coverage or false-negative rates of prediction sets. We study the realised selective risk of source-frozen abstention rules for single-label rhythm classification on the 45 152-record Chapman–Shaoxing/Ningbo database, with an analysis of what the excess error is associated with.

The manuscript has not been published and is not under consideration elsewhere. [If posted: A preprint is available at (arXiv/medRxiv identifier), in line with IOP Publishing's preprint policy.] I request single-anonymous review, because the pre-registration is public and names the author. Code, model outputs, weights, lock files and a pinned container definition are openly available at [REPOSITORY URL]. The use of an AI assistant is disclosed in the Acknowledgements, as IOP Publishing's policy requires. I have no competing interests to declare other than those stated in the manuscript.

Yours sincerely,

Ayodele Kolawole
[Affiliation]
[Email] · ORCID [iD]
