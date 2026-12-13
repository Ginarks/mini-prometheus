#!/data/data/com.termux/files/usr/bin/bash
# One-shot installer for mini-prometheus on Termux
set -e

echo "=== mini-prometheus setup ==="

pkg update -y
pkg install -y python git

mkdir -p ~/.mini-prometheus

if [ -d ~/mini-prometheus/.git ]; then
    echo "repo already exists, pulling latest"
    cd ~/mini-prometheus && git pull
else
    echo "clone the repo (or copy files manually)"
fi

cat > ~/.env-mini <<'ENVEOF'
OLLAMA_URL=http://10.0.1.5:11434
MODEL=heretic-v2-iq3_xxs:latest
MAX_TOKENS=2048
ENVEOF

echo ""
echo "Done. To run:"
echo "  cd ~/mini-prometheus"
echo "  export OLLAMA_URL=http://10.0.1.5:11434   # your PC's IP"
echo "  python3 mini.py"
echo ""
echo "Edit ~/.env-mini to change the PC IP / model."