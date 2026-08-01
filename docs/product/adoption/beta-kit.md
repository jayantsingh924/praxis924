# Praxis924 — Closed Beta Kit

*Everything needed to run the first learner cohort. Voice: honest mentor, zero hype.*

> **⚠️ Pre-beta engineering gate (honesty to ourselves):** `docs/project-plan.md` §4 lists
> critical hardening items that gate beta — most importantly **no scheduled production DB
> backups exist today** (the scripts exist; nothing runs them). Real learners = real
> learning history = crown jewels. Recommendation: schedule backups + a monitoring
> minimum BEFORE the first external cohort logs in. This kit is ready; that gate is the
> owner's call.

---

## 1. Onboarding email (sent on acceptance)

**Subject:** You're in — meet Lucy 🎓

Hi {{first_name}},

Welcome to the Praxis924 closed beta — you're one of {{cohort_size}} engineers we've
invited before anyone else.

One thing before you start, because it frames everything: **Praxis doesn't track what you
complete. It builds evidence of what you know.** Every quiz answer and every coding
challenge you submit updates a model of your actual ability — and Lucy, your AI mentor,
turns that into honest guidance.

Getting started (15 minutes):
1. Sign in: {{beta_url}}
2. Say hi to Lucy on your dashboard — she'll admit she's "still learning how you learn."
   That's not a bug; that's the honesty policy.
3. Pick a path (FastAPI or React) and finish one lesson *including its quiz*.
4. Then open **Practice** and watch the system start reasoning about you — click
   "Why am I seeing this?" on anything.

Two honest expectations:
- It's a beta. You'll find rough edges — we want every one of them (see the feedback
  button, or just reply to this email; I read everything).
- Lucy under-promises by design. If she says "not enough evidence yet," she means it.

Thanks for helping us build a mentor worth trusting.

— Jayant, founder · Praxis924

---

## 2. Welcome flow (first-session experience, product-side checklist)

The first ten minutes must *demonstrate* the thesis, not explain it:

1. **First dashboard visit** → Lucy's warming-up state is the FIRST impression — verify
   the copy reads as intentional honesty, not emptiness. *(exists)*
2. **First lesson + quiz completed** → next dashboard visit shows a real plan item with a
   reason. *(exists — the aha moment; beta measures time-to-this)*
3. **First challenge passed** → the workspace verdict, then their skill visibly
   confirmed on /practice. *(exists)*
4. **First "Why am I seeing this?" click** → tracked as the trust-feature engagement
   signal. *(exists in UI; measurement = manual for beta)*
5. **Day 2 return** → the plan changed because their evidence changed. *(exists)*

Beta-cohort operating notes: seed nothing — every learner starts cold-start-honest; the
warming-up → first-plan transition IS the product demo, live.

## 3. Feedback survey (send after ~1 week of use)

Intro line: *"Praxis is built on one principle — claims backed by evidence. Same rule for
us: we need yours. 10 questions, ~4 minutes."*

1. In one sentence: what is Praxis924? *(open — tests whether positioning landed)*
2. Which moment felt most valuable? [Lucy's daily plan · a lesson · a coding challenge ·
   Topic Practice · "Why am I seeing this?" · progress view · other]
3. Did Lucy's guidance feel accurate to what you actually know? [1–5 + why]
4. Did any claim about your skills feel WRONG (too generous or too harsh)? *(open — this
   is the evidence-model's real test)*
5. "Why am I seeing this?" — did you use it? Did the explanation make sense? [used+clear ·
   used+confusing · didn't notice · didn't care]
6. How does Praxis compare to what you currently use to prepare? *(open)*
7. What almost made you stop using it? *(open — friction hunt)*
8. What's missing that you expected on day one? *(open)*
9. Would you recommend Praxis to another engineer today? [0–10]
10. Can we quote you? [yes/no + name/handle]

## 4. Bug report template

```markdown
**What happened?**
(one sentence)

**Where?**
Page/URL:            e.g. /practice/topics/…
Device & width:      e.g. iPhone 13 / desktop 1440px

**Steps to reproduce**
1.
2.
3.

**Expected vs actual**
Expected:
Actual:

**How much did it block you?**
[ ] Cosmetic  [ ] Annoying  [ ] Blocked the task  [ ] Lost data/progress

**Screenshot / console error** (if handy)
```

*(Anything in the "Lost data/progress" category pages the founder immediately — learner
evidence is the crown jewels.)*

## 5. Feature request template

```markdown
**The situation** — what were you trying to do?

**The gap** — what couldn't you do (or had to do painfully)?

**Your idea** (optional — the situation matters more than the solution)

**How often would this matter?**
[ ] Daily  [ ] Weekly  [ ] Occasionally  [ ] Once, but it stung
```

*(Triage rule, from the house constitution: requests are weighed by learning value and
evidence-honesty — never by engagement value. A feature that makes numbers feel better
without being truer is an automatic no.)*
