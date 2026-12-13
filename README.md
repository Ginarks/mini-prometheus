# Mini Prometheus

Lightweight CLI agent for Termux on Android. Runs fully local — builds llama.cpp on-device and serves a GGUF model from `127.0.0.1:8081` (override with `PORT`).

## What it is
- Single file (`mini.py`), stdlib only — no pip installs needed
- SQLite memory at `~/.mini-prometheus/memory.db`
- Chat history persists across restarts
- 5 tools: `read`, `write`, `run`, `remember`, `recall`
- Streams replies from ollama

## Install on Termux
```bash
bash setup-termux.sh
```

## Run
```bash
cd ~/mini-prometheus
# local-only: llama-server runs on 127.0.0.1:8081 by default (set by setup-termux.sh)
python3 mini.py
```

Re-running setup.sh is the resume mechanism: it skips a complete download and resumes a partial one.

## Config (env vars)
| Var | Default | What |
|-----|---------|------|
| `OLLAMA_URL` | `http://127.0.0.1:8081` | local llama-server (override with `PORT` in setup) |
| `MODEL` | `qwen3-4b-abliterated-q4_km` | model tag (must match what llama-server serves) |
| `MAX_TOKENS` | `2048` | reply length cap |

## Commands
- `/help` or `/h` — command list
- `/reset` — clear chat history (keeps memory)
- `q` — quit

## Tool blocks the agent emits
```
[tool] read <path>
[tool] write <path>
[tool] run <command>
[tool] remember <kind> | <key> | <content>
[tool] recall <terms>
```