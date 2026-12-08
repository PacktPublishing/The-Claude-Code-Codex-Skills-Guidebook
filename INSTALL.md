---
title: "Author's Skill Pack: Installation Guide"
subtitle: "Companion to The Claude Code & Codex Skills Guidebook"
---

**What to do, in short**

1. Check that Claude Code (and Codex, if you use it) runs: `claude --version`, `codex --version`.
2. Unzip the pack, open a terminal in that folder, and run `bash install.sh --dry-run` to see what will happen.
3. Run `bash install.sh`. It copies 20 skills and 12 agents and never overwrites anything you already have.
4. Restart Claude Code and Codex, then fill in the "Configure before first use" table at the top of each skill you plan to use.

On Windows, run these steps inside WSL (section 6). The rest of this guide explains each step, how to check the result, and what to do when something is skipped.

## 1. What is in the pack

| Folder or file | Contents |
|---|---|
| `skills/` | 20 skills. Each folder holds a `SKILL.md` and, for some skills, scripts and templates |
| `agents/` | 12 Claude Code subagents: the six-owner operations team (`team-*`) and six review and task agents |
| `install.sh` | The installer described in this guide |
| `README.md` | What each skill and agent does, and its settings |
| `LICENSE`, `THIRD_PARTY_NOTICES` | Terms of use, and the notice for the part adapted from gstack (MIT) |
| `INSTALL.pdf`, `INSTALL.md` | This guide |
| `setup-blueprint/` | Claude Code Setup Blueprint: a blank template and a worked sample (Markdown and PDF) |
| `checklist/` | The 10-minute checklist for sharing one SKILL.md across Claude Code and Codex (PDF) |

The skills use only the four frontmatter fields that both tools accept (`name`, `description`, `license`, `metadata`), so one folder works in Claude Code and Codex.

## 2. Before you start

| Check | Command | What you should see |
|---|---|---|
| Claude Code is installed | `claude --version` | One line with a version number followed by `(Claude Code)` |
| Codex is installed (optional) | `codex --version` | One line with `codex-cli` followed by a version number |
| You are on macOS, Linux, or WSL | `bash --version` | Any bash. The installer is tested with bash 3.2, the version macOS ships |

If neither tool is installed, follow the book's chapter "Getting started with Claude Code and Codex" first. You need only one of the two tools. Without Codex, the installer still creates the Codex links; they do no harm.

## 3. Install

Unzip the pack into its own folder and run the installer from that folder. The zip file name may differ depending on where you downloaded it; use the name of the file you have.

```bash
unzip authors-skill-pack-packt.zip -d authors-skill-pack
cd authors-skill-pack
bash install.sh --dry-run
```

The dry run prints every copy and link it would make and changes nothing. It ends like this:

```text
Skills: 20 copied, 0 skipped. Codex links: 20 created, 0 skipped.
Agents: 12 copied, 0 skipped.
(dry run - run without --dry-run to install)
```

If a line says `skip`, a skill or agent with that name already exists on your computer. See section 8 before you continue. When the dry run looks right, install:

```bash
bash install.sh
```

The installer does three things:

1. Copies each folder in `skills/` to `~/.claude/skills/<name>`.
2. Creates a link `~/.agents/skills/<name>` that points to that copy, so Codex reads the same folder. This is the one-folder setup from the book's chapter "One folder for both tools."
3. Copies each file in `agents/` to `~/.claude/agents/<name>.md`.

Nothing is overwritten or deleted. Restart Claude Code and Codex afterward so they load the new skills.

## 4. Check the installation

Run these three commands in the terminal.

```bash
ls ~/.claude/skills        # the 20 skill names appear among your skills
ls -l ~/.agents/skills     # each pack skill shows an arrow to ~/.claude/skills/<name>
ls ~/.claude/agents        # the 12 agent files appear, such as team-sales.md
```

Then check inside each tool.

| Tool | What to do | Expected result |
|---|---|---|
| Claude Code | Type `/` and start typing a skill name, such as `/yc-office-hours` | The skill appears in the list |
| Claude Code | Type `/agents` | The pack's agents, such as `team-sales`, appear in the list |
| Codex | Type `/skills`, or type `$` and a skill name, such as `$yc-office-hours` | The skill appears in the list |

If a skill is missing in Codex but present in Claude Code, the link is usually missing or broken. Section 8 shows how to check it.

## 5. Configure before first use

Each `SKILL.md` and each `team-*` agent starts with a table named "Configure before first use." Placeholders look like `<YOUR_...>`. Replace them with your own paths, accounts, and rules before you rely on the skill. You only need to configure the skills you will use.

| Skill | What you must set up | External tools |
|---|---|---|
| `yc-office-hours` | Your decision criteria, optional principles file, rate card, notes folder | Optional: Codex CLI for a second opinion |
| `research` | Research repository path, `field` values | Web search |
| `flow-map` | Work folder; copy `assets/skin.css` to `framework/skin.css` | Python 3 |
| `meeting-agenda` | Nothing required | Optional docx skill |
| `blog-post` | Your blog repository and the scripts it calls | Your site toolchain, headless Chrome |
| `blog-topic-judge` | Blog purpose, reader persona, products, CTA destinations | Keyword volume tool, search console |
| `technical-writer` | Research notes folder; your style rules | None |
| `card-news` | Chrome path if not detected, fonts, colors | Chrome, Chromium, or Edge |
| `apps-script-collector` | Symbols (`EXCHANGE:TICKER`), collection time, time zone | Google Sheets |
| `architecture-drawio-diagram` | Logo PNGs (none are shipped) | draw.io desktop, Python 3, Pillow |
| `lecture-slide-make` | Theme, font, copyright line | Python 3, python-pptx, Pillow, LibreOffice |
| `n8n-route` | Your instance table, error workflow | n8n-mcp server |
| `n8n-workflow-builder`, `n8n-debugger` | Nothing required | n8n |
| `gmail-search` | Authenticated `gws` CLI, download folder | Google Workspace CLI |
| `email-draft` | Fallback signature, templates | Google Workspace CLI, Python 3 |
| `add-launchd-job` | Your label prefix | macOS, Python 3 |
| `new-project` | Your workspace folder | git, optional GitHub CLI |
| `plan` | Reviewer models and reviewer agent type | Claude Code subagents |
| `call-team` | Each owner's configuration table | Claude Code subagents |

`README.md` lists the same settings in more detail, with the self-tests that ship with some skills.

## 6. Windows

The installer is a bash script, and the book's reference environment for Windows is WSL2.

**Recommended: use WSL.** Open your WSL terminal (for example Ubuntu), unzip the pack there, and follow sections 3 and 4 unchanged. Install the skills in the same environment where you run Claude Code or Codex. WSL has its own home folder, separate from your Windows user folder, so skills installed in WSL are not visible to tools started outside WSL, and the reverse.

**If you run the tools outside WSL,** copy the files by hand instead of running `install.sh`. The author has not tested this path.

1. Find the folder your tool reads personal skills from. In Claude Code it is `.claude\skills` in your home folder; check the current Claude Code and Codex documentation if your setup differs.
2. Copy each folder from `skills\` into `.claude\skills\`. Skip any name that already exists.
3. Copy each file from `agents\` into `.claude\agents\`.
4. For Codex, copy the same skill folders into `.agents\skills\` in your home folder. A copy works where a link is not available; remember to update both copies when you edit a skill.

## 7. Using the agents in Codex

The 12 agents are Claude Code subagent files. Codex uses its own subagent format (TOML files in `.codex/agents/`, compared in the book's chapter "What is an agent and where do skills fit"), and this pack has not been tested as Codex subagents.

To use an agent's role in Codex, open its file in `agents/`, copy the text below the frontmatter, and paste it at the start of a Codex session with your request. For example, paste `team-sales.md` and then write: "Draft a first reply to the inquiry below." The skills themselves work in Codex without this step.

The `call-team` skill launches team owners as Claude Code subagents, so it works in Claude Code only.

## 8. Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `skip plan: ... already exists` (or `research`, or another name) | You already have a skill with that name. The installer leaves yours untouched and also skips the Codex link | Keep yours, or install both: rename the pack's folder (for example `skills/plan` to `skills/plan-pack`), change the `name:` line in its `SKILL.md` to match, then run `bash install.sh` again |
| A second run says `0 copied, 20 skipped` | Everything is already installed | Nothing to do. To reinstall one skill, remove it (section 9) and run the installer again |
| `skip link <name>: ... already exists` | A file or link with that name is already in `~/.agents/skills` | Run `ls -l ~/.agents/skills/<name>`. If it points elsewhere, decide which copy Codex should read |
| The skill works in Claude Code but not in Codex | The link is missing or broken | Run `ls -l ~/.agents/skills/<name>`. The arrow should point to `~/.claude/skills/<name>` |
| A new skill does not appear | The tool was running during installation | Restart Claude Code or Codex |
| `unknown option` | A misspelled option | The installer accepts only `--dry-run` and `--help` |
| A skill fails on first use | Its settings are still placeholders | Fill in its "Configure before first use" table (section 5) |

## 9. Uninstall

Remove only what you installed from this pack. For each skill or agent name:

```bash
rm ~/.agents/skills/<name>          # the Codex link only
rm -r ~/.claude/skills/<name>       # the copied skill folder
rm ~/.claude/agents/<agent>.md      # an agent file
```

Removing the link leaves the skill in Claude Code. Removing the folder removes it from both tools.

## 10. Terms of use

You may install, use, and modify the skills and agents for your own work and inside your own organization. Redistributing, reselling, or publishing the files is not allowed (see `LICENSE`). `yc-office-hours` includes material adapted from gstack and keeps the MIT License for that material (see `THIRD_PARTY_NOTICES`).

Tested on macOS with bash 3.2: dry run, installation, a second run, and a name collision, in a clean home folder (October 2026).

© 2026 BuildnWrite. All rights reserved.
