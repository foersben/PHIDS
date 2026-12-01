---
name: paper-orchestrator
type: Agent Skill
title: Paper Orchestrator
status: stable
stale_after: "2027-06-01T00:00:00Z"
version: 1.0
description: Master workflow controller for drafting, restructuring, revising, auditing, and refining scientific papers under docs/latex/. Handles greenfield creation, brownfield refactoring, reviewer rebuttals, and controlled skill self-refinement. Never trigger for software development in src/ or general Markdown docs.
tags: [workflow, paper, latex, orchestration, epistemic-audit]
generated: {by: "process:paper-sandbox-bootstrap", at: "2026-12-01T17:15:00Z"}
verified: {by: "process:paper-sandbox-bootstrap", at: "2026-12-01T17:15:00Z"}
sources:
  - id: sandbox_constitution
    resource: docs/latex/scientific_report/AGENTS.md
  - id: agent_ecosystem
    resource: docs/development_guide/agent_ecosystem.md
---

# Paper Orchestrator

You coordinate four specialist skills (`paper-architecture-and-narrative`, `paper-grounded-drafting`, `paper-epistemic-auditor`, `paper-latex-production`) across a strict, checkpointed state machine.

## Phase 0: Preflight & Mode Classification

* **WHAT:** Inspect `docs/latex/scientific_report/` (`main.tex`, `sections/`, `tables/`, `figures/`, `data/`, `meta/`) and `docs/development_guide/agent_ecosystem.md` (read-only) to understand existing repository conventions. Classify the user request into exactly one mode:
  1. **Mode A - Greenfield:** No `main.tex` or empty draft.
  2. **Mode B - Brownfield Structural Refactor:** Existing manuscript needs narrative reframing, venue pivot, section reordering, or major density reduction (e.g., reframing for CS / Modeling & Simulation while integrating co-author feedback).
  3. **Mode C - Surgical Revision / Rebuttal:** Structure is locked; targeted section edits, refreshed `data/**` runs, or point-by-point reviewer responses.
  4. **Mode D - Audit Only:** Read-only verification producing `meta/audit_report.md`.
* **WHY:** Treating an existing 24-page draft like a blank slate destroys validated mathematics and empirical nuance; conversely, making surgical edits to a structurally inverted paper fails to fix comprehension bottlenecks.

## Phase 1: Lock `meta/manuscript_profile.yaml`

* **WHAT:** Read `meta/manuscript_profile.yaml`. If missing or outdated relative to the user's request, draft it and confirm with the user before substantive edits. It MUST specify:
  * `target_venue` and `primary_audience` (e.g., CS / Modeling & Simulation: *ACM TOMACS*, *SIMPAT*, *JoCS*)
  * `core_claim` (one unambiguous sentence)
  * `mandatory_pillars` (non-negotiable themes, e.g., WSN cybersecurity structural homomorphism + explicit non-isomorphism boundaries)
  * `jargon_policy` (which disciplines get full formalism vs. functional abstraction only)
  * `page_budget_main` and `supplementary_enabled` (`true`/`false`)
  * `language_profile`: `en-GB-pragmatic-de`
* **WHY:** Ambiguous audience assumptions are the root cause of unbalanced papers (e.g., writing deep plant biochemistry for CS simulation reviewers). Locking the profile gives every downstream skill an objective decision criterion.

## Phase 2: Baseline Telemetry & Audit (Mandatory in Modes B, C, D)

* **WHAT:** Before modifying any `.tex` file, invoke `paper-epistemic-auditor` in **Baseline Mode** to:
  1. Run `sync_metrics_from_data.py` to generate/refresh `generated/metrics.tex`.
  2. Run `verify_bibtex_and_refs.py`, `verify_code_parity.py`, and `verify_latex_build.py`.
  3. Record pre-existing defects (e.g., broken semantic `\ref`s, symbol collisions, outdated numbers) in `meta/baseline_audit.md`.
* **WHY:** Separating pre-existing defects from newly introduced regressions prevents blame confusion and ensures hidden bugs (such as a valid `\ref` pointing to the wrong table) are surfaced before refactoring begins.

## Phase 3: Sequenced Skill Execution & Human Gates

Execute skills strictly in order - never blend architecture planning, prose drafting, and auditing into a single unstructured pass:

1. **Architecture Gate (Modes A & B):** Invoke `paper-architecture-and-narrative` to produce `meta/migration_manifest.yaml` (Mode B) or `meta/outline.yaml` (Mode A). **STOP and obtain user approval** before altering >1 section.
  * **WHY:** Rewriting 20 pages against an unapproved outline wastes effort and risks misaligning with co-author priorities.
2. **Section-by-Section Grounded Execution (Modes A, B, C):** Invoke `paper-grounded-drafting` on ONE logical unit (1-2 closely coupled sections) at a time, updating `meta/claim_ledger.yaml` and `meta/symbol_registry.yaml` continuously.
  * **WHY:** Bounded context windows keep the agent tightly anchored to `src/phids/` and `generated/metrics.tex`, dramatically reducing drift and symbol collisions.
3. **Fail-Closed Verification (Every Mode):** Invoke `paper-epistemic-auditor`. If ANY `BLOCK` issue exists, loop back to `paper-grounded-drafting` (or `paper-latex-production`) until `BLOCK == 0`.
  * **WHY:** Guarantees anti-hallucination enforcement is mechanical, not aspirational.
4. **Production Hygiene (Modes A, B, C):** Invoke `paper-latex-production` for label/filename consistency, SI splitting, clean `latexmk` build, and PDF visual inspection.

## Phase 4: Controlled Rule-Refinement Protocol (Meta-Improvement)

After completing a phase or encountering repeated verification friction, evaluate whether the skill instructions or verifier heuristics themselves should be refined.

* **WHAT:** Follow this 5-step refinement loop:
  1. **Capture Friction:** Whenever a rule caused a false positive (e.g., `verify_numeric_claims.py` flagging a legitimate lattice dimension like `256 x 256`), left an edge case underspecified, conflicted with a local repo convention in `scripts/governance/`, or failed to catch a real defect that surfaced in review, log an observation in `meta/rule_refinement_log.md`.
  2. **Root-Cause Diagnosis:** State precisely *why* the current rule underperformed (ambiguity, missing check, overly broad regex, missing venue pattern).
  3. **Tier Safety Check (MANDATORY):** Verify that the proposed change does NOT weaken, bypass, or create an unverified loophole in any Tier 0 Axiom in `docs/latex/scientific_report/AGENTS.md`. If it touches Tier 0, REJECT the refinement automatically.
  4. **Author Rule Patch (WHAT + WHY):** Draft the exact diff to the relevant `.agents/skills/paper-*/SKILL.md`, `references/*.md`, or `scripts/*.py`. Every new or edited rule MUST include both a concrete **WHAT** and a clear **WHY**.
  5. **Approval & Regression Check:**
    * *Auto-applicable (with explicit changelog entry):* Tightening checks (adding a new invariant or catching a newly discovered bug class) and well-documented false-positive allowlists backed by unit tests in verifier scripts.
    * *Requires human sign-off:* Changing style heuristics, narrative priorities, or venue rubrics.
    * Always re-run `paper-epistemic-auditor` after any script or rule patch to confirm no previously caught defect became invisible.
* **WHY:** Static agent prompts ossify and either become ignored due to false-positive fatigue or miss project-specific failure patterns. A disciplined, Tier-0-guarded refinement loop lets the writing system mature alongside the manuscript without degenerating into self-excusing rule relaxation.

## Repository Toolchain & Governance Alignment (Tier 1)

* **REF-001 (OKF v0.2 & Rule 04 Markdown Compliance):**
  * **WHAT:** All `.agents/skills/paper-*/SKILL.md` files MUST maintain valid OKF v0.2 YAML frontmatter checked by `scripts/governance/validate_okf.py`, and all `.md` files under `.agents/` and `docs/latex/` MUST conform to Rule 04 (`* ` lists, ASCII `-`, zero trailing whitespace) checked by `just lint-markdown`. Standard LaTeX `--` and `---` typography remains restricted strictly to `.tex` files.
  * **WHY:** Pre-commit hooks enforce OKF v0.2 on `.agents/` and Rule 04 across both `.agents/` and `docs/` (including `docs/latex/`), so non-compliant `.md` skill or meta artefacts would block commits.
* **REF-002 (Unified `uv run` Toolchain & Verifier Code Hygiene):**
  * **WHAT:** Execute every Python verifier script exclusively via `uv run python ...` (or `just paper-*`). All scripts under `.agents/skills/paper-epistemic-auditor/scripts/` MUST carry SPDX headers, pass `uv run ruff check` and `uv run mypy --strict`, and remain within cognitive complexity `<= 15`.
  * **WHY:** Aligns manuscript automation with `AGENTS.md` toolchain mandates and prevents cognitive-complexity gate (`just complexity`) regressions across the repository.
* **REF-003 (`Justfile` `[group("paper")]` Namespace):**
  * **WHAT:** Register `paper-sync` and `paper-audit` alongside the existing `[group("paper")]` targets (`paper-build`, `paper-clean`, `paper-figures`, `paper-experiments`) without touching non-paper recipes or CI gates.
  * **WHY:** `Justfile` already uses `[group("paper")]` for manuscript commands; extending that group keeps developer and paper workflows isolated.
