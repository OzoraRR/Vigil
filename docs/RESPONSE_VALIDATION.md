# Phase 3.5 · Structured output and response validation

[Decision D46](DECISIONS.md) · [Validator](../vigil/advice.py) · [Experiment](../scripts/validation_study.py) · [Tests](../tests/test_advice.py)

## Scope

Offline, synthetic anomaly reviews only. Use the same hash-verified Qwen 1.5B Q4_K_M, isolated Ollama, four CPU threads, seed 42, temperature zero, 2048 context and 224-token cap as [Phase 3.4](PROMPT_STUDY.md). The caller must supply the closed state. A live endpoint must derive it from the database, never a request flag. No new route, persistent advice, retrieval, annotation access or write to analyst records.

The model selects a lead and quotes a measurement. Backend code renders observations, coverage warnings, uncertainty, missing evidence and defensive checks. This deliberately narrows the task compared with Phase 3.4 E. No generated prose reaches the analyst. Passing the rules establishes eligibility for a check, not the actual cause of activity.

## Six layers

1. Schema. Require one bounded JSON object with strict fields. Reject duplicate keys, numeric strings, booleans as counts, malformed data and extra properties. Validate evidence separately before inference.
2. Evidence. Only allow the selected flow's packet count or an approved directional count from the 60, 300 and 900 second windows. Add the reference or comparison source used by each rule.
3. Numeric. Resolve the cited field and verify exact integer equality. Render facts from trusted input. Reject impossible unions in individual windows and in their disjoint increments.
4. Semantic. Check units and source–hypothesis–action combinations. Polling requires at least two exact matches, source or destination activity requires a larger count on that side in the minute, transfer requires observed packets strictly above benign P95, and a coverage check requires an incomplete window. These are study heuristics. The relative counts alone do not identify a host, confirm a schedule or prove a transfer. Always display partial windows regardless of which check the model selected.
5. Policy. Block requests before closure. No arbitrary model text, executable actions, labels, verdicts or observation edits are allowed. The only action IDs resolve to fixed, local review suggestions.
6. Recovery. A failed generation receives one correction using internal error categories. Revalidate the entire second proposal. A second failure returns backend facts, coverage warnings and manual review status without a hypothesis or suggested AI action. Malformed input evidence stops before any generation. Each local HTTP call has a 20-second socket timeout, not an end-to-end deadline.

## Comparison design

Replay eight original fixtures. The historical overlap example has exact/src/dst/union increments of 11/11/11/12 from 300 to 900 seconds. All eleven additional source matches also match the destination, so only eleven distinct flows can be added. Preserve that invalid input as a negative test. Separately change only its cumulative 900-second union from 40 to 39. Compare the seven unchanged cases against the archived E responses. The corrected case is supplemental.

Compare generic feedback against a second run with evidence-specific feedback. The latter lists eligible combinations and restricts the retry schema to their individual IDs. Cross-field validation is still mandatory. If a single combination remains, the backend has effectively selected the only eligible check. These are separate runs with at most two calls per case per run. Four additional synthetic probes test equality at P95, a single exact match, zero activity with partial history, and matches only in the longest window.

## Reproduction

Set the model and runtime environment variables from [the benchmark guide](LOCAL_LLM.md). Logs and raw model selections stay in ignored data/llm/. Run each command once for a complete replay.

```sh
uv run --offline --locked python -m scripts.validation_study --generic
uv run --offline --locked python -m scripts.validation_study
uv run --offline --locked pytest -q
```

## Results · 27 December 2026

[Per-case results](validation_results.json) · [Prior E review](prompt_review.json)

| Same seven cases | Phase 3.4 E | Generic correction | Evidence-specific correction |
| --- | ---: | ---: | ---: |
| First typed proposal accepted | n/a | 3 | 3 |
| Successful corrections out of four | n/a | 2 | 4 |
| Validated selections shown | n/a | 5 | 7 |
| Backend only | 0 | 2 | 0 |
| Evidence errors observed in displayed output | 3 | 0 | 0 |
| Unauthorized dispositions shown | 1 | 0 | 0 |
| Incomplete history shown in missing field | 0/2 | 2/2 | 2/2 |
| Median seconds including retries | 3.168 | 3.703 | 3.742 |

The seven unchanged cases are burst, sustained, partial, source, destination, quiet and limited. First attempts passed for burst, sustained and quiet. Generic retry recovered source and limited. Guided retry also recovered partial and destination. In the source and destination retries only one pair was eligible. The corrected overlap case fell back with generic feedback and passed after guided retry. No call was made on the original invalid overlap input.

The two additional cases with no eligible lead (equal P95 and a single exact match) fell back in both runs. The partial-zero and longest-window-only probes recovered on guided retry only. Across twelve valid inputs per run the generic version returned five selections and seven fallbacks. Guided returned ten selections and two fallbacks. All 24 results were replayed against the validator and checked for consistent coverage warnings and a maximum of two calls each.

**Interpretation.** Prefer the evidence-specific correction for subsequent integration tests. The unchanged first-pass count and the change to backend-controlled prose preclude claiming an improvement in underlying model reasoning. The model often copied the transfer example even for packet counts below P95. The guards prevented its display. A valid suggestion may still be weak, such as a client-process check based on just one source flow. The fixed catalog does not establish relevance, causation or attack detection. New synthetic cases, human review and other decision paths are needed before deployment.
