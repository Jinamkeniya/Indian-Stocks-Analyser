#!/usr/bin/env python3
"""
Report Email Sender

Reads a markdown report file, converts it to styled HTML, and sends it
via Gmail SMTP to a configured list of recipients.

Usage:
    python3 scripts/send_report_email.py reports/my_report.md
    python3 scripts/send_report_email.py reports/my_report.md --dry-run
    python3 scripts/send_report_email.py reports/my_report.md --config email_config.json

Environment variables:
    GMAIL_APP_PASSWORD  - Gmail App Password (required)
    GMAIL_SENDER_EMAIL  - Sender email (alternative to config file)

Setup:
    1. Enable 2-Step Verification on your Google Account
    2. Generate an App Password: Google Account > Security > App Passwords
    3. export GMAIL_APP_PASSWORD=xxxx-xxxx-xxxx-xxxx
    4. Edit email_config.json with sender_email and recipients
"""

import argparse
import json
import os
import re
import smtplib
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent


def _load_dotenv() -> None:
    """Load key=value pairs from .env file at repo root into os.environ.

    Only sets variables that are not already set in the environment.
    Supports bare values and single/double quoted values.
    Ignores comments and blank lines.
    """
    env_file = REPO_ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        # Strip surrounding quotes
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


def load_config(config_path: str) -> dict:
    """Load email configuration from JSON file."""
    path = Path(config_path)
    if not path.exists():
        print(f"Error: Config file not found: {config_path}", file=sys.stderr)
        print("Create email_config.json with:", file=sys.stderr)
        print(json.dumps({
            "sender_email": "you@gmail.com",
            "recipients": ["recipient@example.com"],
            "subject_prefix": "[Stock Report]"
        }, indent=2), file=sys.stderr)
        sys.exit(1)

    with open(path) as f:
        config = json.load(f)

    sender = config.get("sender_email") or os.environ.get("GMAIL_SENDER_EMAIL", "")
    if not sender:
        print("Error: No sender email configured.", file=sys.stderr)
        print("Set 'sender_email' in email_config.json or GMAIL_SENDER_EMAIL env var.", file=sys.stderr)
        sys.exit(1)

    recipients = config.get("recipients", [])
    if not recipients:
        print("Error: No recipients configured in email_config.json.", file=sys.stderr)
        sys.exit(1)

    config["sender_email"] = sender
    return config


def extract_subject(md_content: str, filepath: str) -> str:
    """Derive email subject from the first markdown heading or filename."""
    for line in md_content.splitlines():
        match = re.match(r"^#+\s+(.+)", line)
        if match:
            return match.group(1).strip()
    return Path(filepath).stem.replace("_", " ").title()


def md_to_html(md: str) -> str:
    """Convert markdown to styled HTML suitable for email.

    Handles headings, bold, italic, tables, lists, horizontal rules,
    code blocks, and inline code. Falls back to the `markdown` library
    if installed for richer rendering.
    """
    try:
        import markdown as md_lib
        body = md_lib.markdown(
            md,
            extensions=["tables", "fenced_code", "nl2br"],
        )
    except ImportError:
        body = _builtin_md_to_html(md)

    return f"""\
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #1a1a1a; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 20px; }}
  h1 {{ color: #0d47a1; border-bottom: 2px solid #0d47a1; padding-bottom: 8px; }}
  h2 {{ color: #1565c0; border-bottom: 1px solid #e0e0e0; padding-bottom: 4px; margin-top: 28px; }}
  h3 {{ color: #1976d2; margin-top: 20px; }}
  table {{ border-collapse: collapse; width: 100%; margin: 16px 0; }}
  th, td {{ border: 1px solid #ccc; padding: 8px 12px; text-align: left; }}
  th {{ background-color: #e3f2fd; font-weight: 600; }}
  tr:nth-child(even) {{ background-color: #fafafa; }}
  code {{ background-color: #f5f5f5; padding: 2px 6px; border-radius: 3px; font-size: 0.9em; }}
  pre {{ background-color: #f5f5f5; padding: 12px 16px; border-radius: 6px; overflow-x: auto; }}
  pre code {{ background: none; padding: 0; }}
  blockquote {{ border-left: 4px solid #1976d2; margin: 16px 0; padding: 8px 16px; background: #f5f5f5; }}
  hr {{ border: none; border-top: 1px solid #e0e0e0; margin: 24px 0; }}
  ul, ol {{ padding-left: 24px; }}
  li {{ margin-bottom: 4px; }}
</style>
</head>
<body>
{body}
</body>
</html>"""


def _builtin_md_to_html(md: str) -> str:
    """Minimal markdown-to-HTML converter using only stdlib."""
    lines = md.split("\n")
    html_parts: list[str] = []
    in_code_block = False
    in_table = False
    in_list = False
    list_type = ""

    i = 0
    while i < len(lines):
        line = lines[i]

        # Fenced code blocks
        if line.strip().startswith("```"):
            if in_code_block:
                html_parts.append("</code></pre>")
                in_code_block = False
            else:
                html_parts.append("<pre><code>")
                in_code_block = True
            i += 1
            continue

        if in_code_block:
            html_parts.append(_escape(line))
            i += 1
            continue

        stripped = line.strip()

        # Horizontal rule
        if re.match(r"^[-*_]{3,}\s*$", stripped):
            if in_list:
                html_parts.append(f"</{list_type}>")
                in_list = False
            html_parts.append("<hr>")
            i += 1
            continue

        # Headings
        heading_match = re.match(r"^(#{1,6})\s+(.+)", line)
        if heading_match:
            if in_list:
                html_parts.append(f"</{list_type}>")
                in_list = False
            level = len(heading_match.group(1))
            text = _inline_format(heading_match.group(2))
            html_parts.append(f"<h{level}>{text}</h{level}>")
            i += 1
            continue

        # Tables
        if "|" in stripped and stripped.startswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            # Check if next line is separator
            if not in_table:
                if i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
                    if in_list:
                        html_parts.append(f"</{list_type}>")
                        in_list = False
                    html_parts.append("<table><thead><tr>")
                    for cell in cells:
                        html_parts.append(f"<th>{_inline_format(cell)}</th>")
                    html_parts.append("</tr></thead><tbody>")
                    in_table = True
                    i += 2  # skip separator
                    continue
            if in_table:
                html_parts.append("<tr>")
                for cell in cells:
                    html_parts.append(f"<td>{_inline_format(cell)}</td>")
                html_parts.append("</tr>")
                if i + 1 >= len(lines) or "|" not in lines[i + 1]:
                    html_parts.append("</tbody></table>")
                    in_table = False
                i += 1
                continue

        # Unordered list
        ul_match = re.match(r"^(\s*)[-*+]\s+(.+)", line)
        if ul_match:
            if not in_list or list_type != "ul":
                if in_list:
                    html_parts.append(f"</{list_type}>")
                html_parts.append("<ul>")
                in_list = True
                list_type = "ul"
            html_parts.append(f"<li>{_inline_format(ul_match.group(2))}</li>")
            i += 1
            continue

        # Ordered list
        ol_match = re.match(r"^(\s*)\d+[.)]\s+(.+)", line)
        if ol_match:
            if not in_list or list_type != "ol":
                if in_list:
                    html_parts.append(f"</{list_type}>")
                html_parts.append("<ol>")
                in_list = True
                list_type = "ol"
            html_parts.append(f"<li>{_inline_format(ol_match.group(2))}</li>")
            i += 1
            continue

        # Close list on non-list line
        if in_list and stripped:
            html_parts.append(f"</{list_type}>")
            in_list = False

        # Blockquote
        if stripped.startswith(">"):
            text = _inline_format(stripped.lstrip("> "))
            html_parts.append(f"<blockquote>{text}</blockquote>")
            i += 1
            continue

        # Empty line
        if not stripped:
            if in_list:
                html_parts.append(f"</{list_type}>")
                in_list = False
            i += 1
            continue

        # Regular paragraph
        html_parts.append(f"<p>{_inline_format(stripped)}</p>")
        i += 1

    if in_list:
        html_parts.append(f"</{list_type}>")
    if in_code_block:
        html_parts.append("</code></pre>")
    if in_table:
        html_parts.append("</tbody></table>")

    return "\n".join(html_parts)


def _escape(text: str) -> str:
    """Escape HTML special characters."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _inline_format(text: str) -> str:
    """Apply inline markdown formatting (bold, italic, code, links)."""
    text = _escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"__(.+?)__", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    text = re.sub(r"_(.+?)_", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    return text


def send_email(
    sender: str,
    password: str,
    recipients: list[str],
    subject: str,
    html_body: str,
    plain_body: str,
) -> None:
    """Send email via Gmail SMTP SSL."""
    msg = MIMEMultipart("alternative")
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject

    msg.attach(MIMEText(plain_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.sendmail(sender, recipients, msg.as_string())


def main() -> None:
    _load_dotenv()

    parser = argparse.ArgumentParser(
        description="Convert a markdown report to HTML and email it to configured recipients.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  python3 scripts/send_report_email.py reports/daily_market_monitoring_2026-03-25.md
  python3 scripts/send_report_email.py reports/RELIANCE_analysis.md --dry-run
  python3 scripts/send_report_email.py reports/breadth.md --config custom_config.json

Setup (pick ONE of these methods):
  Method A — .env file (recommended for Cursor):
    Create .env in repo root with:
      GMAIL_APP_PASSWORD=xxxx-xxxx-xxxx-xxxx

  Method B — Environment variable:
    export GMAIL_APP_PASSWORD=xxxx-xxxx-xxxx-xxxx

  Method C — email_config.json:
    Add "gmail_app_password": "xxxx-xxxx-xxxx-xxxx" to email_config.json

  For all methods, also edit email_config.json with sender_email and recipients.
  Generate App Password: Google Account > Security > 2-Step Verification > App Passwords
""",
    )
    parser.add_argument("report", help="Path to the markdown report file")
    parser.add_argument(
        "--config",
        default="email_config.json",
        help="Path to email config JSON (default: email_config.json)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print email details without sending",
    )
    args = parser.parse_args()

    report_path = Path(args.report)
    if not report_path.exists():
        print(f"Error: Report file not found: {args.report}", file=sys.stderr)
        sys.exit(1)

    md_content = report_path.read_text(encoding="utf-8")
    if not md_content.strip():
        print(f"Error: Report file is empty: {args.report}", file=sys.stderr)
        sys.exit(1)

    config = load_config(args.config)
    subject_prefix = config.get("subject_prefix", "[Stock Report]")
    raw_subject = extract_subject(md_content, args.report)
    subject = f"{subject_prefix} {raw_subject}"

    html_body = md_to_html(md_content)

    if args.dry_run:
        print("=" * 60)
        print("DRY RUN — Email will NOT be sent")
        print("=" * 60)
        print(f"From:    {config['sender_email']}")
        print(f"To:      {', '.join(config['recipients'])}")
        print(f"Subject: {subject}")
        print(f"Report:  {args.report}")
        print(f"Size:    {len(md_content)} chars (md), {len(html_body)} chars (html)")
        print("=" * 60)
        sys.exit(0)

    # Password lookup order: env var > .env file (already loaded) > config file
    password = os.environ.get("GMAIL_APP_PASSWORD", "").strip()
    if not password:
        password = config.get("gmail_app_password", "").strip()
    if not password:
        print("Error: Gmail App Password not found.", file=sys.stderr)
        print("", file=sys.stderr)
        print("Configure it using ONE of these methods:", file=sys.stderr)
        print("", file=sys.stderr)
        print("  Method A — Create .env file in repo root (recommended for Cursor):", file=sys.stderr)
        print("    GMAIL_APP_PASSWORD=xxxx-xxxx-xxxx-xxxx", file=sys.stderr)
        print("", file=sys.stderr)
        print("  Method B — Environment variable:", file=sys.stderr)
        print("    export GMAIL_APP_PASSWORD=xxxx-xxxx-xxxx-xxxx", file=sys.stderr)
        print("", file=sys.stderr)
        print("  Method C — Add to email_config.json:", file=sys.stderr)
        print('    "gmail_app_password": "xxxx-xxxx-xxxx-xxxx"', file=sys.stderr)
        print("", file=sys.stderr)
        print("  To get an App Password:", file=sys.stderr)
        print("    1. Enable 2-Step Verification on your Google Account", file=sys.stderr)
        print("    2. Go to: Google Account > Security > App Passwords", file=sys.stderr)
        print("    3. Generate a new App Password for 'Mail'", file=sys.stderr)
        sys.exit(1)

    try:
        print(f"Sending report to {len(config['recipients'])} recipient(s)...", file=sys.stderr)
        send_email(
            sender=config["sender_email"],
            password=password,
            recipients=config["recipients"],
            subject=subject,
            html_body=html_body,
            plain_body=md_content,
        )
        print(f"Email sent successfully to: {', '.join(config['recipients'])}", file=sys.stderr)
    except smtplib.SMTPAuthenticationError:
        print("Error: Gmail authentication failed.", file=sys.stderr)
        print("Verify your GMAIL_APP_PASSWORD and sender_email are correct.", file=sys.stderr)
        print("Ensure 2-Step Verification is enabled and you're using an App Password.", file=sys.stderr)
        sys.exit(1)
    except smtplib.SMTPException as e:
        print(f"Error: SMTP error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: Failed to send email: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
