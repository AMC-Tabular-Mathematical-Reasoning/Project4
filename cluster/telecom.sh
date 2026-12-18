#!/bin/bash
# Run from the Mac. Each job gets its own copy of the saved source files.
set -euo pipefail

usage() {
    echo "Usage: bash cluster/telecom.sh check | data | share TEAM_DIR | prepare | test GPU_PARTITION | status | log JOB_ID"
}

action=${1:-help}
team_dir=""
case "$action" in
    help|-h|--help) usage; exit 0 ;;
    data|prepare) partition=${TP_CPU_PARTITION:-CPU} ;;
    share)
        partition=${TP_CPU_PARTITION:-CPU}
        team_dir=${2:?Give the absolute path of the writable team directory on the cluster}
        [[ $team_dir =~ ^/[a-zA-Z0-9_./-]+$ ]] || { usage; exit 2; }
        ;;
    test) partition=${2:?Give the GPU partition name from sinfo -s} ;;
    check|status) ;;
    log) [[ ${2:-} =~ ^[0-9]+$ ]] || { usage; exit 2; } ;;
    *) usage; exit 2 ;;
esac
if [[ $# -ne 2 && $action =~ ^(share|test|log)$ ]] ||
   [[ $# -ne 1 && $action =~ ^(check|data|prepare|status)$ ]]; then
    usage
    exit 2
fi
if [[ ! ${TP_LOGIN:-} =~ ^[a-zA-Z0-9_][a-zA-Z0-9_.-]*$ ]]; then
    echo "Set TP_LOGIN to your Télécom username first." >&2
    exit 2
fi
host="$TP_LOGIN@gpu-gw.enst.fr"
case "$action" in
    check) exec ssh "$host" 'bash -l -s' <<'CHECK'
hostname
whoami
sinfo -s
module avail python
echo "HF_PUBLIC=${HF_PUBLIC:-unset}"
if [[ -n ${HF_PUBLIC:-} ]]; then
    ls "$HF_PUBLIC/models/tablegpt/TableGPT2-7B"
    ls "$HF_PUBLIC/datasets"
fi
CHECK
        ;;
    status) exec ssh "$host" 'squeue -u "$USER"' ;;
    log) exec ssh "$host" "cat ~/project4/logs/$2.log" ;;
esac
[[ $partition =~ ^[a-zA-Z0-9_][a-zA-Z0-9_.-]*$ ]] || { usage; exit 2; }

# The remote login shell initializes the cluster environment. Only the
# validated arguments above cross the SSH shell boundary.
submit='
    set -e
    umask 077
    root="$HOME/project4"
    mkdir -p "$root/logs" "$root/runs"
    run=$(mktemp -d "$root/runs/run-XXXXXXXX")
    cd "$run"
    tar -xf -
    echo "Source: $PWD"
    if [[ $1 == test ]]; then
        cmp -s cluster/requirements.txt "$HOME/envs/project4-cu126/.ready" ||
            { echo "Run prepare first."; exit 1; }
        test -r "$root/tabmwp/problems_dev.json" || { echo "Missing dev data."; exit 1; }
        test -r "${HF_PUBLIC:?Missing HF_PUBLIC}/models/tablegpt/TableGPT2-7B/config.json" ||
            { echo "Ask support to add tablegpt/TableGPT2-7B to HF_PUBLIC."; exit 1; }
        resources=(--gres=gpu:1 --time=00:15:00)
    elif [[ $1 == prepare ]]; then
        resources=(--cpus-per-task=2 --mem=8G --time=00:45:00)
    else
        resources=(--cpus-per-task=1 --mem=1G --time=00:10:00)
    fi
    sbatch --job-name="tabmwp-$1" --partition="$2" "${resources[@]}" \
        --output="$root/logs/%j.log" cluster/job.sh "$1" "${3:-}"
'

cd "$(dirname "$0")/.."
COPYFILE_DISABLE=1 tar -cf - cluster/job.sh cluster/requirements.txt \
    scripts/download_tabmwp.py scripts/smoke_tablegpt.py |
    ssh "$host" "bash -lc '$submit' project4 $action $partition $team_dir"
