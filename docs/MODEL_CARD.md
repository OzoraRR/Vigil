# Vigil ML 1.0.0 · Model card

**Intended use** · Local retrospective analysis of prevalidated CICIDS-2017 flow exports by an analyst. This research baseline does not authorize automatic blocking. Live capture, novel attack detection, other exporters and production generalization remain unverified.

**Data** · Eight labeled files, 2,830,581 eligible flows. D26 removes 47 Heartbleed and Infiltration records. See [audit](LABEL_AUDIT.md) and [session protocol](PHASE1_SPLIT.md). Fixed seed 42, 120-second groups, separate training, calibration, validation and test. Prior historical studies inspected some of the same captures.

**Models** · [Binary](BINARY.md) uses 40 predictors with histogram gradient boosting and native probabilities. [Family](FAMILY.md) uses 24 with Extra Trees and sigmoid calibration on attacks. [PCA](ANOMALY.md) uses 60 and 32 components learned exclusively on pure benign sessions. [Fusion](FUSION.md) retains anomaly-only reviews. [Evidence and input contract](INFERENCE.md).

**Held-out grouped test** · 424,709 flows. Attack precision 99.5860%, recall 99.9773%, F1 99.7813%, FPR 0.1021%. Final family macro F1 95.5221%. Including reviews gives 99.9797% recall, 1.8799% FPR and 17 misses. [Confusion matrices and label counts](evaluation_results.json).

**Risks** · Fusion suppressed nine true detections. Botnet precision is 62.11% and recall 97.36%. PCA added 6,062 benign reviews to surface two gate misses. Scope indicators are sensitive to topology and same-day campaign overlap may inflate performance. Rare labels have few independent sessions. Probabilities reflect the capture frequencies.

**Maintenance** · Keep the frozen benchmark and thresholds. Review alert volume, per-family recall, drift and analyst workload on independent traffic before any new release. Issue a new version for changed weights, schema, preprocessing or policy. Never reuse the observed test for tuning.
