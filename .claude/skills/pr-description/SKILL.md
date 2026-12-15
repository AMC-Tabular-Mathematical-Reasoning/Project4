---
name: pr-description
description: Creates the pull request of the current branch with a filled description, or updates the description if the pull request already exists. Run it after every push of a work branch (the after_push hook asks for it). Never merges, closes or approves.
---

# /pr-description

Writes the pull request title and description from the branch's commits and diff,
following `.github/pull_request_template.md`, then creates or updates the pull request
on GitHub.

## Steps

1. `git rev-parse --abbrev-ref HEAD`. If the branch is `main`, stop: pull requests come
   from work branches.
2. `git fetch origin`, then compare `git rev-parse HEAD` with
   `git rev-parse origin/<branch>`. If they differ, stop and say the branch must be
   reviewed by pr-reviewer and pushed first.
3. Gather the material:
   - `git log --format='%h %s' origin/main..HEAD`
   - `git diff --stat origin/main...HEAD`, then `git diff origin/main...HEAD`
     (file by file if it is large)
   - `.github/pull_request_template.md`
   - new or changed files in `experiments/` and `FINDINGS.md`
   - `python3 .claude/hooks/review_stamp.py show` for the last review (minor findings left)
4. Title: imperative, at most 70 characters, says what the pull request brings
   (`Add CoT baseline on TabMWP dev split`). When updating, keep the existing title unless
   the scope changed.
5. Fill every section of the template and remove its HTML comments:
   - Summary: what and why, in 1 to 3 sentences, for a teammate who did not follow the work.
   - Changes: bullets grouped by theme, not one bullet per commit.
   - How to test: exact commands or notebook, and the expected result.
   - Results: key numbers with a link to the `experiments/` file, or "None".
   - Proposed for FINDINGS.md: a one-sentence claim with its evidence if a result is solid
     and worth presenting, or "None".
   - Review notes: minor findings from pr-reviewer left unfixed and why, or "None".
   - Checklist: tick only what is true.
   Use only facts from the commits, the diff and the files: never invent results or tests
   that were not run. No Claude attribution (no "Generated with Claude Code", no
   Co-Authored-By line).
6. Write the body to `<git dir>/PR_BODY.md`, where `<git dir>` is the output of
   `git rev-parse --absolute-git-dir` (inside `.git/`, so it is never committed).
7. Create or update:
   - if `gh pr view --json number,url` finds a pull request for the branch:
     `gh pr edit <number> --body-file <git dir>/PR_BODY.md` (add `--title` only if the
     scope changed);
   - otherwise: `gh pr create --base main --head <branch> --title "<title>" --body-file <git dir>/PR_BODY.md`.
8. Give the user the pull request URL and title in one or two lines.

Never merge, close or approve a pull request: those are human decisions, and the hooks
block them.
