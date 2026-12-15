# Team rules for Claude Code

This repository is a 3-person student project on tabular mathematical reasoning (TabMWP).
These rules apply to every Claude Code session opened in this repository, for every team
member. The hooks in `.claude/hooks/` enforce the git rules and GitHub enforces the merge
rules; this file explains them.

Open Claude Code (or VS Code) at the root of this repository, not in a parent folder:
the hooks, the `pr-reviewer` agent, the `/pr-description` skill and this file are only
loaded from the folder where the session starts.

## Workflow at a glance

1. Create a work branch named `<type>/<short-description>`.
2. Work, and commit in small steps.
3. When the work is ready to share, the `pr-reviewer` agent reviews the branch.
4. Push. The `/pr-description` skill then creates the pull request, or updates its
   description if it already exists.
5. Another team member reviews and approves on GitHub, then merges (squash merge).

## Branches

- Never work directly on `main`. Every change goes through a branch and a pull request.
- Branch name format: `<type>/<short-description>`, lowercase, words separated by hyphens
  (dots allowed for versions, e.g. `qwen2.5`).
  - `feat`: new code (model, pipeline, prompt method)
  - `fix`: bug fix
  - `exp`: experiment (a run, a comparison, a sweep)
  - `data`: data loading or processing
  - `eval`: evaluation code or metrics
  - `docs`: README or documentation
  - `report`: report or slides
  - `refactor`: restructuring without behavior change
  - `chore`: tooling, configuration, CI
- Good: `feat/cot-baseline`, `exp/pot-vs-sql-qwen2.5`, `fix/table-parsing`.
  Bad: `test`, `my-branch`, `Feat/CoT`, `maxime-work`.
- When creating a branch, tell the user its name and the type chosen.
- `guard_git.py` refuses any branch name that does not match.

## Commits

- Claude commits on its own initiative at sensible points, and reports each commit in one
  line (short hash and message):
  - a coherent piece of work runs (a function and its check, a script that runs end to end);
  - an experiment is finished and logged in `experiments/`;
  - just before a risky change, so that it can be undone;
  - at the end of a work session, if the code is in a working state.
- Small commits, one idea each. Message: short, imperative, in English, e.g.
  `Add CoT baseline on TabMWP dev split`.
- Never commit on `main` (blocked), never commit broken code, secrets, data or weights.

## Pushes: review first

- Before every push, the `pr-reviewer` agent reviews the commits of the branch and records
  a review stamp on the last commit (in `.git/`, never committed).
- `guard_git.py` blocks the push if the pushed commit has no stamp, or if its review found
  blocking problems. A commit made after the review needs a new review.
- Blocking findings are fixed, committed and reviewed again before the push. Minor findings
  do not block: they go into the "Review notes" section of the pull request description.
- Only the `pr-reviewer` agent can write the stamp (`guard_git.py` checks it).
- Claude pushes on its own once the review passes and the work is worth sharing: a feature
  that works, a finished experiment, or the end of a work session.
- Never push to `main`, never force-push (both blocked).

## Pull requests

- After each push, `after_push.py` asks Claude to run `/pr-description`: it creates the pull
  request with a filled description, or updates the description of the existing one.
- The description follows `.github/pull_request_template.md`. The GitHub Action
  `.github/workflows/pr-description-check.yml` fails if Summary, Changes or How to test is
  empty, and the `main` ruleset requires it to pass before merge.
- Merging, closing and approving pull requests are human decisions: Claude never does them
  (`guard_git.py` blocks `gh pr merge`, `gh pr close` and `gh pr review --approve`).
- The `main` ruleset on GitHub requires a pull request, one approval from another team
  member and a green description check. Merges are squash merges.

## Project plan

- `PLAN.md` holds the research question, the scope, the task list and the open decisions.
  Read it before starting a task, and stay within its scope.
- The pull request that completes a task ticks it in `PLAN.md`; the one that settles an
  open decision writes the decision there with its date.

## Experiments and findings

- Every experiment gets its own file in `experiments/`, named `YYYY-MM-DD-short-name.md`
  (template in `experiments/README.md`), including failed or inconclusive runs. It goes in
  the same pull request as the code that produced it.
- Every model used appears once in the models table of `experiments/README.md`, with its
  exact Hugging Face id and where its weights are. Weights never go into git: fine-tuned
  weights go to the Hugging Face Hub and the table links to them.
- `FINDINGS.md` is curated: only results that are solid and useful for the final
  presentation. A pull request proposes a finding in its "Proposed for FINDINGS.md"
  section; it is added once the team agrees during review.

## Code hygiene

- Never commit API keys or tokens: keep them in a `.env` file, which is gitignored.
- Never commit datasets, model weights or large result files (`data/`, `models/`,
  `checkpoints/` and `outputs/` are gitignored).
- Clear notebook outputs before committing a notebook.
- No Claude attribution in commits or pull requests: no `Co-Authored-By: Claude` line,
  no "Generated with Claude Code" mention.

## Limits

The hooks guard against mistakes, not against someone determined to bypass them (for
example by running git outside Claude Code). They only apply to team members who use
Claude Code; the GitHub ruleset applies to everyone.
