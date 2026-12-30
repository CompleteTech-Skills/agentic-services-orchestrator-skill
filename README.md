<!-- showcase:banner:start -->
<p align="center">
  <img src="docs/images/banner.png" alt="agentic-services-orchestrator-skill by CompleteTech LLC" width="100%">
</p>
<!-- showcase:banner:end -->

<!-- showcase:nav:start -->
**CompleteTech LLC Skills** · [Start here](ONBOARDING.md) · [Agent instructions](SKILL.md) · [Skill library](https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill/blob/main/references/skill-family.md) · [Contributing](CONTRIBUTING.md)
<!-- showcase:nav:end -->

<div align="center">

# Agentic Services Orchestrator Skill

<!-- showcase:badges:start -->
![Language Python](https://img.shields.io/badge/language-Python-1E3A8A)
![Agent skill](https://img.shields.io/badge/agent%20skill-Claude%20%7C%20Codex-005ADD)
![License MIT](https://img.shields.io/badge/license-MIT-64748B)
<!-- showcase:badges:end -->

<!-- showcase:tagline:start -->
<!-- showcase:tagline:generated sha256=ac7e08bd741a090b7cf00b2b838b4c2cafc220d9e1b2102cec22f562794648e0 -->
**Coordinate the CompleteTech LLC agentic services skill library: lifecycle routing, sequencing, handoffs, and approval gates.**
<!-- showcase:tagline:end -->

</div>

---

A schema-driven Codex workflow orchestrator with a CompleteTech LLC agentic services adapter as the default workflow.

## About

Part of the CompleteTech LLC agentic services skill library. This skill coordinates workflow routing without replacing specialist templates, guardrails, or approval boundaries. The core is universal: it loads a workflow definition, updates `project_state`, routes by policy, logs events, validates state, and then returns final output or a recovery path. The CompleteTech services lifecycle remains the built-in/default adapter.

## OpenClaw / ClawHub Metadata

- Skill key: `agentic-services-orchestrator-skill`
- Version: `1.1.0`
- Homepage: https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill
- README: https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill#readme
- Runtime binaries: `python3`
- Python packages: `reportlab==4.5.1`, `pyyaml==6.0.3`, `pypdfium2==5.8.0`, `pillow==13.0.0` (the last two are needed only for PNG previews)
- Intended registry/discovery tags: `latest`, `completetech`, `codex-skill`, `agentic-development`, `agentic-workflows`, `orchestration`, `skill-routing`, `lifecycle`, `pdf`, `pdf-generator`
- License: repository code, templates, and documentation use MIT. The repository is prepared for ClawHub publishing; publication is a separate, approved step (see `CLAW_HUB_PUBLISHING.md`).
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
- `scripts/validate_package.py` and `scripts/validate_quality.py` - package contract and quality checks.
- `scripts/skill_library.py` - lists, plans installation of, or audits local CompleteTech skills from the catalog (`list`, `plan`, `audit`); it never clones or executes them.
- `scripts/render_pdf.py` - branded CompleteTech PDF generator (Markdown -> PDF + optional PNG preview).
- `requirements.txt` - pinned Python dependencies for PDF rendering and optional PNG previews.
- `tests/` - unit tests for the package contract, the skill library, and the state check.

## Quick Start

Clone the full repository and install its Python dependencies:

```bash
git clone https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill.git agentic-services-orchestrator-skill
cd agentic-services-orchestrator-skill
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

Load `SKILL.md` with your agent when work spans multiple stages, owners, adapters, approvals, or artifacts. Use `project_state.workflow_type` to select an adapter. When it is missing, the orchestrator defaults to `completetech_services`.

To check a state file before a gated step, run this from the repository root, with your state file saved as `project_state.yaml` there:

```bash
python3 scripts/validate_state.py project_state.yaml --action external_send
```

To run the package tests and the package check:

```bash
python -m unittest discover -s tests -p 'test_package_*.py' -v
python scripts/validate_package.py
```

## Example

Full-document **branded PDF** rendered from the generated artifact: [example.pdf](assets/examples/example.pdf). [PNG preview](assets/examples/example.png) and Markdown source: [example.md](assets/examples/example.md).

**Orchestration overview: one engagement routed across the full skill library**

- Lifecycle routing table mapping each stage to its specialist skill and approval gate.
- Worked `project_state` handoff for the Northwind support-triage pilot.
- Routing logic, sequencing, and boundary reminders in one branded overview.

Generate the branded PDF (artifacts are delivered as PDFs, not raw Markdown):

```bash
pip install -r requirements.txt
python3 scripts/render_pdf.py --markdown assets/examples/example.md \
  --out assets/examples/example.pdf --png assets/examples/example.png \
  --logo assets/logo.png --title "Engagement Orchestration Overview" \
  --doc-type "SERVICES ORCHESTRATION" --subtitle "Worked example: <b>Northwind Trading Co.</b> pilot" --meta "DOCUMENT=ORCH-2026-001" --meta "DATE=2026-05-24" --meta "ENGAGEMENT=Support triage pilot"
```

## Brand Notes

Use a direct, practical, low-hype tone. The orchestrator coordinates the lifecycle; it does not replace specialist templates or invent missing facts.

## Runtime Permissions

This skill is a local workflow-orchestration and document-rendering workflow. It reads bundled workflow definitions, schemas, references, examples, Mermaid sources, `assets/logo.png`, and user-provided project-state/workflow facts. It writes only user-selected PDF/PNG/Markdown artifact paths when `scripts/render_pdf.py` is explicitly run.

It does not send emails, call external workflow systems, call Mautic or other CRMs, contact certificate services, require credential access, create persistence, escalate privileges, perform destructive file operations, or run background services.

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
