# Mini Prometheus

A lightweight CLI agent for Termux on Android. Connects to Ollama or llama.cpp for model inference.

## Features
- Core tools: read, write, edit, run, remember, recall
- SQLite-based memory
- Termux-friendly (uses termux-api where available)
- Lightweight — stdlib + requests only

## Setup on Termux
```bash
pkg install python
pip install requests
git clone <repo-url>
cd mini-prometheus
python3 mini.py
```

## Commands
- `/help` — show commands
- `/reset` — clear chat history
- `q` — quit