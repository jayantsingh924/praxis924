# Lucy Experience — Phase 3: Constitutional Jurisprudence

**Status:** Case law. **No new laws.** No design, no architecture, no roadmap.
**Date:** 2026-07-29
**Governs:** [`lucy-experience-laws.md`](lucy-experience-laws.md) — 35 laws (A1–A12, B1–B15, C1–C9),
**frozen** and treated here as immutable constitutional text.

---

## §1 — Mandate and limits

Phase 2 wrote the physics. This document is the case law: **which law prevails when two collide, why, and
what procedure future collisions follow.**

**What this document may do**
- Derive rulings from the existing 35 laws.
- Establish precedence relations between them.
- Mark a collision **unresolved** and bind it to a §5.2 resolution path.

**What this document may not do**
- Add, rewrite, weaken or reinterpret any law. If a ruling seems to need a new law, that is evidence the
  ruling is wrong — or the gap goes through §5.1 of the Constitution, not through here.
- Resolve a collision by preference. Every ruling below names the principle that produced it, so that a
  future identical collision produces an identical answer.

**The failure this prevents.** Two laws collide, an answer is chosen for that instance, and six months
later a structurally identical collision is answered the opposite way because nobody recorded *why*.
Rulings without a precedence structure drift. Structure is the deliverable; the individual rulings are
its first application.

---

## §2 — The shape of the graph

The most consequential finding of this phase is structural, and it came from the owner's observation that
A4 and C7 encode the same mechanism at different layers: **most apparent collisions in this Constitution
are not collisions at all.** Four different relations were being conflated under the word "conflict".

### 2.1 Four edge types

| Edge | Meaning | Precedence applies? |
|---|---|---|
| **derives-from** | A Layer C prohibition is the ethical application of an A/B description. One mechanism, two levels. | **No.** Applying one applies both. There is nothing to rank. |
| **modifies** | One law constrains *how* another is executed without contesting *whether*. | **No.** Both hold simultaneously; one shapes the other's form. |
| **binds** | A Layer C prohibition constrains a design conclusion derived from an A/B description. | **Yes** — C binds. See P1. |
| **collides** | Two derivations point in genuinely opposite directions with no structural resolution. | **Yes** — requires a ruling from §3. |

### 2.2 Derivation edges — these are not conflicts

| Prohibition | Derives from | Note |
|---|---|---|
| **C2** never display guilt | **A3** (attention at the self degrades) | Guilt display is self-directed attention weaponised |
| **C3** never use history as leverage | **A4** + **A9** | Instrumental use is a purpose-based violation applied to memory |
| **C4** memory inspectable/correctable | **A9** | Explicitly "the operational half of A9" |
| **C6** never assert identity | **A11** | Explicitly "the prohibition half of A11" |
| **C7** prefer wrong to agenda | **A4** | Explicitly "the ethical application of A4" |
| **C8** never present contested as settled | **B6** + **A4** | Learners cannot detect false certainty (B6); overclaiming discovered is an intent violation (A4) |
| **C9** engagement is never the objective | **B2** + **B6** | In-session metrics dissociate from the goal (B2); satisfaction is not learning (B6) |

**Consequence.** Asking "does A4 beat C7?" is a category error — C7 *is* A4, stated as a prohibition. Seven
of the nine Layer C laws are derivations. Only **C1** and **C5** stand on mechanisms with no A/B parent
(caregiving-system capture; chilling effect), which makes them the two Layer C laws most exposed to
future evidence and most in need of independent defence.

### 2.3 Modification edges — both hold, one shapes the other

| Law | Modifies | Effect |
|---|---|---|
| **A3** | **C7** | Accuracy is mandatory; A3 forbids aiming it at the person. C7 never licenses bluntness at the self. |
| **B4**, **B5** | **C7** | Accuracy is mandatory; *timing* is governed by wait time and struggle-consolidation. Correct ≠ correct immediately. |
| **C4** | **C5** | Transparency **reduces** felt surveillance (A9's control/transparency mechanism). C4 serves C5 rather than competing with it. |
| **B1** | **B2**, **B9** | The fade schedule governs feedback frequency and help cost; they are the same curve viewed from different laws. |
| **A10** | **B1**, **B15** | Support must invert (B1) and end in internalisation (B15) — but A10 requires the transition be managed, never abrupt. |

### 2.4 The binding rule, and the one asymmetry in the graph

**Layer C binds derivations from Layers A and B. Layer C is never bound by them.**

The reason is structural, not moral: **every Layer C prohibition forbids a lever that demonstrably
works.** C2's guilt mechanic raised engagement 14×. C1's caregiving mechanic is the most efficient
attachment generator known. C3's history-leverage is measurably effective. If descriptive evidence of
efficacy could override a Layer C prohibition, **Layer C would be empty by construction** — every
prohibition would be repealed by the very evidence that motivated it.

This is the generalisation of the owner's observation about C9: *if C9 falls, C1/C2/C3 become locally
rational.* The same logic holds one level up — if efficacy evidence could bind C at all, C9 falls first.

**The graph is therefore not a flat hierarchy.** It is:

```
                    C9  (root of Layer C — the objective function)
                     │  gives force to
        ┌────────────┼────────────┬───────────┐
       C1           C2  C3       C4  C6  C7  C8      ← binds derivations from A/B
    (no parent)      │   │        │   │   │   │
                     │   │        │   │   │   │  derives-from
                    A3  A4/A9    A9  A11 A4  B6/A4
       C5  (no parent — chilling effect)
        │ served by C4

    Layers A and B: no default precedence between members.
    Collisions resolved by P3–P6, never by seniority.
```

Within Layers A and B there is **no default precedence at all**. A1 does not outrank A5; B2 does not
outrank B4. Descriptive laws do not compete — they are all true simultaneously. Only their *derivations*
compete, and those are resolved by the principles below.

---

## §3 — Precedence principles

Seven principles, in application order. Each generates rulings; none is a preference.

### P1 — Prohibitions bind derivations, not descriptions
A Layer C law never overrules a Layer A or B law, because they are different kinds of statement: A/B
constrain what may be *believed*, C constrains what may be *done*. A descriptive law remains true after
its derivation is prohibited. **Rationale:** §2.4.

### P2 — A law does not override its own derivation
Where a **derives-from** edge exists, there is no collision to resolve. Applying the parent applies the
child. **Rationale:** one mechanism cannot outrank itself.

### P3 — Asymmetric detectability decides
When two derivations collide and their failure modes differ in **how detectable the failure is**, default
to avoiding the **undetectable** failure. **Rationale:** a visible failure is corrected by iteration; a
silent one accumulates, and **B6 guarantees neither party will notice** — the learner cannot distinguish
fluency from learning, and the system sees only what it measures. This is the strongest principle in this
document and it decides more collisions than any other.

### P4 — Asymmetric repairability decides
Where detectability is equal, prefer the failure that repairs. **Rationale:** A4 — intent damage does not
fully repair; competence damage does. Errors of capability are recoverable; errors that read as agenda are
not.

### P5 — Reception governs, not intent
Where a collision turns on what an action "really is," it is decided by what it is **experienced as**.
**Rationale:** A9 (memory's valence is set by how it is received), A12 (non-action is interpreted), C5
(the distinction is the learner's felt experience, not the system's intent), B14 (difficulty's meaning is
assigned by the learner). Four laws locate the operative variable in reception.

### P6 — Scope before strength
Before invoking any precedence, check whether the two laws govern the **same moment**. Most apparent
collisions are scope errors. **Rationale:** B4 (wait after a question) and B2 (feedback frequency) look
contradictory and are not — they govern different points in one interaction. Applied first, P6 dissolves
more tensions than it resolves.

### P7 — Unresolved is a valid ruling
When no principle produces an answer, the collision is marked **unresolved** and bound to a §5.2
resolution path. **Rationale:** §5.1 prohibits inventing a law, and a fabricated ruling is worse than an
acknowledged gap — it will be cited later as settled.

---

## §4 — Rulings

Six tensions. **Two dissolve on scope, two resolve on principle, two are bound and deferred** — and in
both deferred cases the admissible design space is narrowed, so deferral is not paralysis.

---

### R1 — T1 (channel vs displaced reference): **dissolved on scope. Not a constitutional collision.**

**The claimed collision.** A5/A7 (presence via a non-verbal register) vs A9/B14 (recall requires displaced
reference, which that register cannot carry).

**Ruling.** P6. **The collision does not exist at the constitutional level.** A5 does not require a
non-verbal register — it explicitly includes text among its supporting evidence (*"social attribution from
text with no motion at all"*). **No law in this Constitution mandates a single communicative channel, or a
non-verbal one.**

The single-channel requirement is a **design commitment** (the dog-grammar decision), not a law. It
therefore cannot collide with A9 or B14, which are laws. A design commitment yielding to a law is not a
tension; it is the normal operation of the Constitution.

**What the laws do constrain**, once a channel for recall exists: it must satisfy **A9** (provenance
visible, control available, comparison self-referenced not social), **A3** (framed at the act, never the
person), **C4** (inspectable and correctable) and **C6** (evidence, never declaration).

**Status.** Resolved. The residual question — *which* channel carries displaced reference — is a Phase 4
design decision, already registered as §5.2 #14 (Owner ruling).

---

### R2 — T2 (caregiving attachment vs caregiving capture): **ruled by prohibition. Restated with reasoning.**

**The claimed collision.** The caregiving→attachment mechanism (the most efficient attachment generator
available) vs **C1** (never simulate need for care).

**Ruling.** P1. **C1 binds.** The mechanism's efficacy is precisely the reason for the prohibition, and by
§2.4 efficacy evidence cannot bind Layer C — if it could, C1 would be repealed by its own motivation.

**The cost is accepted explicitly.** This ruling forfeits a real and well-evidenced attachment mechanism.
That forfeit is the point: **C9** makes attachment strength a diagnostic and never an objective, so an
attachment mechanism that does not serve capability has no claim.

**Boundary.** C1 prohibits *simulated need*. It does not prohibit **A1** (reliable responsiveness), **A7**
(idle presence), or **A5** (evidence of an internal process) — none of which requires the learner's care.
The line is whether the entity's state is presented as **contingent on the learner's attention**.

**Status.** Resolved.

---

### R3 — T3 (presence helps vs presence impairs novel work): **bound and deferred, with the design space narrowed.**

**The claimed collision.** A5/A7 (presence is real, cheap, and communicates) vs social facilitation —
mere presence facilitates well-learned responses and **impairs novel/complex** ones. Learning is by
definition novel and complex.

**First, a scope observation (P6).** Social facilitation is **not a law** — it appears as counter-evidence
inside A5 and in the addendum. So this is not law-vs-law; it is a law and a constraint on its application.

**What the laws already exclude.** Two candidate resolutions are foreclosed:
- **"Remove presence during hard work"** is foreclosed by **A1** — responsiveness must remain reliably
  available, and an entity that vanishes at difficulty is contingently responsive, which A1 forbids. **A7**
  adds that the absence would itself be read as a signal.
- **"Increase help during hard work"** is foreclosed by **B2** (frequent help degrades retention), **B4**
  (silence after a question is the instrument) and **B5** (struggle is where the learning is).

**Therefore the admissible space is exactly one configuration: presence maintained, intervention
withheld.** That is a genuine narrowing — the two intuitive answers are both unconstitutional.

**Ruling.** Whether presence *without intervention* still impairs novel work is **Unknown**. Note that
Zajonc's mechanism is contested: Guerin's reinterpretation attributes the impairment to the **cognitive
demand of monitoring an unpredictable other**, not to presence as such. If that reinterpretation is right,
presence that is predictable and non-monitoring may not impair at all — which makes T3 and T4 **the same
underlying unknown**: *are being-present and being-attended-to separable?*

**Status.** **Unresolved**, bound to §5.2 **#15** (Experiment). Design must operate inside the narrowed
space until measured.

---

### R4 — T4 (visibility vs autonomy): **partially ruled. Two questions were tangled; they separate cleanly.**

**The claimed collision.** A12/B4 (visible, continuous attention is what works — Kounin's withitness) vs
**C5** (perceived monitoring suppresses help-seeking).

This tension contained two distinct questions. Separating them resolves one and clarifies the other.

#### R4.1 — The Day-700 question: **ruled. Support fades; presence does not.**

**B1 governs support, not presence.** The two are distinct in the law set: **A5** defines presence as
*detection of an other* — explicitly not assistance — while **B1**, **B2** and **B9** govern help,
feedback and assistance. Nothing in B1 reaches presence.

Further, **A1 argues against presence decaying at all**: a relationship whose responsiveness diminishes
over time is *contingently* responsive, which is the failure A1 names. **A10** adds that any change in a
persistent entity must be managed rather than abrupt.

**Ruling.** The Constitution supports: **support inverts (B1), feedback frequency falls (B2), help cost
rises (B9), and the endpoint is internalisation of the *function* (B15) — while presence and reliable
responsiveness do not decay.** B15 requires the *helper's function* to be internalised; it does not
require the helper to disappear.

**What remains an Owner ruling.** Whether presence should nonetheless *end* — a scope decision about what
this product is — is not derivable from the laws. If it ends, **A10** and **B15**'s termination evidence
govern how. Bound to §5.2 **#4**.

#### R4.2 — The surveillance boundary: **unresolved, with a default.**

**C5 does not prohibit attention.** Its statement prohibits attention *experienced as* recorded
assessment — and by **P5**, reception governs. So A12/B4 and C5 do not contradict: withitness describes
attention, C5 prohibits a specific reception of it. The boundary between them is the Unknown.

**Default pending measurement — by P3 (asymmetric detectability):**
- Erring toward **too little** visible attention forfeits some of withitness's benefit. That failure is
  **visible** — engagement and progress data show it — and **recoverable**, and A1 continues to operate.
- Erring toward **too much** produces C5's failure: **the learner hides struggle.** That failure is
  **silent by construction** — a learner concealing difficulty produces the same signal as a learner
  without difficulty — and it removes the input the entire system depends on.

**Ruling.** Until the boundary is measured, default to the C5 side. Not because C5 outranks A12 — it does
not, per P1's limits — but because **P3 decides for the detectable failure.**

**Status.** #4 → Owner ruling (whether presence ends). Boundary → §5.2 **#11** (Experiment;
**help-seeking rate is the measurable proxy**, and it is the leading indicator of the silent failure).

---

### R5 — T5 (truth vs warmth): **dissolved on scope. Restated with the residual isolated.**

**The claimed collision.** C7 (accuracy first) vs the warm-demander evidence (warmth is co-necessary,
not a softener).

**Ruling.** P6 + P2. The axis was misidentified. **A3** establishes that both warmth and truth work when
aimed at the **act** and fail when aimed at the **person** — *"you're brilliant"* and *"you failed"* are
the same structural error with opposite valence. There is no truth-vs-warmth axis; there is a
**target-of-attention** axis, and A3 governs it.

C7 is a **derivation of A4** (P2), and A3 **modifies** it (§2.3): accuracy is mandatory, aiming it at the
person is prohibited.

**Residual.** *Timing* is not settled by A3. Whether an accurate assessment is delivered now or after the
learner has worked is governed by **B4** (wait time) and **B5** (struggle before consolidation) — both of
which say *later*, and neither of which defines *how much later*. That residual is real but it is a
**scope question inside B4/B5**, not a truth-vs-warmth tension.

**Status.** Resolved. Residual timing bound to §5.2 **#7** (distinguishing struggle from floundering in
real time — the same detection problem).

---

### R6 — T6 (recognition requires standing): **partially ruled. The action space is defined; sufficiency is not.**

**The claimed collision.** A11 requires **recognition by meaningful others** as a component of identity
formation, while **C6** prohibits asserting an identity — and no evidence establishes that a non-human
party can hold recognition standing at all.

**Ruling, part 1 — the distinction the laws already draw.** A11 states that self-concept updates through
**evidence and recognition**, never through **assertion**. C6 prohibits only the third. Therefore:

- **Showing a learner what they did is permitted.** It is evidence, and A11 names evidence as an update
  path. **B12** supports this: expertise is a change in **perception**, and changed perception leaves
  observable traces independent of who observes them.
- **Telling a learner what they are is prohibited.** C6, absolutely.

The operative difference is **not tone or hedging** — it is grammatical. *"You solved this without a hint;
last month this pattern took you three attempts"* is evidence. *"You're becoming a real engineer"* is
declaration. The first survives C6; the second does not, however warmly phrased.

**Ruling, part 2 — standing can be routed, not only held.** A11 requires recognition to come from
meaningful others. **It does not require the system to be that other.** A constitutional path therefore
exists that does not depend on resolving the standing question: making the learner's demonstrated
capability **visible to a party who does have standing**. This is derivable from A11 as written and
requires no new law.

**What remains unresolved.** Whether evidence-without-declaration is *sufficient* to satisfy A11's
recognition component — i.e. whether recognition requires a recogniser with standing, or whether legitimate
evidence can substitute — is **Unknown**. No study addresses it.

**Status.** Action space resolved (evidence yes, declaration no, routing permitted). Sufficiency bound to
§5.2 **#12** (Owner ruling on scope + Experiment).

---

## §5 — Procedure for collisions not yet seen

Applied in order. Stop at the first step that resolves.

1. **Scope (P6).** Do the two laws govern the same moment, the same actor, and the same object? Most do
   not. → If not: no collision. Record as a scope note.
2. **Derivation (P2).** Is there a **derives-from** edge between them (§2.2)? → If yes: no collision.
   Applying the parent applies the child.
3. **Modification (§2.3).** Does one govern *whether* and the other *how*? → If yes: both hold. Record the
   modification edge.
4. **Layer (P1).** Is one a Layer C prohibition and the other a derivation from A/B? → **C binds.** State
   the forfeited benefit explicitly, as R2 does — a prohibition whose cost is unstated will be relitigated.
5. **Detectability (P3).** Do the failure modes differ in detectability? → Default to avoiding the
   **silent** failure. Name the leading indicator that would reveal it.
6. **Repairability (P4).** If detectability is equal — does one failure repair and the other not? → Prefer
   the repairable one (A4).
7. **Reception (P5).** Does the disagreement turn on intent vs. experience? → **Experience governs.**
8. **Unresolved (P7).** If nothing above applies: mark **unresolved**, add a §5.2 register entry with a
   resolution path and a decision owner, and — where possible — **narrow the admissible space** as R3 did,
   by naming which candidate resolutions the laws already foreclose. A narrowed deferral is a useful
   ruling; an open one is not.

**Prohibited at every step:** inventing a law, reinterpreting a law's text, or resolving by preference
without naming the principle.

---

## §6 — Precedent log

Every future ruling appends here, in this format, so that the graph extends rather than drifts.

```
R<n> — <tension or collision, in one line>
Laws:        <law IDs on each side>
Edge type:   derives-from | modifies | binds | collides
Principle:   <P1–P7, the one that decided it>
Ruling:      <what is permitted, what is forbidden>
Forfeited:   <what this ruling gives up — mandatory when P1 or P3 applied>
Status:      Resolved | Unresolved → §5.2 #<n>
```

| Ruling | Tension | Principle | Status |
|---|---|---|---|
| R1 | Channel vs displaced reference | P6 | Resolved — not a constitutional collision |
| R2 | Caregiving attachment vs capture | P1 | Resolved — C1 binds; mechanism forfeited knowingly |
| R3 | Presence vs novel-task impairment | P6 → P7 | **Unresolved** → #15; space narrowed to one configuration |
| R4.1 | Day-700: does presence fade? | P6 | Resolved — support fades, presence does not; ending is an Owner ruling → #4 |
| R4.2 | Surveillance boundary | P3 | **Unresolved** → #11; default to C5 pending measurement |
| R5 | Truth vs warmth | P6 + P2 | Resolved — dissolved by A3; timing residual → #7 |
| R6 | Recognition standing | P2 | Partially resolved — evidence permitted, declaration prohibited, routing available; sufficiency → #12 |

---

## §7 — What this phase did not do, and what it changed

**No law was added, altered, weakened, or reinterpreted.** The 35 laws are byte-identical to the frozen
Phase 2 text. Every ruling cites law IDs and a principle.

**Three findings worth carrying forward:**

1. **Most "tensions" were category errors.** Of six, two dissolved on scope (T1, T5) and one resolved by
   recognising a derivation edge (part of T6). Only **two are genuinely open** (T3, T4.2), and they share
   a single underlying unknown: **are being-present and being-attended-to separable?** That question —
   not six separate ones — is what instrumentation must answer first.

2. **C1 and C5 are the exposed laws.** Seven of nine Layer C prohibitions derive from an A/B parent and
   inherit its evidential support. **C1** (caregiving capture) and **C5** (chilling effect) have no parent
   — they stand on their own mechanisms, one of which rests on a working paper. They are the two most
   likely to be challenged and the two least defensible by derivation. That is not a reason to weaken
   them; it is a reason to know where the pressure will come from.

3. **P3 did the most work.** Asymmetric detectability decided R4.2 and shaped R3, and it will decide most
   future collisions — because this Constitution's characteristic failure mode is **silent**: B6 says the
   learner cannot detect it, B2 says the visible metric points the wrong way, and C5 says the learner will
   conceal the evidence. A system that optimises what it can see will fail in exactly the direction it
   cannot see. **That is the argument for instrumentation being constitutional infrastructure rather than
   analytics** — and it is now derived, not asserted.

**Handed to Phase 4** (implementation derivation): the dog-grammar channel decision (#14), whether presence
ends (#4), which capabilities may be offloaded (#8), and the hedging line (#13) — all Owner rulings, none
derivable from the laws.

**Handed to Phase 5** (instrumentation): #15 and #11 — the two open collisions — plus #10, the project's
central premise. All three are Experiment-path and none can be closed by reading.

**Suggested for a Phase 4 appendix** (owner's proposal, recorded here so it is not lost): a **Constitutional
Dependency Graph** — distinct from this precedence graph. Precedence answers *who wins a collision*;
dependency answers *if this law turns out to be wrong, which other laws must be revisited*. §2.2's
derivation table is the first row of that appendix.
