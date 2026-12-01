# Baseline Epistemic & Production Audit (`docs/latex/scientific_report/`)

This baseline audit was executed in Phase 2 (Read-Only Baseline Mode) prior to modifying any existing `.tex` or `.bib` file. It separates pre-existing defects in the unmodified manuscript from future drafting regressions.

## 1. Deterministic Verification Suite Results (`just paper-audit`)

| Verifier Script | Status | `BLOCK` | `WARN` | `INFO` | Key Findings |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `sync_metrics_from_data.py --check` | `PASS` | `0` | `0` | `0` | `314` macros generated deterministically from `data/**` into `generated/metrics.tex` |
| `verify_numeric_claims.py` | `BLOCKED` | `1103` | `0` | `0` | Raw empirical figures and SHA-256 hashes typed inline across `.tex` files instead of `\Metric*` macros |
| `verify_code_parity.py` | `BLOCKED` | `1` | `5` | `0` | All `10` `claim_ledger.yaml` code anchors pass AST checks; `1` data mismatch (`N_0 = 2` vs `N = 25`); `5` scaling gaps (`tau*`) |
| `verify_bibtex_and_refs.py` | `BLOCKED` | `1` | `1` | `0` | `65/65` BibTeX keys valid (`0` missing, `0` uncited); `1` semantic ref mismatch at `01_introduction.tex:38`; `1` stacked heading label |
| `verify_latex_build.py` | `PASS` | `0` | `8` | `2` | `latexmk` exited `0`; `6` `hyperref` PDF-string warnings, `fixltx2e`, `balance`, `2` minor `< 1 pt` overfull `\hbox` |

### 1.1 Unanchored Empirical Numbers Breakdown (`verify_numeric_claims.py`)

* `sections/07_case_studies.tex`: `713` findings
* `tables/tab07_case_study_configurations.tex`: `161` findings
* `tables/tab08_hardware_execution_benchmarks.tex`: `75` findings
* `sections/08_computational_realisation.tex`: `29` findings
* `sections/06_theoretical_invariants.tex`: `24` findings
* `sections/appendix_reproducibility.tex`: `16` findings (including `7` raw 64-character SHA-256 hashes)
* `main.tex`: `15` findings
* `sections/09_discussion.tex`: `15` findings
* `sections/05_mathematical_framework.tex`: `13` findings
* `tables/tab01_energetic_allocation_tradeoffs.tex`: `14` findings
* `sections/04_related_works.tex`: `12` findings
* `sections/02_biological_domain.tex`: `7` findings
* `sections/01_introduction.tex`: `5` findings
* `tables/tab04_simulator_benchmarking.tex`: `3` findings
* `sections/10_conclusion.tex`: `1` finding

## 2. Pre-Existing Concrete Defects (`BLOCK` & `WARN`)

### 2.1 Fail-Closed `BLOCK` Defects

1. **Semantic `\ref` Mismatch (`sections/01_introduction.tex:38`):**
  * The WSN security paragraph states that *"Static sensor deployments face a parallel energy-allocation trade-off to sessile flora (Table~\ref{tab:energetic_allocation_tradeoffs})"*, yet `tab01_energetic_allocation_tradeoffs.tex` lists solely autotrophic plant phenotypes (`Pioneer Autotroph`, `Constitutive Armoured`, `Inducible Synthesiser`, `Symbiotic Networker`) with zero WSN content.
2. **Data Parity Error (`sections/07_case_studies.tex:223`):**
  * `Table~\ref{tab:ecotone_theorem_parity}` Panel A labels Row 1 as `Reference Baseline ($N_0 = 2$)` with $\theta_{\text{crit}} = 1.5530\,\text{h}$. Both `data/priming.json` (`theorem2_params.N = 25`) and `data/ecotone_256x256/results/theorem_parity.json` (`harness_cor1_reference`) record $N = 25$ (with $N_0 = 2$, Eq. `theta_crit_exact` yields $19.41\,\text{h}$).
3. **Unarchived Empirical Claims (`meta/engineering_handoff.md`):**
  * `9` sets of published figures or digests lack backing artefacts in `docs/latex/scientific_report/data/**` (`HANDOFF-002` through `HANDOFF-009`), blocking full `\Metric*` macro migration until either exported into `data/**` or withdrawn from prose.
4. **Unanchored Empirical Transcriptions (`1,103` tokens):**
  * Empirical numbers across `main.tex`, `sections/`, and `tables/` are currently hardcoded rather than emitted via `generated/metrics.tex` macros.

### 2.2 Advisory `WARN` Defects & Production Hygiene Issues

* **Symbol Collisions (`6` active overloads in `meta/symbol_registry.yaml`):** `\tau` (4 meanings), `\delta` (6 meanings), `\alpha`/`\beta` (4 meanings), `\eta` (2 meanings), `p` (4 meanings), and `K`/`K_d` (3 meanings).
* **Stacked Heading Labels (`sections/09_discussion.tex:18-19`):** `\subsection{Structural Homomorphism...}` carries both `\label{sec:wsn_isomorphism}` and `\label{subsec:wsn_actionable_protocols}`.
* **Time-Scale Provenance Gap (`5` locations):** `main.tex:25`, `01_introduction.tex:54`, and `06_theoretical_invariants.tex:13,95,122` cite the $25\times$ rescaled Hopf criterion $\tau^* = 2.38\,\text{h}$, whereas `data/ecotone_256x256/results/theorem_parity.json` stores the unrescaled value `0.095259`.
* **Missing Figure Provenance Comments (`6/6` wrappers):** None of `figures/fig01_*.tex`..`fig08_*.tex` contain a `% Source: scripts/experiments/... -> data/...` provenance header.
* **Non-Contiguous Numeric Filenames:** `sections/` skips `03_` (`01_`, `02_`, `04_`..`10_`); `tables/` skips `tab03`, `tab05`, `tab06` (and `tab09` renders as Table 12); `figures/` skips `fig03`, `fig04` (and `fig08` renders as Figure 6).
* **LaTeX Log Warnings (`8` warnings):** `6` `hyperref` PDF-string math-in-section-title warnings, `fixltx2e` deprecation notice, and `balance` column-placement notice.

## 3. Verdict Header

```yaml
audit_timestamp: "2026-12-01T17:25:00Z"
deterministic_blocks: 1105
epistemic_blocks: 9
warnings: 14
verdict: "BLOCKED"
```
