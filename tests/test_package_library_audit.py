"""Offline CLI tests for scripts/skill_library.py audit mode using synthetic fixtures."""
import hashlib
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from test_package_contract import png_fixture

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
    spec = importlib.util.spec_from_file_location("skill_library", ROOT / "scripts/skill_library.py")
    assert spec is not None and spec.loader is not None
    library = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(library)

ENTRYPOINT_SOURCE = (
    "from pathlib import Path\n"
    "Path(__file__).with_name('executed.marker').write_text('ran', encoding='utf-8')\n"
    "raise RuntimeError('audit must not execute entrypoints')\n"
)


def workspace_snapshot(workspace: Path) -> dict[str, str]:
    snapshot: dict[str, str] = {}
    for path in sorted(workspace.rglob("*")):
        rel = path.relative_to(workspace).as_posix()
        if path.is_symlink():
            snapshot[rel] = f"symlink:{path.readlink()}"
        elif path.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            snapshot[rel] = f"file:{digest}"
        elif path.is_dir():
            snapshot[rel] = "dir"
    return snapshot


class SkillLibraryAuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.hub = self.base / "hub"
        self.workspace = self.base / "workspace"
        self.workspace.mkdir()
        for relative in library.SHARED:
            target = self.hub / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)

    def write_catalog(self, members: list[dict]) -> Path:
        catalog = self.hub / "references/skill-library.json"
        catalog.parent.mkdir(parents=True, exist_ok=True)
        catalog.write_text(
            json.dumps({"schema_version": 1, "family": library.FAMILY, "members": members}),
            encoding="utf-8",
        )
        return catalog

    def make_checkout(
        self,
        directory_name: str,
        member: dict,
        *,
        manifest_overrides: dict | None = None,
        crlf_shared: bool = False,
    ) -> Path:
        checkout = self.workspace / directory_name
        manifest = {
            "schema_version": 1,
            "family": library.FAMILY,
            "repository": member["repository"],
            "skill_name": member["skill_name"],
            "private": member["private"],
            "kind": "usage-ledger",
            "network_mode": "local",
            "entrypoints": ["scripts/entry.py"],
            "example_inputs": ["examples/input.md"],
        }
        if manifest_overrides:
            manifest.update(manifest_overrides)
        for relative in (
            "LICENSE",
            "BRAND_ASSETS.md",
            "ONBOARDING.md",
            "requirements.txt",
            "agents/openai.yaml",
            "examples/input.md",
        ):
            target = checkout / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("demo\n", encoding="utf-8")
        entry = checkout / "scripts/entry.py"
        entry.parent.mkdir(parents=True, exist_ok=True)
        entry.write_text(ENTRYPOINT_SOURCE, encoding="utf-8")
        for relative in library.SHARED:
            target = checkout / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            content = (ROOT / relative).read_bytes()
            if crlf_shared:
                normalized = content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
                content = normalized.replace(b"\n", b"\r\n")
            target.write_bytes(content)
        (checkout / "README.md").write_text(
            "CompleteTech LLC Skills [Start here](ONBOARDING.md) [Contributing](CONTRIBUTING.md) assets/logo.png\n",
            encoding="utf-8",
        )
        (checkout / "SKILL.md").write_text(
            f"---\nname: {manifest['skill_name']}\n---\n",
            encoding="utf-8",
        )
        (checkout / "assets").mkdir(parents=True, exist_ok=True)
        (checkout / "assets/logo.png").write_bytes(png_fixture())
        (checkout / "skill-package.json").write_text(json.dumps(manifest), encoding="utf-8")
        return checkout

    def run_audit(self, *extra_args: str) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with patch.object(library, "ROOT", self.hub), redirect_stdout(out), redirect_stderr(err):
            code = library.main(["audit", "--workspace", str(self.workspace), *extra_args])
        return code, out.getvalue(), err.getvalue()

    def test_lookup_by_repository_directory_when_activation_key_differs(self):
        member = {
            "repository": "CompleteTech-Skills/alpha-ledger-skill",
            "skill_name": "alpha-ledger",
            "role": "ledger",
            "private": False,
        }
        self.write_catalog([member])
        checkout = self.make_checkout("alpha-ledger-skill", member)
        before = workspace_snapshot(self.workspace)

        code, stdout, stderr = self.run_audit()

        self.assertEqual(code, 0)
        self.assertEqual(stderr, "")
        self.assertEqual(stdout.strip(), "All 1 local skill packages match the shared contract")
        self.assertFalse((checkout / "scripts/executed.marker").exists())
        self.assertEqual(workspace_snapshot(self.workspace), before)

    def test_activation_directory_preferred_over_repository_directory(self):
        member = {
            "repository": "CompleteTech-Skills/alpha-ledger-skill",
            "skill_name": "alpha-ledger",
            "role": "ledger",
            "private": False,
        }
        self.write_catalog([member])
        activation_dir = self.make_checkout("alpha-ledger", member)
        repo_dir = self.make_checkout("alpha-ledger-skill", member)
        (repo_dir / "AGENTS.md").write_text("drifted content\n", encoding="utf-8")

        code, stdout, _ = self.run_audit()
        self.assertEqual(code, 0)
        self.assertEqual(stdout.strip(), "All 1 local skill packages match the shared contract")

        # Invert the drift: a broken activation directory must not fall back to the valid repo directory.
        (repo_dir / "AGENTS.md").write_bytes((self.hub / "AGENTS.md").read_bytes())
        (activation_dir / "AGENTS.md").write_text("drifted activation\n", encoding="utf-8")

        code, stdout, _ = self.run_audit()
        self.assertEqual(code, 1)
        self.assertEqual(stdout.strip(), "alpha-ledger: shared contract drift: AGENTS.md")

    def test_crlf_only_differences_in_shared_text_accepted(self):
        member = {
            "repository": "CompleteTech-Skills/crlf-demo-skill",
            "skill_name": "crlf-demo-skill",
            "role": "demo",
            "private": False,
        }
        self.write_catalog([member])
        self.make_checkout("crlf-demo-skill", member, crlf_shared=True)
        before = workspace_snapshot(self.workspace)

        code, stdout, stderr = self.run_audit()

        self.assertEqual(code, 0)
        self.assertEqual(stderr, "")
        self.assertEqual(stdout.strip(), "All 1 local skill packages match the shared contract")
        self.assertEqual(workspace_snapshot(self.workspace), before)

    def test_catalog_identity_and_visibility_mismatches_reported(self):
        member = {
            "repository": "CompleteTech-Skills/alpha-ledger-skill",
            "skill_name": "alpha-ledger",
            "role": "ledger",
            "private": False,
        }
        self.write_catalog([member])
        cases = (
            (
                "repository",
                {"repository": "CompleteTech-LLC/alpha-ledger-skill"},
                "alpha-ledger: catalog mismatch: repository",
            ),
            (
                "skill_name",
                {"skill_name": "alpha-ledger-skill"},
                "alpha-ledger: catalog mismatch: skill_name",
            ),
            (
                "private",
                {"private": True},
                "alpha-ledger: catalog mismatch: private",
            ),
        )
        for label, overrides, expected in cases:
            with self.subTest(field=label):
                checkout = self.workspace / member["skill_name"]
                if checkout.exists():
                    shutil.rmtree(checkout)
                self.make_checkout(member["skill_name"], member, manifest_overrides=overrides)
                code, stdout, _ = self.run_audit()
                self.assertEqual(code, 1)
                self.assertEqual(stdout.strip(), expected)

    def test_failed_checkout_does_not_hide_problems_in_another(self):
        first = {
            "repository": "CompleteTech-Skills/alpha-skill",
            "skill_name": "alpha-skill",
            "role": "alpha",
            "private": False,
        }
        second = {
            "repository": "CompleteTech-Skills/beta-skill",
            "skill_name": "beta-skill",
            "role": "beta",
            "private": False,
        }
        self.write_catalog([first, second])
        # Leave alpha-skill missing while beta-skill has shared contract drift.
        beta = self.make_checkout("beta-skill", second)
        (beta / "BRANDING.md").write_text("drifted branding\n", encoding="utf-8")

        code, stdout, _ = self.run_audit()

        self.assertEqual(code, 1)
        lines = stdout.strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("alpha-skill: "))
        self.assertEqual(lines[1], "beta-skill: shared contract drift: BRANDING.md")

    def test_private_entry_excluded_unless_explicitly_selected(self):
        public_member = {
            "repository": "CompleteTech-Skills/public-demo-skill",
            "skill_name": "public-demo-skill",
            "role": "public",
            "private": False,
        }
        private_member = {
            "repository": "CompleteTech-Skills/private-demo-skill",
            "skill_name": "private-demo-skill",
            "role": "private",
            "private": True,
        }
        self.write_catalog([public_member, private_member])
        self.make_checkout("public-demo-skill", public_member)

        # Without --include-private, the missing private checkout is ignored.
        code, stdout, _ = self.run_audit()
        self.assertEqual(code, 0)
        self.assertEqual(stdout.strip(), "All 1 local skill packages match the shared contract")
        self.assertNotIn("private-demo-skill", stdout)

        # With --include-private, the missing private checkout fails the audit.
        code, stdout, _ = self.run_audit("--include-private")
        self.assertEqual(code, 1)
        self.assertTrue(stdout.strip().startswith("private-demo-skill: "))

        # Once present and valid, --include-private audits both checkouts cleanly.
        self.make_checkout("private-demo-skill", private_member)
        code, stdout, _ = self.run_audit("--include-private")
        self.assertEqual(code, 0)
        self.assertEqual(stdout.strip(), "All 2 local skill packages match the shared contract")

    def test_escaping_symlink_checkout_reported_without_hiding_others(self):
        first = {
            "repository": "CompleteTech-Skills/escape-skill",
            "skill_name": "escape-skill",
            "role": "escape",
            "private": False,
        }
        second = {
            "repository": "CompleteTech-Skills/drift-skill",
            "skill_name": "drift-skill",
            "role": "drift",
            "private": False,
        }
        self.write_catalog([first, second])
        outside = self.base / "outside-checkout"
        outside.mkdir()
        link = self.workspace / "escape-skill"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except OSError as exc:
            self.skipTest(str(exc))
        drift = self.make_checkout("drift-skill", second)
        (drift / "CONTRIBUTING.md").write_text("drifted contributing\n", encoding="utf-8")

        code, stdout, _ = self.run_audit()

        self.assertEqual(code, 1)
        lines = stdout.strip().splitlines()
        self.assertEqual(
            lines,
            [
                "escape-skill: checkout escapes workspace",
                "drift-skill: shared contract drift: CONTRIBUTING.md",
            ],
        )

    def test_audit_requires_workspace_argument(self):
        self.write_catalog([
            {
                "repository": "CompleteTech-Skills/alpha-skill",
                "skill_name": "alpha-skill",
                "role": "alpha",
                "private": False,
            }
        ])
        out = io.StringIO()
        err = io.StringIO()
        with patch.object(library, "ROOT", self.hub), redirect_stdout(out), redirect_stderr(err):
            with self.assertRaises(SystemExit) as ctx:
                library.main(["audit"])
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("--workspace", err.getvalue())


if __name__ == "__main__":
    unittest.main()
