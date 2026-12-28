# Phase 3.10 · Analyst walkthrough and acceptance

28 December 2026 · [D50](DECISIONS.md) · [Phase 3.9 baseline](AI_QUALITY.md) · [Previous](ai_acceptance_previous.json) · [Revised](ai_acceptance_current.json) · [API checks](acceptance_e2e.json)

## Scope and decision

This is a simulated analyst walkthrough and technical acceptance test for local, post-verdict assistance. No human analyst supplied ratings. The scenarios informed the changes and the rubric, so the exercise measures conformance on known cases. It cannot estimate independent analyst agreement, attack detection accuracy or time saved.

Each case asks which evidence to inspect first, whether that inspection could distinguish explanations, and when to withhold a lead. An acceptable suggestion names the measurement, acknowledges what is missing, identifies a log source and tells the analyst what to compare. It must leave intent, detection and the closed review unchanged.

## Walkthrough

| Evidence pattern | Problem with the earlier first check | Revised first check |
| --- | --- | --- |
| Synthetic sustained activity, three source and two destination matches in one minute, six exact matches over five minutes | The single extra flow weakly supports a client job. | Compare timing and outcomes for the repeated connections in host logs. Regular spacing warrants checking a schedule. Repeated failures suggest retries. |
| Nearly equal endpoint counts, no other usable evidence | A one-flow difference was sufficient to speculate about a process. | Show measurements without a hypothesis. One more recorded connection could change the comparison. |
| Strong source concentration with sparse matches only over 15 minutes | Two distant matches can distract from recent source activity. | Match source connections to process IDs over the preceding minute. Check whether one process accounts for the pattern. |
| Elevated packet count with incomplete capture | Investigating the collector first can obscure evidence about the selected flow itself. | Keep the coverage warning and compare application transfer times and bytes against the flow. An elevated packet count alone cannot establish a transfer. |
| High repeated activity | Scheduled polling implied a specific explanation without timing data. | Check regularity and outcomes before distinguishing scheduled work from a burst of retries. |

Exact matches share the source, destination, destination port and protocol. They can overlap with both endpoint groups. Overlapping windows are not independent confirmation.

## Review policy

The [prioritization function](../vigil/advice.py) runs after eligibility and before local generation. These are provisional analyst-assistance heuristics, independent of ML and fusion thresholds.

- Require a difference of at least two prior flows and a ratio of at least two to one for a directional lead. A zero smaller count still requires at least two on the larger side. This suppresses weak contrasts and can hide useful small differences.
- Keep the shortest qualifying window per check. A repeated-flow check requires complete coverage. A repeat seen only at 15 minutes yields to a strong current-minute direction or an elevated packet count.
- Prefer direct packet evidence above the training P95 to directional or capture checks. Always preserve coverage warnings. A complete short-window repeat can remain an alternative. A marginal P95 exceedance may deserve less weight in another deployment.
- Reject any returned combination outside the offered set, including a previously valid but deprioritized claim. Keep one guided retry at most. Skip generation on an empty set. No retrieval, automatic action or decision change.

## Scoring

The comparison reuses two disjoint sets of 15 validation flow IDs across five decision routes from a 425,311-flow import. Cases can share traffic context. The [rubric](../scripts/ai_acceptance.py) uses R for repeated connections, C for source process, S for destination service, T for transfer, G for capture coverage and N for measurements only. Two validation scenarios allow two reasonable checks. The reports store ordered category codes and aggregate counts without raw flows, notes or model text.

| Set | Previous agreement | Revised agreement | Previous leads | Revised leads |
| --- | ---: | ---: | ---: | ---: |
| Replay | 12/15 | 15/15 | 13 | 12 |
| Additional | 12/15 | 15/15 | 14 | 13 |

Of 17 validation cases with several eligible rows, only 12 had distinct checks. Four cases changed the first check and two weak contrasts changed to facts only. After prioritization, 23 cases had one check, two had alternatives and five had none. The model still receives a single eligible row when only one survives. Most of this gain comes from backend filtering. The benefit of using a model on single-choice cases remains unproven.

The twelve valid synthetic cases improved from 10 to 12 rubric matches, including two abstentions in each run. The sustained and limited-history cases changed. The impossible overlap fixture remains a negative test. All 25 revised validation leads and 10 synthetic leads passed on their first call. A separate live API replay checked 15 closed cases, all 45 independent window summaries, open and draft rejection, unchanged SQLite and Parquet digests, and deletion. These runs overlapped on the same machine. Do not compare their latency with isolated benchmarks.

**Technical acceptance passed for the tested local workflow. Human acceptance remains open.** A follow-up study should use unseen cases and compare the analyst's initial choice with the suggestion and a rule-only alternative, hiding which method produced each. Record whether the log source is available, whether the check changes the next action and whether a useful alternative was suppressed. Keep verdicts locked. Do not store raw case data in the study notes.

## Reproduction

Use the [local prerequisites](ASSISTANCE_API.md) and a local axe.min.js via VIGIL_AXE for accessibility checks. The previous arm reproduces Phase 3.9 selection using the original candidates. The initial baseline was collected before the copy edits and scored retrospectively. The arm compares check IDs, not historical wording.

```sh
uv run --offline --locked python -m scripts.ai_acceptance --previous
uv run --offline --locked python -m scripts.ai_acceptance
uv run --offline --locked python -m scripts.assistance_e2e
uv run --offline --locked pytest -q
pnpm --dir web build
uv run --offline --locked python -m scripts.assistance_ui --ollama
```
