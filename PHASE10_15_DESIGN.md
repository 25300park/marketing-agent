# Phase 10-15 — Controlled External Publish Execution

Goal: execute one external publish only within an exact, fresh, immutable human-authorized scope, using an existing connector adapter, then record the result immutably.

Hard boundaries:
- AUTHORIZED != EXECUTED != VERIFIED.
- Authorization must be AUTHORIZED, immutable, unexecuted, and unexpired.
- Exact scope, target, channel, payload fingerprint, connector ref, and idempotency key must match authorization/preparation.
- Existing connector/delivery adapter only.
- Credential references may resolve at runtime; secret material must never persist in execution records.
- Exactly one controlled connector invocation is permitted for an eligible execution request.
- EXECUTED/FAILED/BLOCKED are recorded immutably.
- EXECUTED idempotency keys block duplicate external calls.
- FAILED never triggers auto-republish/auto-retry/auto-recovery.
- No QA/CEO/Publisher/Preparation override or source mutation.
- Verification remains Phase 10-16.
