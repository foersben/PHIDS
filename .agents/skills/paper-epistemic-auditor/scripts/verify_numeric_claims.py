# SPDX-FileCopyrightText: 2026 Benjamin Förster
# SPDX-License-Identifier: EUPL-1.2 OR LicenseRef-PHIDS-Commercial

r"""Verify that empirical numbers in LaTeX prose/tables use generated macros.

Scans `main.tex`, `sections/*.tex`, and `tables/*.tex` (excluding `generated/` and
`macros.tex`) after stripping comments and LaTeX formatting arguments, flagging raw
empirical numbers and SHA-256 digests not emitted via `\Metric*` macros.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _tex_common import (  # noqa: E402
    META_DIR,
    Finding,
    collect_manuscript_tex_files,
    emit_findings_report,
    rel_report_path,
    strip_tex_comments,
)

_FORMATTING_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\\(?:label|ref|eqref|cref|Cref|pageref|input|include)\{[^}]*\}"),
    re.compile(r"\\cite[a-z]*(?:\[[^\]]*\])?\{[^}]*\}"),
    re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{[^}]*\}"),
    re.compile(r"\\(?:setlength|addtolength|renewcommand|providecommand|newcommand)\{[^}]*\}\{[^}]*\}"),
    re.compile(r"\\linespread\{[^}]*\}"),
    re.compile(r"\\(?:setcounter|addtocounter)\{[^}]*\}\{[^}]*\}"),
    re.compile(r"\\(?:vspace|hspace|addlinespace)\*?\{[^}]*\}"),
    re.compile(r"\\addlinespace\[[^\]]*\]"),
    re.compile(r"\\cmidrule(?:\([^)]*\))?\{[^}]*\}"),
    re.compile(r"\\(?:multicolumn|multirow)\{\d+\}"),
    re.compile(r"\\hsize\s*=\s*\d+(?:\.\d+)?\\hsize"),
    re.compile(r"@\{\\hspace\{[^}]*\}\}"),
    re.compile(r"\\Metric[A-Za-z]+\b(?:\{\})?"),
    re.compile(
        r"\b(?:i7-10750H|Linux~?6\.18\.64|Python~?3\.13\.12|NumPy~?2\.5\.3|"
        r"Numba~?0\.67\.0|LLVM~?22\.1\.0|EUPL-1\.2|AVX2|IEEE-754|10\.5281/zenodo\.[A-Za-z0-9]+)\b"
    ),
    re.compile(r"\b\d+(?:\.\d+)?(?:pt|em|ex|mm|cm|in|bp|sp|dd|pc)\b"),
    re.compile(r"\b\d+(?:\.\d+)?\\(?:textwidth|linewidth|columnwidth|textheight)\b"),
    re.compile(r"\b[phs]_\{?\d+\}?"),
    re.compile(r"\b(?:10|2)\^\{?[-]?\d+\}?"),
    re.compile(r"\\mathbb\{[A-Z]+\}\^\d+"),
    re.compile(r"\\textsuperscript\{[^}]*\}"),
)

_SHA256_RE = re.compile(r"\b[0-9a-f]{64}\b")
_COMMA_INT_RE = re.compile(r"\b\d{1,3}(?:\{,\}\d{3})+\b")
_NUMBER_RE = re.compile(r"(?<![A-Za-z_\\])(?:\d+\.\d+|\.\d+|\d+)(?![A-Za-z0-9_])")

_STRUCTURAL_INTS: frozenset[str] = frozenset(
    {
        "0",
        "1",
        "2",
        "3",
        "4",
        "5",
        "6",
        "7",
        "8",
        "9",
        "10",
        "11",
        "12",
        "16",
        "24",
        "32",
        "64",
        "128",
        "168",
        "256",
        "512",
        "1024",
    }
)
_MATHEMATICAL_DECIMALS: frozenset[str] = frozenset({"0.0", "1.0", "0.5", "0.50", ".0", ".5"})


def _load_ledger_literals() -> set[str]:
    """Load anchored architectural/mathematical numeric literals from claim_ledger.yaml."""
    ledger_path = META_DIR / "claim_ledger.yaml"
    if not ledger_path.exists():
        return set()
    data: Any = yaml.safe_load(ledger_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        return set()
    allowed: set[str] = set()
    for entry in data:
        if isinstance(entry, dict) and entry.get("category") in {"architecture", "math"}:
            allowed.update(str(tok) for tok in entry.get("allowed_literals", []))
    return allowed


def _sanitize_line(line: str) -> str:
    """Strip non-empirical LaTeX formatting and macro invocations from one line."""
    cleaned = line
    for pattern in _FORMATTING_PATTERNS:
        cleaned = pattern.sub(" ", cleaned)
    return cleaned


def _is_allowlisted_number(token: str, ledger_literals: set[str]) -> bool:
    """Return True if a bare numeric token belongs to the structural/math allowlist."""
    if token in _STRUCTURAL_INTS or token in _MATHEMATICAL_DECIMALS or token in ledger_literals:
        return True
    return token.isdigit() and 1900 <= int(token) <= 2030


def _scan_line(rel: str, lineno: int, raw_line: str, ledger_literals: set[str]) -> list[Finding]:
    """Scan a single body line for unanchored hashes, grouped integers, and bare numbers."""
    findings: list[Finding] = []
    cleaned = _sanitize_line(raw_line)
    for match in _SHA256_RE.finditer(cleaned):
        findings.append(
            Finding(
                "BLOCK",
                "UNANCHORED_HASH",
                rel,
                lineno,
                f"Raw SHA-256 digest '{match.group(0)[:12]}...' must use generated/metrics.tex macro.",
            )
        )
    cleaned_no_hash = _SHA256_RE.sub(" ", cleaned)
    for match in _COMMA_INT_RE.finditer(cleaned_no_hash):
        tok = match.group(0)
        if tok not in ledger_literals:
            findings.append(
                Finding(
                    "BLOCK",
                    "UNANCHORED_NUMERIC",
                    rel,
                    lineno,
                    f"Bare grouped integer '{tok}' is not emitted via \\Metric* macro.",
                )
            )
    for match in _NUMBER_RE.finditer(_COMMA_INT_RE.sub(" ", cleaned_no_hash)):
        tok = match.group(0)
        if not _is_allowlisted_number(tok, ledger_literals):
            findings.append(
                Finding(
                    "BLOCK",
                    "UNANCHORED_NUMERIC",
                    rel,
                    lineno,
                    f"Bare numeric literal '{tok}' is not allowlisted or emitted via \\Metric* macro.",
                )
            )
    return findings


def _scan_file(path: Path, ledger_literals: set[str]) -> list[Finding]:
    """Scan a single TeX file for unanchored empirical numbers and hashes."""
    rel = rel_report_path(path)
    stripped = strip_tex_comments(path.read_text(encoding="utf-8"))
    findings: list[Finding] = []
    in_preamble = path.name == "main.tex"

    for lineno, raw_line in enumerate(stripped.splitlines(), 1):
        if in_preamble:
            if "\\begin{document}" in raw_line:
                in_preamble = False
            continue
        findings.extend(_scan_line(rel, lineno, raw_line, ledger_literals))
    return findings


def run_check() -> list[Finding]:
    """Execute numeric claim verification across all manuscript TeX files."""
    ledger_literals = _load_ledger_literals()
    findings: list[Finding] = []
    for tex_path in collect_manuscript_tex_files(include_figures=False):
        findings.extend(_scan_file(tex_path, ledger_literals))
    return findings


def main() -> int:
    """CLI entrypoint for numeric provenance verification."""
    parser = argparse.ArgumentParser(description="Verify empirical numbers in TeX files use generated macros.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    parser.add_argument("--verbose", action="store_true", help="Print all findings without truncation.")
    parser.add_argument("--report", type=Path, default=None, help="Optional path to save JSON report.")
    args = parser.parse_args()

    findings = run_check()
    return emit_findings_report(
        "verify_numeric_claims",
        findings,
        json_mode=args.json,
        report_path=args.report,
        verbose=args.verbose,
    )


if __name__ == "__main__":
    sys.exit(main())
