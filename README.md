# Author's Skill Pack

Companion to *The Claude Code & Codex Skills Guidebook* by Jay Jung Lim (BuildnWrite).

The book describes the author's own skills, most of them with "No public repository. Use the structure below to build your own." This pack is those skills, cleaned up so you can install them directly: translated to English, stripped of the author's private paths, accounts, and clients, with every environment-specific value turned into a `Configure before first use` table inside each skill. It also includes twelve of the author's Claude Code subagents, six of which form a one-person business operations team.

Every `SKILL.md` uses only the four frontmatter fields both tools accept (`name`, `description`, `license`, `metadata`), as described in chapter 00-6 of the book, so the same folder works in Claude Code and Codex.

## What's inside

### Skills (20)

| Skill | Book chapter | What it does |
|---|---|---|
| `yc-office-hours` | 01-05 | Tests a business decision with forcing questions and saves a mentoring note |
| `research` | 01-06 | Researches a topic and lands it in one repository as a cited document |
| `flow-map` | 01-07 | Draws business and content flows as HTML diagrams and keeps dated versions |
| `meeting-agenda` | 01-08 | Builds a 1-2 page agenda with decisions and next actions visible at a glance |
| `blog-post` | 02-04 | Takes one approved topic from material collection to deployment verification |
| `blog-topic-judge` | 02-05 | Judges whether a topic should become a post on a fixed-purpose blog |
| `technical-writer` | 02-06 | Writing steps and quality checks per document type |
| `card-news` | 02-08 | Turns one content JSON file into card news PNGs readable on a phone |
| `apps-script-collector` | 03-05 | Builds a Google Sheets + Apps Script collector that records prices daily |
| `architecture-drawio-diagram` | 04-05 | Draws architecture diagrams with big logos in code; exports draw.io and PNG |
| `lecture-slide-make` | 04-06 | Builds an editable lecture pptx from one content JSON file |
| `n8n-route` | 05-04 | Makes you fix the target n8n instance first and routes to its tools |
| `n8n-workflow-builder` | 05-05 | Guides reliable n8n workflow design with failure paths |
| `n8n-debugger` | 05-06 | Diagnoses failed n8n workflows in a set order |
| `gmail-search` | 06-02 | Searches Gmail in four directions: received, sent, attachments, links |
| `email-draft` | 06-03 | Creates a Gmail draft with your signature from a Markdown body |
| `add-launchd-job` | 06-04 | Creates a macOS launchd job: design, lint, deploy, verify the real run |
| `new-project` | 06-05 | Suggests names, checks conflicts, creates the folder and git repository |
| `plan` | 07-03 | Writes a short plan, cross-reviews it, and waits for approval |
| `call-team` | (pack only) | Picks the right owner on the one-person business team, writes the briefing, and launches that subagent; stops at human-only actions and resumes the same agent when you answer |

### Claude Code subagents (12)

Six review and task agents, plus the six owners of the one-person business team below.

| Agent | What it does |
|---|---|
| `blog-post-reviewer` | Reviews a blog post before publishing with a fresh context (pairs with `blog-post`) |
| `lecture-reviewer` | Reviews a pptx/PDF lecture deck with a fresh context (pairs with `lecture-slide-make`) |
| `notion-editor` | Multi-section Notion editing with surgical, batched updates and no destructive calls |
| `research-writer` | Captures knowledge met during other work into your research repository (pairs with `research`) |
| `security-incident-responder` | Triages suspected supply chain attacks: primary sources, local IoC scan, recommendations |
| `web-crawling-specialist` | Designs and runs scrapers with pagination, rate limits, and structured output |

The agents are Claude Code subagents (`~/.claude/agents/`). Codex has no equivalent subagent file format that this pack has verified; Codex users can read an agent file as a role prompt and paste it into a session.

### Other files

- `install.sh` - installer (see below)
- `LICENSE` - personal and internal use license for the skill and agent files
- `THIRD_PARTY_NOTICES` - license notice for the part of `yc-office-hours` adapted from gstack (MIT)

## One-person business team

Six subagents that let a solo business owner hand work to "owners": sales, marketing, content, consulting, experiments, and internal development. Each owner file states its role, input, a stage-by-stage procedure table, the output of one turn, what it hands to the next owner, decision criteria, and what it never does. The "follow" column of each procedure table points to skills in this pack. Sending, publishing, signing, paying, deploying, and final decisions stay with you; owners stop at drafts.

Use the `call-team` skill to call them ("give this to sales", "have marketing do it"); it picks the owner, fills in the briefing, and launches it. You can also call a subagent such as `team-sales` directly. (The Korean edition adds a seventh owner for Korean sole-proprietor tax work; it is not included here.)

| Owner | When to call | What it produces |
|---|---|---|
| `team-sales` | An inquiry arrives; checking quotes, contracts, delivery | Assessment report, first-reply draft (5-part structure), consultation agenda, quote or contract review notes, one-screen case status |
| `team-marketing` | Start of the week; a topic comes up; a closed case could become a case study | This week's top 3 tasks, blog draft, short-post rewrites, UTM links, relationship-management suggestions |
| `team-content` | Lecture or consulting material is needed | Course structure, slide deck, diagrams, card news, guides, review results |
| `team-consulting` | Before and after sessions; a client sends results | Session prep and notes, feedback reply draft, pilot build, final report |
| `team-analyst` | Before changing something; comparing tools; start of month | Experiment cards, measurement schedule specs, verdict checks, retrospectives, tool comparison results |
| `team-dev` | Changing internal automation, the website, or the ops database | Changes and commits, completion-check results, a way to see it, list of items needing approval |

### Configure before first use

| Item | What to fill in |
|---|---|
| Case ledger `<YOUR_CASE_LEDGER>` | Optional. A sheet where one row is one commitment with an outside party; owners record handoffs there. Column examples are in `team-sales` |
| Sales | Rate card, service page, quote template, company intro PDF, pre-contract folder |
| Marketing | Channels and where their numbers live, contacts sheet, UTM rules, signature keyword, style rules |
| Content | Course folder, standard course outline, design system (colors, fonts, copyright), research repository |
| Consulting | Case folders, final report template, testimonials file |
| Analyst | Experiment card folder and template, metric layer definitions, scheduling tool |
| Dev | Repositories and their architecture docs, per-repository reviewer agents |

Each owner file starts with the same kind of table. Replace the `<YOUR_...>` placeholders with yours.

### Example requests

```text
Give this to sales: draft a first reply to the inquiry below, with three consultation slots.
```

```text
Have marketing do it: look at last week's channel numbers, propose this week's top 3 tasks, and judge the first topic.
```

```text
Ask dev: add a daily scheduled job that backs up the ops database, with the completion check written first.
```

## Install

Requirements: macOS or Linux, bash.

```bash
unzip authors-skill-pack.zip -d authors-skill-pack
cd authors-skill-pack
bash install.sh --dry-run   # see what will happen
bash install.sh
```

What `install.sh` does:

1. Copies each folder in `skills/` to `~/.claude/skills/<name>`. If a folder with that name already exists, it is skipped and left untouched.
2. Creates a link `~/.agents/skills/<name>` -> `~/.claude/skills/<name>` so Codex reads the same folder (chapter 00-7 of the book). If the copy was skipped, or the link path already exists, the link is skipped.
3. Copies each file in `agents/` to `~/.claude/agents/<name>.md`, skipping files that already exist.

Nothing is overwritten or deleted. Restart Claude Code or Codex afterward.

**Name collisions.** `plan` and `research` are common skill names. If you already have skills with those names, the installer skips them; rename your copy of this pack's folder (and its `name:` line) before installing if you want both.

## Uninstall

Remove only what you installed from this pack. For each skill name:

```bash
rm ~/.agents/skills/<name>          # the link only
rm -r ~/.claude/skills/<name>       # the copied folder
rm ~/.claude/agents/<agent>.md      # an agent file
```

## Configure each skill

Each `SKILL.md` starts with a `Configure before first use` table. The main items:

| Skill | What you must set up | External tools |
|---|---|---|
| `yc-office-hours` | Your decision criteria (minimum effective rate, monthly hour cap, platform share), optional principles file, rate card, notes folder | Optional: Codex CLI for the second opinion |
| `research` | `HUB` research repository path, `field` values; optional knowledge index, diagram renderer, sync command | Web search; optional deep research skill |
| `flow-map` | Work folder; copy `assets/skin.css` to `framework/skin.css`; optional data command | Python 3 |
| `meeting-agenda` | Nothing required; drop the punctuation rule if you do not want it | Optional docx skill |
| `blog-post` | Your blog repository and the scripts it calls: gate check, image shrink, cover render, diagram render, preview, build, deploy, indexing, review agent | Your site toolchain, headless Chrome |
| `blog-topic-judge` | Blog purpose, reader persona, products, CTA destinations, signal command, search tools, UTM scheme | Keyword volume tool, search console |
| `technical-writer` | Research notes folder; your channel style rules | - |
| `card-news` | Chrome path if not auto-detected, fonts, colors | Chrome / Chromium / Edge |
| `apps-script-collector` | Symbols (`EXCHANGE:TICKER`), collection time, sheet time zone, holidays | Google Sheets |
| `architecture-drawio-diagram` | Logo PNGs (none are shipped) | draw.io desktop, Python 3, Pillow |
| `lecture-slide-make` | Theme, font, copyright line | Python 3, python-pptx, Pillow, LibreOffice |
| `n8n-route` | Your instance mapping table (names, endpoints, credential locations), error workflow | n8n-mcp server(s) |
| `n8n-workflow-builder` | - | - |
| `n8n-debugger` | - | - |
| `gmail-search` | Authenticated gws CLI, download folder | Google Workspace CLI (`gws`) |
| `email-draft` | Fallback signature in `scripts/gmail_draft.py`, templates, optional voice profile | Google Workspace CLI (`gws`), Python 3 |
| `add-launchd-job` | Your label prefix (`--label-prefix` or `LAUNCHD_LABEL_PREFIX`), optional job inventory | macOS, Python 3, `uv` for Python jobs |
| `new-project` | Your workspace folder | git, optional GitHub CLI |
| `plan` | Reviewer models and reviewer agent type | Claude Code subagents |
| `call-team` | Each owner's configuration table; optional case ledger | Claude Code subagents |

To check that a skill works, run its completion check (most skills have a "Completion check" or "Verify" section). Self-tests that ship with the pack:

```bash
zsh ~/.claude/skills/add-launchd-job/tests/run.sh                          # preflight regression tests
python3 ~/.claude/skills/card-news/build.py ~/.claude/skills/card-news/content.example.json   # writes 6 PNGs to ~/Desktop/card-news-example
python3 ~/.claude/skills/lecture-slide-make/scripts/build_deck.py <copy of examples/lecture-sample.json> out.pptx
```

## Notes on what changed from the author's originals

- Paths, accounts, IDs, client names, internal rule files, and the author's own machines were removed. Where a step depended on one of the author's private scripts, the step is either removed or turned into a `Configure` item that tells you what your own command must do. No new features were added; the small code changes needed to make the files portable are listed below.
- `add-launchd-job`: the schedule-collision check compares against your local `~/Library/LaunchAgents` only (the original also checked a second machine over ssh and an inventory file), the environment-convention check (P7) that relied on a separate private lint was removed, the label prefix is now a setting, and the P6 message no longer crashes on jobs scheduled without an hour.
- `flow-map`: the gallery script now ships inside the skill and reads `./framework/diagrams` from the folder you run it in.
- `apps-script-collector`: `SYMBOLS` entries now carry the exchange prefix (`KRX:005930`), so any `GOOGLEFINANCE` market works.
- `email-draft`: the engine (`scripts/gmail_draft.py`) and its templates ship inside the skill; the fallback signature is placeholder text you must edit.
- `n8n-route`: the smoke-test runner script and the reviewer agent it used are not included; the build pipeline names what such a runner must check.
- `lecture-reviewer`: only the pptx/PDF deck mode is included.

## License

You may install, use, and modify the skills and agents for your own work and inside your own organization. Redistributing, reselling, or publishing the files is not allowed (see `LICENSE`). `yc-office-hours` includes material adapted from gstack and keeps the MIT License for that material (see `THIRD_PARTY_NOTICES`).

This README and the pack as sold: © 2026 BuildnWrite. All rights reserved.
