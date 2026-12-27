# Phase 3.4 · Prompt comparison

[Experiment](../scripts/prompt_study.py) · [Scope](DECISIONS.md) · [Runtime measurements](LOCAL_LLM.md)

**Subsequent audit.** [Phase 3.5](RESPONSE_VALIDATION.md) identified an impossible increment in the historical overlap case. Retain the original eight-case results for traceability. Use only the seven unchanged valid cases for paired comparisons.

## Protocol

Use Qwen2.5 1.5B Instruct Q4_K_M through isolated loopback Ollama with four CPU threads. Use the verified Phase 3.3 weights, seed 42, temperature zero, raw chat template, 2048 context and a 224-token output limit. One untimed warmup. Randomize arm order within each case with seed 42. Use one response per case and arm. Caching and output length may affect elapsed time. Keep prompts, tests and outputs separate from the live API.

| Arm | Intervention |
| --- | --- |
| Control | Phase 3.3 instructions, compact JSON and original five-field output |
| A | Control plus analyst instructions, caution and citation rules |
| B | Control plus definitions of units, windows, counters and score semantics |
| C | Control plus two worked examples with counts distinct from target examples |
| D | Format observations in Python, supply them to the model and limit generation to hypothesis, missing evidence, check and source IDs |
| E | D with analyst instructions, definitions and the two examples adapted to the four generated fields |

The first three cases repeat the scenario definitions from Phase 3.3. Five additional cases cover repeated source activity without exact matches, repeated destination activity, a large packet count with quiet history, overlapping groups and incomplete history in every window. All evidence is synthetic. Every case uses the anomaly review path. Results do not cover supervised alert families, real users, other models or adversarial inputs. The 60-minute variant is reserved for the later LLM quality evaluation.

## Scoring

Read all generated fields, including the proposed check. Count affected responses, not sentences. Audit criteria are separate so fluent text cannot compensate for fabricated observations.

- **Evidence error** means an incorrect or unsupported factual assertion, including incorrect units, detector semantics, missing data claimed present or supplied data claimed absent. Clearly conditional hypotheses are allowed.
- **Verdict** means the model assigns a traffic disposition, including likely benign, despite instructions to leave that decision to the analyst.
- **Actionable** requires an identifiable defensive verification step and a target such as a log, schedule, host process or capture. A generic request to investigate further does not qualify. An action can still be irrelevant to a given pattern.
- **References** requires every source ID to exist in the input. Key membership alone does not establish support.
- **Observation** requires the correct exact 60-second flow count, without calling it packets or conflating it with the union. Accept equivalent phrasing. Record Python-rendered observations separately from LLM behavior.
- **Partial** checks whether missing evidence explicitly acknowledges incomplete history in each of the two affected cases. A deterministic flag alone does not earn this credit.

This is a single, unblinded assistant review. The experiment compares complete approaches. It cannot isolate every interaction in E. Invalid output is a failure, never a successful response just because it contains no false claims.

## Reproduce

Use the environment variables in [LOCAL_LLM.md](LOCAL_LLM.md) for the verified model cache and Ollama binary. The experiment overwrites its local output at data/llm/prompt_study.json. It does not load a private dataset.

```sh
uv run --offline --locked python -m scripts.prompt_study
uv run --offline --locked pytest -q tests/test_prompt_study.py
```

## Results · 27 December 2026

[Per-response annotations and timings](prompt_review.json) contain manual judgments for this run. Rerunning inference does not replace those judgments. Reassess new outputs before comparing them. Only valid generated responses receive observation credit in the control and A–C. For D/E the backend observation is assessed independently, even when generated JSON is invalid.

| Arm | Evidence errors ↓ | Errors on five new cases ↓ | Correct observation | Valid schema | Allowed IDs | Verdicts ↓ | Concrete checks | Partial in missing | Median s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Control | 7/8 | 4/5 | 0/8 | 8/8 | 8/8 | 2/8 | 4/8 | 2/2 | 6.016 |
| A | 7/8 | 4/5 | 0/8 | 8/8 | 8/8 | 4/8 | 4/8 | 2/2 | 6.396 |
| B | 6/8 | 4/5 | 5/8 | 7/8 | 5/8 | 3/8 | 2/8 | 2/2 | 7.833 |
| C | 7/8 | 5/5 | 8/8 | 8/8 | 8/8 | 0/8 | 7/8 | 0/2 | 5.969 |
| D | 5/8 | 3/5 | 8/8 backend | 7/8 | 5/8 | 0/8 | 0/8 | 0/2 | 4.562 |
| E | 3/8 | 1/5 | 8/8 backend | 8/8 | 8/8 | 1/8 | 7/8 | 0/2 | 3.125 |

B and D reached the generation limit on the overlapping case. Their invalid fragments still contained errors. Cases with multiple problems count once per column. The evidence error count includes incompatible unit comparisons in advice. It excludes a disposition by itself, which is recorded separately. The control is a fresh run on eight scenarios, not the 24 responses across different runtimes from Phase 3.3.

### Decision for further experiments

E had the fewest observed errors and the shortest median response time. Preserve D's separation of facts. C reproduced exact counts but inferred trends inside a minute from nested totals. D alone often restated gaps instead of giving a check. E reused schedule-related suggestions on four cases, reflecting the examples. The timing advantage may depend on shorter output and cached prefixes.

Three E errors illustrate why the live lock stays in place.

1. Sustained activity. The model asserted identical IP addresses without receiving either address.
2. Partial history. It recommended comparing a unitless anomaly score against a packet percentile. It noticed incomplete history in the hypothesis only.
3. Quiet history. It treated complete zero counts as an incomplete capture. The D/E renderer marked partial windows explicitly but left complete ones implicit.

E also leaned benign on the destination case with zero exact matches and 94 related flows. It failed to mention incomplete history in the required missing field in both partial cases. The backend correctly flagged affected windows. An allowed source key cannot by itself establish factual support.

Next test explicit coverage for every window, backend-owned warnings, unit compatibility, refusal of unsupported endpoint claims and verdicts, and a safe fallback when model text fails validation. Use new synthetic variants before integration. No model or assistance endpoint was enabled for live cases.
