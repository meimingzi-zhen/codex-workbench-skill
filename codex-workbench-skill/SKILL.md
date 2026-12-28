---
name: codex-workbench
description: Set up a practical Codex CLI workbench with a native GUI (Verre), a custom API provider, cost-safe skill management, cross-tool session migration, remote access from a phone, and low-cost model identity verification. Use when setting up Codex with a GUI, connecting a custom API gateway, importing existing conversations, enabling remote control, or checking whether a model ID maps to the advertised model.
---

# Codex Workbench

A field-tested playbook for turning the Codex CLI into a daily driver: one GUI, one config, full history, controlled API spend, and optional remote access.

## Three hard rules

1. **Separate official sign-in from custom API credentials.** Never overwrite an official OAuth login with a third-party token, and never paste an official credential into a custom provider. Keep provider switching reversible (backup `config.toml` first).
2. **No surprise API charges.** Any step that sends a real request to a paid endpoint must be announced with an estimated cost and explicitly approved. Prefer read-only checks, synthetic events, and local file scans first.
3. **Remote access is authenticated HTTPS or trusted private networks only.** Never expose the local UI on `0.0.0.0` or a public plain-HTTP port. Use one-time pairing codes, revoke lost devices, and understand the exact permission boundary.

## Decision tree

| Goal | Go to |
|---|---|
| Install Codex CLI, configure `config.toml`, connect a custom provider | [01-cli-and-provider.md](references/01-cli-and-provider.md) |
| Pick a GUI, fix WebView2 / sandbox / startup failures | [02-gui-verre.md](references/02-gui-verre.md) |
| Attach skills without blowing up context cost; run two UIs safely | [03-skills-and-cost.md](references/03-skills-and-cost.md) |
| Bring old chats from other agents into the Codex GUI | [04-session-migration.md](references/04-session-migration.md) |
| Control the host from a phone or another computer | [05-remote-access.md](references/05-remote-access.md) |
| Check whether `<model_id>` really is the advertised model | [06-model-verification.md](references/06-model-verification.md) |

## Recommended order

1. Install CLI and custom provider (01). Run `scripts/check_env.py` — zero API calls.
2. Install Verre, move its data directory if desired, fix WebView2/sandbox (02).
3. Add skills selectively; keep only what the current task needs (03).
4. Import old sessions only if you need continuity (04).
5. Enable remote access only if you actually need it (05).
6. Verify model identity only when provider routing is in doubt (06).

## Platform notes

| Area | Windows | macOS / Linux |
|---|---|---|
| Data-home override | `VERRE_HOME` env var | `VERRE_HOME` env var |
| WebView2 renderer | May need `--no-sandbox` on locked-down hosts | WebKit / WebView differences; no WebView2 flag |
| Codex sandbox | `[windows] sandbox = "unelevated" \| "elevated"` | Native OS sandbox settings |
| Firewall | Private vs Public network profile rules | `ufw` / firewall app, or Tailscale Serve |
| Shell templates | `templates/*.cmd.example` (ASCII only) | Use equivalent shell env vars |

## Conventions in this skill

- `<base_url>` — your provider's OpenAI-compatible HTTPS origin.
- `<api_key>` — bearer token for that provider.
- `<model_id>` — model name advertised by the provider.
- `$CODEX_HOME` — Codex config/session directory (`~/.codex` by default, or wherever `CODEX_HOME` points).
- `$VERRE_HOME` — Verre data directory (`~/.verre` by default, or `VERRE_HOME`).

Templates and scripts contain placeholders only. Never commit real keys or config files.

## License

MIT by default; change `LICENSE` if your project needs another license.
