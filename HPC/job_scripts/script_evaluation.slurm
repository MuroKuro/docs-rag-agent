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
#SBATCH --job-name=rag-evaluation
#SBATCH --output=%x-%j.out

set -e
cd "$SLURM_SUBMIT_DIR"

source ../venv/bin/activate
export PYTHON_BIN="$VIRTUAL_ENV/bin/python"
export PATH="$HOME/.local/bin:$PATH"

srun --cpus-per-task="$SLURM_CPUS_PER_TASK" \
    bash HPC/utils/run_with_ollama.sh run_evaluation.sh
