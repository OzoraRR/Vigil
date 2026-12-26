# Phase 2.12 · Responsive design and accessibility

[Phone overview](responsive-overview.png) · [Tablet queue](responsive-queue.png) · [Family metrics at 150% text](responsive-families.png)

The workbench keeps the three existing destinations, square controls, thin rules and mint focus indicators. Forced colors respect the operating system palette. The text and numeric columns carry the same information as the decorative bars. At narrow text widths, the dashboard, import rows and comparison tables reflow into labeled groups. At viewport widths up to 68 rem, opening a flow switches the workspace to its detail pane.

## Keyboard walkthrough

1. Tab to Skip to content, then press Enter. Changing destinations updates the document title and focuses the main heading.
2. In the investigation list, use / outside editable controls to focus search. With a flow button focused, use J/K or Down/Up to move on the current page. On narrow screens press Enter to inspect the selection. Back to flows and browser Back return focus to the selected row.
3. On desktop use Skip to investigation before the queue to reach the review without tabbing through all rows. In Feature evidence, tab to the values and use scrolling keys. These keys leave the selected flow unchanged.
4. Escape dismisses Model intelligence and the closure confirmation. Focus returns to the opener. Closing a review still requires a separate explicit confirmation.

## Reproduce

Run from the project root with the provisioned local ML bundle and Chromium. The harness starts a disposable loopback server and generates synthetic flows. For the optional rules scan, set VIGIL_AXE to a trusted local axe-core 4.10.3 axe.min.js file. No scanner is loaded into the product.

```sh
pnpm --dir web build
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --offline --locked python -m scripts.accessibility
```

The test reports whether axe-core ran. Layout checks exercise widths of 320, 390, 768, 844, 1088, 1090, 1440 and 1920 CSS pixels, including landscape and both sides of the pane breakpoint. Each uses 100%, 150% and 200% root font sizes. Seventeen states use all eight sizes, and mobile detail uses five. This yields 423 checks of document and selected container widths. The optional scan runs once in each of the 18 states with WCAG A/AA rule tags through 2.2. The archived import and review screens are included.

These checks cover Chromium emulation, automated rules and specific keyboard paths. They cannot establish full WCAG conformance, native browser zoom behavior, screen reader usability or physical touch comfort. Include those in usability testing. See the [live workbench guide](../LIVE.md) for the separate private validation walkthrough.
