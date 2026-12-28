"""A facet on search: a caller's tagger turns one frontmatter field into tags the search can filter by."""
from pathlib import Path

from skilltree.search import build_index, index_texts, search


class Grades:
    """A tagger written here: the field's value is a grade, and its tag is `grade_<value>`."""
    def code_tags(self, text: str) -> list[str]:
        return [f"grade_{w}" for w in text.split()]

    def tag_for(self, facet: str) -> str:
        return f"grade_{facet}"


def _skill(root: Path, name: str, body: str, grade: str) -> None:
    d = root / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: about {name}\ngrade: {grade}\n---\n{body}\n",
        encoding="utf-8")


def _corpus(tmp_path: Path) -> Path:
    root = tmp_path / "skills"
    _skill(root, "deploy", "how to deploy the service safely", "trusted")
    _skill(root, "scratch", "rough notes on how to deploy", "draft")
    _skill(root, "rollback", "how to roll back a deploy", "trusted")
    return root


def test_a_facet_keeps_only_the_files_with_its_tag(tmp_path: Path):
    con = build_index(_corpus(tmp_path), tagger=Grades(), facet_field="grade")
    trusted = {h["name"] for h in search(con, "deploy", facet="trusted", tagger=Grades())}
    assert trusted == {"deploy", "rollback"}
    assert {h["name"] for h in search(con, "deploy", facet="draft", tagger=Grades())} == {"scratch"}
    assert {h["name"] for h in search(con, "deploy", facet="grade_draft")} == {"scratch"}    # a tag given as it is


def test_a_facet_with_no_word_or_with_search_syntax_finds_nothing_and_raises_nothing(tmp_path: Path):
    con = build_index(_corpus(tmp_path), tagger=Grades(), facet_field="grade")
    for facet in ("-", '"', "***", "NOT", "grade_draft OR grade_trusted"):
        assert search(con, "deploy", facet=facet) == []


def test_an_unfaceted_search_is_unaffected_and_returns_the_field(tmp_path: Path):
    con = build_index(_corpus(tmp_path), tagger=Grades(), facet_field="grade")
    hits = search(con, "deploy")
    assert {h["name"] for h in hits} == {"deploy", "scratch", "rollback"}
    assert any(h["facet_value"] == "trusted" for h in hits)


def test_with_no_tagger_no_field_is_read(tmp_path: Path):
    con = build_index(_corpus(tmp_path))
    hits = search(con, "deploy")
    assert {h["name"] for h in hits} == {"deploy", "scratch", "rollback"}
    assert all(h["facet_value"] == "" for h in hits)
    assert search(con, "deploy", facet="trusted") == []


PIECES = [{"name": "p1", "text": "ship the build", "facet": "trusted"},
          {"name": "p2", "text": "ship it by hand", "facet": "draft", "path": "/x"},
          {"name": "p3", "text": "roll it back", "facet": "trusted"}]


def test_pieces_of_text_in_no_folder_are_searched_and_given_back():
    con = index_texts(PIECES, tagger=Grades())
    hits = search(con, "ship", texts=True)
    assert {(h["name"], h["text"], h["path"]) for h in hits} == {("p1", "ship the build", ""), ("p2", "ship it by hand", "/x")}
    assert [h["name"] for h in search(con, "ship", facet="draft", tagger=Grades())] == ["p2"]
    assert "text" not in search(con, "ship")[0]


def test_a_facet_alone_finds_everything_that_carries_it_in_the_order_indexed():
    con = index_texts(PIECES, tagger=Grades())
    assert [(h["name"], h["score"]) for h in search(con, None, facet="trusted", tagger=Grades())] == [("p1", None), ("p3", None)]
    assert search(con, None) == [] and search(con, "", facet="trusted", tagger=Grades()) == []


def test_a_skill_whose_authors_name_ends_like_a_version_is_found_beside_its_namesake(tmp_path: Path):
    for n in ("ship", "ship-v2"):
        _skill(tmp_path, n, "ship the build", "x")
    assert {h["name"] for h in search(build_index(tmp_path), "build")} == {"ship", "ship-v2"}
