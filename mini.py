#!/usr/bin/env python3
import json, os, sqlite3, subprocess, sys, time, urllib.request
from pathlib import Path

_env = Path(__file__).resolve().parent / ".env"
if _env.exists():
    for _line in _env.read_text().splitlines():
        _line = _line.strip()
        if not _line or _line.startswith("#") or "=" not in _line:
            continue
        _k, _v = _line.split("=", 1)
        os.environ.setdefault(_k.strip(), _v.strip())

HOME = Path(os.environ.get("HOME", "/data/data/com.termux/files/home"))
DATA_DIR = HOME / ".mini-prometheus"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "memory.db"
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:8081")  # local llama-server, no remote fallback
MODEL = os.environ.get("MODEL", "qwen3-4b-abliterated-q4_km")
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "2048"))
TB = chr(91)+chr(99)+chr(104)+chr(111)+chr(111)+chr(108)+chr(93)

SYSTEM = (
    "You are mini-prometheus, a lightweight CLI assistant on Termux/Android. "
    + "Use tool blocks: "
    + TB + " read <path>, "
    + TB + " write <path>, "
    + TB + " run <command>, "
    + TB + " remember <kind> | <key> | <content>, "
    + TB + " recall <terms>. "
    + "Keep responses concise."
)

def init_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("CREATE TABLE IF NOT EXISTS memories (id INTEGER PRIMARY KEY, kind TEXT, key TEXT, content TEXT, updated_at REAL)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_kind ON memories(kind)")
    conn.execute("CREATE TABLE IF NOT EXISTS chat_history (id INTEGER PRIMARY KEY, role TEXT, content TEXT, created_at REAL)")
    conn.commit()
    conn.close()


def remember(kind, key, content):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("INSERT OR REPLACE INTO memories (kind, key, content, updated_at) VALUES (?, ?, ?, ?)", (kind, key, content, time.time()))
    conn.commit()
    conn.close()
    return "saved: " + key


def recall(terms):
    conn = sqlite3.connect(str(DB_PATH))
    rows = conn.execute("SELECT kind, key, content FROM memories WHERE key LIKE ? OR content LIKE ? LIMIT 10", ("%" + terms + "%", "%" + terms + "%")).fetchall()
    conn.close()
    if not rows:
        return "no matches"
    return chr(10).join("[" + k + "] " + key + ": " + content for k, key, content in rows)

def load_history():
    conn = sqlite3.connect(str(DB_PATH))
    rows = conn.execute("SELECT role, content FROM chat_history ORDER BY id").fetchall()
    conn.close()
    return [{"role": r, "content": c} for r, c in rows]


def save_message(role, content):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("INSERT INTO chat_history (role, content, created_at) VALUES (?, ?, ?)", (role, content, time.time()))
    conn.commit()
    conn.close()


def trim_history(messages):
    keep = 20
    if len(messages) <= keep + 1:
        return messages
    tail = [m for m in messages[-keep:] if m.get("content")]
    return [messages[0]] + tail


def clear_history():
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("DELETE FROM chat_history")
    conn.commit()
    conn.close()


def ollama_chat(messages, stream=True):
    # llama-server speaks OpenAI-compatible /v1; ollama uses /api/chat
    v1 = not OLLAMA_URL.rstrip("/").endswith(":11434") and "/api/" not in OLLAMA_URL
    if v1:
        payload = json.dumps({"model": MODEL, "messages": trim_history(messages), "stream": stream, "max_tokens": MAX_TOKENS, "cache_prompt": True, "chat_template_kwargs": {"thinking": {"type": "disabled"}}}).encode()
        req = urllib.request.Request(OLLAMA_URL.rstrip("/") + "/v1/chat/completions", data=payload, headers={"Content-Type": "application/json"})
        if stream:
            full = ""
            with urllib.request.urlopen(req) as resp:
                for line in resp:
                    line = line.decode().strip()
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    chunk = json.loads(data)
                    choice = chunk["choices"][0]
                    delta = choice.get("delta") or choice.get("message") or {}
                    token = delta.get("content") or ""
                    full += token
                    sys.stdout.write(token)
                    sys.stdout.flush()
            print()
            return full
        with urllib.request.urlopen(req) as resp:
            msg = json.loads(resp.read())["choices"][0].get("message") or {}
            return msg.get("content") or ""
    payload = json.dumps({"model": MODEL, "messages": messages, "stream": stream, "options": {"num_predict": MAX_TOKENS}}).encode()
    req = urllib.request.Request(OLLAMA_URL + "/api/chat", data=payload, headers={"Content-Type": "application/json"})
    if stream:
        full = ""
        with urllib.request.urlopen(req) as resp:
            for line in resp:
                if not line.strip():
                    continue
                chunk = json.loads(line)
                token = (chunk.get("message") or {}).get("content") or ""
                full += token
                sys.stdout.write(token)
                sys.stdout.flush()
                if chunk.get("done"):
                    break
        print()
        return full
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())["message"]["content"]

def t_read(path):
    try:
        return Path(path).read_text()
    except Exception as e:
        return "error: " + str(e)


def t_write(path, content):
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return "wrote " + path + " (" + str(len(content)) + " chars)"
    except Exception as e:
        return "error: " + str(e)


def t_run(cmd):
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        out = (result.stdout + result.stderr).strip()
        return out[:2000] if out else "(no output)"
    except Exception as e:
        return "error: " + str(e)

def dispatch(reply):
    results = []
    for line in reply.split(chr(10)):
        line = line.strip()
        if line.startswith(TB + " read "):
            results.append(t_read(line[len(TB + " read "):].strip()))
        elif line.startswith(TB + " write "):
            rest = line[len(TB + " write "):].strip()
            parts = rest.split(" ", 1)
            if len(parts) == 2:
                results.append(t_write(parts[0], parts[1]))
            else:
                results.append("error: write needs path and content")
        elif line.startswith(TB + " run "):
            results.append(t_run(line[len(TB + " run "):].strip()))
        elif line.startswith(TB + " remember "):
            parts = line[len(TB + " remember "):].strip().split("|", 2)
            if len(parts) == 3:
                results.append(remember(parts[0].strip(), parts[1].strip(), parts[2].strip()))
            else:
                results.append("error: remember needs kind | key | content")
        elif line.startswith(TB + " recall "):
            results.append(recall(line[len(TB + " recall "):].strip()))
    return chr(10).join(results)

def main():
    init_db()
    messages = [{"role": "system", "content": SYSTEM}]
    messages.extend(load_history())
    print("mini-prometheus | model: " + MODEL + " | backend: " + OLLAMA_URL)
    print("type q to quit, /help for commands")
    print("")
    while True:
        try:
            user_input = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("")
            break
        if not user_input:
            continue
        low = user_input.lower()
        if low == "q":
            break
        if low in ("/help", "/h"):
            print("/help /h  this list | /reset  clear chat | q  quit")
            print("Tools: read, write, run, remember, recall")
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
            print("[error] " + str(e))
            messages.pop()
            continue
        messages.append({"role": "assistant", "content": reply or ""})
        save_message("assistant", reply)
        reply = reply or ""
        tool_out = dispatch(reply)
        if tool_out:
            print("")
            print("--- tool output ---")
            print(tool_out)
            messages.append({"role": "user", "content": "Tool results:" + chr(10) + tool_out + chr(10) + "Summarize or continue."})
            try:
                summary = ollama_chat(messages, stream=True)
            except Exception as e:
                print("[error] " + str(e))
                summary = ""
            messages.append({"role": "assistant", "content": summary or ""})
            save_message("assistant", summary)
    print("bye")

if __name__ == "__main__":
    main()
