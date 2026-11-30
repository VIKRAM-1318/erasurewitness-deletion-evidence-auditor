# ErasureWitness — Deletion Evidence Auditor

Prove a personal-data deletion request was actually carried out — or prove exactly where it wasn't — across every primary store, replica, cache, search index, analytics warehouse, third-party processor, and backup.

- **Registry:** [agensi.io/skills/erasurewitness-deletion-evidence-auditor](https://agensi.io/skills/erasurewitness-deletion-evidence-auditor) — **Free** (MIT)
- **License:** [LICENSE](LICENSE)

---

## Project Overview

When a subject submits a CCPA/CPRA or GDPR erasure request, `"we deleted it"` is a claim, not audit evidence. Personal data routinely persists in read replicas, Redis caches, search indexes, analytics warehouses, third-party processors, and backup snapshots.

ErasureWitness provides:
1. A deterministic audit specification ([SKILL.md](SKILL.md)) defining the 11-step evidence-collection workflow, formal invariants, and adversarial checks.
2. A zero-dependency Python CLI validator ([scripts/audit_evidence.py](scripts/audit_evidence.py)) that enforces privacy-preserving matching rules, validates exception bases, downgrades unverified deletions to `UNKNOWN`, and emits deterministic JSON or Markdown closure reports.

It never deletes data itself and never decides legal entitlement — authorization and retention bases remain with counsel.

---

## Key Features

- **Per-system evidence matrix** — every inventoried location is explicitly classified as `deleted`, `excepted`, `pending`, or `unknown`.
- **Fail-closed verdict engine** — `PASS`, `CONDITIONAL`, or `BLOCKED`. Claimed deletions without an `evidence_ref` are automatically downgraded to `unknown`; missing counsel authorization or missing legal-hold metadata yields `BLOCKED`.
- **Privacy-preserving matching guard** — rejects raw email identifiers and unsalted hashes in `subject_token` / `matching_method`.
- **Backup restore verification** — `PASS` requires `restore_verified: true` so deleted records do not reappear after snapshot recovery.
- **Retention exceptions register** — legal holds and statutory retention windows require both `exception_basis` and `review_date` (`LEGAL_REVIEW_REQUIRED` otherwise).

---

## Architecture & Workflow

```mermaid
flowchart TD
    A["Audit Manifest (JSON)"] --> B{"Privacy & Auth Gate"}
    B -->|"Raw email / unsalted hash"| X["Validation Error (Exit 2)"]
    B -->|"Missing counsel_authorization"| C["Verdict: BLOCKED (Exit 1)"]
    B -->|"Authorized + Keyed Hash"| D["Inspect Inventoried Systems"]
    D --> E{"Status Check"}
    E -->|"deleted + evidence_ref + restore_verified"| F["Confirmed Deleted"]
    E -->|"deleted without evidence_ref"| G["Downgrade -> UNKNOWN"]
    E -->|"excepted missing basis/review_date"| H["Flag LEGAL_REVIEW_REQUIRED -> BLOCKED"]
    E -->|"pending missing owner/due_date"| H
    F & G & H --> I["Verdict Engine & Closure Report (JSON / Markdown)"]
```

---

## Console & Evidence Matrix Preview

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ ERASUREWITNESS AUDIT REPORT                              Request: DEL-0142   │
│ Verdict: [ CONDITIONAL ]  —  Bounded gaps / unverified systems remain        │
├──────────────────────┬───────────┬──────────────┬────────────────────────────┤
│ System               │ Category  │ Status       │ Evidence / Basis           │
├──────────────────────┼───────────┼──────────────┼────────────────────────────┤
│ Primary Postgres     │ database  │ DELETED      │ del-log#4821@09:14Z        │
│ Read Replica         │ replica   │ DELETED      │ replica-lag-0s@09:15Z      │
│ Redis Cache          │ cache     │ DELETED      │ ttl-eviction-confirmed     │
│ Search Index         │ search    │ DELETED      │ reindex-0-hits@09:20Z      │
│ Analytics Store      │ analytics │ UNKNOWN      │ — (remediation required)   │
│ S3 Backup Vault      │ backup    │ EXCEPTED     │ Legal hold ref LH-2026-09  │
└──────────────────────┴───────────┴──────────────┴────────────────────────────┘
  Remediation: [Analytics Store] Collect privacy-preserving existence check.
```

---

## Repository Structure

```text
erasurewitness-deletion-evidence-auditor/
├── SKILL.md                        # Audit workflow, formal invariants, and exit criteria
├── README.md                       # Project documentation
├── CHANGELOG.md                    # Release and rework history
├── LICENSE                         # MIT License
├── .gitignore
├── scripts/
│   └── audit_evidence.py           # Zero-dependency CLI manifest validator & verdict engine
├── tests/
│   └── test_audit_evidence.py      # Automated unit & CLI tests (pytest)
├── examples/
│   ├── sample-manifest.json        # Synthetic input manifest (DEL-EXAMPLE-0142)
│   └── sample-output.md            # Worked Markdown audit example (ER-2026-0142)
└── assets/
    └── proof-5-seven-free.png      # Registry listing screenshot
```

---

## Setup & Usage

Requires **Python 3.10+** (standard library only; `pytest` optional for running tests).

```bash
# Run the audit validator on the synthetic sample manifest (JSON output)
python scripts/audit_evidence.py examples/sample-manifest.json

# Render a Markdown closure report
python scripts/audit_evidence.py examples/sample-manifest.json --format markdown
```

Exit codes:
- `0` — `PASS` or `CONDITIONAL`
- `1` — `BLOCKED`
- `2` — Input/schema/privacy validation error (e.g. raw email in `subject_token`, invalid JSON, missing file)

---

## Testing

```bash
python -m py_compile scripts/audit_evidence.py tests/test_audit_evidence.py
pytest -v
```

All 8 tests in `tests/test_audit_evidence.py` verify:
- `PASS`, `CONDITIONAL`, and `BLOCKED` verdict transitions
- Automatic downgrade of unverified `deleted` claims to `unknown`
- `LEGAL_REVIEW_REQUIRED` enforcement on exceptions missing basis/review date
- Rejection of raw email identifiers and unsalted matching methods
- CLI Markdown rendering

---

## Visuals

![Agensi listing proof: ErasureWitness listed Free](assets/proof-5-seven-free.png)

---

## Security & Scope

- **Read-only by design:** never issues deletion commands or mutates target systems.
- **No raw PII:** manifests must use pseudonymous `request_id` values and keyed-hash `subject_token` references.
- **Not legal certification:** technical evidence audit only; legal entitlement and retention decisions remain with authorized counsel.

---

## License

MIT — see [LICENSE](LICENSE).
