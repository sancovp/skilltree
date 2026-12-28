"""skill.py — a skill folder as one type: read whole, written whole, every field kept.

A skill is a folder holding `SKILL.md`: a frontmatter block of fields between two `---` lines, then a body. `Skill` is
that file as an object. `Skill.read(folder)` is the one reader and `Skill.text()` / `Skill.write(folder)` the one writer,
each the inverse of the other: every field is kept as it was written and in its order — `name`, `description`, the
`version` SkillTree gives a versioned skill, the optional fields Claude Code reads and any field a layer above adds — and
the body is kept as it stands, so a skill read and written again is byte for byte what it was. Setting a field to the
value it already holds changes nothing; setting it to another value writes that one field again, quoted where bare YAML
would misread it. No YAML library is used: a field's value is read as YAML reads a scalar (plain, quoted, a block
scalar, or a plain scalar folded over several lines), and a field holding a list or a mapping is carried line for line.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

SKILL_FILE = "SKILL.md"

# a field starts a line at its first column: `<key>:` then its value
_KEY = re.compile(r"([A-Za-z0-9_][\w.-]*)[ \t]*:(.*)\Z", re.S)
_BLOCK = re.compile(r"([|>])([+-]?)[1-9]?([+-]?)\Z")
_INT = re.compile(r"\d+\Z")


# a bare value some YAML reader takes for a truth value, nothing, a number or a date
_NOT_TEXT = re.compile(r"(?i:y|n|yes|no|on|off|true|false|null|~|[-+]?(\d[\d_,]*(\.[\d_]*)?|\.\d[\d_]*)(e[-+]?\d+)?|0x[\da-f_]+|0o?[0-7_]+"
                       r"|0b[01_]+|[-+]?\d+(:[0-5]?\d)+(\.\d*)?|[-+]?\.inf|\.nan|\d{4}-\d\d?-\d\d?([t ].*)?)\Z")


def _yaml_scalar(v: str) -> str:
    """A frontmatter value as it is written: quoted (a JSON string, which is a YAML double-quoted scalar) where any YAML
    reader would take the bare value for something else — a list or a mapping, a comment, a number, a truth value, a date —
    one opening with `[` because it carries a coordinate and one holding `: ` or ` #` among them."""
    if (re.match(r"[\[\]\{\},&*!|>%@`'\"#]|[-?:]( |\Z)|---|\.\.\.", v) or re.search(r":(\s|\Z)|\s#", v)
            or v in ("=", "<<") or _NOT_TEXT.match(v) or v != v.strip() or any(not c.isprintable() for c in v)):
        # a sign past U+FFFF as itself: JSON's two halves for it are two broken signs to a YAML reader
        return '"' + "".join(c if ord(c) > 0xFFFF else json.dumps(c)[1:-1] for c in v) + '"'
    return v


_ESCAPES = {"0": "\0", "a": "\a", "b": "\b", "t": "\t", "\t": "\t", "n": "\n", "v": "\v", "f": "\f", "r": "\r",
            "e": "\x1b", " ": " ", '"': '"', "/": "/", "\\": "\\", "N": "\x85", "_": "\xa0", "L": "\u2028",
            "P": "\u2029"}
_HEX = {"x": 2, "u": 4, "U": 8}


def _unescape(s: str) -> str:
    """A double-quoted scalar's text with YAML's escapes decoded — every escape JSON has and the ones only YAML has
    (`\\ ` an escaped space, `\\x`, `\\U`, `\\e`, `\\N`, `\\_`); a backslash before anything else (another author's
    `C:\\Users`) is kept as written; a surrogate pair written as two `\\u` escapes becomes its one character."""
    out, i = [], 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            nxt = s[i + 1]
            if nxt in _ESCAPES:
                out.append(_ESCAPES[nxt])
                i += 2
                continue
            width = _HEX.get(nxt)
            digits = s[i + 2:i + 2 + width] if width else ""
            if width and len(digits) == width and all(c in "0123456789abcdefABCDEF" for c in digits) \
                    and int(digits, 16) <= 0x10FFFF:
                out.append(chr(int(digits, 16)))
                i += 2 + width
                continue
        out.append(s[i])
        i += 1
    text = "".join(out)
    try:
        return text.encode("utf-16", "surrogatepass").decode("utf-16")
    except UnicodeError:
        return text


def _read_scalar(v: str) -> str:
    """A one-line frontmatter value read back as its text: a double-quoted scalar with its escapes decoded as YAML
    decodes them (the JSON escapes `_yaml_scalar` writes among them); a single-quoted one with its doubled quotes undone;
    anything else as it stands."""
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == '"':
        return _unescape(v[1:-1])
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def _fold_double(lines: list[str]) -> str:
    """A double-quoted scalar written over several lines, folded as YAML folds it: a line ending in an unescaped
    backslash joins the next with nothing between them, an empty line is a line break, any other line break a space;
    each continuation line's leading whitespace dropped."""
    text = lines[0].rstrip()
    for line in lines[1:]:
        stripped = line.strip()
        trailing = len(text) - len(text.rstrip("\\"))
        if trailing % 2:                           # an escaped line break: joined with nothing
            text = text[:-1] + line.lstrip().rstrip()
        elif not stripped:
            text += "\n"
        else:
            text += ("" if text.endswith("\n") else " ") + stripped
    return text


def _line(text: str) -> str:
    """A line without its line ending."""
    return text.rstrip("\r\n")


def _remarks(raw: str) -> tuple[str, str]:
    """The remarks in a one-value field as written: the one after its value on the first line, with the spaces before it, and
    the lines of remark beneath it."""
    value = raw.partition(":")[2]
    quoted = re.match(r"""\s*(?:"(?:\\.|[^"\\])*"|'(?:''|[^'])*')""", value, re.S)      # over several lines too
    first, *rest = (value[quoted.end():] if quoted else value).splitlines() or [""]
    found = re.search(r"\s+#.*$", first)
    block = value.strip()[:1] in ("|", ">")               # an indented `#` is text there
    beneath = [ln for ln in rest if (ln if block else ln.lstrip()).startswith("#")]
    return found[0] if found else "", "".join(f"{ln}\n" for ln in beneath)


class _Field:
    """One field of the frontmatter as written: its key (None for a line that is no field — a comment, or a line
    before the first key) and its lines, line endings included."""

    __slots__ = ("key", "raw")

    def __init__(self, key: str | None, raw: str):
        self.key = key
        self.raw = raw

    def value(self) -> str | None:
        """The field's value as YAML reads a scalar; None for a list or a mapping (carried, not read)."""
        lines = self.raw.splitlines()
        rest = _KEY.match(lines[0]).group(2).strip()
        more = lines[1:]
        block = _BLOCK.match(rest)
        if block:
            return _block_value(block, more)
        if rest.startswith('"') and more:          # a double-quoted scalar over several lines: '#' is text inside it
            folded = _fold_double([rest] + more)
            if len(folded) >= 2 and folded.endswith('"'):
                return _unescape(folded[1:-1])
        filled = [m.strip() for m in more if m.strip() and not m.strip().startswith("#")]
        if not rest:
            if not filled:
                return ""
            if all(m.startswith("- ") or m == "-" or _KEY.match(m) for m in filled):
                return None
            return " ".join(filled)
        return _read_scalar(" ".join([rest] + filled))


def _block_value(block: re.Match, more: list[str]) -> str:
    """A block scalar (`|` keeps its lines, `>` folds them) read from its indented lines, chomped as its indicator says."""
    style, chomp = block.group(1), block.group(2) or block.group(3)
    filled = [m for m in more if m.strip()]
    indent = min((len(m) - len(m.lstrip(" ")) for m in filled), default=0)
    lines = [m[indent:] if m.strip() else "" for m in more]
    while lines and not lines[-1]:
        lines.pop()
    if style == "|":
        text = "\n".join(lines)
    else:
        text, gap = "", False
        for ln in lines:
            if not ln:
                text += "\n"
                gap = True
            else:
                text += ("" if not text or gap else " ") + ln
                gap = False
    if chomp == "-" or not text:
        return text
    return text + "\n"


class Skill:
    """One skill folder, read and written whole.

    `name`, `description` and `version` (an integer, the version SkillTree gives a versioned skill) are read from the
    frontmatter and may be set; `get`, `set` and `keys` reach every other field; `body` is the text after the
    frontmatter exactly as it stands, `content` the same text with its surrounding blank lines left out; `problems()`
    says what keeps the skill from loading."""

    def __init__(self, *, folder: str | Path | None = None, head: str = "", fields: list[_Field] | None = None,
                 close: str = "", body: str = "", loose: dict[str, str] | None = None, unclosed: bool = False):
        self.folder = Path(folder) if folder is not None else None
        self._head = head                  # the opening `---` line ("" when the file has no frontmatter)
        self._fields = list(fields or [])
        self._close = close                # the closing `---` line
        self._loose = dict(loose or {})    # `name` and `description` read from a file with no frontmatter, when asked for
        self._unclosed = unclosed          # the file opens a frontmatter and never closes it
        self.body = body

    # ── reading and writing ──────────────────────────────────────────────────
    @classmethod
    def parse(cls, text: str, folder: str | Path | None = None, *, headerless: bool = False) -> "Skill":
        """A skill from the text of its `SKILL.md`. With `headerless`, a file with no `---` line at its start gives the
        `name:` and `description:` lines it holds as its name and description, for a program that reads such files as
        skills; its text stays all body, so it is written back as it was."""
        lines = text.splitlines(keepends=True)
        start = 1 if lines and _line(lines[0]).lstrip("\ufeff") == "---" else 0
        end = next((i for i in range(1, len(lines)) if _line(lines[i]) == "---"), None) if start else None
        if end is None:                   # no frontmatter, or one never closed: the whole text is the body
            loose = {}
            for m in (_KEY.match(_line(ln)) for ln in (lines if headerless and not start else [])):
                if m and m.group(1) in ("name", "description") and m.group(2).strip():
                    loose.setdefault(m.group(1), _read_scalar(m.group(2)))
            return cls(folder=folder, body=text, loose=loose, unclosed=bool(start))
        fields: list[_Field] = []
        for line in lines[1:end]:
            m = None if line[:1] in (" ", "\t", "#") else _KEY.match(_line(line))
            if m:
                fields.append(_Field(m.group(1), line))
            elif fields:
                fields[-1].raw += line
            else:
                fields.append(_Field(None, line))
        return cls(folder=folder, head=lines[0], fields=fields, close=lines[end], body="".join(lines[end + 1:]))

    @classmethod
    def read(cls, folder: str | Path, *, errors: str = "strict", headerless: bool = False) -> "Skill":
        """The skill in `folder`, from its `SKILL.md`; `headerless` as `parse` takes it."""
        path = Path(folder) / SKILL_FILE
        with open(path, encoding="utf-8", errors=errors, newline="") as fh:
            return cls.parse(fh.read(), folder, headerless=headerless)

    @classmethod
    def new(cls, name: str, description: str, content: str = "", *, version: int | None = None,
            folder: str | Path | None = None) -> "Skill":
        """A new skill: its name, its description, `version` when it is versioned, and its content."""
        skill = cls(folder=folder, head="---\n", close="---\n")
        skill.name = name
        skill.description = description
        skill.version = version
        skill.content = content
        return skill

    def text(self) -> str:
        """The `SKILL.md` text: the inverse of `parse`."""
        return self._head + "".join(f.raw for f in self._fields) + self._close + self.body

    def write(self, folder: str | Path | None = None) -> Path:
        """Write the skill's `SKILL.md` into `folder` (its own folder when None), making the folder; returns the file."""
        target = Path(folder) if folder is not None else self.folder
        if target is None:
            raise ValueError("the skill has no folder to be written into")
        target.mkdir(parents=True, exist_ok=True)
        path = target / SKILL_FILE
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(self.text())
        self.folder = target
        return path

    # ── the fields ───────────────────────────────────────────────────────────
    @property
    def has_frontmatter(self) -> bool:
        return bool(self._head)

    def keys(self) -> list[str]:
        """Every field's key, in the order written."""
        return [f.key for f in self._fields if f.key is not None]

    def _field(self, key: str) -> _Field | None:
        return next((f for f in self._fields if f.key == key), None)

    def get(self, key: str, default: str | None = None) -> str | None:
        """A field's value as YAML reads a scalar (`default` when the skill has no such field; None for a field holding
        a list or a mapping)."""
        f = self._field(key)
        return self._loose.get(key, default) if f is None else f.value()

    def raw(self, key: str) -> str | None:
        """A field's lines exactly as written, or None."""
        f = self._field(key)
        return None if f is None else f.raw

    def remarks(self) -> str:
        """Every remark in the head: those that stand in no field, beneath the name or the description, and beside the name
        (one beside a bare description is read as part of it)."""
        out = []
        for f in self._fields:
            if f.key is None:
                out.append(f.raw)
            elif f.key in ("name", "description"):
                beside, beneath = _remarks(f.raw)
                out.append((beside if f.key == "name" else "") + beneath)
        return "".join(out)

    def set(self, key: str, value: str | None, *, after: tuple[str, ...] = ()) -> None:
        """Give a field a value: unchanged when it already holds that value, written again when it holds another, added
        when the skill has none — after the last of the keys in `after` it holds, else at the end — and removed when
        `value` is None."""
        f = self._field(key)
        if value is None:
            self._fields = [g for g in self._fields if g.key != key]
            return
        if not self._head:                # a skill written with no frontmatter gets one
            self._head, self._close = "---\n", "---\n"
        # SkillTree's version is a number, and is written as one
        line = f"{key}: {value if key == 'version' and _INT.match(value) else _yaml_scalar(value)}\n"
        if f is not None:
            if f.value() != value:                        # a remark beneath the name or the description is its author's
                f.raw = line + (_remarks(f.raw)[1] if key in ("name", "description") else "")
            return
        at = len(self._fields)
        keys = [g.key for g in self._fields]
        held = [keys.index(k) for k in after if k in keys]
        if held:
            at = max(held) + 1
        elif key in ("name", "description"):
            at = 0 if key == "name" or "name" not in keys else keys.index("name") + 1
        self._fields.insert(at, _Field(key, line))

    @property
    def name(self) -> str | None:
        value = self.get("name")
        return value.strip() if value else value

    @name.setter
    def name(self, value: str | None) -> None:
        if value is None or self._field("name") is None or value.strip() != self.name:   # a name it holds keeps its lines
            self.set("name", value)

    @property
    def description(self) -> str | None:
        value = self.get("description")
        return value.strip() if value else value

    @description.setter
    def description(self, value: str | None) -> None:
        # compared stripped: a block scalar's last newline is no change
        if value is None or self._field("description") is None or value.strip() != self.description:
            self.set("description", value, after=("name",))

    @property
    def version(self) -> int | None:
        """SkillTree's version of a versioned skill: the field `version` when it holds an integer. A `version` that
        holds anything else — an author's own release number — is another field, carried as it is."""
        value = self.get("version")
        return int(value) if value is not None and _INT.match(value.strip()) else None

    @version.setter
    def version(self, value: int | None) -> None:
        """Set SkillTree's version; a versioned skill's `version` field is SkillTree's. None takes away only SkillTree's
        own integer version, never an author's release number."""
        if value is None:
            if self.version is not None:
                self.set("version", None)
            return
        self.set("version", str(int(value)), after=("name", "description"))

    # ── the body ─────────────────────────────────────────────────────────────
    @property
    def content(self) -> str:
        """The body with its surrounding blank lines left out."""
        return self.body.strip()

    @content.setter
    def content(self, text: str) -> None:
        """Set the body in SkillTree's layout: one blank line after the frontmatter, the text, one final newline."""
        self.body = ("\n" if self._head else "") + text.rstrip() + "\n"

    # ── the gate ─────────────────────────────────────────────────────────────
    def problems(self) -> list[str]:
        """What keeps the skill from loading: a frontmatter opened and never closed, which leaves it with no field at
        all, or no `name`, or no `description`, in its frontmatter."""
        if self._unclosed:
            return ["its frontmatter is opened with `---` and never closed"]
        out = []
        if not self._field("name") or not self.name:
            out.append("no `name` in its frontmatter")
        if not self._field("description") or not self.description:
            out.append("no `description` in its frontmatter")
        return out

    def __repr__(self) -> str:
        return f"Skill(name={self.name!r}, folder={str(self.folder) if self.folder else None!r})"
