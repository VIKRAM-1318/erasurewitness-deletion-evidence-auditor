"""Deletion evidence matrix validator and verdict engine for ErasureWitness."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

VALID_STATUSES = {"deleted", "excepted", "pending", "unknown"}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


class AuditValidationError(ValueError):
    """Raised when an audit manifest violates safety or schema invariants."""


@dataclass(frozen=True)
class SystemFinding:
    """Normalized outcome for a single inventoried data location."""

    name: str
    category: str
    status: str
    evidence_ref: str | None = None
    exception_basis: str | None = None
    review_date: str | None = None
    owner: str | None = None
    due_date: str | None = None
    restore_verified: bool = False
    notes: list[str] = field(default_factory=list)


def _check_privacy_safe_token(token: str, matching_method: str) -> None:
    """Reject raw identifiers and unsalted hashes per privacy-preserving matching rules."""
    if not token or not isinstance(token, str):
        raise AuditValidationError("subject_token must be a non-empty pseudonymous string.")
    if EMAIL_RE.search(token):
        raise AuditValidationError("Direct email identifier detected in subject_token; use a keyed hash.")
    if matching_method.lower() in {"unsalted", "unsalted_hash", "raw", "plaintext"}:
        raise AuditValidationError(
            f"Unsupported matching_method '{matching_method}': unsalted hashing or raw matching is forbidden."
        )


def evaluate_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Evaluate a deletion evidence manifest and return a deterministic verdict report."""
    if not isinstance(manifest, dict):
        raise AuditValidationError("Manifest root must be a JSON object.")

    request_id = str(manifest.get("request_id", "")).strip()
    if not request_id:
        return {
            "request_id": None,
            "verdict": "BLOCKED",
            "reason": "Missing pseudonymous request_id.",
            "findings": [],
            "remediation": ["Provide a pseudonymous request_id before auditing."],
        }

    subject_token = str(manifest.get("subject_token", "")).strip()
    matching_method = str(manifest.get("matching_method", "keyed_hash")).strip()
    _check_privacy_safe_token(subject_token, matching_method)

    counsel_auth = bool(manifest.get("counsel_authorization", False))
    systems = manifest.get("systems")
    if not counsel_auth:
        return {
            "request_id": request_id,
            "verdict": "BLOCKED",
            "reason": "Counsel authorization is absent; legal/policy decision must be supplied first.",
            "findings": [],
            "remediation": ["Record counsel_authorization=true with policy reference."],
        }

    if not isinstance(systems, list) or len(systems) == 0:
        return {
            "request_id": request_id,
            "verdict": "BLOCKED",
            "reason": "Data inventory is empty; at least one system location is required.",
            "findings": [],
            "remediation": ["Supply the inventoried data locations in 'systems'."],
        }

    findings: list[SystemFinding] = []
    remediation: list[str] = []
    has_blocked = False
    has_unknown = False
    has_pending = False
    has_unverified_restore = False

    for raw in systems:
        if not isinstance(raw, dict):
            raise AuditValidationError("Each system entry must be a JSON object.")
        name = str(raw.get("name", "")).strip()
        if not name:
            raise AuditValidationError("Each system entry must include a non-empty 'name'.")

        category = str(raw.get("category", "unspecified")).strip()
        status = str(raw.get("status", "unknown")).strip().lower()
        if status not in VALID_STATUSES:
            raise AuditValidationError(f"Invalid status '{status}' for system '{name}'.")

        evidence_ref = raw.get("evidence_ref")
        exception_basis = raw.get("exception_basis")
        review_date = raw.get("review_date")
        owner = raw.get("owner")
        due_date = raw.get("due_date")
        restore_verified = bool(raw.get("restore_verified", False))
        notes: list[str] = []

        if status == "deleted":
            if not evidence_ref or not str(evidence_ref).strip():
                status = "unknown"
                has_unknown = True
                notes.append("Downgraded from deleted to unknown: missing independent evidence_ref.")
                remediation.append(f"[{name}] Supply independent evidence_ref for claimed deletion.")
            elif not restore_verified:
                has_unverified_restore = True
                notes.append("Deletion evidenced, but backup restore non-reappearance not verified.")
                remediation.append(f"[{name}] Verify deleted records do not reappear on backup restore.")

        elif status == "excepted":
            if not exception_basis or not review_date:
                has_blocked = True
                notes.append("LEGAL_REVIEW_REQUIRED: missing exception_basis or review_date.")
                remediation.append(f"[{name}] Record counsel-supplied exception_basis and review_date.")

        elif status == "pending":
            has_pending = True
            if not owner or not due_date:
                has_blocked = True
                notes.append("Pending item is unbounded: missing owner or due_date.")
                remediation.append(f"[{name}] Assign owner and due_date for pending deletion.")

        elif status == "unknown":
            has_unknown = True
            remediation.append(f"[{name}] Collect privacy-preserving existence check evidence.")

        findings.append(
            SystemFinding(
                name=name,
                category=category,
                status=status,
                evidence_ref=evidence_ref,
                exception_basis=exception_basis,
                review_date=review_date,
                owner=owner,
                due_date=due_date,
                restore_verified=restore_verified,
                notes=notes,
            )
        )

    if has_blocked:
        verdict = "BLOCKED"
        reason = "One or more mandatory controls failed (missing exception basis or unbounded pending gap)."
    elif has_unknown or has_pending or has_unverified_restore:
        verdict = "CONDITIONAL"
        reason = "All inventoried systems are accounted for, with bounded gaps or unverified restore checks."
    else:
        verdict = "PASS"
        reason = "Every inventoried system has independent evidence and verified restore behavior."

    counts = {s: sum(1 for f in findings if f.status == s) for s in sorted(VALID_STATUSES)}

    return {
        "request_id": request_id,
        "verdict": verdict,
        "reason": reason,
        "counts": counts,
        "findings": [f.__dict__ for f in findings],
        "remediation": remediation,
    }


def render_markdown_summary(report: dict[str, Any]) -> str:
    """Render a concise Markdown closure summary from an evaluated report."""
    lines = [
        f"# ErasureWitness Audit Report — {report.get('request_id') or 'UNBOUND'}",
        "",
        f"**Verdict:** `{report['verdict']}` — {report['reason']}",
        "",
        "| System | Category | Status | Evidence / Basis | Notes |",
        "|---|---|---|---|---|",
    ]
    for f in report.get("findings", []):
        ev = f.get("evidence_ref") or f.get("exception_basis") or "—"
        note_str = "; ".join(f.get("notes", [])) or "OK"
        lines.append(f"| {f['name']} | {f['category']} | {f['status'].upper()} | {ev} | {note_str} |")

    if report.get("remediation"):
        lines.extend(["", "## Remediation Items", ""])
        for item in report["remediation"]:
            lines.append(f"- {item}")

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for validating a deletion evidence manifest."""
    parser = argparse.ArgumentParser(description="Validate an ErasureWitness deletion audit manifest.")
    parser.add_argument("manifest", type=Path, help="Path to JSON audit manifest.")
    parser.add_argument("--format", choices=("json", "markdown"), default="json", help="Output format.")
    args = parser.parse_args(argv)

    try:
        raw_text = args.manifest.read_text(encoding="utf-8")
        manifest = json.loads(raw_text)
        report = evaluate_manifest(manifest)
    except (OSError, json.JSONDecodeError, AuditValidationError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.format == "markdown":
        print(render_markdown_summary(report), end="")
    else:
        print(json.dumps(report, indent=2))

    return 0 if report["verdict"] in {"PASS", "CONDITIONAL"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
