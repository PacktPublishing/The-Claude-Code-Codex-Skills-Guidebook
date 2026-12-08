---
name: plan
description: "Create a concise implementation plan, cross-review it with a fresh-context reviewer subagent when the work is hard to undo, and wait for user approval before starting. Use at the beginning of any non-trivial task to align on approach."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
---

# Plan Skill

1. **Analyze the request** - identify the goal, scope, and files to touch.
2. **Draft the plan** - at most 10 bullets. Attach to each one **a concrete command** that decides the step is done (`grep ...` returns 0 hits, `curl -sf ...` returns 200, and so on).
3. **Cross-review** - if the work is hard to undo, hand the draft to a reviewer subagent (see below).
4. **Present the plan** - the reviewed version plus a "Review changes" item.
5. **Wait for approval** - do not start implementation before approval.
6. **Execute after approval** - confirm completion with the checks defined in step 2.

## Configure before first use

| Item | What to fill in |
|---|---|
| Reviewer models | The two model aliases below (`fable`, `opus`) are examples from Claude Code. Replace them with the models you have: a strongest model for blind-spot review and a cheaper strong model for anchoring review. |
| Reviewer agent type | The example uses Claude Code's built-in `Plan` subagent. In other tools, use any subagent that starts with a clean context and does not inherit your project rules. |

## When to cross-review (trigger)

Review only when **the cost of undoing the work is high**:
- Deployment, migration, schema change, writes to external services (a notes app, email, a git push, and so on)
- Archiving, renaming, restructuring
- Creating a new project, skill, agent, or hook
- The user explicitly says "carefully / deeply / get it reviewed"

The number of files is not a trigger. If ten edited files can all be reverted, skip the review. If no trigger applies, skip step 3 and present the plan directly.

## Step 3 - Cross-review

**Pick the reviewer model by the kind of error you want to catch:**

| Error to catch | Model |
|---|---|
| **Blind spot** - a judgment you could not work out in the first place (architecture, schema design, contracts, business structure) | `fable` (strongest) |
| **Anchoring** - stuck in your own frame, missing constraints, unverified assumptions (deployment steps, file moves, external writes) | `opus` |

Much of the review's value comes not from the model tier but from **a fresh context**. If the judgment is routine, `opus` is enough at half the price and half the wait.

How to call:
```
Agent(subagent_type: "Plan", model: "fable" | "opus", run_in_background: false,
      prompt: "Cross-review the plan draft below. Do not modify code; review only.
               [full plan draft + task context + related file paths]
               Answer each of these four:
               1) Critical omissions - what breaks if this plan is followed
               2) Wrong assumptions - premises that need fact-checking
               3) Simpler alternatives - if any, with reasons
               4) Verification gaps - is each step's completion check measurable
               If there are none, say 'none'. Do not invent issues.")
```

> Why `subagent_type: "Plan"`: the Plan agent **does not inherit** CLAUDE.md or rules files, so it gets a clean context. General-purpose and custom agents inherit everything, so as reviewers they arrive over-instructed.

Handling review results:
- When presenting the plan, add a **"Review changes"** item stating in 1-3 lines what was pointed out and what you changed.
- You may decline a point, but **state the reason**. Never drop it silently.
- If the subagent fails or times out, say so and proceed without review. Do not hold the user up with retries.
