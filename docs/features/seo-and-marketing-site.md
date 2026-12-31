# SEO & the public marketing site

How Praxis924 presents itself to search engines, social crawlers, and anyone who isn't logged in —
the landing page, the contact form, the legal pages, and every metadata surface behind them.

**Status:** shipped 2026-07-16 (branch `feat/seo-contact-and-legal`). Landed with production
verification against `https://praxis924.com`.

> **The one thing to know before touching any of this:** `NEXT_PUBLIC_SITE_URL` is a **build-time**
> value baked into the frontend image by CI. Get it wrong and the site tells Google to de-index
> itself, with a green deploy and no error anywhere. See [§5](#5-the-de-index-trap-read-this-first).

---

## 1. Why this exists

Before this, the public surface was: a good-looking landing page with `title: "Praxis924"`, a
one-line description, three `mailto:` links, and nothing else. No robots.txt, no sitemap, no OG
image, no structured data, no contact form, and `href="#"` on Terms/Privacy/Security.

The practical effect: Google couldn't discover lessons, sharing a link anywhere produced a bare URL
with no preview card, and a visitor who wasn't willing to open a mail client had no way to reach us.

## 2. What's on the public surface

| Route | Type | Purpose |
| --- | --- | --- |
| `/` | Server component + client half | Landing page. Metadata + JSON-LD live in `app/page.tsx`; all interactivity in `app/_components/landing-page.tsx`. |
| `/contact` | Server shell + client form | The contact form. Shell carries metadata + `ContactPage` JSON-LD. |
| `/privacy`, `/terms`, `/security` | Server components | Legal pages, all using `MarketingShell`. |
| `/learn`, `/learn/...`, `/learn/lessons/[id]` | Server half + client half | The free lessons. See §6a. |
| `/robots.txt` | `app/robots.ts` | Crawler directives. Origin-aware — see §5. |
| `/sitemap.xml` | `app/sitemap.ts` | Static routes + the live lesson catalogue. **Must stay `force-dynamic`** — see §6. |
| `/opengraph-image` | `app/opengraph-image.tsx` | 1200×630 social card, rendered by `next/og`. No external assets. |

### Key files

```
frontend/src/shared/lib/site.ts                    Single source of truth: SITE_URL, name, tagline,
                                            description, contact email, absoluteUrl()
frontend/src/app/layout.tsx                 Root metadata: metadataBase, title template, OG,
                                            Twitter, robots directives, verification tags
frontend/src/app/page.tsx                   Landing server shell + JSON-LD graphs
frontend/src/app/_components/landing-page.tsx   The client half (hooks, accordion, ticker)
frontend/src/app/_components/landing-faqs.ts    FAQ copy — shared by the accordion AND the JSON-LD
frontend/src/shared/layout/marketing-shell.tsx     Shared chrome for contact/legal pages
frontend/src/shared/layout/analytics.tsx           Plausible loader (conditional)
```

## 3. Why the landing page is split in two

`app/page.tsx` is a **server component**; the interactive parts live in `_components/landing-page.tsx`.
This isn't stylistic:

- A `"use client"` page can export **neither** `metadata` **nor** server-rendered JSON-LD.
- Crawlers don't execute client JS, so structured data injected client-side is invisible to them.
  It must be in the initial HTML.

**FAQ copy lives in `landing-faqs.ts`** and is imported by both the accordion and the `FAQPage`
JSON-LD graph. Structured data that doesn't match the visible page is a Google manual-action risk,
so the two must be physically incapable of drifting. Don't inline FAQ copy into either consumer.

## 4. Structured data (JSON-LD)

Emitted in the initial HTML of `/`:

| Graph | Job |
| --- | --- |
| `Organization` | The brand entity a knowledge panel attaches to. |
| `WebSite` | Site-level identity. |
| `WebApplication` | Category (`EducationalApplication`) + an `Offer` at price `0`. |
| `FAQPage` | Makes the FAQ eligible for an expandable rich result. |

`/contact` additionally emits `ContactPage`.

⚠️ The `WebApplication.offers` block claims **price: 0**. If billing ever ships, this must change in
the same commit as the pricing UI — structured data that overstates the page is a manual-action risk.

## 5. The de-index trap (read this first)

`robots.ts` decides production by origin:

```ts
const isProductionOrigin = SITE_URL.startsWith("https://") && !SITE_URL.includes("localhost")
// not production → { rules: [{ userAgent: "*", disallow: "/" }] }
```

This is deliberate — preview/staging origins must never compete with the real domain for ranking.
But it means **an unset or non-https `NEXT_PUBLIC_SITE_URL` ships a robots.txt that de-indexes the
entire site.**

And `NEXT_PUBLIC_*` is inlined at **build** time. The trap that makes this dangerous:

> **Production does not build on the box.** The server only downloads the images CI pushed to
> GHCR. Putting `NEXT_PUBLIC_SITE_URL` in the server's `.env` **does nothing at all** — the bundle
> was already compiled in CI, hours earlier.

The value that actually matters is the `build-args` on **`ci.yml` → "Build image (frontend)"**,
fed by the repo **variable** `NEXT_PUBLIC_SITE_URL` (Settings → Secrets and variables → Actions →
Variables). The `docker-compose.yml` → `frontend/Dockerfile` ARG chain only covers **local /
self-built** images.

### Guards in place

1. **CI hard-fails** ("Verify public site URL is configured") if the variable is unset or non-https.
   A failed build is recoverable; a silently de-indexed site is not.
2. **CD warns** post-deploy by curling the running container's `robots.txt` and checking for a
   blanket `Disallow: /`. The build-time guard can't know which image is actually running.

## 6. Why `sitemap.ts` is `force-dynamic`

It fetches the catalogue (technologies → frameworks → lessons) from the API. **The API is not
reachable from the Docker build network**, so if Next prerenders it, it bakes in the empty fallback —
static routes only — and serves that until the first ISR revalidation.

This was a real bug caught during verification: **8 URLs instead of 95**. Don't "optimise" it back to
static. Every fetch leg is individually failure-tolerant: if the backend is down the sitemap degrades
to its static routes rather than 500-ing (a sitemap that errors gets dropped wholesale by Search
Console, including the pages that were fine).

Server-to-server calls use `BACKEND_INTERNAL_URL` (default `http://backend:8000`), **not**
`NEXT_PUBLIC_API_URL` — the latter is the browser's view and is usually the relative `/api/v1`, which
is meaningless inside the container.

## 6a. Learn pages: the text must be in the HTML

Each learn route is a server `page.tsx` (metadata, structured data, a real 404, first paint) around
a client file (`learn-home.tsx`, `browse-view.tsx`, `lesson-view.tsx`) that re-reads with the
learner's token. Rules that keep it working:

- **`robots.txt` disallows `/api/`**, so a crawler that runs our JavaScript still cannot fetch a
  lesson. Until December 2026 the pages were client-only, and Google saw an empty shell.
- **A failed refresh must not blank the page**, for the same reason: crawlers always hit it.
- **No canonical in the root layout.** Pages inherit it, and a canonical of `/` tells Google the page
  is a copy of the home page. Every indexable page sets its own.
- **Only a real "not found" answer becomes a 404.** An API outage falls back to the client, because
  search engines drop pages that return 404.
- Server reads are anonymous (`curriculum/api/content-server.ts`) and cached for 5 minutes. A
  paywalled lesson would come back empty, so turning on `SUBSCRIPTION_ENFORCED` also removes lesson
  text from search.

`e2e/learn-seo.spec.ts` covers these.

## 7. Analytics

**Plausible**, loaded by `shared/layout/analytics.tsx`. Chosen over GA4 deliberately: it's cookieless and
anonymous, which is what lets the site run **without a consent banner** and keeps the privacy policy's
"no tracking cookies / no advertising trackers" claims true. GA4 would have required both a banner and
a data-sharing disclosure.

- Renders **nothing** unless `NEXT_PUBLIC_PLAUSIBLE_DOMAIN` is set — dev/preview builds make no
  third-party request and don't pollute production stats.
- `strategy="afterInteractive"` — analytics never sits on the critical path.
- `NEXT_PUBLIC_PLAUSIBLE_HOST` overrides the endpoint for self-hosted Plausible.

**If you swap the provider**, `/privacy` must change in the same commit, and a cookie-setting provider
almost certainly needs a consent banner for EU visitors.

## 8. Contact form

Learner-facing form at `/contact` → `POST /api/v1/contact` (`backend/app/domains/administration/api/contact.py`).
Unauthenticated, which drives every design decision:

- **Persist first, email second.** The DB row is the durable record; SMTP is best-effort (and a no-op
  without `SMTP_HOST`). A message is never lost because mail delivery is down.
- **Honeypot + per-IP (5/hr) + per-email (3/hr) rate limits + duplicate suppression** — and *all of
  them return the same success body* as a real submission. On a public endpoint a distinguishable
  rejection is a free oracle telling a bot exactly what to fix. Only schema violations surface as 422.
- **HTML-escaped at the call site.** `email_service._render_html` interpolates its inputs raw, and this
  is the one email built entirely from public, attacker-controlled input.
- **The ack email never echoes the submitted message.** Anyone can type a stranger's address into a
  public form; quoting attacker-supplied text would make the acknowledgement a delivery vehicle for it.
- Admin triage endpoints exist under `/contact/admin/messages` (no UI yet — reachable via `/docs`).

## 9. Legal pages

`/privacy`, `/terms`, `/security` are written against **what the code actually does**, not from a
template. Load-bearing facts they encode:

- Tutor / mock-interview / grading text is **sent to third-party LLM providers** (Groq, Gemini, HF,
  NVIDIA), and submitted code runs on a **third-party sandbox** (Wandbox). Both are called out with an
  explicit "don't paste secrets or employer code" warning.
- **Account deletion is a manual request** — documented that way because no self-serve delete endpoint
  exists (`users.py` has none; only admins can delete). This is why the landing page says "Free to walk
  away" and not "cancel anytime".
- `/security` lists what we **don't** have (no audit, no 2FA, no durability guarantee, no security
  team) rather than implying controls we lack.

⚠️ **If you change what's collected, where it's sent, or how long it's kept, these pages change in the
same commit.** A privacy policy describing a system you no longer run is worse than none.

`/terms` carries a visible, deliberate note that it is **not lawyer-reviewed**, and sets governing law
to India. The note stays until a lawyer actually reads it.

## 10. Configuration reference

All are `NEXT_PUBLIC_*` → **build-time**. For production they must be **repo variables** consumed by
`ci.yml`; the server's `.env` is irrelevant for all of them.

| Variable | Required? | Notes |
| --- | --- | --- |
| `NEXT_PUBLIC_SITE_URL` | **Yes** — CI fails without it | Public https origin, no trailing slash. Currently `https://praxis924.com`. |
| `NEXT_PUBLIC_PLAUSIBLE_DOMAIN` | No | Bare domain, no scheme. Unset = no analytics at all. |
| `NEXT_PUBLIC_PLAUSIBLE_HOST` | No | Self-hosted Plausible only. Defaults to `https://plausible.io`. |
| `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` | No | Search Console "HTML tag" token. Unset = tag omitted. |
| `NEXT_PUBLIC_BING_SITE_VERIFICATION` | No | Bing Webmaster token. Unset = tag omitted. |

Set one with: `gh variable set NEXT_PUBLIC_PLAUSIBLE_DOMAIN --body "praxis924.com"`

The chain, in order: **repo variable → `ci.yml` build-args → `frontend/Dockerfile` ARG+ENV → the
bundle**. Adding a new `NEXT_PUBLIC_*` means touching **all** of `.env.example`, `docker-compose.yml`,
`frontend/Dockerfile`, and `ci.yml` — miss `ci.yml` and it works locally and is empty in production.

## 11. Gotcha: `.gitignore` and `lib/` directories

The Python-template `lib/` rule in `.gitignore` was unanchored, so it matched **any** directory named
`lib` at any depth — including the frontend's `lib/` folder holding `site.ts` (now
`frontend/src/shared/lib/site.ts`), which every SEO surface imports. It would have been dropped from the commit: **builds locally, breaks in CI.**

Fixed by anchoring to `/lib/`. If you add a source directory whose name collides with a build-artifact
convention (`lib`, `build`, `dist`, `var`, `share`), run `git check-ignore -v <path>` before trusting
that it's committed.

## 12. Verification performed

Not "the build passed" — actually exercised:

- robots.txt with **both** origins: localhost → `Disallow: /`; `https://praxis924.com` → correct allow
  rules + sitemap + host.
- Sitemap: 8 URLs (backend down, degraded) → **95 URLs** with lessons after the `force-dynamic` fix.
- OG image: `200`, `image/png`, ~102 KB.
- JSON-LD in rendered HTML: all graphs present, 7 `Question` entries matching the 7 visible FAQs.
- Title template: `/contact` → `Contact · Praxis924`.
- Contact API: valid stored (with IP/UA) · honeypot dropped · duplicate swallowed · 422 on short input
  · both emails rendered correctly · full round trip through the running app.
- Analytics: set → correct `data-domain` + src; unset → zero references, zero third-party requests;
  no `Set-Cookie` either way.
- 149 backend tests pass.
- Live domain confirmed before baking it in: apex serves 200, cert SAN covers apex + www.

## 13. Pending

Tracked as one row in **[docs/backlog.md](../backlog.md)** — see that file for the canonical list.
Summary:

| Item | Priority | Blocker? |
| --- | --- | --- |
| `www` → apex 301 redirect in nginx (both currently serve 200 = duplicate content; canonical tags mitigate but don't fix) | Medium | No |
| Plausible account + set `NEXT_PUBLIC_PLAUSIBLE_DOMAIN` | Medium | No — analytics is simply inert until then |
| Search Console + Bing verification tokens | Medium | No |
| Lawyer review of `/terms` + `/privacy` | Low now, **High before paid plans or a real EU user base** | No |
| Self-serve account deletion + data export (privacy policy currently documents these as manual) | Low | No |
| Admin UI for contact messages (API exists, no UI) | Low | No |

## Related

- [docs/ops/production-deployment.md](../ops/production-deployment.md) — the deploy runbook
- [docs/ops/ci-cd-ghcr-offloading.md](../ops/ci-cd-ghcr-offloading.md) — why prod pulls instead of builds
- [docs/ops/nginx/praxis924.conf](../ops/nginx/praxis924.conf) — host-managed nginx (where the www
  redirect would go)
