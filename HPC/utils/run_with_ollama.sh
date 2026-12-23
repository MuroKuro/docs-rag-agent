#!/bin/bash
set -e

# Create a job-specific local cache for Crawl4AI.
export CRAWL4_AI_BASE_DIRECTORY=$(mktemp -d /tmp/crawl4ai.XXXXXX)
export OLLAMA_HOST=127.0.0.1:11434

# Ensure the port is available.
if ollama list >/dev/null 2>&1; then
    echo "Ollama is already running."
    exit 1
fi

# Start Ollama.
ollama serve > "ollama-${SLURM_JOB_ID:-$$}.log" 2>&1 &
OLLAMA_PID=$!

# Stop Ollama and remove the temporary cache.
trap 'kill "$OLLAMA_PID" 2>/dev/null || true; rm -rf "$CRAWL4_AI_BASE_DIRECTORY"' EXIT


# Wait for Ollama to start.
for i in {1..60}; do
    ollama list >/dev/null 2>&1 && break
    sleep 1
done

# Check the server and run the requested script.
kill -0 "$OLLAMA_PID" 2>/dev/null
ollama list >/dev/null

bash "$1"
