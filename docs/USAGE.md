# `quest` Quick Step-by-Step Guide

> 🇹🇭 [อ่านคู่มือภาษาไทย (Thai Version)](./USAGE.th.md)

## 1. Install Plugin & Dependency

```bash
# Google Antigravity (Global)
./install.sh

# Google Antigravity (Project workspace)
./install.sh --workspace

# Claude Code (Global skills)
./install.sh --claude

# Install PyYAML for verify_quest.py
python3 -m pip install -r requirements.txt
```

> Make sure `.quest/` is listed in your target repository's `.gitignore` (or `.quest/runs/` if you prefer to commit `.quest/*.yaml`).

## 2. Create a Workflow Template (`/quest-new`)

Run `/quest-new` to design `.quest/<name>.yaml` through a short guided Q&A (with recommended defaults for stages, human approval checkpoints, rigor levels `lv1`–`lv3`, and `back:` loops), then auto-validate and render its Mermaid diagram:

```text
/quest-new feature-delivery
```

*(If you already give full requirements or ask to skip questions, it drafts directly. You can also copy a starter template from `templates/feature-delivery.yaml` or `templates/bugfix.yaml` into `.quest/`.)*

## 3. Validate Templates (`/quest-verify`) *(Optional — if edited manually)*

Statically check one or all `.quest/*.yaml` files and render Mermaid flowcharts (read-only):

```text
/quest-verify
/quest-verify feature-delivery
```

## 4. Run a Quest (`/quest-run`)

Creates a sequential run instance (`Q001`, `Q002`, ...) tracked under `.quest/runs/YYYY-MM-DD_Q###_<slug>/`:

- **Interactive picker (zero typing):** Run `/quest-run` with no arguments to scan unfinished runs (`hold`/`running`) and `.quest/*.yaml` templates and pick from an interactive popup dialog:
  ```text
  /quest-run
  ```
- **Start a new run (explicit):**
  ```text
  /quest-run start feature-delivery lv2 user-auth
  ```
- **Resume after `HOLD` or interruption** (re-enters from step 1 and auto-skips satisfied steps):
  ```text
  /quest-run resume Q001 Plan approved, proceed
  ```
- **Step through one unsatisfied step at a time:**
  ```text
  /quest-run next Q001
  ```

> When blocked, needing a decision, or hitting `max_visits`, the run pauses in **`HOLD`** with a compact **Decision Card** for your input.

## 5. Inspect Runs (`/quest-log`)

- **List all runs** grouped by `hold` → `running` → `done`:
  ```text
  /quest-log
  ```
- **Inspect a specific run** (Run Path, `TRIED` history, `Parked` ideas, and `evidence/`):
  ```text
  /quest-log Q001
  ```

## 6. Run a Retrospective (`/quest-retro`)

Analyze run traces to surface recurring bottlenecks and propose evidence-backed patches to `.quest/*.yaml`, `AGENTS.md`, or skills (always waits for your explicit approval):

```text
/quest-retro Q001
```
