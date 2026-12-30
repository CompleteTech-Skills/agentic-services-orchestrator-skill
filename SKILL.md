---
name: agentic-services-orchestrator-skill
description: >-
  Coordinate schema-driven workflows across configurable domains using workflow definitions, adapters, active tracks, artifact versions, approval/risk triage, event logs, validation, and recovery actions. Use the CompleteTech LLC agentic services workflow as the default adapter for discovery, proposal, contract, delivery, customer success, invoice, certificate, case study, email, envelope, and security-review work.
version: 1.1.0
metadata:
  openclaw:
    skillKey: agentic-services-orchestrator-skill
    homepage: https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill
    requires:
      bins:
        - python3
    install:
      - kind: uv
        package: reportlab==4.5.1
      - kind: uv
        package: pyyaml==6.0.3
      - kind: uv
        package: pypdfium2==5.8.0
      - kind: uv
        package: pillow==13.0.0
---

# Agentic Services Orchestrator Skill

## Purpose

Coordinate workflow state, routing, sequencing, dependency tracking, handoff contracts, missing-info handling, approval gates, validation, recovery, and plugin-weaving across configurable workflow domains. The CompleteTech LLC agentic services lifecycle is the built-in default adapter, not the hardcoded core. Specialist skills own their artifacts.

Load extra detail only when needed:
- `references/project-state-handoff.md` - full `project_state` YAML schema and approval status glossary.
- `references/workflow-examples.md` - common workflow scenarios, non-linear/parallel patterns, and exception playbooks.
- `references/workflow-definition-schema.yaml` and `references/completetech-services-workflow.yaml` - schema and default adapter.
- `references/orchestration-architecture.md` - full architecture, responsibility matrix, and plugin-weaving model.
- `agents/README.md` - explicit invocation guidance and Codex-specific `agents/openai.yaml` policy.

## Boundaries, Permissions, and Network

- **System boundary:** Owns workflow definition loading, routing policy, project state, event logging, validation, recovery selection, and specialist handoff coordination. Does not author specialist artifacts directly, replace generator scripts, approve commercial/legal/billing/security decisions, or change another skill's business logic. Use adapter definitions to add new workflow domains without rewriting this file.
- **Runtime permissions:** Local workflow-orchestration and document-rendering skill. Reads bundled workflow definitions, schemas, references, examples, Mermaid sources, `assets/logo.png`, and user-provided facts. Writes only user-selected PDF/PNG/Markdown paths when `scripts/render_pdf.py` is explicitly run. `scripts/validate_state.py` only reads `project_state` and a workflow definition and prints violations.
- **Explicit consent / prohibited actions:** Never send emails, call external workflow systems, CRMs, or certificate services, access credentials, create persistence, escalate privileges, perform destructive file operations, or run background services.
- **Network boundary:** Local-only. No outbound network helpers, callbacks, receipts, telemetry submission, or external metadata posting.

## Workflow Model and Adapter Selection

Core primitives: `workflow_type` (adapter key, e.g. `completetech_services`, `hiring_pipeline`, `software_release`), `stage`, `track`, `artifact`, `actor` / `owner`, `decision`, `gate`, `dependency`, `event`, `state_transition`, and `recovery_action`.

- Default adapter: `references/completetech-services-workflow.yaml` (used when `project_state.workflow_type` is unspecified).
- Default CompleteTech lifecycle: Discovery -> Proposal -> Contract -> Delivery -> Customer Success. Treat it as a state map, not a strict pipeline: work may move forward, loop backward, skip a stage (with rationale), reopen an approval, split into parallel tracks, stall, or branch into change-order work.
- Supporting outputs: Invoice, Certificate, Case Study, Email, Envelope.
- **Security overlay:** Security review is not the default gate for every workflow. Run approval/risk triage first; invoke security review only when sensitive data, permissions, credentials, new tools/integrations, production launch, external tool actions, public proof confidentiality, incident response, or material security/compliance risk is involved.

## Routing and Operating Procedure

1. **Load adapter and state:** Load the workflow definition for `project_state.workflow_type` (default `completetech_services`). Identify intent, current stage, active tracks, artifact versions, prior handoffs, approval history, event log, missing facts, dependencies, blockers, conflicts, owner, urgency, and due dates.
2. **Classify transition and check adapter rules:** Decide whether the request is forward progress, backward rework, a skipped-stage exception, reopened approval, continuation, revision, escalation, packaging, or parallel work. Check `allowed_transitions`, `routing_rules`, `required_fields`, `gates`, and `specialist_owners`.
3. **Check artifact versions:** Before creating a new artifact, decide whether to revise, supersede, fork, archive, or reference an existing one. Do not create duplicate parallel artifacts without a recorded fork reason.
4. **Run approval/risk triage:** Route ordinary commercial, legal, billing, external-send, public-proof, and client-authority gates to the owning approver or specialist. Invoke security review only for security-sensitive triggers.
5. **Preserve facts and unknowns:** Use `TBD` for missing facts, owners, pricing, outcomes, dates, or approvals instead of inventing values. Carry forward facts, assumptions, conflicts, blockers, approvals, `approval_history`, `decision_log`, `events`, and `source_artifacts`.
6. **Validate before final output, terminal state, or external action:** Append an `events` entry for material state changes and run `scripts/validate_state.py` (see State Validation). Stop at the gate before public use, legal commitment, invoice issuance, production launch, external communication, packaging/sending, or proof publication.
7. **Hand off cleanly:** Return a compact `project_state` package (template in `references/project-state-handoff.md`) with workflow type, artifact paths, version relationships, decisions, unresolved questions, blockers, approvals, latest events, next owner, next decision needed, and next recommended skill. Update shared `project_state` after each specialist returns output.

For worked scenarios (lead-to-proposal, kickoff, launch readiness, post-launch support, proof, certificates, scope change, reopened approvals, and non-services adapters) and exception playbooks, load `references/workflow-examples.md`.

## Specialist Skills and Boundaries

- `agentic-discovery-skill`: fact finding, workflow maps, readiness, success criteria, risk/excluded-use checks, proposal handoff briefs. Outputs are not final proposals, contracts, invoices, delivery plans, security signoffs, or public proof.
- `agentic-proposal-skill`: buyer-facing scope, SOWs, pilot plans, evaluation plans, roadmaps, change orders. Must use verified discovery or user-provided facts; use `TBD` for unknowns.
- `agentic-contract-skill`: agreement content and contract packages from approved commercial facts. Must not invent legal, pricing, tax, payment, client, authority, signature, or approval facts.
- `agentic-delivery-skill`: execution, kickoff, project controls, evaluation, launch readiness, handoff, runbooks, closeout inside approved scope. Route new scope to proposal or change-order work first.
- `agentic-customer-success-skill`: relationship state, contact routing, account health, renewals, expansion, escalations, advocacy planning. Internal/account artifacts, not public proof.
- `agentic-invoice-skill`: invoice-event selection, drafts, billing documents, credits, receipts, retainers, payment requests. Must not invent commercial, pricing, tax, payment, or approval facts.
- `agentic-certificate-skill`: certificate PDFs from verified recipient and course/workshop facts; not delivery acceptance or public proof.
- `agentic-case-study-skill`: verified and approved proof, testimonials, public stories, quote approval, anonymization, proof libraries. Requires verified approval.
- `agentic-email-skill`: outbound/inbound copy, sequences, cover notes, follow-ups, approval request drafts. Must not replace specialist records or approvals.
- `agentic-envelope-skill`: addressed envelopes, delivery packages, attachments, recipient metadata, filenames, send/readiness checklists. Must not create underlying artifact content.
- `agentic-security-review-skill`: confidentiality, sensitive data, permissions, compliance/risk, approval gates, launch blockers, escalation. Does not equal legal approval, formal certification, or external pen-testing without verified evidence.

## Evidence, State Validation, and Stop Conditions

Before final output, terminal state, or external action, and before any adapter-gated stage transition (`requires_gates`) or gated action (contract send, delivery start, invoice issuance or payment request, external send, proof publication, production launch, external tool action, delegated authority), write the current `project_state` to a file and run:

```bash
python3 scripts/validate_state.py project_state.yaml --action external_send
```

Pass one `--action` per gated action (ids come from `gated_actions` in the adapter). The script is local, read-only, and deterministic:
- Exit `0`: recorded state passes schema and gate checks.
- Exit `1`: prints one `VIOLATION [rule]` line per issue (invalid transition, missing/unapproved gate, missing `approved_by` or ISO `approved_at`, `conditional`/`partial` approval whose `permits` omit the action, missing approval record such as `external_send` for `recipient_or_external_send`, or invalid tracks/artifacts/terminal states).
- Exit `2`: input file could not be read.

On any non-zero exit, **do not perform the gated step**. Report the violations and select a recovery action. Never edit state to pass validation unless the underlying approval evidence actually exists.

**Validation limits:** This is a check the agent runs, not a runtime guard. A passing run does not prove an approver had authority or that evidence is genuine. Human approval gates still apply.

**Stop or escalate immediately** when there is: legal uncertainty, sensitive data exposure, credential risk, production impact, public proof risk, billing ambiguity/dispute, client authority ambiguity, contradictory instructions, unresolved conflicts, missing owners, orphaned blockers, stale/rejected/blocked/expired approvals, actions outside `permits`, artifacts without source/version, bypassed gates without rationale, terminal states with open blockers, or external actions without approval evidence.

**Recovery:** Return the smallest useful safe action: targeted questions, required evidence, suggested owner, fallback owner/path, draft-only artifact with `TBD`, safe partial output within permitted scope, or a rollback/recovery step. Keep stalled tracks open with owner, blocker, due date, and recovery action.

## Rendering to a Branded PDF

Artifacts from this skill are delivered as branded CompleteTech LLC **PDF** documents, not raw Markdown. After drafting the artifact text (optionally starting from a catalog template), render it with the bundled generator:

```bash
pip install -r requirements.txt
python3 scripts/render_pdf.py \
  --markdown artifact.md --out artifact.pdf --png artifact.png \
  --logo assets/logo.png \
  --title "Engagement Orchestration Overview" --doc-type "SERVICES ORCHESTRATION" \
  --subtitle "Prepared for <b>Client Name</b>" \
  --meta "DOCUMENT NO.=ORCH-2026-001" --meta "DATE=2026-05-24"
```

`scripts/render_pdf.py` applies the shared CompleteTech branding (logo, cover page, letterhead band, watermark, footer) and supports a Markdown subset: `#`/`##`/`###` headings, paragraphs, `-` bullet lists, tables, `>` callouts, `**bold**`, and `[PAGE_BREAK]`. It requires `reportlab==4.5.1`; the optional `--png` preview montage requires `pypdfium2==5.8.0` and `pillow==13.0.0`. See `assets/examples/` for a rendered example.
