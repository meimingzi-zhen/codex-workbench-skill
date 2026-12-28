# Codex Workbench Skill

A practical, privacy-clean playbook for running **Codex CLI** with a native GUI (**Verre**), a custom API provider, controlled costs, migrated history, optional phone remote access, and model identity verification.

Built from real-world troubleshooting on Windows; the concepts apply to macOS and Linux too.

## Highlights

- Official sign-in and custom API credentials stay strictly separate.
- No surprise API charges: read-only checks first, explicit approval before paid calls.
- Fixes for the failures that actually waste hours: WebView2 blank screen, cached `app-server` errors, Windows sandbox mode, firewall blocking remote clients.
- Full spec for importing existing conversations as Codex-native rollout JSONL (with a working generator).
- Three remote-access modes plus a no-admin outbound tunnel fallback.
- Four-layer model identity verification (self-report is useless; open-source fingerprinting works).

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | Entry point, decision tree, hard rules |
| `references/01`–`06` | Detailed playbooks |
| `scripts/check_env.py` | Zero-cost local environment check |
| `scripts/import_sessions.py` | Generic conversation → Codex rollout converter |
| `scripts/model_probe.py` | Dry-run-by-default low-token health probe |
| `templates/` | Placeholder config and ASCII launcher scripts |

## Quick start

```bash
python scripts/check_env.py --probe-app-server
python scripts/import_sessions.py --input sessions.json --out-root "$CODEX_HOME/sessions" --dry-run
python scripts/model_probe.py --confirm-charge <model_id>
```

`model_probe.py` is **dry-run by default**; `--confirm-charge` sends real paid requests.

## Privacy

No real endpoints, keys, model names, local usernames, IP addresses, or project content are included. Templates and scripts use placeholders only. Before publishing your own fork, grep for hostnames, tokens, and absolute paths.

## License

MIT (see `LICENSE`). Change it if needed.
