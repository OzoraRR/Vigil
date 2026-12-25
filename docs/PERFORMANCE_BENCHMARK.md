# ML 1.0.0 · Local CPU benchmark

Linux, 425,311 validation records reconstructed in locked order from the original ZIP with only 36 unlabeled fields. [Measurements](benchmark.json). After imports, loading took 58 ms, parsing 302 ms, features 1,518 ms and inference 2,973 ms. Total 4.850 s, about 87,690 flows/s. CPU time divided by elapsed time averaged 1.66 cores. Linux process VmHWM reached 1,009 MiB through the cold run. Archive extraction, reference comparison, server, database and UI are excluded. An earlier process measurement inherited the exporter's high water mark. The final measurement uses /proc/self/status after exec.

Separate instrumented pass with 32,768 rows per slice, milliseconds inside each component excluding caller-side feature extraction and assembly: binary 1,304, family 512, anomaly 505 and fusion 53. Same decisions as 65,536 rows per slice.

Warm measurements use prefixes of the engineered validation matrix. Ten runs through 10,000 rows and three larger runs. Tail percentiles are descriptive only. Clock conditions, parallelism and the proportion routed to family affect results. Full-file feature preparation still uses memory proportional to rows.

| Rows | p50 ms | p95 ms | p99 ms |
|---:|---:|---:|---:|
| 1 | 5.14 | 8.67 | 9.55 |
| 100 | 5.19 | 7.65 | 8.66 |
| 1000 | 40.73 | 43.18 | 43.23 |
| 10000 | 102.27 | 105.91 | 106.11 |
| 100000 | 712.75 | 723.32 | 724.26 |
| 425311 | 3048.79 | 3058.76 | 3059.65 |
