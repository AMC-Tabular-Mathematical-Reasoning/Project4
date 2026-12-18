#!/bin/bash -l
#SBATCH --job-name=tabmwp-data
#SBATCH --partition=CPU
#SBATCH --cpus-per-task=1
#SBATCH --mem=512M
#SBATCH --time=00:10:00
#SBATCH --output=tabmwp-%j.out

set -euo pipefail
: "${SLURM_JOB_ID:?Submit this script with sbatch on the cluster}"
umask 077

revision=5a1a52214521590b075f545b76a4f5ce666345e3
base="https://raw.githubusercontent.com/lupantech/PromptPG/$revision/data/tabmwp"
dest="$HOME/project4/tabmwp"
mkdir -p "$dest"

# Check each file against the Git blob ID from the pinned PromptPG revision.
fetch() (
    name=$1
    expected=$2
    file="$dest/$name"
    if [[ ! -e "$file" ]]; then
        file=$(mktemp "$dest/.download-XXXXXXXX")
        trap 'rm -f -- "$file"' EXIT
        curl -fsSL --retry 2 --connect-timeout 15 "$base/$name" -o "$file"
    fi
    if [[ $(git hash-object --no-filters "$file") != "$expected" ]]; then
        echo "Checksum mismatch for $name. Check the source and any existing copy." >&2
        exit 1
    fi
    # Publish a verified download without overwriting an existing file.
    if [[ $file != "$dest/$name" ]]; then
        ln "$file" "$dest/$name"
    fi
    echo "Verified $name"
)

fetch problems_train.json bebca41ffd8124b196781ecd2ee36488961e0d0a
fetch problems_dev.json   5506b356bc3e45b0aa8d245dc3f927a67da3f50f
fetch problems_test.json  eb3a92279b57aa84ce7bb7d3051c7b9749a1aadc
fetch splits.json         dae553b2006b94b08d59858c0a4f435f192de7db
echo "Data OK in $dest"
