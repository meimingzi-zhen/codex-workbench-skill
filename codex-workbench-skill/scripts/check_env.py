#!/usr/bin/env python3
"""Zero-cost environment check for a Codex + Verre workbench.

Reads local config/processes only. Never sends a request to a paid endpoint.
Optional --probe-app-server performs a local stdio JSON-RPC `initialize`
handshake with `codex app-server` (no model tokens generated).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path


def read_config(path):
    text = Path(path).read_text(encoding="utf-8")
    try:
        import tomllib
        return tomllib.loads(text)
    except ImportError:
        # Minimal nested fallback for older Python
        out = {}
        section = out
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                parts = [p.strip().strip('"') for p in line[1:-1].split(".")]
                section = out
                for p in parts:
                    section = section.setdefault(p, {})
            elif "=" in line:
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                section[k] = v
        return out


def mask(s):
    if not s:
        return "<missing>"
    return "present (%d chars)" % len(s)


def probe_app_server(timeout=10):
    exe = shutil.which("codex")
    if not exe:
        return False, "codex not on PATH"
    try:
        p = subprocess.Popen(
            [exe, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
        )
    except Exception as e:
        return False, "spawn failed: %s" % e
    req = {
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"clientInfo": {"name": "codex-workbench-check", "version": "1.0"},
                   "capabilities": {}},
    }
    try:
        p.stdin.write(json.dumps(req) + "\n")
        p.stdin.flush()
        # Read with a hard deadline (thread-free: poll stdout via select is not
        # portable on Windows, so bound total wait with a short loop).
        deadline = time.time() + timeout
        while time.time() < deadline:
            line = p.stdout.readline()
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            if msg.get("id") == 1:
                ok = "result" in msg
                try:
                    p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "initialized", "params": {}}) + "\n")
                    p.stdin.flush()
                except Exception:
                    pass
                return ok, ("initialize OK" if ok else "initialize error: %s" % msg.get("error"))
        return False, "no initialize response within %ss" % timeout
    except Exception as e:
        return False, "probe failed: %s" % e
    finally:
        try:
            p.terminate()
            p.wait(timeout=3)
        except Exception:
            p.kill()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=None, help="Path to config.toml")
    ap.add_argument("--probe-app-server", action="store_true",
                    help="Also run a local initialize handshake (no paid calls)")
    args = ap.parse_args()

    cfg_path = args.config or str(Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "config.toml")
    print("config path :", cfg_path)
    if not Path(cfg_path).is_file():
        print("config file : MISSING")
        return 1
    cfg = read_config(cfg_path)
    provider = cfg.get("model_provider", "<default>")
    section = (cfg.get("model_providers") or {}).get(provider, {}) if isinstance(cfg.get("model_providers"), dict) else cfg.get("model_providers.custom", {})
    print("provider    :", provider)
    print("model       :", cfg.get("model", "<default>"))
    base = section.get("base_url", "<default>")
    # Print only scheme + host: URLs sometimes embed tokens or private paths.
    m = re.match(r"(https?://[^/]+)", base) if isinstance(base, str) else None
    print("base_url    :", (m.group(1) if m else base))
    print("wire_api    :", section.get("wire_api", "<default>"))
    print("token       :", mask(section.get("experimental_bearer_token")))
    print("codex on PATH:", shutil.which("codex") or "NO")
    print("CODEX_HOME  :", os.environ.get("CODEX_HOME", "<default ~/.codex>"))
    print("VERRE_HOME  :", os.environ.get("VERRE_HOME", "<default ~/.verre>"))
    ok = True
    if args.probe_app_server:
        good, detail = probe_app_server()
        print("app-server  :", detail)
        ok = ok and good
    print("API calls made: 0")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
