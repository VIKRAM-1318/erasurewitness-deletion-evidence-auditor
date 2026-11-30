# ErasureWitness — sample output

> **This is an illustrative worked example, not a real customer result.** Names, dates and IDs are fictional.

## Erasure request

- **Request ID:** ER-2026-0142
- **Subject:** user `u_918273` (email redacted)
- **Legal basis:** GDPR Article 17 / DPDP Act erasure request
- **Request received:** 2026-11-18
- **Audit date:** 2026-11-20

## System-by-system inventory

| # | System | Data held | Status | Evidence |
|---|---|---|---|---|
| 1 | Postgres (primary) | User row, orders | ✅ Confirmed deleted | Deletion log entry #4821, 2026-11-20 09:14 UTC |
| 2 | Postgres read replica | Replicated rows | ✅ Confirmed deleted | Replication lag 0s at verification |
| 3 | Elasticsearch | Indexed profile, search history | ✅ Confirmed deleted | Re-index check returned 0 hits for user ID |
| 4 | Analytics warehouse | Event history (90 days) | ⏳ Pending | Next scheduled purge 2026-11-27 |
| 5 | Application logs | User ID in log lines | ⚠️ Exempt | Retained 90 days for security; policy ref §4.2 |
| 6 | S3 backups | Snapshots containing user data | ⏳ Pending | Backup expires 2026-12-19; deletion on expiry |
| 7 | Email processor (3rd party) | Contact record, campaign history | ✅ Confirmed deleted | Processor confirmation email, 2026-11-20 |

## Outstanding items

| Item | Owner | Due | Notes |
|---|---|---|---|
| Warehouse purge for `u_918273` | Data engineering | 2026-11-27 | Verify 0 rows after purge run |
| Backup expiry confirmation | Platform | 2026-12-19 | Confirm snapshot rotation removed the data |

## Verdict

**Partially complete.** 4 of 7 systems confirmed deleted. 2 pending with dates and owners. 1 exempt with a documented retention reason. Re-audit due 2026-12-20 to close the outstanding items.
