---
name: n8n-route
description: "When starting n8n workflow work, first fixes which instance to target (for example a self-hosted server or an n8n cloud tenant) and routes to that instance's MCP tool set. Use for \"build/fix/check an n8n workflow\" or \"connect to n8n\" requests when two or more instances could be meant. Workflow-building knowledge comes from the official n8n skills and the community n8n-mcp skills (n8n-mcp-tools-expert, n8n-validation-expert); this skill owns instance selection, credential mapping, pitfalls, and workflow design discipline (workflow as schema, avoid Code nodes, parallel-run cutover)."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
  argument-hint: "[instance name] (optional)"
---

# n8n-route - instance router

For n8n work, **always fix the instance first**, then start. Each instance is connected through its own MCP server, and an MCP tool's endpoint is **fixed** at registration time and cannot change at runtime. Choosing a tool therefore also chooses an instance.

## Configure before first use

Fill in the mapping table below with your own instances. Do not keep the example rows. Credential **values** never go in this file, only where they live.

## Instance mapping (single source of truth)

| Instance | MCP server name | Endpoint | Credential location | Purpose |
|---------|--------------|-----------|---------|------|
| `<instance-a>` (self-hosted) | `n8n-mcp` | `<https://n8n.your-domain.example>` (from outside the host; `http://localhost:5678` works only on the host itself) | `<where the API key lives, e.g. your MCP config's env block>` | `<internal automation>` |
| `<instance-b>` (cloud) | `n8n-mcp-<instance-b>` | `<https://your-tenant.app.n8n.cloud>` | `<env vars, e.g. INSTANCE_B_N8N_API_URL / INSTANCE_B_N8N_API_KEY>` | `<shared tenant>` |

> Lesson from the original setup: the table once listed a wrong host and port for the self-hosted instance. `localhost:*` from your laptop never reaches n8n running on another machine, and a hostname that used to serve n8n may be serving something else after a reverse-proxy change. **If `n8n-mcp` keeps returning CONNECTION_CLOSED, suspect the endpoint URL first.**

> MCP tools are distinguished by server name. Both appear as `mcp__n8n-mcp__*` / `mcp__n8n-mcp-<instance-b>__*` and offer the same tool set (create/update/validate/template and so on).

## Procedure

1. **Fix the instance.** If an instance name comes as an argument, use it. If it is ambiguous, ask in one line which one, then proceed. Never pick one yourself; creating a workflow in the wrong tenant is irreversible.
2. **Pick the tool set.** `<instance-a>` -> `mcp__n8n-mcp__*`, `<instance-b>` -> `mcp__n8n-mcp-<instance-b>__*`.
3. **Health check.** Before any change, confirm the connection with that server's `n8n_health_check`.
4. **Delegate building.** Workflow design, patterns, and node knowledge follow the official **n8n skills** (`n8n-io/skills`: workflow lifecycle, subworkflows, loops, node configuration, agents and so on). For the **community `n8n-mcp` server** specifically, tool formats and validation fixes from `n8n-mcp-tools-expert` (tool selection, nodeType format) and `n8n-validation-expert` (validation profiles, auto-sanitization) take priority, because native MCP tool names the official skills assume (`create_workflow_from_code`, `get_node_types` and so on) do not exist in the community server.
5. **Guard mutating operations.** Before irreversible operations such as create/update/delete, echo the target instance and workflow name, then run.

## Design principles - workflow discipline

1. **Workflow = architecture schema.** Wrapping an existing script in one SSH node is not a migration. The purpose of moving to n8n is to break collection and transformation into nodes so that **you can see on the canvas which step breaks where**. In the original pilot, a browser timeout that had been silent for months in a legacy script showed up in a node's output right after the split.
2. **Avoid Code nodes (single responsibility).** n8n's principle is one node, one responsibility. Putting regex parsing and transformation bundles into a Code node takes maintainability back to the script era. Look for dedicated nodes first (HTML Extract, Set, IF, Filter and so on); use Code only as a last resort when dedicated nodes cannot express it.
3. **Isolate only host-resource steps in SSH nodes** - headless browsers, local SQLite, host files and git (CLIs that do not exist inside the container). It also shows on the canvas why the step is special. Keep host helpers as scripts in the owning repository; the SSH node only calls them.
4. **Isolate an LLM step in one node, followed by an output schema validation node** (fail = failure = Error Workflow). This prevents the silent failure of "exit 0 but garbage output". Prefer a native LLM node (for example the OpenRouter node) over an SSH hop to a host CLI. Use an SSH node calling a host agent CLI (such as `claude -p`) only when the step needs tool use or file system access that a plain LLM call cannot express. On macOS, note that an SSH session cannot read keychain-stored login secrets, so a CLI that relies on them reports "not logged in" over SSH; run it as a user-session job instead.
5. **The Error Workflow must be active to be called** (2.x: "is not active and cannot be executed"). Link `errorWorkflow` in every workflow's settings to your alert workflow (Configure: `<ERROR_WORKFLOW_ID>` and the channel it posts to).
6. **Move scheduled scripts to n8n with a parallel run.** Run the n8n side N times with a separate database and the sending nodes disabled, compare outputs produced at the same time, and only after that passes enable sending, switch to the real database, and retire the old scheduler job.
7. **Self-hosted CLI pitfalls:** `n8n import:workflow` / `update:workflow --active` take effect **only after a restart**. `n8n execute` cannot run schedule-triggered workflows. On instances with task runners enabled, `N8N_RUNNERS_BROKER_PORT` can collide. For real-world checks, use the **temporarily change the schedule -> confirm it fired -> restore** pattern.
8. **One slug names everything.** Use one job slug for the title, export file, generator, helpers, shadow database, outputs, webhook path, environment keys, and switch names.
9. **Export discipline:** pull workflow JSON from the API and commit it to the owning repository. Credentials appear in the JSON as id references only; values stay in n8n's encrypted database.

## Build pipeline - fixed order

| Stage | Tool | Pass criterion |
|---|---|---|
| -1. Plan | A planning step (cross-review for deployment and external writes) | The plan lists a completion command per stage and is approved |
| 0. Routing | This skill -> `n8n_health_check` | Instance and workflow name echoed |
| 1. Node research | `search_nodes` -> `get_node` (standard) | typeVersion and required parameters of each node confirmed. If the output shape is unclear, **measure once** with a small workflow before designing |
| 2. Build | **A generator script** -> full update via REST or MCP | No hand edits on the canvas. Overlap check and LAYOUT built in. Even partial changes go through the generator with `--update` |
| 3. Static validation | `n8n_validate_workflow(profile: runtime)`, judged by a reviewer that did not build the workflow | **Zero errors** apart from known false positives (`passthrough` mappingMode, warnings on disabled connections, executeOnce warnings). Rerun on every update |
| 4. Three smoke tests | A smoke runner script you provide (not included in this pack), judged by the same separate reviewer | (1) one normal run succeeds and the exit-code check is all_ok (2) inject an input/source failure -> isolated, with a soft alert (3) inject a hard failure -> the Error Workflow actually fires, judged by **matching the `execution.id` link in the Error Trigger item** (a shared error workflow means you must not guess by timestamps). **Restoration is judged by equality with the starting snapshot** (all environment values, node count); any mismatch is a FAIL |
| 5. Parallel run | Design principle 6 + a comparison script | N consecutive PASSes -> cutover (in the same session, back to back) |

Smoke tests can overwrite parallel-run evidence: snapshot files and database writes from a smoke run land in the same places as real runs unless you redirect them. Inject smoke-specific paths for **every** output (output folder, database, run folder) into every case. Keys a generator wrote as absolute-path expressions do not follow the output folder setting, so inject them separately. Before starting, confirm there are zero running executions and that you are outside a window around the scheduled time. Webhook responses carry no execution ID, so identify the run as the first `mode=webhook` execution after the start time.

If executions were already run by hand, have the reviewer **re-read them from the API** rather than trusting a summary. If the `workflowVersionId` at execution time differs from the current one, the PASS is for an older version and does not vouch for the current one.

Static validation checks syntax only. In the original migration, all six bugs found (expression parsing, an inactive sub-workflow, a missing RSS Read field, a mutated id, a quota, a 502) came out of stage 4 runs. Passing stage 3 does not guarantee behavior.

## Canvas discipline - a workflow must be a readable drawing

"Workflow = architecture schema" fails if nodes overlap or loops are tangled. In the original migration, hand-placed coordinates for 60 nodes produced 8 overlapping pairs and no comments at all. Enforce the following in the generator (code):

1. **Never place coordinates by hand.** Keep a grid `LAYOUT = {node name: (col, row)}` in the generator (for example X=300, Y=190) and assign it with an `apply_layout` function. Put an overlap check (`assert_no_overlap`, fail if width < 220 or height < 110 apart) in the build.
2. **Separate lanes (rows).** Main trunk on row 0, auxiliary flows (harvest, alerts) above, loop branches below with **one row per branch**. Keep the right end of a loop block left of the column where the trunk resumes, so the Loop Over Items return line does not cross the trunk.
3. **Sticky notes = section comments.** One `n8n-nodes-base.stickyNote` per section (trigger, harvest, collect, filter, LLM, send/verify): what, why, and what it looks like when it breaks, in 3-6 lines. A node's `notes` field holds only that node's pitfalls.
4. Canvas groups (nodeGroups) accept only **single-entry, single-exit connected subgraphs** (2.35: sections with IF branches or loops are rejected, and the public REST PUT rejects the key outright with 400). Use them only on linear stretches; frame sections with sticky notes.
5. Names are `<number>. <verb phrase>`; the number is execution order, branches are like `4a2`. The exit-code check always has the last number.

## Pitfalls

- **The SSH node ignores exit codes** (typeVersion 1). Even if the command dies with `exit 2`, the node shows **success**, so `errorWorkflow` **never fires**. Making silent failures visible is the whole point of the migration, and missing this gives the opposite result. Defense: at the end, one Code node collects every SSH node's `code !== 0` and throws.
- **SSH node output is not parsed JSON.** The item is `{code, signal, stdout, stderr}` and `stdout` is a **string**. `$('Node').first().json.myField` becomes `undefined`, flows into an empty CLI argument, and breaks silently (for example an empty `--month` -> argparse exit 2 -> the node still shows success). Always read `JSON.parse($('Node').first().json.stdout).myField`. Side benefit: **upstream failures propagate automatically**. If the upstream dies, `stdout` is an empty string, `JSON.parse` throws, and the downstream node fails.
- **An n8n API behind a Cloudflare tunnel can block the default user agent.** Calling REST with Python `urllib`'s default User-Agent returned 403 (curl passed). Set a `User-Agent` header explicitly in scripts.
- **Fixed endpoints:** one MCP server cannot be pointed at another instance. When the target changes, use the tools of a different MCP server name.
- **REST fallback:** in headless or Codex environments where MCP does not attach, call REST directly:
  `curl -H "X-N8N-API-KEY: $N8N_API_KEY" "<endpoint>/api/v1/workflows"`.
  n8n-mcp appends `/api/v1` to the base URL itself, so its `N8N_API_URL` must not include it. If you store a URL that already includes `/api/v1` for curl, do not append it twice.
- **Adding a new instance:** `claude mcp add n8n-mcp-<name> -s user -e N8N_API_URL=<base, without /api/v1> -e N8N_API_KEY=<key> -e MCP_MODE=stdio -- npx -y n8n-mcp`, then update the mapping table.
- MCP registration changes take effect **after a session restart**.

## Related

- Official **n8n skills** (`n8n-io/skills`) - the source for workflow-building knowledge (lifecycle, subworkflows, expressions, agents, error handling, data tables and so on)
- `n8n-mcp-tools-expert`, `n8n-validation-expert` (community `czlonkowski/n8n-skills`) - the correction layer for tool formats and validation specific to the community n8n-mcp server
