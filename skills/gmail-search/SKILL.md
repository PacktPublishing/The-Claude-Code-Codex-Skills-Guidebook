---
name: gmail-search
description: "All-round Gmail handling: search and browse, extract the body when given a Gmail link, and download attachments. Covers four directions: received, sent, with attachments, and with links. Uses the Google Workspace gws CLI (not a Gmail MCP connector)."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
  argument-hint: "[search keyword / Gmail link / person or domain] [date (optional, e.g. 2026/03/02)]"
---

The user asks you to find email in Gmail. Always follow the procedure below.

## Configure before first use

| Item | What to do |
|---|---|
| `gws` CLI | Install the Google Workspace CLI (`gws`) and authenticate it with the Google account whose mailbox you search. This skill does not install or authenticate it. |
| Save folder | Choose where downloaded attachments go (`<SAVE_DIR>` below). |

## Core principle

Every email search must cover **all four directions**:
1. **Received mail** (from: the other person)
2. **Sent mail** (from:me to: the other person)
3. **Mail with attachments** (has:attachment)
4. **Important mail that only has links** (mail containing Google Docs, Slides, or Drive links)

## Search procedure

### Step 1 - Run four search queries at once

```bash
# Received mail
gws gmail users messages list \
  --params '{"userId":"me","maxResults":20,"q":"<keyword> -from:me"}'

# Sent mail (never skip this)
gws gmail users messages list \
  --params '{"userId":"me","maxResults":20,"q":"from:me <keyword>"}'

# Mail with attachments
gws gmail users messages list \
  --params '{"userId":"me","maxResults":20,"q":"<keyword> has:attachment"}'

# Mail containing Google Docs/Slides/Drive links
gws gmail users messages list \
  --params '{"userId":"me","maxResults":20,"q":"<keyword> docs.google.com OR drive.google.com OR slides.google.com"}'
```

If a date is given, add `after:YYYY/MM/DD before:YYYY/MM/DD`.

### Step 2 - Deduplicate message IDs, then fetch metadata

```bash
gws gmail users messages get \
  --params '{"userId":"me","id":"<message ID>","format":"metadata","metadataHeaders":["Subject","From","To","Date"]}'
```

### Step 3 - Sort by importance

| Priority | Criterion |
|---------|------|
| 1 | Mail I sent myself (from:me) |
| 2 | Has attachments |
| 3 | Contains Google Docs/Slides/Drive links |
| 4 | Ordinary received mail |

### Step 4 - Read the body and attachments

```bash
# Body
gws gmail users messages get \
  --params '{"userId":"me","id":"<message ID>","format":"full"}'

# Download an attachment
gws gmail users messages attachments get \
  --params '{"userId":"me","messageId":"<message ID>","id":"<attachment ID>"}' \
  --output <SAVE_DIR>/<file name>
```

Decoding base64 attachment data:
```python
import base64
content = base64.urlsafe_b64decode(data + '==')
with open(path, 'wb') as f:
    f.write(content)
```

### Step 5 - Handle Google Docs/Slides links

If the body contains `docs.google.com` or `drive.google.com` links:
- Extract the links as they are and show them to the user
- If needed, try to access the file with `gws drive files get`

## Output format

```
Search results
- Scope: received / sent / attachments / link mail
- Found: N messages

[Priority 1] Sent mail
  - Date: YYYY-MM-DD HH:MM
  - Subject: ...
  - Summary: ...
  - Attachments/links: ...

[Priority 2] Mail with attachments
  ...
```

## Cautions

- Searching only `has:attachment` **misses link-only mail**
- Searching only by sender, such as `from:example.com`, **misses mail you sent**
- Set maxResults to at least 20 (with 5 you risk missing important mail)
- When a date is specified, set both `after:` and `before:`
