# SPDX-FileCopyrightText: 2026 Benjamin Förster
# SPDX-License-Identifier: EUPL-1.2 OR LicenseRef-PHIDS-Commercial

r"""Run or inspect `latexmk` compilation of `docs/latex/scientific_report/main.tex`.

Executes `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex` (unless
`--parse-only` is specified) and classifies `main.log` diagnostics according to
`REF-007` severity thresholds (`BLOCK` on errors, undefined refs/cites, multiply
defined labels, or overfull `\\hbox > 10 pt`).
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _tex_common import REPORT_DIR, Finding, emit_findings_report  # noqa: E402

_OVERFULL_HBOX_RE = re.compile(r"Overfull \\hbox \(([0-9.]+)pt too wide\)")
_OVERFULL_VBOX_RE = re.compile(r"Overfull \\vbox \(([0-9.]+)pt too high\)")


def _classify_log_line(line: str, lineno: int) -> Finding | None:
    """Classify a single line from `main.log` into a structured Finding if relevant."""
    if line.startswith("! ") or "Undefined control sequence" in line:
        return Finding("BLOCK", "LATEX_ERROR", "main.log", lineno, line.strip())
    if "LaTeX Warning:" in line and ("undefined" in line or "multiply-defined" in line):
        return Finding("BLOCK", "LATEX_REF_WARNING", "main.log", lineno, line.strip())
    hbox_match = _OVERFULL_HBOX_RE.search(line)
    if hbox_match:
        pts = float(hbox_match.group(1))
        if pts > 10.0:
            return Finding("BLOCK", "OVERFULL_HBOX_SEVERE", "main.log", lineno, line.strip())
        if pts >= 4.0:
            return Finding("WARN", "OVERFULL_HBOX", "main.log", lineno, line.strip())
        return Finding("INFO", "OVERFULL_HBOX_MINOR", "main.log", lineno, line.strip())
    vbox_match = _OVERFULL_VBOX_RE.search(line)
    if vbox_match and float(vbox_match.group(1)) > 10.0:
        return Finding("WARN", "OVERFULL_VBOX", "main.log", lineno, line.strip())
    if "Package hyperref Warning: Token not allowed in a PDF string" in line:
        return Finding("WARN", "HYPERREF_PDF_STRING", "main.log", lineno, line.strip())
    if "Package fixltx2e Warning:" in line or "Package balance Warning:" in line:
        return Finding("WARN", "PACKAGE_WARNING", "main.log", lineno, line.strip())
    return None


def _parse_log(log_path: Path) -> list[Finding]:
    """Parse `main.log` and return classified LaTeX findings."""
    if not log_path.exists():
        return [Finding("BLOCK", "MISSING_LOG", "main.log", 1, "main.log not found; build did not run.")]
    findings: list[Finding] = []
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    for lineno, line in enumerate(lines, 1):
        finding = _classify_log_line(line, lineno)
        if finding is not None:
            findings.append(finding)
    return findings


def run_check(*, parse_only: bool = False) -> list[Finding]:
    """Compile `main.tex` (unless `parse_only`) and audit `main.log`."""
    findings: list[Finding] = []
    if not parse_only:
        proc = subprocess.run(
            ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
            cwd=REPORT_DIR,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout).strip().splitlines()[-5:]
            findings.append(
                Finding(
                    severity="BLOCK",
                    code="LATEXMK_FAILED",
                    file="main.tex",
                    line=1,
                    message=f"latexmk exited with code {proc.returncode}: {' | '.join(tail)}",
                )
            )
    findings.extend(_parse_log(REPORT_DIR / "main.log"))
    return findings


def main() -> int:
    """CLI entrypoint for LaTeX build and log verification."""
    parser = argparse.ArgumentParser(description="Compile and audit LaTeX build log.")
    parser.add_argument("--parse-only", action="store_true", help="Inspect existing main.log without invoking latexmk.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    parser.add_argument("--verbose", action="store_true", help="Print all findings without truncation.")
    parser.add_argument("--report", type=Path, default=None, help="Optional path to save JSON report.")
    args = parser.parse_args()

    findings = run_check(parse_only=args.parse_only)
    return emit_findings_report(
        "verify_latex_build",
        findings,
        json_mode=args.json,
        report_path=args.report,
        verbose=args.verbose,
    )


if __name__ == "__main__":
    sys.exit(main())
