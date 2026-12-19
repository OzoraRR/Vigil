# Development roadmap

17–31 December 2026 · Asia/Jakarta · Proposed targets, subject to daily review

Fifteen days at 6–8 hours provide 90–120 hours. Plan around 90 hours. Use the remaining capacity for debugging, rest or optional work. A typical six-hour day includes one hour of concepts, three hours of guided implementation, one hour of tests and one hour of review and notes.

## Working demo by 25 December

| Date | Owner exercise | Evidence of completion |
| --- | --- | --- |
| 17 Dec | Set up the repository and inspect a small CSV | A clean setup runs one fixture test. Explain how the environment is isolated. |
| 18 Dec | Define the first feature contract and write a CICIDS2017 adapter | Valid rows pass. Missing fields and invalid values produce clear errors. |
| 19 Dec | Build explicit generic CSV mapping | Equivalent values in different units normalize identically. Unknown units fail. |
| 20 Dec | Split data and implement preprocessing | Tests prove split disjointness and training-only imputation. |
| 21 Dec | Train and calibrate a baseline model | Reloaded scores match. Test equality at the threshold and calculate one metric manually. |
| 22 Dec | Create alerts and add reference percentiles | Trace one alert to the source row. Explain why unusual values alone cannot confirm an attack. |
| 23 Dec | Expose alert list and detail through the API | A fixture test reads an alert, saves a note and retrieves it after a restart. |
| 24 Dec | Build the alert queue and investigation panel | Open an alert, inspect evidence and return without losing filters. |
| 25 Dec | Run a complete manual review and fix integration issues | Import a sample, inspect one alert and save a verdict. Repeat with AI unavailable. |

## Portfolio release candidate by 31 December

| Date | Owner exercise | Evidence of completion |
| --- | --- | --- |
| 26 Dec | Benchmark local inference | Record resource use and quality. Decide whether live AI fits the device. |
| 27 Dec | Add optional structured triage | Demonstrate valid output, malformed output and offline fallback. Clearly label simulation. |
| 28 Dec | Practice independent review | Hide labels and assistance until a verdict is saved. Test for label leakage. |
| 29 Dec | Package a safe demo and automated checks | Run fixture tests in CI without private data. Review staged files for sensitive content. |
| 30 Dec | Write the English README and document results | Include a screenshot, architecture, setup, sample review, measured results and limitations. |
| 31 Dec | Rehearse from a clean checkout | Record a short demo and list remaining gaps before choosing a release label. |

## Scope control

If a day slips, preserve the full import-to-verdict path and the owner's learning time. Defer retrieval, case grouping, dashboard extras and model comparisons first. If data or training is blocked, continue UI work with a clearly labeled synthetic fixture. Never report fixture results as model performance.

A portfolio release needs a repeatable demo, tested data handling, honest evaluation, readable documentation and an owner walkthrough. Describe live AI, generic imports and learning mode as available only when demonstrated. Track skipped features in [progress](PROGRESS.md). Keep the release labeled as a prototype when core evidence is missing.
