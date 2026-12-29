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

from .skill import Skill
from .materialize import Crumb, crumbs, materialize
from .model import (
    PLAIN,
    Placed,
    SkillTree,
    TreeNode,
    assign_coords,
    compose_summary,
    find_node,
    logical_name,
    newest,
    parse_identity,
    parse_version,
    placed,
    rows_table,
    skill_name,
    version_identity,
)
from .forest import (build_forest, link_tree, list_links, missing_placements, placements, project,
                     restore_placements, unlink, unproject)
from . import position
from .position import refresh_sections, register_section, unregister_section, write_maps
from .detect import Detector, Problem, detectors, refresh_detectors, register, unregister
from .claude_plugin import PluginDetector, read_plugin
from .plugin_maker import make_plugin
from .rows import add_row, fold
from .search import build_index, index_texts, search, search_tree, search_folder, DEFAULT_EXTS
from .mapper import build_map, write_map
from .cohere import (
    Finding, cohere, discover, emit, place, unemit,
    render_notifications, write_notifications, watch, NOTIFY_RULE,
)
from .validate import Violation, is_valid, validate, walkable
from .mask import covered, enter, export, listing, mask, masks_over, unmask, view
from .wrote import AS_WRITTEN, CHANGED, UNKNOWN, Written, written
from . import adapters
from .adapters import ADAPTERS, adapter

# the rows module under the name 0.3.0 gave it, for the programs that import it by that name
import sys as _sys
from . import rows as _rows
_sys.modules[__name__ + ".tome"] = _rows
globals()["tome"] = _rows

__all__ = [
    "Skill", "SkillTree", "TreeNode", "materialize", "validate", "walkable", "is_valid", "Violation",
    "placed", "Placed", "crumbs", "Crumb",
    "link_tree", "build_forest", "list_links", "unlink", "project",
    "placements", "missing_placements", "restore_placements", "unproject",
    "position", "write_maps", "register_section", "unregister_section", "refresh_sections",
    "Detector", "Problem", "detectors", "refresh_detectors", "register", "unregister",
    "PluginDetector", "read_plugin", "make_plugin",
    "add_row", "fold", "rows_table", "find_node", "PLAIN",
    "assign_coords", "skill_name", "parse_identity",
    "parse_version", "version_identity", "logical_name", "newest",
    "build_index", "index_texts", "search", "search_tree", "search_folder", "DEFAULT_EXTS",
    "build_map", "write_map",
    "discover", "cohere", "emit", "place", "unemit", "Finding",
    "render_notifications", "write_notifications", "watch", "NOTIFY_RULE",
    "adapters", "adapter", "ADAPTERS",
    "mask", "unmask", "covered", "view", "listing", "enter", "export", "masks_over",
    "written", "Written", "AS_WRITTEN", "CHANGED", "UNKNOWN",
    "__version__",
]
