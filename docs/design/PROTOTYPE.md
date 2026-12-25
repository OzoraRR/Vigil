# Phase 2.5 · Connected synthetic prototype

[Overview preview](overview.png) · [Information architecture](../INFORMATION_ARCHITECTURE.md) · [Components](SYSTEM.md)

Build and verify a self-contained local copy from the project root after installing the locked web dependencies.

```sh
node web/export-prototype.mjs
VIGIL_STANDALONE=1 uv run --locked python -m scripts.prototype
```

Open artifacts/Vigil-Prototype.html in Chromium. For development run `pnpm --dir web exec vite --host 127.0.0.1 --port 5193 --strictPort` and visit /prototype.html. Run the same script without VIGIL_STANDALONE to exercise that page.

## Wireframes and walkthrough

- Overview → active dataset → four linked totals → hourly activity → ranked family and review progress. Choose an hour or a family to filter Investigations.
- Investigations → queue and status → search and sort → paginated list → context and evidence → notes → verdict confirmation. On small screens select a row to navigate to detail. Use Back to restore the list. Desktop uses two panes. A draft follows its import and flow across filters and refreshes in this tab. Closing under Open advances to a matching item. View Closed to inspect the decision. Manual review preserves the Unflagged decision.
- Imports → expandable history → open, investigate or remove a demo batch. Removing all samples exposes the empty state. Import CSV → upload → validate → review → simulated analysis. Failed previews leave the active data unchanged.

## Boundaries

Synthetic clock, endpoints, counts, scores, annotations, references and timing. The CSV path checks simple headers and core counts locally, then generates example data based only on record count. Use test files only. No raw CSV is stored. Session storage contains preview metadata including the filename, selections and notes. The preview is isolated from the application, ML models, SQLite, Parquet and AI. D40 persistent retention, production pagination and actual validation belong to integration. The offline AI action demonstrates fallback. No remote assets are needed.
