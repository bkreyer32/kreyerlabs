# Kreyer Labs

Public website for Kreyer Labs LLC. It is a static site for GitHub Pages at [kreyerlabs.com](https://kreyerlabs.com). `www.kreyerlabs.com` should open the same site: GitHub Pages redirects it to the apex when DNS for both names points at GitHub Pages. The `CNAME` file contains the apex domain only.

No build step is required to publish. GitHub Pages serves the files in the repository root. The site is HTML and CSS. It does not use JavaScript, cookies, analytics, external fonts, or third-party scripts, and it works with JavaScript disabled.

## Pages

| URL | File | Contents |
| --- | --- | --- |
| `/` | `index.html` | Home and about: the company, the founder, and the focus on careful, privacy-respecting iPhone apps |
| `/apps/` | `apps/index.html` | Train 21: Blackjack Trainer |
| `/privacy/` | `privacy/index.html` | Privacy policy for this website |
| `/train21/privacy/` | `train21/privacy/index.html` | Privacy policy for Train 21 |
| `/support/` | `support/index.html` | Company support |
| `/train21/support/` | `train21/support/index.html` | Train 21 support and FAQ |
| `/contact/` | `contact/index.html` | Email and mailing address |
| (unknown URL) | `404.html` | Not found. Paths inside this file are root-absolute so they still work when GitHub Pages serves it for a missing URL. |

Clean URLs are folders with `index.html`. `.nojekyll` is present so GitHub Pages does not run Jekyll.

## Contact email

The contact and support address is stored in one place:

`includes/contact-email.txt`

Current contact address: `brett@kreyerlabs.com`.

Every page shows that address from a `data-contact-email` span, including the footer, Contact, Support, both Train 21 pages, and both privacy policies. To change it:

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

## Checks

```bash
python3 scripts/check-site.py
```

The script checks that internal links and fragment ids resolve, that every page is reachable from the home page, that the footer matches, and that the contact address matches `includes/contact-email.txt`.

HTML and CSS can be checked with the [Nu Html Checker](https://validator.github.io/validator/):

```bash
java -jar vnu.jar --also-check-css --skip-non-html .
```

## GitHub Pages

1. In the repository settings, set Pages to deploy from the `main` branch, folder `/` (root).
2. Set the custom domain to `kreyerlabs.com`. That domain is already in `CNAME`.
3. At the DNS host, point the apex at GitHub Pages with all four `A` records and, if you want IPv6, all four `AAAA` records:

   - `185.199.108.153`
   - `185.199.109.153`
   - `185.199.110.153`
   - `185.199.111.153`
   - `2606:50c0:8000::153`
   - `2606:50c0:8001::153`
   - `2606:50c0:8002::153`
   - `2606:50c0:8003::153`

4. For `www`, add a `CNAME` record for `www.kreyerlabs.com` pointing at `bkreyer32.github.io`. Point it at that GitHub Pages host, not at `kreyerlabs.com`. With the apex set as the custom domain, GitHub Pages redirects `https://www.kreyerlabs.com` to `https://kreyerlabs.com`.
5. After the certificate is issued, turn on Enforce HTTPS.

Add the custom domain in the repository before changing DNS. Verify the domain so another GitHub repository cannot claim it.

## Brand files

Charcoal `#111827` and orange `#F97316`.

| File | Use |
| --- | --- |
| `assets/brand/logo-light.png` | Header. Transparent, for light backgrounds. |
| `assets/brand/logo-dark.png` | Footer. Transparent, for the charcoal background. |
| `assets/brand/logo-on-white.png` | Logo on a white plate. Used for the social preview image. |
| `assets/brand/logo-on-dark.png` | Logo on a charcoal plate. |
| `favicon.ico`, `assets/favicon-16.png`, `assets/favicon-32.png`, `apple-touch-icon.png` | Icons generated from the K mark in the logo. |

## Editing a page

Page copy lives in the HTML files. The header and footer are repeated on each page so the site does not need a build. If you change navigation or the footer, update every HTML file, including `404.html`. The contact address is the exception: change `includes/contact-email.txt` and run the apply script.
