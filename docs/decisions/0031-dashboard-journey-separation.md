# ADR 0031 — The Dashboard / Learning Journey separation

**Status:** Accepted (owner-designed, 2026-08-07)
**Related:** ADR 0025 (Mission Composer), ADR 0030 (Plan Projection), the One Question
Rule, the redesign brief (`docs/plans/ljx-redesign-brief-learning-journey.md`).

## The invariant — one sentence each

> **Dashboard answers: "What deserves my attention today?"**
> **Learning Journey answers: "Where am I becoming better?"**

Every designer and developer decision starts from these two sentences.

## The split

| | Dashboard | Learning Journey |
|---|---|---|
| Question | What deserves my attention **today**? | Where am I **becoming better**? |
| Nature | Decision screen | Learning screen |
| Tempo | Dynamic — changes daily | Persistent — evolves slowly |
| Role | Session start | Learning progression |
| Holds | Today's Mission · Lucy's briefing · reviews due · resume · achievements | Position · journey visualization · milestones · history · projection · rhythm |

## Rules

1. **Routing test.** Every future feature is classified before it is built: if it
   answers *"aaj kya karna hai?"* it belongs to the Dashboard; if it answers *"main
   kahan hoon / aage kya?"* it belongs to the Learning Journey. Same data, different
   questions.
2. **The Dashboard never renders the full roadmap.**
3. **The Learning Journey never duplicates Today's Mission.** It may offer one entry
   point ("Go to today's session") — a doorway, not a copy.
4. **Lucy's voice splits by page.** Dashboard-Lucy briefs the day ("Aaj 22 minute ka
   session hai"). Journey-Lucy narrates position ("You're currently in API
   Fundamentals"). One Lucy, two registers — never mixed on one screen.
5. **The learner never sees backend nouns.** Mission, Plan, Projection, Calendar,
   Roadmap, "Week N" are system vocabulary. The learner sees today, their place, their
   path, their history.

## Why

Both pages consume the same authorities (Journey Authority, Mentor OS, Mission
Composer, Plan Projection). Without this invariant they drift toward rendering the same
information twice, and the product collapses into two overlapping dashboards — the exact
failure the 2026-08-07 redesign review caught. The separation is what lets one
architecture serve two distinct human moments: *deciding* and *becoming*.

## Consequences

- A feature request that answers both questions is split, not duplicated.
- Review checklists for either page cite the sentence pair; a PR that moves a surface
  across the boundary needs this ADR amended first.
- The redesign (Direction D, "The Journey") builds on this: its hero states position,
  never the day's briefing.
