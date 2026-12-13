#!/data/data/com.termux/files/usr/bin/bash
set -e
echo "=== mini-prometheus Termux setup ==="
pkg install -y git python clang cmake make wget

MODEL_DIR="$HOME/models"
mkdir -p "$MODEL_DIR"
MODEL_URL="https://huggingface.co/mradermacher/Qwen3-4B-abliterated-GGUF/resolve/main/Qwen3-4B-abliterated.Q4_K_M.gguf"
MODEL_FILE="$MODEL_DIR/qwen3-4b-abliterated-q4_km.gguf"
LLAMA_DIR="$HOME/llama.cpp"
LOG="$HOME/.mini-prometheus-server.log"
PORT=8080

if [ -s "$MODEL_FILE" ]; then
  echo "Model present ($(du -h "$MODEL_FILE" | cut -f1)), skip download."
else
  echo "Downloading model (~2.5 GB)..."
  wget -c --tries=3 --timeout=30 -O "$MODEL_FILE" "$MODEL_URL"
fi

if [ ! -d "$LLAMA_DIR/.git" ]; then
  echo "Cloning llama.cpp..."
  git clone --depth 1 https://github.com/ggml-org/llama.cpp "$LLAMA_DIR"
else
  echo "llama.cpp source present."
fi

cd "$LLAMA_DIR"
if [ ! -f build/CMakeCache.txt ]; then
  echo "Configuring..."
  cmake -B build -DCMAKE_BUILD_TYPE=Release
else
  echo "Already configured, skip cmake."
fi

if [ -x build/bin/llama-server ]; then
  echo "Binary present, skip compile."
else
  echo "Building (a few minutes)..."
  cmake --build build --config Release -j"$(nproc)"
fi

pkill -f "llama-server.*--port $PORT" 2>/dev/null || true
sleep 1
echo "Starting llama-server on $PORT (log: $LOG)..."
nohup "$LLAMA_DIR/build/bin/llama-server" -m "$MODEL_FILE" -c 4096 -np 1 --jinja --mlock -t "$(nproc)" -b 512 -ub 512 --port "$PORT" --host 127.0.0.1 > "$LOG" 2>&1 &

UP=0
echo -n "Waiting for server"
for i in $(seq 1 120); do
  if wget -q -O /dev/null "http://127.0.0.1:$PORT/health" 2>/dev/null; then
    echo " ready."
    UP=1
    break
  fi
  sleep 1
done
echo ""
if [ "$UP" -ne 1 ]; then
  echo "server never came up on port $PORT"
  tail -n 30 "$LOG"
else
  echo "=== ready ==="
  echo "export OLLAMA_URL=http://127.0.0.1:$PORT"
  echo "export MODEL=qwen3-4b-abliterated-q4_km"
  echo "export MAX_TOKENS=2048"
  echo "python3 $HOME/mini-prometheus/mini.py"
fi
