"""Offline checks for SKILL.md size, moved references, activation key, and approval schema."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - optional dependency
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "SKILL.md"
MANIFEST_PATH = ROOT / "skill-package.json"
OPENAI_YAML_PATH = ROOT / "agents" / "openai.yaml"
AGENTS_README_PATH = ROOT / "agents" / "README.md"
HANDOFF_REF = "references/project-state-handoff.md"
EXAMPLES_REF = "references/workflow-examples.md"

EXPECTED_APPROVAL_FIELDS = (
    "commercial",
    "legal_or_contract",
    "security",
    "external_send",
    "public_proof",
    "billing",
    "client_authority",
)
EXPECTED_APPROVAL_KEYS = (
    "status",
    "approved_by",
    "approved_at",
    "evidence",
    "permits",
    "remaining_blockers",
)
EXPECTED_APPROVAL_STATUSES = (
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
)
MAX_SKILL_CHARS = 15_000


def parse_frontmatter_text(text: str) -> str:
    match = re.match(r"\A---\n(.*?)\n---(?:\n|\Z)", text, re.DOTALL)
    if not match:
        raise AssertionError("SKILL.md must start with YAML frontmatter")
    return match.group(1)


def parse_simple_name(frontmatter_text: str) -> str:
    match = re.search(r"(?m)^name:\s*['\"]?([a-z0-9-]+)['\"]?\s*$", frontmatter_text)
    if not match:
        raise AssertionError("SKILL.md frontmatter missing simple name scalar")
    return match.group(1)


def extract_yaml_block(markdown_text: str) -> str:
    match = re.search(r"```yaml\n(.*?)\n```", markdown_text, re.DOTALL)
    if not match:
        raise AssertionError("Expected a fenced yaml code block")
    return match.group(1)


class SkillGuidanceTests(unittest.TestCase):
    def test_skill_md_is_under_size_target_and_ascii(self):
        text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertTrue(text.isascii(), "SKILL.md must contain only ASCII characters")
        self.assertLess(
            len(text),
            MAX_SKILL_CHARS,
            f"SKILL.md is {len(text)} chars, expected under {MAX_SKILL_CHARS}",
        )

    def test_moved_references_linked_and_resolve(self):
        skill_text = SKILL_PATH.read_text(encoding="utf-8")
        for rel in (HANDOFF_REF, EXAMPLES_REF, "agents/README.md"):
            with self.subTest(reference=rel):
                self.assertIn(rel, skill_text, f"SKILL.md must link to {rel}")
                target = (ROOT / rel).resolve()
                self.assertTrue(target.is_relative_to(ROOT.resolve()))
                self.assertTrue(target.is_file(), f"Missing reference file: {rel}")
                self.assertGreater(target.stat().st_size, 0, f"Empty reference file: {rel}")

        # Verify inline links and backticked local references in SKILL.md resolve inside the repo.
        refs = set(re.findall(r"(?:references|agents)/[A-Za-z0-9_.-]+", skill_text))
        for rel in sorted(refs):
            with self.subTest(path=rel):
                target = (ROOT / rel).resolve()
                self.assertTrue(target.is_relative_to(ROOT.resolve()))
                self.assertTrue(target.is_file(), f"SKILL.md references missing file: {rel}")

    def test_unresolved_questions_removed(self):
        skill_text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertNotIn("## Unresolved Questions", skill_text)

    def test_core_retains_required_pins_and_commands(self):
        skill_text = SKILL_PATH.read_text(encoding="utf-8")
        for token in (
            "reportlab==4.5.1",
            "pyyaml==6.0.3",
            "pypdfium2==5.8.0",
            "pillow==13.0.0",
            "scripts/validate_state.py",
            "scripts/render_pdf.py",
            "TBD",
            "completetech_services",
        ):
            with self.subTest(token=token):
                self.assertIn(token, skill_text)

    def test_state_validation_covers_final_output_terminal_state_and_external_action(self):
        skill_text = SKILL_PATH.read_text(encoding="utf-8")
        routing_step = next(line for line in skill_text.splitlines() if line.startswith("6. **Validate"))
        validation_section = skill_text.split("## Evidence, State Validation, and Stop Conditions", 1)[1]
        for text in (routing_step, validation_section):
            with self.subTest(location="routing step" if text == routing_step else "validation section"):
                self.assertIn("final output, terminal state, or external action", text)

    def test_activation_key_agreement_without_yaml(self):
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        skill_name = manifest["skill_name"]
        frontmatter_text = parse_frontmatter_text(SKILL_PATH.read_text(encoding="utf-8"))
        self.assertEqual(parse_simple_name(frontmatter_text), skill_name)

        openai_text = OPENAI_YAML_PATH.read_text(encoding="utf-8")
        self.assertIn(f"${skill_name}", openai_text)
        self.assertIn("allow_implicit_invocation: false", openai_text)
        self.assertIn("Codex", openai_text)

        agents_readme = AGENTS_README_PATH.read_text(encoding="utf-8")
        self.assertIn(skill_name, agents_readme)
        self.assertIn("Codex", agents_readme)
        self.assertIn("allow_implicit_invocation", agents_readme)

    @unittest.skipIf(yaml is None, "PyYAML is not installed")
    def test_activation_key_and_codex_policy_yaml(self):
        assert yaml is not None
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        skill_name = manifest["skill_name"]

        frontmatter_data = yaml.safe_load(parse_frontmatter_text(SKILL_PATH.read_text(encoding="utf-8")))
        self.assertIsInstance(frontmatter_data, dict)
        self.assertEqual(frontmatter_data.get("name"), skill_name)
        openclaw = (frontmatter_data.get("metadata") or {}).get("openclaw") or {}
        self.assertEqual(openclaw.get("skillKey"), skill_name)

        openai_data = yaml.safe_load(OPENAI_YAML_PATH.read_text(encoding="utf-8"))
        self.assertIsInstance(openai_data, dict)
        self.assertIn(f"${skill_name}", openai_data["interface"]["default_prompt"])
        self.assertIs(openai_data["policy"]["allow_implicit_invocation"], False)

    @unittest.skipIf(yaml is None, "PyYAML is not installed")
    def test_extracted_handoff_template_retains_approval_fields(self):
        assert yaml is not None
        handoff_text = (ROOT / HANDOFF_REF).read_text(encoding="utf-8")
        data = yaml.safe_load(extract_yaml_block(handoff_text))
        self.assertIsInstance(data, dict)
        project_state = data.get("project_state")
        self.assertIsInstance(project_state, dict)
        approvals = project_state.get("approvals")
        self.assertIsInstance(approvals, dict)
        self.assertEqual(set(approvals.keys()), set(EXPECTED_APPROVAL_FIELDS))
        for field in EXPECTED_APPROVAL_FIELDS:
            with self.subTest(approval_field=field):
                record = approvals[field]
                self.assertIsInstance(record, dict)
                for key in EXPECTED_APPROVAL_KEYS:
                    self.assertIn(key, record)
        for status in EXPECTED_APPROVAL_STATUSES:
            with self.subTest(status=status):
                self.assertIn(f"`{status}`", handoff_text)

    def test_workflow_examples_present(self):
        examples_text = (ROOT / EXAMPLES_REF).read_text(encoding="utf-8")
        self.assertIn("Lead to scoped proposal", examples_text)
        self.assertIn("Reopened launch approval", examples_text)
        self.assertIn("Non-services example", examples_text)


if __name__ == "__main__":
    unittest.main()
