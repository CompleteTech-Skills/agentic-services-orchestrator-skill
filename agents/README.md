# Agent Metadata and Explicit Invocation

This directory contains `agents/openai.yaml`, which is **Codex-specific** skill metadata.

## Activation Key

The canonical activation key for this skill is:

```text
agentic-services-orchestrator-skill
```

This key matches:

- `skill-package.json` (`skill_name`)
- `SKILL.md` frontmatter (`name` and `metadata.openclaw.skillKey`)
- `agents/openai.yaml` (`interface.default_prompt`: `$agentic-services-orchestrator-skill`)

## Codex Policy (`allow_implicit_invocation: false`)

In `agents/openai.yaml`, `policy.allow_implicit_invocation` is intentionally set to `false`. **Codex requires explicit invocation** of this skill (for example, naming `$agentic-services-orchestrator-skill` in the prompt).

Keeping implicit invocation disabled prevents Codex from silently pulling in an orchestrator that manages approval gates, evidence checks, and handoff boundaries when the user did not ask for it.

## Using This Skill in Other Agents

Other agents and harnesses (such as Claude Code, Copilot CLI, OpenClaw, OpenCode, Hermes, Pi, or general CLI agents) do **not** need Codex metadata to load or invoke this skill:

1. Select the skill explicitly by its activation key: `agentic-services-orchestrator-skill`.
2. Point the agent at `SKILL.md` (and load referenced files from `references/` only as needed).
3. Treat `agents/openai.yaml` as Codex-only metadata; its `allow_implicit_invocation: false` setting applies to Codex and does not configure or lock out other runtimes.
4. Keep the same explicit-invocation habit in any harness: run `scripts/validate_state.py` before gated transitions or actions, and honor the approval gates documented in `SKILL.md`.
