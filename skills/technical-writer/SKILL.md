---
name: technical-writer
description: "Use when writing or polishing any document: tech research notes, LinkedIn/Threads posts, API docs, how-to guides, runbooks, README, or release notes. Covers the full pipeline from research structuring to social media drafting. NOT for uploading to Google Docs (use a separate publishing skill)."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
---

# Technical Writer

Write concise, audience-aware documents with a repeatable workflow and explicit quality checks.

## Configure before first use

| Item | What to fill in |
|---|---|
| `<RESEARCH_REPO>` | Where tech research notes are saved (a repository or notes folder with a `researches/` folder). |
| Channel style rules | If you keep a style guide for your social channels (hashtags, tone), it overrides the defaults in the LinkedIn and Threads playbooks below. |

## Workflow

1. Identify audience, use case, and success criteria.
2. Confirm document type and output format.
3. Build a minimal outline before drafting.
4. Draft in short sections with concrete examples.
5. Validate correctness, completeness, and actionability.
6. Edit for scannability and maintainability.

---

## Document Type Playbooks

### Tech Research Note

A document that saves findings from a conversation or investigation into `<RESEARCH_REPO>`.

1. **One-line summary**: the key insight in one sentence, phrased as a claim: "X is Y".
2. **Key data**: measured values only. No estimates or placeholders. State the source and measurement date.
3. **Insights**: why it matters and what it implies, in terms a non-specialist can follow.
4. **Post drafts**: one LinkedIn version and one Threads version (see the social playbooks below).
5. **Sources**: include every URL.

File name: `YYYY-MM-DD-topic-keywords.md`, saved in `researches/`.
Frontmatter: `title`, `date`, `status` (draft -> ready -> published), `tags`, `published_to`.

### LinkedIn Post

> **Routing**: when repurposing a thread you already published, choose the material by measured metrics (views) and use only pieces that contain real experience. The playbook below is for general cases where the material is already chosen. If your channel style guide differs on hashtags (for example, it uses none on LinkedIn), follow the style guide.

Goal: show expertise and share an insight, in an educator-creator tone.

1. **Hook (1-2 lines)**: open with a surprising or counterintuitive fact that stops the scroll.
   - Good: "n8n has 200 million Docker pulls. So why don't the YouTube videos get views?"
   - Bad: "Today, let's learn about n8n."
2. **Body (5-8 lines)**: data -> interpretation -> implication. Short sentences, use line breaks.
3. **Close (1-2 lines)**: a question or an invitation to share opinions. Avoid direct CTAs.
4. **Hashtags**: 3-5, on the last line.

Constraints:
- Under 1,300 characters in total
- Minimal emoji (keep the professional tone)
- A conversational tone is allowed instead of formal prose

### Threads Post

Goal: share an insight casually, in a format that reads fast.

1. **Hook (1 line)**: short and strong. Spark curiosity.
2. **Body (2-4 lines)**: key points only. Numbers and comparisons work well.
3. **Close**: a one-line opinion or question.

Constraints:
- Under 500 characters
- 1-2 hashtags
- More casual than LinkedIn

### API Documentation

1. Describe purpose and scope in one short paragraph.
2. List authentication and prerequisites first.
3. Document request and response schemas with examples.
4. Include error cases, status codes, and retries.
5. Add a quick-start cURL example.

### How-To Guide

1. Start with goal and prerequisites.
2. Present ordered steps with expected outputs.
3. Add verification and rollback sections.
4. Include common failure modes and fixes.

### Runbook

1. Define trigger conditions and severity levels.
2. Provide triage checklist and decision points.
3. Include mitigation steps with stop conditions.
4. End with recovery validation and escalation path.

### README / Onboarding

1. State what the project does and who it is for.
2. Provide local setup and first successful command.
3. Summarize architecture and key directories.
4. Add development workflow and troubleshooting.

---

## Writing Rules

1. Prefer active voice and direct verbs.
2. Keep paragraphs short and section headings explicit.
3. Use consistent terms; avoid synonym drift for key concepts.
4. Show one realistic example per critical step.
5. State assumptions and environment requirements clearly.
6. Prefer plain words over jargon and needless foreign or formal terms.

## Audience Guide

| Audience | Tone | Jargon level | Example phrasing |
|------|-----|-------------|----------|
| Developers | Concise, precise | Use freely | "200M Docker pulls" |
| Non-developers (learners) | Friendly, use analogies | Explain terms | "Installed 200 million times - Netflix-level popularity" |
| Social media readers | Conversational, curiosity-driven | Minimal | "But is it really that widely used?" |

## Quality Gate

Before finalizing, verify:

1. **Accuracy**: can the data, numbers, and URLs be verified?
2. **Completeness**: is any context or source missing?
3. **Clarity**: can the target reader understand it without searching elsewhere?
4. **Structure**: is it easy to scan (headings, lists, tables)?
5. **Actionability**: after reading, is "so what do I do now?" clear?
