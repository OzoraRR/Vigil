# Phase 1 · Offline temporal windows

Retain the 60-second control for this export. The data cannot resolve the intended short bursts. No production settings changed.

## Detection

Frozen D-hybrid forest, seed 42. Reuse Monday training (529,903) for each window's pair-start and distinct destination port P99. Divide counts by their respective P99 floored at one. Extend the baseline by taking the maximum normalized count across windows before applying the same 0.15 log1p bonus. This aggregation is an experimental choice. Recalibrate each variant on 430,451 Tuesday BENIGN rows at the same nominal 0.5% rate using the higher quantile and strict greater-than. Wednesday and Thursday validation includes 254,888 attack and 896,747 benign flows. Friday was excluded. Results describe one capture and one seed.

| Mode | TP | FP | Recall % | Macro recall % | Precision % | FPR % | Recall near 2% FPR % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Previous minute | 226921 | 13845 | 89.028 | 34.146 | 94.250 | 1.544 | 90.223 |
| Tumbling | 226899 | 22530 | 89.019 | 33.294 | 90.967 | 2.512 | 84.493 |
| Sliding | 223647 | 13541 | 87.743 | 31.794 | 94.291 | 1.510 | 90.865 |
| Hopping | 223895 | 13608 | 87.841 | 32.111 | 94.270 | 1.517 | 90.936 |
| Hybrid | 223895 | 13608 | 87.841 | 32.111 | 94.270 | 1.517 | 90.936 |

Macro recall gives equal weight to nine attack labels. The final column uses a validation-derived threshold for comparison only. Hopping and hybrid warrant a second-resolution follow-up at a matched budget. At the Tuesday-calibrated operating points they save 237 false alarms but miss 3,026 additional attacks compared with the control.

## Clock resolution

Each directed pair resets by partition and day. At time t use [end − width, end), excluding ties. The control uses the previous complete clock minute. For widths 10, 60 and 300 seconds, tumbling rounds end down by width, sliding uses the recorded second, hopping rounds down to five seconds and hybrid slides at 10 seconds and hops otherwise. No invented sub-minute ordering.

Raw timestamps include seconds on Monday. All Tuesday through Thursday development records land on minute boundaries. Thus 10-second histories are empty at evaluation. Monday P99 differences account for different sliding and hopping scores on identical validation counts. Rounding Monday down to minutes in a second control produced identical scores for sliding, hopping and hybrid on every row (87.802% recall, 1.671% FPR). Neither burst nor low-rate detection superiority is established. Repeat with time-resolved labeled data before adopting a new strategy.

## Laptop measurements

Intel Core Ultra 7 155H, 15 GiB reported RAM. Three sequential runs per variant in fresh processes with rotated order. Median seconds, maximum observed process RSS. CPU seconds include all threads. CPU near 100% represents one logical core.

| Mode | Context s | Cached pipeline s | CPU s | CPU % | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Previous minute | 0.770 | 1.505 | 1.615 | 107.3 | 715 |
| Tumbling | 1.424 | 2.281 | 2.381 | 104.4 | 771 |
| Sliding | 1.413 | 2.258 | 2.366 | 104.7 | 817 |
| Hopping | 1.402 | 2.244 | 2.348 | 104.4 | 813 |
| Hybrid | 1.403 | 2.228 | 2.331 | 104.7 | 843 |

All modes use the same offline vectorized engine. Context includes sorting, counts and pair gap mean and population standard deviation. Gap statistics remain diagnostic and are unavailable for fewer than two starts. The cached pipeline includes reading prepared events, context, normalization, calibration and decisions. Control additionally checks both counts against the original export. Measurements exclude ZIP parsing, endpoint joins, shared forest scoring (6.75 s once), startup and metric reporting. RSS excludes the separate preparation process. Small time differences between multi-window strategies are inconclusive.

## Reproduce

Generate trusted [Sprint 2.1](SPRINT_2_1.md) artifacts in data/sprint21/r1 first. Use Linux from the repository root.

```sh
POLARS_MAX_THREADS=4 OPENBLAS_NUM_THREADS=1 uv run --locked python -m vigil.windows
uv run --locked pytest -q
```

Local outputs under data/windows include events.parquet, results.json and minute_control.json. Repeating replaces these benchmark files. Keep them private.
