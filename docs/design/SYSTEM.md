# Vigil · Phase 2.4 component library

[Desktop](components.png) · [Mobile](components-mobile.png) · [React controls](../../web/system.tsx) · [Styles](../../web/system.css)

Run from the project root in separate terminals.

```sh
pnpm --dir web exec vite --host 127.0.0.1 --port 5193 --strictPort
uv run --locked python -m scripts.components
```

Open http://127.0.0.1:5193/components.html. Investigation, Controls and States navigate the library only. The product retains Overview, Investigations and Imports under D39. The example uses synthetic records and browser memory. Reload resets all examples. It does not write to SQLite, retain uploads or call an AI service.

## Foundations

Use the .vigil scope on a standalone surface. Keep legacy global CSS isolated during migration. No downloaded fonts. Use Adwaita Sans or system sans for prose and Adwaita Mono or system monospace for IDs, values and time. Page titles 28, section headings 19, body 16, numeric cells 15 and auxiliary text 14 px at default settings. Spacing scale 4, 8, 16, 24 and 32 px. Keep the 1320 px content cap, square controls and one-pixel rules.

| Role | Value | Use |
|---|---|---|
| Background | #101313 | Canvas |
| Text | #e5e9e7 | Primary content, 15.24:1 on canvas |
| Subtle | #adb6b3 | Secondary text, 9.00:1 |
| Mint | #78debf | Action, selection and keyboard focus, 11.56:1 |
| Rule / control | #343a39 / #737f7c | Separators / control boundaries |
| Selection / hover | #192b26 / #202725 | Supplement marker and underline |

## Behavior

- Button supports primary, secondary, quiet and disabled. Confirm identifies the flow, displays the verdict, supports Escape and requires explicit closure. Keep cancellation first.
- Choices uses pressed buttons with labels. Keep queue type independent of review status. FlowTable uses a focusable ID and visual selection marker. Below 30 rem of panel space rows reflow. At 68 rem viewport width the panels stack. The queue scrolls independently on smaller screens.
- Evidence aligns numbers and keeps precise thresholds in details. Never use color as severity. PCA-only rows have no family. Manual review does not alter the original detection. Clear detail on empty results.
- Preserve draft state per flow within this single synthetic import. In production key by import and flow. The preview clears the status filter on manual start and closure to keep the current flow visible. Revisit pinned detail versus retaining filters in Phase 2.5.
- Notice, native progress, text input and select cover validation, empty, offline and progress examples. Only show measured progress in production. D40 retention copy describes future behavior.

Chromium checks cover selected interactions and layout at 320–1920 px with 100%, 150% and 200% root font sizes. No full accessibility certification, persistence, production navigation, storage or load testing. Next prototype should test actual user transitions and focus restoration.
