---
name: n8n-debugger
description: "Diagnose and fix failing n8n workflows through structured log analysis, payload inspection, expression checks, and root-cause isolation. Use when executions fail, webhook/API integrations break, data mapping is incorrect, retries loop, or users ask to troubleshoot n8n behavior in development or production."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
---

# N8n Debugger

Troubleshoot n8n failures with a repeatable diagnostic sequence.

## Debug Sequence

1. Identify failing execution ID and node.
2. Classify failure class: auth, network, schema, logic, rate limit, timeout.
3. Compare input/output payload at failing boundary.
4. Validate expressions and referenced JSON paths.
5. Re-run minimal subset with controlled test payload.
6. Apply fix and define regression check.

## Common Failure Patterns

1. Auth: expired token, wrong credential binding, missing scope.
2. Data mapping: field missing, wrong type, array/object confusion.
3. HTTP/API: 4xx due to contract mismatch, 5xx due to transient upstream.
4. Control flow: IF condition mismatch, merge strategy wrong.
5. Timing: cron overlap, webhook duplicate delivery, race conditions.

## Fix Rules

1. Prefer payload normalization near ingress.
2. Add explicit checks before expensive API calls.
3. Add retry only for transient failures.
4. Add failure branch with context payload for postmortem.
5. Document root cause and prevention in workflow notes.

Load `references/n8n-debug-checklist.md` before presenting final diagnosis.
