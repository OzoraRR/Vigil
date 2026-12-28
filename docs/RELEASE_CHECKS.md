# Vigil 1.0.1 · Engineering and release review

28 December 2026 · [Setup](../README.md) · [Local security](../SECURITY.md) · [Workflow](../.github/workflows/checks.yml) · [GitHub runs](https://github.com/OzoraRR/Vigil/actions)

## Acceptance evidence

| Scope | Observed result | Boundary |
| --- | --- | --- |
| Isolated clone with no data or model directory | 241 passed, 11 skipped, 55% Python line coverage. Frontend build, Chromium fixture investigation and aggregate notebook passed. Working tree stayed clean. | Rehearsal used cached dependencies. Skips require private files. GitHub also runs the aggregate notebook and checks 13 SVG charts in memory. |
| Provisioned checkout | 252 passed, 63% Python line coverage. Live and pipeline modules each reached 95%. | Historical training and experiments are included in the denominator. HTTPX2 replaces the deprecated test client dependency. |
| ML import through deletion | 425,311 validation flows matched 83,819 attack alerts, 6,245 anomaly reviews and 335,247 unflagged flows. | Temporary storage. No new access to the grouped test for tuning. |
| Browser and local assistance | 423 layout checks and 36 AI panel layouts with axe, keyboard navigation, emulated touch and a real local Qwen request passed. | Chromium automation. Independent accessibility and analyst reviews remain open. |
| Code and packaging | Ruff lint and format, actionlint, locked builds and indexed path checks passed. | Build emitted module directive warnings. No production hosting or load certification. |

The [synthetic recording](investigation.webm) shows an anomaly review, analyst reasoning, permanent closure and optional guidance. Recreate the walkthrough on a provisioned machine with `uv run --locked python -m scripts.portfolio_demo`. The distributed clip is compressed. Use a disposable checkout for recording.

## Recheck from the repository root

Follow the README install and web build first. Use Python 3.12. The fixture coverage gates are 54% across vigil and 95% combined across workbench, advice and ollama. The private integration run measures additional paths separately.

```sh
uv run --locked python -m scripts.release_check --tag v1.0.1
uvx ruff@0.17.8 check .
uvx ruff@0.17.8 format --check vigil scripts tests
uv run --locked --with coverage==7.18.1 coverage run --source=vigil -m pytest -q -rs
uv run --locked --with coverage==7.18.1 coverage report
uv run --locked playwright install chromium --only-shell
uv run --locked python -m scripts.demo
uv run --locked --group notebook python -m scripts.notebook_check
```

On a trusted [provisioned checkout](REPRODUCIBILITY.md), configure the [local runtime](ASSISTANCE_API.md) and point VIGIL_AXE at a local axe.min.js. Use the original training thread limits from the README.

```sh
uv run --locked python -m scripts.live_demo --validation
uv run --locked python -m scripts.accessibility
uv run --locked python -m scripts.usability
uv run --locked python -m scripts.assistance_ui --ollama
uv run --locked python -m scripts.queue_benchmark
```

## Queue latency on the owner's machine

Loopback API, temporary validation import, no saved reviews, page size 25. Median of ten warm requests after two warmups per query. The optimized path avoids joining an empty review table and compares a canonical record number numerically.

| Query | Matching rows | Before | After |
| --- | ---: | ---: | ---: |
| Attack alerts | 83,819 | 11.12 ms | 7.32 ms |
| Exact record number | 1 | 19.25 ms | 5.90 ms |
| Open queue | 90,064 | 15.22 ms | 14.52 ms |

These timings exclude import and rendering. Repeat with a populated review store before extrapolating to long-running investigations.

## Dependency and distribution review

The 1.0.1 audit reported no known vulnerabilities among 33 default Python packages, 68 including the notebook, and 71 frontend dependencies. The 1.0.0 notebook environment included Pillow 13.0.0 ([GHSA-rr9w-vmjp-9cg9](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9)). The report now renders static SVG using IPython and the standard library. Removing Matplotlib and Seaborn removed the transitive Pillow dependency. No advisory exception is configured. The POSIX notebook check uses IPC inside a temporary directory. Interactive kernel settings depend on your editor.

CI scans all fetched history with Gitleaks 8.30.1 and audits the lockfiles on pushes, pull requests, manual runs and Mondays at 02:17 UTC. The weekly run skips the browser suite. CI pins actions to commit IDs and verifies downloaded uv and Gitleaks archives by SHA-256. Findings or scanner outages stop publication. Rerun a transient failure after service recovery. Check whether a finding is relevant and update the affected dependency before tagging. Results are time-sensitive and do not prove the absence of vulnerabilities.

```sh
uv export --locked --all-groups --no-emit-project --no-annotate --format requirements.txt | uvx --python 3.12 pip-audit@2.10.1 --require-hashes --disable-pip -r -
pnpm --dir web audit
gitleaks git --redact --no-banner --log-opts=--all .
git diff --cached --check
```

Inspect scanner matches locally. Review tracked paths, prior commits and media separately. Never include private artifacts in CI. A private version tag triggers the release job only after fixture success and version verification. Confirm the published tag resolves to the reviewed main commit. For rollback, return to the prior trusted checkout with compatible local artifacts and a protected backup of its store. A source rollback does not restore deleted records.

## Owner walkthrough

Trace one synthetic flow through its feature values, model and threshold. Explain why an anomaly can warrant investigation without proving an attack. Record the verdict before viewing assistance. Compare the suggested check with your own and document one limitation in the [learning log](LEARNING_LOG.md).
