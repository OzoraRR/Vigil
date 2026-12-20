# Technology stack

The workbench uses FastAPI, SQLite, React, TypeScript and Vite. Playwright exercises the built UI. The table also lists candidate tooling. Local model selection and retrieval remain unverified.

| Area | Starting choice | Verification |
| --- | --- | --- |
| Environment | Linux, uv, Python 3.12, Node.js | Resolve dependencies and reproduce from lockfiles in a clean environment |
| Data | Polars, Parquet, NumPy | Measure peak memory on a representative batch |
| Detection | Scikit-learn, Joblib | Reload a trusted bundle and reproduce fixture scores |
| Backend | FastAPI, Pydantic, SQLite | Validate API errors and persistence after restart |
| UI | React, TypeScript, Vite | Verify keyboard navigation, filters and readable tables |
| Local AI | Ollama with a small quantized model | Compare response quality, latency and memory before choosing |
| Retrieval | Curated Markdown, optional BGE-M3 and FAISS | Check retrieval against known questions and unsupported queries |
| Quality | Pytest, Ruff, Vitest, ESLint, GitHub Actions | Run fixture tests without network access or model downloads |

Add ORM migrations, charting libraries or Docker Compose when the corresponding need is demonstrated. Keep local paths configurable across Linux distributions.

## Hardware constraints

The initial CachyOS inspection found a Core Ultra 7 155H, integrated Intel Arc graphics and approximately 16 GB of installed RAM. Kali Linux is a possible future environment. Its packages, drivers and free storage have not been checked.

Run training separately from interactive review. Start with a small batch and one local generation model. Benchmark the same five example alerts, including an ambiguous one, with the dashboard open. Record model tag, quantization, context size, available RAM, swap activity, time to first response, total latency, schema failures and unsupported claims. Choose the smallest model meeting the owner's quality and responsiveness needs. If none qualifies, keep manual triage and label fixture responses as simulated.
