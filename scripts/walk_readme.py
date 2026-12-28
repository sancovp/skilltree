#!/usr/bin/env python3
"""Walk the README as a person with an empty home does: every block to paste, taken out of the page itself, in its order.

    python3 scripts/walk_readme.py [--readme README.md] [--wheel dist/<the wheel>] [--log walk.log]

Each block is pasted whole into an interactive zsh in a new empty home, and what every command answered is written down.
Nothing is typed that the page does not give, so the page and the log cannot differ. The walk passes when each command
ends as the page says, what the page shows of an answer stands in the answer, and Claude Code's check of the packed plugin
passes. The blocks that open a session of Claude Code, which asks a model, are left out, each named in the log.

The home holds what a person has before they begin: `python3`, the Python this runs with, and `claude`, Claude Code, found
on the PATH; the rest is macOS's own. The installs go to PyPI and GitHub. `--wheel` lets pip find a version that is on no
index yet. The home is taken away at the end.
"""
from __future__ import annotations

import argparse
import base64
import fcntl
import os
from pathlib import Path
import pty
import re
import select
import shutil
import signal
import struct
import sys
import tempfile
import termios
import time

BLOCK = re.compile(r"^```(\w*)\n(.*?)^```$", re.S | re.M)
SESSION = re.compile(r"(?:^|[(;&|])\s*claude\b(?!\s+plugin\b)", re.M)      # Claude Code itself: a session with a model
ENDS = {"skilltree cohere ~/my-project": [1, 0]}           # the page: it finds a bare forest, and later a coherent tree
PASSED = "Validation passed"
HOOKS = """TRAPDEBUG() { local ended=$?; (( ${#funcstack} > 1 )) || print -r -- "@@end $ended@@@@run $(print -r -- "$ZSH_DEBUG_CMD" | base64 | tr -d '\\n')@@" }
precmd() { print -r -- "@@end $?@@" }
PS1='@@ready@@'; PS2='@@more@@'; PROMPT_EOL_MARK=''
"""


def blocks(page: str) -> list[tuple[str, str]]:
    """The page's fenced blocks in order: `paste` for one to paste (`bash`, or the Install block, which has no mark), `show`
    for one marked as text. Any other mark is no block of the walk."""
    kinds = {"bash": "paste", "": "paste", "text": "show"}
    return [(kinds[lang], body.rstrip("\n")) for lang, body in BLOCK.findall(page) if lang in kinds]


def plain(raw: bytes) -> str:
    """What a terminal shows of the bytes a command wrote: each sign put where the cursor stands, the cursor moved as the
    bytes say, a sign written over another in its place; colours and every other sign of the terminal's own left out."""
    rows, y, x = [[]], 0, 0
    for move, arg, end, sign in re.findall(r"(\x1b\[([0-9;?<>=]*)[ -/]*([@-~])|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[()].|\x1b.)|(.)",
                                           raw.decode("utf-8", "replace"), re.S):
        n = int(arg) if arg.isdigit() else 1
        if sign == "\n":
            y += 1
        elif sign == "\r":
            x = 0
        elif sign == "\b":
            x = max(0, x - 1)
        elif sign and sign >= " ":
            rows[y] += [" "] * (x + 1 - len(rows[y]))
            rows[y][x] = sign
            x += 1
        elif end in "ABCDG" and end:
            y = max(0, y + {"A": -n, "B": n}.get(end, 0))
            x = n - 1 if end == "G" else max(0, x + {"C": n, "D": -n}.get(end, 0))
        elif end == "K" and arg in ("", "0"):
            del rows[y][x:]
        elif end == "K":
            rows[y] = []
        elif end == "J" and arg in ("", "0"):
            del rows[y][x:], rows[y + 1:]
        rows += [[] for _ in range(y + 1 - len(rows))]
    return "\n".join("".join(r).rstrip() for r in rows)


class Shell:
    """An interactive zsh in a home of its own, given each block as a terminal gives a paste."""

    def __init__(self, home: Path):
        (home / ".zshrc").write_text(HOOKS)
        env = {"HOME": str(home), "CLAUDE_CONFIG_DIR": str(home / ".claude"), "TMPDIR": str(home / "tmp"), "TERM": "xterm-256color",
               "LANG": "en_US.UTF-8", "PATH": f"{home}/bin:/usr/bin:/bin:/usr/sbin:/sbin", "DISABLE_AUTOUPDATER": "1"}
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 200, 0, 0))      # a wide window
            os.chdir(home)
            os.execve("/bin/zsh", ["zsh", "-i"], env)
        self._until_ready(30)

    def _until_ready(self, limit: float) -> bytes:
        raw, end = b"", time.time() + limit
        while time.time() < end:
            if select.select([self.fd], [], [], 0.3)[0]:
                raw += os.read(self.fd, 65536)
                if b"@@more@@" in raw:
                    raise RuntimeError("zsh waits for more: the block opens something it does not close")
            elif b"@@ready@@" in raw.rsplit(b"@@end", 1)[-1]:
                return raw
        raise RuntimeError(f"no answer within {limit:.0f} seconds: {plain(raw)[-400:]}")

    def paste(self, block: str) -> list[tuple[str, str, int]]:
        """Each command of a block pasted whole and entered, as zsh took it: the command, its answer, its exit code."""
        os.write(self.fd, b"\x1b[200~" + block.encode() + b"\x1b[201~")
        time.sleep(0.5)
        os.write(self.fd, b"\r")
        raw, out = self._until_ready(600), []
        for name, answer, code in re.findall(rb"@@run ([A-Za-z0-9+/=]*)@@\r?\n(.*?)@@end (\d+)@@", raw, re.S):
            out.append((base64.b64decode(name).decode().rstrip("\n"), plain(answer).strip("\n"), int(code)))
        return out

    def close(self) -> None:
        os.kill(self.pid, signal.SIGKILL)
        os.waitpid(self.pid, 0)


def walk(page: str, home: Path, say) -> list[str]:
    """Paste every block of the page and say what was answered; what went otherwise than the page says, a line each."""
    wrong, answers, passed, seen = [], "", False, {}
    shell = Shell(home)
    try:
        for kind, body in blocks(page):
            if kind == "show":
                if "<" in body:                         # a form to fill in: it stands for no answer
                    continue
                if body not in answers:
                    wrong.append(f"the page shows an answer no command of the block above it gave:\n{body}")
                continue
            if SESSION.search(body):
                say(f"\n## NOT PASTED, since it opens a session with a model:\n{body}")
                continue
            say(f"\n## PASTED WHOLE:\n{body}\n\n## ANSWERED:")
            try:
                ran = shell.paste(body)
            except RuntimeError as exc:
                return wrong + [f"{exc}\nin the block:\n{body}"]
            if not ran:
                return wrong + [f"zsh ran nothing of the block:\n{body}"]
            answers = "\n".join(a for _, a, _ in ran)
            for command, answer, code in ran:
                say(f"$ {command}\n{answer}\n[exit {code}]" if answer else f"$ {command}\n[exit {code}]")
                n = seen[command] = seen.get(command, 0) + 1
                due = ENDS.get(command, [0])
                if code != due[min(n, len(due)) - 1]:
                    wrong.append(f"`{command}` ended with {code}")
                passed = passed or (command.startswith("claude plugin validate") and PASSED in answer and code == 0)
    finally:
        shell.close()
    if not passed:
        wrong.append(f"no `claude plugin validate` of the page answered {PASSED!r}")
    return wrong


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--readme", type=Path, default=Path(__file__).resolve().parent.parent / "README.md")
    ap.add_argument("--wheel", type=Path, help="a wheel pip may take, for a version that is on no index yet")
    ap.add_argument("--log", type=Path, help="write the walk here as well")
    args = ap.parse_args()
    claude = shutil.which("claude")
    if not claude:
        print("✗ no `claude` on the PATH: the page checks its plugin with Claude Code", file=sys.stderr)
        return 1
    home = Path(tempfile.mkdtemp()).resolve()
    lines: list[str] = []

    def say(text: str) -> None:
        for shown in (str(home), str(home).removeprefix("/private")):
            text = text.replace(shown, "<home>")
        lines.append(text)
        print(text, flush=True)
    try:
        for d in ("bin", "tmp"):
            (home / d).mkdir()
        (home / "bin" / "python3").symlink_to(os.path.realpath(sys.executable))
        (home / "bin" / "claude").symlink_to(os.path.realpath(claude))
        say(f"# {args.readme.name} walked from an empty home, {time.strftime('%Y-%m-%d %H:%M')}")
        if args.wheel:
            (home / ".config" / "pip").mkdir(parents=True)
            (home / "wheels").mkdir()
            shutil.copy2(args.wheel, home / "wheels")
            (home / ".config" / "pip" / "pip.conf").write_text(f"[global]\nfind-links = {home / 'wheels'}\n")
            say(f"pip may take {args.wheel.name} from this disk as well")
        wrong = walk(args.readme.read_text(encoding="utf-8"), home, say)
        say("\n" + ("\n".join(f"✗ {w}" for w in wrong) if wrong else
                    "✓ every block of the page, pasted whole in its order, answered as the page says"))
    finally:
        shutil.rmtree(home, ignore_errors=True)
    if args.log:
        args.log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
