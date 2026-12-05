# 21 — THE ARCHITECTURE MAP (SkillTree, drawn from its DESIGN.md)

<docsys kind="arch-map" role="instance"/>

TRIGGER:[SkillTree's `DESIGN.md` gains, loses or moves a part (⇒ redraw this map the same commit) · a new dev flow in
this folder (⇒ place it on the box it runs through) · reasoning about which module depends on which]
DO:[read each box as a section of `DESIGN.md`, its `§` number on it · arrows point from the caller to what it uses ·
end each outside system at its seam]
NOT:[draw a box the design does not name · mark on the map what is built (the board says it)]

## THE STACK

```mermaid
flowchart TB
  classDef surface fill:#ede7f6,stroke:#4527a0;
  classDef ops fill:#e3f2fd,stroke:#1565c0;
  classDef core fill:#e8f5e9,stroke:#2e7d32;
  classDef face fill:#fff3e0,stroke:#e65100;
  classDef dep fill:#fff8e1,stroke:#ff8f00,stroke-dasharray:4 3;

  subgraph SURFACE["SURFACE — how a person or an agent reaches it"]
    CLI["cli.py — the `skilltree` command line · §7"]:::surface
    SKILL["skills/skilltree — the plugin's skill, an agent's door · §9"]:::surface
    API["__init__.py — the library's names · §2"]:::surface
    MOD["hooks/register.ts — the plugin's mod: the skill list masked, a Skill call for a node answered, an unmasked folder announced · §14"]:::surface
  end

  subgraph OPS["OPERATIONS"]
    COH["cohere.py — discover · cohere · emit · unemit · relink · the notice · §3"]:::ops
    FOREST["forest.py — project · link_tree · build_forest · the ledger of placements · §4"]:::ops
    DET["detect.py · rows.py · claude_plugin.py — the detectors plugged in, the Claude Code plugin detector SkillTree ships, and the rows each adds to a node · §4"]:::ops
    NAV["mapper.py · search.py — map and search · §5"]:::ops
    ADAPT["adapters/ — a node's layer written for Codex and Gemini · §12"]:::ops
    POS["position.py — the positional map, its sections, the position hook · §13"]:::ops
    MASK["mask.py — mask · unmask · view · enter · export · the masks over a folder · §14"]:::ops
  end

  subgraph CORE["THE TREE"]
    MAT["materialize.py — write a tree · §2"]:::core
    VAL["validate.py — the gate · §2"]:::core
    MODEL["model.py — TreeNode · SkillTree · coordinates · §2"]:::core
  end

  subgraph FACE["THE PUBLIC FACE · §9"]
    SITE["site/ · scripts/update_site.py — the page; its data read from DESIGN.md, the board and CHANGELOG.md, no import of the library"]:::face
    PAPERS["papers/ — the two papers and the figure"]:::face
  end

  subgraph DEPS["OUTSIDE — their internals are not ours"]
    CLICK["click · SEAM: the command group"]:::dep
    FTS["SQLite FTS5 · SEAM: build_index / search"]:::dep
    CC["Claude Code · SEAM: the Read tool loads a folder's layer · a PostToolUse hook after each Read · the mod interface: the skill list's attachment and the Skill tool's call · claude plugin validate --json: a plugin's parts and its errors and warnings"]:::dep
    AGENTS["Codex · Gemini · SEAM: each loads the skills of an .agents/skills folder"]:::dep
    UP["whatever is built on SkillTree, never named here · SEAM: the library's names, the command line, a Read of a node, a detector, a map section · §10"]:::dep
  end

  CLI --> COH & FOREST & NAV & MAT & VAL
  CLI --> CLICK
  CLI -->|"skilltree plugin · skilltree detectors"| DET
  SKILL --> CLI
  API --> COH & FOREST & NAV & MAT & VAL
  COH --> MODEL
  COH --> DET
  API --> DET
  DET --> MODEL
  UP -.->|"registers its detectors"| DET
  DET -.->|"reads a plugin's parts through its validator"| CC
  UP -->|"reads plugins through the plugin detector"| DET
  UP -.->|"registers its map sections"| POS
  COH -->|"the one frontmatter writer"| MAT
  FOREST --> MODEL
  FOREST --> COH
  FOREST --> MAT
  NAV --> MODEL
  NAV --> FTS
  MAT --> MODEL
  VAL --> MODEL
  MAT -.->|"writes the breadcrumbs it walks"| CC
  CLI --> ADAPT
  API --> ADAPT
  ADAPT --> MODEL
  ADAPT -->|"the one frontmatter writer"| MAT
  ADAPT -.->|"writes the layer each reads"| AGENTS
  CLI --> POS
  API --> POS
  COH -->|"maps written with every step"| POS
  COH -->|"the ledger read and restored"| FOREST
  NAV -->|"the map marker"| POS
  POS --> MODEL
  POS -->|"the one frontmatter writer"| MAT
  CC -.->|"runs the position hook"| POS
  CC -.->|"runs the mod on the skill list and the Skill tool"| MOD
  MOD -->|"every text it shows: skilltree view · skilltree enter"| CLI
  CLI --> MASK
  API --> MASK
  MASK --> MODEL
  MASK -->|"the starting tree"| COH
  MASK -->|"the map, rendered"| POS
  MASK -->|"export"| MAT
  COH -->|"a mask's drift · every unmasked folder"| MASK
  NAV -->|"a mask's corpus"| MASK
  POS -->|"the mask over a file read"| MASK
  UP --> API
```

## THE DEV FLOWS IN THIS FOLDER

| dev flow | the box it runs through |
|---|---|
| `22-seq-release-skilltree.md` — one version of the design, built, checked, handed off and published | every box: a version touches the code, the face and the build files together |
| `22-seq-positional-map.md` — a change to the positional map, its hook, or the ledger of placements | `POS`, with `COH` and `FOREST` |
