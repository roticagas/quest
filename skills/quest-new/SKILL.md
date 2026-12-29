---
name: quest-new
description: >-
  Draft or edit a declarative YAML macro flow under quests/<name>.yaml from plain language,
  validate it with verify_quest.py, and render its Mermaid flowchart. Use only when the user
  invokes /quest-new or explicitly asks to create or edit a quest YAML template.
disable-model-invocation: true
---

# quest-new

Create or update a repeatable macro flow in `quests/<name>.yaml` from plain-language requirements so the user never has to hand-edit YAML indentation.

## Rules

- **Explicit only:** Run only when invoked by the user.
- **Single place of truth:** Keep the entire flow linear-first under `steps:` with optional `min_level`, `when`, `do`, and `back` (do not split step definitions into separate level blocks).
- **Outcome-based `do:`:** Describe what each step must achieve and its pass criteria rather than micromanaging line-by-line shell steps.
- **Default `HOLD` once:** Declare `defaults:` (`on_else: HOLD`, `on_max_visits: HOLD`, `on_blocked: HOLD`, `max_visits: 3`) once at the top of the file.
- **Idempotent gates:** For verification steps (test, review, scan), track `state.verified.<step>` against `current_git_sha` so upgrading levels only runs missing steps.
- **Always validate:** Never present a new or edited quest YAML without running `verify_quest.py`.

## Steps

1. **Determine target file:**
   - Resolve `quests/<name>.yaml` (slug-safe `[a-z][a-z0-9_-]*`).
   - If creating a new quest, inspect the starter templates in `../../templates/` (`feature-delivery.yaml`, `bugfix.yaml`) and adapt the closest fit.
   - If editing an existing quest, read it first, preserve unrelated steps, bump `version:` if this is a behavioral change, and add a `# changelog:` comment line.
2. **Write `quests/<name>.yaml`** (create `quests/` if needed).
   - Ensure `.quest-runs/` is listed in the target repo's `.gitignore` (mention it if missing; do not touch `.gitignore` silently unless asked).
3. **Validate and render Mermaid:**
   ```bash
   python3 ../../scripts/verify_quest.py quests/<name>.yaml --mermaid
   ```
   *(Resolve `verify_quest.py` relative to this skill's directory; if the default `python3` lacks PyYAML, use the Python interpreter that has `pyyaml` installed or inform the user to run `pip install pyyaml`.)*
4. **Fix any errors** reported by `verify_quest.py` and re-run until `[OK]` with zero errors.
5. **Present the result:**
   - Show the rendered Mermaid `flowchart TD` diagram.
   - Summarize the steps, `min_level` gates, and `back` loops (or a brief diff if editing).
   - Tell the user they can start a run with `/quest-run start <name> [lv1|lv2|lv3]`.
