# 01 · CLI and custom provider

## 1. Install and expose the CLI

Install `@openai/codex` wherever you want (a separate drive is fine), then put a small launcher on `PATH`:

```bat
@echo off
call "C:\path\to\codex\node_modules\.bin\codex.cmd" %*
```

Windows `.bat`/`.cmd` files must be **pure ASCII** — cmd.exe parses them as GBK by default, so UTF-8 Chinese comments corrupt the script and it exits instantly. Put explanations in a separate `.md` file.

Verify with `codex --version` and `codex app-server --help`. Both should work before touching any GUI.

## 2. Config layout

Codex reads `$CODEX_HOME/config.toml` (`~/.codex/config.toml` by default). Put credentials and provider selection in this file, not in ephemeral environment variables — long-lived shells often do not inherit newly set user env vars, producing errors like `Missing environment variable: '<NAME>'`.

```toml
model_provider = "custom"
model = "<model_id>"
model_reasoning_effort = "high"
model_catalog_json = "/path/to/model-catalog.json"

[model_providers.custom]
name = "custom"
wire_api = "responses"
requires_openai_auth = false
base_url = "<base_url>"
experimental_bearer_token = "<api_key>"

[windows]
sandbox = "unelevated"
```

- `wire_api = "responses"` matches OpenAI-compatible Responses endpoints. Use `"chat"` only if your gateway explicitly requires Chat Completions.
- `requires_openai_auth = false` stops Codex from demanding an official ChatGPT login.
- `model_catalog_json` is useful when a GUI enumerates models; without it, the GUI may only show one model or fail option discovery.
- Keep a timestamped backup (`config.toml.bak-YYYYMMDD`) before every provider change.

## 3. Official sign-in vs custom API

| Concern | Official sign-in | Custom provider |
|---|---|---|
| Where auth lives | ChatGPT / OpenAI OAuth session | `experimental_bearer_token` in `config.toml` |
| When to use | Official models, official plugins | Custom gateway, specific model routing, budget control |
| Failure mode | Region / account restrictions may block `codex login` | Wrong key group, model ID, or `base_url` |

**Do not mix them.** Never paste an official OAuth token into a custom provider, and never let a provider-switching tool overwrite your official login state. If you use a third-party config switcher, check whether it has an option to preserve official auth, and stop it if it repeatedly reverts `config.toml`.

## 4. Zero-cost verification order

Before any paid request, work down this list:

1. Parse `config.toml`; confirm active `model`, `base_url`, and that the token is present (do not print it).
2. Probe read-only health endpoints if the gateway provides one.
3. Query the model list endpoint, if available, to confirm `<model_id>` exists in the current key group.
4. Launch `codex app-server` and complete its `initialize` handshake — this verifies CLI health without generating tokens.
5. **Only with explicit approval**, send one minimal real prompt. Report the expected cost first.

## 5. Error matrix

| Symptom | Likely cause | Fix |
|---|---|---|
| `404 model_not_found` | Model ID not enabled for this key group | Switch group or pick an available ID from the catalog |
| `502` / `403` upstream forbidden | Gateway routing or account tier | Check key group and gateway status |
| `401` | Invalid / expired token | Rotate `<api_key>` |
| `Missing environment variable` | Launcher injects a var that the app does not read | Put credentials in `config.toml`, or fix the launcher |
| `Exit code 5` on `codex app-server` | Transient startup failure (often Windows sandbox) | Retry; see [02-gui-verre.md](02-gui-verre.md) |

## 6. Cost discipline

- Never run benchmark prompts, "who are you" probes, or SVG drawing tests against a paid endpoint without telling the user it costs money.
- Log token usage for any test you do run; keep prompts short and `max_output_tokens` small.
- Remember that GUI features such as automatic thread titles may also consume the provider's quota — disable them if you want strict control.
