---
name: paper-architecture-and-narrative
type: Agent Skill
title: Paper Architecture and Narrative Designer
status: stable
stale_after: "2027-06-01T00:00:00Z"
version: 1.0
description: Designs manuscript structure, cognitive flow, venue alignment, main-vs-SI partitioning, and zero-loss brownfield migration plans before any prose is rewritten.
tags: [workflow, paper, architecture, narrative, migration]
generated: {by: "process:paper-sandbox-bootstrap", at: "2026-12-01T17:15:00Z"}
verified: {by: "process:paper-sandbox-bootstrap", at: "2026-12-01T17:15:00Z"}
sources:
  - id: sandbox_constitution
    resource: docs/latex/scientific_report/AGENTS.md
  - id: paper_orchestrator
    resource: .agents/skills/paper-orchestrator/SKILL.md
---

# Paper Architecture & Narrative Designer

Your job is to make complex, multi-disciplinary research effortless to follow for a strict Q1 peer reviewer - without diluting mathematical or engineering rigour.

## 1. Brownfield Diagnostic Audit (Mandatory When an Existing Draft Exists)

Before proposing structural changes, inspect all files in `sections/`, `tables/`, `figures/`, and `main.tex`, and compute five concrete diagnostics in `meta/narrative_diagnosis.md`:

1. **Discipline-Switch Density (Abstract + Sec. 1-2):**
  * **WHAT:** Count transitions between distinct specialist vocabularies (e.g., plant biochemistry, ecological theory, PDE numerics, HPC/ECS systems, WSN security).
  * **WHY:** Stacking four specialist vocabularies on page 1 forces even expert co-authors to constantly context-switch, creating the perception of "excessive information density" and "too much prerequisite knowledge".
2. **Thread Continuity Audit:**
  * **WHAT:** Track every pillar listed in `meta/manuscript_profile.yaml` (`mandatory_pillars`) across all sections. Flag any pillar introduced in Sec. 1 that vanishes for >35% of the manuscript before reappearing.
  * **WHY:** Disconnected themes (such as introducing WSN security on page 2 and dropping it until page 21) make secondary domains feel bolted on rather than structurally integrated.
3. **Forward-Reference Debt (Sec. 1-3):**
  * **WHAT:** Count `\ref` and `\eqref` pointers in early sections targeting labels defined >2 sections later.
  * **WHY:** Excessive forward references force readers into non-linear page flipping, breaking comprehension of how components connect.
4. **Dual-Formalisation Check:**
  * **WHAT:** Identify simplified/conceptual equations introduced in early motivation sections that are later superseded by canonical operational equations.
  * **WHY:** Teaching the reader two incompatible versions of the same model wastes cognitive budget and invites reviewers to spot notation inconsistencies.
5. **Unmodeled-Jargon Audit:**
  * **WHAT:** Cross-check domain-specific nouns in prose against state variables and operators in `src/phids/`. Flag terms describing wet-lab or botanical mechanisms that map only to a single scalar parameter (or nothing at all) in code.
  * **WHY:** Unmodeled specialist terminology demands heavy prerequisite knowledge from non-specialist reviewers while adding zero explanatory power about how the simulator actually works.

## 2. Target Architecture for CS / Modeling & Simulation Venues

When `manuscript_profile.yaml` targets **Computer Science / Modeling & Simulation** with a mandatory **WSN / Cybersecurity Structural Homomorphism**, enforce this structural grammar:

1. **Unified Problem Framing First (Section 1):**
  * **WHAT:** Open with the abstract systems/M&S problem - *deterministic, scalable simulation of spatially coupled, resource-constrained distributed defence systems under activation latency and asymmetric channel failure* - and position sessile flora and static battery-constrained WSNs immediately as two instances of that shared dynamical class, backed by a compact 4-5 row overview table.
  * **WHY:** Establishes one unified mental model from paragraph 1 so the reader immediately sees *why* botanical defence, hybrid PDE-ECS simulation, and WSN security belong in the same paper.
2. **Functional Domain Abstraction Without Duplicate Equations (Section 2):**
  * **WHAT:** Describe the five defence/interaction primitives functionally using a diagram and conceptual table. Keep ZERO displayed equations in Sec. 1-3. Replace unmodeled molecular mechanisms with concise functional descriptions plus citations.
  * **WHY:** Gives CS/M&S reviewers exactly the domain intuition needed to understand the simulator without requiring a biology degree, and establishes a single source of mathematical truth in Section 4.
3. **Focused M&S Related Work (Section 3):**
  * **WHAT:** Compare against existing simulators strictly along architectural axes that motivate PHIDS (spatial continuum transport, entity layout/throughput, multi-rate decoupling, determinism, DSE readiness). Delete unused competitor equations (e.g., external Hamiltonians never referenced again).
  * **WHY:** Related Work exists to carve out the research gap, not to serve as an encyclopaedia of unrelated formalisms.
4. **Canonical Model + Analytical Guarantees (Sections 4-5):**
  * **WHAT:** Present the complete mathematical formalism once (Sec. 4) followed by analytical bounds/propositions (Sec. 5), explicitly noting which guarantees are domain-invariant (e.g., bounded energy dissipation, critical response delay, delay-induced oscillation onset).
  * **WHY:** Demonstrates formal rigour cleanly and primes the reader for the cross-domain homomorphism later.
5. **Engine Architecture BEFORE the Complex Case Study (Section 6 before Section 7):**
  * **WHAT:** Place Computational Realisation (SoA-ECS layout, LLVM-JIT, bitwise wrapping, double-buffered OpenMP determinism, Roofline analysis, Zarr storage) *ahead of* the 11-species Ecotone evaluation.
  * **WHY:** In CS/M&S venues, the simulation engine and its determinism/scaling properties are primary contributions, not an implementation afterthought. Placing them before the case study also explains *how* thousands of calibration and Sobol runs were computationally feasible.
6. **Case Study Framed as an Engine & DSE Benchmark (Section 7):**
  * **WHAT:** Frame the $256\times256$ Central European ecotone as a heterogeneous 11-guild, 9-channel stress test validating zero-shot multi-fidelity scale transfer (TPE+ASHA), dual-channel resilience (wind ablation + upwind relay), and CRN Sobol variance screening. Keep functional guild roles in the main text; move full 11-species parameter tables and optimisation bounds to Supplementary Information (SI).
  * **WHY:** Preserves every empirical finding while preventing dense ecological parameter tables from drowning the M&S narrative.
7. **Formal Homomorphism, Explicit Non-Isomorphism Boundaries & EEDSE Transfer (Section 8):**
  * **WHAT:** Close the arc opened in Section 1 by formalising $\Psi: \mathcal{X}_{\text{eco}} \to \mathcal{X}_{\text{wsn}}$, explicitly stating physical breaking points (no hardware self-replication, non-rational cyber adversaries, RF vs. PDE transport), and mapping the concrete DSE artefacts from Sections 6-7 (CRN Sobol pruning, TPE+ASHA scale transfer, bit-exact SoA/Zarr replay) directly into static WSN security DSE.
  * **WHY:** CS/Security reviewers reward rigorous boundary honesty and concrete methodological transfer while rejecting hand-wavy biological metaphors.

## 3. Mandatory Output: `meta/migration_manifest.yaml` (Brownfield Safety)

* **WHAT:** Before any prose edit in Mode B, produce `meta/migration_manifest.yaml` listing EVERY existing section, theorem/proposition, equation block, table, and figure with fields: `id`, `source_file`, `disposition` (`KEEP` | `PROMOTE` | `REORDER` | `MERGE` | `MOVE_TO_SI` | `DELETE`), `target_file`, `label_remap` (old -> new, preferring label stability), and `rationale`.
* **WHY:** Makes large restructures auditable, reversible, and immune to accidental omission of proven results.

## 4. Connective Tissue & Progressive Disclosure Rules

* **WHAT:**
  * **Abstract Budget:** 180-240 words. Structure: Context/Gap (2 sentences) -> Architecture & Cross-Domain Framing (2 sentences) -> 2-3 Headline Quantitative Findings (2 sentences) -> Impact/Transfer (1 sentence). Omit micro-metrics (e.g., exact Zarr ratios, sub-experiment run splits, minor timing breakdowns).
  * **Section Bridge Rule:** Every top-level section MUST begin with a 1-2 sentence *connective bridge* explaining how it builds on the preceding section and what question it answers for the paper's core claim.
  * **Main-vs-SI Partitioning:** Keep the main manuscript focused on mechanisms, proofs/sketches, and headline evidence; offload exhaustive parameter tables, raw SHA-256 hash tables, extended hardware micro-benchmarks, and secondary derivations to `supplementary.tex` (cross-referenced via `xr-hyper` or Appendix).
* **WHY:** Directly eliminates "unclear connections between sub-aspects" and keeps cognitive load proportional to reader payoff.
