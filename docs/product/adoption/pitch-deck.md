# Praxis924 — Pitch Deck (28 slides)

*Derived from `product-brief.md` (the source of truth). Each slide: TITLE · body copy
(verbatim-usable) · [VISUAL] direction. Claims are production-backed; roadmap slides are
explicitly labeled. Audiences: investors / enterprise / recruiters / customers — slide 24+
has per-audience closes.*

---

**1 · TITLE**
# Praxis924
### The AI Mentor Platform
*It doesn't just teach engineers. It understands them.*
[VISUAL] Dark hero, Lucy presence-card screenshot softly glowing behind the wordmark.

---

**2 · THE LIE EVERY PLATFORM TELLS**
"Course completed. 🎉"
Completion measures attendance, not ability. Hours watched, videos finished, certificates
earned — none of it predicts whether you can build the thing or pass the interview.
[VISUAL] A 100%-complete progress bar next to a rejected interview email. Stark.

---

**3 · AND THE OTHER HALF OF THE PROBLEM**
Challenge sites measure something real — and understand nothing about you.
3,000 problems. No mentor. No connection to what you were learning. No answer to the only
question that matters: **what should *I* practice *next*?**
[VISUAL] Endless problem-list screenshot, greyed out.

---

**4 · THE MISSING PIECE**
Not more content. Not more problems.
### A system that understands the learner.
[VISUAL] Single line of copy, centered. Beat slide.

---

**5 · MEET PRAXIS924**
An AI Mentor Platform where every quiz answer and every line of submitted code becomes
**evidence** — and an intelligence layer turns that evidence into honest, personal
guidance, delivered by a mentor named **Lucy**.
[VISUAL] Product dashboard screenshot with Lucy's greeting card.

---

**6 · THE ARCHITECTURE (one glance)**
Lessons · Quizzes · Challenges → **Evidence Engine** → **Skill Graph** → **Mentor OS** →
**Lucy** → Guidance & Practice
[VISUAL] The vertical pipeline diagram from the brief, animated build.

---

**7 · EVIDENCE ENGINE — ability, measured like reality**
- Bayesian mastery model over every graded attempt
- **Memory decay**: unpracticed knowledge visibly fades — because it does
- A passed coding challenge is weighted as near-certain evidence; a quiz guess is not
- The whole model is rebuild-verified: incremental state provably equals full replay
[VISUAL] A mastery curve rising on practice, decaying in silence, restored by review.

---

**8 · GOVERNED SKILL GRAPH — the controlled vocabulary of ability**
11 canonical, framework-independent competencies (HTTP API Design, UI State Management,
Effect Synchronization…) under constitutional rules: a skill enters the vocabulary only if
it transfers across frameworks, will still be the right word in ten years, produces
distinguishable evidence, and can actually be taught.
[VISUAL] The 11-node graph with its prerequisite edges, two curricula feeding it.

---

**9 · FRAMEWORKS ARE INPUT ADAPTERS**
FastAPI and React already feed **one** skill graph. Mastery of a transferable competency
carries across ecosystems — and adding .NET, Vue, or Spring is a mapping exercise, not a
rebuild. *(This is the moat: the graph compounds; content merely plugs in.)*
[VISUAL] Multiple framework logos as cables plugging into one graph.

---

**10 · MENTOR OS — diagnosis, not labels**
"Weak" is not a diagnosis. Mentor OS distinguishes:
never-attempted · decayed · **looks-memorized** (performing without understanding) ·
weak-prerequisite — and prescribes accordingly, **prerequisite-first**: fix the base the
symptom stands on.
[VISUAL] Two learners, same low score, two different diagnoses and prescriptions.

---

**11 · THE DAILY PLAN — deterministic, bounded, humane**
25 minutes. Review-due first, then weakness, then one frontier "win" so it never feels
like pure remediation. Stable all day. Built by policy, not by an LLM's mood.
[VISUAL] The actual daily-plan card, annotated.

---

**12 · LUCY — the mentor you actually meet**
Greets you with today's plan. Explains every recommendation. Grounds her chat in the
lesson you're reading. Celebrates real milestones. And when she doesn't have the evidence?
*"I'm still learning how you learn."* — honest silence, by design.
[VISUAL] Lucy chat + presence side by side.

---

**13 · HONESTY, ENFORCED IN CODE**
### claim strength ≤ evidence strength
Quiz-only mastery stays **provisional** until confirmed in code. Below the evidence floor,
the word "weak" is not allowed to render — the interface says *"let's find out."* This is
not tone-of-voice. It is policy, with tests that fail the build if violated.
[VISUAL] The provisional badge → confirmed-in-code transition.

---

**14 · CODING CHALLENGES — practice that counts**
Per-lesson challenge sets with a real editor, Run vs Submit, and AI grading with a
structured verdict. Every **passing Submit** flows into the learner model — the strongest
evidence a learner can generate: working code.
[VISUAL] The split workspace: problem left, editor right, verdict below.

---

**15 · TOPIC PRACTICE — live now**
Pick the competency, not the course. Challenges arrive ordered by what your evidence says
you need — unsolved first, then difficulty — and every card answers
**"Why am I seeing this?"** in plain sentences derived from your data.
[VISUAL] /practice screenshot with the why-panel open.

---

**16 · "WHY AM I SEEING THIS?" (the trust feature)**
Every recommendation ships with machine-readable reasons:
*You haven't attempted anything on this skill yet · All evidence so far comes from quizzes
· This skill has decayed below the review threshold.*
No black box. No engagement bait. Auditable, reproducible (every response is versioned and
timestamped).
[VISUAL] The reason-code panel, enlarged.

---

**17 · THE LEARNER LOOP (live end to end)**
Learn → answer → submit code → evidence accrues → graph updates → Mentor OS interprets →
Lucy guides → **Topic Practice closes the loop**. First platform where the loop runs on
one governed learner model, in production, today.
[VISUAL] Circular loop diagram; every node marked LIVE.

---

**18 · BUILT LIKE INFRASTRUCTURE, NOT A DEMO**
Spec-driven changes with owner review · CI gates on content quality (146 lessons, 1,433
exercises, zero outstanding audit issues) · browser-tested surfaces down to 375px ·
production migrations with restore-verified backups and byte-identical learner-data
proofs. *The mentor's honesty starts in the engineering process.*
[VISUAL] The pipeline of gates: spec → CI → browser pass → invariance proof.

---

**19 · WHAT'S LIVE TODAY (all verified in production)**
146 lessons · 1,433 exercises · 24 paths · 2 ecosystems · 11 canonical skills · challenge
grading · full evidence pipeline · Mentor OS + Lucy · Topic Practice.
[VISUAL] Stat tiles.

---

**20 · COMPETITIVE POSITIONING**
The brief's table: course platforms measure completion; challenge sites measure volume;
**Praxis924 measures evidence-backed competency and explains itself.**
[VISUAL] 3-column comparison, Praxis column highlighted.

---

**21 · THE DIFFERENTIATOR IN ONE SENTENCE**
> "Today, solve these 3 challenges — because your evidence shows exactly these gaps."
Personal. Explained. Auditable. Nobody else ships this sentence truthfully.
[VISUAL] Lucy's recommendation card, real screenshot.

---

**22 · ROADMAP (⏳ labeled honestly)**
Next: **Guided Practice** (Lucy's daily set) → **Interview Readiness** (evidence-computed
%) → AI Code Review → Interview Track → role tracks → retention layer.
All composition on the shipped foundation — the architecture does not change.
[VISUAL] Horizontal roadmap; shipped section visibly larger than remaining.

---

**23 · WHY THIS COMPOUNDS**
Every new framework = more evidence into the same graph. Every learner-hour = a richer
model. Every recommendation = measurable (each carries an effectiveness join-key, wired
from day one). Content libraries depreciate; **a governed learner-understanding engine
appreciates.**
[VISUAL] Flywheel: content → evidence → understanding → guidance → outcomes → learners.

---

**24 · FOR INVESTORS**
Category: AI Mentorship (not e-learning, not challenge prep). Moat: the governed skill
graph + longitudinal learner evidence — data network effects with constitutional quality
control. Stage: production platform, closed beta opening; seeking partners for the
adoption phase.
[VISUAL] Category map with Praxis in open space.

---

**25 · FOR ENTERPRISES & BOOTCAMPS**
Replace completion dashboards with **skill truth**: per-learner competency evidence,
decay-aware, framework-transferable. Curriculum is portable and governable — your stack,
mapped onto canonical skills. *(Team surfaces: roadmap.)*
[VISUAL] Cohort skill-matrix mock, labeled concept.

---

**26 · FOR LEARNERS**
Stop guessing what to study. Get a mentor who knows what you know, tells you why, and
never inflates your progress to keep you clicking.
[VISUAL] Single learner testimonial slot (placeholder for beta quotes).

---

**27 · THE ASK**
Closed beta cohort now forming · design-partner conversations open · demo on request.
**praxis924.com**
[VISUAL] QR + URL, dark close.

---

**28 · CLOSE**
# Praxis924
### It doesn't just teach engineers. It understands them.
[VISUAL] Repeat of slide 1, Lucy card now showing a real plan.
