---
name: quest-retro
description: >-
  Analyze one or more Q### run traces (and any post-run issues) to identify recurring flow
  or rule gaps and propose evidence-backed patches to quests/*.yaml, AGENTS.md, or skills.
  Use only when the user invokes /quest-retro or explicitly asks for a quest retrospective.
disable-model-invocation: true
---

# quest-retro

Turn real execution evidence from `.quest-runs/Q###/` into concrete improvements to quest templates or repo rules — without bloating them with one-off noise.

## Rules

- **Explicit only:** Never run automatically during `/quest-run`.
- **Evidence-first:** Every finding must cite specific `Q###` run IDs, `trace.md` entries, or post-run bugs described by the user.
- **ROI filter:** Ask *"If we don't patch this, is it genuinely likely to repeat or cause a high-impact miss?"* Ignore one-off accidents; focus on ping-pong loops (`build ↩ review`), repeated `HOLD` friction, overly loose `when:` auto-skips, or missing gates.
- **Strict approval gate:**
  - Report findings and proposed patches first, then **wait for explicit user approval**.
  - After approval, you may edit `quests/*.yaml` (must bump `version:`, add a `# changelog:` entry citing `Q###`, and re-run `verify_quest.py`).
  - For repo rules (`AGENTS.md`, `PRODUCT.md`, `SECURITY.md`) or external skills (`defense-of-the-code` / other `SKILL.md`), output a **proposed diff only** unless the user explicitly asks you to apply it.

## Steps

1. **Gather evidence:**
   - Read `state.yaml` and `trace.md` for the requested `Q###` run(s) (or the 3–5 most recent runs if unspecified).
   - Read the corresponding `quests/<name>.yaml` template(s).
2. **Analyze patterns:**
   - High `visits` / ping-pong pairs (e.g., `unit_test ↩ build`, `review ↩ build`).
   - Repeated `HOLD` causes or ambiguous `when:` / `do:` wording.
   - Gaps exposed after `status: done` (bugs or review misses that slipped past gates).
   - Repeated items in `## TRIED` or `## Parked` that indicate missing repo conventions.
3. **Classify each actionable finding into its proper layer:**
   - **Quest template (`quests/<name>.yaml`)** — missing gate, wrong `min_level`, loose `when:`, missing `reset`/`set`.
   - **Repo rule (`AGENTS.md` / project docs)** — repo-specific command, invariant, or convention.
   - **External skill (`SKILL.md` / `dotc`)** — judgment or review rule gap.
   - **One-off (no patch)** — briefly note and drop.
4. **Present the retro report** with concrete proposed patches and ask which ones to apply.
5. **On approval (for `quests/*.yaml`):**
   - Apply the approved edits, bump `version:`, add `# changelog: v<N>: <reason> (Q###)`, and run:
     ```bash
     python3 ../../scripts/verify_quest.py quests/<name>.yaml --mermaid
     ```
