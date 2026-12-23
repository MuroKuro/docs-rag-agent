#!/bin/bash
#SBATCH --clusters=solaris
#SBATCH --partition=solgpu
#SBATCH --constraint=GPUx1
#SBATCH --exclusive
#SBATCH --time=1-00:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --gres=gpu:1
#SBATCH --job-name=rag-evaluation-ctr
#SBATCH --output=%x-%j.out

set -e
cd "$SLURM_SUBMIT_DIR"

IMAGE="$PWD/HPC/rag.sif"
MODELS="$HOME/.ollama/models"

mkdir -p "$MODELS"

srun --cpus-per-task="$SLURM_CPUS_PER_TASK" \
    apptainer exec --nv --cleanenv \
    --bind "$PWD:/work" --pwd /work \
    --bind "$MODELS:/models" \
    --env OLLAMA_MODELS=/models \
    --env CRAWL4_AI_BASE_DIRECTORY=/work \
    --env PYTHON_BIN=/usr/local/bin/python \
    --env SLURM_JOB_ID="$SLURM_JOB_ID" \
    --env CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0}" \
    "$IMAGE" bash HPC/utils/run_with_ollama.sh run_evaluation.sh
