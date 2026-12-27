# Phase 3.8 · AI security and privacy checks

27 December 2026 · [Decision register](DECISIONS.md) D25, D40–D47 · [API](ASSISTANCE_API.md) · [Interface](design/AI_ASSISTANCE.md)

## Scope

One analyst on a trusted local machine, using the ML v1.0.0 closed-review endpoint and the assisted launcher. Treat CSV text, analyst notes, browser payloads and model output as untrusted. The analyst closes a review independently. Assistance may select a lead or return facts. It has no workflow action to save a note, verdict, prediction or generated output.

## Findings and controls

| Boundary | Control and evidence |
| --- | --- |
| Browser | Require a single local header on POST and a matching origin when supplied. Keep the trusted host check. Restrict connections and scripts to the same origin, disallow framing, suppress referrers and mark responses no-store. Chromium observed one empty POST for generation, only loopback page requests and unchanged local and session storage. Existing navigation and filters remain in browser storage. |
| Catalog | The local catalog had mode 0644. Startup now sets POSIX permissions to 0600 for SQLite and 0700 for the flow directory. Restart checks verified unchanged file contents. Assistance opens SQLite connections in query-only mode. |
| Evidence | Reject open, draft, unknown, deleted and incompatible cases. Use stored evidence regardless of client fields. Compare binary and PCA thresholds with the verified bundle and check the existing fusion rule against the recorded route. An unavailable bundle prevents advice. No prediction is rerun. |
| Prompt | Two synthetic imports with identical measurements and different notes, annotations, names and verdicts produced identical first and retry prompts and schemas. Private markers from client overrides and invalid model output were absent from prompts, responses and captured application logs in this test. |
| Runtime | The launcher previously copied the parent environment. Ollama serve and create now receive only a system search path, temporary home and directories, loopback configuration, cloud disablement and concurrency settings. Mocked process tests checked exclusion of proxy, debug and synthetic secret variables. Real local Qwen generation passed. |
| Output | Reject duplicate runtime fields, malformed or oversized responses, redirects, errors and incomplete generation. Apply the existing six validation layers to the inner claim. A guided retry uses predefined correction text. Two rejected claims produce measured facts without a suggestion. |

## CICIDS-2017 validation run

The disposable import contained 425,311 flows. The test sampled three closed cases per fusion route and supplied conflicting client evidence and verdict markers. All 30 open or draft requests were denied. All 29 model calls passed the prompt and schema marker checks. All 45 window summaries matched independent counts. Case details matched before and after each request. SQLite and Parquet SHA-256 digests matched across the full generation run. Deletion cleared the test catalog and Parquet data and blocked subsequent advice.

| Outcome | Cases |
| --- | ---: |
| Validated immediately | 1 |
| Validated on one guided retry | 12 |
| Facts only after two semantic rejections | 2 |

These 15 cases verify integration across routes. They do not estimate population risk or analyst usefulness. Fourteen first attempts failed semantic checks. Review this in the quality evaluation. The grouped test partition was untouched.

## Reproduce

Use the local [runtime and validation prerequisites](ASSISTANCE_API.md). Set VIGIL_AXE to the local axe.min.js for automated accessibility scans. The inline runner avoids overwriting the Phase 3.6 benchmark report.

```sh
pnpm --dir web build
uv run --offline --locked pytest -q
uv run --offline --locked python -m scripts.assistance_ui --ollama
uv run --offline --locked python -m scripts.accessibility
uv run --offline --locked python -m scripts.usability
uv run --offline --locked python -m scripts.live_demo
uv run --offline --locked python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from scripts.assistance_e2e import run
with TemporaryDirectory() as tmp:
    report = run(Path(tmp))
    print(report["calls"], len(report["reviews"]))
PY
```

## Limits

The checks cover the live ML flow. The separate legacy adapter has different persistence behavior. Loopback and browser restrictions do not authenticate local processes. The runtime is trusted and runs under the same OS account. No OS sandbox, host-wide packet capture, encryption at rest or secure deletion was tested. Stored features and aggregate counts may be sensitive. Consistency checks cannot establish the authenticity of a coherently modified dataset. Keep the service on loopback and protect local files, backups and runtime binaries.
