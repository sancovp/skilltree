"""The `search` arm — coordinate-scoped lexical search over the skill corpus.

v1 (chosen on the evidence of short, keyword-dense skill docs): SQLite **FTS5 / BM25** over
the skill files, with **coordinate-scoped subtree filtering** — rank within any
coord-rooted region of the tree (`scope_coord="0.1"` → only `0.1` and its
descendants). For a small corpus of short, keyword-dense skill docs, BM25 is
enough; the differentiated capability is the subtree scoping (the coordinate is
the address AND the search scope).

A dense/vector layer fused via RRF is a LATER, evidence-driven upgrade — add it
only when logged BM25 misses are semantic (synonym/paraphrase), not lexical.
Search here is lookup; composing skills into chains is another tool's work.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from .materialize import _read_scalar
from .model import parse_identity, parse_version
from .position import is_map_dir

_FTS_TERMS = re.compile(r"\w+")
DEFAULT_EXTS = (".md", ".txt", ".mdx", ".rst")     # folder-mode (foldersearch) corpus


def _title(text: str, fallback: str) -> str:
    """First real heading/line of a doc — the title for a non-SKILL.md file (folder mode)."""
    for line in text.splitlines():
        s = line.strip()
        if s and not s.startswith("---"):
            return s.lstrip("# ").strip()[:120]
    return fallback


def _corpus(root: Path, exts: "tuple[str, ...] | None"):
    """The files to index. `exts=None` → SKILL.md only (tree mode, the default). `exts` given →
    every text file with a matching extension (folder mode), skipping hidden files and folders below the root."""
    if exts is None:
        yield from (p for p in root.rglob("SKILL.md") if not is_map_dir(p.parent))   # a node's map is no skill
    else:
        for p in root.rglob("*"):
            if (p.is_file() and p.suffix.lower() in exts and not is_map_dir(p.parent)
                    and not any(part.startswith(".") for part in p.relative_to(root).parts)):
                yield p


def _read_skill(md: Path, facet_field: str | None = None) -> tuple[str, str, str, str, str, int]:
    txt = md.read_text(encoding="utf-8", errors="replace")
    nm = re.search(r"^\s*name:\s*(.+?)\s*$", txt, re.M)
    ds = re.search(r"^\s*description:\s*(.+?)\s*$", txt, re.M)
    fv = re.search(rf"^\s*{re.escape(facet_field)}:\s*(.+?)\s*$", txt, re.M) if facet_field else None
    vs = re.search(r"^\s*version:\s*(\d+)", txt, re.M)
    name = _read_scalar(nm.group(1)) if nm else _title(txt, md.stem)
    desc = _read_scalar(ds.group(1)) if ds else ""      # a quoted YAML scalar read back as its text
    facet_value = fv.group(1).strip() if fv else ""
    version = int(vs.group(1)) if vs else 1
    body = txt.split("---", 2)[-1].strip() if txt.lstrip().startswith("---") else txt.strip()
    coord_or_none, _ = parse_identity(name)
    coord = coord_or_none or ""
    return coord, name, desc, body, facet_value, version


def _logical(name: str) -> str:
    """The identity every version of a skill shares: its name with any `-v<N>` version suffix removed, its coordinate
    kept, so two skills of one name in different branches stay apart."""
    return parse_version(name)[0]


def build_index(root_dir: str | Path, db_path: str = ":memory:",
                tagger=None, *, exts: "tuple[str, ...] | None" = None,
                facet_field: str | None = None) -> sqlite3.Connection:
    """Index a corpus under `root_dir` into ONE FTS5/BM25 table. Returns the connection.

    Two corpus modes, ONE engine:
      - `exts=None` (default) → **tree mode**: index every `SKILL.md` (the skilltree/skillmap
        corpus; coordinates come from each skill's `<coord>-<name>` frontmatter).
      - `exts=(...)`           → **folder mode**: index every text file with a matching extension
        (any folder; a file with no `<coord>-<name>` name has coord "").

    The `--scope` filter in `search()` is the only difference between the two: it restricts to a
    coordinate subtree when coordinates are present, and is simply unused on a plain folder.

    A facet (optional): a caller passes `tagger` — anything with `code_tags(text) -> list[str]` — and
    `facet_field`, the frontmatter field it reads. Each file's value of that field is turned into
    tags (indexed, so a search can filter by one) and kept as `facet_value` for display. With
    neither, no field is read and no facet exists. SkillTree ships no tagger.
    """
    con = sqlite3.connect(db_path)
    con.execute("CREATE VIRTUAL TABLE skills USING fts5(name, description, body, tags, "
                "coord UNINDEXED, path UNINDEXED, facet_value UNINDEXED, version UNINDEXED)")
    rows = []
    for md in _corpus(Path(root_dir), exts):
        coord, name, desc, body, facet_value, version = _read_skill(md, facet_field)
        tags = " ".join(tagger.code_tags(facet_value)) if (tagger and facet_value) else ""
        rows.append((name, desc, body, tags, coord, str(md), facet_value, version))
    con.executemany("INSERT INTO skills(name, description, body, tags, coord, path, facet_value, version) "
                    "VALUES (?,?,?,?,?,?,?,?)", rows)
    con.commit()
    return con


def _fts_query(q: str) -> str:
    """The query's words as quoted FTS5 terms joined as alternatives, so an operator word (`NOT`, `AND`, `OR`,
    `NEAR`) is searched as a word and no punctuation reaches FTS5's grammar; empty when the query has no word."""
    return " OR ".join(f'"{t}"' for t in _FTS_TERMS.findall(q))


def search(con: sqlite3.Connection, query: str, *, scope_coord: str | None = None,
           facet: str | None = None, tagger=None, limit: int = 10,
           newest_only: bool = True) -> list[dict]:
    """BM25-ranked search, optionally scoped to a coordinate subtree and/or kept to one facet
    (`facet`: a tag, or a value the tagger's `tag_for` turns into its tag).
    By default it answers with the **newest `version` of each skill** — older versions stay on disk and
    are reached by their identities; `newest_only=False` answers every version."""
    match = _fts_query(query)
    if not match:                          # a query with no word finds nothing
        return []
    sql = ("SELECT name, coord, description, path, facet_value, version, bm25(skills) AS score "
           "FROM skills WHERE skills MATCH ?")
    params: list = [match]
    if scope_coord:
        sql += " AND (coord = ? OR coord LIKE ?)"
        params += [scope_coord, f"{scope_coord}.%"]
    if facet:
        tag = (tagger.tag_for(facet) if tagger is not None and hasattr(tagger, "tag_for") else None) or facet
        if not re.search(r"\w", tag):       # a facet with no word in it names no tag
            return []
        sql += " AND tags MATCH ?"
        params.append('"' + tag.replace('"', '""') + '"')
    sql += " ORDER BY score"               # bm25(): lower = better
    hits = [{"name": r[0], "coord": r[1], "description": r[2], "path": r[3], "facet_value": r[4],
             "version": int(r[5]) if str(r[5]).isdigit() else 1, "score": r[6]}
            for r in con.execute(sql, params)]
    if newest_only:
        # only an identity that carries `-v<N>` is a version; every other hit stands as it is
        kept: list[dict] = []
        best: dict[str, tuple[int, dict]] = {}
        for h in hits:
            number = parse_version(h["name"])[1]
            if number is None:
                kept.append(h)
                continue
            k = _logical(h["name"])
            if k not in best or number > best[k][0]:
                best[k] = (number, h)
        hits = sorted(kept + [h for _, h in best.values()], key=lambda h: h["score"])
    return hits[:limit]


def search_tree(root_dir: str | Path, query: str, *, scope_coord: str | None = None,
                facet: str | None = None, tagger=None, facet_field: str | None = None,
                limit: int = 10, newest_only: bool = True) -> list[dict]:
    """Convenience: index a SKILL.md tree and search it in one call."""
    return search(build_index(root_dir, tagger=tagger, facet_field=facet_field), query,
                  scope_coord=scope_coord, facet=facet, tagger=tagger, limit=limit,
                  newest_only=newest_only)


def search_folder(folder: str | Path, query: str, *, scope_coord: str | None = None,
                  exts: "tuple[str, ...] | None" = DEFAULT_EXTS, limit: int = 10,
                  newest_only: bool = True) -> list[dict]:
    """Convenience: index ANY folder's text files and
    BM25-search them in one call. `scope_coord` restricts to a coordinate subtree when the folder
    carries skilltree coordinates; on a plain folder it is simply coordinate-free search."""
    return search(build_index(folder, exts=exts), query, scope_coord=scope_coord, limit=limit,
                  newest_only=newest_only)
