# ErasureWitness — Deletion Evidence Auditor

**Prove a deletion request was actually carried out — or prove exactly where it wasn't — across every copy of a person's data.**

- **Agensi:** https://agensi.io/skills/erasurewitness-deletion-evidence-auditor — Free — was $79, made free 30 Nov 2026
- **Version:** 1.1.0 (senior rework; was 1.0.0 in the live SKILL.md file)
- **Uses / reviews on Agensi (checked 30 Nov 2026):** 0 uses, 0 reviews — no results are claimed here.

**GitHub:** [https://github.com/VIKRAM-1318/erasurewitness-deletion-evidence-auditor](https://github.com/VIKRAM-1318/erasurewitness-deletion-evidence-auditor)

## Who this is for

US privacy and legal teams, SaaS companies handling CCPA/CPRA deletion requests in California, and data protection officers who have to answer 'was it really deleted?' with evidence, not a claim.

## What you get

A gated, evidence-first workflow that returns a verdict (PASS / CONDITIONAL / BLOCKED / UNKNOWN) with a findings table, the evidence behind each finding, and a concrete fix or next step for each one. Unknowns are marked UNKNOWN — never passed.

## Sample input

- Pseudonymous request reference: `DEL-EXAMPLE-0142` (fictional — no real person)
- Approved subject-matching token (keyed hash, no raw identifiers)
- Data inventory and lineage: primary database, read replica, cache, search index, analytics store, backups
- Deletion logs and retention policy (fictional, supplied for this example)

## Sample output

*All identifiers and counts below are fictional example values, not a real customer result.*

| System checked | Deleted | Excepted | Unknown | Evidence |
|---|---|---|---|---|
| Primary replica | Yes | — | — | Deletion log, example timestamp |
| Read replica | Yes | — | — | Replication lag check passed |
| Cache | Yes | — | — | Key-expiry confirmation |
| Search index | Yes | — | — | Re-index check, no match |
| Analytics store | — | — | Yes | No matching-token evidence supplied |
| Backup (retention) | — | Yes | — | Legal-hold basis on file, review date set |

**Verdict: CONDITIONAL** — deletion is evidenced in the primary replica, read replica, cache, and search index; the backup copy is excepted under a documented retention basis; the analytics store is UNKNOWN because no evidence was supplied, so closure is blocked until that gap is owned and bounded.

## How to run it

1. Install the skill on Agensi and load SKILL.md in your agent.
2. Supply your own real inputs (see "Sample input" above for the shape).
3. Follow the workflow in SKILL.md in order; do not skip the evidence step.
4. Read the verdict, then the findings, then the fixes.

## Honest limits

- It never deletes data and never decides legal entitlement — that is counsel's job, not the auditor's.
- Completeness depends on the data inventory you supply. Undiscovered systems cannot be proven absent.
- Missing evidence is UNKNOWN, never PASS. A failed mandatory control blocks approval.
- This is a technical audit, not legal certification.

## Rework notes

See REWORK-NOTES.md for exactly what changed in this senior rework, and CHANGELOG.md for the version history. Price, slug, and core purpose are unchanged.
