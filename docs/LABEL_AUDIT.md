# Phase 1.2 · CICIDS-2017 label audit

D23–D25 remain fixed. This proposed target mapping is for offline review. No inference code consumes these targets.

Run `uv run --locked python -m vigil.label_audit` with the Sprint 2 cache and its original ZIP. The audit verifies the source digest, checks eight 85-column headers, reapplies duration and packet filters and compares every accepted record number and label by file. The WebAttacks member uses Windows-1252. All eight comparisons passed.

Of 3,119,345 CSV records excluding headers, 2,830,628 passed. Rejected records comprised 288,602 unlabeled rows in WebAttacks and 115 BENIGN rows. No labeled attack was rejected. The accepted set contains 203 repeated full-record fingerprints beyond first occurrences. Preserve rows and verify fingerprint disjointness during splitting.

## Supervised targets

Keep the original label. Before D26 the original inventory mapped BENIGN to BENIGN (2,272,982) and the 14 explicitly recognized attack labels to ATTACK (557,646). Reject unknown and missing labels. BENIGN has a null family and never supplies a family training target.

| Proposed family | Source labels | Flows | Distinct session groups | Day |
| --- | --- | ---: | ---: | --- |
| DoS | DoS Hulk, DoS GoldenEye, DoS slowloris, DoS Slowhttptest | 252661 | 31316 | Wed |
| Reconnaissance | PortScan | 158930 | 158823 | Fri |
| DDoS | DDoS | 128027 | 62896 | Fri |
| Brute Force | FTP-Patator, SSH-Patator | 13835 | 6981 | Tue |
| Web Attack | Web Attack – Brute Force, Web Attack – XSS, Web Attack – Sql Injection | 2180 | 2007 | Thu |
| Botnet | Bot | 1966 | 1228 | Fri |
| Infiltration | Infiltration | 36 | 8 | Thu |
| Heartbleed | Heartbleed | 11 | 1 | Wed |

Web Attack follows the application context of the source taxonomy. Preserve subtype reporting so that XSS and SQL injection are visible. The table above preserves the original inventory. D26 excludes the last two rows from every experiment.

## Implications for Phase 1.3

D26 removes 36 Infiltration and 11 Heartbleed flows before constructing targets and context, including for anomaly detection and withheld-category studies. Running the audit writes data/phase1/flows.parquet. It retains 2,272,982 BENIGN and 557,599 ATTACK rows across 12 attack labels and six families. Preserve the single BENIGN row sharing an excluded session. Keep the 35,275 remaining mixed groups intact. Recheck group and fingerprint overlap for new splits. Keep target columns out of features. No claims about the excluded attacks follow from future results. Historical reports retain their original population.
