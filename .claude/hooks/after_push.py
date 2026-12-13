#!/usr/bin/env python3
"""PostToolUse hook for Bash commands: after a successful push of a work branch,
asks Claude to create or update the pull request with the /pr-description skill."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guard_git import (  # noqa: E402
    PROTECTED, cd_target, current_branch, git, in_project, parse_git, split_segments,
    strip_heredocs, strip_prefix,
)


def pushed_repo(command, cwd, project):
    for tokens in split_segments(strip_heredocs(command)):
        tokens = strip_prefix(tokens)
        if not tokens:
            continue
        head = os.path.basename(tokens[0])
        if head == "cd":
            cwd = cd_target(tokens, cwd)
        elif head == "git":
            repo, sub, _ = parse_git(tokens[1:], cwd)
            if sub == "push" and in_project(repo, project):
                return repo
    return None


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    if data.get("tool_name") != "Bash":
        return
    command = (data.get("tool_input") or {}).get("command") or ""
    if "push" not in command:
        return
    cwd = data.get("cwd") or os.getcwd()
    project = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
    try:
        repo = pushed_repo(command, cwd, project)
    except ValueError:
        return
    if repo is None:
        return
    branch = current_branch(repo)
    if branch is None or branch in PROTECTED:
        return
    head = git(repo, "rev-parse", "HEAD")
    remote = git(repo, "rev-parse", "--verify", "-q", f"refs/remotes/origin/{branch}")
    if head is None or head != remote:
        return
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": (
                f"Branch {branch} was pushed (commit {head[:7]}). Team rule: now run the "
                "/pr-description skill to create the pull request of this branch, or to "
                "update its description if it already exists."
            ),
        }
    }))


if __name__ == "__main__":
    main()
