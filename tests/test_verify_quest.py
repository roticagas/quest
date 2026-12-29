import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import verify_quest as vq  # noqa: E402


def base_quest() -> dict:
    return {
        "name": "sample-quest",
        "version": 1,
        "levels": ["lv1", "lv2"],
        "defaults": {
            "on_else": "HOLD",
            "on_max_visits": "HOLD",
            "on_blocked": "HOLD",
            "max_visits": 3,
        },
        "state": {
            "level": "lv1",
            "spec_approved": False,
            "dirty_reason": None,
            "verified": {},
        },
        "steps": [
            {
                "id": "align",
                "when": "!state.spec_approved",
                "do": "Align on scope",
            },
            {
                "id": "build",
                "when": "state.dirty_reason is non-empty",
                "do": "Build code",
                "back": [
                    {
                        "when": "Spec wrong",
                        "goto": "align",
                        "reset": ["spec_approved"],
                    }
                ],
            },
            {
                "id": "unit_test",
                "min_level": "lv2",
                "max_visits": 2,
                "when": "state.verified.unit_test != current_git_sha",
                "do": "Run unit tests",
                "back": [
                    {
                        "when": "Tests fail",
                        "goto": "build",
                        "set": {"dirty_reason": "<failure>"},
                    }
                ],
            },
        ],
    }


class TestVerifyQuest(unittest.TestCase):
    def test_valid_quest_and_mermaid(self) -> None:
        res = vq.validate_quest_data(base_quest(), emit_mermaid=True)
        self.assertTrue(res.ok, res.errors)
        self.assertEqual(res.warnings, [])
        self.assertIsNotNone(res.mermaid)
        assert res.mermaid is not None
        self.assertIn("flowchart TD", res.mermaid)
        self.assertIn('unit_test["unit_test (lv2+)"]', res.mermaid)
        self.assertIn('unit_test -.->|"Tests fail"| build', res.mermaid)
        self.assertIn("unit_test --> END", res.mermaid)

    def test_missing_required_keys(self) -> None:
        res = vq.validate_quest_data({"name": "x"})
        self.assertFalse(res.ok)
        self.assertTrue(any("version" in e for e in res.errors))
        self.assertTrue(any("steps" in e for e in res.errors))

    def test_duplicate_and_bad_step_id(self) -> None:
        q = base_quest()
        q["steps"][1]["id"] = "align"
        q["steps"][2]["id"] = "Bad ID!"
        res = vq.validate_quest_data(q)
        self.assertFalse(res.ok)
        self.assertTrue(any("Duplicate step id" in e for e in res.errors))
        self.assertTrue(any("non-empty slug" in e for e in res.errors))

    def test_invalid_min_level_and_state_level(self) -> None:
        q = base_quest()
        q["state"]["level"] = "lv9"
        q["steps"][2]["min_level"] = "lv3"
        res = vq.validate_quest_data(q)
        self.assertFalse(res.ok)
        self.assertTrue(any("state.level" in e for e in res.errors))
        self.assertTrue(any("min_level" in e for e in res.errors))

    def test_unknown_goto_target(self) -> None:
        q = base_quest()
        q["steps"][1]["back"][0]["goto"] = "ghost"
        res = vq.validate_quest_data(q)
        self.assertFalse(res.ok)
        self.assertTrue(any("unknown step id" in e for e in res.errors))

    def test_forward_goto_warns(self) -> None:
        q = base_quest()
        q["steps"][0]["back"] = [
            {"when": "jump ahead", "goto": "unit_test", "set": {"dirty_reason": "x"}}
        ]
        res = vq.validate_quest_data(q)
        self.assertTrue(res.ok, res.errors)
        self.assertTrue(any("jumps forward" in w for w in res.warnings))

    def test_cycle_without_max_visits_fails(self) -> None:
        q = base_quest()
        del q["defaults"]["max_visits"]
        res = vq.validate_quest_data(q)
        self.assertFalse(res.ok)
        self.assertTrue(any("without 'max_visits'" in e for e in res.errors))

    def test_back_without_reset_or_set_warns(self) -> None:
        q = base_quest()
        q["steps"][1]["back"] = [{"when": "Spec wrong", "goto": "align"}]
        res = vq.validate_quest_data(q)
        self.assertTrue(res.ok, res.errors)
        self.assertTrue(any("neither 'reset' nor 'set'" in w for w in res.warnings))

    def test_undeclared_state_key_in_reset_or_set_fails(self) -> None:
        q = base_quest()
        q["steps"][1]["back"][0]["reset"] = ["not_in_state"]
        q["steps"][2]["back"][0]["set"] = {"unknown_flag": True}
        res = vq.validate_quest_data(q)
        self.assertFalse(res.ok)
        self.assertTrue(any("not_in_state" in e for e in res.errors))
        self.assertTrue(any("unknown_flag" in e for e in res.errors))

    def test_bundled_templates_are_valid(self) -> None:
        templates_dir = ROOT / "templates"
        yaml_files = sorted(templates_dir.glob("*.yaml"))
        self.assertGreaterEqual(len(yaml_files), 2)
        for path in yaml_files:
            res = vq.validate_file(path, emit_mermaid=True)
            self.assertTrue(res.ok, f"{path.name} failed: {res.errors}")
            self.assertEqual(res.warnings, [], f"{path.name} warnings: {res.warnings}")
            self.assertIsNotNone(res.mermaid)


if __name__ == "__main__":
    unittest.main()
