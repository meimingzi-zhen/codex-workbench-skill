#!/usr/bin/env python3
"""Low-cost functional probe for OpenAI-compatible Responses endpoints.

DEFAULT IS DRY-RUN: prints the prompts and estimated budget without calling
the API. Pass --confirm-charge after telling the user the expected cost.

Reads base_url and experimental_bearer_token from config.toml. Never prints
the token.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

TASKS = [
    {"name": "multiply", "prompt": "Compute 8347 * 6291. Output only the number.",
     "kind": "num", "exp": 8347 * 6291},
    {"name": "reverse", "prompt": "Write the word strawberry backwards. Output only the result.",
     "kind": "text", "exp": "yrrebwarts"},
    {"name": "primes", "prompt": "List all primes from 1 to 30, separated by commas. Numbers only.",
     "kind": "numlist", "exp": [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]},
    {"name": "code", "prompt": "What does this Python print? Output only the result:\nprint([x*x for x in range(5)])",
     "kind": "text", "exp": "[0, 1, 4, 9, 16]"},
    {"name": "decimal", "prompt": "Which is larger: 3.11 or 3.2? Output only the larger number.",
     "kind": "text", "exp": "3.2"},
    {"name": "chickens", "prompt": "10 heads and 28 legs among chickens and rabbits. How many chickens? Output only the number.",
     "kind": "num", "exp": 6},
    {"name": "even_count", "prompt": "How many even digits are in 1234567890? Output only the number.",
     "kind": "num", "exp": 5},
    {"name": "non_prime", "prompt": "Which of 91, 97, 89, 83 is not prime? Output only that number.",
     "kind": "num", "exp": 91},
    {"name": "letter_count", "prompt": "How many letter r characters are in strawberry? Output only the number.",
     "kind": "num", "exp": 3},
    {"name": "alphabet", "prompt": "What is the 7th letter of the English alphabet? Output only that letter.",
     "kind": "text", "exp": "g"},
]


def read_provider(config_path):
    text = Path(config_path).read_text(encoding="utf-8")
    try:
        import tomllib
        cfg = tomllib.loads(text)
    except ImportError:
        cfg = {}
        section = cfg
        for line in text.splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("[") and s.endswith("]"):
                parts = [p.strip().strip('"') for p in s[1:-1].split(".")]
                section = cfg
                for p in parts:
                    section = section.setdefault(p, {})
            elif "=" in s:
                k, v = s.split("=", 1)
                section[k.strip()] = v.strip().strip('"').strip("'")
    provider = cfg.get("model_provider", "custom")
    providers = cfg.get("model_providers") or {}
    p = providers.get(provider, {}) if isinstance(providers, dict) else {}
    return p.get("base_url", ""), p.get("experimental_bearer_token", ""), cfg.get("model", "<model_id>")


def ask(base_url, key, model, prompt, timeout=90):
    body = json.dumps({"model": model, "input": prompt, "max_output_tokens": 64}).encode("utf-8")
    req = urllib.request.Request(
        base_url.rstrip("/") + "/responses", data=body, method="POST",
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return None, {"_http": e.code, "_body": e.read().decode("utf-8", "replace")[:200]}, time.time() - t0
    txt = d.get("output_text")
    if not txt:
        txt = "".join(
            c.get("text", "")
            for it in (d.get("output") or [])
            for c in (it.get("content") or [])
            if c.get("type") in ("output_text", "text")
        )
    return txt, (d.get("usage") or {}), time.time() - t0


def norm(s):
    return re.sub(r"\s+", "", s or "").lower()


def grade(task, raw):
    txt = (raw or "").strip()
    if task["kind"] == "numlist":
        nums = [int(x) for x in re.findall(r"\d+", txt)]
        return nums == task["exp"], ",".join(map(str, nums))
    if task["kind"] == "num":
        nums = re.findall(r"\d+", txt.replace(",", ""))
        return str(task["exp"]) in nums, txt[:40]
    return norm(task["exp"]) in norm(txt), txt[:40]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(Path.home() / ".codex" / "config.toml"))
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--api-key-env", default="CODEX_PROBE_KEY",
                    help="Env var holding the key when not reading config.toml")
    ap.add_argument("--log", default="model_probe_log.jsonl")
    ap.add_argument("--confirm-charge", action="store_true",
                    help="Actually send paid requests")
    ap.add_argument("models", nargs="*", help="Model IDs to probe")
    args = ap.parse_args()

    base, key, default_model = read_provider(args.config)
    base = args.base_url or base
    key = key or os.environ.get(args.api_key_env, "")
    models = args.models or [default_model]
    if not base or not key:
        sys.exit("Missing base_url or key. Check --config or set --base-url / %s." % args.api_key_env)

    if not args.confirm_charge:
        print("DRY RUN — no API calls will be made.")
        print("Endpoint host :", re.sub(r"^https?://([^/]+).*", r"\1", base))
        print("Models        :", ", ".join(models))
        print("Requests      :", len(models) * len(TASKS),
              "(~%d input + ~%d output tokens total, plus any upstream instructions)"
              % (len(models) * len(TASKS) * 30, len(models) * len(TASKS) * 10))
        print("Re-run with --confirm-charge after cost approval.")
        return

    print("LIVE RUN — paid requests enabled.")
    rows = []
    for model in models:
        print("\n=== %s" % model)
        passed = tot_in = tot_out = 0
        for i, t in enumerate(TASKS, 1):
            out, usage, el = ask(base, key, model, t["prompt"])
            if out is None:
                print(" %2d %-10s HTTP %s" % (i, t["name"], usage.get("_http")))
                rows.append({"model": model, "task": t["name"], "ok": False, "error": usage})
                continue
            ok, disp = grade(t, out)
            passed += int(ok)
            u_in = usage.get("input_tokens") or 0
            u_out = usage.get("output_tokens") or 0
            tot_in += u_in
            tot_out += u_out
            print(" %2d %-10s %s  %-20s %4.1fs in=%s out=%s" % (
                i, t["name"], "OK " if ok else "BAD", disp.replace("\n", " ")[:20], el, u_in, u_out))
            rows.append({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "model": model,
                         "task": t["name"], "ok": ok, "answer": disp,
                         "in_tok": u_in, "out_tok": u_out, "sec": round(el, 1)})
        print(" --- %s: %d/%d   in=%d out=%d" % (model, passed, len(TASKS), tot_in, tot_out))
    with open(args.log, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("\nlog ->", args.log)


if __name__ == "__main__":
    main()
