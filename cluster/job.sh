#!/bin/bash -l
# Slurm runs this from the source snapshot created by telecom.sh.
set -e
module purge
module load python/3.11.13
set -u

data="$HOME/project4/tabmwp"
venv="$HOME/envs/project4-cu126"
echo "Job $SLURM_JOB_ID on $(hostname) in $PWD"
sha256sum cluster/check.sh cluster/job.sh cluster/requirements.txt scripts/*.py

case "$1" in
    share)
        python scripts/download_tabmwp.py --share "$2"
        echo "Shared data OK"
        ;;
    data|prepare)
        if [[ -L "$data" ]]; then
            python scripts/download_tabmwp.py "$data" --check-only
        else
            python scripts/download_tabmwp.py "$data"
        fi
        echo "Data OK"
        if [[ $1 == data ]]; then exit 0; fi
        python -m venv "$venv"
        source "$venv/bin/activate"
        python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cu126 torch==2.9.1
        python -m pip install --no-cache-dir -r cluster/requirements.txt
        python -m pip check
        python -m pip freeze > environment.txt
        cp cluster/requirements.txt "$venv/.ready"
        echo "Preparation OK"
        ;;
    test)
        source "$venv/bin/activate"
        export HF_HUB_OFFLINE=1
        python -m pip freeze > environment.txt
        python -u scripts/smoke_tablegpt.py "$data"
        echo "Inference OK"
        ;;
    *) echo "Expected data, share, prepare or test." >&2; exit 2 ;;
esac
