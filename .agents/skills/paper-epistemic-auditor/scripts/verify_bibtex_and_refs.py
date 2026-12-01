# SPDX-FileCopyrightText: 2026 Benjamin Förster
# SPDX-License-Identifier: EUPL-1.2 OR LicenseRef-PHIDS-Commercial

r"""Verify BibTeX entries, cross-reference labels, and semantic reference alignment.

Checks that every `\cite{...}` exists in `bibliography.bib` without `TODO_VERIFY_*`
placeholders, validates BibTeX metadata completeness, checks `\label`/`\ref`
uniqueness, and runs the Semantic Reference Guard (`REF-008`) to flag cross-domain
mismatches between citing prose and target captions.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _tex_common import (  # noqa: E402
    REPORT_DIR,
    Finding,
    collect_manuscript_tex_files,
    emit_findings_report,
    rel_report_path,
    strip_tex_comments,
)

_ENTRY_START_RE = re.compile(r"@([A-Za-z]+)\s*\{\s*([^,\s]+)\s*,")
_FIELD_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_-]*)\s*=\s*")
_CITE_RE = re.compile(r"\\cite[a-z]*(?:\[[^\]]*\])?\{([^}]+)\}")
_LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
_REF_RE = re.compile(r"\\(?:eq|c|C)?ref\{([^}]+)\}")
_HEADING_RE = re.compile(r"\\(?:section|subsection|subsubsection)\*?\{([^}]+)\}")
_CAPTION_START_RE = re.compile(r"\\caption(?:\[[^\]]*\])?\{")

_WSN_CITE_TERMS: frozenset[str] = frozenset(
    {"wsn", "wsns", "sensor", "sensors", "cryptographic", "battery", "cybersecurity", "homomorphism", "eedse"}
)
_WSN_TARGET_TERMS: frozenset[str] = frozenset(
    {"wsn", "wsns", "sensor", "homomorphism", "eedse", "protocol", "network", "networks", "cyber"}
)
_BOTANY_ONLY_TERMS: frozenset[str] = frozenset(
    {"autotrophic", "phenotypic", "biotopes", "botanical", "flora", "herbivore", "biochemical", "ecotone"}
)
_STOPWORDS: frozenset[str] = frozenset(
    {
        "that",
        "this",
        "with",
        "from",
        "into",
        "across",
        "under",
        "over",
        "above",
        "below",
        "table",
        "figure",
        "section",
        "shows",
        "summarises",
        "lists",
        "compares",
        "between",
        "their",
        "these",
        "those",
        "which",
        "where",
        "while",
    }
)


@dataclass(frozen=True, slots=True)
class BibEntry:
    """Parsed BibTeX entry metadata."""

    entry_type: str
    key: str
    line: int
    fields: dict[str, str]


@dataclass(frozen=True, slots=True)
class LabelInfo:
    r"""Metadata attached to a LaTeX `\label{...}`."""

    name: str
    file: str
    line: int
    context_text: str


def _extract_balanced(text: str, open_idx: int, open_ch: str = "{", close_ch: str = "}") -> tuple[str, int]:
    """Extract balanced delimited block starting at `open_idx`."""
    depth = 0
    idx = open_idx
    while idx < len(text):
        ch = text[idx]
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : idx], idx + 1
        idx += 1
    return text[open_idx + 1 :], len(text)


def _read_field_value(body: str, val_pos: int) -> tuple[str, int]:
    """Read a single braced, quoted, or bare BibTeX field value starting at `val_pos`."""
    while val_pos < len(body) and body[val_pos].isspace():
        val_pos += 1
    if val_pos >= len(body):
        return "", len(body)
    ch = body[val_pos]
    if ch == "{":
        return _extract_balanced(body, val_pos, "{", "}")
    if ch == '"':
        end_q = body.find('"', val_pos + 1)
        if end_q == -1:
            return body[val_pos + 1 :], len(body)
        return body[val_pos + 1 : end_q], end_q + 1
    comma = body.find(",", val_pos)
    if comma == -1:
        return body[val_pos:], len(body)
    return body[val_pos:comma], comma + 1


def _parse_bib_fields(body: str) -> dict[str, str]:
    """Parse `field = {value}` or `field = "value"` pairs from one BibTeX entry body."""
    fields: dict[str, str] = {}
    pos = 0
    while pos < len(body):
        match = _FIELD_RE.search(body, pos)
        if not match:
            break
        val, pos = _read_field_value(body, match.end())
        fields[match.group(1).lower()] = val.strip()
    return fields


def _parse_bibliography(bib_path: Path) -> dict[str, BibEntry]:
    """Parse `bibliography.bib` into a dictionary keyed by citation key."""
    text = bib_path.read_text(encoding="utf-8")
    entries: dict[str, BibEntry] = {}
    pos = 0
    while pos < len(text):
        match = _ENTRY_START_RE.search(text, pos)
        if not match:
            break
        entry_type = match.group(1).lower()
        key = match.group(2).strip()
        brace_idx = text.find("{", match.start())
        block, pos = _extract_balanced(text, brace_idx, "{", "}")
        if entry_type in {"comment", "preamble", "string"}:
            continue
        comma_idx = block.find(",")
        body = block[comma_idx + 1 :] if comma_idx != -1 else ""
        line = text[: match.start()].count("\n") + 1
        entries[key] = BibEntry(entry_type=entry_type, key=key, line=line, fields=_parse_bib_fields(body))
    return entries


def _validate_bib_entry(key: str, entry: BibEntry) -> list[Finding]:
    """Validate completeness of a single cited BibTeX entry."""
    has_author = bool(entry.fields.get("author") or entry.fields.get("editor"))
    has_title = bool(entry.fields.get("title"))
    has_year = bool(entry.fields.get("year"))
    has_venue = any(entry.fields.get(k) for k in ("journal", "booktitle", "publisher", "doi", "url", "howpublished"))
    if not (has_author and has_title and has_year):
        return [
            Finding(
                "BLOCK",
                "INCOMPLETE_BIB_ENTRY",
                "bibliography.bib",
                entry.line,
                f"Cited BibTeX entry '{key}' is missing author/editor, title, or year.",
            )
        ]
    if not has_venue:
        return [
            Finding(
                "WARN",
                "BIB_MISSING_LOCATOR",
                "bibliography.bib",
                entry.line,
                f"Cited BibTeX entry '{key}' has no journal, booktitle, publisher, doi, or url.",
            )
        ]
    return []


def _check_single_cite_key(
    key: str,
    rel: str,
    lineno: int,
    bib: dict[str, BibEntry],
    cited_keys: set[str],
) -> Finding | None:
    """Validate one citation key token against `bibliography.bib`."""
    if not key:
        return None
    if key.startswith("TODO_VERIFY_"):
        return Finding("BLOCK", "TODO_CITATION", rel, lineno, f"Unresolved placeholder '\\cite{{{key}}}'.")
    if key not in bib:
        return Finding("BLOCK", "UNDEFINED_CITATION", rel, lineno, f"Citation '{key}' missing from bibliography.bib.")
    cited_keys.add(key)
    return None


def _scan_file_citations(
    path: Path,
    bib: dict[str, BibEntry],
    cited_keys: set[str],
) -> list[Finding]:
    """Check citation invocations within a single TeX file."""
    rel = rel_report_path(path)
    findings: list[Finding] = []
    stripped = strip_tex_comments(path.read_text(encoding="utf-8"))
    for lineno, line in enumerate(stripped.splitlines(), 1):
        for match in _CITE_RE.finditer(line):
            for raw_key in match.group(1).split(","):
                finding = _check_single_cite_key(raw_key.strip(), rel, lineno, bib, cited_keys)
                if finding is not None:
                    findings.append(finding)
    return findings


def _check_citations(tex_files: list[Path], bib: dict[str, BibEntry]) -> list[Finding]:
    r"""Verify all `\cite` commands resolve cleanly and cited BibTeX entries are complete."""
    findings: list[Finding] = []
    cited_keys: set[str] = set()
    for path in tex_files:
        findings.extend(_scan_file_citations(path, bib, cited_keys))
    for key in sorted(cited_keys):
        findings.extend(_validate_bib_entry(key, bib[key]))
    return findings


def _extract_caption_near(lines: list[str], idx: int) -> str:
    r"""Return nearest preceding `\caption{...}` or heading around 0-based `idx`."""
    window_start = max(0, idx - 12)
    chunk = "\n".join(lines[window_start : idx + 2])
    cap_matches = list(_CAPTION_START_RE.finditer(chunk))
    if cap_matches:
        last_cap = cap_matches[-1]
        cap_text, _ = _extract_balanced(chunk, last_cap.end() - 1, "{", "}")
        return cap_text
    for back in range(idx, max(-1, idx - 8), -1):
        head = _HEADING_RE.search(lines[back])
        if head:
            return head.group(1)
    return lines[idx]


def _collect_file_labels(path: Path, labels: dict[str, LabelInfo]) -> list[Finding]:
    """Collect labels from a single file and flag duplicates or stacked heading labels."""
    rel = rel_report_path(path)
    lines = strip_tex_comments(path.read_text(encoding="utf-8")).splitlines()
    findings: list[Finding] = []
    last_heading_label_line = -99
    for idx, line in enumerate(lines):
        lineno = idx + 1
        for match in _LABEL_RE.finditer(line):
            name = match.group(1).strip()
            if name in labels:
                prev = labels[name]
                findings.append(
                    Finding(
                        "BLOCK",
                        "DUPLICATE_LABEL",
                        rel,
                        lineno,
                        f"Duplicate label '{name}' (first at {prev.file}:{prev.line}).",
                    )
                )
            else:
                labels[name] = LabelInfo(
                    name=name, file=rel, line=lineno, context_text=_extract_caption_near(lines, idx)
                )
            if name.startswith(("sec:", "subsec:")):
                if lineno - last_heading_label_line == 1:
                    findings.append(
                        Finding(
                            "WARN",
                            "STACKED_HEADING_LABELS",
                            rel,
                            lineno,
                            f"Consecutive heading labels ending with '{name}'; consolidate to one stable label.",
                        )
                    )
                last_heading_label_line = lineno
    return findings


def _collect_labels(tex_files: list[Path]) -> tuple[dict[str, LabelInfo], list[Finding]]:
    r"""Collect all `\label{...}` definitions and flag duplicates/stacked labels."""
    labels: dict[str, LabelInfo] = {}
    findings: list[Finding] = []
    for path in tex_files:
        findings.extend(_collect_file_labels(path, labels))
    return labels, findings


def _content_tokens(text: str) -> set[str]:
    """Extract lowercase alphanumeric tokens of length >= 4 excluding stopwords."""
    cleaned = re.sub(r"\\[A-Za-z]+", " ", text)
    words = {tok.lower() for tok in re.findall(r"[A-Za-z]{4,}", cleaned)}
    return words - _STOPWORDS


def _extract_sentence(lines: list[str], idx: int, match_start: int) -> str:
    """Extract approximate sentence surrounding a match on 0-based line `idx`."""
    line = lines[idx]
    left_dot = line.rfind(".", 0, match_start)
    right_dot = line.find(".", match_start)
    start = left_dot + 1 if left_dot != -1 else 0
    end = right_dot + 1 if right_dot != -1 else len(line)
    return line[start:end].strip()


def _check_single_ref(
    rel: str,
    lineno: int,
    target: str,
    sentence: str,
    labels: dict[str, LabelInfo],
) -> Finding | None:
    """Validate existence and semantic alignment of one reference target."""
    if target not in labels:
        return Finding("BLOCK", "UNDEFINED_REF", rel, lineno, f"Reference '\\ref{{{target}}}' has no matching \\label.")
    if not target.startswith(("tab:", "fig:")):
        return None
    src_tokens = _content_tokens(sentence)
    tgt_info = labels[target]
    tgt_tokens = _content_tokens(tgt_info.context_text + " " + target.replace(":", " ").replace("_", " "))
    if (src_tokens & _WSN_CITE_TERMS) and not (tgt_tokens & _WSN_TARGET_TERMS) and (tgt_tokens & _BOTANY_ONLY_TERMS):
        return Finding(
            "BLOCK",
            "SEMANTIC_REF_MISMATCH",
            rel,
            lineno,
            f"WSN/security sentence cites '{target}' ({tgt_info.file}:{tgt_info.line}) whose caption lacks WSN scope.",
        )
    return None


def _check_refs_and_semantics(tex_files: list[Path], labels: dict[str, LabelInfo]) -> list[Finding]:
    r"""Verify all `\ref`/`\eqref`/`\cref` targets exist and pass semantic alignment."""
    findings: list[Finding] = []
    for path in tex_files:
        rel = rel_report_path(path)
        lines = strip_tex_comments(path.read_text(encoding="utf-8")).splitlines()
        for idx, line in enumerate(lines):
            for match in _REF_RE.finditer(line):
                sentence = _extract_sentence(lines, idx, match.start())
                finding = _check_single_ref(rel, idx + 1, match.group(1).strip(), sentence, labels)
                if finding is not None:
                    findings.append(finding)
    return findings


def run_check() -> list[Finding]:
    """Execute BibTeX, label uniqueness, and semantic reference checks."""
    bib_path = REPORT_DIR / "bibliography.bib"
    if not bib_path.exists():
        return [Finding("BLOCK", "MISSING_BIBLIOGRAPHY", "bibliography.bib", 1, "bibliography.bib not found.")]
    bib = _parse_bibliography(bib_path)
    tex_files = collect_manuscript_tex_files(include_figures=True)
    findings = _check_citations(tex_files, bib)
    labels, label_findings = _collect_labels(tex_files)
    findings.extend(label_findings)
    findings.extend(_check_refs_and_semantics(tex_files, labels))
    return findings


def main() -> int:
    """CLI entrypoint for BibTeX and semantic reference verification."""
    parser = argparse.ArgumentParser(description="Verify BibTeX entries, labels, and semantic references.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    parser.add_argument("--verbose", action="store_true", help="Print all findings without truncation.")
    parser.add_argument("--report", type=Path, default=None, help="Optional path to save JSON report.")
    args = parser.parse_args()

    findings = run_check()
    return emit_findings_report(
        "verify_bibtex_and_refs",
        findings,
        json_mode=args.json,
        report_path=args.report,
        verbose=args.verbose,
    )


if __name__ == "__main__":
    sys.exit(main())
