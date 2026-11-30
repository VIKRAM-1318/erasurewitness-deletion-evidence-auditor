"""Unit tests for the ErasureWitness evidence auditor."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from audit_evidence import AuditValidationError, evaluate_manifest, main, render_markdown_summary  # noqa: E402


def test_sample_manifest_yields_conditional() -> None:
    manifest = json.loads((ROOT / "examples" / "sample-manifest.json").read_text(encoding="utf-8"))
    report = evaluate_manifest(manifest)
    assert report["verdict"] == "CONDITIONAL"
    assert report["counts"]["deleted"] == 4
    assert report["counts"]["unknown"] == 1
    assert report["counts"]["excepted"] == 1


def test_all_deleted_with_restore_verified_passes() -> None:
    manifest = {
        "request_id": "DEL-PASS-001",
        "subject_token": "hmac_sha256:abc123",
        "matching_method": "keyed_hash",
        "counsel_authorization": True,
        "systems": [
            {
                "name": "Primary DB",
                "category": "database",
                "status": "deleted",
                "evidence_ref": "log#101",
                "restore_verified": True,
            }
        ],
    }
    report = evaluate_manifest(manifest)
    assert report["verdict"] == "PASS"
    assert report["remediation"] == []


def test_deleted_without_evidence_downgrades_to_unknown() -> None:
    manifest = {
        "request_id": "DEL-DOWN-002",
        "subject_token": "hmac_sha256:abc123",
        "counsel_authorization": True,
        "systems": [
            {
                "name": "Primary DB",
                "category": "database",
                "status": "deleted",
                "evidence_ref": "",
                "restore_verified": True,
            }
        ],
    }
    report = evaluate_manifest(manifest)
    assert report["verdict"] == "CONDITIONAL"
    assert report["findings"][0]["status"] == "unknown"


def test_excepted_without_basis_blocks_closure() -> None:
    manifest = {
        "request_id": "DEL-BLK-003",
        "subject_token": "hmac_sha256:abc123",
        "counsel_authorization": True,
        "systems": [
            {
                "name": "Backup",
                "category": "backup",
                "status": "excepted",
            }
        ],
    }
    report = evaluate_manifest(manifest)
    assert report["verdict"] == "BLOCKED"
    assert "LEGAL_REVIEW_REQUIRED" in report["findings"][0]["notes"][0]


def test_missing_counsel_authorization_blocks() -> None:
    manifest = {
        "request_id": "DEL-BLK-004",
        "subject_token": "hmac_sha256:abc123",
        "counsel_authorization": False,
        "systems": [{"name": "DB", "status": "deleted", "evidence_ref": "log#1"}],
    }
    report = evaluate_manifest(manifest)
    assert report["verdict"] == "BLOCKED"


def test_rejects_raw_email_and_unsalted_matching() -> None:
    with pytest.raises(AuditValidationError):
        evaluate_manifest(
            {
                "request_id": "DEL-ERR-005",
                "subject_token": "alice@example.com",
                "counsel_authorization": True,
                "systems": [],
            }
        )

    with pytest.raises(AuditValidationError):
        evaluate_manifest(
            {
                "request_id": "DEL-ERR-006",
                "subject_token": "hash123",
                "matching_method": "unsalted",
                "counsel_authorization": True,
                "systems": [],
            }
        )


def test_cli_markdown_output(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main([str(ROOT / "examples" / "sample-manifest.json"), "--format", "markdown"])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert "CONDITIONAL" in captured.out
    assert "Primary Postgres" in captured.out


def test_render_markdown_summary_handles_unbound() -> None:
    md = render_markdown_summary({"request_id": None, "verdict": "BLOCKED", "reason": "No ID", "findings": []})
    assert "UNBOUND" in md
