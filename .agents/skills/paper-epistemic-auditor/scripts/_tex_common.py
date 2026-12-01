# SPDX-FileCopyrightText: 2026 Benjamin Förster
# SPDX-License-Identifier: EUPL-1.2 OR LicenseRef-PHIDS-Commercial

"""Shared path discovery, TeX comment stripping, and audit reporting helpers."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

REPO_ROOT: Path = Path(__file__).resolve().parents[4]
REPORT_DIR: Path = REPO_ROOT / "docs" / "latex" / "scientific_report"
DATA_DIR: Path = REPORT_DIR / "data"
META_DIR: Path = REPORT_DIR / "meta"
GENERATED_DIR: Path = REPORT_DIR / "generated"

Severity = Literal["BLOCK", "WARN", "INFO"]

_UNESCAPED_COMMENT_RE = re.compile(r"(?<!\\)%.*$")


@dataclass(frozen=True, slots=True)
class Finding:
    """Represents a single deterministic audit finding.

    Args:
        severity: Issue severity (`BLOCK`, `WARN`, or `INFO`).
        code: Short uppercase diagnostic identifier.
        file: Repository-relative or report-relative source path.
        line: One-based line number associated with the finding.
        message: Concise, actionable description of the issue.
    """

    severity: Severity
    code: str
    file: str
    line: int
    message: str


def collect_manuscript_tex_files(include_figures: bool = False) -> list[Path]:
    """Return manuscript TeX files excluding generated macros and raw TikZ primitives.

    Args:
        include_figures: Include `figures/*.tex` wrapper files when True.

    Returns:
        Sorted list of manuscript `.tex` paths.
    """
    files: list[Path] = []
    main_tex = REPORT_DIR / "main.tex"
    if main_tex.exists():
        files.append(main_tex)
    supplementary_tex = REPORT_DIR / "supplementary.tex"
    if supplementary_tex.exists():
        files.append(supplementary_tex)
    for subdir in ("sections", "tables"):
        target = REPORT_DIR / subdir
        if target.exists():
            files.extend(sorted(target.glob("*.tex")))
    if include_figures:
        fig_dir = REPORT_DIR / "figures"
        if fig_dir.exists():
            files.extend(sorted(fig_dir.glob("*.tex")))
    return files


def strip_tex_comments(text: str) -> str:
    """Strip unescaped TeX comments whilst preserving line numbering.

    Args:
        text: Raw LaTeX source text.

    Returns:
        Comment-stripped text with identical line count.
    """
    return "\n".join(_UNESCAPED_COMMENT_RE.sub("", line) for line in text.splitlines())


def sha256_file(path: Path) -> str:
    """Compute lowercase hexadecimal SHA-256 digest of a file.

    Args:
        path: File path to hash.

    Returns:
        64-character lowercase hexadecimal SHA-256 digest.
    """
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rel_report_path(path: Path) -> str:
    """Format a path relative to the scientific report directory when possible.

    Args:
        path: Target path.

    Returns:
        POSIX relative path string.
    """
    try:
        return path.resolve().relative_to(REPORT_DIR.resolve()).as_posix()
    except ValueError:
        try:
            return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
        except ValueError:
            return path.as_posix()


def emit_findings_report(
    tool_name: str,
    findings: list[Finding],
    *,
    json_mode: bool = False,
    report_path: Path | None = None,
    verbose: bool = False,
) -> int:
    """Print summary/findings and return exit code 1 when BLOCK issues exist.

    Args:
        tool_name: Verifier identifier displayed in output headers.
        findings: Collected audit findings.
        json_mode: Emit machine-readable JSON to stdout when True.
        report_path: Optional file path to persist JSON report output.
        verbose: Print all findings instead of capped summary samples.

    Returns:
        Exit status code (`1` if any `BLOCK` finding exists, otherwise `0`).
    """
    blocks = [f for f in findings if f.severity == "BLOCK"]
    warns = [f for f in findings if f.severity == "WARN"]
    infos = [f for f in findings if f.severity == "INFO"]
    payload: dict[str, object] = {
        "tool": tool_name,
        "block_count": len(blocks),
        "warn_count": len(warns),
        "info_count": len(infos),
        "findings": [asdict(item) for item in findings],
    }
    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if json_mode:
        print(json.dumps(payload, indent=2))
        return 1 if blocks else 0

    print(f"[{tool_name}] BLOCK={len(blocks)} WARN={len(warns)} INFO={len(infos)}")
    display_items = findings if verbose else (blocks[:25] + warns[:15])
    for item in display_items:
        print(f"  {item.severity} [{item.code}] {item.file}:{item.line} - {item.message}")
    omitted = len(findings) - len(display_items)
    if omitted > 0 and not verbose:
        print(f"  ... ({omitted} additional findings omitted; pass --verbose or --json for full output)")
    return 1 if blocks else 0
