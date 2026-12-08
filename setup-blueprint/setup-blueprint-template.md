---
title: "Claude Code Setup Blueprint: (job name)"
---

A Claude Code setup designed for (client name) after hearing about their current situation. Sections 1 to 6 are the design for people to read. Appendix A is a set of instructions you can hand to Claude Code as is to finish the setup.

| Item | Details |
|--|-------|
| Client | (type of organization and role, one line) |
| What we build | (name of the agent or automation, one line) |
| Output | (what this setup produces every time it runs) |
| Tool | (Claude Code or Codex, and where it runs) |
| How to use | Put this PDF in your working folder and tell Claude Code: "Run Appendix A of the blueprint, step by step." |

## 1. Current situation

| Area | Today | What it means for the design |
|---|-----|-----|
| Environment | (where it runs, what can be installed) | (what the design decides because of this) |
| Who can help | (what this person can do alone, what needs others) | (fill in) |
| Code and files | (existing code; folders and files that must not change) | (fill in) |
| Data | (input format; is there an answer key or reference data) | (fill in) |
| Model and cost | (model and how it is called; budget and deadline) | (fill in) |
| User | (Claude Code experience, way of working) | (fill in) |

(One paragraph on the biggest risk: what failure would make later numbers or results untrustworthy, and therefore what gets settled first.)

## 2. Goal and completion criteria

(One paragraph on the final goal. Say what this setup will not do, too.)

| Completion criterion | How to check |
|--|-------|
| (criterion 1) | (something you can see: a command, a file, a number) |
| (criterion 2) | (fill in) |
| (criterion 3) | (fill in) |

## 3. Recommended setup

| Component | Name | What it does | Why this one |
|---|---|-----|----|
| CLAUDE.md rules | Project rules | (summary of rules every session follows) | (fill in) |
| Skill | (skill name) | (one repeated task) | (fill in) |
| Subagent | (agent name) | (work that needs a separate pair of eyes) | (fill in) |
| Hook | (hook name) | (what the machine blocks or does automatically) | (fill in) |
| MCP | (service to connect, or none) | (fill in) | (fill in) |

(One paragraph on why the setup is this size, and when anything more will be decided.)

## 4. Workflow

| Step | What happens | Done when |
|---|-----|-----|
| 0 Prepare | (backup, record the starting state) | (fill in) |
| 1 (step name) | (fill in) | (fill in) |
| 2 (step name) | (fill in) | (fill in) |
| 3 (step name) | (fill in) | (fill in) |

## 5. Safeguards

| Risk | Safeguard |
|--|-------|
| (protected files change) | (hook, before-and-after comparison) |
| (nothing to roll back to) | (backup rule, change log) |
| (failures stay hidden) | (failure status, send to human review) |

(One paragraph on what this design leaves out.)

## 6. Run order and checks

| Order | Task | How to check |
|---|-----|-----|
| 1 | Hand Appendix A to Claude Code for setup | All final yes/no questions are yes |
| 2 | (first run) | (fill in) |
| 3 | (audit) | (fill in) |

## Appendix A. Setup instructions to paste into Claude Code

How to use: put this PDF in your working folder and tell Claude Code, "Run Appendix A of the blueprint, step by step." You can also copy the block below and paste it.

```text
Work through the steps below in order. At every step, report the commands
you ran and their results. (protected folder) is read-only: never edit it.
If you cannot confirm something, do not guess; report it as "not confirmed".

Step 0, backup. (how to copy the working folder with date and time in the
name, and how to record the current state of the protected folder)

Step 1, rules file. Create CLAUDE.md at the project root with these rules.
(list the rules as sentences: first, second, ...)

Step 2, hook. (hook script path, the condition to block, the exit code, and
the event, matcher, and command in settings.json)

Step 3, skill. (skill folder path, name and description in the frontmatter,
steps and results table in the body, final yes/no question)

Step 4, subagent. (agent file path, name, description, and tools in the
frontmatter, report format for the body)

Step 5, verify. (compare the protected folder, test the hook by running it
directly, list skills and agents. Never test by actually editing a
protected file.)

Step 6, verdict. (two or three yes/no questions. Write "Setup complete" only
if all are yes.)
```

## Appendix B. Next steps

| When | Task |
|--|-------|
| Right after setup | (first run and the result to share) |
| (next point in time) | (fill in) |
| Open item | (what this design postponed) |

<p class="copy">© 2026 BuildnWrite. All rights reserved.</p>
