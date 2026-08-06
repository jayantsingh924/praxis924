# The Journey — Implementation Plan (v5 approved, 2026-08-07)

> **Owner's condition, verbatim:** *"Prototype ka pixel-perfect implementation mat karo.
> Prototype ki philosophy implement karo."* This plan maps the philosophy onto the
> systems that exist — and says plainly where the prototype promises something the
> data cannot yet honestly deliver.
>
> **No code until the owner approves this plan.**

## 0. The philosophy being implemented (not the pixels)

1. The page is **one spine** — past above, THE CHAPTER on the line, future flowing out.
   No sections, no cards, no boundary between hero and journey.
2. The learner reads **their story in tense** — learned / are building / will secure.
3. **One call to action** on the whole page: `Continue →` (text CTA, not a button).
4. Exactly **one motion**: the breathing dot.
5. History is **memory** — invisible until the past is touched.
6. The journey **never ends** — the far future softens; the page closes with
   *"The journey continues…"*, never with completion.
7. Never weeks. Never backend nouns. (ADR 0031 + Amendment 1.)
8. The defining test: the learner leaves feeling they **advanced through** a
   curriculum, not viewed one.

## 1. Honesty ledger — prototype line → real data

| Prototype element | Source today | Status |
|---|---|---|
| Chapter name, position ("4 / 6") | `/learner/state` (path progress, ancestry) | ✅ exists |
| Today's steps in the chapter | `/mentor/mission` items (narrative render) | ✅ exists |
| Observation line ("Today you'll make your first endpoint") | v1: Lucy template over mission item 1 — *"Today: Dependency Injection."* The aspirational phrasing ("your first endpoint") needs **outcome metadata** | ⚠️ v1 plain, upgrade gated |
| Past/future **identity lines** ("You learned to read Python", "Next, you'll secure them") | **DOES NOT EXIST** — this is Outcome/Unlocks metadata (LJX-R4: generator owns it) | 🔒 gated — see §2 |
| "Estimated 18 min" per step | measured velocity effort (ADR 0030 S1), confidence-gated | ✅ exists (renders only when confident) |
| "You'll use this again in Authentication" | skill-edge / curriculum connection metadata | 🔒 gated (tagging ~16%) — future |
| Memory specks + facts | `/progress/calendar` facts per past path | ✅ exists |
| Path sequence (past/current/future paths) | `/learner/state` unlocks order | ✅ exists |

## 2. The identity-line decision (owner call needed — the plan's ONE open question)

The identity lines are the prototype's soul, and the metadata does not exist. Options:

- **(a) Owner-authored now.** ~10 published paths today — the owner writes one past-tense
  achievement line and one future-tense hope line per path (an hour of writing). Ships
  with full soul; the generator takes over when LJX-R4 metadata lands.
- **(b) Silence until metadata.** Nodes render name-only. Honest, but the page loses
  its biggest emotional device for months.

**Recommendation: (a).** It is real content authored by a human — no honesty rule is
violated, and the craft survives contact with production.

## 3. Slices

- **J1 — The page.** Replace the current `/roadmap` body with the spine: past nodes →
  chapter (name, identity, observation, `Continue →`, Today steps, `Today · 4 / 6`) →
  future nodes → soft ending line. Consumes `/learner/state` + `/mentor/mission` +
  velocity effort. Deletes from this page: `MissionToday`, `YourPlan`, the position
  strip, the week accordion, `LearningCalendar` (component survives for the future
  Progress page). Regenerate/Customize move to a quiet utility row at page end.
- **J2 — Craft.** Serif voice (Lucy's face never used for UI text), curved SVG rail,
  breathing dot (the only animation; `prefers-reduced-motion` kills it), scroll memory
  (open at the chapter via anchor + `sessionStorage`), hover-revealed memory specks.
- **J3 — Copy plumbing.** Identity lines per §2; Lucy narrator templates (no "I",
  tense-locked); "The journey continues…" ending; sidebar/header rename **"Your
  Journey"**.
- **J4 — Verification & ship.** Local Docker + screenshots (desktop/375px; fresh,
  mid-path, weekend-rhythm learners) → **the owner's 5-second stranger test** →
  owner approval → push → CI → prod verify.

Each slice lands through the local-first gate. e2e: the existing mission-execution spec
is rewritten to the new page (one CTA, chapter present, no "Week" text anywhere —
a literal `expect(page.locator('text=/Week \\d/')).toHaveCount(0)`).

## 4. What this retires

`MissionToday` (journey copy — the dashboard line stays) · `YourPlan` UI + name ·
the week accordion · the journey-page calendar mount · "Learning Journey" as the
external name (→ **"Your Journey"**).

## 5. Risks stated plainly

- The chapter's Today steps come from the mission; on a day the mission is empty
  (all done), the chapter shows its settled state and the observation line goes quiet —
  never invented filler (Article V).
- Scroll memory must not fight deep-links; anchors win over restored positions.
- The 30-minute-stale prototype instinct will be to add back chrome (progress %, labels,
  more buttons). The defining sentence in ADR 0031 Amendment 1 is the review gate.
