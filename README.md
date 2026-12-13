# Project4: Tabular Mathematical Reasoning

Benchmarking Chain-of-Thought, Program-of-Thought and Text-to-SQL prompting on tabular
math word problems ([TabMWP](https://github.com/lupantech/PromptPG)) with open-source
LLMs: robustness to table perturbations and per-question method routing.

Course project, Language Models and Structured Data.

## Repository layout

| Path | Content |
|------|---------|
| `experiments/` | one file per experiment, and the catalogue of models used |
| `FINDINGS.md` | curated results for the final presentation |
| `CLAUDE.md` | team rules: branches, commits, reviews, pull requests |
| `.claude/` | hooks, review agent and pull request skill shared by the team |
| `.github/` | pull request template and description check |

## Team workflow

Work branch, small commits, review by the `pr-reviewer` agent, push, pull request with a
filled description, approval by another team member, squash merge. Details in
[`CLAUDE.md`](CLAUDE.md).

## Using Claude Code on this repository

- Open Claude Code at the root of this repository and accept the project settings when
  asked: they contain the hooks that apply the team rules.
- Requirements: `python3` and the GitHub CLI `gh`, logged in with `gh auth login`.
