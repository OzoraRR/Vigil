# Phase 3.9 · Quality of local investigation suggestions

27 December 2026 · [D43, D46 and D49](DECISIONS.md) · [Comparison data](quality_comparison.json) · [API replay](quality_e2e.json)

## Finding

The [original run](assistance_e2e.json) retained rejection categories only. On a fresh replay, all 14 rejected first proposals copied the correct packet count and unit but selected transfer at or below the benign P95 of 41 packets. The rule requires strictly more than 41. Twelve had an alternative supported lead. Two had no eligible choice, yet the original schema required a proposal.

The last worked example demonstrated transfer above P95. Removing just that line raised first-pass acceptance from 1 to 6 of 15. Seven responses still proposed polling with zero exact matches and two cited zero source counts for unsupported checks. This controlled change suggests sensitivity to the example. It cannot establish the model's internal reasoning. The old prompt asked a small model to both decide eligibility and select a lead.

## Intervention

The backend now enumerates supported combinations from verified evidence before the first call. Each choice includes the source, actual count, unit, hypothesis and defensive check. Qwen chooses a complete row. Independent validation checks the returned combination even when each field passes its own enum. Invalid responses still get one guided correction at most. The no_match state returns facts immediately without a model call or retry button.

The fixed explanations now identify what the measurement cannot establish. For example, elevated packet count alone cannot establish transfer volume. A repeated connection suggests checking intervals against schedules. Counts do not prove periodicity. The detection pipeline, verdict, thresholds and six validation layers are unchanged.

## Validation results

The local import contained 425,311 CICIDS-2017 validation flows. Replay used the first, middle and last record per fusion route. The additional set used three other IDs per route sampled with seed 390. These sets are disjoint by flow ID and may share context. Neither represents prevalence. No grouped test data or attack labels were used to choose leads.

| Set and method | Cases | Valid first proposals | Skipped | Recovered on retry | Final leads | Calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Replay, original | 15 | 1 | 0 | 12 | 13 | 29 |
| Replay, optimized | 15 | 13 | 2 | 0 | 13 | 13 |
| Additional, original | 15 | 1 | 0 | 13 | 14 | 29 |
| Additional, optimized | 15 | 14 | 1 | 0 | 14 | 14 |

The same 27 cases received supported suggestions. Generation calls fell from 58 to 27. Of the 27 eligible cases, 10 had one choice and 17 offered alternatives. No accepted suggestion violated the measured rules. This is constrained selection accuracy. It does not measure true causes, analyst agreement or whether Qwen chose the most useful eligible action.

Under D43, a study-only 60-minute window allowed additional exact-match and coverage checks. It provided one more eligible lead on replay, none on the additional set. The hour was cited once in 30 cases. Retain 1, 5 and 15 minutes for live use. The evidence for changing the contract is limited.

Of twelve valid synthetic probes, ten selected supported checks immediately and two abstained correctly. Source, destination, elevated packets and incomplete coverage each triggered the corresponding targeted check in isolated scenarios. On the sustained fixture, Qwen chose a source-process check based on 3 versus 2 flows despite 6 exact matches over five minutes. The alternative schedule check merits analyst comparison. An impossible overlap fixture remains excluded and tested separately.

## End-to-end checks

The [new API run](quality_e2e.json) matched all 45 independently computed window summaries. All 30 open or draft requests were denied. Case details, SQLite and Parquet were unchanged across assistance. The 15 requests took a median 3.448 seconds, including two zero-generation results, versus 4.946 seconds in the [historical run](assistance_e2e.json). This is a single comparison across runs. Linux child usage was 195.41 CPU seconds including runtime setup and a largest child peak RSS of about 1.73 GiB. This is neither whole-machine memory nor a comparative energy measurement.

## Reproduce

Use the [provisioned local environment](ASSISTANCE_API.md). Qwen2.5 1.5B Q4_K_M uses CPU, four threads, temperature zero and seed 42. Each run uses a disposable workspace. The paired study reverses case order and shuffles the two window variants within each case with seed 39. The comparison file consolidates aggregate outputs. Baseline lead names were not logged. Some studies overlapped on the laptop, so use separate API runs for indicative latency.

```sh
uv run --offline --locked python -m scripts.ai_quality --arm baseline
uv run --offline --locked python -m scripts.ai_quality --arm ablation
uv run --offline --locked python -m scripts.ai_quality --arm paired
uv run --offline --locked python -m scripts.ai_quality --arm synthetic
uv run --offline --locked python -m scripts.assistance_e2e
uv run --offline --locked pytest -q
pnpm --dir web build
uv run --offline --locked python -m scripts.assistance_ui --ollama
```
