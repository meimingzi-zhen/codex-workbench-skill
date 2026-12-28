# 03 · Skills, plugins, and context cost

## 1. How skills enter the context

Codex discovers skills under `$CODEX_HOME/skills/`. Every enabled skill's instructions and tool schema become part of the model context — which means **they are paid for on every turn**, not once.

Linking an entire skill collection (dozens of skills, hundreds of MB of instructions) into `$CODEX_HOME/skills/` is the fastest way to inflate API spend while getting little practical benefit.

**Rule:** mount only the skills needed for the current workflow. Keep the original skill library elsewhere; mount/unmount as links rather than copying or deleting.

## 2. Windows junction pitfall

A directory junction behaves like a symlink at the filesystem level, but Python's `os.path.islink()` returns `False` for NTFS junctions. Detect them properly before removing:

```python
import os, stat
st = os.lstat(path)
is_reparse = bool(getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
```

Remove a junction with `os.rmdir(path)` (never `shutil.rmtree`, which would follow it into the target). Keep a plain-text backup of the link names before bulk operations.

On Unix, `os.symlink()` / `os.readlink()` / `os.unlink()` work as expected.

## 3. Hidden cost sources

| Source | Why it costs | Control |
|---|---|---|
| Many enabled skills | Skill text repeated in every request | Mount a small subset |
| MCP tool schemas | Tool definitions consume input tokens | Enable only needed servers |
| Automatic thread titles | Extra model call per new thread | Disable in settings |
| Two UIs on one thread | Each client can send to the provider | Keep one active client |
| "Just test it" prompts | Real billed requests, easy to accumulate | Announce cost, get approval, batch checks |

## 4. Cost-safe workflow

1. Read local files, config, process state, and logs first — all free.
2. Use synthetic/local fixtures to verify structure and parsing.
3. When a real call is unavoidable, state the endpoint, number of calls, and approximate token/cost range, then wait for an explicit yes.
4. Log `input_tokens` and `output_tokens` for every diagnostic call so you can see when upstream injection changes.
5. Revoke or stop background clients when finished.

## 5. Plugin availability caveat

Official plugin marketplaces and official sign-in may be restricted in some regions or accounts. Do not promise a plugin will work on every setup. Custom local skills and MCP servers are the portable fallback; document the exact requirements instead of assuming a marketplace login.
