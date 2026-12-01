# SPDX-FileCopyrightText: 2026 Benjamin Förster
# SPDX-License-Identifier: EUPL-1.2 OR LicenseRef-PHIDS-Commercial

"""Verify technical claims in the manuscript and claim ledger against `src/phids/`.

Inspects PHIDS Python source files via the `ast` module to verify constants, buffer
dtypes, solver thresholds, and `meta/claim_ledger.yaml` symbol/line anchors. Also
checks key data-to-manuscript parity invariants such as `priming.json` and
`theorem_parity.json`.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _tex_common import (  # noqa: E402
    DATA_DIR,
    META_DIR,
    REPO_ROOT,
    REPORT_DIR,
    Finding,
    collect_manuscript_tex_files,
    emit_findings_report,
    rel_report_path,
)

_LINE_RANGE_RE = re.compile(r"L(\d+)(?:-(\d+))?")
_SYM_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_.]*)")


def _eval_binop_ast(node: ast.BinOp) -> float | int | None:
    """Evaluate simple multiplicative/divisive binary expressions in constant ASTs."""
    left = _eval_numeric_ast(node.left)
    right = _eval_numeric_ast(node.right)
    if left is None or right is None:
        return None
    if isinstance(node.op, ast.Mult):
        return left * right
    if isinstance(node.op, ast.Div) and right != 0:
        return left / right
    return None


def _eval_numeric_ast(node: ast.AST) -> float | int | None:
    """Safely evaluate simple numeric constant/arithmetic AST nodes."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        operand = _eval_numeric_ast(node.operand)
        return -operand if operand is not None else None
    if isinstance(node, ast.BinOp):
        return _eval_binop_ast(node)
    return None


def _record_assign_targets(
    targets: list[ast.expr],
    value: ast.expr | None,
    constants: dict[str, float | int],
    symbols: set[str],
) -> None:
    """Record target variable names and optional scalar values."""
    val = _eval_numeric_ast(value) if value is not None else None
    for target in targets:
        if isinstance(target, ast.Name):
            symbols.add(target.id)
            if val is not None:
                constants[target.id] = val


def _record_assign_node(node: ast.AST, constants: dict[str, float | int], symbols: set[str]) -> None:
    """Record symbol names and scalar constant values from Assign/AnnAssign nodes."""
    if isinstance(node, ast.Assign):
        _record_assign_targets(node.targets, node.value, constants, symbols)
    elif isinstance(node, ast.AnnAssign):
        _record_assign_targets([node.target], node.value, constants, symbols)


def _extract_module_constants(py_path: Path) -> tuple[dict[str, float | int], set[str], int]:
    """Parse a Python module via AST and return (numeric_constants, symbols, line_count)."""
    source = py_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(py_path))
    constants: dict[str, float | int] = {}
    symbols: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            symbols.add(node.name)
        else:
            _record_assign_node(node, constants, symbols)

    return constants, symbols, len(source.splitlines())


def _extract_flow_defaults(solvers_path: Path) -> dict[str, float | int]:
    """Extract `compute_flow_field` default threshold from solvers.py AST."""
    tree = ast.parse(solvers_path.read_text(encoding="utf-8"))
    found: dict[str, float | int] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "compute_flow_field":
            args = node.args.args
            defaults = node.args.defaults
            offset = len(args) - len(defaults)
            for idx, default_node in enumerate(defaults):
                val = _eval_numeric_ast(default_node)
                if val is not None:
                    found[f"compute_flow_field.{args[offset + idx].arg}"] = val
    return found


def _extract_schema_defaults(sim_schema_path: Path) -> dict[str, float | int]:
    """Extract `Field(default=...)` values from `SimulationConfig`."""
    tree = ast.parse(sim_schema_path.read_text(encoding="utf-8"))
    defaults: dict[str, float | int] = {}
    for node in ast.walk(tree):
        if not (
            isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and isinstance(node.value, ast.Call)
        ):
            continue
        for kw in node.value.keywords:
            if kw.arg == "default":
                val = _eval_numeric_ast(kw.value)
                if val is not None:
                    defaults[node.target.id] = val
    return defaults


def _collect_ast_truth() -> tuple[dict[str, dict[str, float | int]], dict[str, set[str]], dict[str, int]]:
    """Collect AST-extracted constants, symbols, and line counts across target modules."""
    rel_paths = (
        "src/phids/shared/constants.py",
        "src/phids/engine/core/flow/solvers.py",
        "src/phids/engine/core/diffusion.py",
        "src/phids/engine/core/biotope.py",
        "src/phids/api/schemas/simulation.py",
        "src/phids/engine/systems/interaction/movement/choices.py",
        "src/phids/engine/systems/interaction/movement/anchoring.py",
    )
    consts: dict[str, dict[str, float | int]] = {}
    symbols: dict[str, set[str]] = {}
    line_counts: dict[str, int] = {}
    for rel in rel_paths:
        path = REPO_ROOT / rel
        if path.exists():
            c, s, n = _extract_module_constants(path)
            consts[rel] = c
            symbols[rel] = s
            line_counts[rel] = n
    solvers_rel = "src/phids/engine/core/flow/solvers.py"
    if (REPO_ROOT / solvers_rel).exists():
        consts[solvers_rel].update(_extract_flow_defaults(REPO_ROOT / solvers_rel))
    schema_rel = "src/phids/api/schemas/simulation.py"
    if (REPO_ROOT / schema_rel).exists():
        consts[schema_rel].update(_extract_schema_defaults(REPO_ROOT / schema_rel))
    return consts, symbols, line_counts


def _verify_single_evidence(
    claim_id: str,
    idx: int,
    ev: dict[str, Any],
    symbols: dict[str, set[str]],
    line_counts: dict[str, int],
) -> list[Finding]:
    """Verify one evidence entry from `meta/claim_ledger.yaml`."""
    ev_path = str(ev.get("path", ""))
    full_ev = REPO_ROOT / ev_path
    if not full_ev.exists():
        return [
            Finding("BLOCK", "BROKEN_CODE_EVIDENCE", "meta/claim_ledger.yaml", idx, f"{claim_id}: '{ev_path}' missing.")
        ]

    findings: list[Finding] = []
    anchor = str(ev.get("symbol_or_lines", ""))
    sym_match = _SYM_RE.match(anchor)
    if sym_match and ev_path in symbols and not re.fullmatch(r"L\d+", sym_match.group(1)):
        base_sym = sym_match.group(1).split(".")[0]
        if base_sym not in symbols[ev_path]:
            findings.append(
                Finding(
                    "BLOCK",
                    "BROKEN_SYMBOL_ANCHOR",
                    "meta/claim_ledger.yaml",
                    idx,
                    f"{claim_id}: symbol '{base_sym}' not found in '{ev_path}'.",
                )
            )
    lr_match = _LINE_RANGE_RE.search(anchor)
    if lr_match:
        end_line = int(lr_match.group(2) or lr_match.group(1))
        total_lines = line_counts.get(ev_path) or len(full_ev.read_text(encoding="utf-8").splitlines())
        if end_line > total_lines:
            findings.append(
                Finding(
                    "BLOCK",
                    "LINE_RANGE_OUT_OF_BOUNDS",
                    "meta/claim_ledger.yaml",
                    idx,
                    f"{claim_id}: line {end_line} exceeds '{ev_path}' length ({total_lines}).",
                )
            )
    return findings


def _verify_entry_constant(
    entry: dict[str, Any],
    ev_paths: list[str],
    consts: dict[str, dict[str, float | int]],
) -> list[Finding]:
    """Verify `expected_constant` against at least one evidence file of the entry."""
    spec = entry.get("expected_constant")
    if not isinstance(spec, dict):
        return []
    sym = str(spec.get("symbol", ""))
    expected = spec.get("value")
    if not isinstance(expected, (int, float)) or isinstance(expected, bool):
        return []
    for ev_path in ev_paths:
        actual = consts.get(ev_path, {}).get(sym)
        if actual is not None:
            if abs(float(actual) - float(expected)) > 1e-12:
                return [
                    Finding(
                        "BLOCK",
                        "CODE_CONSTANT_DRIFT",
                        "meta/claim_ledger.yaml",
                        1,
                        f"{entry.get('claim_id')}: '{ev_path}:{sym}' is {actual}, ledger expects {expected}.",
                    )
                ]
            return []
    return [
        Finding(
            "BLOCK",
            "MISSING_AST_CONSTANT",
            "meta/claim_ledger.yaml",
            1,
            f"{entry.get('claim_id')}: constant '{sym}' not found via AST in {ev_paths}.",
        )
    ]


def _verify_ledger_entry(
    idx: int,
    entry: dict[str, Any],
    consts: dict[str, dict[str, float | int]],
    symbols: dict[str, set[str]],
    line_counts: dict[str, int],
) -> list[Finding]:
    """Verify one entry from `meta/claim_ledger.yaml`."""
    findings: list[Finding] = []
    claim_id = str(entry.get("claim_id", f"idx-{idx}"))
    target_tex = str(entry.get("file", ""))
    if target_tex and not (REPORT_DIR / target_tex).exists():
        findings.append(
            Finding(
                "WARN",
                "LEDGER_TARGET_MISSING",
                "meta/claim_ledger.yaml",
                idx,
                f"{claim_id}: '{target_tex}' missing.",
            )
        )
    ev_paths: list[str] = []
    for ev in entry.get("evidence", []):
        if not isinstance(ev, dict):
            continue
        ev_paths.append(str(ev.get("path", "")))
        findings.extend(_verify_single_evidence(claim_id, idx, ev, symbols, line_counts))
    findings.extend(_verify_entry_constant(entry, ev_paths, consts))
    return findings


def _verify_claim_ledger(
    consts: dict[str, dict[str, float | int]],
    symbols: dict[str, set[str]],
    line_counts: dict[str, int],
) -> list[Finding]:
    """Validate every evidence anchor and constant assertion in `meta/claim_ledger.yaml`."""
    ledger_path = META_DIR / "claim_ledger.yaml"
    if not ledger_path.exists():
        return [
            Finding(
                "WARN", "MISSING_CLAIM_LEDGER", "meta/claim_ledger.yaml", 1, "meta/claim_ledger.yaml does not exist."
            )
        ]
    entries: Any = yaml.safe_load(ledger_path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        return [
            Finding(
                "BLOCK", "INVALID_CLAIM_LEDGER", "meta/claim_ledger.yaml", 1, "meta/claim_ledger.yaml must be a list."
            )
        ]

    findings: list[Finding] = []
    for idx, entry in enumerate(entries, 1):
        if isinstance(entry, dict):
            findings.extend(_verify_ledger_entry(idx, entry, consts, symbols, line_counts))
    return findings


def _check_biotope_dtypes() -> list[Finding]:
    """Verify biotope float32 structural mass and float64 kinetic layer invariants."""
    biotope = REPO_ROOT / "src/phids/engine/core/biotope.py"
    if not biotope.exists():
        return []
    text = biotope.read_text(encoding="utf-8")
    findings: list[Finding] = []
    if "structural_mass_by_species" not in text or "np.float32" not in text:
        findings.append(
            Finding("BLOCK", "BIOTOPE_DTYPE_DRIFT", "src/phids/engine/core/biotope.py", 1, "Missing float32 M_struct.")
        )
    if "signal_layers" not in text or "np.float64" not in text:
        findings.append(
            Finding("BLOCK", "BIOTOPE_DTYPE_DRIFT", "src/phids/engine/core/biotope.py", 1, "Missing float64 signals.")
        )
    return findings


def _check_manuscript_data_parity() -> list[Finding]:
    """Detect concrete code/data vs manuscript discrepancies in current TeX files."""
    findings: list[Finding] = []
    priming_path = DATA_DIR / "priming.json"
    parity_path = DATA_DIR / "ecotone_256x256/results/theorem_parity.json"
    priming_n = (
        int(json.loads(priming_path.read_text(encoding="utf-8"))["theorem2_params"]["N"])
        if priming_path.exists()
        else None
    )
    parity_tau = (
        float(json.loads(parity_path.read_text(encoding="utf-8"))["theorem2_analytical_reference_dde"]["tau_star"])
        if parity_path.exists()
        else None
    )

    for tex_path in collect_manuscript_tex_files(include_figures=False):
        rel = rel_report_path(tex_path)
        for lineno, line in enumerate(tex_path.read_text(encoding="utf-8").splitlines(), 1):
            if priming_n is not None and "Reference Baseline ($N_0 = 2$)" in line and "1.5530" in line:
                findings.append(
                    Finding(
                        "BLOCK",
                        "DATA_PARITY_MISMATCH",
                        rel,
                        lineno,
                        f"Table reports Reference Baseline (N_0 = 2) for theta_crit = 1.5530 h, but priming.json has N = {priming_n}.",
                    )
                )
            if parity_tau is not None and "2.38" in line and "\\tau^*" in line and parity_tau < 0.2:
                findings.append(
                    Finding(
                        "WARN",
                        "DATA_PROVENANCE_SCALING_GAP",
                        rel,
                        lineno,
                        f"Prose cites rescaled tau* = 2.38 h, whereas theorem_parity.json stores unrescaled tau_star = {parity_tau:.6f}.",
                    )
                )
    return findings


def run_check() -> list[Finding]:
    """Run AST code parity checks, claim ledger verification, and manuscript parity checks."""
    consts, symbols, line_counts = _collect_ast_truth()
    findings: list[Finding] = []
    findings.extend(_verify_claim_ledger(consts, symbols, line_counts))
    findings.extend(_check_biotope_dtypes())
    findings.extend(_check_manuscript_data_parity())
    return findings


def main() -> int:
    """CLI entrypoint for AST code-parity verification."""
    parser = argparse.ArgumentParser(description="Verify manuscript and claim ledger parity against src/phids/.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    parser.add_argument("--verbose", action="store_true", help="Print all findings without truncation.")
    parser.add_argument("--report", type=Path, default=None, help="Optional path to save JSON report.")
    args = parser.parse_args()

    findings = run_check()
    return emit_findings_report(
        "verify_code_parity",
        findings,
        json_mode=args.json,
        report_path=args.report,
        verbose=args.verbose,
    )


if __name__ == "__main__":
    sys.exit(main())
