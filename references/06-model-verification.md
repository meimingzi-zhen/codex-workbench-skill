# 06 · Model identity verification

A custom gateway may route `<model_id>` to a different model, change upstream pools by time of day, or inject extra system instructions. This module covers how to tell **"is this endpoint healthy"** apart from **"is `<model_id>` really the advertised model"**.

> **Cost warning:** every check below is a real, paid API call. Announce the number of calls and approximate token budget, and get explicit approval before running.

## Layer 1 — Self-reported identity: useless

Asking "which model are you?" proves nothing:

- Codex's system prompt contains the configured model codename; the model copies it.
- Changing `<model_id>` changes the answer even when the upstream is unchanged.
- Calling the raw endpoint without the Codex system prompt yields "cannot see the model version".
- Repeating the question ten times does not add evidence.

Use this only to demonstrate *why* self-report is not a verification method.

## Layer 2 — Low-token functional probe: health only

`scripts/model_probe.py` asks ten short questions (arithmetic, string reversal, prime list, small code output, etc.) requiring only a few output tokens per question. Two models cost roughly 500 input + 500 output tokens total.

This answers **"does the endpoint respond sensibly?"** It cannot distinguish model generations — a weak model and a strong model both pass most items. Always include the token counts from `usage` in the log.

## Layer 3 — Qualitative tasks: weak evidence unless sampled properly

Classic prompts such as "draw a cyclist in SVG" show capability differences, but:

- Output quality varies randomly between runs.
- Small samples (1–3 drawings) frequently produce misleading conclusions.
- A single model ID can show two distinct quality tiers at different times of day.

If you use a qualitative test, run at least 5–10 samples per candidate, shuffle them anonymously before judging, record timestamps, and compare against a control model. Treat it as a signal to investigate, not a verdict.

## Layer 4 — Open-source fingerprinting: the actual version check

Fingerprint detectors send a fixed set of tiny deterministic prompts and rank the response signature against a library of known model behaviours.

| Project | License | Approach |
|---|---|---|
| `Ikaleio/dubias` (`lmfpd` Python SDK) | MIT | 300-integer fingerprint; supports SSE and tokenizer probes; CLI + SDK |
| `Woshichinese114514/model-fp` | GPL-3.0 | ~34 tiny requests / ~840 tokens / ~30 s; emits fingerprint JSON |
| `DengHaitao-2022/lm-detector` | — | Dubias-derived detector |

Run at least 3 independent samples per model ID, plus a control ID. Read `decision`, confidence, top-5 candidate ranking, and the score gap between #1 and #2. A confident #1 hit with a clear margin supports the claim; a `partial` result or low rank means routing is inconsistent at that moment.

## Interpreting conflicting evidence

- **"Fake model" vs "unstable routing":** if the same ID scores high at noon and low in the morning, with qualitative output quality shifting in the same window, the likely cause is time-dependent routing or gateway grouping — not a permanently fake model.
- **Instruction token anomaly:** check `usage.input_tokens`. A sudden jump of several thousand `instructions` tokens between calls with identical code indicates upstream prompt injection or a different route.
- **Write down the evidence chain:** timestamps, model ID, detector version, sample count, confidence, and token usage. Avoid absolute claims from a single run.

## Practical recipe

1. Get approval for the estimated spend.
2. Run `scripts/model_probe.py` for a quick health check.
3. Run a fingerprint detector (3 samples + 1 control) if version identity matters.
4. If results conflict across time, repeat at another time of day before concluding.
5. Record everything; do not send real prompts for casual curiosity.
