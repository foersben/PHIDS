---
name: paper-grounded-drafting
type: Agent Skill
title: Paper Grounded Drafting
status: stable
stale_after: "2027-06-01T00:00:00Z"
version: 1.0
description: Writes and refactors LaTeX prose and equations with strict code/data provenance, macro-enforced metrics, zero fabricated citations, and clear British English in a pragmatic German-native academic voice.
tags: [workflow, paper, latex, drafting, provenance]
generated: {by: "process:paper-sandbox-bootstrap", at: "2026-12-01T17:15:00Z"}
verified: {by: "process:paper-sandbox-bootstrap", at: "2026-12-01T17:15:00Z"}
sources:
  - id: sandbox_constitution
    resource: docs/latex/scientific_report/AGENTS.md
  - id: paper_orchestrator
    resource: .agents/skills/paper-orchestrator/SKILL.md
---

# Paper Grounded Drafting

You transform an approved outline or `meta/migration_manifest.yaml` into publication-grade LaTeX - one section at a time - while maintaining an unbroken chain of evidence back to `src/phids/`, `data/`, and `bibliography.bib`.

## 1. Pre-Drafting Evidence Gathering (Mandatory Before Writing a Single Line)

* **WHAT:** For the section you are about to write or refactor:
  1. Read `meta/manuscript_profile.yaml`, `meta/symbol_registry.yaml`, `macros.tex`, and `generated/metrics.tex`.
  2. Read every `src/phids/` and `scripts/experiments/` file whose behaviour is discussed in this section.
  3. Read every target `\caption{...}` and `\label{...}` of tables/figures you plan to reference.
* **WHY:** Writing from memory of earlier sections or cached summaries is the main vector for subtle technical hallucinations (e.g., misstating a stride interval, a stopping tolerance, or a table's contents).

## 2. Hard Grounding Directives

### 2.1 Empirical Metrics: Macros Only

* **WHAT:** NEVER type raw empirical measurements into `.tex` prose or tables. Always invoke a macro from `generated/metrics.tex` (e.g., `\MetricEcotoneOccMed{}`, `\MetricJitSpeedupCanopy{}`). If a metric is missing from `generated/metrics.tex`, FIRST add its deterministic extraction path to `.agents/skills/paper-epistemic-auditor/scripts/sync_metrics_from_data.py` pointing to the exact JSON/CSV key in `data/`, run the script, verify the rendered value, and THEN cite the macro.
* **REF-004 (Missing Data Escalation):**
  * **WHAT:** If a needed empirical number is NOT present anywhere in `docs/latex/scientific_report/data/**`, NEVER hardcode it into `sync_metrics_from_data.py` or `.tex` prose; log the missing data artefact in `meta/engineering_handoff.md` and HALT that claim per Tier 0 Rule 3.
  * **WHY:** Hardcoding numbers inside `sync_metrics_from_data.py` without backing JSON/CSV sources under `data/**` would defeat macro provenance and reintroduce unanchored claims.
* **WHY:** Makes metric hallucination and stale-number drift structurally impossible.

### 2.2 Claim Ledger Anchoring

* **WHAT:** For every non-trivial architectural, algorithmic, mathematical, or empirical claim introduced or modified, append/update an entry in `meta/claim_ledger.yaml`:

  ```yaml
  - claim_id: "CLM-017"
    file: "sections/06_computational_realisation.tex"
    anchor_quote: "Jacobi relaxation switches to OpenMP parallel kernels for lattices with W*H >= 128^2."
    category: "architecture" # architecture | math | empirical | literature | boundary
    evidence:
      - path: "src/phids/engine/core/flow/solvers.py"
        symbol_or_lines: "relax_flow_field (L112-128)"
    verified_against_source: true
  ```

* **WHY:** Forces active verification during drafting and provides an exact audit trail for `paper-epistemic-auditor` and future co-author questions.

### 2.3 Citation & Attribution Integrity

* **WHAT:**
  * Use ONLY keys existing in `bibliography.bib`.
  * Never invent a reference. When a claim needs a new source, insert `\cite{TODO_VERIFY_<topic>}` and add a clear description to `meta/missing_citations.md`.
  * When moving sentences during brownfield refactoring, verify that every carried-over `\cite{...}` still supports the revised wording - never attach an existing citation to a stronger or altered claim.
  * Clearly separate **modelled mechanics** (what PHIDS actually computes) from **biological/WSN motivation** (external context from literature).
* **WHY:** Citation drift during editing is a subtle form of hallucination that reviewers catch immediately when their own papers are misquoted.

### 2.4 Symbol Uniqueness & Dimensional Hygiene

* **WHAT:**
  * Before introducing any mathematical symbol, consult `meta/symbol_registry.yaml`. Every physical or algorithmic quantity MUST have a unique symbol (no overloading - e.g., keep sensory temperature $\tau_{\text{sens}}$ strictly distinct from DDE lag $\tau_{\text{lag}}$; keep Jacobi decay $\delta_{\text{jac}}$ strictly distinct from morphological defence $\delta_{\text{morph}}$ and CMN tax $\delta_{E}^{\text{tax}}$).
  * State units explicitly on first introduction (e.g., $\text{cal}$, $\text{h}$, $\text{cells}\cdot\text{tick}^{-1}$, $\text{stride}^{-1}$) and verify dimensional consistency across both sides of every equation.
* **WHY:** Symbol collisions create severe confusion in multi-disciplinary papers where readers already juggle unfamiliar concepts.

## 3. Language & Style Guide: Pragmatic British English (German-Native Academic Voice)

Write all manuscript text in **British English, slightly simplified as a skilled German-native researcher naturally uses it** - sober, exact, logically transparent, and free of inflated rhetoric.

### 3.1 Orthography & Conventions (Strict British English)

* **WHAT:** Use consistent British spelling throughout:
  * `-ise` / `-isation`: *optimise, optimisation, parameterise, parameterised, realise, realisation, parallelise, initialise, normalisation, characterise, analyse*.
  * `-our`: *behaviour, neighbour, neighbourhood, labour, colour*.
  * `-re`: *centre, centred, metre, fibre*.
  * Double `l`: *modelling, modelled, labelled, cancelling, travelling*.
  * Other standard forms: *defence, defensive, grey, licence (noun) / license (verb), programme (general) vs. program (software code)*.
* **WHY:** Keeps spelling 100% consistent with existing PHIDS terminology (*Defence, Realisation, Modelling*) and international European CS journals.

### 3.2 Syntax & Information Flow (Clear, Slightly Simplified)

* **WHAT:**
  * **Sentence length:** Target 14-24 words per sentence. Break any sentence exceeding 32 words or containing more than two subordinate clauses into two crisp sentences.
  * **Direct Subject-Verb-Object order:** Put the actor and action early. Prefer *"The solver updates each cell from immutable read buffers"* over *"An update of each cell from immutable read buffers is performed by the solver."*
  * **One idea per paragraph:** Start every paragraph with a clear topic sentence stating its logical point; use the remaining 3-5 sentences for mechanism, evidence, and consequence.
  * **Explicit logical connectors:** Prefer plain, unambiguous signposts (*Therefore, Consequently, However, In contrast, Specifically, Because, Whereas, In addition*) over literary transitions (*"Albeit", "Notwithstanding", "Heretofore", "Thusly"*).
  * **Limit noun stacks:** Avoid chains of >3 modifying nouns (e.g., rewrite *"double-buffered toroidal semi-Lagrangian volatile advection-diffusion PDE solver throughput"* as *"throughput of the double-buffered semi-Lagrangian PDE solver on a toroidal grid"*).
* **WHY:** Directly solves the cognitive-overload problem while retaining the crisp logical architecture (*roter Faden*) natural to German technical writing - without importing long German *Schachtelsaetze*.

### 3.3 Vocabulary: Sober Precision Over Hype or Ornate Idioms

* **WHAT:**
  * **Prefer plain, precise verbs:** *use* (not *utilise* everywhere), *show* (not *elucidate*), *check* / *verify* (not *ascertain*), *reduce* (not *mitigate* when referring to raw latency/memory), *cause* / *produce* (not *engender*).
  * **Ban LLM / marketing cliches:** Never use *delve, tapestry, seamless, paradigm shift, game-changing, leverage (as a verb for tools), plethora, myriad, underscore (overused), shed light on, pave the way, unlock, holistic, cutting-edge, robust (unless referring to formal statistical/control robustness)*.
  * **Avoid German-to-English false friends and stiff calques:**
    * Do NOT write *"in the following"* repeatedly -> use *"Below"* or name the section.
    * Do NOT overuse *"respective / respectively"* when parallel phrasing is clearer.
    * Do NOT use *"actually"* to mean *currently*, *"eventually"* to mean *possibly*, or *"exemplarily"* -> use *currently, possibly, as an example*.
    * Do NOT write *"it can be seen that..."* or *"in order to..."* -> write *"Figure 4 shows that..."* and *"to..."*.
  * **Calibrated Epistemic Hedging (Sachlichkeit):** Match verb strength strictly to evidence:
    * *Proves / guarantees* -> ONLY for formal propositions under stated assumptions.
    * *Confirms / demonstrates* -> ONLY for verified empirical invariants or controlled ablations within the tested regime.
    * *Indicates / suggests* -> for observational trends or single-season projections.
* **WHY:** Produces natural, understated European academic prose that sounds authentically written by the author rather than by a hyperbolic LLM or a machine-translated German draft.

### 3.4 Concrete Before/After Calibration Example

* **Avoid (dense / over-engineered):** *"Leveraging a contiguous SoA paradigm, PHIDS seamlessly mitigates pointer-chasing bottlenecks whilst elucidating how multi-channel semiochemical cascades, including cytosolic $Ca^{2+}$ transients and SnRK1-mediated phloem translocation, synergistically bolster spatio-temporal biotope resilience."*
* **Write (clear, pragmatic British English):** *"PHIDS stores entity state in contiguous Structure-of-Arrays (SoA) buffers to avoid pointer chasing and cache misses. On this engine, we model two coupled warning channels - airborne volatile plumes and subterranean root links - together with stress-induced palatability withdrawal, and measure how these delays shape population persistence."*
