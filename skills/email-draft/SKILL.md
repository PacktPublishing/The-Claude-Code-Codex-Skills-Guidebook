---
name: email-draft
description: "Creates a Gmail draft, or sends immediately, with the user's default signature attached automatically. Use when an email, a reply draft, or an inquiry draft is needed. Works with just a recipient, subject, and Markdown body. Uses the Google Workspace gws CLI."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
  argument-hint: "[--to address] [--subject subject] [--body-file path | --body \"...\" | --body-stdin] [--cc] [--bcc] [--reply-to] [--html-body] [--no-markdown] [--no-signature] [--send]"
---

# email-draft

Creates a draft or sends immediately through the Gmail API (via the gws CLI). Unlike the web composer, the API does not insert your signature, so this skill looks up the default signature from `sendAs` and appends it to the body.

**If the sendAs signature is empty or the lookup fails, a fixed fallback signature is appended.** In the HTML part it is small gray text (`color:#888888; font-size:12px`); in the plain-text part it is the same lines. It goes after the last line of the body with one blank line in between. The text lives in `FALLBACK_SIGNATURE_LINES` in `scripts/gmail_draft.py`. A signature set in Gmail settings takes priority. Which signature was used is printed to stderr in one line.

## Configure before first use

| Item | What to do |
|---|---|
| `gws` CLI | Install the Google Workspace CLI and authenticate the account you send from. |
| Fallback signature | Edit `FALLBACK_SIGNATURE_LINES` in `scripts/gmail_draft.py` (placeholders ship in the file), or set a signature in Gmail settings. |
| Templates | Shared templates live in `templates/email_draft_templates.json`. Add your own recurring types there. |
| Voice profile | Optional. If you write `references/voice.md` (your greetings, sentence endings, closings, words you never use), read it before writing every body. |

## Engine

`scripts/gmail_draft.py` holds the actual logic (Python standard library only). This skill is a thin wrapper.

## How to call

```bash
E=~/.claude/skills/email-draft/scripts/gmail_draft.py

# Body from a file (Markdown converted automatically)
python3 $E --to <address> --subject "<subject>" --body-file <body.md>

# Shared template
python3 $E --to <address> --template proposal-reply \
  --var recipient_name="Alex" \
  --var proposal_topic="n8n course production proposal" \
  --var review_comment="The direction fits, but the scope needs adjusting." \
  --var decision_status="Can proceed with conditions" \
  --var next_step="Rework scope and deliverables, then discuss again" \
  --var timeline="First pass this week"

# HTML body (inline styles, highlights) - not --no-markdown!
python3 $E --to <address> --subject "<subject>" --body-file <body.html> --html-body

# CC/BCC/Reply-To
python3 $E --to a@x.com --cc b@x.com --bcc c@x.com --reply-to d@x.com \
  --subject "..." --body-file body.md

# Threaded reply to an existing message (threadId, In-Reply-To, References, and reply-all automatic)
python3 $E --reply-to-msg <original Gmail API messageId> --body-file reply.md
#   Without --to/--subject: original sender -> To, original recipients/CC (minus you) -> CC, 'Re: original subject'
#   --no-reply-all: skip the CC autofill and reply to the sender only
#   --to/--cc/--subject override only that field

# Attachments (repeatable)
python3 $E --to ... --subject ... --body-file ... --attach report.pdf

# stdin
cat body.md | python3 $E --to ... --subject "..." --body-stdin

# Send immediately (irreversible - only on the user's explicit instruction)
python3 $E --to ... --subject "..." --body-file ... --send

# No signature (only on explicit instruction)
... --no-signature
```

## Prerequisites
- `gws` Google Workspace CLI authenticated
- The signature is the `isDefault` sendAs signature; if empty, the fallback signature is used (see above)

## Behavior rules

1. **Draft is the default.** Never use `--send` unless the user explicitly says "send it now".
2. **Do not send contact details and affiliation to anonymous outside recipients.** Gmail API sends cannot be recalled. The test is not the signature itself but **who receives the identity information in it**.
   - **Known recipients** (business contacts, acquaintances) -> include the default signature.
   - **Anonymous or unspecified recipients** (newsletter subscribers, service users, open-call audiences) -> no default signature with affiliation and contacts. Use `--no-signature` and put only a project persona signature in the body.
   - The engine hard-blocks 2+ BCC recipients combined with the default signature. Bypass with `--force-signature` only when everyone knows each other.
   - If unsure, ask the user before sending: "include or exclude the default signature (with affiliation and contacts)?"
3. **Write the body in Markdown.** Supported: `#` headings, `-` lists, `1.` numbered lists, `---` rules, pipe tables, `**bold**`, `*italic*`, `[links](url)`, `` `code` ``.
4. **An HTML body always needs `--html-body`.** Formatting Markdown cannot do (yellow highlights, inline-styled tables) is written as HTML with this flag. The flags behave differently:

   | Flag | Behavior | Use |
   |---|---|---|
   | (none, default) | Markdown -> HTML | Normal mail |
   | `--html-body` | **HTML passes through as is** | Inline styles, highlights |
   | `--no-markdown` | **Escaped and wrapped in `<pre>`** | Plain text, raw code |

   Giving HTML to `--no-markdown` shows the tags to the recipient as source. The script now detects HTML and stops, but choose the right flag from the start.
5. Prefer templates for recurring types. List them with `--list-templates`; render with `--template <id> --var key=value`.
6. If a recipient address is a guess, **never send or create a draft**; confirm with the user.
7. Remember the `draftId` in the output, so you can update the draft when the user asks for changes.
8. **For a reply to an existing message, use `--reply-to-msg <messageId>`** (not a new email). Find the original Gmail API id with `gmail-search`. Thread, headers, and reply-all are handled automatically, so do not pass `--to`/`--subject` yourself.

## Related
- `gmail-search` - look up context before drafting (previous conversation, recipient history)
