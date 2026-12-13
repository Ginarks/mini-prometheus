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
    echo "Model already present ($(du -h "$MODEL_FILE" | cut -f1)), skipping download."
else
    echo "Downloading Q4_K_M model (~2.5 GB)..."
    wget -c --tries=3 --timeout=30 -O "$MODEL_FILE" "$MODEL_URL"
fi

# --- source ---
LLAMA_DIR="$HOME/llama.cpp"
if [ ! -d "$LLAMA_DIR/.git" ]; then
    echo "Cloning llama.cpp..."
    git clone --depth 1 https://github.com/ggml-org/llama.cpp "$LLAMA_DIR"
else
    echo "llama.cpp source already present."
fi

cd "$LLAMA_DIR"

# --- configure once ---
if [ ! -f build/CMakeCache.txt ]; then
    echo "Configuring build..."
    cmake -B build -DCMAKE