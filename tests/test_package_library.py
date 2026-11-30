"""Offline tests for library selection and non-executing installation plans."""
import importlib.util
import io
import json
import shutil
import shlex
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from test_package_contract import png_fixture

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
    spec = importlib.util.spec_from_file_location("skill_library", ROOT / "scripts/skill_library.py")
    assert spec is not None and spec.loader is not None
    library = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(library)


class SkillLibraryTests(unittest.TestCase):
    def test_public_default_and_private_opt_in(self):
        path = ROOT / "references/skill-library.json"
        public = library.load_members(path)
        self.assertEqual(len(public), 12)
        self.assertTrue(all(not member["private"] for member in public))
        self.assertEqual(len(library.load_members(path, True)), 13)

    def test_posix_plan_installs_ledger_under_activation_key_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "client's data"
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(library.main(["plan", "--destination", str(destination)]), 0)
            commands = [shlex.split(line) for line in output.getvalue().splitlines() if line.startswith("git ")]
            self.assertIn([
                "git", "clone", "--", "https://github.com/CompleteTech-Skills/ai-usage-ledger-skill.git",
                str(destination / "ai-usage-ledger"),
            ], commands)
            self.assertNotIn("agentic-certificate-skill.git", output.getvalue())
            self.assertFalse(destination.exists())

    def test_powershell_plan_quotes_literal_paths_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "client's $data"
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(library.main(["plan", "--shell", "powershell", "--destination", str(target)]), 0)
            self.assertIn("client''s $data", output.getvalue())
            self.assertIn("New-Item", output.getvalue())
            self.assertFalse(target.exists())

    def test_control_characters_rejected(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(library.main(["plan", "--destination", "bad\ncommand"]), 1)

    def test_invalid_catalog_members_report_the_reason(self):
        member = library.load_members(ROOT / "references/skill-library.json")[0]
        cases = (
            ([member, member], "duplicate repository or skill name"),
            ([{**member, "skill_name": "../escape"}], "invalid skill name"),
            ([{**member, "private": "false"}], "invalid visibility or role"),
            ([{**member, "repository": "CompleteTech-Skills/other"}], "repository and skill name mismatch"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            for members, reason in cases:
                with self.subTest(reason=reason):
                    path.write_text(json.dumps(dict(schema_version=1, family=library.FAMILY, members=members)), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, reason):
                        library.load_members(path)

    def test_valid_checkout_and_shared_drift(self):
        member = library.load_members(ROOT / "references/skill-library.json")[0]
        drift_paths = ("CONTRIBUTING.md", "BRANDING.md", "AGENTS.md", ".editorconfig", ".github/PULL_REQUEST_TEMPLATE.md")
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            checkout = workspace / member["skill_name"]
            manifest = dict(schema_version=1, family=library.FAMILY,
                            repository=member["repository"], skill_name=member["skill_name"],
                            private=member["private"], kind="usage-ledger", network_mode="operator-selected-hosts",
                            entrypoints=["scripts/entry.py"], example_inputs=["examples/input.md"])
            for relative in ("README.md", "SKILL.md", "LICENSE", "BRAND_ASSETS.md", "ONBOARDING.md", "requirements.txt", "agents/openai.yaml", "scripts/entry.py", "examples/input.md"):
                target = checkout / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("demo", encoding="utf-8")
            for relative in sorted(set(library.SHARED).union(drift_paths)):
                target = checkout / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
            (checkout / "README.md").write_text("CompleteTech LLC Skills [Start here](ONBOARDING.md) [Contributing](CONTRIBUTING.md) assets/logo.png", encoding="utf-8")
            (checkout / "SKILL.md").write_text("---\nname: ai-usage-ledger\n---\n", encoding="utf-8")
            (checkout / "assets").mkdir()
            (checkout / "assets/logo.png").write_bytes(png_fixture())
            (checkout / "skill-package.json").write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(library.audit([member], workspace), [])
            for relative in drift_paths:
                with self.subTest(path=relative):
                    target = checkout / relative
                    original = target.read_bytes()
                    target.write_bytes(original + b"\n# fixture drift\n")
                    self.assertEqual(library.audit([member], workspace), [f"ai-usage-ledger: shared contract drift: {relative}"])
                    target.write_bytes(original)

    def test_duplicate_catalog_visibility_keys_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            path.write_text('{"schema_version":1,"family":"completetech-skills","members":[{"repository":"CompleteTech-LLC/demo","skill_name":"demo","role":"demo","private":true,"private":false}]}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                library.load_members(path)

    def test_missing_checkouts_fail_audit(self):
        members = library.load_members(ROOT / "references/skill-library.json")
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(len(library.audit(members, Path(tmp))), 12)


if __name__ == "__main__":
    unittest.main()
