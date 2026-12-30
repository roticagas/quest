# quest

A lightweight, **linear-first idempotent macro-flow** plugin for long AI coding tasks.

`quest` stores repeatable workflows as single-file declarative YAML templates (`.quest/*.yaml`), validates them statically (`scripts/verify_quest.py`), tracks each execution as a numbered run instance (`.quest/runs/YYYY-MM-DD_Q###_<slug>/`), and closes the feedback loop with evidence-based retrospectives (`/quest-retro`).

> **Quick Step-by-Step Guide:** [English (`docs/USAGE.md`)](docs/USAGE.md) | [ภาษาไทย (`docs/USAGE.th.md`)](docs/USAGE.th.md)

## Ecosystem Fit

| Plugin | ID Prefix | Role | Storage |
| :--- | :--- | :--- | :--- |
| **`inn`** | `R###` | Discussions, ideas, open decisions | `~/.inn/` |
| **`defense-of-the-code`** | — | Judgment Layer (`Top` / `Mid` / `Bot`) | `.dotc/` (optional) |
| **`quest`** | `Q###` | Repeatable macro flows, run traces, retro | `.quest/*.yaml` + `.quest/runs/` |

## Design Principles

- **Linear-first, single place of truth:** Steps read top-to-bottom under `steps:`. Use `min_level` inline on gated steps and `back:` only where backtracking happens.
- **Idempotent reconciliation loop:** Every step checks `when:` against disk/git reality before running. Resuming after a `HOLD` or mid-run interruption simply re-enters from step 1 and auto-skips satisfied steps.
- **Write-After-Verify:** `state.verified.<step>` stores the passing `git` SHA per step, so upgrading `lv1 → lv3` on the same commit runs only the missing gates.
- **Default `HOLD` everywhere:** Declared once under `defaults:`; `HOLD` pauses *at* `current_step` with a snapshot and Decision Card rather than losing context in a separate node.
- **Explicit & zero-interference:** All 5 skills set `disable-model-invocation: true` (no hooks, no always-on rules).
- **Human-approved retro:** `/quest-run` never mutates `.quest/*.yaml` or skills; `/quest-retro` proposes evidence-backed patches citing `Q###` and waits for approval.

## Commands

| Command | Role |
| :--- | :--- |
| **`/quest-new`** | Interactively draft or edit `.quest/<name>.yaml` via guided Q&A, validate, and render Mermaid |
| **`/quest-verify`** | Statically validate one or all `.quest/*.yaml` files and render Mermaid diagrams |
| **`/quest-run`** | Scan & pick interactively (no args), or `start` / `resume` / `next` a `Q###` run with dirty-tree guard, `HOLD`, and live `Run Path` |
| **`/quest-log`** | List `.quest/runs/` (`hold` / `running` / `done`) or inspect a `Q###` summary, `TRIED`, and `Parked` |
| **`/quest-retro`** | Analyze `Q###` traces (ROI-filtered) and propose patches to `.quest/*.yaml`, `AGENTS.md`, or skills |

## Repository Structure

```text
quest/
├── plugin.json
├── README.md
├── install.sh
├── requirements.txt
├── .gitignore
├── docs/
│   ├── USAGE.md
│   └── USAGE.th.md
├── skills/
│   ├── quest-new/SKILL.md
│   ├── quest-verify/SKILL.md
│   ├── quest-run/SKILL.md
│   ├── quest-log/SKILL.md
│   └── quest-retro/SKILL.md
├── scripts/
│   └── verify_quest.py
├── templates/
│   ├── feature-delivery.yaml
│   └── bugfix.yaml
├── schema/
│   └── quest.schema.json
└── tests/
    └── test_verify_quest.py
```

## Installation

### Quick Install

```bash
# Google Antigravity (Global plugin: ~/.gemini/config/plugins/quest)
./install.sh

# Google Antigravity (Project workspace: .agents/plugins/quest)
./install.sh --workspace

# Claude Code (Global skills: ~/.claude/skills/quest-*)
./install.sh --claude
```

Or via `curl` once pushed to GitHub:

```bash
curl -fsSL https://raw.githubusercontent.com/roticagas/quest/main/install.sh | bash
```

### Python Dependency (`verify_quest.py`)

`scripts/verify_quest.py` requires **Python 3.10+** and **PyYAML**:

```bash
python3 -m pip install -r requirements.txt
```

## Validating Quests & Running Tests

```bash
# Validate starter templates and print Mermaid diagrams
python3 scripts/verify_quest.py templates/ --mermaid

# Run unit tests
python3 -m unittest discover -s tests -v
```
