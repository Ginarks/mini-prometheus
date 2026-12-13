#!/usr/bin/env python3
"""Mini Prometheus — lightweight CLI agent for Termux on Android."""

import json
import os
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

# --- Config ---
HOME = Path(os.environ.get("HOME", "/data/data/com.termux/files/home"))
DATA_DIR = HOME / ".mini-prometheus"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "memory.db"
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://10.0.1.5:11434")
MODEL = os.environ.get("MODEL", "qwen3:8b")
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "2048"))

SYSTEM = """You are mini-prometheus, a lightweight CLI assistant on Termux/Android.
You help with tasks using tools. Emit tool blocks like:
[tool] read <path>
[tool] write <path>
[tool] run <command>
[tool] remember <kind> | <key> | <content>
[tool] recall <terms>
Keep responses concise. Use tools when they help.
"""

# --- Memory ---
def init_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("""CREATE TABLE IF NOT EXISTS memories (
        id INTEGER PRIMARY KEY,
        kind TEXT,
        key TEXT,
        content TEXT,
        updated_at REAL
    )""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_kind ON memories(kind)")
    conn.execute("""CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY,
        role TEXT,
        content TEXT,
        created_at REAL
    )""")
    conn.commit()
    conn.close()

def remember(kind, key, content):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "INSERT OR REPLACE INTO memories (kind, key, content, updated_at) VALUES (?, ?, ?, ?)",
        (kind, key, content, time.time())
    )
    conn.commit()
    conn.close()
    return f"saved: {key}"

def recall(terms):
    conn = sqlite3.connect(str(DB_PATH))
    rows = conn.execute(
        "SELECT kind, key, content FROM memories WHERE key LIKE ? OR content LIKE ? LIMIT 10",
        (f"%{terms}%", f"%{terms}%")
    ).fetchall()
    conn.close()
    if not rows:
        return "no matches"
    return "\n".join(f"[{k}] {key}: {content}" for k, key, content in rows)

def load_history():
    conn = sqlite3.connect(str(DB_PATH))
    rows = conn.execute("SELECT role, content FROM chat_history ORDER BY id").fetchall()
    conn.close()
    return [{"role": r, "content": c} for r, c in rows]

def save_message(role, content):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("INSERT INTO chat_history (role, content, created_at) VALUES (?, ?, ?)",
                 (role, content, time.time()))
    conn.commit()
    conn.close()

def clear_history():
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("DELETE FROM chat_history")
    conn.commit()
    conn.close()

# --- Ollama ---
def ollama_chat(messages, stream=True):
    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "stream": stream,
        "options": {"num_predict": MAX_TOKENS}
    }).encode()
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    if stream:
        full = ""
        with urllib.request.urlopen(req) as resp:
            for line in resp:
                if not line.strip():
                    continue
                chunk = json.loads(line)
                token = chunk.get("message", {}).get("content", "")
                full += token
                sys.stdout.write(token)
                sys.stdout.flush()
                if chunk.get("done"):
                    break
        print()
        return full
    else:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read())
            return data["message"]["content"]

# --- Tools ---
def t_read(path):
    try:
        return Path(path).read_text()
    except Exception as e:
        return f"error: {e}"

def t_write(path, content):
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return f"wrote {path} ({len(content)} chars)"
    except Exception as e:
        return f"error: {e}"

def t_run(cmd):
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        out = (result.stdout + result.stderr).strip()
        return out[:2000] if out else "(no output)"
    except Exception as e:
        return f"error: {e}"

def dispatch(reply):
    results = []
    for line in reply.split("\n"):
        line = line.strip()
        if line.startswith("
[tool] read "):
            results.append(t_read(line[11:].strip()))
        elif line.startswith("
[tool] write "):
            parts = line[11:].strip().split(" ", 1)
            if len(parts) == 2:
                results.append(t_write(parts[0], parts[1]))
            else:
                results.append("error: write needs <path> <content>")
        elif line.startswith("
[tool] run "):
            results.append(t_run(line[11:].strip()))
        elif line.startswith("
[tool] remember "):
            parts =
            parts = line[15:].strip().split("|", 2)
            if len(parts) == 3:
                results.append(remember(parts[0].strip(), parts[1].strip(), parts[2].strip()))
            else:
                results.append("error: remember needs <kind> | <key> | <content>")
        elif line.startswith("
[tool] recall "):
            results.append(recall(line[13:].strip()))
    return "\n---\n".join(results) if results else ""

def main():
    init_db()
    messages = [{"role": "system", "content": SYSTEM}]
    messages.extend(load_history())

    print(f"mini-prometheus | model: {MODEL} | backend: {OLLAMA_URL}")
    print("type 'q' to quit, '/help' for commands\n")

    while True:
        try:
            user_input = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input:
            continue
        low = user_input.lower()

        if low == "q":
            break
        if low in ("/help", "/h"):
            print("""
  === MINI-PROMETHEUS COMMANDS ===
  /help, /h     show this list
  /reset        clear chat history (keeps memory)
  q             quit
  ================================
  Plain messages go to the model.
  Tools: read, write, run, remember, recall
""")
            continue
        if low == "/reset":
            clear_history()
            messages = [{"role": "system", "content": SYSTEM}]
            print("chat cleared")
            continue

        messages.append({"role": "user", "content": user_input})
        save_message("user", user_input)

        try:
            reply = ollama_chat(messages, stream=True)
        except Exception as e:
            print(f"[error] {e}")
            messages.pop()
            continue

        messages.append({"role": "assistant", "content": reply})
        save_message("assistant", reply)

        tool_out = dispatch(reply)
        if tool_out:
            print(f"\n--- tool output ---\n{tool_out}\n")
            messages.append({"role": "user", "content": f"Tool results:\n{tool_out}\nSummarize or continue."})

    print("bye")

if __name__ == "__main__":
    main()