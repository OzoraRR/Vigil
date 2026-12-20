# Sprint 2 · Session timeout analysis

20 December 2026 · CICIDS-2017 · [D15 and D16](DECISIONS.md) · Confirmed baseline for splitting only

## Method

Read the eight GeneratedLabelledFlows CSV members locally. After the Sprint 1 filter, 2,830,628 records remain. Parse day/month/year, interpreting 1–5 as afternoon based on the working-hour capture windows. AM/PM is inferred. Monday has seconds (529,903 records). The other 2,300,725 records have minute precision. Treat the timestamp as flow start and add duration in microseconds. These are approximations, not packet-level evidence.

Key by protocol and the sorted pair of (address, port) endpoints. Sort records by key and start. Compare each start with the maximum end reached so far for that key. Start a group on a key change or a gap strictly greater than the timeout. Overlapping intervals remain together. Labels play no role in constructing the key. This groups records for evaluation, not for reconstructing TCP connections.

There were 1,085,040 keys, 692,325 recurring and 147,786 appearing on multiple days. No group spanned days at the tested cutoffs. Of 1,487,580 same-day transitions, 678,384 had nonpositive gaps. For the 809,196 positive gaps the first quartile, median and third quartile were 22.76, 370.81 and 1559.97 seconds.

## Sensitivity

The last columns count changes in Monday's 280,690 adjacent same-key decisions when timestamps are floored or rounded to the nearest minute, retaining duration. These are sensitivity checks, not error rates against true sessions.

| Seconds | Groups, all days | Mixed benign/attack groups | Monday flips, floor | Monday flips, nearest |
|---:|---:|---:|---:|---:|
| 30 | 1,940,712 | 34,128 | 8,428 | 8,689 |
| 60 | 1,870,722 | 35,295 | 7,343 | 7,386 |
| 120 | 1,832,307 | 35,276 | 3,321 | 3,346 |
| 180 | 1,810,196 | 35,267 | 2,237 | 2,095 |
| 300 | 1,764,944 | 35,268 | 2,507 | 2,502 |

The owner selected 120 s for all protocols. Monday positive gaps in (60,90], (90,120], (120,150] number 3,500, 432 and 3,636. Extending 120 to 180 s improves rounding robustness but joins 5,861 additional UDP transitions and only 291 TCP transitions on Monday. The 180 s result is a sensitivity comparison. No ground truth establishes a unique optimum. Do not tune on Friday performance.

## Groups at 120 seconds

| Day | Groups |
|---|---:|
| Monday | 355,168 |
| Tuesday | 304,565 |
| Wednesday | 334,716 |
| Thursday | 340,125 |
| Friday | 497,733 |

| Attack label | Distinct groups containing the label |
|---|---:|
| FTP-Patator | 4,002 |
| SSH-Patator | 2,979 |
| DoS slowloris | 4,679 |
| DoS Slowhttptest | 4,771 |
| DoS Hulk | 14,337 |
| DoS GoldenEye | 7,529 |
| Heartbleed | 1 |
| Web Attack – Brute Force | 1,364 |
| Web Attack – XSS | 631 |
| Web Attack – Sql Injection | 12 |
| Infiltration | 8 |
| Bot | 1,228 |
| DDoS | 62,896 |
| PortScan | 158,823 |

Counts overlap across labels. Keep all members together. Heartbleed cannot appear in two independent group splits. Tuesday has 1,599 mixed groups (1,606 benign plus 3,087 attack records). Hold mixed groups out of calibration, leaving 430,451 benign records before other checks. Reserve Tuesday attacks for supplementary evaluation. Check duplicate identities and split disjointness separately. Same-campaign activity can span keys. No splits or models were produced.
