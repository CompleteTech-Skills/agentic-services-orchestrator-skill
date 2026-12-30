"""Offline checks for discovery links and canonical OpenClaw homepage validation."""

from __future__ import annotations

import importlib.util
import json
import re
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "scripts" / "validate_quality.py"
CANONICAL_HOMEPAGE = "https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill"
CANONICAL_OWNER_URL = "https://github.com/CompleteTech-Skills/"
PREVIOUS_OWNER_URL = "https://github.com/CompleteTech-LLC/"


def load_validate_quality():
    spec = importlib.util.spec_from_file_location("validate_quality_module", VALIDATOR_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError(f"Could not load {VALIDATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_skill_family_rows(text: str) -> dict[str, tuple[str, str, str]]:
    """Return {label: (url, responsibility, access)} for the specialist table."""
    rows: dict[str, tuple[str, str, str]] = {}
    pattern = re.compile(
        r"^\|\s*\[(?P<label>[^\]]+)\]\((?P<url>[^)]+)\)\s*\|\s*(?P<responsibility>[^|]+?)\s*\|\s*(?P<access>[^|]+?)\s*\|$"
    )
    for line in text.splitlines():
        match = pattern.match(line.strip())
        if match:
            rows[match.group("label")] = (
                match.group("url"),
                match.group("responsibility"),
                match.group("access"),
            )
    return rows


class DiscoveryLinksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.validator = load_validate_quality()

    def test_readme_and_skill_homepage_match_canonical(self) -> None:
        readme_text = (ROOT / "README.md").read_text(encoding="utf-8")
        match = re.search(r"(?m)^- Homepage:\s*(\S+)\s*$", readme_text)
        self.assertIsNotNone(match, "README.md must declare a Homepage line")
        assert match is not None
        self.assertEqual(match.group(1), CANONICAL_HOMEPAGE)

        skill_text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn(PREVIOUS_OWNER_URL, skill_text)
        frontmatter_match = re.match(r"^---\n(.*?)\n---", skill_text, re.DOTALL)
        self.assertIsNotNone(frontmatter_match, "SKILL.md must start with frontmatter")
        assert frontmatter_match is not None
        homepage_match = re.search(
            r"(?m)^\s+homepage:\s*(\S+)\s*$", frontmatter_match.group(1)
        )
        self.assertIsNotNone(homepage_match, "SKILL.md must declare its homepage")
        assert homepage_match is not None
        self.assertEqual(homepage_match.group(1), CANONICAL_HOMEPAGE)

    def test_onboarding_links_and_clone_use_canonical_repo(self) -> None:
        onboarding = (ROOT / "ONBOARDING.md").read_text(encoding="utf-8")
        self.assertIn(
            f"[Skill library]({CANONICAL_HOMEPAGE}/blob/main/references/skill-family.md)",
            onboarding,
        )
        self.assertIn(
            f"git clone {CANONICAL_HOMEPAGE}.git agentic-services-orchestrator-skill",
            onboarding,
        )
        self.assertNotIn(PREVIOUS_OWNER_URL, onboarding)
        self.assertIn("CompleteTech LLC", onboarding)

    def test_skill_family_links_match_catalog_basenames(self) -> None:
        catalog = json.loads((ROOT / "references" / "skill-library.json").read_text(encoding="utf-8"))
        catalog_basenames = {member["repository"].split("/", 1)[1] for member in catalog["members"]}

        family_text = (ROOT / "references" / "skill-family.md").read_text(encoding="utf-8")
        rows = parse_skill_family_rows(family_text)

        self.assertEqual(set(rows.keys()), catalog_basenames)
        self.assertNotIn(PREVIOUS_OWNER_URL, family_text)
        self.assertIn("CompleteTech LLC", family_text)

        for basename, (url, _, _) in rows.items():
            with self.subTest(repository=basename):
                self.assertEqual(url, f"{CANONICAL_OWNER_URL}{basename}")

        _, ledger_resp, ledger_access = rows["ai-usage-ledger-skill"]
        self.assertIn("activation key `ai-usage-ledger`", ledger_resp)
        self.assertEqual(ledger_access, "Public")

        _, _, cert_access = rows["agentic-certificate-skill"]
        self.assertEqual(cert_access, "Private; optional; existing access required")

    def test_catalog_and_manifest_identifiers_remain_unchanged(self) -> None:
        manifest = json.loads((ROOT / "skill-package.json").read_text(encoding="utf-8"))
        self.assertEqual(
            manifest["repository"],
            "CompleteTech-LLC/agentic-services-orchestrator-skill",
        )

        catalog = json.loads((ROOT / "references" / "skill-library.json").read_text(encoding="utf-8"))
        repos = {member["skill_name"]: member["repository"] for member in catalog["members"]}
        self.assertEqual(repos["ai-usage-ledger"], "CompleteTech-Skills/ai-usage-ledger-skill")
        self.assertEqual(
            repos["agentic-services-orchestrator-skill"],
            "CompleteTech-LLC/agentic-services-orchestrator-skill",
        )

    def test_homepage_validation_accepts_canonical(self) -> None:
        base_frontmatter = self.homepage_frontmatter(CANONICAL_HOMEPAGE)
        with mock.patch.object(self.validator, "frontmatter", return_value=base_frontmatter):
            self.validator.validate_clawhub_bundle()

    def test_homepage_validation_rejects_invalid_urls(self) -> None:
        invalid_homepages = [
            None,
            "",
            123,
            f"{PREVIOUS_OWNER_URL}agentic-services-orchestrator-skill",
            "https://github.com/Other-Org/agentic-services-orchestrator-skill",
            "https://github.com.evil.example/CompleteTech-Skills/agentic-services-orchestrator-skill",
            "https://evil-github.com/CompleteTech-Skills/agentic-services-orchestrator-skill",
            "https://github.io/CompleteTech-Skills/agentic-services-orchestrator-skill",
            "http://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill",
            f"{CANONICAL_OWNER_URL}other-skill",
            f"{CANONICAL_HOMEPAGE}-extra",
            f"{CANONICAL_HOMEPAGE}/",
            f"{CANONICAL_HOMEPAGE}.git",
            f"{CANONICAL_HOMEPAGE}/blob/main/README.md",
            f" {CANONICAL_HOMEPAGE}",
            f"{CANONICAL_HOMEPAGE} ",
        ]
        for bad_url in invalid_homepages:
            with self.subTest(homepage=bad_url):
                candidate = self.homepage_frontmatter(CANONICAL_HOMEPAGE)
                if bad_url is None:
                    candidate["metadata"]["openclaw"].pop("homepage", None)
                else:
                    candidate["metadata"]["openclaw"]["homepage"] = bad_url
                with mock.patch.object(self.validator, "frontmatter", return_value=candidate):
                    with self.assertRaisesRegex(RuntimeError, "homepage"):
                        self.validator.validate_clawhub_bundle()

    @staticmethod
    def homepage_frontmatter(homepage: object) -> dict[str, object]:
        return {
            "name": "agentic-services-orchestrator-skill",
            "description": "Synthetic test fixture for homepage validation.",
            "version": "1.0.0",
            "metadata": {
                "openclaw": {
                    "skillKey": "agentic-services-orchestrator-skill",
                    "homepage": homepage,
                    "requires": {"bins": ["python3"]},
                    "install": [
                        {"package": "pyyaml"},
                        {"package": "reportlab"},
                    ],
                }
            },
        }


if __name__ == "__main__":
    unittest.main()
