#!/usr/bin/env python3
"""Validate internal links and the shared contact address."""

from html.parser import HTMLParser
from pathlib import Path
import os
import re
import sys
from urllib.parse import quote, unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
CONSULT_RE = re.compile(r"\bconsult", re.IGNORECASE)
NAV_RE = re.compile(
    r'<nav class="site-nav" aria-label="Primary">(.*?)</nav>',
    re.DOTALL,
)
FOOTER_RE = re.compile(r"<footer class=\"site-footer\">.*?</footer>", re.DOTALL)
HREF_RE = re.compile(r'href="([^"]*)"')
ARIA_RE = re.compile(r'href="([^"]*)"([^>]*)>')
SKIP_DIRS = {".git"}
TEXT_SUFFIXES = {".html", ".md", ".txt", ".css", ".xml"}
REQUIRED = [
    "index.html",
    "404.html",
    "apps/index.html",
    "privacy/index.html",
    "support/index.html",
    "contact/index.html",
    "custom-apps/index.html",
    "terms/index.html",
    "train21/privacy/index.html",
    "train21/support/index.html",
    "station-eight/privacy/index.html",
    "station-eight/support/index.html",
    "barnhaven/privacy/index.html",
    "barnhaven/support/index.html",
    "assets/css/site.css",
    "assets/brand/logo-light.png",
    "assets/brand/logo-dark.png",
    "favicon.ico",
    "apple-touch-icon.png",
    "CNAME",
    ".nojekyll",
    "includes/contact-email.txt",
    "includes/app-idea-mailto.txt",
    "robots.txt",
    "sitemap.xml",
]
CURRENT = {
    "index.html": "/",
    "apps/index.html": "/apps/",
    "privacy/index.html": "/privacy/",
    "support/index.html": "/support/",
    "contact/index.html": "/contact/",
    "custom-apps/index.html": "/custom-apps/",
    "apps/train-21/index.html": "/apps/train-21/",
    "apps/station-eight/index.html": "/apps/station-eight/",
    "apps/barnhaven/index.html": "/apps/barnhaven/",
    "updates/index.html": None,
    "updates/thanks/index.html": None,
    "terms/index.html": None,
    "train21/privacy/index.html": None,
    "train21/support/index.html": None,
    "station-eight/privacy/index.html": None,
    "station-eight/support/index.html": None,
    "barnhaven/privacy/index.html": None,
    "barnhaven/support/index.html": None,
    "404.html": None,
}
NAV_HREFS = [
    "/",
    "/apps/",
    "/apps/",
    "/apps/train-21/",
    "/apps/station-eight/",
    "/apps/barnhaven/",
    "/custom-apps/",
    "/privacy/",
    "/support/",
    "/contact/",
]
# Custom-app pages may describe the discovery offer. Other pages may not.
CONSULT_ALLOWED = {
    "custom-apps/index.html",
    "terms/index.html",
}
HOSTS = {"kreyerlabs.com", "www.kreyerlabs.com"}
# The app news signup is the only form on the site. It is a plain HTML form
# (method post, no script). Every other page keeps form-action 'none'.
SIGNUP_PAGES = {"index.html", "updates/index.html"}
SIGNUP_CSP = "form-action 'self' https://buttondown.com"
NO_FORM_CSP = "form-action 'none'"
SIGNUP_PLACEHOLDER = "https://PROVIDER_FORM_URL_PLACEHOLDER"
SIGNUP_ALLOWED_HOSTS = {"buttondown.com"}
# Provider redirect target. Not linked from the site, so it is exempt from the
# reachability check, and it is noindex like 404.html.
NOINDEX_PAGES = {"404.html", "updates/thanks/index.html"}
OFFSITE_HOSTS = {"barnhaven.app"}
# Short app URLs (/train21/, /station-eight/, /barnhaven/). GitHub Pages cannot
# send a server redirect and the CSP blocks scripts, so each is a small noindex
# page with a meta refresh and a visible link to the app page. Their canonical
# points at the app page, and they stay out of sitemap.xml. They
# have no header, footer, or contact block and are not linked from the site.
REDIRECT_PAGES = {
    "train21/index.html": "/apps/train-21/",
    "station-eight/index.html": "/apps/station-eight/",
    "barnhaven/index.html": "/apps/barnhaven/",
}
BANNED = (
    "googletagmanager",
    "google-analytics",
    "fonts.googleapis",
    "fonts.gstatic",
    "cdn.jsdelivr",
    "cloudflareinsights",
    "doubleclick",
    "facebook.net",
    "apps.apple.com",
)
# JSON-LD is data inside a script element. It is not executed, and the CSP
# keeps script-src 'none'. Only this exact opening tag is treated as data.
LDJSON_RE = re.compile(
    r'<script\s+type="application/ld\+json"\s*>.*?</script>',
    re.IGNORECASE | re.DOTALL,
)


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.h1 = 0
        self.images = []
        self.refs = []
        self.bad = []
        self.has_main = False
        self.contact_spans = 0
        self.stylesheets = []
        self.forms = []
        self.inputs = []
        self.labels = []
        self.buttons = 0

    def handle_starttag(self, tag, attrs):
        attr = {key: value for key, value in attrs}
        if "id" in attr and attr["id"]:
            self.ids.add(attr["id"])
        if tag == "h1":
            self.h1 += 1
        if tag == "main" and attr.get("id") == "content":
            self.has_main = True
        if tag == "img":
            self.images.append(attr)
        if tag == "span" and "data-contact-email" in attr:
            self.contact_spans += 1
        if tag == "script":
            script_type = (attr.get("type") or "").strip().lower()
            if script_type != "application/ld+json" or "src" in attr:
                self.bad.append(tag)
        elif tag == "form":
            self.forms.append(attr)
        elif tag == "input":
            self.inputs.append(attr)
        elif tag == "label" and attr.get("for"):
            self.labels.append(attr["for"])
        elif tag in {"iframe", "object", "embed"}:
            self.bad.append(tag)
        if tag == "button":
            self.buttons += 1
        for name, value in attrs:
            if value and name.startswith("on"):
                self.bad.append(name)
            if value and name in {"href", "src", "poster"}:
                self.refs.append((tag, name, value))
        if tag == "link" and attr.get("rel") == "stylesheet":
            self.stylesheets.append(attr.get("href", ""))


def err(errors, message):
    errors.append(message)


def load_email():
    raw = (ROOT / "includes" / "contact-email.txt").read_text(encoding="utf-8")
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    if len(lines) != 1 or EMAIL_RE.fullmatch(lines[0]) is None:
        return None
    if raw != lines[0] + "\n":
        return None
    return lines[0]


def html_files():
    files = []
    for path in ROOT.rglob("*.html"):
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        files.append(path)
    return sorted(files)


def public_path(path: Path) -> str:
    rel = path.relative_to(ROOT).as_posix()
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel


def file_for_url(path: str):
    if path in {"", "/"}:
        candidate = ROOT / "index.html"
        return candidate if candidate.is_file() else None
    parts = [part for part in unquote(path).split("/") if part]
    direct = ROOT.joinpath(*parts)
    if direct.is_file():
        return direct
    index = direct / "index.html"
    if index.is_file():
        return index
    return None


def parse_pages(files):
    parsed = {}
    for path in files:
        parser = PageParser()
        parser.feed(path.read_text(encoding="utf-8"))
        parsed[path] = parser
    return parsed


def check_links(errors, parsed):
    for path, parser in parsed.items():
        rel = path.relative_to(ROOT).as_posix()
        for tag, _name, value in parser.refs:
            if value.startswith(("mailto:", "tel:")):
                if value.startswith("mailto:"):
                    address = value[7:].split("?", 1)[0]
                    if address != load_email():
                        err(errors, f"{rel} has a mailto address that is not the shared contact address.")
                continue
            if value.lower().startswith("javascript:"):
                err(errors, f"{rel} has a javascript URL.")
                continue
            parsed_url = urlparse(value)
            if parsed_url.scheme in {"http", "https"}:
                if parsed_url.netloc not in HOSTS:
                    if parsed_url.netloc in OFFSITE_HOSTS:
                        continue
                    err(errors, f"{rel} links off the site: {value}")
                    continue
                target_path = parsed_url.path or "/"
                fragment = parsed_url.fragment
            elif value.startswith("#"):
                target_path = public_path(path)
                fragment = value[1:]
            elif value.startswith("/"):
                target_path = value.split("#", 1)[0] or "/"
                fragment = value.split("#", 1)[1] if "#" in value else ""
            else:
                err(errors, f"{rel} uses a relative URL ({value}); use a root path.")
                continue
            target = file_for_url(target_path)
            if target is None:
                err(errors, f"{rel} links to a missing page: {value}")
                continue
            if fragment and fragment not in parsed.get(target, parser).ids and target in parsed:
                err(errors, f"{rel} links to a missing id #{fragment} on {target.relative_to(ROOT).as_posix()}")
            elif fragment and target not in parsed:
                err(errors, f"{rel} links to #{fragment} on a non-HTML file.")


def check_redirect_page(errors, rel, parser, text):
    """A short app URL must refresh to its app page and point its canonical there."""
    target = REDIRECT_PAGES[rel]
    refresh = f'<meta http-equiv="refresh" content="0; url={target}">'
    if refresh not in text:
        err(errors, f"{rel} is missing the meta refresh to {target}.")
    if f'<link rel="canonical" href="https://kreyerlabs.com{target}">' not in text:
        err(errors, f"{rel} must set its canonical to https://kreyerlabs.com{target}.")
    if 'name="robots" content="noindex"' not in text:
        err(errors, f"{rel} should be noindex.")
    if not re.search(r"<title>[^<]+</title>", text):
        err(errors, f"{rel} is missing a title.")
    if ("a", "href", target) not in parser.refs:
        err(errors, f"{rel} is missing a visible link to {target}.")
    if not (ROOT / target.strip("/") / "index.html").is_file():
        err(errors, f"{rel} redirects to a missing page: {target}")
    if parser.h1 != 1:
        err(errors, f"{rel} has {parser.h1} h1 elements.")
    if not parser.has_main:
        err(errors, f"{rel} is missing <main id=\"content\">.")
    if parser.bad:
        err(errors, f"{rel} contains disallowed markup: {', '.join(parser.bad)}")
    if 'lang="en"' not in text:
        err(errors, f"{rel} is missing lang=\"en\".")
    if "viewport" not in text:
        err(errors, f"{rel} is missing a viewport meta tag.")
    if "/assets/css/site.css" not in parser.stylesheets:
        err(errors, f"{rel} does not use the site stylesheet.")
    check_forms(errors, rel, parser, text)


def check_structure(errors, parsed, email):
    footers = {}
    for path, parser in parsed.items():
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        if rel in REDIRECT_PAGES:
            check_redirect_page(errors, rel, parser, text)
            continue
        if parser.h1 != 1:
            err(errors, f"{rel} has {parser.h1} h1 elements.")
        if not parser.has_main:
            err(errors, f"{rel} is missing <main id=\"content\">.")
        if parser.bad:
            err(errors, f"{rel} contains disallowed markup: {', '.join(parser.bad)}")
        if parser.contact_spans < 1:
            err(errors, f"{rel} is missing the shared contact address.")
        if email not in text:
            err(errors, f"{rel} does not show the contact address.")
        if "© 2026 Kreyer Labs LLC" not in text and "&copy; 2026 Kreyer Labs LLC" not in text:
            err(errors, f"{rel} is missing the copyright line.")
        if "8401 Mayland Dr #10199" not in text or "Richmond, VA 23294" not in text:
            err(errors, f"{rel} is missing the mailing address.")
        for href in ("/privacy/", "/support/", "/contact/"):
            if f'href="{href}"' not in text:
                err(errors, f"{rel} is missing a link to {href}.")
        if "/assets/css/site.css" not in parser.stylesheets:
            err(errors, f"{rel} does not use the site stylesheet.")
        if 'lang="en"' not in text:
            err(errors, f"{rel} is missing lang=\"en\".")
        if "viewport" not in text:
            err(errors, f"{rel} is missing a viewport meta tag.")
        for image in parser.images:
            if "alt" not in image:
                err(errors, f"{rel} has an image without alt text.")
            if not image.get("src"):
                err(errors, f"{rel} has an image without a src.")
        if rel not in NOINDEX_PAGES and 'name="robots" content="noindex"' in text:
            err(errors, f"{rel} is marked noindex.")
        if rel in NOINDEX_PAGES and 'name="robots" content="noindex"' not in text:
            err(errors, f"{rel} should be noindex.")
        check_forms(errors, rel, parser, text)
        if rel != "404.html":
            canonical = f"https://kreyerlabs.com{public_path(path)}"
            if f'rel="canonical" href="{canonical}"' not in text:
                err(errors, f"{rel} has a missing or wrong canonical URL.")
        match = NAV_RE.search(text)
        if not match:
            err(errors, f"{rel} is missing the primary navigation.")
        else:
            hrefs = HREF_RE.findall(match.group(1))
            if hrefs != NAV_HREFS:
                err(errors, f"{rel} primary navigation links are {hrefs}.")
            current = [href for href, rest in ARIA_RE.findall(match.group(1)) if 'aria-current="page"' in rest]
            expected = CURRENT[rel]
            if expected is None and current:
                err(errors, f"{rel} should not mark a primary nav item as the current page.")
            if expected is not None and current != [expected]:
                err(errors, f"{rel} should mark {expected} as the current page, found {current}.")
        footer = FOOTER_RE.search(text)
        if not footer:
            err(errors, f"{rel} is missing the site footer.")
        else:
            footers[rel] = footer.group(0)
    unique = set(footers.values())
    if len(unique) != 1:
        err(errors, "Footers are not identical across pages.")


CSP_RE = re.compile(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)"')


def check_forms(errors, rel, parser, text):
    """Only the app news signup may have a form, and only with the narrow CSP."""
    match = CSP_RE.search(text)
    csp = match.group(1) if match else ""
    if "script-src 'none'" not in csp:
        err(errors, f"{rel} must keep script-src 'none' in its content security policy.")
    if rel not in SIGNUP_PAGES:
        if parser.forms or parser.inputs or parser.buttons:
            err(errors, f"{rel} has a form control but is not a signup page.")
        if NO_FORM_CSP not in csp:
            err(errors, f"{rel} must keep {NO_FORM_CSP} in its content security policy.")
        return
    if SIGNUP_CSP not in csp:
        err(errors, f"{rel} must use {SIGNUP_CSP} in its content security policy.")
    if len(parser.forms) != 1:
        err(errors, f"{rel} must have exactly one signup form, found {len(parser.forms)}.")
        return
    form = parser.forms[0]
    if (form.get("method") or "").lower() != "post":
        err(errors, f"{rel} signup form must use method=post.")
    for banned in ("target", "onsubmit", "enctype"):
        if banned in form:
            err(errors, f"{rel} signup form must not set {banned}.")
    action = form.get("action") or ""
    if action == SIGNUP_PLACEHOLDER:
        print(f"WARNING: {rel} still has the signup placeholder action. Do not publish until it is replaced.")
        if os.environ.get("REQUIRE_LIVE_SIGNUP"):
            err(errors, f"{rel} signup form action is still the placeholder.")
    else:
        host = urlparse(action)
        if host.scheme != "https" or host.netloc not in SIGNUP_ALLOWED_HOSTS:
            err(errors, f"{rel} signup form action must be https on {sorted(SIGNUP_ALLOWED_HOSTS)}.")
    emails = [i for i in parser.inputs if (i.get("type") or "").lower() == "email"]
    if len(emails) != 1 or "required" not in emails[0]:
        err(errors, f"{rel} signup form needs one required email input.")
    elif emails[0].get("id") not in parser.labels:
        err(errors, f"{rel} signup email input needs a visible label.")
    others = [i for i in parser.inputs if (i.get("type") or "").lower() != "email"]
    if others or parser.buttons != 1:
        err(errors, f"{rel} signup form must be one email input and one submit button.")
    if 'name="referrer" content="same-origin"' not in text:
        err(errors, f"{rel} should set the referrer policy to same-origin so the provider receives a valid Origin.")


def check_reachable(errors, parsed):
    start = ROOT / "index.html"
    seen = set()
    stack = [start]
    while stack:
        path = stack.pop()
        if path in seen or path not in parsed:
            continue
        seen.add(path)
        for _tag, _name, value in parsed[path].refs:
            if value.startswith(("mailto:", "tel:", "http:", "https:", "javascript:")):
                parsed_url = urlparse(value)
                if parsed_url.scheme in {"http", "https"} and parsed_url.netloc in HOSTS:
                    target = file_for_url(parsed_url.path or "/")
                else:
                    continue
            elif value.startswith("/"):
                target = file_for_url(value.split("#", 1)[0] or "/")
            else:
                continue
            if target in parsed:
                stack.append(target)
    for path in parsed:
        rel = path.relative_to(ROOT).as_posix()
        if rel in NOINDEX_PAGES or rel in REDIRECT_PAGES:
            continue
        if path not in seen:
            err(errors, f"{rel} is not reachable from the home page.")


def check_files(errors, email):
    for rel in REQUIRED:
        if not (ROOT / rel).exists():
            err(errors, f"Missing {rel}.")
    cname = (ROOT / "CNAME").read_text(encoding="utf-8")
    if cname.strip() != "kreyerlabs.com" or "\n" in cname.strip():
        err(errors, "CNAME must contain exactly kreyerlabs.com.")
    if cname != "kreyerlabs.com\n":
        err(errors, "CNAME must be a single line containing kreyerlabs.com.")
    if (ROOT / ".nojekyll").stat().st_size != 0:
        err(errors, ".nojekyll should be an empty file.")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    if email not in readme:
        err(errors, "README does not mention the contact address.")
    if "includes/contact-email.txt" not in readme or "apply-contact-email.py" not in readme:
        err(errors, "README does not explain how to change the contact address.")
    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    for loc in re.findall(r"<loc>([^<]+)</loc>", sitemap):
        parsed = urlparse(loc)
        if parsed.scheme != "https" or parsed.netloc != "kreyerlabs.com":
            err(errors, f"Sitemap URL is not on the apex domain: {loc}")
            continue
        if file_for_url(parsed.path or "/") is None:
            err(errors, f"Sitemap URL does not match a page: {loc}")
        for redirect_rel in REDIRECT_PAGES:
            if (parsed.path or "/") == public_path(ROOT / redirect_rel):
                err(errors, f"Sitemap lists a redirect page: {loc}")
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.suffix not in TEXT_SUFFIXES and path.name not in {"CNAME", "robots.txt"}:
            continue
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT).as_posix()
        for found in EMAIL_RE.findall(text):
            if found != email:
                err(errors, f"{rel} contains a different email address ({found}).")
        if (
            path.suffix in {".html", ".md"}
            and rel not in CONSULT_ALLOWED
            and CONSULT_RE.search(text)
        ):
            err(errors, f"{rel} mentions a disallowed offering.")
        lowered = text.lower()
        for token in BANNED:
            if token in lowered:
                err(errors, f"{rel} references {token}.")
        if "<script" in LDJSON_RE.sub("", text).lower():
            err(errors, f"{rel} contains a script tag.")


def check_app_idea_mailto(errors, parsed, email):
    """The prefilled Request an app body has one source file."""
    path = ROOT / "includes" / "app-idea-mailto.txt"
    raw = path.read_text(encoding="utf-8")
    if raw == "" or not raw.endswith("\n"):
        err(errors, "includes/app-idea-mailto.txt must be the email body and end with a newline.")
        return
    expected = (
        f"mailto:{email}?subject={quote('App idea', safe='')}"
        f"&body={quote(raw, safe='')}"
    )
    if len(expected) > 1800:
        err(errors, f"The Request an app mailto href is {len(expected)} characters. Keep it at or under 1800.")
    page = ROOT / "custom-apps" / "index.html"
    parser = parsed.get(page)
    if parser is None:
        err(errors, "custom-apps/index.html is missing, so the Request an app mailto was not checked.")
        return
    found = [value for _tag, _name, value in parser.refs if value.startswith("mailto:") and "subject=" in value]
    if found != [expected]:
        err(errors, "The Request an app mailto does not match includes/app-idea-mailto.txt. Run python3 scripts/apply-app-idea-mailto.py.")


def main():
    errors = []
    email = load_email()
    if email is None:
        err(errors, "includes/contact-email.txt must be exactly one address on one line.")
        email = ""
    missing = [rel for rel in REQUIRED if not (ROOT / rel).exists()]
    if missing:
        for rel in missing:
            err(errors, f"Missing {rel}.")
        print("\n".join(errors))
        sys.exit(1)
    files = html_files()
    known = {Path(rel).as_posix() for rel in CURRENT} | set(REDIRECT_PAGES)
    found = {path.relative_to(ROOT).as_posix() for path in files}
    if found != known:
        err(errors, f"Unexpected HTML files: {sorted(found - known)} missing {sorted(known - found)}")
    parsed = parse_pages(files)
    check_links(errors, parsed)
    check_app_idea_mailto(errors, parsed, email)
    check_structure(errors, parsed, email)
    check_reachable(errors, parsed)
    check_files(errors, email)
    if errors:
        print(f"{len(errors)} problem(s):")
        for problem in errors:
            print(f"- {problem}")
        sys.exit(1)
    print(f"OK: {len(files)} pages, links resolved, contact address is {email}.")


if __name__ == "__main__":
    main()
