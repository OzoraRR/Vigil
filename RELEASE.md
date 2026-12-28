# Vigil 1.0.1

Security and CI maintenance for the private local workbench. The detection pipeline, ML 1.0.0 bundle, thresholds and evaluation split are unchanged.

- Node 24 actions, pinned downloads, weekly dependency and secret scans, and separate read-only checks before release publication.
- The aggregate notebook uses 13 static SVG charts and no longer requires Pillow. Run `uv sync --locked --group notebook` to refresh a dedicated notebook environment, then restart its kernel.
- Tightened request limits, cross-site restrictions and owner-only permissions for local flow files on POSIX systems.
- Follow README.md and SECURITY.md before starting. Keep Vigil on loopback for a single trusted user. No private model, flow archive, reviews or local AI runtime is distributed. Use the synthetic demo in a clean checkout.

This patch does not establish cross-network performance or independent analyst acceptance.
