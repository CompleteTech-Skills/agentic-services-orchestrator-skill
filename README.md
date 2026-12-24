**CompleteTech LLC Skills** · [Start here](ONBOARDING.md) · [Agent instructions](SKILL.md) · [Skill library](https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill/blob/main/references/skill-family.md) · [Contributing](CONTRIBUTING.md)

# Agentic Services Orchestrator Skill

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/CompleteTech-Skills/agentic-services-orchestrator-skill/49a9af65fc70be8bbd607d6a55d7de7cc605c11f/assets/logo-dark.png">
    <img src="https://raw.githubusercontent.com/CompleteTech-Skills/agentic-services-orchestrator-skill/49a9af65fc70be8bbd607d6a55d7de7cc605c11f/assets/logo.png" alt="CompleteTech LLC logo" width="260">
  </picture>
</p>

A schema-driven Codex workflow orchestrator with a CompleteTech LLC agentic services adapter as the default workflow.

## About

Part of the CompleteTech LLC agentic services skill library. This skill coordinates workflow routing without replacing specialist templates, guardrails, or approval boundaries. The core is universal: it loads a workflow definition, updates `project_state`, routes by policy, logs events, validates state, and then returns final output or a recovery path. The CompleteTech services lifecycle remains the built-in/default adapter.

## OpenClaw / ClawHub Metadata

- Skill key: `agentic-services-orchestrator-skill`
- Version-ready metadata: `1.1.0`
- Homepage: https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill
- README: https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill#readme
- Runtime binaries: `python3`
- Python packages: `reportlab==4.5.1`, `pyyaml==6.0.3` (optional PNG preview: `pypdfium2==5.8.0`, `pillow==13.0.0`)
- Intended registry/discovery tags: `latest`, `completetech`, `codex-skill`, `agentic-development`, `agentic-workflows`, `orchestration`, `skill-routing`, `lifecycle`, `pdf`, `pdf-generator`
- License: repository code, templates, and documentation use MIT; prepared for ClawHub publishing, publication is a separate, approved step (see `CLAW_HUB_PUBLISHING.md`).
- Brand assets: CompleteTech LLC names, logos, seals, and brand assets are reserved; see `BRAND_ASSETS.md`.

## Workflow Diagram

Source: [assets/diagrams/orchestration-workflow.mmd](assets/diagrams/orchestration-workflow.mmd).

```mermaid
flowchart LR
  A[Request, artifact, or client change] --> B[Load workflow definition / adapter]
  B --> C[Update project_state]
  C --> D{Route by policy}
  D --> E[Active tracks]
  E --> F[Specialist or adapter action]
  F --> G{Approval / risk triage}
  G -->|No gate needed| H[Event log]
  G -->|Owner approval needed| I[Applicable owner approval]
  G -->|Security-sensitive| J[Security review]
  I -->|Approved within limits| H
  J -->|Approved within limits| H
  I -->|Blocked, rejected, or conditional| K[Recovery action: questions, evidence, owner, draft-only output]
  J -->|Blocked, rejected, or conditional| K
  H --> L{Validate state}
  L -->|Valid final state| M[Final approved copy / release package]
  L -->|Invalid transition, stale approval, conflict, or missing owner| K
  K --> C
  M -->|New change or reopened approval| B
  classDef source fill:#eef6ff,stroke:#3778c2,color:#102a43;
  classDef gate fill:#fff7e6,stroke:#c97a12,color:#3d2600;
  classDef output fill:#eefaf0,stroke:#2f8f46,color:#12351d;
  classDef final fill:#e8fff4,stroke:#15803d,color:#052e16;
  class A source;
  class D,G,I,J,K,L gate;
  class B,C,E,F,H output;
  class M final;
```

## What It Does

- Loads workflow schemas and adapters from `references/`.
- Uses `references/completetech-services-workflow.yaml` as the default CompleteTech services adapter.
- Chooses and sequences the right specialist, owner, or adapter action based on policy and `project_state`.
- Keeps specialist boundaries clear across discovery, email, proposal, contract, invoice, delivery, security review, customer success, proof, and certificate work.
- Preserves facts, events, approvals, blockers, artifacts, and open questions during handoff.
- Treats security review as optional and only for security-sensitive gates; commercial, legal, billing, recipient, proof, and client-authority gates stay with their owners.

## Contents

- `SKILL.md` - orchestration instructions, routing guide, boundary rules, and common multi-skill workflows.
- `agents/openai.yaml` - OpenAI agent metadata.
- `assets/diagrams/orchestration-workflow.mmd` - Mermaid source for the orchestration workflow diagram.
- `references/workflow-definition-schema.yaml` - universal workflow adapter schema and validation rules.
- `scripts/validate_state.py` - read-only check of a `project_state` file against its adapter: allowed transitions, gate approvals with approver and date, and `--action` checks before gated steps. It is a check the agent runs, not a runtime guard.
- `references/completetech-services-workflow.yaml` - default CompleteTech services workflow adapter.
- `references/hiring-pipeline-workflow.yaml` - small non-services adapter example.
- `references/orchestration-architecture.md` - universal architecture, adapter model, responsibility matrix, and examples.
- `references/skill-layout-standardization.md` - cross-skill repository shell audit and intentional differences.
- `references/skill-family.md` - family guide: which specialist repository owns each responsibility.
- `references/skill-library.json` - machine-readable catalog of the family's member repositories.
- `references/full-workflow-variables.md` and `references/full-workflow-variables.yaml` - canonical variable set passed between skills across the full workflow.
- `references/alignment-pass2.md` - notes from the second cross-skill alignment pass.
- `scripts/skill_library.py` - lists, plans installation of, or audits local CompleteTech skills from the catalog (`list`, `plan`, `audit`); it never clones or executes them.
- `scripts/render_pdf.py` - branded CompleteTech PDF generator (Markdown -> PDF + optional PNG preview).
- `requirements.txt` - Python dependencies for branded PDF rendering.

## Quick Start

Load the skill when work spans multiple stages, owners, adapters, approvals, or artifacts. Use `project_state.workflow_type` to select an adapter; when it is missing, the orchestrator defaults to `completetech_services`.

## Example

![Engagement Orchestration Overview preview](https://raw.githubusercontent.com/CompleteTech-Skills/agentic-services-orchestrator-skill/49a9af65fc70be8bbd607d6a55d7de7cc605c11f/assets/examples/example.png)

Read the [Markdown source](assets/examples/example.md) or open the [branded PDF on GitHub](https://raw.githubusercontent.com/CompleteTech-Skills/agentic-services-orchestrator-skill/49a9af65fc70be8bbd607d6a55d7de7cc605c11f/assets/examples/example.pdf). The text-only ClawHub bundle includes the source. A full checkout also includes the PDF and PNG under `assets/examples/` for offline viewing.

**Orchestration overview: one engagement routed across the full skill library**

- Lifecycle routing table mapping each stage to its specialist skill and approval gate.
- Worked `project_state` handoff for the Northwind support-triage pilot.
- Routing logic, sequencing, and boundary reminders in one branded overview.

Generate a branded PDF and a PNG preview in `output/` from a full checkout. Choose fresh filenames to keep earlier renders.

```bash
pip install -r requirements.txt
python3 scripts/render_pdf.py --markdown assets/examples/example.md \
  --out output/example.pdf --png output/example.png \
  --bundled-logo --title "Engagement Orchestration Overview" \
  --doc-type "SERVICES ORCHESTRATION" --subtitle "Worked example: <b>Northwind Trading Co.</b> pilot" --meta "DOCUMENT=ORCH-2026-001" --meta "DATE=2026-05-24" --meta "ENGAGEMENT=Support triage pilot"
```

For a text-only installation, omit `--bundled-logo` to preview the document or replace it with `--logo PATH` for approved local artwork. Deliver the final artifact as a PDF.

## Brand Notes

Use a direct, practical, low-hype tone. The orchestrator coordinates the lifecycle; it does not replace specialist templates or invent missing facts.

## Runtime Permissions

This skill is a local workflow-orchestration and document-rendering workflow. It reads bundled workflow definitions, schemas, references, examples, Mermaid sources, any explicitly selected local logo, and user-provided project-state/workflow facts. It writes only user-selected PDF/PNG/Markdown artifact paths when `scripts/render_pdf.py` is explicitly run.

Run the skill locally with ordinary user permissions. Never request elevated access or credentials. The skill does not send email, contact external workflow systems, CRMs (including Mautic) or certificate services, install persistent or background services, or perform destructive file operations.

## Network Boundary

This skill is local-only. It does not include outbound network helpers, callbacks, receipt helpers, telemetry submission, CRM integrations, or any helper that posts orchestration run metadata to an external service.

## License

Code, templates, and documentation are licensed under the MIT License. CompleteTech LLC names, logos, seals, and brand assets are reserved and are not licensed for reuse except to identify this project. See `LICENSE` and `BRAND_ASSETS.md`.

<!-- showcase:credit:start -->
<!-- generated-by: github-showcase-skill v=1.0.0 std=ct-std-v1 -->
<p align="center"><sub>README styled with <a href="https://github.com/CompleteTech-Skills/github-showcase-skill">github-showcase-skill</a> by CompleteTech LLC · <a href="https://github.com/CompleteTech-Skills/github-showcase-skill#quick-start">Get the skill</a></sub></p>
<!-- showcase:credit:end -->

<!-- showcase:footer:start -->
<p align="center">
  <a href="https://www.complete.tech">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo-dark.png">
      <img src="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo.png" alt="CompleteTech LLC" width="200">
    </picture>
  </a>
  <br>
  Built by <a href="https://www.complete.tech">CompleteTech LLC</a> · Innovation at Every Integration
</p>
<!-- showcase:footer:end -->
