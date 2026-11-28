"""SkillTree — a tree of skill dirs wired by Read-breadcrumbs, with programmatic validation.

The substrate won't auto-traverse it (a nested .claude never auto-loads), so the
validator is the system. Nodes are skill dirs of any kind (ac/cor/sc/skill), each
in its own folder's .claude/skills; an edge is a breadcrumb in the parent's SKILL.md,
and descending a level is a Read of the child's SKILL.md, which loads its layer.
"""
from __future__ import annotations

# the version is the installed distribution's; a source checkout that is not installed reads its pyproject.toml
from importlib.metadata import PackageNotFoundError, version as _pkg_version
try:
    __version__ = _pkg_version("agent-skilltree")
except PackageNotFoundError:
    import tomllib as _toml
    from pathlib import Path as _Path
    _pyproject = _Path(__file__).resolve().parents[2] / "pyproject.toml"
    __version__ = (_toml.loads(_pyproject.read_text())["project"]["version"]
                   if _pyproject.is_file() else "0+unknown")

from .exchange import Exchange, Member, load_exchange
from .exchange import build as build_exchange
from .exchange import is_valid as exchange_is_valid
from .exchange import validate as validate_exchange
from .materialize import materialize
from .model import (
    TOME_HEADING,
    SkillTree,
    TreeNode,
    assign_coords,
    compose_summary,
    find_node,
    skill_name,
    tome_table,
)
from .registry import (
    Entry,
    load_registry,
    promote,
    validate_contribution,
    validate_registry,
)
from .registry import search as registry_search
from .forest import build_forest, link_tree, list_links, project, unlink
from .tome import fold
from .reports import (
    list_reports,
    mark_problem,
    report_missed,
    resolve,
    summary as reports_summary,
)
from .search import build_index, search, search_tree, search_folder, DEFAULT_EXTS
from .mapper import build_map, write_map
from .cohere import (
    Finding, cohere, discover, emit, unemit,
    render_notifications, write_notifications, watch, NOTIFY_RULE,
)
from .federation import (
    flatten_federation,
    local_resolver,
    register_child,
    validate_federation,
    walk_federation,
)
from .validate import Violation, is_valid, validate

__all__ = [
    "SkillTree", "TreeNode", "materialize", "validate", "is_valid", "Violation",
    "Exchange", "Member", "load_exchange", "build_exchange", "validate_exchange",
    "exchange_is_valid",
    "Entry", "load_registry", "validate_registry", "validate_contribution",
    "promote", "registry_search",
    "walk_federation", "flatten_federation", "validate_federation",
    "register_child", "local_resolver",
    "link_tree", "build_forest", "list_links", "unlink", "project",
    "fold", "tome_table", "find_node", "TOME_HEADING",
    "assign_coords", "skill_name",
    "build_index", "search", "search_tree", "search_folder", "DEFAULT_EXTS",
    "build_map", "write_map",
    "discover", "cohere", "emit", "unemit", "Finding",
    "render_notifications", "write_notifications", "watch", "NOTIFY_RULE",
    "report_missed", "mark_problem", "list_reports", "resolve", "reports_summary",
    "__version__",
]
