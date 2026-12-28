#!/usr/bin/env python3
"""Convert plain conversation JSON into Codex-native rollout JSONL.

Reads local files only; no API calls. Use this to make existing conversations
visible and continue-able in a Codex-native GUI.

Input JSON format (list of objects):
[
  {
    "id": "source-thread-id",
    "title": "Thread title",
    "cwd": "/absolute/path/for/grouping",
    "updated": 1760000000000,          # optional epoch ms
    "messages": [{"role": "user"|"assistant", "text": "..."}]
  }
]
"""
import argparse
import datetime
import hashlib
import json
import os
import sys
import time
import uuid
from pathlib import Path


def v7(ms):
    a = "%012x" % ms
    b = "7%03x" % (uuid.uuid4().int & 0xfff)
    c = ("8" if uuid.uuid4().int & 1 else "9") + "%03x" % (uuid.uuid4().int & 0xfff)
    d = "%012x" % (uuid.uuid4().int & 0xffffffffffff)
    return "%s-%s-%s-%s" % (a, b, c, d)


def det_uuid(s):
    h = hashlib.sha256(s.encode("utf-8")).hexdigest()
    return "%s-%s-%s-%s-%s" % (h[:8], h[8:12], "4" + h[13:16], "a" + h[17:20], h[20:32])


def iso(ms):
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%S.") + ("%03dZ" % (ms % 1000))


class RolloutWriter:
    def __init__(self, out_root, model="<model_id>", cli_version="0.180.0",
                 provider="custom", salt="v1", effort="medium", originator="verre"):
        self.out_root = Path(out_root)
        self.model = model
        self.cli_version = cli_version
        self.provider = provider
        self.salt = salt
        self.effort = effort
        self.originator = originator
        self.dry_run = False

    def write(self, item):
        src_id = str(item["id"])
        title = item.get("title") or src_id[:80]
        cwd = item["cwd"]
        if not os.path.isabs(cwd) or not os.path.isdir(cwd):
            raise ValueError("cwd must be an existing absolute directory: %r" % cwd)
        base_ms = int(item.get("updated") or (time_ms() - 86400 * 1000))
        sid = det_uuid(src_id + "|" + self.salt)
        ts = iso(base_ms)
        dt = datetime.datetime.fromtimestamp(base_ms / 1000, datetime.timezone.utc)
        outdir = self.out_root / ("%04d" % dt.year) / ("%02d" % dt.month) / dt.strftime("%Y-%m-%d")
        outdir.mkdir(parents=True, exist_ok=True)
        path = outdir / ("rollout-%s-%s.jsonl" % (dt.strftime("%Y-%m-%dT%H-%M-%S"), sid))

        lines = [{
            "timestamp": ts, "ordinal": 0, "type": "session_meta",
            "payload": {
                "account_scoped": True, "id": sid, "session_id": sid, "timestamp": ts,
                "cwd": cwd, "runtime_workspace_roots": [cwd],
                "originator": self.originator, "cli_version": self.cli_version,
                "source": "import", "model_provider": self.provider,
                "history_mode": "paginated", "title": title,
            },
        }]
        ordinal = 1
        started = int(base_ms / 1000)
        msg_ms = (started + 1) * 1000
        turn_id = None
        count = 0
        for m in item.get("messages") or []:
            role = m.get("role")
            text = (m.get("text") or "").strip()
            if role not in ("user", "assistant") or not text:
                continue
            if role == "user":
                turn_id = v7((started + 1) * 1000)
                lines.append({
                    "timestamp": ts, "ordinal": ordinal, "type": "event_msg",
                    "payload": {
                        "type": "task_started",
                        "turn_attribution": {
                            "turn_id": turn_id, "turn_trigger": None, "parent_turn_id": None,
                            "initiating_agent_path": None, "root_turn_id": turn_id,
                        },
                        "turn_id": turn_id, "root_turn_id": turn_id,
                        "trace_id": uuid.uuid4().hex, "started_at": started,
                        "model_context_window": 258400, "collaboration_mode_kind": "default",
                    },
                })
                ordinal += 1
                lines.append({
                    "timestamp": ts, "ordinal": ordinal, "type": "turn_context",
                    "payload": {
                        "turn_id": turn_id, "root_turn_id": turn_id, "disabled_plugin_ids": [],
                        "cwd": cwd, "approval_policy": "on-request", "approvals_reviewer": "user",
                        "permission_profile": {
                            "type": "managed",
                            "file_system": {"type": "restricted", "entries": [
                                {"path": {"type": "special", "value": {"kind": "root"}}, "access": "read"}]},
                            "network": "restricted",
                        },
                        "active_permission_profile": {"id": ":read-only"},
                        "model": self.model, "multi_agent_version": "v2",
                        "realtime_active": False, "effort": self.effort, "summary": "none",
                        "sandbox_policy": {"type": "read-only"},
                    },
                })
                ordinal += 1
                started += 1
            msg_id = "msg_%s" % uuid.uuid4().hex[:20]
            ctype = "input_text" if role == "user" else "output_text"
            lines.append({
                "timestamp": ts, "ordinal": ordinal, "type": "response_item",
                "payload": {
                    "type": "message", "id": msg_id, "role": role,
                    "content": [{"type": ctype, "text": text}],
                },
            })
            ordinal += 1
            if role == "user":
                native = {"type": "UserMessage", "id": msg_id,
                          "content": [{"type": "text", "text": text, "text_elements": []}]}
            else:
                native = {"type": "AgentMessage", "id": msg_id,
                          "content": [{"type": "Text", "text": text}],
                          "phase": "commentary"}
            lines.append({
                "timestamp": ts, "ordinal": ordinal, "type": "event_msg",
                "payload": {
                    "type": "item_completed", "thread_id": sid, "turn_id": turn_id or "",
                    "item": native,
                    "started_at_ms": msg_ms, "completed_at_ms": msg_ms + 1,
                },
            })
            msg_ms += 1000
            ordinal += 1
            count += 1

        if not self.dry_run:
            with open(path, "w", encoding="utf-8") as f:
                for line in lines:
                    f.write(json.dumps(line, ensure_ascii=False) + "\n")
        return {"id": src_id, "codex_id": sid, "path": str(path),
                "title": title, "cwd": cwd, "messages": count,
                "lines": len(lines), "dry_run": self.dry_run}


def time_ms():
    return int(time.time() * 1000)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", required=True, help="Input JSON file (list of conversations)")
    ap.add_argument("--out-root", required=True, help="Codex sessions root directory")
    ap.add_argument("--manifest", default="import-manifest.json")
    ap.add_argument("--model", default="<model_id>")
    ap.add_argument("--provider", default="custom")
    ap.add_argument("--salt", default="v1", help="Change when rollout format changes")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    items = json.loads(Path(args.input).read_text(encoding="utf-8"))
    writer = RolloutWriter(args.out_root, model=args.model, provider=args.provider,
                           salt=args.salt)
    writer.dry_run = args.dry_run
    manifest = {}
    for i, item in enumerate(items, 1):
        try:
            rec = writer.write(item)
        except Exception as e:
            print("SKIP %s: %s" % (item.get("id"), e), file=sys.stderr)
            continue
        manifest[str(rec["id"])] = rec
        print("%d/%d %s -> %s msgs=%d lines=%d%s" % (
            i, len(items), rec["title"][:50], rec["codex_id"][:8],
            rec["messages"], rec["lines"], " (dry-run)" if args.dry_run else ""))
    if not args.dry_run:
        Path(args.manifest).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", len(manifest), "manifest:", args.manifest)


if __name__ == "__main__":
    main()
