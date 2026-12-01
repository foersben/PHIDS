# Controlled Rule-Refinement Log (`paper-*` Skills)

This log records all Tier-1 refinements applied under Phase 4 of `paper-orchestrator`. Every entry passes a mandatory Tier-0 Safety Check verifying zero relaxation of any immutable axiom in `docs/latex/scientific_report/AGENTS.md`.

## 2026-12-01 - Initial Repo-Grounded Calibration

### `REF-001` - OKF v0.2 Frontmatter & Rule 04 Markdown Compliance

* **Friction Observed:** `scripts/governance/validate_okf.py` validates every Markdown file under `.agents/` (requiring OKF v0.2 frontmatter with `type`, `status`, valid ISO 8601 UTC timestamps, and existing `sources`), whilst `scripts/governance/verify_markdown_rules.py` enforces Rule 04 (ASCII `-` only, `* ` unordered lists, zero trailing whitespace) across both `.agents/` and `docs/` (including `docs/latex/**`).
* **Root-Cause Diagnosis:** The generic skill drafts lacked OKF v0.2 frontmatter and contained unicode em/en-dashes (`U+2014`, `U+2013`) plus `- ` list markers that would fail pre-commit hooks.
* **Tier-0 Safety Check:** `PASS` - Formatting `.md` files per repository pre-commit rules does not alter or weaken any Tier-0 writing or verification axiom.
* **Applied Patch (`paper-orchestrator/SKILL.md`):**
  * **WHAT:** Require OKF v0.2 frontmatter on all `.agents/skills/paper-*/SKILL.md` files and Rule 04 formatting (`* ` lists, ASCII `-`) on all `.md` files under `.agents/` and `docs/latex/`, whilst preserving standard LaTeX `--`/`---` typography inside `.tex` files.
  * **WHY:** Prevents pre-commit hook rejections whilst keeping `.tex` typesetting conventions intact.
* **Regression Check:** Verified via `uv run python scripts/governance/validate_okf.py` and `uv run python scripts/governance/verify_markdown_rules.py`.

### `REF-002` - Unified `uv run` Toolchain & Verifier Code Hygiene

* **Friction Observed:** PHIDS root `AGENTS.md` prohibits bare `python` invocations and enforces Ruff, strict Mypy, and cognitive complexity `<= 15` (`just complexity`) across repository Python files.
* **Root-Cause Diagnosis:** Unconstrained verifier scripts under `.agents/skills/paper-epistemic-auditor/scripts/` could trigger `just complexity` failures or drift from repo typing/linting standards.
* **Tier-0 Safety Check:** `PASS` - Raising code quality of verifier scripts strengthens deterministic audit reliability.
* **Applied Patch (`paper-orchestrator/SKILL.md`):**
  * **WHAT:** Mandate `uv run python` for all paper script invocations and require SPDX headers, `ruff check`, `mypy --strict`, and cognitive complexity `<= 15` on all verifier scripts.
  * **WHY:** Ensures manuscript tooling integrates cleanly with repository quality gates.
* **Regression Check:** Verified via `uv run ruff check`, `uv run mypy --strict`, and `uvx complexipy --failed`.

### `REF-003` - `Justfile` `[group("paper")]` Namespace Integration

* **Friction Observed:** `Justfile` already defines a `[group("paper")]` section containing `paper-build`, `paper-clean`, `paper-figures`, and `paper-experiments`.
* **Root-Cause Diagnosis:** Adding ungrouped recipes or modifying existing `paper-build` behaviour without preserving `make -C docs/latex/scientific_report` would break existing workflow expectations.
* **Tier-0 Safety Check:** `PASS` - Preserves Tier-0 Rule 4 (zero interference with development tooling).
* **Applied Patch (`paper-orchestrator/SKILL.md`, `paper-latex-production/SKILL.md`, `Justfile`):**
  * **WHAT:** Place `paper-sync` and `paper-audit` inside `[group("paper")]` and wire `paper-build` to invoke `@just paper-sync` prior to `make -C docs/latex/scientific_report`.
  * **WHY:** Guarantees metrics are always synchronised before PDF builds with zero impact on developer recipes.
* **Regression Check:** Verified `just paper-sync` and `just paper-audit`.

### `REF-004` - Missing Data Escalation Guard in `sync_metrics_from_data.py`

* **Friction Observed:** Several metrics cited in the current draft (e.g., pure-Python vs JIT speedups `138.0x`/`262.0x`, per-stage profiling breakdowns, Optuna trial count `75`, Sobol wall-clock times, and calibrated tick-331 snapshot counts) are absent from `docs/latex/scientific_report/data/**`.
* **Root-Cause Diagnosis:** Without an explicit prohibition, an agent might hardcode missing numbers inside `sync_metrics_from_data.py` just to create a `\Metric*` macro.
* **Tier-0 Safety Check:** `PASS` - Directly reinforces Tier-0 Rules 3 and 5.
* **Applied Patch (`paper-grounded-drafting/SKILL.md`):**
  * **WHAT:** Prohibit adding hardcoded fallback values to `sync_metrics_from_data.py`; if an empirical figure is missing from `data/**`, log it in `meta/engineering_handoff.md` and halt that claim.
  * **WHY:** Ensures every `\Metric*` macro traces deterministically to an actual file in `data/**`.
* **Regression Check:** Confirmed `sync_metrics_from_data.py` reads exclusively from `data/**`.

### `REF-005` - Exact PHIDS AST Parity Targets

* **Friction Observed:** Generic AST parity instructions did not specify which PHIDS modules own each architectural constant and buffer dtype invariant.
* **Root-Cause Diagnosis:** `src/phids/` distributes constants across `shared/constants.py`, `engine/core/flow/solvers.py`, `engine/core/diffusion.py`, `engine/core/biotope.py`, `api/schemas/simulation.py`, and `engine/systems/interaction/movement/choices.py`.
* **Tier-0 Safety Check:** `PASS` - Strengthens Tier-0 Rule 7 with exact module bindings.
* **Applied Patch (`paper-epistemic-auditor/SKILL.md` & `verify_code_parity.py`):**
  * **WHAT:** Bind `verify_code_parity.py` via Python AST to those exact seven source files plus `meta/claim_ledger.yaml` symbol/line checks and `priming.json`/`theorem_parity.json` data checks.
  * **WHY:** Eliminates brittle regex checks over Python code and mirrors `scripts/governance/verify_code_invariants.py`.
* **Regression Check:** Executed `verify_code_parity.py` and confirmed detection of `DATA_PARITY_MISMATCH` (`N_0 = 2` vs `N = 25`).

### `REF-006` - Structural Allowlist for `verify_numeric_claims.py`

* **Friction Observed:** Raw LaTeX files contain many non-empirical numbers (spacing lengths like `1.5pt`, `\hsize=1.08\hsize`, `\cmidrule(lr){2-4}`, power-of-two grid sizes `256 x 256`, species indices `p_0..p_5`, hardware specs like `i7-10750H`, and architectural constants anchored in `claim_ledger.yaml`).
* **Root-Cause Diagnosis:** Naive regex scanning of `.tex` files produces hundreds of formatting false positives, inducing alert fatigue.
* **Tier-0 Safety Check:** `PASS` - Only structural LaTeX syntax, small structural integers, grid dimensions, indices, years, and ledger-verified code constants are allowlisted; all empirical measurements remain `BLOCK`.
* **Applied Patch (`paper-epistemic-auditor/SKILL.md` & `verify_numeric_claims.py`):**
  * **WHAT:** Strip LaTeX formatting commands and units before scanning, allowlist structural tokens and ledger-anchored constants, and flag all remaining decimals, grouped integers, and SHA-256 digests as `BLOCK`.
  * **WHY:** Separates typesetting syntax from empirical provenance enforcement.
* **Regression Check:** Baseline run cleanly separates unanchored empirical metrics from LaTeX layout dimensions.

### `REF-007` - `verify_latex_build.py` Log Severity Split

* **Friction Observed:** The existing manuscript builds cleanly with `latexmk`, yet `main.log` contains minor `hyperref` PDF-string warnings, `fixltx2e`/`balance` notices, and `< 1 pt` overfull `\hbox` notices alongside one-line layout notes.
* **Root-Cause Diagnosis:** Treating every log notice identically obscures true errors (`Undefined control sequence`, severe `> 10 pt` box overflows, undefined references).
* **Tier-0 Safety Check:** `PASS` - All compilation errors, undefined refs/cites, multiply defined labels, and severe overflows (`> 10 pt`) remain fail-closed `BLOCK`.
* **Applied Patch (`paper-epistemic-auditor/SKILL.md` & `verify_latex_build.py`):**
  * **WHAT:** Split `main.log` diagnostics into `BLOCK` (errors, undefined/duplicate refs or cites, overfull `\hbox > 10 pt`), `WARN` (`4-10 pt` overfull `\hbox`, `> 10 pt` `\vbox`, `hyperref`/`fixltx2e`/`balance` warnings), and `INFO` (`< 4 pt` boxes).
  * **WHY:** Provides actionable signal without masking build regressions.
* **Regression Check:** Verified against live `latexmk` execution on `main.tex`.

### `REF-008` - Semantic Reference Guard Domain Rules

* **Friction Observed:** In `sections/01_introduction.tex:38`, a paragraph discussing WSN security trade-offs cites `Table~\ref{tab:energetic_allocation_tradeoffs}`, whose caption and rows cover strictly autotrophic botanical phenotypes (`Pioneer Autotroph`, `Constitutive Armoured`, `Inducible Synthesiser`, `Symbiotic Networker`) with zero WSN content.
* **Root-Cause Diagnosis:** Standard LaTeX compilers only verify that a label exists, not that its domain matches the citing sentence.
* **Tier-0 Safety Check:** `PASS` - Adds a stricter verification invariant preventing misleading cross-references.
* **Applied Patch (`paper-epistemic-auditor/SKILL.md` & `verify_bibtex_and_refs.py`):**
  * **WHAT:** Inspect surrounding sentence tokens for every `\ref{tab:...}` and `\ref{fig:...}` and emit `BLOCK` (`SEMANTIC_REF_MISMATCH`) when WSN/cybersecurity prose cites a botanical-only target lacking WSN/homomorphism terms.
  * **WHY:** Deterministically catches cross-domain reference bugs before peer review.
* **Regression Check:** Confirmed `verify_bibtex_and_refs.py` flags `sections/01_introduction.tex:38` as `BLOCK`.
