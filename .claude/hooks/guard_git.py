#!/usr/bin/env python3
"""PreToolUse hook for Bash commands: enforces the git rules of CLAUDE.md.

Inside this repository:
- branch names must follow <type>/<short-description>;
- no commit on main;
- no push to main, no force push, and no push of a commit without a passing
  review stamp written by the pr-reviewer agent;
- Claude never merges, closes or approves a pull request;
- only the pr-reviewer agent may write the review stamp.

Reads the hook input (JSON) on stdin. Prints a "deny" decision when a rule is
broken and nothing otherwise, so the command goes through the normal
permission flow.

The hook runs before the whole Bash command, so the repository state it reads
is the state before the first chained command. Chained commands are therefore
followed in order: a commit after a branch switch is checked against the new
branch, and a push after a command that moves commits or branches (commit,
switch, reset...) is refused, since what it would send cannot be checked.
Shell redirections (2>&1, > file) are ignored when reading arguments.
"""
import json
import os
import re
import shlex
import subprocess
import sys

BRANCH_TYPES = ("feat", "fix", "exp", "data", "eval", "docs", "report", "refactor", "chore")
BRANCH_RE = re.compile(r"^(?:%s)/[a-z0-9]+(?:[.-][a-z0-9]+)*$" % "|".join(BRANCH_TYPES))
BRANCH_HELP = (
    "Branch names must be <type>/<short-description>, lowercase words separated by hyphens. "
    "Types: " + ", ".join(BRANCH_TYPES) + ". "
    "Examples: feat/cot-baseline, exp/pot-vs-sql-qwen2.5, fix/table-parsing."
)
PROTECTED = {"main", "master"}
REVIEWER = "pr-reviewer"
STAMP_NAME = "claude-review-stamp.json"

SEPARATOR_CHARS = set("();|&\n")
REDIRECT_CHARS = set("<>&|")
FD_RE = re.compile(r"(^|[\s;&|()])\d+(?=[<>])")
MOVING = {"commit", "merge", "rebase", "cherry-pick", "revert", "pull", "am", "reset", "update-ref"}
WRAPPERS = {"command", "env", "nohup", "time", "sudo", "exec"}
SHELLS = {"bash", "sh", "zsh"}
GIT_GLOBAL_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
PUSH_OPTS_WITH_VALUE = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}
HEREDOC_RE = re.compile(
    r"(?P<op><<-?[ \t]*(?P<q>['\"]?)(?P<tag>[A-Za-z_][A-Za-z0-9_]*)(?P=q))(?P<rest>[^\n]*)\n"
    r"(?:.*?\n)?[ \t]*(?P=tag)[ \t]*(?=\n|$)",
    re.S,
)
RISKY_RE = re.compile(
    r"\bgit\b[^\n]*\b(?:commit|push|switch|checkout|branch)\b|\bgh\b[^\n]*\bpr\b|review_stamp\.py"
)


class Denied(Exception):
    pass


def git(repo, *args):
    result = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def strip_heredocs(command):
    return HEREDOC_RE.sub(lambda m: "<<HEREDOC" + m.group("rest"), command)


def is_redirect(token):
    return set(token) <= REDIRECT_CHARS and ("<" in token or ">" in token)


def split_segments(command):
    lexer = shlex.shlex(FD_RE.sub(r"\1", command), posix=True, punctuation_chars="();<>|&\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    segments, current, skip_target = [], [], False
    for token in lexer:
        if token and set(token) <= SEPARATOR_CHARS:
            if current:
                segments.append(current)
            current, skip_target = [], False
        elif skip_target:
            skip_target = False
        elif is_redirect(token):
            skip_target = True
        else:
            current.append(token)
    if current:
        segments.append(current)
    return segments


def strip_prefix(tokens):
    i = 0
    while i < len(tokens) and (tokens[i] in WRAPPERS or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i])):
        i += 1
    return tokens[i:]


def cd_target(tokens, cwd):
    target = tokens[1] if len(tokens) > 1 else "~"
    return os.path.normpath(os.path.join(cwd, os.path.expanduser(target)))


def parse_git(args, cwd):
    repo, i = cwd, 0
    while i < len(args) and args[i].startswith("-"):
        if args[i] in GIT_GLOBAL_WITH_VALUE:
            if args[i] == "-C" and i + 1 < len(args):
                repo = os.path.normpath(os.path.join(repo, os.path.expanduser(args[i + 1])))
            i += 2
        else:
            i += 1
    if i >= len(args):
        return repo, None, []
    return repo, args[i], args[i + 1:]


def in_project(repo, project):
    top = git(repo, "rev-parse", "--show-toplevel")
    return top is not None and os.path.realpath(top) == os.path.realpath(project)


def current_branch(repo):
    return git(repo, "symbolic-ref", "--short", "-q", "HEAD")


def new_branch_name(sub, rest):
    if sub == "switch":
        for i, arg in enumerate(rest):
            if arg in ("-c", "-C", "--create", "--force-create") and i + 1 < len(rest):
                return rest[i + 1]
            if arg.startswith(("--create=", "--force-create=")):
                return arg.split("=", 1)[1]
        return None
    if sub == "checkout":
        for i, arg in enumerate(rest):
            if arg in ("-b", "-B", "--orphan") and i + 1 < len(rest):
                return rest[i + 1]
        return None
    flags = [a.split("=", 1)[0] for a in rest if a.startswith("-")]
    positionals = [a for a in rest if not a.startswith("-")]
    if any(f in ("-m", "-M", "--move", "-c", "-C", "--copy") for f in flags):
        return positionals[-1] if positionals else None
    non_creating = {
        "-d", "-D", "--delete", "-l", "--list", "-a", "--all", "-r", "--remotes", "-v", "-vv",
        "--verbose", "--show-current", "--contains", "--no-contains", "--merged", "--no-merged",
        "-u", "--set-upstream-to", "--unset-upstream", "--edit-description", "--points-at",
        "--sort", "--format", "--column", "--no-column",
    }
    if any(f in non_creating for f in flags):
        return None
    return positionals[0] if positionals else None


def switch_target(repo, sub, rest):
    """Returns (switches, branch): whether the command changes the checked-out
    branch, and the branch it lands on (None when it cannot be told)."""
    name = new_branch_name(sub, rest)
    if name is not None:
        return True, name
    if "-" in rest:
        return True, None
    positionals = [a for a in rest if not a.startswith("-")]
    if sub == "switch":
        if any(a in ("-d", "--detach", "-t", "--track") or a.startswith("--track=") for a in rest):
            return True, None
        return True, positionals[0] if positionals else None
    if "--" in rest or len(positionals) != 1:
        return False, None
    if git(repo, "rev-parse", "--verify", "-q", "refs/heads/" + positionals[0]) is not None:
        return True, positionals[0]
    return True, None


def check_commit(repo, state):
    if state["switched"]:
        branch = state["branch"]
        if branch is None:
            raise Denied(
                "This command changes branch before committing, and the guard cannot tell which "
                "branch the commit would land on. Run the switch and the commit as separate commands."
            )
    else:
        branch = current_branch(repo)
    if branch is None:
        raise Denied("No branch is checked out (detached HEAD). Create a work branch before committing. " + BRANCH_HELP)
    if branch in PROTECTED:
        raise Denied(
            f"Never commit on {branch}: create a work branch first "
            "(git switch -c <type>/<short-description>). " + BRANCH_HELP
        )


def check_stamp(repo, source):
    sha = git(repo, "rev-parse", "--verify", "-q", source + "^{commit}")
    if sha is None:
        raise Denied(f"Cannot resolve '{source}' to a commit: push an existing work branch.")
    stamp = {}
    try:
        with open(os.path.join(git(repo, "rev-parse", "--absolute-git-dir"), STAMP_NAME)) as f:
            stamp = json.load(f)
    except (OSError, ValueError, TypeError):
        pass
    if stamp.get("commit") != sha:
        last = (stamp.get("commit") or "none")[:7]
        raise Denied(
            f"Review required before push: commit {sha[:7]} has not been reviewed "
            f"(last reviewed commit: {last}). Ask the pr-reviewer agent to review this branch, "
            "fix any blocking finding, commit, then push again."
        )
    if stamp.get("verdict") != "pass":
        raise Denied(
            f"The review of commit {sha[:7]} found blocking problems: {stamp.get('summary', '')}. "
            "Fix them, commit, ask the pr-reviewer agent for a new review, then push."
        )


def check_push(repo, rest):
    flags, positionals, i = [], [], 0
    while i < len(rest):
        arg = rest[i]
        if arg in PUSH_OPTS_WITH_VALUE:
            i += 2
            continue
        (flags if arg.startswith("-") else positionals).append(arg)
        i += 1
    names = [f.split("=", 1)[0] for f in flags]
    if any(n in ("-f", "--force", "--force-with-lease", "--force-if-includes") for n in names) or any(
        p.startswith("+") for p in positionals[1:]
    ):
        raise Denied("Force push is not allowed in this repository.")
    if any(n in ("--all", "--mirror", "--branches") for n in names):
        raise Denied("Push one work branch at a time (git push -u origin <branch>), never --all or --mirror.")
    branch = current_branch(repo)
    deleting = any(n in ("-d", "--delete") for n in names)
    refspecs = positionals[1:]
    sources, targets = [], []
    if not refspecs:
        sources, targets = ["HEAD"], [branch]
    for spec in refspecs:
        if deleting:
            targets.append(spec)
            continue
        src, sep, dst = spec.partition(":")
        if not sep:
            dst = branch if src == "HEAD" else src
        if src:
            sources.append(src)
        targets.append(dst)
    for target in targets:
        name = target[len("refs/heads/"):] if target and target.startswith("refs/heads/") else target
        if name is None and branch is None:
            raise Denied("No branch is checked out (detached HEAD): push from a work branch.")
        if name in PROTECTED:
            raise Denied("Never push to main: push your work branch and open a pull request.")
    if not deleting:
        for source in sources:
            check_stamp(repo, source)


def check_git(args, cwd, project, state):
    repo, sub, rest = parse_git(args, cwd)
    if sub is None or not in_project(repo, project):
        return
    if sub == "commit":
        check_commit(repo, state)
    elif sub == "push":
        if state["moved"]:
            raise Denied(
                "Run git push as a separate command. An earlier part of this command changes the "
                "commits or the checked-out branch (commit, switch, reset...), so the guard cannot "
                "check what this push would send."
            )
        check_push(repo, rest)
    elif sub in ("switch", "checkout", "branch"):
        name = new_branch_name(sub, rest)
        if name is not None and not BRANCH_RE.match(name):
            raise Denied(f"Branch name '{name}' refused. " + BRANCH_HELP)
        if sub == "branch":
            state["moved"] = state["moved"] or name is not None
        else:
            switches, branch = switch_target(repo, sub, rest)
            if switches:
                state.update(moved=True, switched=True, branch=branch)
    if sub in MOVING:
        state["moved"] = True


def check_gh(args):
    if "pr" in args:
        j = args.index("pr")
        action = args[j + 1] if j + 1 < len(args) else ""
        if action in ("merge", "close"):
            raise Denied("Merging and closing pull requests is a human decision: a team member does it on GitHub.")
        if action == "review" and any(a in ("--approve", "-a") for a in args[j + 2:]):
            raise Denied("Approving a pull request is a human decision: another team member does it on GitHub.")
    if args[:1] == ["api"] and any(re.search(r"/pulls/\d+/merge\b", a) for a in args):
        raise Denied("Merging pull requests is a human decision: a team member does it on GitHub.")


def check_stamp_writer(tokens, agent):
    i = next(i for i, t in enumerate(tokens) if t.endswith("review_stamp.py"))
    action = tokens[i + 1] if i + 1 < len(tokens) else ""
    if action in ("pass", "blocking") and agent != REVIEWER:
        raise Denied(
            "Only the pr-reviewer agent can write the review stamp. "
            "Ask the pr-reviewer agent to review the branch instead."
        )


def check_command(command, cwd, project, agent, depth=0, state=None):
    if state is None:
        state = {"moved": False, "switched": False, "branch": None}
    for tokens in split_segments(command):
        tokens = strip_prefix(tokens)
        if not tokens:
            continue
        head = os.path.basename(tokens[0])
        if head == "cd":
            cwd = cd_target(tokens, cwd)
        elif head in SHELLS and "-c" in tokens[1:] and depth < 3:
            i = tokens.index("-c")
            if i + 1 < len(tokens):
                check_command(strip_heredocs(tokens[i + 1]), cwd, project, agent, depth + 1, state)
        elif head == "git":
            check_git(tokens[1:], cwd, project, state)
        elif head == "gh":
            check_gh(tokens[1:])
        if any(t.endswith("review_stamp.py") for t in tokens):
            check_stamp_writer(tokens, agent)


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    if data.get("tool_name") != "Bash":
        return
    command = (data.get("tool_input") or {}).get("command") or ""
    if not re.search(r"\bgit\b|\bgh\b|review_stamp", command):
        return
    cwd = data.get("cwd") or os.getcwd()
    project = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
    agent = data.get("agent_type") or ""
    try:
        try:
            check_command(strip_heredocs(command), cwd, project, agent)
        except ValueError:
            if RISKY_RE.search(command):
                raise Denied(
                    "This command could not be parsed safely. Run git and gh commands as simple "
                    "commands (balanced quotes, no nested scripts)."
                )
    except Denied as denied:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": str(denied),
            }
        }))


if __name__ == "__main__":
    main()
