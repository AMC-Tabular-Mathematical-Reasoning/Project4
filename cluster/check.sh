#!/bin/bash
# On the gateway, inspect file names only. With no arguments, print the
# chosen model path for sbatch, or fail before requesting a GPU.
set -eu

has_model() {
    local file
    for file in config.json tokenizer.json tokenizer_config.json \
                model.safetensors.index.json model-0000{1..4}-of-00004.safetensors; do
        [[ -s "$1/$file" && -r "$1/$file" ]] || return 1
    done
}

if [[ ${1:-} == check ]]; then
    hostname
    whoami
    sinfo -s
    module avail python 2>&1 | cat
    echo "HF_PUBLIC=${HF_PUBLIC:-unset}"
    if [[ -d ${HF_PUBLIC:-}/datasets && -n ${HF_PUBLIC:-} ]]; then
        ls "$HF_PUBLIC/datasets"
    fi
fi

if [[ -n ${HF_PUBLIC:-} ]] && has_model "$HF_PUBLIC/models/tablegpt/TableGPT2-7B"; then
    echo "$HF_PUBLIC/models/tablegpt/TableGPT2-7B"
    exit 0
fi

# Only use the specific revision referenced by the user's existing HF cache.
hf_home=${HF_HOME:-${XDG_CACHE_HOME:-$HOME/.cache}/huggingface}
cache="${HF_HUB_CACHE:-$hf_home/hub}/models--tablegpt--TableGPT2-7B"
if [[ -r "$cache/refs/main" ]]; then
    revision=$(<"$cache/refs/main")
    if [[ $revision =~ ^[0-9a-f]{40}$ ]] && has_model "$cache/snapshots/$revision"; then
        echo "$cache/snapshots/$revision"
        exit 0
    fi
fi

echo "TableGPT2-7B missing or incomplete in HF_PUBLIC and the personal cache." >&2
echo "Ask support to add tablegpt/TableGPT2-7B. CPU data preparation is available." >&2
[[ ${1:-} == check ]]
