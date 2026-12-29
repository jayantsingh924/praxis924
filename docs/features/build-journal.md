# Build journal and Instagram slides

The public blog at `/blog`. Each post explains one shipped feature: how to use it, how it works,
and one idea a reader can reuse. Every post also carries a ready-made Instagram carousel.

## Add a post

1. Create `frontend/src/domains/marketing/blog/posts/<slug>.ts`. Copy a recent post as a start.
2. Import it in `frontend/src/domains/marketing/blog/index.ts` and add it to `POSTS`.
3. Rebuild the frontend. The page, slides, link card, sitemap entry and landing-page teaser
   all come from that one file.
4. Open the post, click **Share on Instagram**, and look at every slide.

`date` is the day the feature shipped, taken from git history. In `article`, use `~~~` for code
fences so the template literal needs no escaping.

## Writing rules

- Describe what the current code does. Check it before you write it down.
- Start with the reader's problem. Leave internal names (ADR numbers, class names) out.
- Label simplified code as simplified.
- Prompts, scoring parameters and anything else in the private `praxis924-core` repo stay out.

## Slides

| Slide | Source |
| --- | --- |
| Cover | `hook` and the `lucy` pose |
| Middle (3–4) | `slides`: `statement`, `steps`, `flow`, `compare` or `code` |
| Use this in your own work | `takeaway`, also shown on the page |
| Closing | the title and the site address |

A `flow` slide is also shown at the top of the post.

Slides are 1080×1350 (4:5) PNGs drawn by `next/og` in
`frontend/src/domains/marketing/share/slide-image.tsx` **at build time** and served from
`/blog/<slug>/slides/<n>.png`. They are not made in the browser: `html-to-image` could not load
the brand font, because the production CSP blocks fetching the Google Fonts stylesheet.

The renderer supports flexbox only, and it cannot decode WebP. That is why fonts (OFL licensed)
and PNG copies of Lucy sit in `share/assets/`. Text does not shrink to fit, so check long titles.

On phones the modal uses the system share sheet. Elsewhere it downloads a zip with the images and
`caption.txt`. Instagram has no web API for prefilling a caption, so it is copied by hand.

## Retire a post

Delete its file and add the slug to `RETIRED_POSTS` in `frontend/next.config.js`, pointing to the
post that replaces it. Old links then redirect.

## Tests

`cd frontend && npx playwright test e2e/build-journal.spec.ts` against a running frontend.
