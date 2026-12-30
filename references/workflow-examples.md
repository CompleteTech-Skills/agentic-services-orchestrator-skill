# Workflow Examples and Handling Patterns

Use these scenarios alongside the core routing rules in `SKILL.md` and the workflow definitions in `references/completetech-services-workflow.yaml` and `references/hiring-pipeline-workflow.yaml`.

## Common Workflows

1. **Lead to scoped proposal**: load `completetech_services` adapter -> discovery -> email recap -> proposal -> approval/risk triage -> security review only if sensitive data/tools are involved.
2. **Proposal to signed kickoff**: proposal -> contract -> invoice -> envelope package -> email cover note -> delivery after approval.
3. **Delivery launch readiness**: delivery -> security review -> approval gate -> email status/update -> customer success handoff.
4. **Post-launch support**: delivery support record -> customer success health/renewal -> invoice for retainer/overage if approved.
5. **Proof creation**: delivery evidence -> customer success approver/timing -> case study -> security/anonymization gate -> email approval request.
6. **Training certificate**: certificate -> envelope package if mailed -> email delivery message if sent digitally.
7. **Messy scope change**: delivery finds new workflow -> keep current delivery bounded -> open proposal/change-order track -> approval/risk triage -> run security review only for security-sensitive risk -> update contract/invoice only after approval.
8. **Reopened launch approval**: security blocker appears after conditional approval -> mark prior approval superseded -> stop launch/external actions -> route to security review -> resume only inside the new permitted scope.
9. **Non-services example**: load a hiring or software-release adapter -> route by that adapter's stages, artifacts, gates, owners, and allowed transitions instead of the CompleteTech lifecycle.

## Non-Linear and Parallel Work

- **Forward progress**: move to the next dependency only when required approvals and source artifacts are current.
- **Backward loop**: route delivery-discovered scope, changed assumptions, or failed acceptance back to discovery, proposal, or change-order work.
- **Skipped stage**: allow only when the user provides verified equivalent facts and record the skipped-stage rationale in `decision_log`.
- **Reopened approval**: mark the old approval `superseded` or `expired`, record why it reopened, and stop external action until the new approval is clear.
- **Stalled work**: keep the track open with owner, blocker, due date, and smallest useful recovery action.
- **Parallel tracks**: proposal, security review, technical discovery, stakeholder outreach, billing prep, and delivery planning may run at the same time only when each track has explicit dependencies, blockers, owner, and allowed output state.
- **Multiple active tracks**: update the shared `project_state` after each specialist result and name what changed for downstream tracks.

## Exception Handling Playbooks

- **Missing facts**: ask targeted questions when the fact gates action; otherwise insert `TBD`, continue draft-only work, and record the missing fact.
- **Conflicting facts**: stop the affected track, list the conflict, identify the likely source of truth, and ask for a decision.
- **Partial approval**: proceed only with the permitted scope and record remaining blockers before downstream work.
- **Client scope change**: route to proposal or change-order work before delivery expands scope.
- **Stakeholder unavailable**: assign a fallback owner if known, draft the next safe artifact, and record the decision or approval that is waiting.
- **Security blocker**: stop launch, credential use, external tool action, public proof, or external send; route to security review with required evidence.
- **Billing dispute**: stop invoice send or payment request; route to invoice/customer-success context and preserve contract/SOW references without inventing terms.
- **Delivery uncovers new scope**: keep current delivery inside approved scope and open a new discovery/proposal/change-order track.
- **Boundary-crossing request**: route to the owning specialist and return a handoff instead of creating the artifact in the orchestrator.
- **Contradictory instructions**: stop the affected action, summarize the contradiction, and ask for the source of truth.
