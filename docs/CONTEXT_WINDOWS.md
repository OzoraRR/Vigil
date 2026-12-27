# Phase 3.2 · Related activity windows

[Scope D41 and D42](DECISIONS.md) · [Aggregate results](context_windows.json) · [Experiment](../scripts/context_windows.py)

## Recommendation

Use 1, 5 and 15 minutes as the compact candidate for the local LLM benchmark. Retain B (1 and 15 minutes) as control. Compare the four-window variant including 60 minutes when long-history accuracy matters. This recommendation preserves a direct one-minute burst count and obtains 82.9% of the best observed queue error reduction relative to B. This is a post-experiment preference, not a fixed product constraint or evidence of better detection. The 5 and 15 minute pair is a competitive compact alternative if the explicit one-minute count can be dropped.

| Minutes | Queue error | Alert error | Review error | All error | CPU µs | Wall P95 µs | Mean JSON bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1.55725 | 1.58153 | 1.22183 | 1.60830 | 10.35 | 11.25 | 69.6 |
| 1, 15 (B) | 0.33710 | 0.34701 | 0.20024 | 0.34958 | 14.99 | 15.66 | 142.6 |
| 5, 15 | 0.18581 | 0.19036 | 0.12300 | 0.26823 | 14.84 | 16.16 | 145.2 |
| 1, 5, 15 | 0.15821 | 0.16168 | 0.11030 | 0.24853 | 19.26 | 20.58 | 213.8 |
| 1, 15, 60 | 0.30008 | 0.31022 | 0.16000 | 0.25281 | 19.37 | 21.05 | 217.2 |
| 5, 15, 60 | 0.14880 | 0.15358 | 0.08276 | 0.17146 | 19.12 | 20.71 | 219.8 |
| 1, 5, 15, 60 | 0.12119 | 0.12489 | 0.07006 | 0.15176 | 23.71 | 25.42 | 288.4 |

Adding five minutes to B lowers queue error by 53.1% and adds 71.2 bytes. Adding one hour next reduces remaining error by 23.4% and adds 74.6 bytes. For probes below 15 minutes, both finalists score 0.14023 against B's 0.40857. The benefit of one hour is confined to longer probes under this metric.

## What was measured

- Hash-checked CICIDS-2017 archive and frozen validation partition. Joined endpoint metadata by source and record in validation order. Used saved validation predictions and fusion rules for 83,819 alerts and 6,245 reviews. No testing partition, training, label-based selection or live database writes.
- The 425,311 validation rows form one isolated import. Group splitting leaves incomplete traffic history. A partial flag marks windows extending before the first observed row of a day. It cannot detect internal gaps or recover omitted sessions. After a common one-hour warmup, 379,008 rows remained including 82,884 alerts and 6,000 reviews. The queue mean is dominated by alerts.
- Count starts in [t − window, t), excluding tied timestamps and future rows. Use exact, source and destination groups plus their unique union via source + destination − endpoint pair. The union is excluded from the quality score to avoid extra weight. Output coverage arrays follow that same four-column order.
- Resource tests cover all 31 nonempty subsets of 10, 60, 300, 900 and 3600 seconds. The [capture precision audit](SESSION_TIMEOUT.md) permits 10 seconds only on Monday. Only 452 of 90,064 queued records have second precision. Other rows return null for 10 seconds. For 451 eligible Monday queue cases, adding 10 seconds reduced 30-second reconstruction error from 0.25402 to 0.14063. This cannot establish subminute utility on attack days.
- Compare the 15 distinct minute combinations at probe horizons of 2, 3, 4, 6, 10, 12, 20, 30 and 45 minutes. Linearly interpolate cumulative counts between supplied windows starting from zero. Carry the last count forward beyond the longest window. Compare against direct counts using mean absolute difference of log1p counts across groups, rows and probes. Lower is better. The short score uses the first six probes. The full score rewards long coverage and does not directly reward observing bursts below two minutes. No claim about LLM accuracy, attack recall or false positives follows.

## Laptop measurements

Intel Core Ultra 7 155H, about 15 GiB RAM, Linux. Shared sorted indexes built in 135 ms wall and 202 ms CPU. Index arrays occupied 25.96 MiB. Process RSS rose from 193.3 to 284.8 MiB during the build. Peak through query timing was 288.1 MiB. Peak including offline quality calculations was 347 MiB. These exclude the separate archive preparation process. RAM is shared across choices because windows reuse the same four indexes.

Median of three rounds, each using the same 1,000 sampled queue cases across combinations, seed 42, randomized order and 50 warmups per combination. CPU is mean process time per request in each round. Timings cover in-memory lookup and JSON serialization only. Size measures the activity fragment in bytes, excluding prompt text, API, disk access and LLM generation. No runtime or tokenizer has been selected. Tests compare indexed counts with direct scans and the experiment checks JSON counts against vectorized counts for 1,000 cases.

## Reproduce

Use the provisioned checkout with VIGIL_CSV_ZIP pointing to the original archive and the local split and fusion artifacts. Run from the repository root. The script deletes temporary metadata and replaces the aggregate JSON. Timings depend on laptop load.

```sh
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --offline --locked python -m scripts.context_windows
uv run --offline --locked pytest -q
```
