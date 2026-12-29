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

from .model import MASK_FILE, TREE_FILE, folder_identity, parse_identity, parse_version
from .position import is_map_dir
from .skill import Skill
from .wrote import KEPT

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
        yield from (p for p in root.rglob("SKILL.md") if not is_map_dir(p.parent)     # a node's map is no skill,
                    and KEPT not in p.relative_to(root).parts)                         # nor is a copy kept for someone
    else:
        for p in root.rglob("*"):
            if (p.is_file() and p.suffix.lower() in exts and not is_map_dir(p.parent)
                    and not any(part.startswith(".") for part in p.relative_to(root).parts)):
                yield p


def _mask_corpus(root: Path):
    """A mask's corpus: each skill it points at, where it lives, with its node's identity, its coordinate and the
    version the mask keeps it as — `(SKILL.md, identity, coordinate, version or None)`."""
    from .mask import load_mask, pointers
    from .model import skill_name, version_identity
    for node, sdir, version in pointers(load_mask(root)):
        md = sdir / "SKILL.md"
        if md.is_file():
            ident = skill_name(node) if version is None or version == max(node.versions) else \
                version_identity(node, version)
            yield md, ident, node.coord, version


def _read_skill(md: Path, facet_field: str | None = None) -> tuple[str, str, str, str, str, int]:
    """One file of the corpus through the skill type: its name (a page with no frontmatter `name` takes its first
    heading), its description, its body, the facet field's value and SkillTree's version (1 when it has none)."""
    txt = md.read_text(encoding="utf-8", errors="replace")
    skill = Skill.parse(txt, md.parent)
    name = skill.name or _title(txt, md.stem)
    desc = skill.description or ""
    facet_value = (skill.get(facet_field) or "").strip() if facet_field else ""
    version = skill.version or 1
    body = skill.content
    coord_or_none, _ = parse_identity(name)
    coord = coord_or_none or ""
    return coord, name, desc, body, facet_value, version


def _logical(name: str) -> str:
    """The identity every version of a skill shares: its name with any `-v<N>` version suffix removed, its coordinate
    kept, so two skills of one name in different branches stay apart."""
    return parse_version(name)[0]


_TABLE = ("CREATE VIRTUAL TABLE skills USING fts5(name, description, body, tags, "
          "coord UNINDEXED, path UNINDEXED, facet_value UNINDEXED, version UNINDEXED)")


def _index(rows: list[tuple], db_path: str) -> sqlite3.Connection:
    """The one table every corpus is indexed into, holding `rows`."""
    con = sqlite3.connect(db_path)
    con.execute(_TABLE)
    con.executemany("INSERT INTO skills(name, description, body, tags, coord, path, facet_value, version) "
                    "VALUES (?,?,?,?,?,?,?,?)", rows)
    con.commit()
    return con


def _tags(tagger, value: str) -> str:
    return " ".join(tagger.code_tags(value)) if (tagger and value) else ""


def index_texts(pieces, db_path: str = ":memory:", tagger=None) -> sqlite3.Connection:
    """Index pieces of text that are in no folder, into the table `build_index` fills, for `search` to answer from.

    Each piece is a mapping: `name`, what a hit is known by; `text`, what is searched; and, where the caller has them,
    `description`, `path`, and `facet`, the value `tagger` turns into tags as `build_index` turns a file's field. Ask
    `search` for `texts=True` to be given each hit's text back."""
    return _index([(str(p["name"]), p.get("description") or "", p["text"], _tags(tagger, p.get("facet") or ""),
                    parse_identity(str(p["name"]))[0] or "", str(p.get("path") or ""), p.get("facet") or "", 1)
                   for p in pieces], db_path)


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
    rows = []
    root = Path(root_dir)
    if exts is None and (root / MASK_FILE).is_file() and not (root / TREE_FILE).is_file():
        corpus = _mask_corpus(root)               # a mask: the skills it points at, each by its node's identity
    else:
        corpus = ((md, None, None, folder_identity(md.parent)[2] if md.name == "SKILL.md" else None)
                  for md in _corpus(root, exts))
    for md, ident, node_coord, kept_as in corpus:
        coord, name, desc, body, facet_value, version = _read_skill(md, facet_field)
        version = kept_as or version               # the version it is kept as; else what its own field says
        if ident is not None:
            coord, name = node_coord or "", ident
        rows.append((name, desc, body, _tags(tagger, facet_value), coord, str(md), facet_value, version))
    return _index(rows, db_path)


def _fts_query(q: str) -> str:
    """The query's words as quoted FTS5 terms joined as alternatives, so an operator word (`NOT`, `AND`, `OR`,
    `NEAR`) is searched as a word and no punctuation reaches FTS5's grammar; empty when the query has no word."""
    return " OR ".join(f'"{t}"' for t in _FTS_TERMS.findall(q))


def search(con: sqlite3.Connection, query: str | None, *, scope_coord: str | None = None,
           facet: str | None = None, tagger=None, limit: int = 10,
           newest_only: bool = True, texts: bool = False) -> list[dict]:
    """BM25-ranked search, optionally scoped to a coordinate subtree and/or kept to one facet
    (`facet`: a tag, or a value the tagger's `tag_for` turns into its tag).
    By default it answers with the **newest `version` of each skill** — older versions stay on disk and
    are reached by their identities; `newest_only=False` answers every version. A `query` of None with a `facet` asks for
    everything that carries the facet, in the order indexed, each hit's `score` None. `texts` gives each hit its `text`,
    the whole body indexed."""
    alone = query is None and bool(facet)
    match = _fts_query(query or "")
    if not match and not alone:            # a query with no word finds nothing
        return []
    sql = (f"SELECT name, coord, description, path, facet_value, version, {'NULL' if alone else 'bm25(skills)'} AS score, "
           f"{'body' if texts else 'NULL'} FROM skills WHERE {'1' if alone else 'skills MATCH ?'}")
    params: list = [] if alone else [match]
    if scope_coord:
        sql += " AND (coord = ? OR coord LIKE ?)"
        params += [scope_coord, f"{scope_coord}.%"]
    if facet:
        tag = (tagger.tag_for(facet) if tagger is not None and hasattr(tagger, "tag_for") else None) or facet
        if not re.search(r"\w", tag):       # a facet with no word in it names no tag
            return []
        sql += " AND tags MATCH ?"
        params.append('"' + tag.replace('"', '""') + '"')
    sql += " ORDER BY rowid" if alone else " ORDER BY score"               # bm25(): lower = better
    hits = [{"name": r[0], "coord": r[1], "description": r[2], "path": r[3], "facet_value": r[4],
             "version": int(r[5]) if str(r[5]).isdigit() else 1, "score": r[6], **({"text": r[7]} if texts else {})}
            for r in con.execute(sql, params)]
    if newest_only:
        # only an identity that carries `-v<N>` and is that version is one; every other hit stands as it is, a skill
        # whose author's own name ends so among them
        kept: list[dict] = []
        best: dict[str, tuple[int, dict]] = {}
        place = {id(h): i for i, h in enumerate(hits)}
        for h in hits:
            number = parse_version(h["name"])[1]
            if number is None or number != h["version"]:
                kept.append(h)
                continue
            k = _logical(h["name"])
            if k not in best or number > best[k][0]:
                best[k] = (number, h)
        hits = sorted(kept + [h for _, h in best.values()], key=lambda h: place[id(h)])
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
