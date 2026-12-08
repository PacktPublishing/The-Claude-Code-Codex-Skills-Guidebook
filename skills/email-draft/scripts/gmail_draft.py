"""
Gmail draft generator (automatically includes a signature)

When creating drafts through the Gmail API (via gws CLI), the default sendAs signature
is fetched and appended to the body, matching the Gmail web composer.
If it is empty or unavailable, append FALLBACK_SIGNATURE_LINES in small gray text.

Usage:
  # Provide the body as a file (.md / .txt)
  python3 gmail_draft.py --to someone@example.com \
      --subject "Subject" \
      --body-file path/to/body.md

  # Read the body from stdin
  cat body.md | python3 gmail_draft.py --to someone@example.com --subject "Subject" --body-stdin

  # Treat the body as plain text without Markdown conversion (code blocks and quotes are not escaped)
  python3 gmail_draft.py --to ... --subject ... --body-file body.txt --no-markdown

  # Complete HTML body (inline styles and highlights); use --html-body
  python3 gmail_draft.py --to ... --subject ... --body-file body.html --html-body

  # CC / BCC / Reply-To
  python3 gmail_draft.py --to a@x.com --cc b@x.com --bcc c@x.com --reply-to d@x.com ...

  # Reply in an existing thread (automatic threadId, In-Reply-To, References, and reply-all)
  python3 gmail_draft.py --reply-to-msg <MESSAGE_ID> --body-file reply.md
  #   Without --to/--subject: original sender→To, original To/CC excluding self→CC, 'Re: original subject'
  #   Disable automatic CC with --no-reply-all; override with --to/--cc/--subject

  # Attachments (repeatable)
  python3 gmail_draft.py --to ... --subject ... --body-file ... --attach report.pdf --attach deck.pptx

  # Omit the signature
  python3 gmail_draft.py --to ... --subject ... --body-file ... --no-signature

Dependencies:
  - Authenticated `gws` (Google Workspace CLI)
  - Python standard library only (minimal built-in Markdown conversion)
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import re
import subprocess
import sys
import tempfile
from email import encoders
from email.header import Header
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import getaddresses
from html import escape
from pathlib import Path
from string import Template


GWS_BIN = "gws"
TEMPLATE_REGISTRY = (
    Path(__file__).resolve().parent.parent
    / "templates"
    / "email_draft_templates.json"
)


def run_gws(args: list[str]) -> dict:
    """Run gws CLI and return parsed JSON (stripping keyring banner)."""
    result = subprocess.run(
        [GWS_BIN, *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"gws failed ({result.returncode}): {result.stderr or result.stdout}"
        )
    out = result.stdout
    if out.startswith("Using keyring backend:"):
        out = out.split("\n", 1)[1] if "\n" in out else ""
    return json.loads(out) if out.strip() else {}


# Fallback signature used when sendAs is empty or unavailable.
# Gmail settings take precedence when a signature is configured there.
# Configure: You must edit these lines with your own signature details.
FALLBACK_SIGNATURE_LINES = [
    "Your Name",
    "Your Title, Your Company",
    "Your book or credential (optional)",
    "+00-000-0000-0000",
    "https://your-site.example",
]
FALLBACK_SIGNATURE_PLAIN = "\n".join(FALLBACK_SIGNATURE_LINES)
FALLBACK_SIGNATURE_HTML = (
    '<div style="color:#888888;font-size:12px;line-height:1.5;">'
    + "<br>".join(escape(line) for line in FALLBACK_SIGNATURE_LINES)
    + "</div>"
)


def fetch_signature() -> tuple[str, str]:
    """Return (signature_html, signature_plain).

    Return the default sendAs signature, or the fallback if empty or unavailable.
    """
    try:
        data = run_gws(
            [
                "gmail",
                "users",
                "settings",
                "sendAs",
                "list",
                "--params",
                '{"userId":"me"}',
                "--format",
                "json",
            ]
        )
    except (RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"[gmail_draft] Could not fetch sendAs signature; using fallback: {exc}", file=sys.stderr)
        return FALLBACK_SIGNATURE_HTML, FALLBACK_SIGNATURE_PLAIN
    send_as_list = data.get("sendAs", [])
    default = next(
        (s for s in send_as_list if s.get("isDefault")),
        send_as_list[0] if send_as_list else None,
    )
    if not default or not (default.get("signature") or "").strip():
        print("[gmail_draft] sendAs signature is empty; using fallback", file=sys.stderr)
        return FALLBACK_SIGNATURE_HTML, FALLBACK_SIGNATURE_PLAIN

    html = default["signature"]
    plain = html_to_plain(html)
    return html, plain


def html_to_plain(html: str) -> str:
    """Strip HTML tags to produce a plain-text version of the signature."""
    text = re.sub(r"<br\s*/?>", "\n", html, flags=re.IGNORECASE)
    text = re.sub(r"</(p|div|li|h[1-6])>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()
    return text


def load_template_registry(path: Path = TEMPLATE_REGISTRY) -> dict:
    """Load the shared email template registry."""
    return json.loads(path.read_text(encoding="utf-8"))


def parse_template_vars(items: list[str]) -> dict[str, str]:
    """Parse repeated KEY=VALUE pairs from CLI."""
    variables: dict[str, str] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"Invalid --var '{item}'. Expected KEY=VALUE.")
        key, value = item.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"Invalid --var '{item}'. KEY cannot be empty.")
        variables[key] = value
    return variables


def render_template_text(text: str, variables: dict[str, str]) -> str:
    """Render a template string with ${var} placeholders."""
    try:
        return Template(text).substitute(variables)
    except KeyError as exc:
        raise ValueError(f"Missing template variable: {exc.args[0]}") from exc


def get_template_definition(template_id: str, registry: dict) -> dict:
    """Return a single template definition by ID."""
    templates = registry.get("templates", {})
    template = templates.get(template_id)
    if not template:
        available = ", ".join(sorted(templates))
        raise ValueError(
            f"Unknown template '{template_id}'. Available templates: {available}"
        )
    return template


def render_template_payload(
    template_id: str,
    variables: dict[str, str],
    registry: dict,
) -> tuple[str, str]:
    """Return rendered (subject, body) for the selected template."""
    template = get_template_definition(template_id, registry)
    subject = render_template_text(template["subject"], variables)
    body = render_template_text(template["body"], variables)
    return subject, body


def format_template_list(registry: dict) -> str:
    """Build a readable CLI listing of available templates."""
    lines = ["Available email templates"]
    for template_id, template in sorted(registry.get("templates", {}).items()):
        lines.append(f"- {template_id}: {template.get('name', '')}")
        if template.get("description"):
            lines.append(f"  Description: {template['description']}")
        variables = ", ".join(template.get("variables", [])) or "-"
        lines.append(f"  Variables: {variables}")
    return "\n".join(lines)


def looks_like_html(body: str) -> bool:
    """Detect complete HTML bodies to catch a missing --html-body flag.

    Look for closing block-level tags so a single <br> tag within Markdown
    does not trigger the guard.
    """
    head = body.lstrip()[:200].lower()
    if head.startswith(("<div", "<table", "<p ", "<p>", "<!doctype", "<html", "<body")):
        return True
    return len(re.findall(r"</(?:p|div|table|tr|td|ul|ol|li|h[1-6])>", body, re.I)) >= 3


def markdown_to_html(md: str) -> str:
    """Render a practical subset of Markdown to email-safe HTML."""

    lines = md.splitlines()
    out: list[str] = []
    i = 0

    def inline(text: str) -> str:
        text = escape(text, quote=False)
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
        text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", text)
        text = re.sub(
            r"`([^`]+)`",
            r'<code style="background:#f6f8fa;border-radius:4px;padding:1px 4px;">\1</code>',
            text,
        )
        text = re.sub(
            r"\[([^\]]+)\]\(([^)]+)\)",
            r'<a href="\2">\1</a>',
            text,
        )
        return text

    def is_hr(line: str) -> bool:
        return bool(re.match(r"^\s*([-*_])(?:\s*\1){2,}\s*$", line))

    def is_ordered_item(line: str) -> re.Match[str] | None:
        return re.match(r"^\s*(\d+)\.\s+(.*)$", line)

    def is_unordered_item(line: str) -> re.Match[str] | None:
        return re.match(r"^\s*[-*+]\s+(.*)$", line)

    def is_table_divider(line: str) -> bool:
        stripped = line.strip()
        if "|" not in stripped:
            return False
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        return bool(cells) and all(re.match(r"^:?-{3,}:?$", cell) for cell in cells)

    def split_table_row(line: str) -> list[str]:
        return [cell.strip() for cell in line.strip().strip("|").split("|")]

    def is_table_start(idx: int) -> bool:
        if idx + 1 >= len(lines):
            return False
        header = lines[idx].strip()
        divider = lines[idx + 1].strip()
        if not header or "|" not in header:
            return False
        header_cells = split_table_row(header)
        divider_cells = split_table_row(divider) if "|" in divider else []
        return (
            len(header_cells) >= 2
            and len(header_cells) == len(divider_cells)
            and is_table_divider(divider)
        )

    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            size_map = {
                1: "24px",
                2: "20px",
                3: "18px",
                4: "16px",
                5: "15px",
                6: "14px",
            }
            out.append(
                f'<h{level} style="margin:24px 0 8px 0;font-size:{size_map[level]};line-height:1.4;">'
                f"{inline(heading.group(2))}</h{level}>"
            )
            i += 1
            continue

        if is_hr(stripped):
            out.append(
                '<hr style="border:none;border-top:1px solid #e5e7eb;margin:20px 0;">'
            )
            i += 1
            continue

        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote_lines.append(re.sub(r"^\s*>\s?", "", lines[i].strip()))
                i += 1
            quote_html = "<br>".join(inline(item) for item in quote_lines if item)
            out.append(
                '<blockquote style="margin:12px 0;padding:10px 14px;border-left:4px solid #d0d7de;'
                f'background:#f6f8fa;color:#4b5563;">{quote_html}</blockquote>'
            )
            continue

        if is_table_start(i):
            header_cells = split_table_row(lines[i])
            i += 2
            rows: list[list[str]] = []
            while i < len(lines):
                row = lines[i].strip()
                if not row or "|" not in row or is_table_divider(row):
                    break
                cells = split_table_row(row)
                if len(cells) != len(header_cells):
                    break
                rows.append(cells)
                i += 1

            table_html = [
                '<table style="width:100%;border-collapse:collapse;border:1px solid #d0d7de;'
                'font-size:14px;line-height:1.5;margin:12px 0 16px 0;">',
                "  <tr>",
            ]
            for cell in header_cells:
                table_html.append(
                    '    <th style="border:1px solid #d0d7de;background:#f6f8fa;'
                    f'padding:8px 10px;text-align:left;vertical-align:top;">{inline(cell)}</th>'
                )
            table_html.append("  </tr>")
            for row in rows:
                table_html.append("  <tr>")
                for cell in row:
                    table_html.append(
                        '    <td style="border:1px solid #d0d7de;padding:8px 10px;'
                        f'text-align:left;vertical-align:top;">{inline(cell)}</td>'
                    )
                table_html.append("  </tr>")
            table_html.append("</table>")
            out.append("\n".join(table_html))
            continue

        ordered = is_ordered_item(stripped)
        if ordered:
            items: list[str] = []
            while i < len(lines):
                match = is_ordered_item(lines[i].strip())
                if not match:
                    break
                items.append(match.group(2))
                i += 1
            list_html = [
                '<ol style="margin:8px 0 16px 0;padding-left:22px;">',
            ]
            for item in items:
                list_html.append(
                    f'  <li style="margin-bottom:8px;">{inline(item)}</li>'
                )
            list_html.append("</ol>")
            out.append("\n".join(list_html))
            continue

        unordered = is_unordered_item(stripped)
        if unordered:
            items: list[str] = []
            while i < len(lines):
                match = is_unordered_item(lines[i].strip())
                if not match:
                    break
                items.append(match.group(1))
                i += 1
            list_html = [
                '<ul style="margin:8px 0 16px 0;padding-left:20px;">',
            ]
            for item in items:
                list_html.append(
                    f'  <li style="margin-bottom:6px;">{inline(item)}</li>'
                )
            list_html.append("</ul>")
            out.append("\n".join(list_html))
            continue

        if stripped.startswith("```"):
            fence = stripped[:3]
            i += 1
            code_lines: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith(fence):
                code_lines.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            code = escape("\n".join(code_lines))
            out.append(
                '<pre style="background:#0f172a;color:#e5e7eb;border-radius:8px;'
                f'padding:12px 14px;overflow:auto;margin:12px 0 16px 0;">{code}</pre>'
            )
            continue

        para_lines = [stripped]
        i += 1
        while i < len(lines):
            next_line = lines[i].rstrip()
            next_stripped = next_line.strip()
            if not next_stripped:
                break
            if (
                re.match(r"^(#{1,6})\s+", next_stripped)
                or is_hr(next_stripped)
                or next_stripped.startswith(">")
                or is_ordered_item(next_stripped)
                or is_unordered_item(next_stripped)
                or next_stripped.startswith("```")
                or is_table_start(i)
            ):
                break
            para_lines.append(next_stripped)
            i += 1
        # Preserve email lines ("Thanks." followed by "Best, Name" on the next line).
        # Keep line breaks so closing lines are not merged with spaces.
        out.append(
            '<p style="margin:0 0 12px 0;">'
            + "<br>\n".join(inline(line) for line in para_lines)
            + "</p>"
        )

    return "\n".join(out)


def build_plain_from_md(md: str) -> str:
    """Strip markdown syntax for the text/plain alternative."""
    text = re.sub(r"^#{1,6}\s+", "", md, flags=re.MULTILINE)
    text = re.sub(r"^\s*([-*_])(?:\s*\1){2,}\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(
        r"^\s*\|?(?:\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?\s*$",
        "",
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    text = re.sub(r"^\s*>\s?", "", text, flags=re.MULTILINE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def build_message(
    to: str,
    subject: str,
    body_md: str,
    sender: str,
    cc: str | None,
    bcc: str | None,
    reply_to: str | None,
    use_markdown: bool,
    include_signature: bool,
    in_reply_to: str | None = None,
    references: str | None = None,
    attachments: list[str] | None = None,
    raw_html: bool = False,
) -> str:
    """Build the MIME message and return base64url-encoded raw.

    Without attachments, use multipart/alternative; with attachments, nest it inside
    multipart/mixed and append the files.
    """
    if raw_html:
        # The body is complete HTML; use it without wrapping or escaping.
        body_html_inner = body_md
        body_plain = re.sub(r"<[^>]+>", "", body_md)
    elif use_markdown:
        body_html_inner = markdown_to_html(body_md)
        body_plain = build_plain_from_md(body_md)
    else:
        body_html_inner = (
            '<pre style="font-family:inherit;white-space:pre-wrap;line-height:1.6;'
            'background:#f8fafc;border-radius:8px;padding:12px 14px;">'
            + escape(body_md)
            + "</pre>"
        )
        body_plain = body_md

    sig_html = ""
    sig_plain = ""
    if include_signature:
        sig_html, sig_plain = fetch_signature()

    if raw_html:
        full_html = f'<div dir="ltr">\n{body_html_inner}\n<br>\n{sig_html}\n</div>'
    else:
        full_html = (
            '<div dir="ltr" style="font-family:Arial,\'Apple SD Gothic Neo\','
            '\'Malgun Gothic\',sans-serif;color:#222;line-height:1.6;">\n'
            f"{body_html_inner}\n<br>\n{sig_html}\n</div>"
        )
    full_plain = body_plain.rstrip() + "\n\n" + sig_plain if sig_plain else body_plain

    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText(full_plain, "plain", "utf-8"))
    alt.attach(MIMEText(full_html, "html", "utf-8"))

    if attachments:
        msg: MIMEMultipart = MIMEMultipart("mixed")
        msg.attach(alt)
        for path_str in attachments:
            path = Path(path_str).expanduser()
            if not path.is_file():
                raise SystemExit(f"Attachment file not found: {path}")
            ctype, _ = mimetypes.guess_type(path.name)
            maintype, subtype = (ctype or "application/octet-stream").split("/", 1)
            part = MIMEBase(maintype, subtype)
            part.set_payload(path.read_bytes())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                "attachment",
                filename=("utf-8", "", path.name),
            )
            msg.attach(part)
    else:
        msg = alt

    msg["To"] = to
    msg["From"] = sender
    msg["Subject"] = str(Header(subject, "utf-8"))
    if cc:
        msg["Cc"] = cc
    if bcc:
        msg["Bcc"] = bcc
    if reply_to:
        msg["Reply-To"] = reply_to
    if in_reply_to:
        msg["In-Reply-To"] = in_reply_to
    if references:
        msg["References"] = references

    return base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")


def fetch_sender_email() -> str:
    """Return the default sendAs email address."""
    data = run_gws(
        [
            "gmail",
            "users",
            "settings",
            "sendAs",
            "list",
            "--params",
            '{"userId":"me"}',
            "--format",
            "json",
        ]
    )
    for item in data.get("sendAs", []):
        if item.get("isDefault") and item.get("sendAsEmail"):
            return item["sendAsEmail"]
    raise RuntimeError("No default sendAs email found")


def sendas_emails() -> set[str]:
    """Return the set of all addresses this account can send as (lowercased)."""
    data = run_gws(
        [
            "gmail",
            "users",
            "settings",
            "sendAs",
            "list",
            "--params",
            '{"userId":"me"}',
            "--format",
            "json",
        ]
    )
    return {
        s["sendAsEmail"].lower()
        for s in data.get("sendAs", [])
        if s.get("sendAsEmail")
    }


def fetch_reply_context(msg_id: str) -> dict:
    """Fetch threadId + headers of the message being replied to."""
    data = run_gws(
        [
            "gmail",
            "users",
            "messages",
            "get",
            "--params",
            json.dumps(
                {
                    "userId": "me",
                    "id": msg_id,
                    "format": "metadata",
                    "metadataHeaders": [
                        "Subject",
                        "From",
                        "To",
                        "Cc",
                        "Message-ID",
                        "References",
                    ],
                }
            ),
            "--format",
            "json",
        ]
    )
    headers = {
        h["name"].lower(): h["value"]
        for h in data.get("payload", {}).get("headers", [])
    }
    return {
        "thread_id": data.get("threadId"),
        "message_id": headers.get("message-id", ""),
        "references": headers.get("references", ""),
        "subject": headers.get("subject", ""),
        "from": headers.get("from", ""),
        "to": headers.get("to", ""),
        "cc": headers.get("cc", ""),
    }


def build_reply_recipients(ctx: dict, own_emails: set[str]) -> tuple[str, str]:
    """Compute reply-all To/Cc from the original message, excluding own addresses.

    To  = original sender. Cc = original To + Cc, minus self and minus To.
    """
    to_addrs = [addr for _name, addr in getaddresses([ctx["from"]]) if addr]
    seen = {a.lower() for a in to_addrs} | {e.lower() for e in own_emails}
    cc_addrs: list[str] = []
    for _name, addr in getaddresses([ctx.get("to", ""), ctx.get("cc", "")]):
        if addr and addr.lower() not in seen:
            cc_addrs.append(addr)
            seen.add(addr.lower())
    return ", ".join(to_addrs), ", ".join(cc_addrs)


def reply_subject(original: str) -> str:
    """Prefix 'Re: ' unless the subject already starts with one."""
    subj = (original or "").strip()
    if subj.lower().startswith("re:"):
        return subj
    return f"Re: {subj}" if subj else "Re:"


# Passing raw as a CLI argument can exceed ARG_MAX (about 1MB) even with modest attachments.
# Use gws media upload for larger messages.
ARG_RAW_LIMIT = 500_000


def create_draft(raw: str, thread_id: str | None = None) -> dict:
    if len(raw) > ARG_RAW_LIMIT:
        return create_draft_via_upload(raw, thread_id)
    message: dict = {"raw": raw}
    if thread_id:
        message["threadId"] = thread_id
    body = {"message": message}
    return run_gws(
        [
            "gmail",
            "users",
            "drafts",
            "create",
            "--params",
            '{"userId":"me"}',
            "--json",
            json.dumps(body),
            "--format",
            "json",
        ]
    )


def create_draft_via_upload(raw: str, thread_id: str | None = None) -> dict:
    """Create a draft by uploading the MIME message as media (for large attachments)."""
    # Create the temporary file in cwd because gws rejects --upload paths outside it.
    with tempfile.NamedTemporaryFile(
        suffix=".eml", prefix=".gmail-draft-", dir=Path.cwd(), delete=False
    ) as fh:
        fh.write(base64.urlsafe_b64decode(raw))
        path = Path(fh.name).name
    # gws sends multipart/related, so uploadType must also be multipart.
    message: dict = {"threadId": thread_id} if thread_id else {}
    try:
        return run_gws(
            [
                "gmail",
                "users",
                "drafts",
                "create",
                "--params",
                json.dumps({"userId": "me", "uploadType": "multipart"}),
                "--json",
                json.dumps({"message": message}),
                "--upload",
                path,
                "--upload-content-type",
                "message/rfc822",
                "--format",
                "json",
            ]
        )
    finally:
        Path(path).unlink(missing_ok=True)


def send_directly(raw: str, thread_id: str | None = None) -> dict:
    body: dict = {"raw": raw}
    if thread_id:
        body["threadId"] = thread_id
    return run_gws(
        [
            "gmail",
            "users",
            "messages",
            "send",
            "--params",
            '{"userId":"me"}',
            "--json",
            json.dumps(body),
            "--format",
            "json",
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create Gmail drafts (automatically includes a signature)"
    )
    parser.add_argument("--to", help="Recipient email address")
    parser.add_argument("--subject", help="Email subject")

    body_src = parser.add_mutually_exclusive_group()
    body_src.add_argument("--body-file", help="Body file path (.md / .txt)")
    body_src.add_argument(
        "--body-stdin", action="store_true", help="Read the body from stdin"
    )
    body_src.add_argument("--body", help="Provide the body as a string")
    body_src.add_argument("--template", help="Shared email template ID")

    parser.add_argument(
        "--var",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Template variable (repeatable)",
    )
    parser.add_argument(
        "--list-templates",
        action="store_true",
        help="List available templates and exit",
    )

    parser.add_argument("--cc", help="CC (comma-separated)")
    parser.add_argument("--bcc", help="BCC (comma-separated)")
    parser.add_argument("--reply-to", help="Reply-To address")
    parser.add_argument(
        "--reply-to-msg",
        metavar="MESSAGE_ID",
        help=(
            "Reply in the thread of a message ID (Gmail API id). Automatically set threadId, In-Reply-To, and "
            "References. Without --to, reply-all (original sender→To, "
            "original To/CC excluding self→CC); without --subject, automatically add 'Re:'."
        ),
    )
    parser.add_argument(
        "--no-reply-all",
        action="store_true",
        help="Skip automatic CC with --reply-to-msg (reply only to the sender)",
    )
    parser.add_argument(
        "--no-markdown",
        action="store_true",
        help="Treat the body as plain text (skip Markdown conversion)",
    )
    parser.add_argument(
        "--html-body",
        action="store_true",
        help="Use complete HTML as-is without escaping (for emails with inline styles)",
    )
    parser.add_argument(
        "--no-signature",
        action="store_true",
        help="Skip the automatic signature",
    )
    parser.add_argument(
        "--force-signature",
        action="store_true",
        help="Include a personal signature in bulk BCC messages (blocked by default to prevent signature leaks)",
    )
    parser.add_argument(
        "--send",
        action="store_true",
        help="Send immediately instead of creating a draft (warning: cannot be undone)",
    )
    parser.add_argument(
        "--sender",
        help="Override the From address (default: gws default sendAs)",
    )
    parser.add_argument(
        "--attach",
        action="append",
        default=[],
        metavar="PATH",
        help="Attachment file path (repeatable)",
    )

    args = parser.parse_args()

    registry = load_template_registry()
    if args.list_templates:
        print(format_template_list(registry))
        return 0

    thread_id: str | None = None
    in_reply_to: str | None = None
    references: str | None = None
    reply_subject_default: str | None = None
    if args.reply_to_msg:
        ctx = fetch_reply_context(args.reply_to_msg)
        thread_id = ctx["thread_id"]
        in_reply_to = ctx["message_id"] or None
        references = (
            f'{ctx["references"]} {ctx["message_id"]}'.strip()
            if ctx["references"]
            else (ctx["message_id"] or None)
        )
        reply_subject_default = reply_subject(ctx["subject"])
        if not args.to:
            reply_to_addr, reply_cc_addr = build_reply_recipients(
                ctx, sendas_emails()
            )
            args.to = reply_to_addr
            if not args.no_reply_all and not args.cc and reply_cc_addr:
                args.cc = reply_cc_addr

    if not args.to:
        parser.error(
            "--to is required unless --list-templates or --reply-to-msg is used"
        )

    if args.template:
        template_vars = parse_template_vars(args.var)
        template_subject, body_md = render_template_payload(
            args.template,
            template_vars,
            registry,
        )
        subject = args.subject or template_subject
    elif args.body_file:
        body_md = Path(args.body_file).read_text(encoding="utf-8")
        subject = args.subject
    elif args.body_stdin:
        body_md = sys.stdin.read()
        subject = args.subject
    else:
        body_md = args.body or ""
        subject = args.subject

    if not subject and reply_subject_default:
        subject = reply_subject_default

    if not body_md.strip():
        parser.error("Email body is required. Use --body/--body-file/--body-stdin or --template.")
    if not subject:
        parser.error("--subject is required unless the selected --template provides one")

    if not args.html_body and looks_like_html(body_md):
        parser.error(
            "The body appears to be HTML, but --html-body is missing.\n"
            "  Continuing would escape the tags and show the HTML source to recipients.\n"
            "  For an HTML body        → add --html-body.\n"
            "  For a Markdown body    → use the default options.\n"
            "  --no-markdown is for plain text and escapes HTML."
        )

    sender = args.sender or fetch_sender_email()

    # Prevent personal signatures from leaking to mass BCC recipients.
    # Gmail API messages cannot be recalled. Treat 2 or more BCC recipients
    # as a bulk send and block personal signatures by default.
    bcc_count = len([a for a in (args.bcc or "").split(",") if a.strip()])
    if bcc_count >= 2 and not args.no_signature and not args.force_signature:
        sys.exit(
            "⛔ Blocked: A personal signature (name, company, contact details) would be included for {} BCC recipients.\n"
            "  For bulk messages or unfamiliar recipients → --no-signature (use only a public-facing signature in the body)\n"
            "  If all recipients know you and a personal signature is appropriate → explicitly use --force-signature\n"
            "  (Prevents personal signatures from leaking to mass BCC recipients)".format(bcc_count)
        )

    raw = build_message(
        to=args.to,
        subject=subject,
        body_md=body_md,
        sender=sender,
        cc=args.cc,
        bcc=args.bcc,
        reply_to=args.reply_to,
        use_markdown=not args.no_markdown,
        include_signature=not args.no_signature,
        in_reply_to=in_reply_to,
        references=references,
        attachments=args.attach,
        raw_html=args.html_body,
    )

    if args.send:
        result = send_directly(raw, thread_id=thread_id)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print(f"\n✓ Message sent (messageId: {result.get('id')})", file=sys.stderr)
    else:
        result = create_draft(raw, thread_id=thread_id)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        draft_id = result.get("id")
        msg_id = result.get("message", {}).get("id")
        print(
            f"\n✓ Draft saved (draftId: {draft_id}, messageId: {msg_id})",
            file=sys.stderr,
        )
        print("  → https://mail.google.com/mail/u/0/#drafts", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
