#!/data/data/com.termux/files/usr/bin/bash
set -e

echo "=== mini-prometheus Termux setup ==="

pkg install -y git python clang cmake make wget

MODEL_DIR="$HOME/models"
mkdir -p "$MODEL_DIR"

MODEL_URL="https://huggingface.co/huihui-ai/Huihui-Qwen3-4B-abliterated-GGUF/resolve/main/Huihui-Qwen3-4B-Instruct-2507-abliterated-UD-DW-IQ4_XS.gguf"
MODEL_FILE="$MODEL_DIR/qwen3-4b-abliterated-iq4_xs.gguf"

if [ ! -f "$MODEL_FILE" ]; then
    echo "Downloading IQ4_XS model (2.43 GB)..."
    wget -O "$MODEL_FILE" "$MODEL_URL"
else
    echo "Model already present."
fi

LLAMA_DIR="$HOME/llama.cpp"
if [ ! -d "$LLAMA_DIR" ]; then
    echo "Cloning llama.cpp..."
    git clone --depth 1 https://github.com/ggml-org/llama.cpp "$LLAMA_DIR"
fi

echo "Building llama.cpp (this takes a few minutes)..."
cd "$LLAMA_DIR"
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release -j$(nproc)

PORT=8080
echo "Starting llama-server on port $PORT..."
"$LLAMA_DIR/build/bin/llama-server" \
    -m "$MODEL_FILE" \
    -c 4096 \
    --port "$PORT" \
    --host 127.0.0.1 &

sleep 3
echo ""
echo "=== ready ==="
echo "export OLLAMA_URL=http://127.0.0.1:$PORT"
echo "export MODEL=qwen3-4b-abliterated-iq4_xs"
echo "python3 $HOME/mini-prometheus/mini.py"