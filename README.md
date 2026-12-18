# Project4: Tabular Mathematical Reasoning

Benchmarking four answer strategies (direct answer, Chain-of-Thought, Python, SQL) on
tabular math word problems ([TabMWP](https://github.com/lupantech/PromptPG)) with an
open-source LLM, and their robustness to controlled changes to the tables. Per-question
routing between strategies is a possible extension. Work plan in [`PLAN.md`](PLAN.md).

Course project, Language Models and Structured Data.

## First run on the Télécom Paris cluster

Follow the [cluster guide in French](docs/cluster-telecom.md) for VPN access,
SSH, shared storage and Slurm. From the repository root on your laptop, set
`TP_LOGIN` to your Télécom username and run `bash cluster/telecom.sh check`.
Choose a shared or private dataset location **before** running `data` or
`prepare`. The latter installs Python dependencies on a CPU node. Once it
finishes, `bash cluster/telecom.sh test 3090` submits a single TableGPT2 dev
question if your GPU partition is named `3090`. Use the actual partition name
from `sinfo -s`.

Run the offline checks with `python3 -B -m unittest discover -s tests -b`.
They use synthetic examples and require only the Python standard library.

## Repository layout

| Path | Content |
|------|---------|
| `PLAN.md` | work plan: research question, scope, task list |
| `docs/` | original documents, such as the plan validated on 2026-12-13 |
| `experiments/` | one file per experiment, and the catalogue of models used |
| `FINDINGS.md` | curated results for the final presentation |
| `CLAUDE.md` | team rules: branches, commits, reviews, pull requests |
| `.claude/` | hooks, review agent and pull request skill shared by the team |
| `.github/` | pull request template and description check |

## Team workflow

Work branch, small commits, push, pull request with a filled description, review and
approval by another team member, squash merge. Details in
[`CLAUDE.md`](CLAUDE.md).

## Using Claude Code on this repository

- Open Claude Code at the root of this repository and accept the project settings when
  asked: they contain the hooks that apply the team rules.
- Requirements: `python3` and the GitHub CLI `gh`, logged in with `gh auth login`.
