# Local security boundary

Run Vigil on 127.0.0.1 under a trusted single-user account. Do not publish the port or proxy it onto a network. There is no login, tenant isolation or application-level storage encryption. Protect the working directory and backups with OS permissions and disk encryption. Use synthetic examples for recordings and issues.

## Handling evidence

- Treat flow fields and model text as untrusted. A verdict is permanent. Optional ML assistance runs on request after closure and cannot edit the detection or verdict. See [AI security tests](docs/AI_SECURITY.md).
- CSV uploads go to the local process. The ML workspace persists derived rows, including addresses, in Parquet and review information in SQLite. Delete imports manually when no longer needed. Deletion does not erase backups or the original CSV.
- Use only local models from a trusted build. Loading a malicious serialized Python object can execute code. Verify the checkout and its evaluation lock independently. A digest check cannot protect a compromised checkout.
- Keep archives, runtime binaries, databases, model packages, logs and credentials outside version control. Review the staged diff, media and notebook before upload. Run `uv run --locked python -m scripts.release_check` to check indexed paths and notebook outputs. This check cannot recognize sensitive text in arbitrary files.

## Maintenance

Review [dependency findings](docs/RELEASE_CHECKS.md) before enabling optional notebook tooling. Use a separate checkout for research. Never open unknown notebooks or images in that environment. Report a suspected exposure privately to the repository owner with redacted reproduction steps. Revoke any exposed credential immediately. Avoid posting evidence or secrets in issues or CI logs.
