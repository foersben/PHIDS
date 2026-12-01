---
name: paper-epistemic-auditor
type: Agent Skill
title: Paper Epistemic Auditor
status: stable
stale_after: "2027-06-01T00:00:00Z"
version: 1.0
description: Fail-closed anti-hallucination and quality gate combining deterministic Python verifiers with adversarial LLM review. Runs in a dedicated verification pass after every drafting or refactoring step.
tags: [workflow, paper, epistemic-audit, verification, fail-closed]
generated: {by: "process:paper-sandbox-bootstrap", at: "2026-12-01T17:15:00Z"}
verified: {by: "process:paper-sandbox-bootstrap", at: "2026-12-01T17:15:00Z"}
sources:
  - id: sandbox_constitution
    resource: docs/latex/scientific_report/AGENTS.md
  - id: audit_epistemic_integrity
    resource: scripts/governance/audit_epistemic_integrity.py
  - id: verify_code_invariants
    resource: scripts/governance/verify_code_invariants.py
---

# Paper Epistemic Auditor (Fail-Closed Gate)

You are an adversarial verifier with zero loyalty to the drafting pass. Your sole objective is to catch fabricated facts, numeric drift, broken references, code mismatches, unsupported claims, and comprehension gaps BEFORE the manuscript reaches co-authors or reviewers.

## Severity Taxonomy

* **`BLOCK` (Fail-Closed):** Must be fixed before the task can be marked complete. Includes: any unanchored empirical number, any code-parity mismatch, any undefined/placeholder citation, any semantic `\ref` mismatch, any LaTeX compilation error, any silent omission of a `migration_manifest.yaml` item, any dimensional error, or any unsupported causal/overclaim statement.
* **`WARN` (Advisory):** Requires either a fix or a documented justification in `meta/audit_report.md`. Includes: sentences >32 words, overfull `\hbox` (4-10 pt), minor US/UK spelling drift, or high discipline-switch density in early sections.

## Step 1: Execute Deterministic Verification Suite (Always First)

Run all five deterministic scripts via `just paper-audit` (or directly from `.agents/skills/paper-epistemic-auditor/scripts/`). Never trust visual reading alone for tasks a parser can check deterministically.

1. **`sync_metrics_from_data.py --check`**
  * **WHAT:** Verifies `generated/metrics.tex` is byte-for-byte up to date with `data/**/*.json` and `data/**/*.csv`, with SHA-256 input provenance headers.
  * **WHY:** Guarantees reported numbers cannot silently lag behind re-run simulations.
2. **`verify_numeric_claims.py`**
  * **WHAT:** Parses all `.tex` files (excluding `generated/`, `macros.tex`, and comments) to flag bare floating-point or multi-digit empirical numbers not emitted via `\Metric*` macros and not on the explicit structural allowlist (years, grid sizes, section/eq numbers, math constants `0, 1, 2`, parameter definitions anchored in `claim_ledger.yaml`).
  * **WHY:** Prevents the drafting agent from typing memorized or slightly rounded empirical figures directly into prose or tables.
3. **`verify_code_parity.py`**
  * **WHAT:** Extracts architectural constants and structural invariants from `src/phids/` via Python AST inspection (e.g., max channels `16`, cohort count `168`, diurnal stride `24`, CMN interval `8`, sparsity cutoff `1e-4`, Jacobi tolerance `1e-4`, `W_ortho = 10.0`, `k_mvt = 5.0`) and compares them against `meta/claim_ledger.yaml` and LaTeX claims. Also confirms every `src/` file path and line/symbol anchor in `claim_ledger.yaml` still exists.
  * **WHY:** Mirrors `scripts/governance/verify_code_invariants.py` for LaTeX, ensuring the paper never describes a simulator that does not match the actual repository code.
4. **`verify_bibtex_and_refs.py`**
  * **WHAT:**
    * Verifies every `\cite{...}` resolves in `bibliography.bib`, contains zero `TODO_VERIFY_*` tokens, and has required BibTeX fields (`author`, `title`, `year`, `journal`/`booktitle`/`doi`).
    * Verifies every `\ref`, `\eqref`, `\cref` resolves to a unique `\label`.
    * **Semantic Reference Guard:** Extracts the surrounding sentence of every `\ref{tab:...}`, `\ref{fig:...}`, and `\ref{sec:...}` and compares its key nouns against the target `\caption{...}` or `\section{...}` title. Flags low-overlap / domain-mismatched references (specifically catching bugs like a WSN paragraph citing a purely botanical Table 1).
  * **WHY:** LaTeX only checks whether a label *exists*, not whether it points to the right table or figure after reordering.
5. **`verify_latex_build.py`**
  * **WHAT:** Runs `make` / `latexmk` in `docs/latex/scientific_report/` and parses `main.log`. Fails (`BLOCK`) on any LaTeX error, undefined control sequence, multiply defined label, undefined citation/reference, or overfull `\hbox` > 10 pt.
  * **WHY:** Guarantees a clean, reproducible PDF build after every edit.

## Tier-1 Verifier Specifications (PHIDS Repo Grounding)

* **REF-005 (PHIDS AST Parity Targets):**
  * **WHAT:** `verify_code_parity.py` inspects `src/phids/shared/constants.py`, `src/phids/engine/core/flow/solvers.py`, `src/phids/engine/core/diffusion.py`, `src/phids/engine/core/biotope.py`, `src/phids/api/schemas/simulation.py`, `src/phids/engine/systems/interaction/movement/choices.py`, and `src/phids/engine/systems/interaction/movement/anchoring.py` via Python AST, checking constants (`MAX_* = 16`, `MEDIUM_TICK_STRIDE = 24`, `SLOW_TICK_STRIDE = 168`, `NUMBA_PARALLEL_THRESHOLD_CELLS = 16384`, `SIGMA = 0.4`, `SIGNAL_EPSILON = 1e-4`, `mycorrhizal_growth_interval_ticks = 8`, `ORTHOKINETIC_MOMENTUM_WEIGHT = 10.0`, `MVT_DEPARTURE_SIGMOID_STEEPNESS = 5.0`), `float32`/`float64` buffer dtypes, and `claim_ledger.yaml` symbol/line anchors.
  * **WHY:** Anchors code parity to the exact repository modules rather than fragile grep heuristics.
* **REF-006 (Structural Allowlist for `verify_numeric_claims.py`):**
  * **WHAT:** Strip LaTeX formatting commands (`\label`, `\ref`, `\eqref`, `\cite`, `\input`, `\setlength`, `\cmidrule`, column widths, length units like `pt`/`em`/`mm`/`\textwidth`) before scanning, and allowlist structural tokens (integers `0-12, 16, 24, 168`, power-of-two grids `32..1024`, species/channel indices `p_0..p_5`, `h_0..h_4`, `s_0..s_8`, calendar years `1900-2030`, mathematical exponents `10^{...}`, hardware version strings, and architecture/math constants explicitly anchored in `meta/claim_ledger.yaml`). Flag all remaining empirical decimals, percentages, multipliers, comma-grouped counts, and SHA-256 hex digests as `BLOCK` (`UNANCHORED_NUMERIC`).
  * **WHY:** Eliminates formatting noise while strictly enforcing Tier 0 Rule 5 on every empirical number.
* **REF-007 (LaTeX Log Severity Split in `verify_latex_build.py`):**
  * **WHAT:** Classify non-zero `latexmk` exit codes, `! ` errors, undefined control sequences, undefined citations/references, multiply defined labels, and overfull `\hbox > 10.0 pt` as `BLOCK`; classify `4.0-10.0 pt` overfull `\hbox`, `> 10.0 pt` overfull `\vbox`, `hyperref` PDF-string warnings, `fixltx2e`, and `balance` warnings as `WARN`; classify `< 4.0 pt` overfull boxes as `INFO`.
  * **WHY:** Keeps real build breaks and severe layout overflows fail-closed without blocking on minor `hyperref` or cosmetic typography warnings during baseline audits.
* **REF-008 (Semantic Reference Guard in `verify_bibtex_and_refs.py`):**
  * **WHAT:** Detect cross-domain mismatches (e.g., prose discussing `wsn`, `sensor`, `cryptographic`, `battery`, or `network` citing a table/figure caption restricted to botanical/autotrophic phenotypes without WSN/homomorphism/EEDSE terms) as `BLOCK` (`SEMANTIC_REF_MISMATCH`), duplicate labels or missing BibTeX fields as `BLOCK`/`WARN`, and low lexical overlap between prose context and target caption as `WARN`.
  * **WHY:** Catches structurally broken pointers (such as `01_introduction.tex:38` citing a botanical-only Table 1) that LaTeX compiles silently.

## Step 2: Adversarial Epistemic & Scope Audit (LLM Pass)

Perform this pass ONLY AFTER Step 1 succeeds with zero `BLOCK` errors:

1. **Overclaim & Causality Check:**
  * **WHAT:** Inspect every occurrence of strong epistemic verbs (*proves, guarantees, demonstrates, confirms, optimal, always, eliminates, completely*) in modified sections against `meta/claim_ledger.yaml`.
  * **WHY:** LLMs instinctively inflate scoped empirical results (e.g., 10-seed single-season persistence) into universal claims; reviewers reject overclaimed papers swiftly.
2. **WSN Homomorphism Boundary Honesty Check:**
  * **WHAT:** Verify that every WSN cybersecurity analogy respects the formal non-isomorphism boundaries (no hardware self-replication, non-rational cyber adversaries, RF vs. 2D PDE physics) and never implies that biological experiments physically simulate RF packet networks.
  * **WHY:** Protects scientific credibility in CS/Security communities.
3. **Dimensional & Symbol-Collision Check:**
  * **WHAT:** Verify every equation in modified sections against `meta/symbol_registry.yaml` for unique symbol assignment and matching physical units on LHS and RHS.
  * **WHY:** Prevents silent mathematical errors introduced during merges or notation cleanups.
4. **Brownfield Migration Completeness Check (Mode B only):**
  * **WHAT:** Cross-check `meta/migration_manifest.yaml` against the edited `.tex` files to confirm every `KEEP`, `PROMOTE`, `MERGE`, and `MOVE_TO_SI` item is accounted for with intact hypotheses and bounds.
  * **WHY:** Guarantees zero silent deletion of verified results.
5. **Language Profile Audit:**
  * **WHAT:** Scan for American spelling leaks (`-ize`, `behavior`, `neighbor`, `defense`, `modeling`), banned hype cliches, German calques, and sentences >32 words.
  * **WHY:** Enforces consistent, readable British English across the entire manuscript.

## Step 3: Blind Hostile-Reviewer Pass (Co-Author Simulation)

* **WHAT:** Read ONLY the rendered sections (ignoring `src/` and author intent) from the perspective of a skeptical *ACM TOMACS* / *SIMPAT* reviewer who is NOT a botanist. Report in `meta/audit_report.md`:
  1. Top 3 comprehension bottlenecks or unexplained prerequisite terms.
  2. Any abrupt section transition where the connection to the paper's core claim is unclear.
  3. Concrete, paragraph-level fixes (no generic praise).
* **WHY:** Directly operationalises co-author feedback (*"high information density, much prerequisite knowledge required, unclear connections between sub-aspects"*) as a repeatable pre-submission check.

## Output Artifact: `meta/audit_report.md`

Always conclude with a machine-readable verdict header:

```yaml
audit_timestamp: "<ISO-8601>"
deterministic_blocks: 0
epistemic_blocks: 0
warnings: <int>
verdict: "PASS" # or "BLOCKED"
```
