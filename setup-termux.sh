#!/data/data/com.termux/files/usr/bin/bash
set -e

echo "=== mini-prometheus Termux setup ==="

pkg install -y git python clang cmake make wget

MODEL_DIR="$HOME/models"
mkdir -p "$MODEL_DIR"

MODEL_URL="https://huggingface.co/mradermacher/Qwen3-4B-abliterated-GGUF/resolve/main/Qwen3-4B-abliterated.Q4_K_M.gguf"
MODEL_FILE="$MODEL_DIR/qwen3-4b-abliterated-q4_km.gguf"

# --- model: skip if already downloaded, resume if partial ---
if [ -s "$MODEL_FILE" ]; then
    SIZE=$(du -h "$MODEL_FILE" | cut -f1)
    echo "Model already present ($SIZE), skipping download."
else
    echo "Downloading Q4_K_M model (~2.5 GB)..."
    wget -c --tries=3 --timeout=30 -O "$MODEL_FILE" "$MODEL_URL"
fi

# --- llama.cpp source ---
LLAMA_DIR="$HOME/llama.cpp"
if [ ! -d "$LLAMA_DIR/.git" ]; then
    echo "Cloning llama.cpp..."
    git clone --depth 1 https://github.com/ggml-org/llama.cpp "$LLAMA_DIR"
else
    echo "llama.cpp source already present."
fi

cd "$LLAMA_DIR"

# --- configure: only if we have no cache ---
if [ ! -f build/CMakeCache.txt ]; then
    echo "Configuring build..."
    cmake -B build -DCMAKE_BUILD_TYPE=Release
else
    echo "Build already configured, skipping cmake."
fi

# --- build: only if the binary is missing ---
if [ -x build/bin/llama-server ]; then
    echo "llama-server binary already built, skipping compile."
else
    echo "Building llama.cpp (this takes a few minutes)..."
    cmake --build build --config Release -j"$(nproc)"
fi

PORT=8080

# kill a stale server so re-runs don't fight over the port
if command -v pkill >/dev/null 2>&1; then
    pkill -f "llama-server.*--port $PORT" 2>/dev/null || true
    sleep 1
fi

LOG="$HOME/.mini-prometheus-server.log"
echo "Starting llama-server on port $PORT (log: $LOG)..."
nohup "$LLAMA_DIR/build/bin/llama-server" \
    -m "$MODEL_FILE" \
    -c 4096 \
    -np 1 \
    --jinja \
    --port "$PORT" \
    --host 127.0.0.1 > "$LOG" 2>&1 &

# --- wait until it actually answers ---
echo -n "Waiting for server"
for i in $(seq 1 30); do
    if wget -q -O /dev/null "http://127.0.0.1:$PORT/health" 2>/dev/null; then
        echo " ready."
        break
    fi
    echo -n "."
    sleep 1
done

echo ""
echo "=== ready ==="
echo "export OLLAMA_URL=http://127.0.0.1:$PORT"
echo "export MODEL=qwen3-4b-abliterated-q4_km"
echo "export MAX_TOKENS=2048"
echo "python3 $HOME/mini-prometheus/mini.py"