---
name: quest-new
description: >-
  Interactively design or edit a declarative YAML macro flow under .quest/<name>.yaml through
  short guided Q&A (or directly from full requirements), validate it with verify_quest.py, and
  render its Mermaid flowchart. Use only when the user invokes /quest-new or explicitly asks to
  create or edit a quest YAML template.
disable-model-invocation: true
---

# quest-new

Create or update a repeatable macro flow in `.quest/<name>.yaml` through a short, guided Q&A so the user never has to hand-edit YAML indentation.

## Rules

- **Explicit only:** Run only when invoked by the user.
- **Interview before drafting (when creating or ambiguous):** Ask short, concrete questions with sensible defaults (1–2 questions per turn, usually 1–3 turns total) to nail down the flow before writing YAML. Do not dump a huge questionnaire all at once.
- **Fast-path when already specified:** Skip questions the user already answered. If the user provides a complete spec, asks to "draft directly" / "skip questions", or requests a clear surgical edit to an existing quest, proceed without unnecessary Q&A.
- **Single place of truth:** Keep the entire flow linear-first under `steps:` with optional `min_level`, `when`, `do`, and `back` (do not split step definitions into separate level blocks).
- **Outcome-based `do:`:** Describe what each step must achieve and its pass criteria rather than micromanaging line-by-line shell steps.
- **Default `HOLD` once:** Declare `defaults:` (`on_else: HOLD`, `on_max_visits: HOLD`, `on_blocked: HOLD`, `max_visits: 3`) once at the top of the file.
- **Idempotent gates:** For verification steps (test, review, scan), track `state.verified.<step>` against `current_git_sha` so upgrading levels only runs missing steps.
- **Always validate:** Never present a new or edited quest YAML without running `verify_quest.py`.

## Steps

1. **Determine target file & mode:**
   - Resolve `.quest/<name>.yaml` (slug-safe `[a-z][a-z0-9_-]*`). If no name was given, ask for one or propose a slug based on the goal.
   - If creating a new quest, inspect the starter templates in `../../templates/` (`feature-delivery.yaml`, `bugfix.yaml`) so you can suggest the closest fit as a baseline.
   - If editing an existing quest, read it first, preserve unrelated steps, bump `version:` if this is a behavioral change, and add a `# changelog:` comment line.
2. **Guided Q&A (skip answered items / fast-path if fully specified):**
   Cover only what is still unclear, offering a recommended default for each question so the user can quickly confirm or adjust:
   - **Goal & baseline:** What workflow is this for, and should we adapt a starter template (`feature-delivery` / `bugfix`) or start fresh?
   - **Main stages & human checkpoints:** What are the linear steps from start to finish, and where should the agent pause for human approval/decision (e.g., spec approval, plan approval, deploy)?
   - **Levels & verification gates:** Do you want rigor levels (e.g., `lv1`/`lv2`/`lv3` or single-level), and which verification steps are gated by `min_level` (e.g., unit test, code review, security scan, docs sync)?
   - **Backtrack loops:** When a verification or review step fails, which earlier step should it loop `back:` to, and should any step have a tighter `max_visits` (default `3`)?
   - Before writing the file on a new quest, show a brief 5–8 line outline (steps, `min_level`, `back` loops) and confirm—or write immediately if the user already confirmed all details.
3. **Write `.quest/<name>.yaml`** (create `.quest/` if needed).
   - Ensure `.quest/` (or `.quest/runs/` if the user wants to commit templates) is listed in the target repo's `.gitignore` (mention it if missing; do not touch `.gitignore` silently unless asked).
4. **Validate and render Mermaid:**
   ```bash
   python3 ../../scripts/verify_quest.py .quest/<name>.yaml --mermaid
   ```
   *(Resolve `verify_quest.py` relative to this skill's directory; if the default `python3` lacks PyYAML, use the Python interpreter that has `pyyaml` installed or inform the user to run `pip install pyyaml`.)*
5. **Fix any errors** reported by `verify_quest.py` and re-run until `[OK]` with zero errors.
6. **Present the result:**
   - Show the rendered Mermaid `flowchart TD` diagram.
   - Summarize the steps, `min_level` gates, and `back` loops (or a brief diff if editing).
   - Tell the user they can tweak anything with `/quest-new <name> <changes>` or start a run with `/quest-run start <name> [lv1|lv2|lv3]`.
