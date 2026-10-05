"""Simple Command Line Shell with builtins, piping, and redirection."""

import argparse
import os
import shlex
import subprocess
import sys
import tempfile
from typing import List, Optional, Tuple

# ponytail: job control (bg/fg/SIGTSTP) and glob expansions omitted; add when full POSIX shell needed.

HISTORY: List[str] = []


def execute_builtin(args: List[str]) -> Optional[int]:
    cmd = args[0]
    if cmd == "cd":
        target = args[1] if len(args) > 1 else os.path.expanduser("~")
        try:
            os.chdir(target)
            return 0
        except OSError as e:
            print(f"cd: {e}", file=sys.stderr)
            return 1
    elif cmd == "pwd":
        print(os.getcwd())
        return 0
    elif cmd == "exit":
        sys.exit(0)
    elif cmd == "help":
        print("Built-in commands: cd, pwd, history, exit, help, echo")
        print("Supported features: Pipelines (|), Redirection (<, >, >>)")
        return 0
    elif cmd == "history":
        for idx, entry in enumerate(HISTORY, 1):
            print(f"{idx:>4}  {entry}")
        return 0
    elif cmd == "echo":
        print(" ".join(args[1:]))
        return 0
    return None


def parse_redirections(
    tokens: List[str],
) -> Tuple[List[str], Optional[str], Optional[str], bool]:
    """Extracts <, >, >> from token list and returns (cleaned_args, infile, outfile, append_mode)."""
    cleaned: List[str] = []
    infile: Optional[str] = None
    outfile: Optional[str] = None
    append_mode = False
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if token == "<" and i + 1 < len(tokens):
            infile = tokens[i + 1]
            i += 2
        elif token == ">" and i + 1 < len(tokens):
            outfile = tokens[i + 1]
            append_mode = False
            i += 2
        elif token == ">>" and i + 1 < len(tokens):
            outfile = tokens[i + 1]
            append_mode = True
            i += 2
        else:
            cleaned.append(token)
            i += 1
    return cleaned, infile, outfile, append_mode


def run_pipeline(line: str) -> int:
    line = line.strip()
    if not line:
        return 0
    HISTORY.append(line)

    pipe_segments = [seg.strip() for seg in line.split("|")]
    num_cmds = len(pipe_segments)

    # Single builtin command without pipe
    if num_cmds == 1:
        tokens = shlex.split(pipe_segments[0], posix=os.name != "nt")
        args, infile, outfile, append_mode = parse_redirections(tokens)
        if not args:
            return 0

        # If builtin with no redirection, handle in-process
        if (
            args[0] in ("cd", "pwd", "exit", "help", "history")
            and not infile
            and not outfile
        ):
            res = execute_builtin(args)
            return res if res is not None else 0

    # Multi-command pipeline or external command with redirection
    processes = []
    in_fd = None

    for i, seg in enumerate(pipe_segments):
        tokens = shlex.split(seg, posix=os.name != "nt")
        args, infile, outfile, append_mode = parse_redirections(tokens)
        if not args:
            continue

        # Handle input file for the first command
        stdin_target = None
        if i == 0 and infile:
            try:
                stdin_target = open(infile, "rb")
            except OSError as e:
                print(f"shell: {e}", file=sys.stderr)
                return 1
        elif in_fd is not None:
            stdin_target = in_fd

        # Handle output file for the last command
        stdout_target = None
        if i == num_cmds - 1 and outfile:
            mode = "ab" if append_mode else "wb"
            try:
                stdout_target = open(outfile, mode)
            except OSError as e:
                print(f"shell: {e}", file=sys.stderr)
                return 1
        elif i < num_cmds - 1:
            stdout_target = subprocess.PIPE

        # Check if running builtin echo or external command
        if args[0] == "echo":
            # Native subcall fallback for portable execution across OS platforms
            cmd_to_run = [
                sys.executable,
                "-c",
                "import sys; print(' '.join(sys.argv[1:]))",
            ] + args[1:]
        else:
            cmd_to_run = args

        try:
            p = subprocess.Popen(
                cmd_to_run,
                stdin=stdin_target,
                stdout=stdout_target,
                stderr=subprocess.PIPE,
                shell=False,
            )
            processes.append(p)
            if in_fd is not None and in_fd != stdin_target:
                in_fd.close()
            in_fd = p.stdout
        except FileNotFoundError:
            print(f"shell: command not found: {args[0]}", file=sys.stderr)
            return 127
        except Exception as e:
            print(f"shell: {e}", file=sys.stderr)
            return 1

    # Wait for all processes to complete
    ret = 0
    for p in processes:
        stdout_data, stderr_data = p.communicate()
        if stderr_data:
            sys.stderr.write(stderr_data.decode("utf-8", errors="replace"))
        if p.returncode != 0:
            ret = p.returncode

    return ret


def run_tests() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        test_file = os.path.join(tmpdir, "test.txt")

        # Test output redirection
        code = run_pipeline(f"echo hello os world > {test_file}")
        assert code == 0, f"Expected 0 exit, got {code}"
        with open(test_file, "r") as f:
            content = f.read().strip()
        assert content == "hello os world", f"Unexpected content: '{content}'"

        # Test append redirection
        code = run_pipeline(f"echo second line >> {test_file}")
        assert code == 0
        with open(test_file, "r") as f:
            lines = [ln.strip() for ln in f.readlines()]
        assert lines == ["hello os world", "second line"]

        # Test builtins
        curr = os.getcwd()
        run_pipeline(f"cd {tmpdir}")
        assert os.path.realpath(os.getcwd()) == os.path.realpath(tmpdir)
        run_pipeline(f"cd {curr}")

        # Test piping
        pipe_cmd = f'{sys.executable} -c "print(12345)" | {sys.executable} -c "import sys; sys.exit(0 if sys.stdin.read().strip() == \'12345\' else 1)"'
        code = run_pipeline(pipe_cmd)
        assert code == 0, f"Pipe test failed with code {code}"

        # Test history builtin
        assert len(HISTORY) >= 4

    print("[PASS] Command Line Shell tests passed.")


def repl() -> None:
    print("Welcome to MiniShell. Type 'help' or 'exit'.")
    while True:
        try:
            cwd = os.getcwd()
            prompt = f"minishell:{os.path.basename(cwd) or cwd}$ "
            line = input(prompt)
            run_pipeline(line)
        except (EOFError, KeyboardInterrupt):
            print("\nExiting minishell...")
            break


def main() -> None:
    parser = argparse.ArgumentParser(description="Simple CLI Shell")
    parser.add_argument("-c", type=str, help="Execute single command string and exit")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    if args.c:
        sys.exit(run_pipeline(args.c))

    repl()


if __name__ == "__main__":
    main()
