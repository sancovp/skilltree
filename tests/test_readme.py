"""The README's blocks, held without Claude Code or a network: each can be pasted whole into a shell, each file a block needs
is made by the page, and the page's own test (`scripts/walk_readme.py`) sees a page that lacks something."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import re
import shutil
import subprocess

import pytest

HERE = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("walk_readme", HERE / "scripts" / "walk_readme.py")
walker = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(walker)

PAGE = (HERE / "README.md").read_text(encoding="utf-8")
PASTED = [body for kind, body in walker.blocks(PAGE) if kind == "paste"]


def _commands(block: str) -> list[str]:
    """A block's own command lines, the lines of the files it writes left out."""
    return re.sub(r"(<<'EOF')\n.*?\nEOF$", r"\1", block, flags=re.S | re.M).split("\n")


def test_no_command_carries_a_remark_and_no_block_a_name_to_fill_in():
    assert len(PASTED) > 8
    for block in PASTED:
        for line in _commands(block):
            assert "#" not in line, line                  # zsh takes it for a part of the command
            assert not re.search(r"<(?!<)[a-z ]+>|/path/to", line), line


def test_every_block_is_whole_for_the_shell_that_takes_it():
    shells = [sh for sh in ("zsh", "bash") if shutil.which(sh)]
    assert shells
    for block in PASTED:
        for sh in shells:
            assert subprocess.run([sh, "-n"], input=block + "\n", capture_output=True, text=True).stderr == ""


def test_the_page_is_the_designs():
    design = (HERE / "DESIGN.md").read_text(encoding="utf-8")
    first_use = design[design.index("## FIRST USE\n"):design.index("## ITS INTERFACE\n")]
    assert walker.blocks(first_use) == walker.blocks(PAGE)[1:]        # the Install lines are the publisher's entry's


@pytest.mark.skipif(not Path("/bin/zsh").exists(), reason="the walk is a zsh's")
def test_the_walk_sees_what_a_page_lacks(tmp_path):
    def walked(page: str) -> tuple[list[str], str]:
        home = tmp_path / str(len(list(tmp_path.iterdir())))
        for d in ("bin", "tmp"):
            (home / d).mkdir(parents=True)
        claude = home / "bin" / "claude"                  # a stand-in for the check of a plugin
        claude.write_text("#!/bin/sh\necho Validation passed\n")
        claude.chmod(0o755)
        said: list[str] = []
        return walker.walk(page, home, said.append), "\n".join(said)

    check = "```bash\nclaude plugin validate ~/p\n```\n"
    good = ("```bash\ncat > ~/a.txt <<'EOF'\none # two's\nEOF\ncat ~/a.txt\n```\n```text\none # two's\n```\n"
            "```text\nfill in <your folder>\n```\n" + check + "```bash\nclaude --plugin-dir ~/p\n```\n")
    wrong, said = walked(good)
    assert wrong == [] and "NOT PASTED" in said and "[exit 0]" in said
    for session in ("claude", "(cd ~/p && claude)", "claude --plugin-dir ~/p", "claude -p hi"):
        assert walker.SESSION.search(session), session                           # no session is ever opened by a walk
    assert not walker.SESSION.search("claude plugin validate ~/p\ncat ~/.claude/x")
    assert "ended with 1" in walked("```bash\ncat ~/b.txt\n```\n" + check)[0][0]                # a file the page never makes
    assert "ended with 1" in walked("```bash\ncat ~/b.txt\necho one\n```\n" + check)[0][0]      # not the block's last command
    assert "shows an answer" in walked("```bash\necho one\n```\n```text\ntwo\n```\n" + check)[0][0]
    assert "waits for more" in walked("```bash\necho it's\n```\n" + check)[0][0]
    assert "no `claude plugin validate`" in walked("```bash\necho one\n```\n")[0][0]
