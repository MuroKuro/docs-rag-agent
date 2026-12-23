#!/bin/bash
#SBATCH --clusters=solaris
#SBATCH --partition=solcpu
#SBATCH --time=01:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --job-name=rag-build-venv
#SBATCH --output=%x-%j.out

set -e
cd "$SLURM_SUBMIT_DIR"

if [ ! -x ../venv/bin/python ]; then
    /usr/bin/python3.13 -m venv ../venv
fi

source ../venv/bin/activate

# Ensure the existing venv uses Python 3.13.
python -c "import sys; assert sys.version_info[:2] == (3, 13), 'Python 3.13 required'"

python -m pip install --no-cache-dir -r requirements.in
python -m pip check
python -m playwright install chromium
