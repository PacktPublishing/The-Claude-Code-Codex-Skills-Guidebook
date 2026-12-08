# n8n Workflow Checklist

## Input Contract

1. Define required fields, optional fields, and defaults.
2. Validate webhook payload shape at ingress.
3. Normalize date/time and IDs immediately.

## Reliability

1. Add retry policy for transient external calls.
2. Add timeout boundaries for slow APIs.
3. Add dead-letter or failure branch for non-recoverable errors.

## Data Mapping

1. Keep stable key names across branches.
2. Avoid implicit type conversion.
3. Add explicit Set/Function nodes for transformations.

## Operations

1. Define alert path (Slack/email) for failed executions.
2. Log execution context fields needed for postmortem.
3. Document credentials and environment variables.
