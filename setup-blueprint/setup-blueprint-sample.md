---
title: "Claude Code Setup Blueprint: Essay Scoring Assistant for Job Applications"
---

*A real consulting case, rebuilt with client-identifying details removed.* Company, people, internal folder names, and figures have been removed or generalized. Sections 1 to 6 are the design for people to read. Appendix A is a set of instructions you can hand to Claude Code as is to finish the setup.

| Item | Details |
|--|-------|
| Client | One staff member on a large Korean company's HR team |
| What we build | An assistant agent that scores essays in job applications |
| Output | Prep material that tells reviewers which applicants to read first (three bands: High, Needs review, Low) |
| Tool | Claude Code on the staff member's PC |
| How to use | Put this PDF in your working folder and tell Claude Code: "Run Appendix A of the blueprint, step by step." |

## 1. Current situation

| Area | Today | What it means for the design |
|---|-----|-----|
| Environment | An in-house container. No admin rights, so no new software, git included | We need rules that leave restore points without git |
| Who can help | Environment changes and reviews cannot be handed to other teams | Design only for what this person can do alone |
| Code | A working scoring program (the live copy) exists, and other features call it | Never edit the live copy; improve a separate working copy |
| Data | Application essays in Excel. A few hundred reviewer scores from the first half of the year (answer key) | Test on samples from the answer key; for the second half, compare after reviews finish |
| Model | The LLM is called through the company cloud. The default model is set in a config file outside the code | Confirm the model actually called from the first run's log |
| User | Works in Claude Code but finds it hard to see the whole structure at once | Report at every step and end each step with a yes/no check |

The biggest risk is not scoring skill. It is a problem in an early step quietly making later numbers false. If an essay that could not be split into questions is recorded as "no text, 0 points," the accuracy number stops measuring scoring at all. So this design settles the environment, the data, the goal, and the cost first, and tunes the scoring criteria after that.

## 2. Goal and completion criteria

The AI does not give final scores. For each item it attaches one of three bands instead of a score, so reviewers can choose where to spend their time. Existing score fields stay; a new band field is added.

| Band | Rule | What the reviewer does |
|---|-----|-----|
| High | AI score 4 to 5 | Check the quoted evidence sentence |
| Needs review | AI score 2 to 3, or the essay could not be split into questions | Read the original and decide |
| Low | AI score 0 to 1 | Check the quoted evidence sentence |

We define exactly one real failure: the AI puts an item in High, but the reviewer gives it 0 to 2. Putting a true 3 in High does not count, because the reviewer looks at it anyway. The numbers below are targets, not results.

| Completion criterion | How to check |
|--|-------|
| The live copy did not change | The md5 list of live files is identical before and after |
| Split failures under 5% | Failure count in the random sample run report |
| No failure is left as a 0 | Every split failure sits in the Needs review band |
| Real failures in High under 10% | Compare with reviewer scores after the second-half reviews |
| Cost stays within budget | Estimate total cost from per-call token logs on a small sample |

## 3. Recommended setup

| Component | Name | What it does | Why this one |
|---|---|-----|----|
| CLAUDE.md rules | Project rules | Live copy is read-only, back up before edits, report each step, no guessing | Every session starts from the same rules |
| Skill | `backup-snapshot` | Copies the working folder with a timestamp and adds one line to the change log | Leaves a restore point in place of git |
| Skill | `sample-check` | Draws a random sample from the answer key, scores it, and builds the band report | Measuring the same way every time makes results comparable |
| Subagent | `score-auditor` | Read-only. Finds items in High whose true score is 0 to 2, with evidence | A separate pair of eyes from the session that built the scoring |
| Hook | Live copy guard | Blocks any edit to the live path before it runs | The machine blocks it even if the rule is forgotten |
| MCP | None | Nothing | The company network blocks outside services, and Excel plus files are enough |

Fewer parts are better. Two skills, one subagent, and one hook cover the repeated work and the failure points of this job. Anything more is decided after the first sample check.

## 4. Workflow

| Step | What happens | Done when |
|---|-----|-----|
| 0 Prepare | Copy the live copy into the working folder and save the md5 list of the live copy | Backup folder and md5 list exist |
| 1 Split | Split each essay into its questions. Rules first, the LLM if rules fail | Failed essays carry a failure status |
| 2 Score | Score each item 0 to 5 with a quoted evidence sentence. Code checks the quote exists in the original | Every score has a quote found in the original |
| 3 Bands | Keep existing score fields, add the band field, build a per-applicant summary sheet | The summary sheet shows the bands |
| 4 Sample test | Draw a random sample from the answer key and record the seed | Band report and yes/no answer exist |
| 5 Full run | Run in batches and resume where it stopped. Pause after a small batch to check cost | Lists of finished and failed batches |
| 6 Follow-up check | After reviews finish, compare reviewer scores with the bands | Rate of real failures in High |

## 5. Safeguards

| Risk | Safeguard |
|--|-------|
| The live copy changes | The hook blocks edits to the live path; compare md5 lists before and after |
| No git, so nothing to roll back to | Before each edit, copy the working folder with date and time in the name; add one git log style line to a change log file |
| A shared file gets edited by accident | Before editing, search for everything else that reads the file; if shared, use a copy inside the working folder |
| Failures hide as zeros | Failures get their own status and go to Needs review |
| Scoring with an unintended model | Print the model name actually called in the first run's log |
| A long run stalls or breaks | Write each applicant's result immediately, stop with a stop file, set a per-applicant time limit, skip finished applicants on resume |
| Wrong cost estimate | Log tokens for every call and estimate from a sample of dozens, not one or two |

What this design leaves out is decided up front too: anything that needs another team's cooperation, documents that cannot be distributed, and sending applicant essays to outside services.

## 6. Run order and checks

| Order | Task | How to check |
|---|-----|-----|
| 1 | Hand Appendix A to Claude Code for setup | All three final yes/no questions are yes |
| 2 | Score a random sample with `sample-check` | Split failure rate in the report is under 5% |
| 3 | Audit the High band with `score-auditor` | List of failure cases with evidence |
| 4 | Run a small batch first and check cost | Cost per applicant times total applicants fits the budget |
| 5 | Full run | Zero failed batches, or a list of them |
| 6 | After reviews finish, run the follow-up check | Real failures in High under 10% |

## Appendix A. Setup instructions to paste into Claude Code

How to use: put this PDF in your working folder and tell Claude Code, "Run Appendix A of the blueprint, step by step." You can also copy the block below and paste it. Replace the folder names live and work with your real live-copy and working-copy folder names.

```text
Work through the steps below in order. At every step, report the commands
you ran and their results. The live folder "live" is read-only: never edit
it. Make all changes inside the working folder "work" only. If you cannot
confirm something, do not guess; report it as "not confirmed".

Step 0, backup. If the work folder exists, copy all of it next to itself
as "work.bak.DATE-TIME". If it does not exist, copy live to create work.
Save an md5 list of every file in live (md5sum or md5) to
.claude/live_md5_before.txt.

Step 1, rules file. Create CLAUDE.md at the project root with five rules.
First, never edit the live folder; edit only inside work. Second, before
editing any file, back up as in Step 0 and add one git log style line
(date, files changed, reason) to work/CHANGELOG.md. Third, never record a
failed step as 0 points; give it a failure status and send it to Needs
review. Fourth, never delete existing fields; add new fields instead.
Fifth, report the commands and results of every step, and end with one
line saying whether it is safe to move to the next step.

Step 2, live copy guard hook. Create .claude/hooks/block_live_edit.py. It
reads JSON from standard input. If tool_input.file_path is inside the live
folder, print "The live copy cannot be edited" to standard error and exit
with code 2. Otherwise exit with code 0. In .claude/settings.json, add a
PreToolUse entry under hooks with matcher "Edit|Write" and command
"python3 .claude/hooks/block_live_edit.py".

Step 3, backup skill. Create .claude/skills/backup-snapshot/SKILL.md. In
the frontmatter, set name to backup-snapshot and description to "Before
editing files, copy the work folder with a timestamp and add one line to
CHANGELOG.md." In the body, write the copy command from Step 0 and the
one-line CHANGELOG.md format.

Step 4, sample check skill. Create .claude/skills/sample-check/SKILL.md
with description "Draw a random sample from the answer key, score it, and
build the band report." Write these steps in the body. Exclude applicants
whose answer-key score is 0 on every item; treat them as data left out of
the review. Pick a seed, record it, and draw the sample at random. Run the
scoring in work. Fill a results table with: sample size, number and rate
of split failures, count per band, number of items in High whose true
score is 0 to 2, number of calls, and total input and output tokens. End
with a one-line answer to "Are split failures under 5%?"

Step 5, audit subagent. Create .claude/agents/score-auditor.md. In the
frontmatter, set name to score-auditor, description to "Find items scored
High whose answer-key score is 0 to 2 and report them with their evidence
sentences. Do not edit files.", and tools to Read, Grep, Glob. In the
body, ask for a table with, for each case: row number in the results
table, item, AI score, answer-key score, and the quoted evidence sentence.
Never include applicant names or application numbers in the table.

Step 6, verify. Rebuild the md5 list of live, compare it with
.claude/live_md5_before.txt, and report the number of differences. Test
the hook by running it directly: pipe one line of JSON whose
tool_input.file_path is any file path inside live into the hook script,
and check that the exit code is 2. Do not test by actually editing a live
file. Finally, list the contents of .claude/skills and .claude/agents. If
the new hook does not seem to take effect in Claude Code, tell me to
restart Claude Code.

Step 7, verdict. Answer each question yes or no. Is the md5 difference
count for the live copy 0? Did the hook test exit with code 2? Do two
skills and one subagent appear in the lists? Write "Setup complete" only
if all three are yes.
```

## Appendix B. Next steps

| When | Task |
|--|-------|
| Right after setup | Run the first sample check with `sample-check` and share the report with your consultant |
| After the sample passes | Run a small batch to check cost; if it fits the budget, run everything |
| After reviews finish | Compare reviewer scores with the bands. If real failures in High are under 10%, trust the High band |
| Open item | Split Needs review by cause (score is borderline, evidence could not be confirmed) to cut what reviewers must read |

To use this with Codex, put the CLAUDE.md content in AGENTS.md and reuse the same SKILL.md files. The hook step is written for Claude Code, so skip it in Codex.

<p class="copy">© 2026 BuildnWrite. All rights reserved.</p>
