# Vigil

Local network flow analysis for guided SOC investigations. Sprint 1 covers CSV ingestion only.

## Reproduce the initial audit

Install uv and run from the repository root.

```sh
uv sync --locked
uv run --locked pytest -q
uv run --locked python -m vigil.audit ~/Downloads/GeneratedLabelledFlows.zip
```

The project pins Python 3.12. uv isolates dependencies in .venv. Keep the ZIP outside the repository. Tests use synthetic records only.

The audit assumes the unquoted numeric layout of the supplied export. It checks whether total packets divided by duration in seconds agrees with Flow Packets/s within relative tolerance 1e-6. This is an internal consistency check, not verification of dataset provenance. Zero duration prevents a rate check. No flow identifiers or labels are printed.

See [progress](docs/PROGRESS.md) and [decisions](docs/DECISIONS.md).

## Sprint 1 import verification

```sh
uv run --locked python -m vigil.check_archive ~/Downloads/GeneratedLabelledFlows.zip
```

This command streams all CSV members, checks each rejection report against its counters and prints the path to a local summary. Each run uses a new directory under logs/. The supplied WebAttacks member requires a decoding choice for byte 0x96. This archive check uses Windows-1252 for that member and UTF-8 with optional BOM elsewhere. The encoding choice is specific to this export.

| Source | Canonical field | Rule |
| --- | --- | --- |
| Flow Duration | duration_s | Microseconds converted to finite seconds, zero or greater |
| Total Fwd Packets | fwd_packets | Nonnegative integer |
| Total Backward Packets | bwd_packets | Nonnegative integer |

All three fields are required exactly once after trimming header whitespace. At least one packet is required across both directions. Zero duration is valid, but a rate cannot be derived from it. The importer validates and counts flows without retaining accepted rows. Report record numbers start at 2. Labels and unused fields do not enter validation. The optional Mapping argument to import_csv supports explicit column names and units us or s. Only synthetic data was used for alternate layouts.
