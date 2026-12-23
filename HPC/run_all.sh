#!/bin/bash

# Configuration
MODE=venv
RUN_SETUP=false
RUN_EXPERIMENT=true
RUN_EVALUATION=true

set -e
set -o pipefail
cd "$(dirname "$0")/.."

# Select environment.
case "$MODE" in
    venv)
        BUILD=HPC/setup/build_venv.slurm
        MODEL=HPC/job_scripts/script_modelrun.slurm
        EVAL=HPC/job_scripts/script_evaluation.slurm
        ;;

    container)
        BUILD=HPC/setup/build_container.slurm
        MODEL=HPC/job_scripts/script_modelrun_container.slurm
        EVAL=HPC/job_scripts/script_evaluation_container.slurm
        ;;

    *)
        echo "Invalid environment: $MODE"
        exit 1
        ;;
esac

JOB_ID=""

# Submit a job after the previous job succeeds.
submit_job() {
    if [ -n "$JOB_ID" ]; then
        JOB_ID=$(sbatch --parsable \
            --dependency=afterok:$JOB_ID "$1" | cut -d ';' -f 1)
    else
        JOB_ID=$(sbatch --parsable "$1" | cut -d ';' -f 1)
    fi

    echo "$1: Job $JOB_ID"
}

# Setup
if [ "$RUN_SETUP" = true ]; then
    if [ "$MODE" = venv ] || [ ! -f HPC/rag.sif ]; then
        submit_job "$BUILD"
    fi

    submit_job HPC/setup/setup_ollama.slurm
fi

# Experiment
if [ "$RUN_EXPERIMENT" = true ]; then
    submit_job "$MODEL"
fi

# Evaluation
if [ "$RUN_EVALUATION" = true ]; then
    submit_job "$EVAL"
fi
