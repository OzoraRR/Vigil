# Phase 3.3 · Local runtime benchmark

[Scope D43–D44](DECISIONS.md) · [Benchmark code](../scripts/local_llm.py)

Compare the same [Qwen2.5 1.5B Instruct Q4_K_M GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) with llama.cpp server b9660 (7dad2f1a1) and Ollama 0.40.24 on an Intel Core Ultra 7 155H with 15 GiB RAM. CPU only, four and eight threads. No production API changes, package installation, training or dataset input. Each runtime gets a separate process on an ephemeral loopback port. Ollama uses an isolated temporary model store with cloud disabled.

## Reproduction

Set VIGIL_LLAMA to a trusted llama-server executable and VIGIL_OLLAMA_BIN to the Ollama executable with its runtime libraries. Set VIGIL_MODELS to the directory holding the pinned GGUF. The script verifies SHA-256 before loading. Local logs and synthetic generations stay under ignored data/. Run from the repository root on Linux.

```sh
uv run --offline --locked python -m scripts.local_llm \
  "$VIGIL_MODELS/qwen2.5-1.5b-instruct-q4_k_m.gguf" data/llm/qwen15.json
uv run --offline --locked pytest -q tests/test_local_llm.py
```

The optional --smoke mode requires the pinned stories260K fixture instead. It checks process startup, local HTTP generation and teardown only. Its unstructured text has no quality score.

## Protocol

One first request followed by two passes through three synthetic cases covering a burst, sustained activity and partial history. Each uses the same raw template across runtimes, a changing exercise number, schema-constrained decoding, temperature zero, seed 42, 2048 context and a 224-token generation limit. No prompt contains a dataset label, real address, file, user note or verdict. The 60-minute comparison is deferred.

Compare server readiness plus first response because Ollama loads on demand. Exclude model registration and downloads. Filesystem caches remain warm. Warm latency measures complete HTTP responses. CPU time sums Linux process-group ticks including model workers. RSS is the largest post-response sample across warm requests, with shared pages potentially double counted. Tokens per second use runtime-reported decode times. Defaults such as caching and tokenization can differ. Six warm responses are exploratory, insufficient for tail latency or broad accuracy claims.

Automatic checks require Advice schema compliance, allowed source IDs, the exact 60-second count in the requested format with its source, and a partial-history keyword for incomplete cases. These narrow checks can reject correct paraphrases or accept unsupported claims. Read the generated text before selecting a runtime.

## Interpreting the results

The tiny fixture exercised both HTTP endpoints at both thread settings before the candidate run. It is excluded from the table. The Qwen artifact passed the pinned hash check. No larger models were downloaded. Server logs confirmed the configured thread counts and Ollama cloud disablement. A previous interrupted download resumed before verification.

The synthetic burst has 72 matching **flows** in 60 seconds, 95 distinct related flows and 420 packets in the selected flow. The sustained case has one exact match in 60 seconds and 26 packets. The partial case has a complete 60-second window but incomplete 300- and 900-second histories. These distinctions matter when evaluating text. The baseline prompt leaves the unit implicit for some fields, so errors apply to this prompt and model combination.

## Measured results · 27 December 2026

[Per-request metrics](local_llm_results.json) exclude text. The unique_packet_phrase flag records a post-run case-insensitive search for “1 unique packet” or “72 unique packets” in the observation, including singular and plural variants. It detects a concrete unit error on these cases only.

| Runtime | Threads | Ready + first (s) | Warm median (s) | Median CPU (s) | Decode tokens/s | Sampled RSS (MiB) | Valid source IDs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| llama.cpp | 4 | 7.01 | 6.905 | 25.140 | 30.03 | 1860.2 | 5/6 |
| llama.cpp | 8 | 8.45 | 6.074 | 38.805 | 31.75 | 1859.9 | 6/6 |
| Ollama | 4 | 8.50 | 6.119 | 24.525 | 30.78 | 1390.6 | 6/6 |
| Ollama | 8 | 6.79 | 5.062 | 40.635 | 35.75 | 1372.2 | 6/6 |

For further prompt experiments prefer Ollama with four threads on this laptop. It used 39.6% less median CPU time than eight threads at the cost of 1.057 s additional median latency. Eight threads had the fastest measured responses. CPU time is cumulative across cores. It is not a battery consumption measurement. The overall systemd job peaked at 3 GiB including staging, model import and benchmark driver. No runtime was installed as a persistent service.

All 24 warm responses parsed against Advice. 23 used only recognized keys, which does not guarantee that a cited key supports the claim. Seven of eight partial cases mentioned partial or incomplete history in the missing field. None met the strict count format plus citation check. For example, a colon in place of an equals sign failed the format even with the correct number. More seriously, 14 of 16 burst and sustained observations used a flow count as a packet count. Keep advice disabled in the live workspace. Next test explicit units, backend-rendered numeric observations and validated source references on held-out synthetic variants before considering deployment.
