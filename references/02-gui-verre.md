# 02 · GUI: Verre

## 1. Why Verre

Verre is a lightweight native Rust UI (~14 MB) that launches each agent's official CLI directly (`codex app-server`, `claude -p`, ACP binaries). Prompts go through untouched — no injected system instructions, wrappers, or hidden MCP servers. It reads existing sessions, groups them by project (`cwd`), shows raw wire logs, and ships built-in remote access.

Compared with a hand-rolled local Web UI wrapping `codex exec`, this gives lower idle memory, native window behaviour, and clean session/approval handling.

## 2. Install and isolate data

Install the desktop build from the project's releases. Keep all of its state in one overridable folder:

```bat
@echo off
set "VERRE_HOME=D:\path\to\verre-home"
set "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--no-sandbox"
start "" "D:\path\to\verre\verre-desktop.exe"
```

- `VERRE_HOME` overrides `~/.verre`. Set it **before** launching; changing the variable does not migrate existing state automatically.
- Everything lives under that directory: `config.json`, `state.json`, `index.db`, `logs/core.log`, and `webview/EBWebView`.
- Keep launcher `.cmd` files pure ASCII.

## 3. "It won't open" — three distinct causes

| Symptom | Diagnosis | Fix |
|---|---|---|
| Process running, only a small tray window visible | Main window is hidden by default | Restore from tray; check `state.json` → `window` and prefs |
| Window shows blank white, no `EBWebView` renderer child process | Chromium sandbox blocks WebView2 renderer | Set `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--no-sandbox` |
| Red "failed to read options · retry" inside the new-chat box, log says `JSON-RPC peer closed (exit code: 5)` | `codex app-server` exited during startup and the GUI **cached** the error; `agents.refresh` does not clear it | Restart the GUI; see below |

### About `--no-sandbox`

Setting `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS` at the **user environment level** affects every WebView2 host on the account and weakens renderer isolation globally. Prefer setting it only inside the Verre launcher so other apps keep their sandbox. If a host does not need it, remove it.

### One-click restart template

```bat
@echo off
taskkill /IM verre-desktop.exe /F >nul 2>&1
timeout /t 2 /nobreak >nul
set "VERRE_HOME=D:\path\to\verre-home"
set "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--no-sandbox"
start "" "D:\path\to\verre\verre-desktop.exe"
```

## 4. Windows Codex sandbox

Check the Codex sandbox log for the selected mode. If `elevated` correlates with intermittent `exit code 5`, back up `config.toml` and switch to `unelevated`:

```toml
[windows]
sandbox = "unelevated"
```

Validate by starting `codex.exe app-server` several times in a row and confirming the log reports `unelevated`. Do not treat one successful start as proof.

Note: an `invalid batch command argument` error on **Claude Code** in the agent list is a Windows `.cmd` spawn issue specific to that agent, unrelated to Codex.

## 5. Working with one UI at a time

Opening the same Codex session in two clients does **not** duplicate the session file, but both clients spawn agent processes and hold indexes, so runtime memory adds up. Worse, if both send a message to the same thread, **the API is billed twice**. Pick one UI and stop the other's background service.

## 6. Project grouping

The sidebar groups threads by `cwd`, not by custom tags. To create clean groups, give each group its own directory and set the imported/conversation `cwd` to that directory, then mark the directory as added and hide the originals. Group assignments stored in `cwd` and the project `hidden` flag survive reindexing; `archived` flags may be reset by a reindex.
