#!/usr/bin/env python3
"""Copy includes/app-idea-mailto.txt into the Request an app link.

That text file is the only copy of the prompts. This script URL-encodes it
as the body of the custom-apps mailto link. The address comes from
includes/contact-email.txt.
"""

from html import escape
from pathlib import Path
from urllib.parse import quote
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
BUTTON_RE = re.compile(r'(<a class="button" href=")mailto:[^"]*(">\s*Request an app</a>)')


def load_email() -> str:
    raw = (ROOT / "includes" / "contact-email.txt").read_text(encoding="utf-8")
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    if len(lines) != 1 or EMAIL_RE.fullmatch(lines[0]) is None or raw != lines[0] + "\n":
        sys.exit("includes/contact-email.txt must be exactly one address on one line.")
    return lines[0]


def mailto_href(email: str, body: str) -> str:
    return f"mailto:{email}?subject={quote('App idea', safe='')}&body={quote(body, safe='')}"


def main() -> None:
    email = load_email()
    body_path = ROOT / "includes" / "app-idea-mailto.txt"
    body = body_path.read_text(encoding="utf-8")
    if body == "" or not body.endswith("\n"):
        sys.exit("includes/app-idea-mailto.txt must be the email body and end with a newline.")
    href = mailto_href(email, body)
    page_path = ROOT / "custom-apps" / "index.html"
    page = page_path.read_text(encoding="utf-8")
    updated, count = BUTTON_RE.subn(rf"\1{escape(href, quote=True)}\2", page, count=1)
    if count != 1:
        sys.exit("custom-apps/index.html needs exactly one Request an app mailto button.")
    if updated != page:
        page_path.write_text(updated, encoding="utf-8")
        print(f"Updated custom-apps/index.html ({len(href)} character mailto href).")
    else:
        print(f"Already current ({len(href)} character mailto href).")
    if len(href) > 1800:
        sys.exit(f"The mailto href is {len(href)} characters. Keep it at or under 1800.")


if __name__ == "__main__":
    main()
