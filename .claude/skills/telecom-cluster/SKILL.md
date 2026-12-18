---
name: telecom-cluster
description: Help with Télécom Paris cluster access, Slurm jobs, storage, Python and CUDA setup, shared Hugging Face models and job failures. Use when preparing or debugging remote CPU and GPU work for Project4.
---

# Télécom Paris cluster

Keep edits local and label commands by where they run. Reply in the user's language. When asked for advice, explain the next step without submitting a job. Keep transfers, job submissions and cancellations within the user's request. Respect any user restrictions on commits, pushes and branch changes.

## Decide where to work

- **Local machine** — edit and test offline. Reach `gpu-gw.enst.fr` from campus or through the [school VPN](https://eole.telecom-paris.fr/vos-services/services-numeriques/connexions-aux-reseaux#exterieur). Use `TP_LOGIN` for the short Télécom username. Keep passwords and VPN profiles out of the repo.
- **Gateway** — use `ssh "$TP_LOGIN@gpu-gw.enst.fr"` for brief checks and job submission. Check partition names with `sinfo -s`, allocations with `myquota`, and available modules with `module avail python 2>&1 | cat`. Close the session when done.
- **Compute node** — run downloads, installations, preprocessing and scoring on `CPU`. Request a single GPU for inference. Course limits are four concurrent jobs and 36 hours per job, even when a partition advertises more. Changing directories does not allocate compute resources.

## Project inputs

**TabMWP.** The cluster team recommends a personal copy. From the local repository root, send the standalone script directly to Slurm. No cluster clone is needed.

```bash
ssh "$TP_LOGIN@gpu-gw.enst.fr" 'sbatch' < scripts/download_tabmwp.sh
```

On the gateway, inspect `$HOME/tabmwp-<job-id>.out` for four verified JSON files and `Data OK`. The script retrieves the official [PromptPG text splits](https://github.com/lupantech/PromptPG/tree/main/data/tabmwp) into `$HOME/project4/tabmwp` on the cluster. Keep the original splits intact. Use dev for smoke tests, keep reference answers and solutions out of prompts and reserve test for final evaluation.

**TableGPT2.** Support provides `$HF_PUBLIC/models/tablegpt/TableGPT2-7B` in read-only storage. Verify the config, tokenizer and weight shards are readable. Use this directory for both `from_pretrained` calls with `local_files_only=True`. If missing, inspect `$HF_PUBLIC/INDEX.md` before contacting support. Avoid duplicate downloads. Keep `HF_HOME` and `HF_HUB_CACHE` writable and outside the public directory.

**Storage.** NFS paths are visible on login and compute nodes with the same account permissions. Check `$PUBLIC_DATA/datasets` for other public datasets. Use WORK for active datasets when allocated. Project WORK requires a support request. SCRATCH suits regenerable caches and outputs, with deletion after 30 days of inactivity. Only home has weekly backups. Keep data, weights and large outputs out of Git.

## Prepare a Slurm job

Inspect the current repository before proposing a command. Slurm accepts a job script on standard input. For jobs with additional source files, transfer only the required files to a fresh run directory before submission so later edits cannot change queued work.

Load the same explicit Python module when creating and using a virtual environment. For 4-bit inference prefer `3090` with native BF16. For `P100`, check for a CUDA 12.6 PyTorch build supporting sm_60 and use FP16. PyTorch wheels include the runtime. Load a matching CUDA toolkit module when compiling extensions.

To diagnose CUDA, adapt this probe to an existing environment. On the gateway, submit the saved script with `sbatch check.sbatch "$VENV"` where `VENV` is the remote environment's absolute path.

```bash
#!/bin/bash -l
#SBATCH --partition=3090
#SBATCH --gres=gpu:1
#SBATCH --time=00:05:00
#SBATCH --output=slurm-%j.out

set -e
module purge
module load python/3.11.13
source "${1:?Pass the virtual environment path}/bin/activate"
python - <<'PY'
import torch
print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name(0))
print((torch.ones(1, device="cuda") + 1).item())
PY
```

## Verify and diagnose

1. Save the job ID returned by `sbatch`. Inspect `squeue -j "$JOB_ID" -o "%.18i %.10T %R"` before retrying. Pending jobs may have no log. After a lost connection, check the queue for an existing submission.
2. Check `sacct -j "$JOB_ID" --format=JobID,State,ExitCode,Elapsed,MaxRSS` and the job's actual output file. Confirm completion, zero exit status and expected output. The GPU probe should print `2.0`.
3. For kernel image errors, compare GPU capability with the wheel's supported architectures. For GPU memory errors, reduce batch size or sequence length. For host memory failures, inspect MaxRSS. On quota errors use `myquota` before proposing cleanup.
4. State what was verified and what still needs a real run. For experiments, log the model, code version, split, settings and outcome in the format from `experiments/README.md`, including failures.

Consult the school's [storage](https://computing.telecom-paris.fr/docs/user-guide/storage/), [Python](https://computing.telecom-paris.fr/docs/software/list/python/) and [CUDA](https://computing.telecom-paris.fr/docs/software/list/cuda/) guides for site-specific changes.
