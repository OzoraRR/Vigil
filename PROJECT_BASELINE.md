# Vigil | AI-Assisted SOC Analyst Workbench

Version 1.0 · 16 December 2026 · Planning baseline

Vigil is a local workspace for investigating network flow anomalies. It has two equally important goals. The owner learns to reason through alerts and implement the underlying software. A reviewer can inspect the code, reproduce the results and see how evidence informed an analyst's decision.

## Start here

Read [agent instructions](AGENTS.md) and [current progress](docs/PROGRESS.md) before starting a session. Use the [decision register](docs/DECISIONS.md) to distinguish commitments from proposals. A roadmap entry describes future work. Only verified work belongs in the completed section of the progress log.

## Agreed direction

- Preserve the [locked project flow](docs/ARCHITECTURE.md#locked-detection-design) under D25.

- Build a personal cybersecurity and AI portfolio for AITF Komdigi and other professional reviews. The thesis proposal is background material. Its experiments, quotas and academic schedule are outside this project.
- Follow [D20](docs/DECISIONS.md). Complete implementation and verification first. After the private GitHub upload, review the code with the owner in stages. Use English for code, comments, commit messages, UI and technical documentation. Keep [personal learning notes](docs/LEARNING_LOG.md) in Indonesian.
- Support CICIDS2017 CSV and compatible network flow CSV through explicit mappings. Start with offline files. Live collection and PCAP parsing are outside the initial release.
- Design for an Enterprise SOC workflow. Keep alert context visible while users examine evidence, take notes and record a verdict.
- Target 31 December 2026, Jakarta time. Use resumable milestones with no fixed daily hours.

## First demonstrable investigation

A reviewer imports a small, safe example, checks accepted and rejected rows, opens a flagged flow and compares its values with a normal reference. The reviewer records a provisional verdict, requests optional AI assistance and closes the review with a written rationale. If the AI runtime is unavailable, the evidence and manual investigation remain usable.

The demo should make three things easy to verify.

1. The reviewer can trace the alert to a flow, a model version and a threshold.
2. The owner can explain the scoring rule and demonstrate one incorrect or inconclusive result.
3. The repository includes a reproducible test and a documented limitation for the demonstrated workflow.

## Working principles

An anomaly alone cannot establish malicious intent. Separate observed values, model output, AI hypotheses and analyst judgment. Keep dataset labels out of model inputs and AI prompts. Never present a simulated response as live inference. Publish only examples, screenshots and artifacts cleared for distribution.

## Documentation map

| Question | Authoritative document |
| --- | --- |
| How should an AI mentor work? | [AGENTS.md](AGENTS.md) |
| Where does Claude start? | [CLAUDE.md](CLAUDE.md) |
| How do components exchange data? | [Architecture](docs/ARCHITECTURE.md) |
| Which technologies are candidates? | [Technology stack](docs/TECH_STACK.md) |
| What should be built and tested next? | [Roadmap](docs/ROADMAP.md) |
| Which choices are settled? | [Decisions](docs/DECISIONS.md) |
| What actually works today? | [Progress](docs/PROGRESS.md) |
| What can the owner explain independently? | [Learning log](docs/LEARNING_LOG.md) |
