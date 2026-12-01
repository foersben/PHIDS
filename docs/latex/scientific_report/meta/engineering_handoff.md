# Engineering & Data Provenance Handoff Log

Per Tier 0 Rule 3 (`docs/latex/scientific_report/AGENTS.md`), manuscript agents must never patch `src/phids/`, modify `scripts/experiments/`, or extrapolate missing values inside `docs/latex/scientific_report/data/**`. Every discrepancy or unarchived empirical claim discovered during the baseline audit is logged below for engineering resolution or claim withdrawal prior to Phase 3 completion.

---

## Active Discrepancies & Missing Data Artefacts

### `HANDOFF-001` - Reference Baseline Swarm Size Mismatch (`priming.json` vs `tab:ecotone_theorem_parity`)

* **Manuscript Location:** `docs/latex/scientific_report/sections/07_case_studies.tex:223` (`Table~\ref{tab:ecotone_theorem_parity}`, Panel A)
* **Data Ground Truth:** `docs/latex/scientific_report/data/priming.json` and `docs/latex/scientific_report/data/ecotone_256x256/results/theorem_parity.json` (`harness_cor1_reference`)
* **Discrepancy:** Table Panel A labels the first row `Reference Baseline ($N_0 = 2$)` with $\theta_{\text{crit}} = 1.5530\,\text{h}$, whereas `data/priming.json` records `theorem2_params.N = 25` (`theta_exact_h = 1.552959`, because $(1/0.06 \ln(50/10) + 0.30(50-10))/25 = 1.552959\,\text{h}$). At $N_0 = 2$, $\theta_{\text{crit}}$ would be $19.41\,\text{h}$.
* **Disposition:** Manuscript defect - fix `$N_0 = 2$` to `$N_0 = 25$` (via `\MetricPrimingSwarmN{}`) during Phase 3 refactoring of Section 7.

### `HANDOFF-002` - Unrescaled vs 25x-Rescaled Analytical DDE Reference (`theorem_parity.json` vs `06_theoretical_invariants.tex`)

* **Manuscript Location:** `docs/latex/scientific_report/sections/06_theoretical_invariants.tex:95` and `122`, `main.tex:25`, `sections/01_introduction.tex:54`
* **Data Ground Truth:** `docs/latex/scientific_report/data/ecotone_256x256/results/theorem_parity.json` (`theorem2_analytical_reference_dde`)
* **Discrepancy:** The manuscript states parameters $r = 0.02\,\text{h}^{-1}$, $a = 0.002\,\text{cell}^{-1}\text{h}^{-1}$, $T_h = 7.5\,\text{h}$, $m_{\text{herb}} = 0.02\,\text{h}^{-1}$ yielding $\alpha = -5.56 \times 10^{-4}$ and $\tau^* = 2.38\,\text{h}$. In contrast, `theorem_parity.json` stores un-rescaled parameters (`tau_star = 0.095259`, `alpha = -0.013889`), which differ by an exact factor of $25$ ($2.38 / 25 = 0.0952$).
* **Action Needed:** Engineering/script owner should verify `scripts/experiments/paper_experiments.py` / `generate_paper_figures.py` and re-export `theorem_parity.json` with the matching $25\times$ time-rescaled reference values so `sync_metrics_from_data.py` can emit `\MetricDdeRefTauStar` directly from JSON.

### `HANDOFF-003` - Unarchived Pure-Python vs JIT Speedup & Micro-Timings (`138.0x`, `262.0x`)

* **Manuscript Locations:** `main.tex:25`, `sections/08_computational_realisation.tex:29`, `tables/tab08_hardware_execution_benchmarks.tex:26-27`
* **Missing Data:** `data/performance.json` contains compiled tick latencies (`1.25`, `2.59`, `36.62`, `57.23 ms`), thread scaling (`p=1..12`), wrap microbenchmarks, orchard Zarr compression, and grid hashes, **but lacks** the pure-Python baseline latencies (`156.46 ms`, `609.46 ms`), compiled $p=1$ latencies (`1.13 ms`, `2.33 ms`), and speedup factors (`138.0x`, `262.0x`).
* **Action Needed:** Export the JIT-off vs JIT-on benchmark records into `data/performance.json` (or a dedicated JSON under `data/`) before Phase 3 finalisation of Section 6, or withdraw those specific unarchived figures per Tier 0 Rule 5.

### `HANDOFF-004` - Unarchived Per-Stage Profiling Breakdown (`tab08` Panel B)

* **Manuscript Locations:** `sections/08_computational_realisation.tex:43`, `tables/tab08_hardware_execution_benchmarks.tex:43-49`
* **Missing Data:** Mean per-stage tick timings (`Flow`, `Life`, `Int`, `Sig`, `Diff`, `Reb/Tel`, e.g., `28.56 ms` / `44.2%`, `19.83 ms`, p95 lifecycle `77.94 / 57.23 ms`, `55.19 ms` median on ticks 10-35) are absent from `data/performance.json` and `data/ecotone_256x256/summary.json`.
* **Action Needed:** Archive the per-stage profiler output JSON under `data/` so `sync_metrics_from_data.py` can emit Panel B rows deterministically.

### `HANDOFF-005` - Unarchived Optuna Search Summary (`75` candidates, `331.5 s`, `73` pruned)

* **Manuscript Location:** `sections/07_case_studies.tex:77`
* **Missing Data:** `data/ecotone_256x256/optuna_runs/validation_ecotone_128x64_v1.json` stores the top 5 candidates and 3 validation runs, **but lacks** total trial count (`75`), pruned count (`73`), and total search wall-clock duration (`331.5 s`).
* **Action Needed:** Export an Optuna study summary JSON (`total_trials`, `pruned_trials`, `completed_trials`, `search_wall_s`) under `data/ecotone_256x256/optuna_runs/`.

### `HANDOFF-006` - Unarchived Sobol Wall-Clock Durations (`6,991.5 s`, `3,712.7 s`)

* **Manuscript Location:** `sections/07_case_studies.tex:311`
* **Missing Data:** Neither `sobol_128x64_n256_t1500.json` nor `sobol_256x256_n32_t1000.json` records `elapsed_s` / wall-clock runtime.
* **Action Needed:** Add `elapsed_s` metadata to both Sobol JSON outputs or omit unarchived wall-clock timings from prose.

### `HANDOFF-007` - Unarchived *Pieris brassicae* ($h_4$) Single-Trajectory Instrumentation

* **Manuscript Locations:** `sections/07_case_studies.tex:148`, `sections/09_discussion.tex:47`
* **Missing Data:** Per-event breakdown (`0` self-triggered `s_7` deaths, `2` collateral `s_7` deaths across `11` exposures, `48/50` non-host toxin casualties, `23` starved swarms, `133` feeding events across `497` checks) is not stored in `data/ecotone_256x256/**`.
* **Action Needed:** Export the instrumented trajectory summary JSON under `data/ecotone_256x256/results/` or withdraw the unbacked counts.

### `HANDOFF-008` - Calibrated vs Pre-Calibration Tick-331 Spatial Snapshot Metadata

* **Manuscript Location:** `sections/07_case_studies.tex:26` (`fig:ecotone_spatial_snapshot` caption)
* **Discrepancy / Missing Data:** Caption cites `13,880` active plants, `128` swarms, `3,867` heads, `10,331` CMN links (zoomed `1,020` plants, `11` swarms, `868` links), whereas `data/ecotone_256x256/summary.json` holds the *pre-calibration* tick-331 snapshot (`25,030` plants, `23,291` links).
* **Action Needed:** Save the calibrated tick-331 snapshot summary JSON emitted by `generate_ecotone_spatial_figure.py` into `data/ecotone_256x256/`.

### `HANDOFF-009` - Unarchived Calibrated SHA-256 Digests (`f5504cded...`, `2d9a0a17...`)

* **Manuscript Location:** `sections/appendix_reproducibility.tex:29-30` (`Table A.1`)
* **Missing Data:** The 5 pre-calibration digests are archived in `data/performance.json` and `data/ecotone_256x256/summary.json`, **but** the two calibrated Trial-2 digests (`Calibrated Twin` 400 ticks and `Calibrated Ecotone` 200 ticks) are not present in any JSON under `data/**`.
* **Action Needed:** Record both calibrated determinism digests in `data/ecotone_256x256/summary.json` (or `data/performance.json`).
