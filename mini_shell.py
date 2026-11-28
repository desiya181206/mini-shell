#!/usr/bin/env python3
"""
mini-shell — a tiny Unix-like shell written in Python.
Cross-platform: runs on Windows, Linux, and macOS.

Features:
    - Pipelines:   cat file.txt | grep error | sort
    - Redirection: cmd > file   cmd >> file   cmd < file
    - Built-ins:   cd, pwd, ls, echo, clear, help, exit
"""

import os
import subprocess
import sys
from contextlib import redirect_stdout, nullcontext

PROMPT = "mini-shell> "
BUILTINS = {"cd", "pwd", "ls", "echo", "clear", "help", "exit"}
OPERATORS = {"|", ">", ">>", "<"}

HELP = """mini-shell built-ins:
  cd [dir]     change directory (default: home)
  pwd          print working directory
  ls [dir]     list directory contents
  echo ...     print text
  clear        clear the screen
  help         show this help
  exit         quit the shell

Operators:   |    >    >>    <
External commands run as normal programs (python, cat, grep, ping, ...).
"""


# --------------------------------------------------------------------------
# Tokenizer & parser
# --------------------------------------------------------------------------
def tokenize(line):
    """Split a line into tokens, honoring quotes and keeping | < > >> separate."""
    tokens, buf, quote = [], [], None
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == quote:
                quote = None
            else:
                buf.append(ch)
        elif ch in ("'", '"'):
            quote = ch
        elif ch.isspace():
            if buf:
                tokens.append("".join(buf))
                buf = []
        elif ch in "|<>":
            if buf:
                tokens.append("".join(buf))
                buf = []
            if ch == ">" and i + 1 < len(line) and line[i + 1] == ">":
                tokens.append(">>")
                i += 1
            else:
                tokens.append(ch)
        else:
            buf.append(ch)
        i += 1
    if buf:
        tokens.append("".join(buf))
    return tokens


def new_stage():
    return {"args": [], "stdin": None, "stdout": None, "append": False}


def parse(line):
    tokens = tokenize(line)
    if not tokens:
        return []

    stages = [new_stage()]
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        cur = stages[-1]

        if tok == "|":
            if not cur["args"]:
                raise SyntaxError("syntax error near '|'")
            stages.append(new_stage())

        elif tok in ("<", ">", ">>"):
            i += 1
            if i >= len(tokens) or tokens[i] in OPERATORS:
                raise SyntaxError(f"syntax error near '{tok}'")
            if tok == "<":
                cur["stdin"] = tokens[i]
            else:
                cur["stdout"] = tokens[i]
                cur["append"] = tok == ">>"

        else:
            cur["args"].append(tok)

        i += 1

    if not stages[-1]["args"]:
        raise SyntaxError("syntax error near '|'")

    return stages


# --------------------------------------------------------------------------
# Built-ins (run in-process so `cd` actually changes the shell's cwd)
# --------------------------------------------------------------------------
def run_builtin(stage):
    args = stage["args"]
    name = args[0]

    out_file = None
    if stage["stdout"]:
        try:
            out_file = open(stage["stdout"], "a" if stage["append"] else "w")
        except OSError as e:
            print(f"mini-shell: {stage['stdout']}: {e.strerror}", file=sys.stderr)
            return 1

    ctx = redirect_stdout(out_file) if out_file else nullcontext()

    try:
        with ctx:
            if name == "cd":
                target = args[1] if len(args) > 1 else os.path.expanduser("~")
                target = os.path.expanduser(target)
                try:
                    os.chdir(target)
                except OSError as e:
                    print(f"mini-shell: cd: {target}: {e.strerror}", file=sys.stderr)

            elif name == "pwd":
                print(os.getcwd())

            elif name == "ls":
                path = args[1] if len(args) > 1 else "."
                try:
                    for entry in sorted(os.listdir(path)):
                        print(entry)
                except OSError as e:
                    print(f"mini-shell: ls: {path}: {e.strerror}", file=sys.stderr)

            elif name == "echo":
                print(" ".join(args[1:]))

            elif name == "help":
                print(HELP, end="")

            elif name == "clear":
                print("\033[2J\033[H", end="")

            elif name == "exit":
                return "exit"

    finally:
        if out_file:
            out_file.close()

    return None


# --------------------------------------------------------------------------
# Pipelines & redirection via subprocess
# --------------------------------------------------------------------------
def run_pipeline(stages):
    n = len(stages)

    # Single built-in runs in-process
    if n == 1 and stages[0]["args"][0] in BUILTINS:
        return run_builtin(stages[0])

    procs = []
    prev_stdout = None
    opened_files = []

    try:
        for i, stage in enumerate(stages):
            stdin = prev_stdout
            stdout = subprocess.PIPE if i < n - 1 else None

            if stage["stdin"]:
                f = open(stage["stdin"], "rb")
                opened_files.append(f)
                stdin = f

            if stage["stdout"]:
                mode = "ab" if stage["append"] else "wb"
                f = open(stage["stdout"], mode)
                opened_files.append(f)
                stdout = f

            try:
                p = subprocess.Popen(stage["args"], stdin=stdin, stdout=stdout)
            except FileNotFoundError:
                print(f"mini-shell: {stage['args'][0]}: command not found",
                      file=sys.stderr)
                if prev_stdout:
                    prev_stdout.close()
                for pr in procs:
                    pr.wait()
                return 127

            if prev_stdout is not None:
                prev_stdout.close()
            prev_stdout = p.stdout
            procs.append(p)

        status = 0
        for p in procs:
            status = p.wait()
        return status

    except KeyboardInterrupt:
        for p in procs:
            try:
                p.terminate()
            except OSError:
                pass
        print()
        return 130

    finally:
        for f in opened_files:
            f.close()


# --------------------------------------------------------------------------
# REPL
# --------------------------------------------------------------------------
def main():
    print("mini-shell 0.1 — type 'help' for built-ins, 'exit' to quit.")

    while True:
        try:
            line = input(PROMPT)
        except EOFError:               # Ctrl-D / Ctrl-Z+Enter
            print()
            break
        except KeyboardInterrupt:      # Ctrl-C at prompt
            print()
            continue

        if not line.strip() or line.strip().startswith("#"):
            continue

        try:
            stages = parse(line)
        except SyntaxError as e:
            print(f"mini-shell: {e}", file=sys.stderr)
            continue

        try:
            result = run_pipeline(stages)
        except KeyboardInterrupt:
            print()
            continue

        if result == "exit":
            break


if __name__ == "__main__":
    main()