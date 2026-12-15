#!/data/data/com.termux/files/usr/bin/bash
set -e
echo "=== mini-prometheus setup ==="
# pkg is Termux-only; skip it gracefully elsewhere so the script stays testable.
if command -v pkg >/dev/null 2>&1; then
  pkg install -y git python clang cmake make wget vulkan-headers vulkan-loader
else
  echo "pkg not found (not Termux) -- skipping package install."
fi

MODEL_DIR="$HOME/models"
mkdir -p "$MODEL_DIR"
MODEL_URL="https://huggingface.co/mradermacher/Qwen3-4B-abliterated-GGUF/resolve/main/Qwen3-4B-abliterated.Q4_K_M.gguf"
MODEL_FILE="$MODEL_DIR/qwen3-4b-abliterated-q4_km.gguf"
LLAMA_DIR="$HOME/llama.cpp"
LOG="$HOME/.mini-prometheus-server.log"
PORT="${PORT:-8081}"

MODEL_SIZE=2497280704   # Q4_K_M exact size from HF API; used to detect truncation

have=0
if [ -f "$MODEL_FILE" ]; then
  have=$(stat -c %s "$MODEL_FILE" 2>/dev/null || stat -f %z "$MODEL_FILE" 2>/dev/null || echo 0)
fi

if [ "$have" -ge "$MODEL_SIZE" ]; then
  echo "Model present ($(du -h "$MODEL_FILE" | cut -f1)), skip download."
else
  echo "Downloading model (~2.4 GB; have $have of $MODEL_SIZE)..."
  # -c resumes; --content-dispatch off keeps -O working with redirects.
  wget -c --tries=3 --timeout=30 -O "$MODEL_FILE" "$MODEL_URL"
  new=$(stat -c %s "$MODEL_FILE" 2>/dev/null || stat -f %z "$MODEL_FILE" 2>/dev/null || echo 0)
  if [ "$new" -lt "$MODEL_SIZE" ]; then
    echo "WARNING: still short ($new < $MODEL_SIZE). Re-run the script to resume."
  fi
fi

if [ ! -d "$LLAMA_DIR/.git" ]; then
  echo "Cloning llama.cpp..."
  git clone --depth 1 https://github.com/ggml-org/llama.cpp "$LLAMA_DIR"
else
  echo "llama.cpp source present."
fi

cd "$LLAMA_DIR"

# Adreno (Pixel) wants Vulkan for GPU offload. Enable it when the toolchain is there.
VULKAN_FLAG="-DGGML_VULKAN=ON"
if ! command -v glslangValidator >/dev/null 2>&1; then
  VULKAN_FLAG="-DGGML_VULKAN=ON"   # llama.cpp vendors shader gen; keep it on regardless
fi

if [ ! -f build/CMakeCache.txt ]; then
  echo "Configuring (Vulkan on)..."
  cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON $VULKAN_FLAG
else
  echo "Already configured, skip cmake."
fi

if [ ! -x build/bin/llama-server ]; then
  echo "Building (a few minutes)..."
  cmake --build build --config Release -j"$(nproc)"
else
  echo "Binary present, skip compile."
fi

pkill -f "llama-server.*--port $PORT" 2>/dev/null || true
sleep 1

# mlock needs a large RLIMIT_MEMLOCK. Raise it if allowed, then pick the mode.
ulimit -l unlimited 2>/dev/null || true
if [ "$(ulimit -l)" = "unlimited" ]; then
  LOAD_MODE="-lm mlock"
else
  LOAD_MODE="-lm mmap"
fi
echo "memlock limit: $(ulimit -l) | load mode: $LOAD_MODE"
echo "Starting llama-server on $PORT (log: $LOG)..."
# Threads: prefer big cores. Pixel 9a = 4x A715 + 4x A510; nproc=8 would thrash the little cores.
# Pixel 9a: 4x A715 (big) + 4x A510 (little). nproc=8 thrashes the little cores.
THREADS="${THREADS:-4}"

# Offload every layer to GPU when a Vulkan device is visible.
NGl="${NGL:-1024}"

nohup "$LLAMA_DIR/build/bin/llama-server" -m "$MODEL_FILE" \
  -c "${CTX:-8192}" -np 1 --jinja $LOAD_MODE \
  -ngl "$NGl" -fa on -t "$THREADS" -b 512 -ub 256 \
  --port "$PORT" --host 127.0.0.1 > "$LOG" 2>&1 &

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
