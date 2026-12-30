"""Offline workflow-selection checks for scripts/validate_state.py."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validate_state_selection", ROOT / "scripts/validate_state.py")
assert SPEC and SPEC.loader
state_check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(state_check)

try:
    import yaml
except ImportError:  # package-contract checks run without PyYAML
    yaml = None

APPROVAL_STATES = [
    "unknown",
    "draft",
    "requested",
    "partial",
    "approved",
    "rejected",
    "expired",
    "superseded",
    "blocked",
    "conditional",
]


def make_workflow(workflow_type: str, gate_id: str) -> dict:
    return {
        "workflow_type": workflow_type,
        "stages": [{"id": "draft"}, {"id": "review"}],
        "allowed_transitions": [{"from": "draft", "to": "review", "when": "ready"}],
        "gates": [{"gate_id": gate_id}],
        "gated_actions": [],
        "approval_states": list(APPROVAL_STATES),
        "terminal_states": [],
    }


def make_state(workflow_type: str, gate_id: str, workflow_definition=...) -> dict:
    state = {
        "workflow_type": workflow_type,
        "approvals": {
            gate_id: {
                "status": "unknown",
                "approved_by": "TBD",
                "approved_at": "TBD",
                "permits": [],
            }
        },
        "state_transitions": [{"from": "draft", "to": "review", "when": "ready"}],
        "active_tracks": [],
        "artifact_versions": [],
    }
    if workflow_definition is not ...:
        state["workflow_definition"] = workflow_definition
    return state


def snapshot_tree(root: Path) -> dict[str, bytes | None]:
    entries: dict[str, bytes | None] = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            entries[rel] = os.readlink(path).encode("utf-8")
        elif path.is_file():
            entries[rel] = path.read_bytes()
        else:
            entries[rel] = None
    return entries


def run_cli(argv: list[str]) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = state_check.main(argv)
    return code, buf.getvalue()


class WorkflowSelectionJsonTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.pkg = self.base / "pkg"
        self.cwd = self.base / "elsewhere"
        self.outside = self.base / "outside"
        (self.pkg / "references").mkdir(parents=True)
        self.cwd.mkdir()
        self.outside.mkdir()

        self.default_rel = "references/default-workflow.json"
        self.alt_rel = "references/alt-workflow.json"
        self.override_path = self.outside / "override-workflow.json"
        self.outside_declared = self.outside / "escaped-workflow.json"

        self.default_wf = make_workflow("synthetic-default", "default_gate")
        self.alt_wf = make_workflow("synthetic-alt", "alt_gate")
        self.override_wf = make_workflow("synthetic-override", "override_gate")

        (self.pkg / self.default_rel).write_text(json.dumps(self.default_wf), encoding="utf-8")
        (self.pkg / self.alt_rel).write_text(json.dumps(self.alt_wf), encoding="utf-8")
        self.override_path.write_text(json.dumps(self.override_wf), encoding="utf-8")
        self.outside_declared.write_text(json.dumps(self.alt_wf), encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run_in_pkg(self, argv: list[str], cwd: Path | None = None, default_workflow: str | None = None) -> tuple[int, str]:
        target_default = self.default_rel if default_workflow is None else default_workflow
        with (
            mock.patch.object(state_check, "ROOT", self.pkg),
            mock.patch.object(state_check, "DEFAULT_WORKFLOW", target_default),
            contextlib.chdir(cwd or self.cwd),
        ):
            return run_cli(argv)

    def _write_json(self, path: Path, payload) -> Path:
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_default_selection_bare_and_unset_values(self) -> None:
        cases = [
            ("bare_absent", make_state("synthetic-default", "default_gate")),
            ("bare_none", make_state("synthetic-default", "default_gate", workflow_definition=None)),
            ("bare_empty", make_state("synthetic-default", "default_gate", workflow_definition="")),
            ("bare_tbd", make_state("synthetic-default", "default_gate", workflow_definition="TBD")),
            ("wrapped_project_state", {"project_state": make_state("synthetic-default", "default_gate")}),
            ("wrapped_workflow_generation", {"workflow_generation": make_state("synthetic-default", "default_gate")}),
        ]
        for label, document in cases:
            with self.subTest(case=label):
                state_path = self._write_json(self.cwd / f"{label}.json", document)
                code, output = self._run_in_pkg([str(state_path)])
                self.assertEqual(code, 0, output)
                self.assertIn("State OK against synthetic-default", output)

    def test_relative_workflow_definition_resolves_against_package_root_from_other_cwd(self) -> None:
        # Place a decoy file with the same relative path under cwd to ensure cwd is not used.
        decoy = self.cwd / self.alt_rel
        decoy.parent.mkdir(parents=True, exist_ok=True)
        decoy.write_text(json.dumps(make_workflow("wrong-cwd-workflow", "alt_gate")), encoding="utf-8")

        for label, document in (
            ("bare", make_state("synthetic-alt", "alt_gate", workflow_definition=self.alt_rel)),
            (
                "wrapped_project_state",
                {"project_state": make_state("synthetic-alt", "alt_gate", workflow_definition=self.alt_rel)},
            ),
            (
                "wrapped_workflow_generation",
                {"workflow_generation": make_state("synthetic-alt", "alt_gate", workflow_definition=self.alt_rel)},
            ),
        ):
            with self.subTest(case=label):
                state_path = self._write_json(self.cwd / f"rel_{label}.json", document)
                code, output = self._run_in_pkg([str(state_path)], cwd=self.cwd)
                self.assertEqual(code, 0, output)
                self.assertIn("State OK against synthetic-alt", output)
                self.assertNotIn("wrong-cwd-workflow", output)

    def test_explicit_workflow_overrides_missing_and_outside_declarations(self) -> None:
        for label, declared in (
            ("missing_declared", "references/does-not-exist.json"),
            ("outside_relative", "../outside/escaped-workflow.json"),
            ("outside_absolute", str(self.outside_declared)),
        ):
            with self.subTest(case=label):
                state_path = self._write_json(
                    self.cwd / f"override_{label}.json",
                    {"project_state": make_state("synthetic-override", "override_gate", workflow_definition=declared)},
                )
                code, output = self._run_in_pkg([str(state_path), "--workflow", str(self.override_path)])
                self.assertEqual(code, 0, output)
                self.assertIn("State OK against synthetic-override", output)

    def test_workflow_type_mismatch_reports_selected_workflow_and_exits_one(self) -> None:
        # State matches alt_wf's gate but declares default_wf's workflow_type while selecting alt_wf.
        state_path = self._write_json(
            self.cwd / "mismatch.json",
            make_state("synthetic-default", "alt_gate", workflow_definition=self.alt_rel),
        )
        code, output = self._run_in_pkg([str(state_path)])
        self.assertEqual(code, 1, output)
        self.assertIn(
            "VIOLATION [workflow_type_mismatch] state declares 'synthetic-default', definition is 'synthetic-alt'",
            output,
        )
        self.assertNotIn("State OK", output)

    def test_missing_and_outside_definitions_return_two_without_success(self) -> None:
        cases = [
            (
                "missing_default",
                self._write_json(self.cwd / "missing_default.json", make_state("synthetic-default", "default_gate")),
                [],
                "references/no-default.json",
            ),
            (
                "missing_declared",
                self._write_json(
                    self.cwd / "missing_declared.json",
                    make_state("synthetic-alt", "alt_gate", workflow_definition="references/missing.json"),
                ),
                [],
                None,
            ),
            (
                "outside_relative",
                self._write_json(
                    self.cwd / "outside_rel.json",
                    make_state("synthetic-alt", "alt_gate", workflow_definition="../outside/escaped-workflow.json"),
                ),
                [],
                None,
            ),
            (
                "outside_absolute",
                self._write_json(
                    self.cwd / "outside_abs.json",
                    make_state("synthetic-alt", "alt_gate", workflow_definition=str(self.outside_declared)),
                ),
                [],
                None,
            ),
            (
                "missing_explicit_workflow",
                self._write_json(self.cwd / "missing_cli_wf.json", make_state("synthetic-default", "default_gate")),
                ["--workflow", str(self.outside / "missing.json")],
                None,
            ),
        ]
        for label, state_path, extra_args, default_override in cases:
            with self.subTest(case=label):
                code, output = self._run_in_pkg([str(state_path), *extra_args], default_workflow=default_override)
                self.assertEqual(code, 2, output)
                self.assertIn("ERROR", output)
                self.assertNotIn("State OK", output)

    def test_symlink_escaping_package_returns_two_without_success(self) -> None:
        link = self.pkg / "references" / "link-outside.json"
        try:
            link.symlink_to(self.outside_declared)
        except OSError:
            self.skipTest("symlinks unavailable in this environment")
        state_path = self._write_json(
            self.cwd / "symlink.json",
            make_state("synthetic-alt", "alt_gate", workflow_definition="references/link-outside.json"),
        )
        code, output = self._run_in_pkg([str(state_path)])
        self.assertEqual(code, 2, output)
        self.assertIn("ERROR", output)
        self.assertNotIn("State OK", output)

    def test_non_mapping_state_and_workflow_documents_return_two(self) -> None:
        valid_state = self._write_json(
            self.cwd / "valid_state.json",
            make_state("synthetic-default", "default_gate"),
        )
        for label, payload in (("list", []), ("string", "not-a-mapping"), ("null", None), ("number", 42)):
            with self.subTest(kind="state", payload=label):
                bad_state = self._write_json(self.cwd / f"bad_state_{label}.json", payload)
                code, output = self._run_in_pkg([str(bad_state)])
                self.assertEqual(code, 2, output)
                self.assertIn("ERROR", output)
                self.assertNotIn("State OK", output)

            with self.subTest(kind="workflow", payload=label):
                bad_wf = self._write_json(self.cwd / f"bad_wf_{label}.json", payload)
                code, output = self._run_in_pkg([str(valid_state), "--workflow", str(bad_wf)])
                self.assertEqual(code, 2, output)
                self.assertIn("ERROR", output)
                self.assertNotIn("State OK", output)

    def test_repeated_checks_do_not_modify_files_or_directories(self) -> None:
        ok_state = self._write_json(
            self.cwd / "ok_state.json",
            {"project_state": make_state("synthetic-alt", "alt_gate", workflow_definition=self.alt_rel)},
        )
        bad_state = self._write_json(
            self.cwd / "mismatch_state.json",
            make_state("synthetic-default", "alt_gate", workflow_definition=self.alt_rel),
        )
        missing_state = self._write_json(
            self.cwd / "missing_state.json",
            make_state("synthetic-override", "override_gate", workflow_definition="references/missing.json"),
        )
        before = snapshot_tree(self.base)

        for _ in range(2):
            self.assertEqual(self._run_in_pkg([str(ok_state)])[0], 0)
            self.assertEqual(self._run_in_pkg([str(bad_state)])[0], 1)
            self.assertEqual(self._run_in_pkg([str(missing_state)])[0], 2)
            self.assertEqual(self._run_in_pkg([str(missing_state), "--workflow", str(self.override_path)])[0], 0)

        after = snapshot_tree(self.base)
        self.assertEqual(after, before)


@unittest.skipIf(yaml is None, "PyYAML not installed")
class WorkflowSelectionYamlTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.pkg = self.base / "pkg"
        self.cwd = self.base / "elsewhere"
        self.outside = self.base / "outside"
        (self.pkg / "references").mkdir(parents=True)
        self.cwd.mkdir()
        self.outside.mkdir()

        self.default_path = self.pkg / state_check.DEFAULT_WORKFLOW
        self.alt_rel = "references/alt-workflow.yaml"
        self.alt_path = self.pkg / self.alt_rel
        self.override_path = self.outside / "override-workflow.yaml"

        self.default_path.write_text(
            yaml.safe_dump(make_workflow("yaml-default", "default_gate")),
            encoding="utf-8",
        )
        self.alt_path.write_text(
            yaml.safe_dump(make_workflow("yaml-alt", "alt_gate")),
            encoding="utf-8",
        )
        self.override_path.write_text(
            yaml.safe_dump(make_workflow("yaml-override", "override_gate")),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run_in_pkg(self, argv: list[str]) -> tuple[int, str]:
        with mock.patch.object(state_check, "ROOT", self.pkg), contextlib.chdir(self.cwd):
            return run_cli(argv)

    def test_yaml_default_relative_override_mismatch_and_read_only(self) -> None:
        bare_default = self.cwd / "default.yaml"
        bare_default.write_text(
            yaml.safe_dump(make_state("yaml-default", "default_gate")),
            encoding="utf-8",
        )
        wrapped_alt = self.cwd / "alt.yaml"
        wrapped_alt.write_text(
            yaml.safe_dump({"workflow_generation": make_state("yaml-alt", "alt_gate", workflow_definition=self.alt_rel)}),
            encoding="utf-8",
        )
        override_state = self.cwd / "override.yaml"
        override_state.write_text(
            yaml.safe_dump(
                {"project_state": make_state("yaml-override", "override_gate", workflow_definition="references/missing.yaml")}
            ),
            encoding="utf-8",
        )
        mismatch_state = self.cwd / "mismatch.yaml"
        mismatch_state.write_text(
            yaml.safe_dump(make_state("yaml-default", "alt_gate", workflow_definition=self.alt_rel)),
            encoding="utf-8",
        )
        before = snapshot_tree(self.base)

        code, out = self._run_in_pkg([str(bare_default)])
        self.assertEqual(code, 0, out)
        self.assertIn("State OK against yaml-default", out)

        code, out = self._run_in_pkg([str(wrapped_alt)])
        self.assertEqual(code, 0, out)
        self.assertIn("State OK against yaml-alt", out)

        code, out = self._run_in_pkg([str(override_state), "--workflow", str(self.override_path)])
        self.assertEqual(code, 0, out)
        self.assertIn("State OK against yaml-override", out)

        code, out = self._run_in_pkg([str(mismatch_state)])
        self.assertEqual(code, 1, out)
        self.assertIn(
            "VIOLATION [workflow_type_mismatch] state declares 'yaml-default', definition is 'yaml-alt'",
            out,
        )
        self.assertNotIn("State OK", out)

        self.assertEqual(snapshot_tree(self.base), before)

    def test_yaml_non_mapping_and_outside_declaration_return_two(self) -> None:
        bad_state = self.cwd / "list_state.yaml"
        bad_state.write_text("- item\n", encoding="utf-8")
        outside_state = self.cwd / "outside.yaml"
        outside_state.write_text(
            yaml.safe_dump(
                make_state("yaml-override", "override_gate", workflow_definition="../outside/override-workflow.yaml")
            ),
            encoding="utf-8",
        )
        for path in (bad_state, outside_state):
            with self.subTest(path=path.name):
                code, out = self._run_in_pkg([str(path)])
                self.assertEqual(code, 2, out)
                self.assertIn("ERROR", out)
                self.assertNotIn("State OK", out)


if __name__ == "__main__":
    unittest.main()
