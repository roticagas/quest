---
name: quest-verify
description: >-
  Statically validate one or all quest YAML files in quests/ using verify_quest.py and
  render their Mermaid flowcharts. Use only when the user invokes /quest-verify or
  explicitly asks to validate quest definitions.
disable-model-invocation: true
---

# quest-verify

Run static graph validation on `quests/*.yaml` and render Mermaid diagrams for visual inspection.

## Rules

- **Explicit only:** Run only when invoked by the user.
- **Read-only:** Do not edit any YAML file unless the user explicitly asks you to fix reported issues.

## Steps

1. **Select targets:**
   - If the user passed a specific quest name or path (e.g., `feature-delivery` or `quests/feature-delivery.yaml`), target that file.
   - Otherwise, target the `quests/` directory (all `*.yaml` / `*.yml` files).
2. **Run validator:**
   ```bash
   python3 ../../scripts/verify_quest.py <target> --mermaid
   ```
   *(Resolve `verify_quest.py` relative to this skill's directory.)*
3. **Report concisely:**
   - Show pass/fail status, all `ERROR` and `WARN` lines, and the Mermaid diagram for each valid file.
   - If errors or warnings exist, list concrete suggested fixes and wait for user approval before editing.
