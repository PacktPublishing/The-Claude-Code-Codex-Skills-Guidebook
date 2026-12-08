---
name: call-team
description: "Delegates work to owner agents in a one-person business operations team (sales, marketing, content development, consulting, analysis, development). Selects the right owner, completes a briefing, launches a subagent, stops at human-only actions, and resumes the same agent when a reply arrives. Use for requests such as \"ask sales to do this\", \"have marketing handle it\", \"give this to development\", \"ask the analyst to run the experiment\", and \"which owner handles this?\". Individual procedures (replies, blog posts, slides, etc.) belong to their respective skills."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
  argument-hint: "[owner name] [task]"
---

# call-team: Delegate work to owner agents

Owner definitions are subagent files at `~/.claude/agents/team-<role>.md`. This skill maps the name or task the user gives to an owner and launches that owner agent to produce the output.
The main conversation finds the owner, selects the stage, writes the briefing, presents outputs, relays user replies, and manages handoffs. It does not produce the outputs itself.
Owners show drafts, receive human replies, and continue. Resume the same agent for each reply to preserve context.

## Configure before first use

| Item | What to fill in |
|---|---|
| Owner agents | Check that `install.sh` installed `~/.claude/agents/team-*.md`. You may remove owners you will not use |
| Each owner's configuration table | Each owner file has a "Configure before first use" table. Replace rate card, service page, contact sheet, ledger, and other placeholders with your own resources |
| `<YOUR_CASE_LEDGER>` | Optional. Case ledger (one row per commitment to an external party). Record handoffs between owners here. If none exists, present the handoff information and let the user call the next owner |
| Human-only actions list | Add any actions beyond the defaults below (sending, publishing, signing, payment, deployment, deletion, finalizing decision values) |

## Owner list

| Owner | Names used to call it | Responsibilities |
|---|---|---|
| `team-sales` | sales, customer owner | Inquiry assessment, first reply, consultation preparation, quotes, contract review, delivery schedules, closure |
| `team-marketing` | marketing, promotion | Weekly marketing proposals, topic assessment, blog posts, repurposing, UTM, relationship management |
| `team-content` | content, content development, teaching materials | Slides, exercises, diagrams, guides, manuscripts |
| `team-consulting` | consulting, coaching | Session preparation and records, assignment feedback, pilots, recap reports, testimonial collection |
| `team-analyst` | analysis, analyst | Channel experiments, tool comparisons, measurement scheduling specifications, retrospectives |
| `team-dev` | development, automation | Internal automation, sites, operational database implementation and changes |

A Korea-specific tax owner exists only in the Korean edition.

## Procedure

1. **Find the owner.** Match the user's name to an owner in the table. If the user gives only a task, choose by responsibility and state the selected owner in one line.
   If the task spans owners (e.g., a contract and an invoice), call only the owner who must act first and handle the rest through handoffs.
   If the user only asks which owner handles it, answer here and stop. Do not launch an agent.
2. **Select the stage.** Read the owner file and identify the stage in its procedure table. Do not run the entire procedure.
   The main conversation checks only the stage and its skill. The agent follows the skill to produce the output.
   Before writing the briefing, complete "What to find before briefing" below.
3. **Write the briefing and launch the agent.** Set `subagent_type` in the `Agent` tool to the owner name (`team-sales`, etc.).
   Include every item under "What to include in the briefing" below. The agent sees only the briefing, not this conversation.
   Record the agent name or ID returned at launch. Use it in step 5.
   Wait for the result. Do not present guessed content before it returns.
   If several outputs are independent, launch a separate agent for each at the outset. Assign one writer to shared files; tell the other agents in their briefings that they have read-only access.
4. **Arrange review.** If the owner file says "The creator does not review their own work", the main conversation passes output paths to the designated review agent (`blog-post-reviewer`, `lecture-reviewer`, etc.).
   Return findings to the same owner agent for fixes using step 5.
   Call the reviewer once at the end for each output. The creator runs checks that scripts can decide (query execution, text comparison, link checks) and reports results. Leave only judgment calls for review. Re-review only changed parts.
5. **Present outputs and resume the same agent when a reply arrives.** Agent reports are not visible to the user, so the main conversation presents the outputs and check items.
   Open the outputs before presenting them. Open at least one image or slide; for documents, inspect the first screen and changed sections. Do not simply relay the agent's "passed" claim.
   When the user replies or requests changes, send the original reply to the agent from step 3 with `SendMessage` instead of launching a new agent.
   If the agent name is lost (new session or after conversation compaction), launch a new one with the previous output paths and the user's original reply in the briefing.
6. **The main conversation handles human-only actions.** Agents do not send, publish, sign, pay, deploy, delete, or finalize decision values (acceptance or rejection, final amount, delivery complete, closure). The main conversation obtains user approval and handles these actions. Record user-decided values with evidence (when and where they said it).
   Do not wait for approval for other work. Owner agents record facts in the case ledger.
   If an agent returns after a permission denial, the main conversation must not execute the action instead. Tell the user what was denied and wait for instructions.
7. **Continue handoffs.** Owners organize handoff work according to the "Handoff to the next owner" table in their files. Record it in the case ledger if used.
   When there is work to hand over, the main conversation calls the receiving owner without asking the user. That owner also stops at human-only actions. After the chain finishes, collect and present all human-only actions together.
   Allow up to 3 follow-on owner calls per user request. Call owners writing the same row sequentially, one at a time. If handoff work remains after 3 calls, present it with the human-only actions for the user to decide.
   Continue handoffs only in interactive sessions with a human present.

## What to find before briefing

The agent knows only the briefing. It will not know about reference documents the main conversation did not find.

| What to find | Where |
|---|---|
| Project standards | Documents linked from the project's `CLAUDE.md` (process order, standard plan, previous output) |
| User preferences and past incidents for this work | Memory or notes searched by task terms (slides, workspace pages, teaching, email, etc.) |
| Output procedure | Skill matching the output type in the skill list |
| Tool status and remaining capacity | For generation tools, check whether they are running and whether remaining usage covers the task. If capacity may be insufficient, include an alternative tool |

## What to include in the briefing

| Item | What to write |
|---|---|
| Read first | Absolute paths to the standards, notes, and skills found above. Instruct the agent to read them before starting |
| Samples to show first | For repeated outputs (slides, pages, questions), instruct the agent to make only five or six varied samples first and stop |
| Steps to execute first | If recipients will follow a procedure (installation, adding files, verification queries), instruct the agent to run it once before writing the document. Report any step it could not run |
| Assigned stage and skill | Stage name from the procedure table and its skill name |
| User input | Paste verbatim. Do not summarize. For email threads or files, provide an identifier or path |
| Case ledger row | If a case ledger is used and a row exists, paste it verbatim |
| Established facts and prohibitions | User decisions in this conversation, actions the user prohibited, verified numbers and sources |
| Output location | Absolute paths for file outputs. If only text is needed, say so |
| Stop point | Produce up to "Output of this turn" in the owner file, then stop. Report check items instead of deciding them independently |
| What not to do | Do not perform actions under "Not done by this agent" (sending, publishing, signing, payment, deployment). Do not review your own work. If permission is denied, report it without trying another route |
| Report contents | Output paths or text, check items, case ledger changes (before and after), anything the agent decided and filled in because the owner file did not cover it, unfinished work and reasons |

## Report format

Start with `Owner: team-<role> · Stage: <stage from the procedure table>`, then present the output.
On the second line, distinguish who created it from what the main conversation checked. Example: `Created by: owner agent · Main conversation checked: output file exists, 2 rates checked against the rate card`. If you only relayed the output without checking it, say so.
At the end, separately list anything the agent decided and filled in because the owner file did not cover it. Use that list to improve the owner file.
