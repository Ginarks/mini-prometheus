# Mini Prometheus

Lightweight CLI agent for Termux on Android. Talks to a desktop's ollama over LAN.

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
export OLLAMA_URL=http://<pc-ip>:11434   # your desktop's ollama
python3 mini.py
```

## Config (env vars)
| Var | Default | What |
|-----|---------|------|
| `OLLAMA_URL` | `http://10.0.1.5:11434` | desktop ollama endpoint |
| `MODEL` | `qwen3:8b` | model to use |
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