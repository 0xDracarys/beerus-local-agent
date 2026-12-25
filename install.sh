#!/bin/bash
set -e
command -v ollama >/dev/null || { echo "Install Ollama first: https://ollama.com"; exit 1; }
ollama pull "${BEERUS_MODEL:-qwen3:8b}"
echo "Starting Beerus on http://127.0.0.1:8787"
python3 "$(dirname "$0")/server.py"
