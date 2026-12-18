# Project4: Tabular Mathematical Reasoning

Benchmarking four answer strategies (direct answer, Chain-of-Thought, Python, SQL) on
tabular math word problems ([TabMWP](https://github.com/lupantech/PromptPG)) with an
open-source LLM, and their robustness to controlled changes to the tables. Per-question
routing between strategies is a possible extension. Work plan in [`PLAN.md`](PLAN.md).

Course project, Language Models and Structured Data.

## Set up the Télécom Paris cluster

We use the frozen [TableGPT2-7B](https://huggingface.co/tablegpt/TableGPT2-7B)
model in 4-bit mode on one RTX 3090. The cluster provides read-only weights at
`$HF_PUBLIC/models/tablegpt/TableGPT2-7B`. Each teammate keeps a personal copy
of the TabMWP text data and a Python environment on the cluster.

### Download and verify TabMWP

On campus or connected to the school VPN, run these commands from the **local
repository root**. Replace `your_login` with your Télécom username. Slurm receives
the script directly over SSH and runs it on a CPU node.

```bash
export TP_LOGIN=your_login
ssh "$TP_LOGIN@gpu-gw.enst.fr" 'sbatch' < scripts/download_tabmwp.sh
```

Connect to the **gateway** with `ssh "$TP_LOGIN@gpu-gw.enst.fr"`. Replace
`12345` with the job ID printed by `sbatch`.

```bash
job=12345
sacct -j "$job" --format=JobID,State,ExitCode,Elapsed
cat "$HOME/tabmwp-$job.out"
```

The log appears once the job starts. Expect `COMPLETED`, exit code `0:0`,
four `Verified` lines and `Data OK`. The train, dev, test and split JSON files
stay in `~/project4/tabmwp/`. Rerunning the script checks existing files and
downloads only missing ones.

### Install the runtime once

From the **gateway**, request a CPU node for installation.

```bash
sinteractive --partition CPU --cpus-per-task 2 --mem 8G --time 00:30:00
```

Once the **CPU node** shell opens, install the [CUDA 12.6 build of
PyTorch](https://pytorch.org/get-started/previous-versions/#v291) and the model
dependencies. The PyTorch wheel includes the CUDA runtime.

```bash
module purge
module load python/3.11.13
python -m venv "$HOME/envs/project4-cu126"
source "$HOME/envs/project4-cu126/bin/activate"
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cu126
python -m pip install transformers==4.57.6 accelerate==1.12.0 bitsandbytes==0.49.2
python -m pip check
exit
```

For inference, request one GPU on the `3090` partition. In the job, load the
same Python module, activate the environment and pass the shared model directory
to both the tokenizer and model with `local_files_only=True`. The first GPU
inference check belongs to step 1 of the plan.

For Slurm and GPU guidance, use the [cluster skill](.claude/skills/telecom-cluster/SKILL.md)
with `$telecom-cluster` in Codex or `/telecom-cluster` in Claude Code.

## Repository layout

| Path | Content |
|------|---------|
| `PLAN.md` | work plan: research question, scope, task list |
| `docs/` | original documents, such as the plan validated on 2026-12-13 |
| `experiments/` | one file per experiment, and the catalogue of models used |
| `FINDINGS.md` | curated results for the final presentation |
| `CLAUDE.md` | team rules: branches, commits, reviews, pull requests |
| `scripts/download_tabmwp.sh` | standalone Slurm job that downloads and verifies the TabMWP JSON files |
| `.claude/` | team hooks, review agent, pull request and cluster skills |
| `.agents/skills/telecom-cluster` | link to the same cluster skill for Codex |
| `.github/` | pull request template and description check |

## Team workflow

Work branch, small commits, push, pull request with a filled description, review and
approval by another team member, squash merge. Details in
[`CLAUDE.md`](CLAUDE.md).

## Using Claude Code on this repository

- Open Claude Code at the root of this repository and accept the project settings when
  asked: they contain the hooks that apply the team rules.
- Requirements: `python3` and the GitHub CLI `gh`, logged in with `gh auth login`.
