# Phase 2.1 · Workbench UX audit

D05 specifies an enterprise SOC interface. No product-specific design source was identified in the reviewed project notes. References below are proposals. D25 and the independent review lock remain fixed. No changes to the application.

## Evidence

Build with `pnpm --dir web build`, then run `uv run --locked python -m scripts.demo`. Chromium, isolated temporary database, synthetic sample. The sample accepted 11 rows, rejected one and queued five alerts. Import, evidence, saved verdict, locked annotation, simulation and reload passed. Retain the desktop queue, evidence and review layout, local mode indicator, observed/median/P95 comparison and explicit assistance lock.

| Priority | Reproduction and impact | Acceptance check |
|---|---|---|
| High | Type a note, choose Suspicious without saving, select another flow and return. Both changes disappear. | Preserve draft per alert or offer save, discard and cancel. Never carry a verdict across flows. |
| High | On a new sample choose Closed. Zero matches but the open flow and review form stay active. | Clear detail and disable review on empty filters. Keep selection in the visible set or clearly pin it outside the list. |
| High | Save review handles both an open note and a permanent verdict. The warning is static. | Distinguish Save draft from Close review and confirm the flow and verdict before closure. |
| High before integration | Workbench shows one anomaly score and status. The ML bundle is offline. A score cannot represent family confidence, binary probability and PCA deviation together. | Show model version, queue type, reason and named scores separately. PCA-only records have no family. Keep annotations and assistance locked until independent verdict. |
| Medium | With the second flow selected, notes start at y=548 at 1280 px wide, 1163 at 1024 and 1507 at 390. No horizontal overflow observed at these widths. | Provide a direct path from evidence to notes and back to the selected alert, preserving filters and scroll position. |
| Medium | Queue shows flow number, status and score. All/Open/Closed cannot narrow by family or reason. | Separate workflow status from detection type, offer search and counts per queue, test long lists with synthetic records. |
| Medium | Import offers technical profiles and a mapping preview. Backend caps interactive batches at 10,000. | Expose required fields, unit, profile limitations and invalid-row guidance before execution. Never imply full validation scale in the UI. |

The frozen test contained 348 benign attack alerts plus 6,062 benign review cases. Counting both queues is essential. This is offline evidence, not a browser load test.

## Proposed design references

- [Elastic Security](https://www.elastic.co/docs/solutions/security/detect-and-alert/manage-detection-alerts) for queue filters and investigation status.
- [Microsoft Defender XDR](https://learn.microsoft.com/en-us/defender-xdr/investigate-incidents) for summary to evidence navigation. Keep the Vigil unit of investigation a flow.
- [IBM Carbon](https://carbondesignsystem.com/components/data-table/usage/) for table toolbar, search, controls and numeric comparison.

No live AI, real user usability study, assistive technology audit, browser load test or production ML integration was performed. Next exercise: sketch the empty state, one attack and one review-only case. Validate draft handling before visual redesign.
