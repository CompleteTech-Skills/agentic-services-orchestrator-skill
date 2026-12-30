"""Synthetic approval-gate checks for both bundled workflow adapters via validate_state.py."""
from __future__ import annotations

import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "scripts" / "validate_state.py"
SERVICES_WORKFLOW = "references/completetech-services-workflow.yaml"
HIRING_WORKFLOW = "references/hiring-pipeline-workflow.yaml"

SERVICES_FIELDS = (
    "commercial",
    "legal_or_contract",
    "billing",
    "external_send",
    "public_proof",
    "client_authority",
    "security",
)
HIRING_FIELDS = (
    "hiring_manager_approval",
    "compensation_approval",
    "legal_or_hr_approval",
    "privacy_or_security_review",
)

try:
    import yaml
except ImportError:  # package-contract checks can run without PyYAML
    yaml = None


def approval(
    status: str = "unknown",
    by: str = "TBD",
    at: str = "TBD",
    permits: list[str] | tuple[str, ...] = (),
) -> dict[str, Any]:
    return {
        "status": status,
        "approved_by": by,
        "approved_at": at,
        "permits": list(permits),
    }


def approved(owner: str, date: str = "2026-07-01") -> dict[str, Any]:
    return approval("approved", owner, date)


def services_state(**overrides: Any) -> dict[str, Any]:
    state: dict[str, Any] = {
        "approvals": {field: approval() for field in SERVICES_FIELDS},
        "state_transitions": [],
        "active_tracks": [],
        "artifact_versions": [],
    }
    state.update(overrides)
    return state


def hiring_state(**overrides: Any) -> dict[str, Any]:
    state: dict[str, Any] = {
        "workflow_type": "hiring_pipeline",
        "workflow_definition": HIRING_WORKFLOW,
        "approvals": {field: approval() for field in HIRING_FIELDS},
        "state_transitions": [],
        "active_tracks": [],
        "artifact_versions": [],
    }
    state.update(overrides)
    return state


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_cli(
    state: dict[str, Any],
    *,
    actions: list[str] | tuple[str, ...] = (),
    workflow: str | Path | None = None,
    filename: str = "project_state.yaml",
    wrapper: str = "project_state",
) -> subprocess.CompletedProcess[str]:
    assert yaml is not None
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        state_file = tmp_path / filename
        payload = {wrapper: state} if wrapper else state
        state_file.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
        before_digest = file_digest(state_file)
        before_entries = sorted(p.name for p in tmp_path.iterdir())

        cmd = [sys.executable, str(VALIDATOR), str(state_file)]
        if workflow is not None:
            cmd.extend(["--workflow", str(workflow)])
        for action in actions:
            cmd.extend(["--action", action])

        result = subprocess.run(cmd, cwd=tmp_path, capture_output=True, text=True, check=False)

        after_digest = file_digest(state_file)
        after_entries = sorted(p.name for p in tmp_path.iterdir())
        if before_digest != after_digest:
            raise AssertionError("validate_state.py modified the input state file")
        if before_entries != after_entries:
            raise AssertionError(f"validate_state.py changed temp directory entries: {before_entries} -> {after_entries}")
        return result


@unittest.skipIf(yaml is None, "PyYAML not installed")
class BundledAdapterGateTests(unittest.TestCase):
    def test_send_contract_distinguishes_each_required_approval(self) -> None:
        # Both required approvals granted -> allowed.
        ok_state = services_state()
        ok_state["approvals"]["legal_or_contract"] = approved("Legal Approver")
        ok_state["approvals"]["external_send"] = approved("Send Approver")
        result = run_cli(ok_state, actions=["send_contract"])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("State OK against completetech_services; checked actions: ['send_contract']", result.stdout)
        self.assertNotIn("VIOLATION", result.stdout)

        # Withhold legal_or_contract only.
        missing_legal = services_state()
        missing_legal["approvals"]["external_send"] = approved("Send Approver")
        res = run_cli(missing_legal, actions=["send_contract"])
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn(
            "VIOLATION [external_action_without_approval_evidence] "
            "send_contract requires legal_or_contract: approvals.legal_or_contract is 'unknown'",
            res.stdout,
        )
        self.assertNotIn("recipient_or_external_send", res.stdout)
        self.assertIn("1 violation(s); do not proceed with gated steps", res.stdout)

        # Withhold recipient_or_external_send (recorded under approvals.external_send) only.
        missing_send = services_state()
        missing_send["approvals"]["legal_or_contract"] = approved("Legal Approver")
        res = run_cli(missing_send, actions=["send_contract"])
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn(
            "VIOLATION [external_action_without_approval_evidence] "
            "send_contract requires recipient_or_external_send: approvals.external_send is 'unknown'",
            res.stdout,
        )
        self.assertNotIn("requires legal_or_contract", res.stdout)
        self.assertIn("1 violation(s); do not proceed with gated steps", res.stdout)

        # Unrelated approvals cannot substitute.
        unrelated_only = services_state()
        for field in ("commercial", "billing", "public_proof", "client_authority", "security"):
            unrelated_only["approvals"][field] = approved("Other Approver")
        res = run_cli(unrelated_only, actions=["send_contract"])
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("send_contract requires legal_or_contract:", res.stdout)
        self.assertIn("send_contract requires recipient_or_external_send:", res.stdout)
        self.assertIn("2 violation(s); do not proceed with gated steps", res.stdout)

    def test_start_delivery_distinguishes_each_required_approval(self) -> None:
        # Both required approvals granted -> allowed.
        ok_state = services_state()
        ok_state["approvals"]["commercial"] = approved("Commercial Approver")
        ok_state["approvals"]["legal_or_contract"] = approved("Legal Approver")
        result = run_cli(ok_state, actions=["start_delivery"])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("State OK against completetech_services; checked actions: ['start_delivery']", result.stdout)

        # Withhold commercial only.
        missing_commercial = services_state()
        missing_commercial["approvals"]["legal_or_contract"] = approved("Legal Approver")
        res = run_cli(missing_commercial, actions=["start_delivery"])
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn(
            "VIOLATION [external_action_without_approval_evidence] "
            "start_delivery requires commercial: approvals.commercial is 'unknown'",
            res.stdout,
        )
        self.assertNotIn("requires legal_or_contract", res.stdout)
        self.assertIn("1 violation(s); do not proceed with gated steps", res.stdout)

        # Withhold legal_or_contract only.
        missing_legal = services_state()
        missing_legal["approvals"]["commercial"] = approved("Commercial Approver")
        res = run_cli(missing_legal, actions=["start_delivery"])
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn(
            "VIOLATION [external_action_without_approval_evidence] "
            "start_delivery requires legal_or_contract: approvals.legal_or_contract is 'unknown'",
            res.stdout,
        )
        self.assertNotIn("requires commercial", res.stdout)
        self.assertIn("1 violation(s); do not proceed with gated steps", res.stdout)

        # Unrelated approvals cannot substitute.
        unrelated_only = services_state()
        for field in ("billing", "external_send", "public_proof", "client_authority", "security"):
            unrelated_only["approvals"][field] = approved("Other Approver")
        res = run_cli(unrelated_only, actions=["start_delivery"])
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("start_delivery requires commercial:", res.stdout)
        self.assertIn("start_delivery requires legal_or_contract:", res.stdout)
        self.assertIn("2 violation(s); do not proceed with gated steps", res.stdout)

    def test_partial_billing_approval_with_repeated_actions(self) -> None:
        state = services_state()
        state["approvals"]["billing"] = approval("partial", "Billing Approver", "2026-07-02", ["issue_invoice"])

        blocked = run_cli(state, actions=["issue_invoice", "request_payment"])
        self.assertEqual(blocked.returncode, 1, blocked.stdout + blocked.stderr)
        self.assertIn("NOTE billing is partial; stay within permits ['issue_invoice']", blocked.stdout)
        self.assertIn(
            "VIOLATION [external_action_without_approval_evidence] "
            "request_payment requires billing: approvals.billing is partial and its permits do not list 'request_payment'",
            blocked.stdout,
        )
        self.assertNotIn("issue_invoice requires billing", blocked.stdout)
        self.assertIn("1 violation(s); do not proceed with gated steps", blocked.stdout)

        state["approvals"]["billing"]["permits"] = ["issue_invoice", "request_payment"]
        allowed = run_cli(state, actions=["issue_invoice", "request_payment"])
        self.assertEqual(allowed.returncode, 0, allowed.stdout + allowed.stderr)
        self.assertIn(
            "NOTE billing is partial; stay within permits ['issue_invoice', 'request_payment']",
            allowed.stdout,
        )
        self.assertNotIn("VIOLATION", allowed.stdout)
        self.assertIn(
            "State OK against completetech_services; checked actions: ['issue_invoice', 'request_payment']",
            allowed.stdout,
        )

    def test_extend_offer_distinguishes_each_required_approval(self) -> None:
        required = ("hiring_manager_approval", "compensation_approval", "legal_or_hr_approval")

        # All three approved -> allowed.
        ok_state = hiring_state()
        for gate in required:
            ok_state["approvals"][gate] = approved(f"Owner for {gate}")
        res = run_cli(ok_state, actions=["extend_offer"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("State OK against hiring_pipeline; checked actions: ['extend_offer']", res.stdout)

        # Withhold each required approval individually while keeping the other two approved.
        for missing in required:
            with self.subTest(missing_gate=missing):
                state = hiring_state()
                for gate in required:
                    if gate != missing:
                        state["approvals"][gate] = approved(f"Owner for {gate}")
                result = run_cli(state, actions=["extend_offer"])
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(
                    f"VIOLATION [external_action_without_approval_evidence] "
                    f"extend_offer requires {missing}: approvals.{missing} is 'unknown'",
                    result.stdout,
                )
                for other in required:
                    if other != missing:
                        self.assertNotIn(f"extend_offer requires {other}:", result.stdout)
                self.assertIn("1 violation(s); do not proceed with gated steps", result.stdout)

        # Unrelated approval cannot substitute for any required offer gate.
        unrelated_only = hiring_state()
        unrelated_only["approvals"]["privacy_or_security_review"] = approved("Privacy Reviewer")
        res = run_cli(unrelated_only, actions=["extend_offer"])
        self.assertEqual(res.returncode, 1, res.stdout)
        for gate in required:
            self.assertIn(f"extend_offer requires {gate}:", res.stdout)
        self.assertIn("3 violation(s); do not proceed with gated steps", res.stdout)

    def test_hiring_interview_to_offer_transition_separate_from_extend_offer(self) -> None:
        state = hiring_state(
            state_transitions=[
                {"from": "interview", "to": "offer", "when": "scorecards complete and hiring manager signed off"}
            ]
        )
        state["approvals"]["hiring_manager_approval"] = approved("Hiring Manager")

        # Transition alone succeeds with only hiring_manager_approval.
        transition_only = run_cli(state)
        self.assertEqual(transition_only.returncode, 0, transition_only.stdout + transition_only.stderr)
        self.assertIn("State OK against hiring_pipeline; checked actions: none", transition_only.stdout)

        # Extending the offer still fails for compensation and legal/HR approvals.
        with_offer = run_cli(state, actions=["extend_offer"])
        self.assertEqual(with_offer.returncode, 1, with_offer.stdout)
        self.assertNotIn("gate_not_satisfied", with_offer.stdout)
        self.assertNotIn("extend_offer requires hiring_manager_approval:", with_offer.stdout)
        self.assertIn("extend_offer requires compensation_approval:", with_offer.stdout)
        self.assertIn("extend_offer requires legal_or_hr_approval:", with_offer.stdout)
        self.assertIn("2 violation(s); do not proceed with gated steps", with_offer.stdout)

        # Without hiring_manager_approval, the transition itself is blocked even if other gates are approved.
        blocked_transition = hiring_state(
            state_transitions=[
                {"from": "interview", "to": "offer", "when": "scorecards complete"}
            ]
        )
        blocked_transition["approvals"]["compensation_approval"] = approved("Comp Owner")
        blocked_transition["approvals"]["legal_or_hr_approval"] = approved("HR Legal Owner")
        res = run_cli(blocked_transition)
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn(
            "VIOLATION [gate_not_satisfied] "
            "transition interview -> offer requires hiring_manager_approval: "
            "approvals.hiring_manager_approval is 'unknown'",
            res.stdout,
        )
        self.assertIn("1 violation(s); do not proceed with gated steps", res.stdout)

    def test_background_check_requires_own_privacy_approval(self) -> None:
        state = hiring_state()
        for gate in ("hiring_manager_approval", "compensation_approval", "legal_or_hr_approval"):
            state["approvals"][gate] = approved(f"Owner for {gate}")

        blocked = run_cli(state, actions=["start_background_check"])
        self.assertEqual(blocked.returncode, 1, blocked.stdout + blocked.stderr)
        self.assertIn(
            "VIOLATION [external_action_without_approval_evidence] "
            "start_background_check requires privacy_or_security_review: "
            "approvals.privacy_or_security_review is 'unknown'",
            blocked.stdout,
        )
        self.assertIn("1 violation(s); do not proceed with gated steps", blocked.stdout)

        privacy_only = hiring_state()
        privacy_only["approvals"]["privacy_or_security_review"] = approved("Privacy Reviewer")
        allowed = run_cli(privacy_only, actions=["start_background_check"])
        self.assertEqual(allowed.returncode, 0, allowed.stdout + allowed.stderr)
        self.assertIn("State OK against hiring_pipeline; checked actions: ['start_background_check']", allowed.stdout)

    def test_workflow_resolution_default_explicit_and_mismatch(self) -> None:
        # Default services resolution when workflow_type and workflow_definition are omitted.
        default_state = services_state()
        default_res = run_cli(default_state)
        self.assertEqual(default_res.returncode, 0, default_res.stdout + default_res.stderr)
        self.assertIn("State OK against completetech_services; checked actions: none", default_res.stdout)

        # Explicit hiring workflow selection via CLI --workflow flag (even without workflow_definition in state).
        explicit_state = hiring_state()
        del explicit_state["workflow_definition"]
        explicit_res = run_cli(explicit_state, workflow=ROOT / HIRING_WORKFLOW)
        self.assertEqual(explicit_res.returncode, 0, explicit_res.stdout + explicit_res.stderr)
        self.assertIn("State OK against hiring_pipeline; checked actions: none", explicit_res.stdout)

        # Mismatched workflow type: hiring state validated against default services workflow.
        mismatch_state = hiring_state(workflow_type="hiring_pipeline")
        del mismatch_state["workflow_definition"]
        mismatch_res = run_cli(mismatch_state, workflow=ROOT / SERVICES_WORKFLOW)
        self.assertEqual(mismatch_res.returncode, 1, mismatch_res.stdout)
        self.assertIn(
            "VIOLATION [workflow_type_mismatch] "
            "state declares 'hiring_pipeline', definition is 'completetech_services'",
            mismatch_res.stdout,
        )

    def test_missing_state_file_exits_two_from_temp_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            missing = tmp_path / "does_not_exist.yaml"
            res = subprocess.run(
                [sys.executable, str(VALIDATOR), str(missing)],
                cwd=tmp_path,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertIn("ERROR", res.stdout)
            self.assertEqual(list(tmp_path.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
