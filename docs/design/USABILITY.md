# Phase 2.13 · Import to verdict

## Scope

Automated task walkthroughs in Chromium against the production build on loopback, with disposable SQLite and Parquet storage. No participant sessions, usability scores or human completion times. The keyboard path uses Tab, Enter and key presses. Playwright supplies the file at the native chooser boundary. The phone path uses touch emulation, with text entry and native selection supplied by Playwright.

## Observations and repairs

| Task | Before | Verified after |
| --- | --- | --- |
| Open the first Anomaly review row at 1280 × 900 with 25 rows per page | Enter left focus on the row. Reaching notes took 28 Tabs. | Enter focuses the investigation panel. Three Tabs reach notes. Pointer selection keeps its existing behavior. |
| Save a draft or confirm closure | Focus returned to the document body during refresh. | Focus returns to Verdict after saving and to the read-only note after closure. Starting manual review focuses notes. Under Open, the completed flow leaves the queue and its View flow action receives focus. |
| Enter spaces and choose a verdict | The status showed unsaved changes and a pending verdict without explaining why closure was unavailable. | Both controls reference the status. It requests notes, disables saving and withholds closure until usable text is present. |

## Task evidence

- Desktop keyboard and 390 × 844 touch emulation each rejected a malformed CSV, accepted a corrected synthetic file, opened an anomaly, saved a draft, cancelled closure and then confirmed Suspicious. Reload retained the same case and locked note. The phone returned to the selected row.
- The live walkthrough covered empty files, ZIP, malformed records, no matches, search, sorting, filters, pagination, evidence, an unsaved note across flow changes, a simulated competing revision, Benign closure, manual review and filtered queue advancement. A fixture annotation remained hidden until confirmation.
- The local CICIDS-2017 validation import matched 425,311 flows across 83,819 alerts, 6,245 anomaly reviews and 335,247 unflagged flows. One anomaly was used for an Inconclusive workflow check. The saved note survived reload, cancellation preserved editing, confirmation locked the review and View closed retrieved it. Overview showed one closure with unchanged detection counts. Deleting the disposable import removed Parquet storage and left the source file intact. This test verdict carries no ground-truth meaning. No test split was scored.

## Reproduce

Use the [provisioned local environment](../LIVE.md) and its thread settings. The last command additionally needs the private dataset configured via VIGIL_CSV_ZIP and the frozen split.

```sh
pnpm --dir web build
uv run --offline --locked python -m scripts.usability
uv run --offline --locked python -m scripts.live_demo --validation
```

## Human follow-up

Use a disposable synthetic import. Ask a first-time reviewer to locate an anomaly, explain one piece of evidence, save a note, cancel a proposed verdict and find the case again after confirming. Observe without prompting. Record where they hesitate, request help or confuse a draft with permanent closure. Repeat on a physical phone. Keep personal data and private flows out of observations.
