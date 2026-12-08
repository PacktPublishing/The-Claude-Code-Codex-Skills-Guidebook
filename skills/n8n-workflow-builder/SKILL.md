---
name: n8n-workflow-builder
description: "Design, scaffold, and improve n8n automations with robust node flow, data mapping, retries, and error handling. Use when users ask to build or refactor n8n workflows, connect APIs/services, process webhooks, schedule jobs, or define production-safe automation patterns."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
---

# N8n Workflow Builder

Build reliable n8n workflows with explicit structure, observability, and failure paths.

## Build Flow

1. Define trigger, inputs, and required output contract.
2. Draft node graph in stages: ingest, transform, action, notify.
3. Add guards for nulls, schema drift, and API failures.
4. Add retries, backoff, and dead-letter/error branch.
5. Add idempotency key strategy for duplicate events.
6. Add execution logging fields for debugging.

## Node Design Rules

1. Keep each node single-purpose.
2. Name nodes with verb + object (example: `Fetch Leads`).
3. Normalize payload shape before branching.
4. Use `Set` nodes to create stable field names.
5. Avoid deep expression chains when a Function node is clearer.

## Production Checks

1. Define rate limit behavior per external API.
2. Define timeout and retry policy per critical node.
3. Separate transient errors from permanent validation errors.
4. Add alerting branch for failed runs.
5. Document required credentials and environment variables.

Load `references/n8n-workflow-checklist.md` before finalizing workflows.
