#!/usr/bin/env python3
"""Static validator and Mermaid graph generator for quest YAML files.

Requires Python 3.10+ and PyYAML (`pip install pyyaml`).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print(
        "Error: PyYAML is required for verify_quest.py.\n"
        "Install it with: python3 -m pip install pyyaml",
        file=sys.stderr,
    )
    sys.exit(2)

SLUG_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
REQUIRED_TOP_KEYS = ("name", "version", "defaults", "state", "steps")
ALLOWED_DEFAULT_KEYS = {"on_else", "on_max_visits", "on_blocked", "max_visits"}
ALLOWED_STEP_KEYS = {"id", "min_level", "max_visits", "when", "do", "back"}
ALLOWED_BACK_KEYS = {"when", "goto", "reset", "set"}


@dataclass
class ValidationResult:
    path: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    mermaid: str | None = None

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "ok": self.ok,
            "errors": self.errors,
            "warnings": self.warnings,
            "mermaid": self.mermaid,
        }


def is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def sanitize_mermaid_label(text: str, max_len: int = 44) -> str:
    cleaned = " ".join(text.strip().split()).replace('"', "'")
    if len(cleaned) > max_len:
        cleaned = cleaned[: max_len - 1].rstrip() + "…"
    return cleaned


def render_mermaid(data: dict[str, Any]) -> str:
    steps = data.get("steps") or []
    lines = ["flowchart TD"]

    for step in steps:
        sid = step["id"]
        min_level = step.get("min_level")
        if min_level:
            label = f'{sid} ({min_level}+)'
        else:
            label = sid
        lines.append(f'    {sid}["{sanitize_mermaid_label(label)}"]')

    lines.append('    END(["END"])')

    for idx, step in enumerate(steps):
        sid = step["id"]
        nxt = steps[idx + 1]["id"] if idx + 1 < len(steps) else "END"
        lines.append(f"    {sid} --> {nxt}")

    for step in steps:
        sid = step["id"]
        for entry in step.get("back") or []:
            goto = entry.get("goto")
            when = entry.get("when", "back")
            if isinstance(goto, str) and goto:
                edge_label = sanitize_mermaid_label(str(when))
                lines.append(f'    {sid} -.->|"{edge_label}"| {goto}')

    return "\n".join(lines)


def validate_quest_data(data: Any, path_label: str = "<memory>", emit_mermaid: bool = False) -> ValidationResult:
    res = ValidationResult(path=path_label)

    if not isinstance(data, dict):
        res.errors.append("Root YAML document must be a mapping/object.")
        return res

    # 1. Required top-level keys
    for key in REQUIRED_TOP_KEYS:
        if key not in data:
            res.errors.append(f"Missing required top-level key: '{key}'.")

    name = data.get("name")
    if "name" in data and (not isinstance(name, str) or not SLUG_RE.match(name)):
        res.errors.append(
            f"Top-level 'name' must match {SLUG_RE.pattern!r}, got {name!r}."
        )

    version = data.get("version")
    if "version" in data and not is_positive_int(version):
        res.errors.append(f"Top-level 'version' must be a positive integer, got {version!r}.")

    defaults = data.get("defaults")
    default_max_visits: int | None = None
    if "defaults" in data:
        if not isinstance(defaults, dict):
            res.errors.append("Top-level 'defaults' must be a mapping/object.")
        else:
            unknown_def = sorted(set(defaults.keys()) - ALLOWED_DEFAULT_KEYS)
            if unknown_def:
                res.warnings.append(f"Unknown keys in 'defaults': {', '.join(unknown_def)}.")
            for hold_key in ("on_else", "on_max_visits", "on_blocked"):
                if hold_key in defaults and defaults[hold_key] != "HOLD":
                    res.errors.append(
                        f"defaults.{hold_key} must be 'HOLD', got {defaults[hold_key]!r}."
                    )
            if "max_visits" in defaults:
                if is_positive_int(defaults["max_visits"]):
                    default_max_visits = defaults["max_visits"]
                else:
                    res.errors.append(
                        f"defaults.max_visits must be a positive integer, got {defaults['max_visits']!r}."
                    )

    state = data.get("state")
    state_keys: set[str] = set()
    if "state" in data:
        if not isinstance(state, dict):
            res.errors.append("Top-level 'state' must be a mapping/object.")
        else:
            state_keys = set(state.keys())

    # 3. Levels validation
    levels: list[str] = []
    if "levels" in data:
        raw_levels = data["levels"]
        if not isinstance(raw_levels, list) or len(raw_levels) == 0:
            res.errors.append("Top-level 'levels' must be a non-empty list of strings.")
        else:
            seen_levels: set[str] = set()
            for lv in raw_levels:
                if not isinstance(lv, str) or not SLUG_RE.match(lv):
                    res.errors.append(f"Invalid level name {lv!r}; must match {SLUG_RE.pattern!r}.")
                elif lv in seen_levels:
                    res.errors.append(f"Duplicate level name: {lv!r}.")
                else:
                    seen_levels.add(lv)
                    levels.append(lv)
            if isinstance(state, dict) and "level" in state and state["level"] is not None:
                if state["level"] not in seen_levels:
                    res.errors.append(
                        f"state.level {state['level']!r} is not declared in top-level 'levels' ({levels})."
                    )

    # 2. Steps validation
    steps = data.get("steps")
    if "steps" in data:
        if not isinstance(steps, list) or len(steps) == 0:
            res.errors.append("Top-level 'steps' must be a non-empty list.")
            return res
    else:
        return res

    step_index_by_id: dict[str, int] = {}
    valid_steps_for_graph = True

    for idx, step in enumerate(steps):
        label = f"steps[{idx}]"
        if not isinstance(step, dict):
            res.errors.append(f"{label} must be a mapping/object.")
            valid_steps_for_graph = False
            continue

        unknown_step = sorted(set(step.keys()) - ALLOWED_STEP_KEYS)
        if unknown_step:
            res.warnings.append(f"{label} has unknown keys: {', '.join(unknown_step)}.")

        sid = step.get("id")
        if not isinstance(sid, str) or not SLUG_RE.match(sid):
            res.errors.append(
                f"{label}.id must be a non-empty slug matching {SLUG_RE.pattern!r}, got {sid!r}."
            )
            valid_steps_for_graph = False
        elif sid in step_index_by_id:
            res.errors.append(f"Duplicate step id: {sid!r}.")
            valid_steps_for_graph = False
        else:
            step_index_by_id[sid] = idx
            label = f"step '{sid}'"

        do_text = step.get("do")
        if not isinstance(do_text, str) or not do_text.strip():
            res.errors.append(f"{label} is missing a non-empty 'do' string.")

        if "when" in step and (not isinstance(step["when"], str) or not step["when"].strip()):
            res.errors.append(f"{label}.when must be a non-empty string if provided.")

        if "min_level" in step:
            ml = step["min_level"]
            if not levels:
                res.errors.append(
                    f"{label} sets min_level={ml!r}, but top-level 'levels' is not declared."
                )
            elif ml not in levels:
                res.errors.append(
                    f"{label}.min_level {ml!r} is not in top-level 'levels' ({levels})."
                )

        if "max_visits" in step and not is_positive_int(step["max_visits"]):
            res.errors.append(
                f"{label}.max_visits must be a positive integer, got {step['max_visits']!r}."
            )

    # 4, 5, 6, 7. Backtrack rules validation (second pass once all step IDs are indexed)
    for idx, step in enumerate(steps):
        if not isinstance(step, dict):
            continue
        sid = step.get("id") if isinstance(step.get("id"), str) else f"steps[{idx}]"
        back_list = step.get("back")
        if back_list is None:
            continue
        if not isinstance(back_list, list):
            res.errors.append(f"step '{sid}'.back must be a list.")
            continue

        step_max_visits = step.get("max_visits") if is_positive_int(step.get("max_visits")) else default_max_visits

        for bidx, entry in enumerate(back_list):
            blabel = f"step '{sid}'.back[{bidx}]"
            if not isinstance(entry, dict):
                res.errors.append(f"{blabel} must be a mapping/object.")
                continue

            unknown_back = sorted(set(entry.keys()) - ALLOWED_BACK_KEYS)
            if unknown_back:
                res.warnings.append(f"{blabel} has unknown keys: {', '.join(unknown_back)}.")

            when_text = entry.get("when")
            if not isinstance(when_text, str) or not when_text.strip():
                res.errors.append(f"{blabel} must have a non-empty 'when' string.")

            goto = entry.get("goto")
            if not isinstance(goto, str) or goto not in step_index_by_id:
                res.errors.append(f"{blabel}.goto references unknown step id: {goto!r}.")
            else:
                target_idx = step_index_by_id[goto]
                if target_idx > idx:
                    res.warnings.append(
                        f"{blabel}.goto jumps forward from '{sid}' to '{goto}'; 'back' is intended for backtracking."
                    )
                else:
                    # Cycle detected (goto <= idx): require max_visits on source step or defaults
                    if step_max_visits is None:
                        res.errors.append(
                            f"step '{sid}' backtracks to '{goto}' (cycle) without 'max_visits' on the step or in 'defaults'."
                        )

            reset_keys = entry.get("reset")
            set_map = entry.get("set")
            has_state_mutation = False

            if reset_keys is not None:
                if not isinstance(reset_keys, list) or not all(isinstance(k, str) for k in reset_keys):
                    res.errors.append(f"{blabel}.reset must be a list of state key strings.")
                else:
                    if len(reset_keys) > 0:
                        has_state_mutation = True
                    for rk in reset_keys:
                        if state_keys and rk not in state_keys:
                            res.errors.append(
                                f"{blabel}.reset references undeclared state key: {rk!r}."
                            )

            if set_map is not None:
                if not isinstance(set_map, dict):
                    res.errors.append(f"{blabel}.set must be a mapping/object.")
                else:
                    if len(set_map) > 0:
                        has_state_mutation = True
                    for sk in set_map.keys():
                        if state_keys and sk not in state_keys:
                            res.errors.append(
                                f"{blabel}.set references undeclared state key: {sk!r}."
                            )

            if not has_state_mutation:
                res.warnings.append(
                    f"{blabel} has neither 'reset' nor 'set'; target step '{goto}' may auto-skip and loop."
                )

    if emit_mermaid and res.ok and valid_steps_for_graph:
        res.mermaid = render_mermaid(data)

    return res


def validate_file(path: Path, emit_mermaid: bool = False) -> ValidationResult:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        return ValidationResult(path=str(path), errors=[f"Failed to read file: {exc}"])

    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        return ValidationResult(path=str(path), errors=[f"YAML parse error: {exc}"])

    return validate_quest_data(data, path_label=str(path), emit_mermaid=emit_mermaid)


def collect_yaml_files(targets: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in targets:
        p = Path(raw)
        if p.is_dir():
            files.extend(sorted(list(p.glob("*.yaml")) + list(p.glob("*.yml"))))
        else:
            files.append(p)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate quest YAML macro-flow definitions and optionally emit Mermaid diagrams."
    )
    parser.add_argument(
        "paths",
        nargs="+",
        help="One or more quest YAML files or directories containing *.yaml files.",
    )
    parser.add_argument(
        "--mermaid",
        action="store_true",
        help="Render a Mermaid flowchart TD diagram for each valid quest file.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as failures (non-zero exit code).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Output validation results as JSON.",
    )
    args = parser.parse_args(argv)

    files = collect_yaml_files(args.paths)
    if not files:
        print("No YAML files found.", file=sys.stderr)
        return 1

    results = [validate_file(f, emit_mermaid=args.mermaid) for f in files]

    if args.as_json:
        print(json.dumps([r.to_dict() for r in results], indent=2, ensure_ascii=False))
    else:
        for res in results:
            status = "OK" if res.ok else "FAIL"
            print(f"[{status}] {res.path}")
            for err in res.errors:
                print(f"  ERROR: {err}")
            for warn in res.warnings:
                print(f"  WARN:  {warn}")
            if res.mermaid:
                print("\n```mermaid")
                print(res.mermaid)
                print("```\n")

    has_error = any(not r.ok for r in results)
    has_warn = any(bool(r.warnings) for r in results)
    if has_error or (args.strict and has_warn):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
