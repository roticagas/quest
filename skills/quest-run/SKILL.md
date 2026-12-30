---
name: quest-run
description: >-
  Start, resume, or step through a Q### run instance of a .quest/<name>.yaml macro flow
  using an idempotent reconciliation loop, atomic commits, HOLD checkpoints, and trace.md
  logging. Supports zero-arg interactive scan & picker as well as explicit start/resume/next.
  Use only when the user invokes /quest-run or explicitly asks to run/resume a quest.
disable-model-invocation: true
---

# quest-run

Execute a quest macro flow (`.quest/<name>.yaml`) as a tracked run instance in `.quest/runs/YYYY-MM-DD_Q###_<slug>/`.

## Modes

- *(no arguments)* — **Interactive picker:** scan `.quest/*.yaml` and unfinished runs (`hold` / `running`) in `.quest/runs/`, then pop up an interactive choice dialog so the user can pick a run or quest with a click (no typing required).
- `start <quest> [lv1|lv2|lv3] [feature/slug]` — Create the next sequential `Q###` run and execute. (If `<quest>` is omitted, scan `.quest/*.yaml` and show the interactive picker.)
- `resume <Q###> [note/decision]` — Re-enter from **step 1** of the quest; satisfied steps auto-skip until the first unsatisfied step. (If `<Q###>` is omitted, scan unfinished runs and show the interactive picker.)
- `next <Q###>` — Execute **one** unsatisfied step, update state/trace, and stop. (If `<Q###>` is omitted, scan unfinished runs and show the interactive picker.)

## Interactive Picker (Zero-Arg Flow)

When invoked without arguments (or missing `<quest>` / `<Q###>`):

1. **Scan first (read-only):**
   - Scan `.quest/runs/*/state.yaml` for unfinished runs, ordered `hold` first, then `running` (most recent first).
   - Scan `.quest/*.yaml` for available quest templates (read `name`, `levels`, and default `state.level`).
   - If neither unfinished runs nor `.quest/*.yaml` templates exist, inform the user and suggest creating one with `/quest-new` (or copying from `templates/`).
2. **Pop up an interactive choice dialog:**
   - Use the host's native interactive question/choice tool (e.g., `ask_question` in Antigravity, `AskUserQuestion` in Claude Code) so the user can pick by clicking without typing. Fall back to a concise numbered list in chat only if no interactive choice tool is available.
   - **List unfinished runs first**, then available quest templates:
     - `Resume <Q###> · <feature> (<quest> · <status> @ <current_step>)`
     - `Start <name> (<levels or single level>)`
   - Prefix the most likely choice with `(Recommended)` (latest `hold` run if any, otherwise the first quest template).
   - **Single-click shortcut:** If there are no unfinished runs and only 1 quest template with multiple `levels:`, offer its levels directly in the first dialog (e.g., `Start <name> (lv2)` with `(Recommended)` on default `state.level`, plus the other levels) so the user only clicks once.
   - **Follow-up level picker (only when needed):** If the user picked a quest template with multiple `levels:` and hasn't chosen a level yet, show one follow-up choice dialog for the level (marking default `state.level` as `(Recommended)`). If the quest has a single level (e.g., `[lv1]`), skip the level picker and start immediately.
3. **Auto-derive `feature/slug` (no typing required):**
   - Do **not** ask the user to type a feature name or slug. Derive it automatically from the current git branch (strip prefixes like `feat/` or `fix/` when not on `main`/`master`/`develop`) or fall back to the quest `<name>`.
4. **Proceed immediately** into the standard **Execution Loop** (including pre-flight `verify_quest.py` and all Non-Negotiable Guardrails).

## Non-Negotiable Guardrails

1. **Pre-flight validation:** Always run `verify_quest.py` on the target `.quest/<name>.yaml` before executing. Abort if validation fails.
2. **Never auto-edit templates or skills during a run:** Never modify `.quest/*.yaml` or any `SKILL.md` while running a quest. Record observations in `trace.md` for `/quest-retro`.
3. **Reconcile reality first:** On `resume` or `next`, compare `state.yaml` against `git status`, `git log -n 5`, and disk files. If a `START` line in `trace.md` has no closing `DONE`/`BACK`/`HOLD`, flag the prior interruption. Always trust disk/git reality over stale flags.
4. **Dirty-tree guard:** Before entering a code-editing step (e.g., `build`, `fix`), check `git status`. If uncommitted changes exist, **stop and ask** whether to continue from them or revert — never discard or overwrite silently.
5. **Write-After-Verify:** Only update `state.verified.<step>` (to the current `git rev-parse --short HEAD`) or `*_approved` flags **after** the check/approval truly passes.
6. **Backtrack discipline:** On `BACK`:
   - Append what failed and what was tried under `## TRIED` in `trace.md` (prevents repeating failed fixes).
   - Execute the `back` entry's `reset:` / `set:` mutations on `state` so the target step's `when:` evaluates true.
   - Increment `visits[step]` and check `max_visits` (step-level or `defaults.max_visits`); if exceeded, enter `HOLD`.
7. **Scope discipline:** Park unrelated emergent ideas under `## Parked` in `trace.md` instead of expanding the current run's scope.
8. **Secrets hygiene:** Never write secrets, API keys, tokens, or passwords into `state.yaml`, `trace.md`, or `evidence/`.

## Run Directory Layout

```text
.quest/runs/YYYY-MM-DD_Q###_<slug>/
├── state.yaml       # Instance state only (never copies `steps:`)
├── trace.md         # Append-only timeline + ## TRIED + ## Parked
└── evidence/        # Raw command logs (test, sonar, trivy, etc.)
```

- Allocate `Q###` sequentially (`Q001`, `Q002`, ...) greater than the maximum `Q###` found in `.quest/runs/`. Never reuse IDs.
- Ensure `.quest/` (or `.quest/runs/`) is in `.gitignore` (warn the user if not).

## Execution Loop

1. **Initialize or load `state.yaml` and `trace.md`.**
   - On `start`: copy initial `state:` from the quest template, apply any CLI level override, set `run_id`, `feature`, `quest`, `quest_version`, `branch`, `status: running`, `current_step`, `hold_reason: null`, `stamp: null`, `visits: {}`.
   - On `resume` / `next`: if the user provided a decision resolving a `HOLD`, log it in `trace.md` and clear `hold_reason`; whenever `status` transitions to `running` (including `lv1 → lv3` upgrades), clear `stamp: null`.
2. **Walk `steps:` top-to-bottom (Idempotent Loop):**
   - **Level gate:** If the step has `min_level` and `rank(state.level) < rank(step.min_level)`, skip.
   - **Precondition:** Evaluate `when:` against current `state` and git/disk reality. If already satisfied, skip.
   - **Visit cap:** Increment `visits[step.id]`. If it exceeds `step.max_visits` (or `defaults.max_visits`), enter `HOLD`.
   - **Log START:** Append `- [HH:MM] START <step.id> #<visit> (sha: <short_sha>)` to `trace.md` and update `state.yaml` (`current_step: <step.id>`).
   - **Execute `do:`** and save raw logs for scans/tests in `evidence/` when helpful.
   - **Evaluate outcome:**
     - **Pass:** Update verified/approved state (Write-After-Verify), append `- [HH:MM] DONE  <step.id> #<visit> -> next`, save `state.yaml`. If mode is `next`, stop and report.
     - **Backtrack matches `back:`:** Apply `reset:`/`set:`, append `- [HH:MM] BACK  <step.id> #<visit> -> <goto> (<reason>)` and a bullet under `## TRIED`, save `state.yaml`, and restart the loop from `<goto>` (or step 1).
     - **Blocked / unmatched / needs decision (`HOLD`):** Set `status: hold`, `current_step: <step.id>`, `hold_reason: "<reason>"` in `state.yaml`, append `- [HH:MM] HOLD  <step.id> #<visit> (<reason>)` to `trace.md`, show a compact **Decision Card** (reason, evidence path, suggested next options), and **stop immediately**.
3. **Completion:** When all steps are satisfied or skipped, set `status: done`, compute `stamp` from `trace.md` and the template's `levels:` (first match wins), save `stamp` in `state.yaml` (keep `trace.md` `## Timeline` strictly event-only), and show the final summary with **Reward Stamp** and **Loot**:
   - `🏆 Ironclad Clear` — `len(levels) >= 2`, `state.level == levels[-1]`, and `0 BACK`
   - `⚡ Quick Strike` — `0 BACK` and `<= 4` executed steps
   - `✨ Clean Sweep` — `0 BACK` (all other zero-backtrack completions)
   - `🔁 Gritty Comeback` — `BACK >= 2`
   - `🎯 Quest Cleared` — default fallback (e.g., `1 BACK`)
   - **Loot** (derived strictly from observable run artifacts; omit zero/absent items): commit SHAs or PR links logged in `trace.md`, `evidence/` file count, `## TRIED` count, `## Parked` count (add a `→ /quest-retro <Q###>` hint when `BACK >= 1` or `Parked >= 1`).

## Live Tracker in Chat

Keep a compact status block in your response whenever you pause (`HOLD`), finish (`done`), or stop after `next`:

```markdown
### Quest Q001 · <feature> (`<quest>` v<N> · `<level>`) — `<status>`
**Run Path:** `align → plan → build#1 → unit_test#1 ↩ build#2 → unit_test#2`
- **Current Step:** `<step_id>`
- **Evidence / Note:** `<short summary or link>`
```

When `<status>` is `done`, replace `Current Step` / `Evidence / Note` with:

```markdown
- **Reward Stamp:** `<stamp>` — `<1-line factual reason from trace stats>`
- **Loot:** `<recorded commits/PR · evidence count · TRIED/Parked>`
```
