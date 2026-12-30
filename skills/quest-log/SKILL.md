---
name: quest-log
description: >-
  List Q### quest runs in .quest/runs/ grouped by status (hold, running, done) or inspect
  a specific Q### run's summary, one-line Run Path, TRIED history, and Parked ideas. Use
  only when the user invokes /quest-log or explicitly asks to view quest runs.
disable-model-invocation: true
---

# quest-log

Read-only view of quest run instances in `.quest/runs/`.

## Rules

- **Explicit only & read-only:** Never modify `.quest/` or repo code.

## Steps

1. **List mode** (no `Q###` argument, or optional filter like `hold` / `done` / feature keyword):
   - Scan `.quest/runs/*/state.yaml`.
   - If `.quest/runs/` does not exist or is empty, report that no quest runs exist yet.
   - Group runs by status in priority order: **`hold`**, **`running`**, **`done`**.
   - Render a compact table: `ID | Feature | Quest (v) | Level | Step | Visits | Status`. For `done` runs with a non-null `stamp` in `state.yaml`, append it in `Status` as `done · <stamp>` (omit when `stamp` is absent or `null`).
2. **Inspect mode** (specific `Q###` argument, e.g., `/quest-log Q001`):
   - Read `.quest/runs/*Q001*/state.yaml` and `trace.md`.
   - Present:
     - Header (`Q###`, feature, quest + version, level, branch, status, `hold_reason` if held, and `Reward Stamp` from `state.yaml` if present).
     - One-line **Run Path** derived from `## Timeline` (e.g., `align → plan → build#1 → unit_test#1 ↩ build#2 → unit_test#2`).
     - Any interrupted `START` lines without a closing `DONE`/`BACK`/`HOLD`.
     - **`## TRIED`** entries (what failed so it is not repeated).
     - **`## Parked`** ideas.
     - Links to files in `evidence/` if present.
   - Keep the output concise so it can be referenced directly in new chats (e.g., *"fix X based on Q001"*).
