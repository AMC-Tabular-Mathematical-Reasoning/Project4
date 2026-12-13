#!/usr/bin/env python3
"""Writes or shows the review stamp that guard_git.py checks before a push.

Usage, from the repository root:
  python3 .claude/hooks/review_stamp.py pass "one-line summary"
  python3 .claude/hooks/review_stamp.py blocking "one-line summary"
  python3 .claude/hooks/review_stamp.py show

The stamp lives in .git/ (never committed) and records which commit was
reviewed and the verdict. guard_git.py only lets the pr-reviewer agent write it.
"""
import datetime
import json
import os
import subprocess
import sys

STAMP_NAME = "claude-review-stamp.json"


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("pass", "blocking", "show"):
        sys.exit(__doc__)
    path = os.path.join(git("rev-parse", "--absolute-git-dir"), STAMP_NAME)
    head = git("rev-parse", "HEAD")

    if sys.argv[1] == "show":
        try:
            with open(path) as f:
                stamp = json.load(f)
        except (OSError, ValueError):
            print("No review stamp yet.")
            return
        state = "current commit" if stamp.get("commit") == head else "an older commit (review again before pushing)"
        print(f"Last review: {stamp.get('verdict')} on {stamp.get('commit', '')[:7]}, {state}.")
        print(f"Date: {stamp.get('date')}. Summary: {stamp.get('summary')}")
        return

    if git("status", "--porcelain", "--untracked-files=no"):
        sys.exit("Tracked files have uncommitted changes: commit them first, the stamp must match what is pushed.")
    stamp = {
        "commit": head,
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "verdict": sys.argv[1],
        "summary": " ".join(sys.argv[2:]),
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    with open(path, "w") as f:
        json.dump(stamp, f, indent=2)
    print(f"Review stamp written: {stamp['verdict']} on {head[:7]} ({stamp['branch']}).")


if __name__ == "__main__":
    main()
