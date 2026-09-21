# PocketBill Landing Page

Static site for PocketBill — a local-first expense, asset and subscription tracker.

Live at https://pocketbill.readbuddyapp.com

## Contents

| File | Purpose |
|---|---|
| `index.html` | Polished SEO landing page (self-contained, inline SVG/CSS) |
| `privacy.html` | Privacy Policy |
| `terms.html` | Terms of Service |
| `delete-account.html` | Account & Data Deletion |
| `404.html` | Friendly 404 page |
| `og-cover.png` | Open Graph social share image (1200x630) |
| `styles.css` | Shared styles for the legal / support pages |
| `sitemap.xml` | XML sitemap — 4 pretty URLs for Search Console / Bing WMT submission |
| `robots.txt` | Custom robots file (overrides the Cloudflare default) with a `Sitemap:` directive |
| `_headers` | Cloudflare Pages response headers: HSTS, Referrer-Policy, nosniff |

## SEO notes

- Canonical URLs use the **pretty form** (`/privacy`, not `/privacy.html`). The `.html` forms 308-redirect to them, so always list the pretty form in `sitemap.xml` and `canonical`/`og:url`.
- All four indexable pages carry a self-referencing canonical, `robots: index, follow`, Open Graph and Twitter Card tags.
- `index.html` ships two JSON-LD blocks: `SoftwareApplication` (dual-tier offers) and `FAQPage`. When editing the visible FAQ copy, keep the `FAQPage` answers in sync.
- `aggregateRating` is intentionally omitted — no fabricated review scores.

## Deploy

Deployed via Cloudflare Pages connected to this repo (no build step). Push to `main` triggers an automatic deploy to <https://pocketbill.readbuddyapp.com>.