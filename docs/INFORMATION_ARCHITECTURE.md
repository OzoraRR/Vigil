# Phase 2.3 · Proposed information architecture

Draft for owner review. Preserve [D25, D37 and D38](DECISIONS.md), the [inference contract](INFERENCE.md) and the [review safeguards](UI_UX_AUDIT.md).

| Destination | Scope | Primary task |
|---|---|---|
| Overview | One completed import | Inspect counts and resume open work |
| Investigations | Same import, queue and status | Inspect evidence, save a draft or close a review |
| Imports | All local imports | Validate a CSV, inspect diagnostics or switch datasets |

Keep the text wordmark, three links and Import CSV shortcut. Default to the last completed import. Show a first-run import and synthetic sample when empty. Preserve the active import across destinations. Keep separate filters, sorting and scroll position for each import and queue. A flow key combines import ID and file-local flow ID. An empty filter clears the active detail. Protect unsaved changes before leaving. Browser Back restores the list on small screens.

## Overview

Show file, capture range where available, analyzed flows, attack alerts, anomaly reviews, unflagged count and open work. Three disjoint detection counts sum to analyzed flows. Show open versus closed separately. Link queue counts to all statuses and open-work actions to Open. Use one timeline when timestamps are reliable and a ranked list of predicted families for attack alerts only. No ground truth, inferred severity or live accuracy.

## Investigations

Attack alerts, Anomaly review and All Flows are tabs under D39. All Flows includes unflagged records and does not create additional alerts. Unreviewed unflagged flows carry no investigation status. Open, Closed and All are independent filters. Search by flow ID. Show time and protocol when available. Show predicted family for attacks and PCA score against cutoff for anomaly-only rows. On narrow layouts prioritize flow ID and reason. Preserve selection only within visible results.

Detail order is identity and network context, decision and reason, score comparison, expandable model evidence, notes and verdict. Keep optional AI and annotations locked until verdict in independent mode. Save draft keeps the case open. Confirm permanent closure with the import, flow and verdict. Closed cases are read-only. No family for PCA-only cases. Unflagged rows are counted outside the investigation queues.

## Imports

Display filename, import time, processing state, row count and open action. The shortcut opens the same upload, compatibility check, preflight summary and execution flow. Show required fields, units, missing or ambiguous headers, invalid-row examples, profile and review mode. Keep the last successful import active on failure. Never silently skip invalid core records. Separate file diagnostics from model alerts.

## Integration boundary

The [integrated UI](LIVE.md) now uses ML 1.0.0. The frozen ML output provides scores, flags, model version and reasons. Time, protocol and endpoints require input context. D40 settles manual local retention. Define API fields before integration. Keep identifiers out of URLs except opaque IDs. The legacy limit is 10,000 rows. The ML workbench accepts up to 500,000 rows and 128 MiB. Large queues, draft persistence and responsive navigation require implementation and testing.

## All Flows sizing study · proposed storage only

Run `POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run --locked python -m scripts.flow_capacity` on Linux with the private bundle, archive and validation split. Temporary local Parquet, 16,384-row groups. On 425,311 validation rows, endpoint context plus predictions occupied 6,599,607 bytes. Including 98 features instead produced 38,172,108 bytes. The standalone unflagged subset was 5,502,429 bytes. These are alternatives, not additive costs. Two trials with fresh query processes and warm filesystem cache read 100 rows in 7–9 ms at 127 MiB peak RSS. Unflagged filter and time-string sort took 15–17 ms at 150–153 MiB. Each page serialized to about 16 KB. Excludes browser, API, concurrent queries, SQLite and import costs. Normalize timestamps before production chronological sorting. D40 approves option B with manual deletion. Keep metadata, predictions and all 98 features locally without a retained CSV copy. Phase 2.6 implements local Parquet and SQLite retention.
