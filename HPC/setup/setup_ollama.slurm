#!/bin/bash
#SBATCH --clusters=solaris
#SBATCH --partition=solcpu
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --job-name=setup-ollama
#SBATCH --output=%x-%j.out

set -e
set -o pipefail

export PATH="$HOME/.local/bin:$PATH"
export OLLAMA_HOST=127.0.0.1:11435

# Install Ollama if not already installed.
if ! command -v ollama >/dev/null; then
    mkdir -p "$HOME/.local"

    curl -fL https://ollama.com/download/ollama-linux-amd64.tar.zst \
        | tar --zstd -xf - -C "$HOME/.local"
fi

# Start Ollama and stop it automatically afterwards.
ollama serve > ollama-setup.log 2>&1 &
OLLAMA_PID=$!
trap 'kill "$OLLAMA_PID" 2>/dev/null || true' EXIT

# Wait for the server.
for i in {1..60}; do
    ollama list >/dev/null 2>&1 && break
    sleep 1
done

kill -0 "$OLLAMA_PID" 2>/dev/null
ollama list >/dev/null

# Download missing models.
ollama show mistral:latest >/dev/null 2>&1 || ollama pull mistral:latest
ollama show embeddinggemma:latest >/dev/null 2>&1 || ollama pull embeddinggemma:latest

ollama list
