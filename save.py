"""One command to save your work to GitHub.

Usage (from the project folder, in the VS Code terminal):
    python save.py "P03 cleaning: split sections"

It runs: git add -A, git commit -m "<message>", git push.
Works the same on Windows, Mac and Linux.
"""
import subprocess
import sys


def run(*cmd: str) -> subprocess.CompletedProcess:
    print("$", " ".join(cmd))
    return subprocess.run(cmd, text=True, capture_output=True)


def main() -> int:
    if len(sys.argv) < 2:
        print('Give a message, for example: python save.py "P03 cleaning: split sections"')
        return 1
    message = " ".join(sys.argv[1:])

    run("git", "add", "-A")
    commit = run("git", "commit", "-m", message)
    print(commit.stdout.strip() or commit.stderr.strip())
    if commit.returncode != 0 and "nothing to commit" not in (commit.stdout + commit.stderr):
        return commit.returncode

    push = run("git", "push")
    if push.returncode != 0 and "no upstream" in push.stderr.lower():
        # first push of a new branch
        push = run("git", "push", "-u", "origin", "HEAD")
    print(push.stdout.strip() or push.stderr.strip())
    if push.returncode == 0:
        print("Saved to GitHub.")
    return push.returncode


if __name__ == "__main__":
    sys.exit(main())
