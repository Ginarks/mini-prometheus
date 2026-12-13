#!/usr/bin/env python3
import json, os, sqlite3, subprocess, sys, time, urllib.request
from pathlib import Path

HOME = Path(os.environ.get("HOME", "/data/data/com.termux/files/home"))
DATA_DIR = HOME / ".mini-prometheus"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "memory.db"
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://10.0.1.5:11434")
MODEL = os.environ.get("MODEL", "qwen3:8b")
MAX_TOKENS =
def ollama_chat(messages, stream=True):
    payload = json.dumps({"model": MODEL, "messages": messages, "stream": stream, "options": {"num_predict": MAX_TOKENS}}).encode()
    req = urllib.request.Request(OLLAMA_URL + "/api/chat", data=payload, headers={"Content-Type": "application/json"})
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
    print("type 'q' to quit, '/help' for commands")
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
            print("=== MINI-PROMETHEUS COMMANDS ===")
            print("/help, /h   show this list")
            print("/reset      clear chat history (keeps memory)")
            print("q           quit")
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
        messages.append({"role": "assistant", "content": reply})
        save_message("assistant", reply)
        tool_out = dispatch(reply)
        if tool_out:
            print("")
            print("--- tool output ---")
            print(tool_out)
            print("")
            messages.append({"role": "user", "content": "Tool results:" + chr(10) + tool_out + chr(10) + "Summarize or continue."})
    print("bye")


if __name__ == "__main__":
    main()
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
        messages.append({"role": "assistant", "content": reply})
        save_message("assistant", reply)
        tool_out = dispatch(reply)
        if tool_out:
            print("")
            print("--- tool output ---")
            print(tool_out)
            messages.append({"role": "user", "content": "Tool results:" + chr(10) + tool_out + chr(10) + "Summarize or continue."})
    print("bye")

if __name__ == "__main__":
    main()