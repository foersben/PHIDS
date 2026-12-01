# SPDX-FileCopyrightText: 2026 Benjamin Förster
# SPDX-License-Identifier: EUPL-1.2 OR LicenseRef-PHIDS-Commercial

r"""Deterministic data-to-LaTeX macro generator for PHIDS manuscript metrics.

Reads empirical JSON artefacts exclusively from `docs/latex/scientific_report/data/**`,
computes summary statistics and paired Wilcoxon tests where required, records sorted
SHA-256 input provenance headers, and emits strictly alphabetic `\\newcommand` macros
into `docs/latex/scientific_report/generated/metrics.tex`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import wilcoxon  # type: ignore[import-untyped]

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _tex_common import DATA_DIR, GENERATED_DIR, rel_report_path, sha256_file  # noqa: E402

OUTPUT_PATH: Path = GENERATED_DIR / "metrics.tex"


def _load_json(rel_path: str, hashes: dict[str, str]) -> dict[str, Any]:
    """Load a JSON file under `data/` and record its SHA-256 digest."""
    path = DATA_DIR / rel_path
    hashes[rel_path] = sha256_file(path)
    loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return loaded


def _fmt_comma_int(value: int | float) -> str:
    """Format an integer with LaTeX brace-grouped thousands separators."""
    rounded = round(value)
    formatted = f"{rounded:,}".replace(",", "{,}")
    return formatted


def _fmt_comma_float(value: float, decimals: int) -> str:
    """Format a float with LaTeX brace-grouped thousands separators."""
    formatted = f"{value:,.{decimals}f}"
    return formatted.replace(",", "{,}")


def _iqr_stats(values: list[float]) -> tuple[float, float, float]:
    """Return (median, Q25, Q75) using linear interpolation matching NumPy."""
    arr = np.asarray(values, dtype=np.float64)
    med = float(np.median(arr))
    q25 = float(np.percentile(arr, 25))
    q75 = float(np.percentile(arr, 75))
    return med, q25, q75


def _collect_performance_macros(hashes: dict[str, str]) -> list[tuple[str, str]]:
    """Extract hardware benchmark, scaling, wrap, and Zarr macros."""
    perf = _load_json("performance.json", hashes)
    summary = _load_json("ecotone_256x256/summary.json", hashes)
    macros: list[tuple[str, str]] = []

    tick_by_scen = {row["scenario"]: row for row in perf["tick_cost"]}
    orchard = tick_by_scen["wind_tunnel_orchard"]
    canopy = tick_by_scen["eternal_canopy_blueprint"]
    sparse = tick_by_scen["benchmarking_example"]
    eq_dense = tick_by_scen["ecosystem_equilibrium_benchmark_256x256"]

    macros.extend(
        [
            ("MetricPerfOrchardMedianMs", f"{orchard['ms_per_tick_median']:.2f}"),
            ("MetricPerfOrchardPninetyfiveMs", f"{orchard['ms_per_tick_p95']:.2f}"),
            ("MetricPerfCanopyMedianMs", f"{canopy['ms_per_tick_median']:.2f}"),
            ("MetricPerfCanopyPninetyfiveMs", f"{canopy['ms_per_tick_p95']:.2f}"),
            ("MetricPerfSparseMedianMs", f"{sparse['ms_per_tick_median']:.2f}"),
            ("MetricPerfSparsePninetyfiveMs", f"{sparse['ms_per_tick_p95']:.2f}"),
            ("MetricPerfEqMedianMs", f"{eq_dense['ms_per_tick_median']:.2f}"),
            ("MetricPerfEqPninetyfiveMs", f"{eq_dense['ms_per_tick_p95']:.2f}"),
            ("MetricPerfEqPlantsEnd", _fmt_comma_int(eq_dense["plants_end"])),
            ("MetricPerfSparsePlantsEnd", _fmt_comma_int(sparse["plants_end"])),
        ]
    )

    threads = {int(row["threads"]): row for row in perf["thread_scaling"]}
    t1_med = float(threads[1]["ms_per_tick_median"])
    t6_med = float(threads[6]["ms_per_tick_median"])
    macros.extend(
        [
            ("MetricPerfThreadOneMedianMs", f"{t1_med:.2f}"),
            ("MetricPerfThreadTwoMedianMs", f"{threads[2]['ms_per_tick_median']:.1f}"),
            ("MetricPerfThreadFourMedianMs", f"{threads[4]['ms_per_tick_median']:.1f}"),
            ("MetricPerfThreadSixMedianMs", f"{t6_med:.1f}"),
            ("MetricPerfThreadTwelveMedianMs", f"{threads[12]['ms_per_tick_median']:.1f}"),
            ("MetricPerfThreadSpeedupPeak", f"{t1_med / t6_med:.2f}"),
        ]
    )

    wrap = perf["wrap_microbenchmark_ns_per_op"]
    mod_ns = float(wrap["modulo"])
    bit_ns = float(wrap["bitmask"])
    macros.extend(
        [
            ("MetricPerfWrapModuloNs", f"{mod_ns:.2f}"),
            ("MetricPerfWrapBitmaskNs", f"{bit_ns:.2f}"),
            ("MetricPerfWrapSpeedup", f"{mod_ns / bit_ns:.1f}"),
        ]
    )

    rep = perf["replay"]
    raw_mb = float(rep["raw_float32_bytes"]) / (1000.0 * 1000.0)
    disk_mb = float(rep["disk_bytes"]) / (1000.0 * 1000.0)
    macros.extend(
        [
            ("MetricZarrOrchardTicks", str(rep["ticks"])),
            ("MetricZarrOrchardRawMb", f"{raw_mb:.2f}"),
            ("MetricZarrOrchardDiskMb", f"{disk_mb:.2f}"),
            ("MetricZarrOrchardRatio", f"{raw_mb / disk_mb:.1f}"),
        ]
    )

    zarr_eco = summary["zarr_replay"]
    lat_eco = summary["latency_ms"]
    showcase = summary["showcase_state"]
    eco_flora_tot = sum(int(v) for v in showcase["flora_counts"].values())
    macros.extend(
        [
            ("MetricZarrEcotoneFrames", str(zarr_eco["frames"])),
            ("MetricZarrEcotoneRawMb", _fmt_comma_float(float(zarr_eco["raw_float32_mb"]), 1)),
            ("MetricZarrEcotoneDiskMb", f"{zarr_eco['compressed_mb']:.2f}"),
            ("MetricZarrEcotoneRatio", f"{zarr_eco['compression_ratio']:.2f}"),
            ("MetricZarrEcotoneMedianMs", f"{lat_eco['median']:.2f}"),
            ("MetricZarrEcotonePninetyfiveMs", f"{lat_eco['p95']:.2f}"),
            ("MetricPrecalShowcaseFlora", _fmt_comma_int(eco_flora_tot)),
            ("MetricPrecalShowcaseMyco", _fmt_comma_int(showcase["myco_links"])),
        ]
    )

    det_grids = perf["determinism_grids"]
    det_eco = summary["determinism"]
    macros.extend(
        [
            ("MetricHashOrchard", det_grids["64x32_orchard"]["hashes"]["threads=1#0"]),
            ("MetricHashCanopy", det_grids["128x128_canopy"]["hashes"]["threads=1#0"]),
            ("MetricHashEquilibrium", det_grids["256x256_equilibrium"]["hashes"]["threads=1#0"]),
            ("MetricHashPrecalTwin", det_eco["twin_128x64"]["digest"]),
            ("MetricHashPrecalEcotone", det_eco["flagship_256x256"]["digest"]),
        ]
    )
    return macros


def _collect_calibration_macros(hashes: dict[str, str]) -> list[tuple[str, str]]:
    """Extract Optuna TPE+ASHA calibration and zero-shot scale transfer macros."""
    val = _load_json("ecotone_256x256/optuna_runs/validation_ecotone_128x64_v1.json", hashes)
    confirm = _load_json("ecotone_256x256/optuna_runs/confirm_256x256_trial2_seed42.json", hashes)
    macros: list[tuple[str, str]] = []

    trial2 = next(item for item in val["candidates"] if item["trial"] == 2)
    params = trial2["params"]
    macros.extend(
        [
            ("MetricCalibSearchScore", f"{trial2['value']:.4f}"),
            ("MetricCalibKappaRep", f"{params['repro_interval_scale']:.6f}"),
            ("MetricCalibKappaSeed", f"{params['seed_cost_scale']:.6f}"),
            ("MetricCalibKappaSalix", f"{params['p1_growth_scale']:.6f}"),
            ("MetricCalibNuZero", f"{params['h0_vigor']:.6f}"),
            ("MetricCalibNuOne", f"{params['h1_vigor']:.6f}"),
            ("MetricCalibNuTwo", f"{params['h2_vigor']:.6f}"),
            ("MetricCalibNuThree", f"{params['h3_vigor']:.6f}"),
            ("MetricCalibNuFour", f"{params['h4_vigor']:.6f}"),
            ("MetricCalibKappaWood", f"{params['woody_toxin_scale']:.6f}"),
            ("MetricCalibKappaMead", f"{params['meadow_toxin_scale']:.6f}"),
        ]
    )

    t2_runs = [run for run in val["runs"] if run["trial"] == 2]
    for idx, run in enumerate(t2_runs):
        tag = ("One", "Two", "Three")[idx]
        macros.append((f"MetricCalibValScore{tag}", f"{run['summary']['score']:.4f}"))
        macros.append((f"MetricCalibValOcc{tag}", f"{run['summary']['final_occupancy_pct']:.2f}"))

    csum = confirm["summary"]
    mean_ms = float(confirm["elapsed_s"]) * 1000.0 / float(confirm["last_tick"])
    macros.extend(
        [
            ("MetricZeroShotScore", f"{csum['score']:.4f}"),
            ("MetricZeroShotOccPct", f"{csum['final_occupancy_pct']:.2f}"),
            ("MetricZeroShotElapsedSec", f"{confirm['elapsed_s']:.1f}"),
            ("MetricZeroShotMeanMs", f"{mean_ms:.1f}"),
            ("MetricZeroShotTicks", _fmt_comma_int(confirm["last_tick"])),
        ]
    )
    return macros


def _collect_ensemble_macros(hashes: dict[str, str]) -> list[tuple[str, str]]:
    """Extract 10-seed 256x256 ensemble persistence, medians, and IQRs."""
    ens = _load_json("ecotone_256x256/optuna_runs/ensemble_10seed_256x256.json", hashes)
    runs: list[dict[str, Any]] = ens["runs"]
    macros: list[tuple[str, str]] = [
        ("MetricEnsSeedCount", str(len(runs))),
        ("MetricEnsWallSec", _fmt_comma_float(float(ens["total_wall_s"]), 1)),
    ]

    persisted = sum(
        1
        for run in runs
        if all(v is None for v in run["flora_zero_tick"].values())
        and all(v is None for v in run["herb_zero_tick"].values())
    )
    macros.append(("MetricEnsPersistedCount", str(persisted)))
    macros.append(("MetricEnsPersistencePct", f"{100.0 * persisted / len(runs):.0f}"))

    occ_med, occ_q25, occ_q75 = _iqr_stats([float(r["final_occ_pct"]) for r in runs])
    jf_med, jf_q25, jf_q75 = _iqr_stats([float(r["j_flora_final"]) for r in runs])
    jh_med, jh_q25, jh_q75 = _iqr_stats([float(r["j_herb_final"]) for r in runs])
    tot_h_med, tot_h_q25, tot_h_q75 = _iqr_stats([float(sum(r["final_heads"])) for r in runs])

    macros.extend(
        [
            ("MetricEnsOccMed", f"{occ_med:.2f}"),
            ("MetricEnsOccQlow", f"{occ_q25:.2f}"),
            ("MetricEnsOccQhigh", f"{occ_q75:.2f}"),
            ("MetricEnsJFloraMed", f"{jf_med:.4f}"),
            ("MetricEnsJFloraQlow", f"{jf_q25:.4f}"),
            ("MetricEnsJFloraQhigh", f"{jf_q75:.4f}"),
            ("MetricEnsJHerbMed", f"{jh_med:.4f}"),
            ("MetricEnsJHerbQlow", f"{jh_q25:.4f}"),
            ("MetricEnsJHerbQhigh", f"{jh_q75:.4f}"),
            ("MetricEnsHerbTotalMed", _fmt_comma_float(tot_h_med, 1)),
            ("MetricEnsHerbTotalQlow", _fmt_comma_float(tot_h_q25, 1)),
            ("MetricEnsHerbTotalQhigh", _fmt_comma_float(tot_h_q75, 1)),
        ]
    )

    species_names = ("Pzero", "Pone", "Ptwo", "Pthree", "Pfour", "Pfive")
    for idx, label in enumerate(species_names):
        med, q25, q75 = _iqr_stats([float(r["final_plants"][idx]) for r in runs])
        macros.append((f"MetricEnsFlora{label}Med", _fmt_comma_float(med, 1)))
        macros.append((f"MetricEnsFlora{label}Qlow", _fmt_comma_float(q25, 1)))
        macros.append((f"MetricEnsFlora{label}Qhigh", _fmt_comma_float(q75, 1)))

    guild_names = ("Hzero", "Hone", "Htwo", "Hthree", "Hfour")
    for idx, label in enumerate(guild_names):
        med, q25, q75 = _iqr_stats([float(r["final_heads"][idx]) for r in runs])
        cv_med = float(np.median([float(r["cvs"][idx]) for r in runs]))
        macros.append((f"MetricEnsHerb{label}Med", _fmt_comma_float(med, 1)))
        macros.append((f"MetricEnsHerb{label}Qlow", _fmt_comma_float(q25, 1)))
        macros.append((f"MetricEnsHerb{label}Qhigh", _fmt_comma_float(q75, 1)))
        macros.append((f"MetricEnsHerb{label}CvMed", f"{cv_med:.3f}"))

    for idx in range(9):
        med, q25, q75 = _iqr_stats([float(r["delta_subs_3k_4k"][idx]) for r in runs])
        key = ("Szero", "Sone", "Stwo", "Sthree", "Sfour", "Sfive", "Ssix", "Sseven", "Seight")[idx]
        macros.append((f"MetricEnsSub{key}Med", _fmt_comma_float(med, 1)))
        macros.append((f"MetricEnsSub{key}Qlow", _fmt_comma_float(q25, 1)))
        macros.append((f"MetricEnsSub{key}Qhigh", _fmt_comma_float(q75, 1)))

    for idx, key in enumerate(("Pzero", "Pone", "Ptwo")):
        med, q25, q75 = _iqr_stats([float(r["delta_wd_3k_4k"][idx]) for r in runs])
        macros.append((f"MetricEnsPhloem{key}Med", _fmt_comma_float(med, 1)))
        macros.append((f"MetricEnsPhloem{key}Qlow", _fmt_comma_float(q25, 1)))
        macros.append((f"MetricEnsPhloem{key}Qhigh", _fmt_comma_float(q75, 1)))

    return macros


def _collect_theorem_and_priming_macros(hashes: dict[str, str]) -> list[tuple[str, str]]:
    """Extract Proposition 2 and Proposition 3 verification macros."""
    priming = _load_json("priming.json", hashes)
    parity = _load_json("ecotone_256x256/results/theorem_parity.json", hashes)

    t1_rows: list[dict[str, Any]] = parity["theorem1_trial2_matrix"]
    t2_rows: list[dict[str, Any]] = parity["theorem2_trial2_matrix"]
    thetas = [float(r["theta_crit_hr_N16"]) for r in t1_rows]
    e_stars = [float(r["E_star"]) for r in t2_rows]

    cor1 = parity["harness_cor1_reference"]
    p3h3 = parity["harness_trial2_p3_h3_N5"]
    p0h0 = parity["harness_trial2_p0_h0_N4"]
    return [
        ("MetricPrimingThetaExactH", f"{priming['theta_exact_h']:.4f}"),
        ("MetricPrimingThetaLinearH", f"{priming['theta_linear_h']:.4f}"),
        ("MetricPrimingSwarmN", str(priming["theorem2_params"]["N"])),
        ("MetricHarnessCorThetaCrit", f"{cor1['theta_crit_h']:.4f}"),
        ("MetricHarnessCorSurvEnergy", f"{cor1['sweep'][0]['final_plant_energy']:.2f}"),
        ("MetricHarnessPthreeThetaCrit", f"{p3h3['theta_crit_h']:.4f}"),
        ("MetricHarnessPthreeSurvTwo", f"{p3h3['sweep'][0]['final_plant_energy']:.2f}"),
        ("MetricHarnessPthreeSurvThree", f"{p3h3['sweep'][1]['final_plant_energy']:.2f}"),
        ("MetricHarnessPzeroThetaCrit", f"{p0h0['theta_crit_h']:.4f}"),
        ("MetricHarnessPzeroSurvOne", f"{p0h0['sweep'][0]['final_plant_energy']:.2f}"),
        ("MetricOutbreakThetaCritMin", f"{min(thetas):.4f}"),
        ("MetricOutbreakThetaCritMax", f"{max(thetas):.4f}"),
        ("MetricDdeEstarMin", f"{min(e_stars):.4f}"),
        ("MetricDdeEstarMax", f"{max(e_stars):.4f}"),
    ]


def _collect_ablation_and_crossover_macros(hashes: dict[str, str]) -> list[tuple[str, str]]:
    """Extract 90-run wind ablation, paired Wilcoxon p-values, and 21-run crossover macros."""
    ablation_data = _load_json("ecotone_256x256/results/ablation_256x256_summary.json", hashes)
    cross = _load_json("ecotone_256x256/results/crossover_relay.json", hashes)
    runs: list[dict[str, Any]] = ablation_data["runs"]
    summary_rows: list[dict[str, Any]] = ablation_data["summary"]

    by_key = {(float(r["wind_speed"]), str(r["treatment"])): r for r in summary_rows}
    ratios: list[float] = []
    penalties_total: list[tuple[float, float]] = []
    p0_deltas: list[float] = []
    p0_pvals: list[float] = []
    p5_pvals: list[float] = []

    wind_tags = ((0.0, "Zero"), (0.5, "Half"), (0.95, "Nom"), (1.25, "High"), (2.0, "Max"))
    macros: list[tuple[str, str]] = [
        ("MetricAblationRunCount", str(len(runs))),
        ("MetricCrossoverRunCount", str(len(cross["rows"]))),
    ]

    for wind, wtag in wind_tags:
        intact = by_key[(wind, "intact")]
        cmn = by_key[(wind, "cmn_severed")]
        ablated = by_key[(wind, "fully_ablated")]
        ratios.append(float(ablated["herb_deaths_mean"]) / float(intact["herb_deaths_mean"]))
        penalties_total.append(
            (
                wind,
                100.0
                * (float(cmn["herb_deaths_mean"]) - float(intact["herb_deaths_mean"]))
                / float(intact["herb_deaths_mean"]),
            )
        )
        if wind > 0.0:
            p0_deltas.append(
                100.0
                * (float(cmn["killed_p0_mean"]) - float(intact["killed_p0_mean"]))
                / float(intact["killed_p0_mean"])
            )

        intact_runs = sorted(
            [r for r in runs if float(r["wind_speed"]) == wind and r["treatment"] == "intact"],
            key=lambda r: int(r["seed"]),
        )
        cmn_runs = sorted(
            [r for r in runs if float(r["wind_speed"]) == wind and r["treatment"] == "cmn_severed"],
            key=lambda r: int(r["seed"]),
        )
        tot_p = float(
            wilcoxon(
                [r["death_herbivory_total"] for r in cmn_runs], [r["death_herbivory_total"] for r in intact_runs]
            ).pvalue
        )
        p0_p = float(
            wilcoxon([r["killed_by_flora"][0] for r in cmn_runs], [r["killed_by_flora"][0] for r in intact_runs]).pvalue
        )
        p5_p = float(
            wilcoxon([r["killed_by_flora"][5] for r in cmn_runs], [r["killed_by_flora"][5] for r in intact_runs]).pvalue
        )
        if wind > 0.0:
            p0_pvals.append(p0_p)
            p5_pvals.append(p5_p)

        macros.extend(
            [
                (f"MetricAblIntactDeaths{wtag}", _fmt_comma_int(intact["herb_deaths_mean"])),
                (f"MetricAblIntactSe{wtag}", _fmt_comma_int(intact["herb_deaths_se"])),
                (f"MetricAblIntactPzero{wtag}", _fmt_comma_int(intact["killed_p0_mean"])),
                (f"MetricAblCmnDeaths{wtag}", _fmt_comma_int(cmn["herb_deaths_mean"])),
                (f"MetricAblCmnSe{wtag}", _fmt_comma_int(cmn["herb_deaths_se"])),
                (f"MetricAblCmnPzero{wtag}", _fmt_comma_int(cmn["killed_p0_mean"])),
                (f"MetricAblCmnWilcoxon{wtag}", f"{tot_p:.4f}"),
                (f"MetricAblCmnPzeroWilcoxon{wtag}", f"{p0_p:.4f}"),
                (f"MetricAblCmnPfiveWilcoxon{wtag}", f"{p5_p:.4f}"),
                (f"MetricAblFullDeaths{wtag}", _fmt_comma_int(ablated["herb_deaths_mean"])),
                (f"MetricAblFullSe{wtag}", _fmt_comma_int(ablated["herb_deaths_se"])),
            ]
        )

    peak_penalty = max(penalties_total, key=lambda pair: pair[1])
    macros.extend(
        [
            ("MetricAblSuppressionRatioMin", f"{min(ratios):.1f}"),
            ("MetricAblSuppressionRatioMax", f"{max(ratios):.1f}"),
            ("MetricAblPeakCmnPenaltyPct", f"{peak_penalty[1]:.1f}"),
            ("MetricAblPzeroPenaltyMinPct", f"{min(p0_deltas):.1f}"),
            ("MetricAblPzeroPenaltyMaxPct", f"{max(p0_deltas):.1f}"),
            ("MetricAblPzeroMaxPvalPosWind", f"{max(p0_pvals):.4f}"),
            ("MetricAblPfiveMinPvalPosWind", f"{min(p5_pvals):.4f}"),
        ]
    )
    return macros


def _collect_sobol_macros(hashes: dict[str, str]) -> list[tuple[str, str]]:
    """Extract CRN Sobol 128x64 and 256x256 sensitivity index macros."""
    twin = _load_json("ecotone_256x256/results/sobol_128x64_n256_t1500.json", hashes)
    flag = _load_json("ecotone_256x256/results/sobol_256x256_n32_t1000.json", hashes)
    macros: list[tuple[str, str]] = [
        ("MetricSobolTwinNbase", str(twin["n_base"])),
        ("MetricSobolTwinRuns", _fmt_comma_int(twin["total_runs"])),
        ("MetricSobolFlagNbase", str(flag["n_base"])),
        ("MetricSobolFlagRuns", str(flag["total_runs"])),
    ]
    out_map = (
        ("mean_flora_reserve", "Reserve"),
        ("terminal_j_flora", "JFlora"),
        ("terminal_herb_heads", "Herb"),
    )
    factor_map = ("Intake", "Starv", "Cost", "Drift", "Camo")

    for raw_key, out_tag in out_map:
        twin_out = twin["outputs"][raw_key]
        flag_out = flag["outputs"][raw_key]
        macros.append((f"MetricSobolTwinSumSone{out_tag}", f"{sum(twin_out['S1']):.3f}"))
        macros.append((f"MetricSobolTwinSumST{out_tag}", f"{sum(twin_out['ST']):.3f}"))
        macros.append((f"MetricSobolFlagSumST{out_tag}", f"{sum(flag_out['ST']):.3f}"))
        for idx, ftag in enumerate(factor_map):
            macros.append((f"MetricSobolTwin{ftag}{out_tag}Sone", f"{twin_out['S1'][idx]:.3f}"))
            macros.append((f"MetricSobolTwin{ftag}{out_tag}ST", f"{twin_out['ST'][idx]:.3f}"))
            macros.append((f"MetricSobolTwin{ftag}{out_tag}STlow", f"{twin_out['ST_ci_low'][idx]:.3f}"))
            macros.append((f"MetricSobolTwin{ftag}{out_tag}SThigh", f"{twin_out['ST_ci_high'][idx]:.3f}"))
            macros.append((f"MetricSobolFlag{ftag}{out_tag}ST", f"{flag_out['ST'][idx]:.3f}"))

    return macros


def build_metrics_tex() -> str:
    """Render deterministic `generated/metrics.tex` content from `data/**`."""
    hashes: dict[str, str] = {}
    macros: list[tuple[str, str]] = []
    macros.extend(_collect_performance_macros(hashes))
    macros.extend(_collect_calibration_macros(hashes))
    macros.extend(_collect_ensemble_macros(hashes))
    macros.extend(_collect_theorem_and_priming_macros(hashes))
    macros.extend(_collect_ablation_and_crossover_macros(hashes))
    macros.extend(_collect_sobol_macros(hashes))

    lines = [
        "% DO NOT EDIT MANUALLY - generated by sync_metrics_from_data.py",
        "% Source root: docs/latex/scientific_report/data/",
    ]
    for rel_path in sorted(hashes):
        lines.append(f"% SHA-256 {rel_path}: {hashes[rel_path]}")
    lines.append("")
    for name, value in macros:
        if not name.isalpha():
            raise ValueError(f"LaTeX macro name must contain ASCII letters only: {name}")
        lines.append(f"\\newcommand{{\\{name}}}{{{value}}}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    """CLI entrypoint for generating or checking `generated/metrics.tex`."""
    parser = argparse.ArgumentParser(description="Synchronise LaTeX metric macros from data/**.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify generated/metrics.tex matches deterministic data extraction without writing.",
    )
    args = parser.parse_args()

    rendered = build_metrics_tex()
    if args.check:
        if not OUTPUT_PATH.exists():
            print(f"BLOCK [METRICS_MISSING] {rel_report_path(OUTPUT_PATH)} does not exist; run just paper-sync.")
            return 1
        current = OUTPUT_PATH.read_text(encoding="utf-8")
        if current != rendered:
            print(f"BLOCK [METRICS_STALE] {rel_report_path(OUTPUT_PATH)} differs from data/**; run just paper-sync.")
            return 1
        print(f"[sync_metrics_from_data] PASS - {rel_report_path(OUTPUT_PATH)} is byte-identical to data/**.")
        return 0

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(rendered, encoding="utf-8")
    macro_count = sum(1 for line in rendered.splitlines() if line.startswith("\\newcommand{"))
    print(f"[sync_metrics_from_data] Wrote {macro_count} macros to {rel_report_path(OUTPUT_PATH)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
