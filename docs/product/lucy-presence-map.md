# Lucy Presence Map

**Status:** FROZEN. The complete mapping from a mentor state to Lucy's visual state.
**Date:** 2026-07-30
**Implements:** [`lucy-expression.tsx`](../../frontend/src/domains/mentor/components/lucy-expression.tsx)

> **Lucy is an application-level design system asset, not a feature asset.**
> She is not Chat's property, not the Dashboard's, not Mentor OS's. Any surface that
> represents her goes through `LucyExpression`, so there is exactly one place that
> decides what she looks like.

---

## §0 — The expression lifecycle

Where an expression comes from. One direction, no shortcuts:

```text
Mentor OS
    │
    ▼
Mentor state          what is actually true right now (semantic, never visual)
    │
    ▼
Presence map (§1)     THIS document — the only state → expression table
    │
    ▼
LucyExpression        artwork + render path
    │
    ▼
UI
```

> **No screen may select a Lucy expression directly. Screens express mentor state,
> not artwork. The presence map resolves the artwork.**

`<LucyExpression expression="celebration" />` in a surface component is a violation
**even when the mapping happens to be correct today**: it copies one row of §1 into a
call site, so the day `lesson_complete` changes its expression, thirty screens need
touching instead of one table. A surface asserts a mentor state; which artwork that
state wears is this document's decision, projected into code exactly once.

**Code status (2026-07-30, evening):** the resolver **exists** —
[`domains/mentor/lib/lucy-presence-map.ts`](../../frontend/src/domains/mentor/lib/lucy-presence-map.ts) projects §1
(`expressionFor(mentorState)`) and §2a (`settleExpression`). Both former direct call
sites are migrated: `lucy-host.tsx` asserts `greeting` / `daily_plan`;
`onboarding/page.tsx` asserts `greeting` (welcome beat) and `unprompted_question`
(acks). **No surface component may write `expression="…"` with a literal again** — a
new surface names its mentor state and calls the resolver.

---

## §1 — The map

One expression per mentor state. **No state gets two, and no expression is decorative.**

| Mentor state | Expression | Tone | Max lines |
|---|---|---|---|
| `idle` | **neutral** | silent | **0** |
| `greeting` | **welcome** | warm | 2 |
| `daily_plan` | **focus** | calm | 1 |
| `lesson_intro` | **teaching** | confident | 2 |
| `explaining` | **teaching** | confident | 2 |
| `learner_stuck` | **thinking** | curious | 1 |
| `diagnosing` | **thinking** | curious | 1 |
| `awaiting_answer` | **listening** | patient | **0** |
| `challenge_failed` | **concern** | supportive | 2 |
| `low_confidence` | **concern** | supportive | 1 |
| `after_exercise` | **encouraging** | steady | 1 |
| `lesson_complete` | **celebration** | joyful | 1 |
| `milestone` | **success** | proud | 1 |
| `unprompted_question` | **curious** | interested | 1 |
| `setup_complete` | **celebration** | warm | 2 |

**`setup_complete` (added by owner ruling, 2026-07-30):** the one sanctioned celebration
*without* a capability-change gate. Completing setup is a relationship milestone — the
first-meeting payoff — not a learning claim, so §2.3's evidence condition does not apply
to it. It fires exactly once per learner.

**Max lines is a hard cap, not a target.** Her rarest asset is that she only speaks when
something is true (C8) — the sentences should read like that costs her something. A `0`
means she is present and silent, which is a state, not an omission (A7).

---

## §2 — Rules that override the table

1. **`idle` and `awaiting_answer` are silent.** Zero lines. `awaiting_answer` in particular
   is B4's protected interval — a hint, a rephrase or an encouragement there removes the
   instrument.
2. **Never two Lucys on one screen.** If she hosts a surface, the corner body and the
   floating launcher are suppressed there.
3. **`celebration` and `success` require demonstrated capability change** — never activity,
   never a first-attempt pass with nothing to compare against (C-1, C-2). If there is
   nothing true and non-trivial to say, she says nothing and shows `neutral`.
4. **`concern` is about the work, never the learner.** It maps to a failed attempt or a
   weak evidence signal — never to absence, inactivity, or a lapsed streak (C2, C9).
5. **No expression may be chosen for charm.** Every use cites a mentor state from column
   one. "It looked nice here" is not a state.

---

## §2a — Settle rules: neutral is home (owner, 2026-07-30)

**Lucy is never continuously expressive.** Every expression is a moment; when its
mentor state passes, she returns to `neutral` — the default home:

```
welcome → neutral      teaching → neutral      success → neutral
celebration → neutral  concern → neutral       …every expression → neutral
```

The sustained/expressive distinction is about **when the moment passes**, not where it
lands: `teaching` holds for as long as the explaining state holds; `celebration` is one
beat. Both come home. While a mentor state holds, its expression holds — settling fires
only when the state has actually ended.

She never chains one expressive display into another — the visual analogue of B2's
"no chained statements" and A1's stable care signal. Sequences like `concern →
encouraging` or `thinking → teaching` are legitimate, but **each leg is its own
mentor-state transition** (a new attempt arriving, an explanation starting) — never an
expression-to-expression jump. Code: `settleExpression()` in
[`domains/mentor/lib/lucy-presence-map.ts`](../../frontend/src/domains/mentor/lib/lucy-presence-map.ts).

---

## §3 — What is deliberately absent

| Not in the pack | Why |
|---|---|
| sad / disappointed | **C2** — the "guilty look" is an appeasement display, not guilt; using it manufactures a moral state |
| needy / lonely / waiting-for-you | **C1** — simulated need for care, the hard prohibition |
| bored / neglected | **C1, C9** — a state contingent on learner activity |
| sleeping | **A-4** — only ever seen on return, which makes it a return-reaction |
| proud-of-you | **A3** — affect aimed at the person rather than the work |

`success` exists and `proud-of-you` does not, and the difference is the object: `success`
marks **what changed in the work**; being proud of someone is a claim about them.

---

## §4 — Render path

Handled by `LucyExpression`, not by callers:

| Size | Path | Used for |
|---|---|---|
| ≤ 32px | vector mark | nav entries, chips, badges, breadcrumbs |
| > 32px | illustrated pack (`public/lucy/*.webp`) | every surface where she is actually present |

**Source art note:** the pack arrived as 922×1152 PNGs with a transparency checkerboard
baked in as real pixels (RGB, no alpha), 13MB total. It was keyed, trimmed and converted
to WebP — **~520KB for all eleven**. The originals in `assets/lucy-source/` are source art
and must not be referenced by the app.

**Crown ruling (owner, 2026-07-30):** the floating neon crown in the source art is **not
part of Lucy** — it read as cartoon-mascot, and her identity is already complete without
it: black hoodie, green Praxis logo, floppy ears, tan points. It has been removed from
all eleven shipped WebPs (and the canvases re-trimmed, so she renders ~15% larger at the
same pixel height). The crowned originals survive only in `assets/lucy-source/` as source
art. Do not reintroduce it in future artwork.

**Hoodie recolor ruling (owner, 2026-07-30):** the hoodie's green accents (trim, cuffs,
drawstrings, logo) were hue-shifted from the source art's kelly green (~#338548) to the
**application brand green family (#10e0a0, hue ≈161°)**, shading preserved, across all
eleven shipped WebPs. The application color was explicitly NOT changed — it lives across
the product and its social pages; Lucy adapts to the brand, not the reverse. Future
artwork must use the brand green for her accents.
