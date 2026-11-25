| Set | Records | Patients | SR, n (%) | SB, n (%) | ST, n (%) | SA, n (%) | AFIB, n (%) | Age, median (IQR)* | Male, % |
|---|---|---|---|---|---|---|---|---|---|
| PTB-XL folds 1-7 (training) | 14,347 | 12,500 | 11,731 (81.8) | 442 (3.1) | 578 (4.0) | 537 (3.7) | 1,059 (7.4) | 61 (49-71) | 51.4 |
| PTB-XL fold 8 (tuning, temperature) | 2,048 | 1,790 | 1,672 (81.6) | 64 (3.1) | 83 (4.1) | 77 (3.8) | 152 (7.4) | 61 (49-72) | 51.8 |
| PTB-XL fold 9 (rule fitting) | 2,045 | 1,833 | 1,670 (81.7) | 64 (3.1) | 83 (4.1) | 77 (3.8) | 151 (7.4) | 62 (49-72) | 51.7 |
| PTB-XL fold 10 (internal test) | 2,047 | 1,782 | 1,673 (81.7) | 64 (3.1) | 82 (4.0) | 76 (3.7) | 152 (7.4) | 62 (50-73) | 51.7 |
| Chapman-Shaoxing/Ningbo (external) | 34,325 | n/a (no patient IDs) | 7,880 (23.0) | 15,823 (46.1) | 7,232 (21.1) | 1,626 (4.7) | 1,764 (5.1) | 58 (45-69) | 55.9 |

*PTB-XL ages above 89 are top-coded as 300 and are excluded from the median; Chapman ages outside 0-120 excluded. Sources: manifests/ptbxl_manifest.csv, manifests/chapman_manifest.csv (pinned by SHA-256 in configs/pipeline_v1.0.json), runs P5-20261124-001 (array build) and P5-20261124-018 (Chapman analysis set, 34,325 records).
