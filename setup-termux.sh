#!/data/data/com.termux/files/usr/bin/bash
# Mini Prometheus setup for Termux
pkg update -y
pkg install python -y
git clone https://github.com/Ginarks/mini-prometheus.git ~/mini-prometheus
cd ~/mini-prometheus
# Point Ollama at your PC (change IP to match your network)
echo 'export OLLAMA_URL="http://10.0.1.5:11434"' >> ~/.bashrc
echo 'export MODEL="qwen3:8b"' >> ~/.bashrc
source ~/.bashrc
echo "done. run: python3 ~/mini-prometheus/mini.py"