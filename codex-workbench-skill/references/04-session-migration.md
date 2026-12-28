# 04 · Cross-tool session migration

## 1. Why import instead of using ACP

Many agent ACP implementations refuse to expose past messages to other apps (`history-unavailable` by product policy). Opening an old conversation from another tool through ACP then shows nothing, even when the original transcript exists on disk.

Converting the original transcript into a **Codex-native rollout JSONL** solves this: the GUI treats it as a native Codex thread, renders the complete history, and can continue it with Codex/GPT. This is a local file conversion — no API calls, no credentials.

## 2. Minimum complete rollout structure

Each line is one JSON object. A thread that the paginated history reader can actually display needs all of these:

1. `session_meta` (ordinal 0) — with `id`, `session_id`, `timestamp`, `cwd`, `runtime_workspace_roots`, `originator`, `cli_version`, `model_provider`, `history_mode: "paginated"`, and **`title`**.
2. For every user message: `event_msg` with `type: "task_started"` (UUIDv7-style `turn_id`, `turn_attribution`, `root_turn_id`, `trace_id`, `started_at`) followed by `turn_context` (`turn_id`, `cwd`, `model`, `effort`, `approval_policy`, `summary`, `sandbox_policy`).
3. For every message:
   - `response_item` with `type: "message"`, `role: "user" | "assistant"`, `content: [{"type": "input_text" | "output_text", "text": "..."}]`
   - `event_msg` with `type: "item_completed"`, `thread_id`, `turn_id`, `item`, `started_at_ms`, `completed_at_ms`
     - user `item`: `{"type": "UserMessage", "id": ..., "content": [{"type": "text", "text": ..., "text_elements": []}]}`
     - assistant `item`: `{"type": "AgentMessage", "id": ..., "content": [{"type": "Text", "text": ...}], "phase": "commentary"}`

Write to `$CODEX_HOME/sessions/YYYY/MM/DD/rollout-<YYYY-MM-DDTHH-MM-SS>-<uuid>.jsonl`. A UUIDv7-style `turn_id` (timestamp prefix + version nibble) and monotonically increasing `started_at_ms` / `completed_at_ms` matter for ordering.

## 3. Failure modes seen in practice

| Symptom | Root cause | Fix |
|---|---|---|
| Thread opens but history is empty | Only `session_meta` + `response_item.message` written; no `task_started` / `turn_context` / `item_completed` | Emit the full sequence above |
| Only the first user message appears | `started_at_ms` identical for all items | Increment timestamps per message |
| Assistant text missing or misclassified | `item.type` case wrong, or `AgentMessage` lacks `phase: "commentary"` | Match the exact type names and phase |
| Title is a raw system prompt or first long message | Auto-title derives from the first user message | Set `session_meta.payload.title` and sync the GUI index `title`/`preview` |
| Assistant paragraphs from one tool are missing | Source parser only handles `append_message` and ignores loop/content-part text events | Parse all assistant text event types and merge by step |
| Compressed transcripts missed entirely | Source uses zstd/JSONL compression | Decompress and scan raw content before classifying |
| Duplicates after re-import | Old rollouts and old index rows remain | Delete old rollouts, then old GUI/Codex DB rows, then write new ones, then restart the GUI |

## 4. General importing pipeline

1. **Scan** raw source files directly (read-only). Strip system-reminder wrappers, metadata tags, and attachment placeholders; extract the real user query.
2. **Classify** by content keywords into whatever groups you want; keep a manifest mapping `source_id -> {new_thread_id, path, title, group, message_count}`.
3. **Generate** deterministic UUIDs from `sha256(source_id + salt)` so re-imports are reproducible; bump the salt when changing format.
4. **Write** rollouts with the full event sequence.
5. **Clean** previous imports and stale index rows; sync titles.
6. **Verify offline**: check `thread/resume`, `thread/turns/list`, and `thread/items/list` via the local app-server protocol, or inspect the GUI index message count. Never verify with a real paid prompt.

`scripts/import_sessions.py` implements steps 3–6 with a pluggable source adapter interface; supply your own `load_session(source_id) -> {"title": str, "messages": [{"role": ..., "text": ...}]}`.

## 5. Grouping by `cwd`

Set each imported thread's `cwd` to a dedicated directory per group. The GUI sidebar groups by `cwd`, and that assignment survives reindexing. Register each group directory as an added project and hide the originals.
