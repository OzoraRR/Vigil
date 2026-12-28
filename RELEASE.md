# Vigil 1.0.0

Local, single-analyst investigation of offline network flows. The ML workspace separates attack alerts from anomaly reviews, preserves evidence and notes, and offers optional local Qwen assistance after permanent verdicts.

- Start with the README and the synthetic walkthrough in docs/investigation.webm.
- A clean checkout can run the legacy fixture investigation and reproduce aggregate notebook figures. Full inference requires a separately provisioned trusted bundle. Private datasets, weights, local reviews and runtimes are excluded.
- See docs/RELEASE_CHECKS.md for the verification matrix and SECURITY.md for operating limits. Keep the service on loopback. The optional notebook dependency group has an unresolved Pillow advisory at release review.
- Evaluation covers a grouped CICIDS-2017 split. Cross-network performance and independent analyst usefulness remain unverified.

This private source release does not deploy a service or change the frozen ML evaluation.
