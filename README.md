# Kreyer Labs

Public website for Kreyer Labs LLC. It is a static site for GitHub Pages at [kreyerlabs.com](https://kreyerlabs.com). `www.kreyerlabs.com` should open the same site: GitHub Pages redirects it to the apex when DNS for both names points at GitHub Pages. The `CNAME` file contains the apex domain only.

No build step is required to publish. GitHub Pages serves the files in the repository root. The site is HTML and CSS. It does not use JavaScript, cookies, analytics, external fonts, or third-party scripts, and it works with JavaScript disabled. The home page includes one JSON-LD Organization block for crawlers. That block is data, and the content security policy still sets `script-src 'none'`.

## Pages

| URL | File | Contents |
| --- | --- | --- |
| `/` | `index.html` | Home: the apps, the company, and a link to custom-app work |
| `/apps/` | `apps/index.html` | Train 21, Station Eight, and Barnhaven |
| `/apps/train-21/` | `apps/train-21/index.html` | Train 21: Blackjack Trainer |
| `/apps/station-eight/` | `apps/station-eight/index.html` | Station Eight |
| `/apps/barnhaven/` | `apps/barnhaven/index.html` | Barnhaven |
| `/custom-apps/` | `custom-apps/index.html` | $500 discovery, credited toward a build within 60 days. Fixed-price builds: custom quote based on scope. Optional monthly care plan from $150/month |
| `/terms/` | `terms/index.html` | Custom App Request Terms |
| `/privacy/` | `privacy/index.html` | Privacy policy for this website |
| `/train21/privacy/` | `train21/privacy/index.html` | Privacy policy for Train 21 |
| `/station-eight/privacy/` | `station-eight/privacy/index.html` | Privacy policy for Station Eight |
| `/barnhaven/privacy/` | `barnhaven/privacy/index.html` | Privacy policy for Barnhaven |
| `/support/` | `support/index.html` | Help for people using the apps |
| `/train21/support/` | `train21/support/index.html` | Train 21 support and FAQ |
| `/station-eight/support/` | `station-eight/support/index.html` | Station Eight support and FAQ |
| `/barnhaven/support/` | `barnhaven/support/index.html` | Barnhaven support and FAQ |
| `/updates/` | `updates/index.html` | App news by email: what the list is, how it works, and the signup form |
| `/updates/thanks/` | `updates/thanks/index.html` | Check your email. Noindex. The email provider redirects here after signup and after confirmation |
| `/contact/` | `contact/index.html` | Email, custom app ideas, and the mailing address |
| (unknown URL) | `404.html` | Not found. Paths inside this file are root-absolute so they still work when GitHub Pages serves it for a missing URL. |

Clean URLs are folders with `index.html`. `.nojekyll` is present so GitHub Pages does not run Jekyll.

## Contact email

The contact and support address is stored in one place:

`includes/contact-email.txt`

Current contact address: `brett@kreyerlabs.com`.

Every page shows that address from a `data-contact-email` span, including the footer, Contact, Support, Custom Apps, Custom App Terms, the Train 21, Station Eight, and Barnhaven privacy and support pages, and the website privacy policy. The custom apps page also uses that address in a `mailto:` link with the subject `App idea`. The prefilled prompts for that email are only in `includes/app-idea-mailto.txt`. After editing them, run `python3 scripts/apply-app-idea-mailto.py`. The Custom App Request Terms are only in `terms/index.html`. To change the address:

1. Replace the address in `includes/contact-email.txt`. The file should contain only the new address, then a newline.
2. From the repository root, run `python3 scripts/apply-contact-email.py`.
3. Commit the text file and the updated HTML and README.

Do not type a different address into a page by hand. `python3 scripts/check-site.py` fails if any page, the README, or a `mailto:` link drifts from the text file.

## Preview

From the repository root:

```bash
python3 -m http.server 8080
```

Open `http://127.0.0.1:8080/`. Root-absolute links such as `/assets/css/site.css` need the server to be rooted at this directory.

## App news signup

The home page (`#updates`) and `/updates/` have a plain HTML signup form. It has no script, so it works with `script-src 'none'`. The browser posts the email address straight to the email provider.

Status: **wired to Buttondown, still a draft.** Brett created the Buttondown account (username `kreyerlabs`). Both forms now post to `https://buttondown.com/api/emails/embed-subscribe/kreyerlabs`, the same action as the subscribe form on `https://buttondown.com/kreyerlabs`. The pull request is still a draft and unmerged.

Before going live:

1. Do one test signup with a throwaway address and confirm the confirmation email arrives.
2. Check the redirect. In Buttondown, **Settings → Subscribing → Redirects** has **After subscribing** and **After confirming**. Set both to `https://kreyerlabs.com/updates/thanks/` so people come back to our page.
3. Review the privacy-page email-list wording (the `DRAFT for Brett` comment) and remove that comment.
4. Run `REQUIRE_LIVE_SIGNUP=1 python3 scripts/check-site.py`.
5. Merge only after Brett's yes.

Only the two signup pages allow `form-action 'self' https://buttondown.com`. Every other page keeps `form-action 'none'`, and `scripts/check-site.py` enforces that. The signup pages use `referrer` `same-origin` instead of `no-referrer` so the browser still sends a valid `Origin` header with the post and sends no referrer to other sites.

`REQUIRE_LIVE_SIGNUP=1` makes `scripts/check-site.py` fail if a form action is still the old placeholder `https://PROVIDER_FORM_URL_PLACEHOLDER`.

## Checks

```bash
python3 scripts/check-site.py
```

The script checks that internal links and fragment ids resolve, that every page is reachable from the home page, that the footer matches, and that the contact address matches `includes/contact-email.txt`, and that the signup form appears only on the two signup pages with the narrow content security policy.

HTML and CSS can be checked with the [Nu Html Checker](https://validator.github.io/validator/):

```bash
java -jar vnu.jar --also-check-css --skip-non-html .
```

## Domain

GitHub Pages is enabled for this repository and uses `kreyerlabs.com` (`CNAME`).

For `www.kreyerlabs.com`, the DNS host needs a `CNAME` record for `www` pointing at `bkreyer32.github.io`, not at `kreyerlabs.com`. The apex needs these `A` records, and these `AAAA` records for IPv6:

- `185.199.108.153`
- `185.199.109.153`
- `185.199.110.153`
- `185.199.111.153`
- `2606:50c0:8000::153`
- `2606:50c0:8001::153`
- `2606:50c0:8002::153`
- `2606:50c0:8003::153`

With both names pointed at GitHub Pages, `https://www.kreyerlabs.com` redirects to `https://kreyerlabs.com`. Enforce HTTPS in the repository settings once the certificate is available.

## Brand files

Charcoal `#111827` and orange `#F97316`.

| File | Use |
| --- | --- |
| `assets/brand/logo-light.png` | Transparent wordmark for light backgrounds. |
| `assets/brand/logo-dark.png` | Header and footer. Transparent wordmark for the dark theme. |
| `assets/brand/logo-on-white.png` | Logo on a white plate. |
| `assets/brand/logo-on-dark.png` | Logo on a charcoal plate. |
| `assets/brand/og.png` | 1200×630 Open Graph image. The logo on the dark site background. |
| `favicon.ico`, `assets/favicon-16.png`, `assets/favicon-32.png`, `apple-touch-icon.png` | Icons generated from the K mark in the logo. |

## Editing a page

Page copy lives in the HTML files. The header and footer are repeated on each page so the site does not need a build. If you change navigation or the footer, update every HTML file, including `404.html`. The contact address is the exception: change `includes/contact-email.txt` and run the apply script.
