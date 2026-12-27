# Phase 2.6 · Local workbench

![Real inference on the synthetic sample](design/live-overview.png)

Use the trusted ML 1.0.0 package, matching locked Python environment and external evaluation lock. See [reproduction](REPRODUCIBILITY.md). For a provisioned checkout run from the root with a single process on loopback.

```sh
pnpm --dir web build
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked uvicorn vigil.workbench:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Open http://127.0.0.1:8000/ and choose Import CSV → Use synthetic sample → Run analysis. This runs all three models with the locked D25 routing. It creates a retained local import. The older profiles and their existing database tables remain at /legacy.html. The separate Phase 2.5 prototype has no API connection.

## Phase 2.7 · Overview

[Mobile view](design/live-overview-mobile.png) · [Desktop view](design/live-overview.png)

The active import sets the scope. Total flows equals attack alerts plus anomaly reviews plus unflagged flows. Select any total to inspect its records across all review statuses. The hourly table shows observed capture hours only. Mint and grey segments represent alerts and anomaly reviews relative to the busiest combined hour. The All flows column also includes unflagged traffic. Choose a nonzero count to open its exact hour and queue. Family counts cover final attack alerts only and link to the corresponding predictions.

Open work equals alerts plus anomaly reviews plus manually started unflagged cases minus closed cases. Closing a case changes review progress while preserving model decisions. On the synthetic sample, selecting 09:00 opens 2 alerts, 43 anomalies or 60 total flows depending on the column.

Run `uv run --locked python -m scripts.live_demo` after the frontend build. This uses temporary storage. The multi-day layout test substitutes an import summary in the browser only.

## Phase 2.8 · Dataset import and management

[Preflight review](design/import-review.png) · [Local catalog](design/import-catalog.png)

1. Select **Import CSV** and choose an extracted CSV or the synthetic sample. Expand Required fields for the exact header names.
2. Validate the file. The service checks the 36 required fields, optional Label uniqueness, CSV record widths and core values under the inference contract. Record numbering starts with the header at 1. A structural error stops parsing. For rejected core values the service reports up to three examples without raw values. Correct the source and select it again. Preview leaves the catalog untouched.
3. Review filename, size, flow count, field count, model and review mode. Back clears the selection. Run analysis rechecks the input and creates a separate import. Navigation does not stop an in-flight analysis. Refresh Imports before retrying after a connection error.
4. Expand an import for storage, saved drafts, closed reviews and navigation. A missing Parquet file makes an import unavailable. Restore the matching file and refresh. Reimporting creates a new ID with separate reviews. Confirm deletion only after checking the ID and review counts. If cleanup fails after the database commit, restore permissions and restart the service to retry removing the staged file.

## Phase 2.9 · Alert queues

[Desktop](design/live-queue.png) · [Mobile](design/live-queue-mobile.png)

Choose Investigations. Tab totals cover the entire active import. The matching count reflects the current query. Attack alerts show the final predicted family. Anomaly review shows PCA reconstruction error and cutoff. All flows includes unflagged records for manual inspection. Each row has a separate review status. Unreviewed applies only to unflagged records without a review.

- Search matches a literal substring across the flow ID and both addresses and ports. Use `#42` for one ID, `ip:192.0.2.1` for an exact address string on either endpoint, or `port:443` for an exact numeric port. Search text goes in the POST body and stays in tab session storage with the view.
- Combine status, decision, reason, family, capture hour and protocol where applicable. Other protocols exclude TCP, UDP and ICMP (1). Family filters only match final attack alerts. A suppressed candidate family never adds an alert. Reset clears the current view. A dashboard link replaces the destination query.
- Newest is the default. Open first places open work ahead of other records, newest first within each group. It assigns no severity. Oldest, descending binary attack probability and descending PCA error support manual ordering. Scores have different meanings and scales. Ties use ascending flow ID. Sorting and filtering precede pagination at 25 rows per page.
- Use / from the investigation list for search. With a flow button focused, use J/K or arrows to move within a page. Press Enter to focus the investigation panel. After Save draft, focus moves to Verdict. See the [keyboard walkthrough](design/ACCESSIBILITY.md). Switching tabs restores each import's filters, page, selection and list position. Closing a case under Open removes it from that result and retains the filters. Closed cases remain available under Closed. No results clears the detail.

## Phase 2.10 · Investigation workspace

[Desktop](design/investigation.png) · [Mobile](design/investigation-mobile.png) · [Confirmation](design/investigation-confirm.png)

1. Open an investigation. Match the import ID, flow ID, CSV record (header counts as record 1), normalized capture time, protocol and endpoints. The workspace uses import IDs to avoid filename hints. Filenames remain visible in Imports and Overview.
2. Read the recorded decision and [reason](INFERENCE.md#results). Binary probability uses an inclusive cutoff. PCA error uses a strict cutoff. Model details shows signed margins before display rounding and the applicable [fusion checks](FUSION.md). A suppressed family is a candidate only. An ungated flow has no family prediction.
3. Feature evidence searches all 98 stored values with units. The five largest PCA contributions describe reconstruction error, not causality. Vigil recomputes 60 terms locally from the stored feature row without rerunning the classifiers. It withholds the breakdown if the package is unavailable, the version differs or the sum disagrees with the saved score (relative tolerance 0.0001, absolute tolerance 0.00000001). The saved decision remains authoritative.
4. Select Start investigation for a previously unreviewed flow. Save draft writes only the notes. Unsaved edits and pending verdicts remain in page memory across flow changes and are lost on reload. If another save changes the revision, compare notes before keeping or discarding your edits. Keeping edits requires another explicit save.
5. Choose Benign, Suspicious or Inconclusive and supply a rationale. Check the import ID, flow ID, note and verdict in the confirmation dialog. Cancel leaves the case editable. Confirm closure permanently locks the review and makes the optional CSV annotation available for that flow. Optional assistance is available through the [closed-case API](ASSISTANCE_API.md). The UI does not invoke it yet. When the flow leaves the current filter, use View flow to inspect it again.

## Phase 2.11 · Model intelligence

[Performance](design/model-performance.png) · [Family metrics on mobile](design/model-families-mobile.png)

Open **Model intelligence** from Overview or from Model details in an investigation. Use Close or Escape to return to the current view. The frontend reads the [frozen aggregate report](evaluation_results.json) at build time. Opening the dialog does not run inference or evaluate the current import. The model card applies to Vigil ML 1.0.0 and warns when the selected import has a different version.

- Performance compares alert-only results with alerts plus anomaly reviews. On the grouped test split, counting reviews reduced missed attacks from 19 to 17 and increased flagged benign flows from 348 to 6,410.
- Families reports end-to-end precision, recall and labeled support across six families. The macro F1 includes errors from routing and fusion. A family's benchmark precision is distinct from the model's confidence for one flow.
- Decision rules explains binary gating, conditional family classification, independent PCA and fusion. Reconstruction error measures deviation. Investigate network context before assigning intent.

Test is the default benchmark. Validation informed selection. Neither split measures performance on a new network. Keep the [evaluation protocol](EVALUATION.md) and [model card](MODEL_CARD.md) together when reviewing limitations.

## Input and storage

Use [validated CICIDS-2017 CSV](INFERENCE.md) only. The new API caps each request at 128 MiB and 500,000 rows. Full-file validation, context and scoring use memory proportional to input. The browser sends the file for preflight and again for execution. No original CSV file is stored. Invalid core rows stop the batch. Correct the source before retrying. Dividing captures changes history. The original archive is not a single compatible upload.

D40 stores the catalog, cached aggregates, revisioned notes and final verdicts in data/vigil.sqlite, plus one local data/vigil-flows/{id}.parquet per successful import. Parquet includes clock and endpoints, 98 predictors, model outputs and optional annotation. Labels never enter model inputs. The API omits annotations until closure. Saved notes persist. Unsaved edits stay in page memory only. Search and filters use tab session storage. Explicit deletion removes the selected ML import and its reviews and file. Protect these unencrypted files locally. Deletion is logical and cannot remove user originals, backups or other browser sessions. No external service is involved. The [assisted launcher](ASSISTANCE_API.md) optionally starts local inference.

## API

All paths below follow /api/ml. POST requires X-Vigil set to local. Use the trusted loopback service only.

| Route | Behavior |
|---|---|
| GET /sample | Generate an unlabeled 150-row test CSV |
| POST /imports?preview=true | Validate bytes and return count without saving |
| POST /imports | Run inference and save the new batch. Optional X-Filename is URL encoded |
| GET /imports | Return import status, model version, storage and summaries |
| GET or POST /{id}/flows | Filter and sort before pagination. POST accepts the search string as JSON. Default 100, maximum 200, UI 25 |
| GET /{id}/flows/{flow} | Read evidence, units, verified PCA contributions when available and review scoped to the import |
| POST /{id}/flows/{flow} | Supply text, revision and optional verdict. Conflicting or closed revisions return 409 |
| POST /{id}/flows/{flow}/advice | [Closed reviews only](ASSISTANCE_API.md). Return a validated selection or backend facts. No persistence |
| POST /{id}/delete | Remove the import and cascade reviews |

The overview groups counts by normalized capture hour. Predicted family distribution counts only final attack alerts. The open workload includes manual cases. Manual review leaves detection unchanged. Full feature evidence shows stored numeric values without fabricated training references.

## Verification

Run the following separately after building. All use disposable storage. The last two checks require the private validation split, source archive and evaluation results. If the ZIP has moved from Downloads, set VIGIL_CSV_ZIP to its absolute path. The validation exporter verifies the source checksum.

```sh
uv run --locked pytest -q
uv run --locked python -m scripts.demo
uv run --locked python -m scripts.live_demo
uv run --locked python -m scripts.verify_live
uv run --locked python -m scripts.live_demo --validation
```

The browser walk checks the real models on synthetic inputs. The validation API check compares aggregate decision counts and later pages against the frozen reference. It does not run test inference. The optional Chromium validation run uploads 425,311 flows, compares Overview with frozen validation counts, exercises Open first, pagination and exact ID lookup, then checks manual deletion against a temporary source. Concurrent users, forced process termination and a full security audit remain outside this check.
