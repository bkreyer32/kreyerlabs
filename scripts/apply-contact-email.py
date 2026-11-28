#!/usr/bin/env python3
"""Rewrite the site contact address from includes/contact-email.txt.

The text file is the only address to edit. This script copies it into every
HTML span marked data-contact-email and into any other occurrence in the
HTML pages and the README.
"""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "includes" / "contact-email.txt"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
SPAN_RE = re.compile(
    r'<span\s+data-contact-email\s*>\s*<a\s+href="mailto:[^"]*"\s*>[^<]*</a>\s*</span>',
    re.IGNORECASE,
)


def load_email() -> str:
    raw = SOURCE.read_text(encoding="utf-8")
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    if len(lines) != 1 or EMAIL_RE.fullmatch(lines[0]) is None:
        sys.exit(f"{SOURCE.relative_to(ROOT)} must contain exactly one email address.")
    return lines[0]


def span(email: str) -> str:
    return f'<span data-contact-email><a href="mailto:{email}">{email}</a></span>'


def rewrite(text: str, email: str) -> str:
    updated = EMAIL_RE.sub(email, text)
    return SPAN_RE.sub(span(email), updated)


def main() -> None:
    email = load_email()
    targets = [path for path in ROOT.rglob("*") if path.suffix in {".html", ".md"} and path.is_file()]
    changed = []
    for path in sorted(targets):
        original = path.read_text(encoding="utf-8")
        updated = rewrite(original, email)
        if updated != original:
            path.write_text(updated, encoding="utf-8")
            changed.append(path.relative_to(ROOT).as_posix())
    if changed:
        print("Updated:")
        for name in changed:
            print(f"  {name}")
    else:
        print(f"Already using {email}.")


if __name__ == "__main__":
    main()
