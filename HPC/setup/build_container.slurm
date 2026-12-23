#!/bin/bash
#SBATCH --clusters=solaris
#SBATCH --partition=solcpu
#SBATCH --time=02:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --job-name=rag-build-container
#SBATCH --output=%x-%j.out

set -e
cd "$SLURM_SUBMIT_DIR"

apptainer build --fakeroot HPC/rag.sif HPC/setup/container_rag.def
