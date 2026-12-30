# Project State Handoff Schema and Approval Status Glossary

Use this context-passing shape when handing work between specialist skills, recording material state changes, or validating gated transitions and actions with `scripts/validate_state.py`.

See `references/workflow-definition-schema.yaml` for the schema rules and `references/completetech-services-workflow.yaml` for the default adapter's stages, gates, and `gated_actions`.

## Context-Passing Schema

```yaml
project_state:
  workflow_type: completetech_services
  workflow_definition: references/completetech-services-workflow.yaml
  client: TBD
  workflow: TBD
  stage: discovery|proposal|contract|delivery|customer_success
  lifecycle_stage: discovery|proposal|contract|delivery|customer_success
  workflow_status: draft|active|stalled|blocked|in_review|approved|launched|closed|reopened|superseded
  active_tracks:
    - track_id: TBD
      track: TBD
      stage: discovery|proposal|contract|delivery|customer_success|support_output|security_review
      status: draft|active|blocked|waiting|complete|superseded
      owner: TBD
      dependencies: []
      blockers: []
      due_date: TBD
  requested_outcome: TBD
  urgency: normal
  owner: TBD
  due_dates: {}
  source_artifacts: []
  artifact_versions:
    - artifact: TBD
      path: TBD
      version: v1
      status: draft|current|superseded|archived|forked
      supersedes: TBD
      source_artifacts: []
  known_facts: {}
  assumptions: []
  conflicts: []
  missing_info: []
  dependencies: []
  blockers: []
  approvals:
    commercial:
      status: unknown|draft|requested|partial|approved|rejected|expired|superseded|blocked|conditional
      approved_by: TBD
      approved_at: TBD
      evidence: TBD
      permits: []
      remaining_blockers: []
    legal_or_contract:
      status: unknown|draft|requested|partial|approved|rejected|expired|superseded|blocked|conditional
      approved_by: TBD
      approved_at: TBD
      evidence: TBD
      permits: []
      remaining_blockers: []
    security:
      status: unknown|draft|requested|partial|approved|rejected|expired|superseded|blocked|conditional
      approved_by: TBD
      approved_at: TBD
      evidence: TBD
      permits: []
      remaining_blockers: []
    external_send:  # record for the recipient_or_external_send gate
      status: unknown|draft|requested|partial|approved|rejected|expired|superseded|blocked|conditional
      approved_by: TBD
      approved_at: TBD
      evidence: TBD
      permits: []
      remaining_blockers: []
    public_proof:
      status: unknown|draft|requested|partial|approved|rejected|expired|superseded|blocked|conditional
      approved_by: TBD
      approved_at: TBD
      evidence: TBD
      permits: []
      remaining_blockers: []
    billing:
      status: unknown|draft|requested|partial|approved|rejected|expired|superseded|blocked|conditional
      approved_by: TBD
      approved_at: TBD
      evidence: TBD
      permits: []
      remaining_blockers: []
    client_authority:
      status: unknown|draft|requested|partial|approved|rejected|expired|superseded|blocked|conditional
      approved_by: TBD
      approved_at: TBD
      evidence: TBD
      permits: []
      remaining_blockers: []
  approval_history: []
  decision_log: []
  security_flags: []
  state_transitions:
    - from: TBD
      to: TBD
      when: TBD
      rationale: TBD
  events:
    - event_id: TBD
      type: artifact_created|artifact_revised|approval_requested|approval_changed|blocker_added|blocker_removed|scope_changed|owner_changed|decision_recorded|track_started|track_closed|recovery_action_selected
      actor: TBD
      timestamp: TBD
      related_artifact: TBD
      related_track: TBD
      decision: TBD
      evidence: TBD
      notes: TBD
  rollback_or_recovery_action: TBD
  next_decision_needed: TBD
  next_skill: TBD
  downstream_handoff: TBD
```

## Approval Status Glossary

- `unknown`: no evidence yet.
- `draft`: not ready for approval.
- `requested`: waiting on an approver.
- `partial`: only some scope or action is approved (record remaining blockers).
- `approved`: the listed action is permitted.
- `rejected`: do not proceed.
- `expired`: prior approval is no longer valid.
- `superseded`: a newer artifact or decision replaced it.
- `blocked`: a gate prevents action.
- `conditional`: proceed only within the listed `permits` limits.

## Gate Key Mapping

`scripts/validate_state.py` looks up each gate under its `approval_field` in `project_state.approvals`. In the default CompleteTech adapter, the `recipient_or_external_send` gate is recorded under `approvals.external_send`.

## Artifact and Handoff Notes

- Preserve `source_artifacts`, `artifact_versions`, `supersedes`, fork reason, approval impact, and downstream refresh needs on every handoff.
- Use `TBD` for missing facts, owners, dates, or evidence rather than inventing values.
- Authorizing statuses (`approved`, `conditional`, `partial`) must carry `approved_by` and an ISO `approved_at` date; `conditional` and `partial` approvals must list the requested action in `permits`.
- Append an `events` entry for material state changes (artifact revisions, approval changes, blocker updates, owner changes, decisions, track starts/closes, or recovery actions).
