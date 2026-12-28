# ML 1.0.0 · Reproduction and distribution

From the project root with the optional notebook group installed via `uv sync --locked --group notebook`, run the [single notebook](../notebooks/01_data_exploration.ipynb) using Run All to reproduce aggregate figures. The training quantiles and correlations in training_eda.json use eight cleaned training fields, native percentiles and log1p correlation after training median filling. ROC and PR displays sample up to 300 validation curve points. No test inference runs from the notebook.

For the owner's local build, retain the original archive, phase1 split, trained artifacts and docs/evaluation_lock.json. Use VIGIL_CSV_ZIP to override ~/Downloads/GeneratedLabelledFlows.zip. Use the same trusted source checkout and dependency versions as the bundle.

```sh
uv sync --locked
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked python -m vigil.partition
uv run --locked python -m vigil.bundle
uv run --locked python -m vigil.benchmark
uv run --locked pytest -q
```

Packaging verifies existing trained files against the external evaluation lock. The benchmark regenerates the aggregate performance report and a temporary validation-only CSV. It also checks model inputs against the saved feature cache. Timing will vary. In the v1.0.0 clean checkout, 11 integration tests skip without private artifacts. Inspect reasons with `uv run --locked pytest -q -rs`.

To reconstruct a separate research run, use [split](PHASE1_SPLIT.md), [feature selection](FEATURE_SELECTION.md), [binary](BINARY.md), [family](FAMILY.md), [anomaly](ANOMALY.md) and [fusion](FUSION.md) in sequence in an isolated checkout. Do not overwrite the frozen run or tune against the reported test. Retraining can produce different bytes. A new build needs independent verification and versioning.

## Release boundary

Distribute only code, aggregate reports and the output-cleared notebook after review. Private joblib files, validation rows and model package remain local. Never load artifacts from an untrusted origin. Hashes require a trusted external lock and cannot authenticate the checkout itself. Manifest versions apply to the ML bundle independently of the web application. A clean checkout cannot perform inference without provisioned private models.
