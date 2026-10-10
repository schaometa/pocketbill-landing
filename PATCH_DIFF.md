# PATCH: blog post topbar relative hrefs

## Problem

Five posts under `/blog/posts/*` used relative topbar links:

- `href="../blog"` (All posts) resolved to `/blog/blog` → 404
- `href="../"` (Back to Home) resolved to `/blog/` instead of `/`

## Fix (plan A)

Replace with root-absolute hrefs matching the correct posts
(`the-last-mile-is-the-whole-product`, `nothing-plugged-in`):

```
href="/"     ← Back to Home
href="/blog" ← All posts
```

## Files changed

| File | Diff |
|---|---|
| `blog/posts/the-account-picker-that-picked-nothing.html` | `href="../"` → `href="/"`; `href="../blog"` → `href="/blog"` |
| `blog/posts/the-login-button-expo-go-could-never-show.html` | same |
| `blog/posts/write-so-an-ai-will-quote-you.html` | same |
| `blog/posts/one-topic-ten-posts.html` | same |
| `blog/posts/four-months-zero-readers.html` | same |

## Unchanged (already correct)

- `blog/posts/the-last-mile-is-the-whole-product.html`
- `blog/posts/nothing-plugged-in.html`
- `blog/posts/stop-free-trials-quietly-billing.html`
- `blog/posts/subscription-audit-10-minutes.html`

## Template check

`tools/` contains only `gen_og_cover.py`, `gen_web_icons.py`, `push_pocketbill.py`.
None generate a post topbar. No other generator/template in the repo emits
`href="../blog"`. Recurrence risk is copy-paste of an old post, not a template.

## Not done (out of scope)

- No `/blog/blog` page
- No Cloudflare Redirect
- No edits to unrelated pages (`index.html`, `blog.html`, legal pages, `_headers`)
- No git commit / push
