# Phase 10-9 — Runtime Failure / Retry Control

Goal: classify Phase 10-8 runtime failures and prepare immutable retry or terminal-failure records without authorizing or executing retry.

Hard boundaries:
- Retry Eligible does not mean Retry Authorized or Retry Executed.
- Valid immutable runtime result required.
- Failure state/code/category and retryability classified.
- Existing retry policy bound read-only; attempt limit enforced.
- Original idempotency lineage retained and revalidated.
- Authorization, context/result fingerprints, preconditions, dependencies rechecked.
- Provider errors classified as transient/non-retryable/unknown.
- Backoff is metadata only; no scheduler/timer.
- Manual review escalation for integrity/authorization/policy/repeated/ambiguous/provider mismatch.
- Retry preparation and terminal records immutable.
- No auto retry, redispatch, auto recovery, new retry engine or queue.
- No result/context/lineage mutation or governance bypass.
- No external delivery or budget/provider/model/secret mutation.
- Existing tracked source remains immutable.

Tasks: 1 contracts, 2 result intake, 3 failure classification, 4 code normalization, 5 retryability, 6 policy binding, 7 attempt guard, 8 idempotency, 9 authorization, 10 context integrity, 11 preconditions/dependencies, 12 provider classification, 13 backoff metadata, 14 manual review, 15 retry preparation record, 16 terminal failure record, 17 read API, 18 safety/determinism/regression, 19 final gate.
