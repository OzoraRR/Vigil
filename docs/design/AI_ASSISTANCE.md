# Phase 3.7 · AI assistance

[D47](../DECISIONS.md) · [Local launcher and API](../ASSISTANCE_API.md) · [Review workflow](../LIVE.md)

In Investigations, select a closed flow, expand **AI assistance** and press **Generate analysis**. Opening the section makes no request. For a keyboard walkthrough, Tab from the read-only notes, press Enter on the summary, then Tab and Enter on the button. Use the synthetic sample for practice. Closing a review is permanent.

- **Local AI · Validated selection** shows a hypothesis, missing evidence, a recommended check and the measurements behind the lead. Validation checks the selection against available evidence. A transfer hypothesis still requires confirmation from application logs. The [review policy](../AI_ACCEPTANCE.md) can narrow the available choices to a single check.
- **Measured facts only** explains why generation was unavailable, rejected or skipped. When no hypothesis meets the evidence rules, Vigil omits the retry button. Repeating the same evidence would yield the same empty list. Compare observed packets with the benign reference and read the four related-flow counts per window. The unique count removes overlap. Incomplete windows are marked explicitly.
- A request failure offers **Try again**. The browser stops waiting after 50 seconds. Each manual request allows at most one guided correction on the server. A second click during generation cannot start another request from the panel.

Collapsing the panel retains the result in memory. Changing cases or reloading clears it. The browser discards mismatched batch, flow or revision responses. Leaving a case cancels the browser request. Local inference may still finish. The result never updates notes, verdict or detection.

## Synthetic previews

The regression uses a fixed selection and a simulated offline response for repeatable screenshots.

[Desktop lead](ai-validated.png) · [Mobile facts](ai-facts-mobile.png)

## Reproduce

Use the provisioned [runtime](../ASSISTANCE_API.md) and Chromium. Set VIGIL_AXE to a local axe.min.js to include automated scans. Omit --ollama to run only the controlled cases. The validation walkthrough needs the local validation partition and uses a disposable database without a model assistant.

```sh
pnpm --dir web build
uv run --offline --locked python -m scripts.assistance_ui --ollama
uv run --offline --locked python -m scripts.live_demo --validation
uv run --offline --locked python -m scripts.accessibility
uv run --offline --locked python -m scripts.usability
uv run --offline --locked pytest -q
```

The assistance test covers two result modes at six widths from 320 to 1280 CSS pixels and three root text sizes from 100% to 200%. It checks keyboard focus, incomplete history, service failures, duplicate activation, response identity, switching flows while waiting and reload. A separate real Qwen run checks the synthetic case through the browser. The validation walkthrough checks facts for one closed case after import. See [Phase 3.6](../ASSISTANCE_API.md) for model runs on validation data. Browser emulation leaves physical devices and manual screen reader review open.
