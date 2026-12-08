# n8n Debug Checklist

## First Pass

1. Capture execution ID, failing node, and timestamp.
2. Copy full error message and stack fragment.
3. Classify as auth, network, payload, logic, or quota.

## Boundary Inspection

1. Inspect input to failing node.
2. Inspect output from previous node.
3. Verify expression references exist in payload.

## Root Cause Isolation

1. Reproduce with minimal payload.
2. Toggle one change at a time.
3. Confirm whether issue is deterministic or intermittent.

## Fix Validation

1. Re-run success path with representative payload.
2. Re-run known failing payload.
3. Add regression guard (check node, IF guard, or schema check).
