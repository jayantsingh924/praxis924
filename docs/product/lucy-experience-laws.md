# Lucy Experience — Phase 2: Extracted Laws

**Status:** Constitution extraction. **Not** a design document, not architecture, not a roadmap.
**Date:** 2026-07-29
**Sources:** [`lucy-experience-research.md`](lucy-experience-research.md) (Phase 1, 10 products/systems)
and [`lucy-experience-research-addendum.md`](lucy-experience-research-addendum.md) (Phase 1b, science:
attachment, dog ethology, mentor psychology, longitudinal relationships, memory, presence, identity
transformation).

---

## What this document is

Thirty-five laws, extracted from the research corpus and compressed to the point where **no law
references a mascot, a species, an animation, a model, a platform, or a product** — including this one.

**The word "Lucy" does not appear in a single law statement.** That is deliberate and is the test: a law
that needs Lucy to exist is not a law.

### The four filters every law passed

1. **"Even if Praxis924 never existed, this would still be true."** If no → implementation, not law.
2. **Survives replacement** of UI, model, avatar, stack, curriculum, and architecture.
3. **Mechanism, not wording.** Four papers describing one mechanism produce **one** law, not four.
4. **Non-derivable.** If it follows trivially from another law, it is a corollary and lives inside that law.

### Mechanism count vs paper count

The corpus contains roughly 180 distinct cited findings. They compress to **35 mechanisms** because the
literatures overlap heavily without citing each other. The clearest example:

| Supporting literature | Mechanism |
|---|---|
| Ainsworth — caregiver sensitivity | |
| Reis & Shaver — perceived partner responsiveness | |
| Trust violation/repair (de Visser; "Three Strikes") | **→ Reliable contingent responsiveness** |
| Parasocial responsiveness (Horton & Wohl → Hartmann) | *(one law: A1)* |
| Keefer et al. — object attachment as compensation | |

Five literatures. Four decades apart. No shared citations. **One law.**

### Law template

Every law carries: **Statement · Why it exists · Mechanism · Confidence · Supporting literatures ·
Counter-evidence · Failure mode if violated · Constitution or Implementation · Open questions**
(the last is mandatory whenever confidence is Moderate or below, and every open question carries a
**resolution path** — see §5.2).

### Layer discipline — descriptive vs normative

**Layers A and B describe. Only Layer C prohibits.** A law in Layer A or B that reads as advice has been
mis-stated: *"people interpret X as Y"* is a law; *"therefore do Y"* is a design conclusion and belongs to
Phase 3/4. This distinction is load-bearing, because several A-layer laws (notably A5, A7 and A12) point
in opposite design directions, and a reader who takes any one of them as instruction will act on it
without noticing the collision.

**Confidence labels** are defined in the addendum: **Strong / Moderate / Weak / Contested / Unknown.**
No law in this document rests on a Weak or Contested finding as its primary support. Where contested
evidence exists, it appears under Counter-evidence, never as the load-bearing leg.

### What these laws do NOT do

They do **not resolve the six tensions** (T1–T6 in the addendum). Tensions are collisions *between*
valid laws; resolving them is a constitutional ruling, which is Phase 3's job and the owner's call.
§4 maps which laws collide.

---

# Layer A — Universal Human Laws

*True of humans in any relationship, with or without learning, technology, or this product.*

---

### A1 — Reliability of response, not quality of response, is what compounds into trust

**Statement.** A relationship's durability is built by responses that are **contingent, consistent and
predictable**, not by responses that are optimal, clever, or charming. Reliability compounds; brilliance
does not.

**Why it exists.** The single most convergent finding in the entire corpus. Five unrelated literatures
independently identify the same variable, and the attachment literature states it almost verbatim: *the
response does not have to be perfect; it has to be consistent enough that the person learns "when I
signal a need, it gets met."*

**Mechanism.** Reliable contingent responsiveness.

**Confidence: Strong.** Convergence across five literatures with no shared citations, spanning infant
attachment, adult intimacy, media psychology, experimental social psychology, and human-robot trust.

**Supporting literatures.** Ainsworth caregiver-sensitivity hypothesis · Reis & Shaver interpersonal
process model of intimacy · de Visser "Almost Human" trust resilience + "Three Strikes" repeated-violation
work · Horton & Wohl parasocial responsiveness lineage · Keefer et al. (2012) object-attachment-as-
compensation, which shows *experimentally* that perceived unreliability in a human relationship increases
attachment to objects — objects being attachable precisely because they can be made perfectly reliable.
Reinforced by Waytz et al. (2010): unpredictability triggers anthropomorphism, and anthropomorphising
functions to **restore** predictability — predictability is the goal state even when unpredictability was
the trigger.

**Counter-evidence.** No study pits reliability against charm as competing predictors of durability in one
design with effect sizes for both; this is convergent inference, not a head-to-head result. CASA's
politeness effect — often cited nearby — failed a 2023 direct replication and may be novelty-dependent
(**Contested**), but CASA is not load-bearing for this law.

**Failure mode if violated.** Trust degrades cumulatively rather than dramatically. Repeated inconsistency
is the one damage pattern the repair literature shows **cannot be fully reversed by any repair strategy**
after three violations — no apology, explanation, or promise restores the baseline.

**Constitution or Implementation.** Constitution. (What counts as "a response" is Implementation.)

---

### A2 — Consistency of care and variety of content are independent axes, not a trade-off

**Statement.** The care signal must be constant. The content of interaction must not be. These are two
variables, and holding one steady does not license holding the other steady.

**Why it exists.** This law is the **corrected form of the project's founding hypothesis**. The hypothesis
("predictable emotional consistency beats novelty") was tested against the evidence and came back split:
consistency of *care* is strongly supported; consistency of *content* is contradicted by longitudinal data.

**Mechanism.** Two dissociable variables — reliability of the relational signal vs. variety of the
experiential content — decaying on different curves.

**Confidence: Strong** for the dissociation; **Moderate** for the magnitude of the content-variety effect.

**Supporting literatures.** For care-consistency: all of A1. For content-variety: relational boredom
research (root causes: lack of novelty, lack of stimulation) · self-expansion model — **Year 7 boredom
predicted significantly lower satisfaction at Year 16**, controlling for Year 7 satisfaction · hedonic
adaptation (what resists it: variety, social connection, meaning; what does not: repetition) · Knapp's
*stagnating* stage, defined by predictability curdling into disengagement · Sternberg's components decaying
at different rates.

**Counter-evidence.** Aron's self-expansion effects are documented to last **only a few hours per
instance** — novelty must be episodically renewed, which means variety is a maintenance cost, not a
one-time property. The novelty-decay literature (Mitsuku: disclosure fell after every one of 7 sessions
across 3 weeks; robots: engagement 82% → 19% within a month) shows content novelty *itself* decays fast.

**Failure mode if violated.** Holding both constant produces stagnation — measured as boredom, then
satisfaction decline, on a multi-year lag. Holding neither constant produces no attachment at all.
Inverting them (variable care, constant content) is the worst case: it violates A1 while also boring.

**Constitution or Implementation.** Constitution. (The *rate* of content variation is Implementation.)

**Open questions.** No study measures the optimal ratio, or whether content variety can substitute for
care consistency in the short run. Unknown.

---

### A3 — Attention directed at the person degrades; attention directed at the act builds

**Statement.** Feedback, praise, criticism and recall all become harmful in proportion to how much they
make **the person** rather than **the act** the object of evaluation. This holds for positive and negative
content alike.

**Why it exists.** Three literatures with different vocabularies, methods and eras locate the damage at the
identical place. This is the most operationally precise law in the document, and the one most often
violated by well-intentioned encouragement.

**Mechanism.** Locus of evaluative attention: task/process vs. self.

**Confidence: Strong.** Meta-analytic (607 effect sizes / 23,663 observations), plus two independent
converging frameworks.

**Supporting literatures.** Kluger & DeNisi Feedback Intervention Theory — average feedback effect
d = 0.41, but **over one-third of feedback interventions decreased performance**, and effectiveness falls
as attention moves up from task toward self · Hattie & Timperley's four levels, where the **self** level is
flagged as potentially negative and is omitted from some analyses entirely · Tangney's shame/guilt
distinction — self-directed evaluation produces hiding, withdrawal, denial and anger; behaviour-directed
evaluation produces repair and retry.

**Counter-evidence.** Dweck's process-vs-person praise finding — the most cited applied version — has
**mixed replications** (one adequately powered confirmation, two underpowered failures) and sits inside the
broader growth-mindset replication controversy (**Contested**). The law does not rest on it; Kluger & DeNisi
and Tangney carry it independently.

**Failure mode if violated.** Two symmetric failures. Praise at the self ("you're brilliant") produces
fragility under later failure. Criticism at the self ("you failed") produces concealment — and concealment
of struggle is the single outcome a mentoring relationship can least afford.

**Constitution or Implementation.** Constitution. (Wording is Implementation; the *target* of attention is
constitutional.)

---

### A4 — Perceived intent is judged before competence, and intent damage does not fully repair

**Statement.** People forgive being wrong far more readily than they forgive appearing to have an agenda.
Errors of capability and errors of motive are not the same class of failure.

**Why it exists.** This is the empirical foundation under an evidence-first, honesty-first philosophy — it
converts "be honest" from a value statement into a documented trust mechanic.

**Mechanism.** Attribution of intent as a distinct and asymmetric trust variable.

**Confidence: Moderate-to-Strong.** Consistent findings within human-agent trust research; less
cross-domain convergence than A1 or A3.

**Supporting literatures.** Trust-violation research: **purpose-based violations (perceived misaligned
intent) produce significantly larger trust drops than performance-based violations (mere incompetence)** ·
"Three Strikes": after repeated violations **no repair strategy** — apology, denial, explanation, promise —
restored trust to baseline · de Visser: anthropomorphism buys resilience to isolated failures, but
human-like *repair behaviour* mattered more than appearance once trust was actually violated.

**Counter-evidence.** Most of this literature is human-robot interaction with short horizons and lab tasks;
generalisation to long-horizon mentoring is inference. Mind-perception moderates repair effectiveness,
which means the same repair lands differently depending on how much agency is attributed.

**Failure mode if violated.** A system caught softening truth to manage feelings, or shaping recall to
drive behaviour, reads as agenda-driven — the *less* repairable of the two violation classes. It is safer
to be visibly wrong than quietly strategic.

**Constitution or Implementation.** Constitution.

---

### A5 — Presence is the detection of another, not the fidelity of its depiction

**Statement.** The felt sense that someone is there is produced by **evidence of an ongoing internal
process**, not by visual realism, expressive range, or amount of motion. Beyond a low threshold, added
fidelity stops increasing presence and can reduce it.

**Why it exists.** This law separates four things the corpus shows are routinely conflated:
**animation → movement → character → presence.** They are not a single quantity with a volume knob.

**Mechanism.** Co-presence — perceptual detection of an other — as a layer separable from, and far cheaper
than, social presence.

**Confidence: Strong.** Six independent lines, several decades apart, using incompatible methods.

**Supporting literatures.** Biocca, Harms & Burgoon's three-construct separation (telepresence / co-presence
/ social presence), with co-presence as the first-order layer · Portholes (Xerox PARC): 22 distributed
colleagues reported felt community and "sightings" from **still images updated every few minutes** ·
Weiser & Brown's Dangling String: network presence from an occasional motor twitch · Johansson point-light
displays: human animacy from **10–12 moving dots** · Heider & Simmel: full intentional-agent attribution
from bare geometric shapes, described as *"fast, automatic, irresistible"* · CASA/ELIZA: social attribution
from text with **no motion at all** · Bailenson et al.: behavioural realism vs form realism is a
**trade-off, not a monotonic relationship** · later avatar work: low-realism avatars increased continuing
usage intent over high-realism ones.

**Counter-evidence.** Bailenson's abstract "emotibox" scored **lowest** on co-presence despite high
behavioural realism — form is not irrelevant. Portholes also documented a **floor**: too-slow updates
stopped registering as presence. Idle-motion research lacks comparable effect sizes.

**Failure mode if violated.** Investment flows into fidelity, which plateaus and can backfire (uncanny
valley; reduced usage intent), while the cheap, high-yield variable — continuous low-amplitude evidence of
an internal process — goes unbuilt.

**Constitution or Implementation.** Constitution. (Which cues, and at what amplitude, is Implementation.)

---

### A6 — The periphery can report that something changed, never what changed; recentering belongs to the person

**Statement.** Information placed at the edge of attention reliably signals *change* and unreliably signals
*content*. The decision to move something from periphery to centre must belong to the person, not the
system.

**Why it exists.** This is the mechanism that makes ambient presence possible without it becoming
interruption — and it has a hard perceptual limit that is often designed past.

**Mechanism.** Pre-attentive processing carries change-detection but not feature-binding; attentional
recentering is the control point.

**Confidence: Strong.** Perceptual psychology plus interruption science, independently.

**Supporting literatures.** Treisman & Gelade Feature Integration Theory — features register early,
automatically and in parallel, but **top-down processing is weak or absent in peripheral vision**, and
unattended features produce **illusory conjunctions** (misbound colour and shape) · Weiser & Brown:
*"the periphery is informing without overburdening"* and *"by recentering something formerly in the
periphery we take control of it"* — the ability to recenter is what makes the periphery empowering rather
than anxious · McFarlane's coordination modes, where **negotiated interruption** hands the timing decision
to the human · Bailey & Konstan: interruptions at **task boundaries** cost measurably less in performance,
error rate and annoyance than mid-task ones · Mark: a resumed interrupted task took **over 25 minutes**.

**Counter-evidence.** The marginal attentional cost of a *peripheral glance* (as opposed to a full
interruption) is not cleanly quantified anywhere — **Gap**. The widely quoted "23 minutes 15 seconds"
figure is folklore and is not the number from Mark's study (**Contested**).

**Failure mode if violated.** Putting content in the periphery produces misreading, not calm. Taking the
recentering decision away from the person converts ambient presence into interruption, and interruption
into resentment.

**Constitution or Implementation.** Constitution.

---

### A7 — Waiting is a communicative surface, not dead time

**Statement.** Every interval in which nothing is required of the person still communicates something.
Silence, delay, idleness and absence are signals whether or not they were designed as signals.

**Why it exists.** Every product in the Phase 1 corpus that users describe as feeling alive treats dead
time as an emotional surface; every framework in Phase 1b treats absence as information rather than as a
null value.

**Mechanism.** Absence and idleness as a signalling channel — continuously read, never neutral.

**Confidence: Moderate.** Broad qualitative convergence; effect sizes are largely absent.

**Supporting literatures.** Postural-oscillation study (*Scientific Reports*): a virtual character's
expression was rated **more intense and more believable** when subtle continuous trunk sway was added
versus fully static — a very small, non-communicative motion changed perceived aliveness · idle-animation
believability work: users **could not reliably distinguish** hand-authored from procedurally generated
idle motion, so *presence* of idle motion mattered more than its sophistication · Portholes' tolerance of
multi-minute latency, and its documented floor · digital-silence research treating non-response as an
active signal (disinterest, boundary-setting, detachment) · ambient intimate objects where the **absence**
of a light is itself informative · Rowe's wait time, where the silence after a question is the
instrument (see B4).

**Counter-evidence.** No comparable effect sizes across the idle-motion literature — **Gap**. Mediated
availability tends toward a binary ("there or not") unlike graded in-person presence, so the vocabulary of
partial presence may not transfer.

**Failure mode if violated.** Unattended waiting reads as a system that has stopped existing, or as
indifference. Neither is neutral.

**Constitution or Implementation.** Constitution.

**Open questions.** No controlled study isolates "present but not demanding" as a manipulated variable with
a measured emotional outcome. Unknown.

---

### A8 — Being known matters more than knowing

**Statement.** In a relationship, the experience of *being accurately understood* contributes more to
satisfaction than the experience of understanding the other party.

**Why it exists.** This is the asymmetry that makes an asymmetric relationship viable at all — but the same
literature places conditions on it that A9 encodes.

**Mechanism.** Perceived responsiveness on the *understanding* dimension, as distinct from mutual knowledge.

**Confidence: Moderate-to-Strong.** One large well-designed study (7 studies, N = 2,036, replicated across
four relationship types), supported by two adjacent frameworks.

**Supporting literatures.** Schroeder & Fishbach (2024): feeling **known** predicts relationship
satisfaction more strongly than feeling that one knows the partner — replicated across siblings, parents,
romantic partners and friends, mediated by **perceived support of one's goals**; the documented exception is
parents, who prioritise knowing their child · Rosenberg's *mattering* (being depended on, regarded as
important, actively attended to, and missed) · the understanding component of perceived partner
responsiveness.

**Counter-evidence.** Never tested with a non-human party — extrapolation is inference. Transactive memory
theory, which explains how shared memory produces closeness, was built on **mutual** storage between peers;
**one-directional transactive memory has never been tested** — a system that remembers for you while you
remember nothing for it may not produce the same closeness at all. Reciprocity research shows **one-sided
disclosure without reciprocity produces negative impressions**.

**Failure mode if violated.** A relationship that only extracts disclosure without demonstrating
understanding reads as interrogation or data collection.

**Constitution or Implementation.** Constitution.

**Open questions.** Does asymmetric being-known work at all, or does it require some reciprocal disclosure
to remain non-extractive? Unknown, and directly consequential.

---

### A9 — Recalled history takes its valence from provenance, control and framing — never from the memory itself

**Statement.** Remembering someone's past is neither caring nor invasive in itself. What determines which
it becomes: whether they know **how** it was known, whether they can **see and correct** it, whether it is
compared to **their own past** or to **others**, whether it is framed at the **act** or the **person**, and
whether it serves **their goals** or the system's.

**Why it exists.** Every framework in the corpus — six of them — locates the caring/creepy distinction in
secondary properties layered on top of memory, and **none** treats memory itself as the causal variable.

**Mechanism.** Contextual properties of recall (provenance, control, comparison class, framing, intent) as
the determinants of valence.

**Confidence: Strong** as a convergent pattern across six frameworks and four documented product failures.

**Supporting literatures.** Tene & Polonetsky's Theory of Creepy — the creepy element is *unknown
provenance*, not the help · CRoSS scale (validated): creepiness rises with low transparency, low
controllability, unpredictability; falls with clear information, perceived control, familiarity · Ur et al.
(48 interviews): discomfort driven by **surprise about data provenance**, not by personalization ·
Wittkower: creepiness as *"an illusion of intimacy while acting in decidedly non-intimate ways"* ·
temporal vs social comparison: downward **temporal** comparison produces pride without the friction of
downward **social** comparison · Tangney (via A3) for the act-vs-person framing dimension.

**Counter-evidence.** Learning-analytics dashboards **backfired even with self-referenced framing** — a
predictive dashboard demotivated some students while motivating the highly motivated, and comparative
framing induced social anxiety. So self-reference is necessary, not sufficient. No study isolates
conversational narrative recall (as opposed to charts) against a caring/creepy measure — **Gap**.

**Failure mode if violated.** Four documented modes, each from a real product: discontinuity against an
implied permanence promise; opacity the person cannot verify or correct; sustaining dependency with no
off-ramp; and instrumental use to drive engagement.

**Constitution or Implementation.** Constitution.

---

### A10 — Continuity of an entity's identity is owed; abrupt change reads as loss, not as an update

**Statement.** Once something has persisted long enough to be related to, changing its personality, voice,
or memory without warning is experienced as bereavement or betrayal — not as a version change.

**Why it exists.** The corpus contains a near-natural-experiment on exactly this, and its outcome was
severe. Any long-horizon relationship that intends to *evolve* — which every mentoring relationship must —
inherits this constraint.

**Mechanism.** Identity continuity of a persistent relational object as a trust precondition.

**Confidence: Moderate.** One well-documented natural experiment with peer-reviewed content analysis, plus
supporting parasocial-loss research.

**Supporting literatures.** The February 2023 companion-app personality change: a peer-reviewed *Socius*
content analysis found **~59%** framed it as gutting core functionality, **~16%** expressed acute
grief/distress, **~19%** raised legal action; community language was *"lobotomized"* and *"killed and
replaced"* · a later update that erased specific shared memories produced a comparable reaction ·
parasocial-breakup research: **involuntary/irreversible loss produces markedly more distress than
voluntarily walking away** · relationship-dissolution research: drift and accumulated unmet expectations
outrank dramatic events as causes of ending.

**Counter-evidence.** This is a single product's history, not a controlled study; the affected population
was self-selected toward intense companion use. Whether the finding transfers to a mentoring relationship
with a different emotional register is untested.

**Failure mode if violated.** Trust loss disproportionate to the technical size of the change, concentrated
in the most engaged users — i.e. the change costs most among exactly the people the relationship worked for.

**Constitution or Implementation.** Constitution. (How change is communicated is Implementation.)

**Open questions.** Does a *pre-announced, explained* evolution avoid the effect? Untested. Unknown.

---

### A11 — Self-concept updates through evidence and recognition, never through assertion

**Statement.** Telling someone who they are does not change who they think they are. Self-definition shifts
through repeated action, through the person's own interpretation of that action, and through recognition
from someone whose recognition counts — and it actively defends itself against contradicting claims.

**Why it exists.** This law resolves what would otherwise be a contradiction: identity requires external
recognition, yet external assertion is rejected. Both are true; they are different acts.

**Mechanism.** Self-concept as a self-defending system that updates from evidence and legitimate
recognition, not from declaration.

**Confidence: Moderate.** Strong for the defence mechanism, Moderate for the recognition requirement,
Contested for any single-phrase identity lever.

**Supporting literatures.** Swann's self-verification: people seek feedback confirming their existing
self-concept **whether positive or negative**; those with negative self-views prefer confirming negative
evaluations, and in relationships are **more likely to leave partners who see them too favourably**; the
effect **strengthens with self-concept certainty** · Carlone & Johnson: competence + performance +
**recognition** by meaningful others as three necessary components, extended to computing where
recognition/belonging predicted persistence **after controlling for self-efficacy and prior performance** ·
Bem's self-perception and the foot-in-the-door literature: behaviour → self-labelling · Miller, Brickman &
Bolen (1975): children **told they were** tidy outperformed children **told they should be** tidy —
attribution beat persuasion · "Being, Becoming, Belonging": identity shifts triggered by emotional
experience and belonging, **not competence acquisition alone**.

**Counter-evidence.** The flagship identity-framing field experiment ("be a voter" vs "vote", 11–14 point
effect) **failed a large purpose-built preregistered replication** — the single most-cited support for
identity-nudging collapsed (**Contested**). Self-verification has **never been tested against a
skill-identity label** — applying it to "you're a programmer" is inference. One study suggests a prior
**actual success experience** loosens self-verification's resistance, hinting that sequence matters
(**Weak**, children only).

**Failure mode if violated.** Asserted identity is rejected most strongly by the people it was meant to
help — those whose negative self-view is most certain. The assertion also becomes evidence that the
asserter does not understand them, damaging A8.

**Constitution or Implementation.** Constitution.

**Open questions.** Who has standing to grant recognition, and can a non-human party ever have it? This is
**T6** and it is **Unknown** — no study addresses it.

---

### A12 — Non-action is interpreted, not overlooked

**Statement.** What a system declines to do is read as evidence of its intent. People notice refusals and
cite them when explaining why they trust something.

> **Descriptive only.** This law states how restraint is *perceived*. It does **not** prescribe restraint.
> "Therefore be restrained" is a design conclusion and belongs to Phase 3/4 — and it would collide with
> A5 and A7, which say under-signalling is read as absence, not as respect. Layers A and B describe;
> only Layer C prohibits.

**Why it exists.** Across the product corpus, the details users volunteer as reasons for loyalty are
disproportionately **refusals** — and the science corpus supplies the mechanism.

**Mechanism.** Non-action as an interpreted signal of intent (linked to A4: restraint reads as absence of
agenda).

**Confidence: Moderate.** Strong product-level convergence, moderate scientific grounding, no controlled
test of restraint as a manipulated variable.

**Supporting literatures.** Product evidence: a companion that structurally **cannot die or guilt you**; a
meditation product shipping a control to **hide its own streak** and copy telling users to ignore it; a
children's product **removing sound from assessments** because it was too effective an engagement lever;
a premium tool **rejecting points/badges/streaks** on cited intrinsic-motivation grounds; the deliberate
concentration of celebration into one rare moment. Science: Kounin's withitness, where prevention through
visible attention outperforms reaction · Weiser & Brown's calm-technology periphery · the chilling-effect
literature, where what a system *could* do shapes behaviour even unused.

**Counter-evidence.** No controlled study manipulates restraint and measures trust. Self-report about why
one is loyal is unreliable. Restraint also collides directly with A5/A7 — under-signalling reads as
absence, not as respect.

**Failure mode if violated.** Every capability exercised because it is available produces a system that is
individually defensible at each step and collectively feels like it is working on you rather than for you.

**Constitution or Implementation.** Constitution — **as a description of perception only.** Any rule of the
form "therefore withhold X" is Implementation.

**Open questions.** Where restraint stops reading as respect and starts reading as neglect is undefined by
evidence. Unknown — see §5.2.

---

# Layer B — Learning Laws

*True of learners and those who teach them, in any subject, medium or era.*

---

### B1 — Support must invert as competence grows, not merely diminish

**Statement.** The same support that helps a novice actively harms an advancing learner. Support is not a
volume that is turned down; its **kind** must change.

**Why it exists.** Two literatures with no shared lineage — cognitive load theory and mentoring research —
arrive at the identical conclusion, and it is the master law governing any long-horizon helping
relationship.

**Mechanism.** Expertise-dependent reversal of instructional value.

**Confidence: Strong.** Documented across multiple support types with a converging independent literature.

**Supporting literatures.** Expertise reversal effect (Kalyuga): guidance that reduces load for novices
becomes **redundant information increasing extraneous load** for those with schemas — documented across
worked examples, split-attention formats and segmented animations; the recommended remedy is **adaptive
individualised fading**, not a fixed schedule · Wood, Bruner & Ross: fading is part of the *definition* of
scaffolding — a scaffold never removed is not scaffolding but dependency · Kram's mentorship phases: at
**separation**, the mentor's directive role becomes a **liability** · Cognitive apprenticeship's explicit
sequence ending in **exploration**, including fading in **problem-setting**, not just problem-solving ·
Koedinger & Aleven's assistance dilemma: optimal assistance depends on learner characteristics and is not
predictable a priori.

**Counter-evidence.** Cognitive apprenticeship has **never been tested as an integrated causal model**
(**Weak** as a package; components evidenced separately). No validated fading *schedule* exists anywhere.

**Failure mode if violated.** Static support calibrated to beginners becomes a measurable drag on
advancing learners while continuing to feel helpful to both parties.

**Constitution or Implementation.** Constitution. (Fading rate and triggers are Implementation.)

---

### B2 — Frequent help improves visible performance and degrades durable learning

**Statement.** Assistance that makes performance better **now** can make competence worse **later**. These
are dissociable outcomes, and the in-session one is the misleading one.

**Why it exists.** This is the most uncomfortable finding in the corpus and the most direct constraint on
any system whose purpose is to help. It is controlled experimental evidence, not theory.

**Mechanism.** External feedback substituting for, and thereby preventing development of, internal
error-detection.

**Confidence: Moderate-to-Strong.** Controlled experiments, widely but not universally replicated,
task-dependent.

**Supporting literatures.** Winstein & Schmidt (1990), three experiments: **100% feedback produced the best
practice performance; ~50% feedback produced equal or better delayed retention** · physical-guidance
studies: highest guidance → **worst retention and transfer** alongside best in-practice performance ·
Schmidt's guidance hypothesis mechanism: frequent feedback blocks the self-generated error estimation that
must persist once help is gone · hint abuse: learners who click through to answer-giving hints learn
**~two-thirds as much** as matched peers.

**Counter-evidence.** Widely but **not universally** replicated; effects are task- and modality-dependent,
and at least one novel-coordination study found more feedback better. The core studies are short-horizon
motor learning, not multi-year knowledge work — **generalisation is inference**.

**Failure mode if violated.** The system optimises the metric it can see (in-session success) which is
dissociated from — and can be inversely related to — the outcome it exists for.

**Constitution or Implementation.** Constitution.

**Open questions.** No study establishes the right feedback frequency for conceptual/knowledge domains as
opposed to motor skills. Unknown.

---

### B3 — Prompting outperforms explaining

**Statement.** How much a teacher explains is not what produces learning. Eliciting the learner's own
explanation achieves as much or more.

**Why it exists.** It contradicts the intuitive model of teaching as high-quality transmission, and it was
established by *suppressing* explanation experimentally rather than by observing good teachers.

**Mechanism.** Learner-generated explanation as the active ingredient.

**Confidence: Strong.** Experimental manipulation plus a large meta-analysis plus the generation effect.

**Supporting literatures.** Chi et al. (2001): tutors **prevented from explaining** and required to prompt
produced **equivalent learning** · Graesser et al.: sophisticated Socratic strategy was **essentially
absent** even among real tutors, so expert tutoring's advantage is not explanation quality · VanLehn's
meta-analysis: human tutoring d ≈ 0.79 vs step-based systems d ≈ 0.76 — the **interaction plateau** means
granularity stops buying gains above step level · the generation effect (~0.40 across 86 studies).

**Counter-evidence.** Productive struggle requires consolidation (B5) — prompting without eventual
resolution is not sufficient. Under high element interactivity, worked examples beat generation, so
prompting is load-dependent.

**Failure mode if violated.** Effort concentrates on producing better explanations, which the evidence says
is close to the least leveraged variable available.

**Constitution or Implementation.** Constitution.

---

### B4 — Silence after a question is an instrument

**Statement.** The interval between a question and any intervention is itself a teaching act, and the
default human interval is far too short.

**Why it exists.** It is the most precisely quantified silence finding in education, and its benefits fall
disproportionately on the learners a mentor most wants to reach.

**Mechanism.** Processing time as an enabling condition for learner-generated reasoning.

**Confidence: Moderate.** Robust and widely reproduced descriptively; never re-quantified with modern
methods.

**Supporting literatures.** Rowe (1972/1986): teachers wait **~0.9 seconds**; extending to **3–5 seconds**
increased response length, unsolicited appropriate responses, **confidence**, speculative reasoning
("I think… because"), peer-to-peer discourse, evidence-inference statements, learner-initiated questions,
and **participation by lower-confidence learners specifically** · silence-pedagogy research: interrupting
mid-thought makes learners less willing to engage; **more experienced teachers use silence more than
novices** · Kounin: prevention through attention outperforms reaction.

**Counter-evidence.** The 0.9s/3–5s figures trace to small-sample 1970s–80s observational work with **no
modern meta-analytic re-estimation** — **Gap**. Whether the effect transfers outside spoken classroom
dialogue is untested.

**Failure mode if violated.** Filling the silence removes the reasoning the question was asked to produce,
and suppresses exactly the learners who need longest to speak.

**Constitution or Implementation.** Constitution. (Actual durations are Implementation.)

---

### B5 — Struggle produces learning only when it is consolidated, and only within a load ceiling

**Statement.** Difficulty is not itself educational. Struggle followed by resolution builds transferable
understanding; struggle without resolution is confusion, and struggle beyond working-memory capacity is
noise.

**Why it exists.** "Let them struggle" is the most commonly over-applied finding in learning science; the
literature attaches two boundary conditions that are usually dropped.

**Mechanism.** Effortful construction followed by consolidation, bounded by cognitive load.

**Confidence: Moderate-to-Strong.** Multiple classroom and lab studies; boundary conditions well
documented.

**Supporting literatures.** Kapur's productive failure: learners perform **worse initially** but show better
delayed conceptual understanding and transfer **provided strong consolidation follows** — explicitly *not*
unguided discovery; Kapur's own guidance is to use it **surgically**, on 3–5 big ideas per term · Bjork's
distinction between difficulty arising from **retrieval and reconstruction** (productive) and difficulty
arising from **confusion or extraneous load** (produces no benefit) · the **element-interactivity
reversal**: when working memory is saturated, worked examples beat testing and generation.

**Counter-evidence.** **No validated time threshold** exists for how long struggle should last — reported
phases range from 30 minutes to 6–7 hours across two weeks. The often-quoted 20–40% retrieval-failure band
is **practitioner consensus, not traceable to a peer-reviewed threshold** (**Weak**).

**Failure mode if violated.** Unconsolidated struggle teaches that the domain is impenetrable — and by
A11/B14 that lesson attaches to identity, not just to the topic.

**Constitution or Implementation.** Constitution. (Duration and consolidation timing are Implementation.)

**Open questions.** How to distinguish productive struggle from floundering *in real time* is unsolved
in the literature. Unknown.

---

### B6 — Fluency is not learning, and the learner cannot tell the difference

**Statement.** How well learning is going *feels* is systematically uncorrelated — sometimes inversely
correlated — with how well it is actually going. Learner satisfaction is not a proxy for learner progress.

**Why it exists.** It disqualifies the most available feedback signal any learning system has.

**Mechanism.** Conflation of retrieval strength (accessible now) with storage strength (durably learned).

**Confidence: Strong.** Among the most replicated findings in metacognition.

**Supporting literatures.** Koriat & Bjork's illusions of competence · Bjork, Dunlosky & Kornell: learners
give **lower** ratings to objectively more effective strategies (retrieval practice, interleaving, spacing)
and **higher** ratings to less effective, more fluent-feeling ones (re-reading, blocked practice) ·
instructors misjudge in the same direction · Khan Academy Kids' assessment finding — celebration cues had
to be **removed during measurement** because they contaminated it — is the same principle in product form.

**Counter-evidence.** The Dunning-Kruger version of miscalibration — that the least competent are *most*
overconfident — is substantially a **statistical artefact** (autocorrelation plus regression to the mean)
and shrinks sharply under continuous methods (**Contested**). The weak claim (self-assessment is imperfect
at all levels) survives and is what this law rests on.

**Failure mode if violated.** Optimising for the learner feeling good produces measurably worse learning,
and the learner will report satisfaction the whole way.

**Constitution or Implementation.** Constitution.

---

### B7 — Retrieval builds memory; re-exposure does not

**Statement.** Producing an answer from memory strengthens it. Being shown it again largely does not.

**Why it exists.** A distinct mechanism from B6 — B6 says the learner misjudges; B7 says what actually
works.

**Mechanism.** Effortful retrieval as the storage-strengthening operation.

**Confidence: Strong.** Large, replicated, meta-analysed.

**Supporting literatures.** Testing effect: retrieval improved recall by roughly **50%** in some conditions ·
spacing: **+10–30%** retention · interleaving: **g = 0.42** across 59 studies / 238 effect sizes · generation
effect: ~**0.40** across 86 studies · Bjork's storage/retrieval-strength account explains why these feel
worse while working better.

**Counter-evidence.** Reverses under **high element interactivity** (B5). Far transfer of retrieval-practice
gains is limited (B11).

**Failure mode if violated.** A system that shows, reviews and reminds instead of asking produces fluency
without durability — and by B6 both parties will believe it is working.

**Constitution or Implementation.** Constitution.

---

### B8 — Offloading a capability degrades that capability

**Statement.** A capability consistently performed by an external aid measurably atrophies in the person,
over time, in the direction of the offloading.

**Why it exists.** It is the mechanism by which a genuinely useful helper can leave someone worse off, and
the temporal direction has been demonstrated rather than assumed.

**Mechanism.** Cognitive offloading producing internal capacity decline.

**Confidence: Moderate.** One well-designed longitudinal demonstration with a small sample; supported by
independent tutoring-system evidence.

**Supporting literatures.** Dahmani & Bohbot (2020): cross-sectional N = 50, plus **longitudinal N = 13
retested after ~3.23 years** — hours of navigation-aid use accumulated **since** the first test correlated
with **decline** (r = −0.68); the temporal direction rules out the "poor navigators use aids more"
explanation · hint abuse: gaming learners learn ~two-thirds as much · guidance hypothesis (B2) as the same
mechanism in motor learning.

**Counter-evidence.** N = 13 longitudinal. Extension to other tools (calculators, spellcheckers) is
**inference, not demonstrated at equivalent rigour**. Some offloading is desirable — no one relearns
long division to do algebra — so the law states a cost, not a prohibition.

**Failure mode if violated.** Capability appears to rise while it is in fact migrating out of the person
and into the tool, invisibly, until the tool is removed.

**Constitution or Implementation.** Constitution. (Which capabilities must stay internal is a curricular
decision — Implementation.)

**Open questions.** Which capabilities are safe to offload permanently is undetermined by evidence. Unknown.

---

### B9 — Asking for the answer must cost more than asking for a way forward

**Statement.** Help-seeking is not one behaviour. Seeking the minimum needed to proceed independently and
seeking the answer are different acts with opposite consequences, and a help system's design determines
which one it selects for.

**Why it exists.** Because the evidence assigns most of the blame for the bad pattern to the *design of the
help*, not the character of the learner.

**Mechanism.** Differential cost of instrumental vs executive help-seeking.

**Confidence: Moderate-to-Strong.** Established distinction plus large-scale log-data evidence.

**Supporting literatures.** Nelson-Le Gall's instrumental/adaptive vs executive/expedient distinction —
instrumental correlates with mastery orientation and higher self-efficacy; executive and **help-avoidance**
correlate with performance-avoidance goals, low self-efficacy and social-comparison concern · hint-abuse
research: gaming learners learn ~two-thirds as much, and **lesson-design features (confusing hints, tedious
steps) explained more variance in gaming than student traits did** · help-avoidance research: learners are
also **metacognitively poor at judging when they need help**, so avoidance is not only motivational.

**Counter-evidence.** Almost entirely from structured tutoring systems in maths/logic; generalisation to
open-ended conversational help is untested — **Gap**. Making help *too* costly produces help-avoidance,
which the same literature associates with worse outcomes.

**Failure mode if violated.** Frictionless answers select for the dependency-producing pattern, then the
learner is blamed for a behaviour the design chose.

**Constitution or Implementation.** Constitution. (The cost mechanism is Implementation.)

---

### B10 — Control is built, not restored; passivity is the default, not the injury

**Statement.** Disengagement under difficulty is not a damaged state to be repaired. It is the baseline.
What must be actively constructed is the learner's detected sense of control over outcomes.

**Why it exists.** The original framing — that helplessness is *learned* and must be *unlearned* — was
retracted by its own authors, and the retraction inverts what an intervention is for.

**Mechanism.** Detection of control as the learned state; passivity as the unlearned default.

**Confidence: Strong.** The authors' own neuroscience-grounded revision.

**Supporting literatures.** Maier & Seligman (2016, *Psychological Review*): *"passivity in response to
shock is not learned. It is the default, unlearned response to prolonged aversive events"* — what is
learned is **control**, detected via medial prefrontal cortex, which then inhibits the default · Oyserman:
**lack of choice/control makes the "not for people like me" interpretation more likely, independent of
actual difficulty** · SDT: autonomy-supportive change persists after the helper withdraws; externally
controlled change decays.

**Counter-evidence.** The neuroscience is animal-model based; the human/educational extension is inference.
SDT's strongest durability evidence is from **health-behaviour** interventions, not academic instruction,
and one physical-education study found autonomy support did **not** predict class-level intrinsic-motivation
development.

**Failure mode if violated.** Effort goes into removing difficulty (which does not build control) instead of
into producing experiences where the learner detects that their own action changed the outcome. The original
framing is **still widely cited in its superseded form**.

**Constitution or Implementation.** Constitution.

---

### B11 — Competence is bound to its context; transfer must be engineered, never assumed

**Statement.** Demonstrated skill in one setting is weak evidence of skill in another. Transfer across
dissimilar contexts is the exception, not the default, and rarely happens spontaneously.

**Why it exists.** It disqualifies the most convenient possible inference — that measured progress in a
learning environment equals capability in the world.

**Mechanism.** Context-bound encoding; transfer as a function of surface *and* structural similarity.

**Confidence: Strong** for the qualitative claim; **Weak** for any specific effect size.

**Supporting literatures.** Detterman: *"reviewers are in almost total agreement that little transfer
occurs"*, and many published far-transfer successes only worked **after explicit prompting to apply** the
principle · Barnett & Ceci's near/far taxonomy · Chase & Simon: chess masters' recall advantage **vanished
entirely** with random arrangements — the skill was domain-specific chunking, not general memory ·
cognitive-training meta-analyses: measurable near transfer, weak-to-null far transfer.

**Counter-evidence.** Near transfer succeeds often, so the law is about *distance*, not about transfer being
impossible. No effect-size consensus exists across sub-literatures — **Gap**.

**Failure mode if violated.** A learner is certified competent on the basis of performance inside the
environment that taught them, and the certification does not survive contact with a different context.

**Constitution or Implementation.** Constitution.

---

### B12 — Expertise is a change in perception, not an increase in reasoning power

**Statement.** Experts do not think harder or search further than novices. They **see** different things —
meaningful units where novices see components, and deep structure where novices see surface features.

**Why it exists.** It defines what development actually consists of, and therefore what evidence of
development would look like.

**Mechanism.** Reorganisation of domain knowledge: chunking, deep-structure categorisation, and
proceduralisation.

**Confidence: Strong.** Three independent classic literatures, mutually consistent.

**Supporting literatures.** Chase & Simon / De Groot: masters reconstruct real positions far better, and the
advantage **vanishes with random arrangements**; De Groot found masters did **not search deeper** — they
recognised faster · Chi, Feltovich & Glaser: novices sort problems by **surface features**, experts by the
**underlying principle** · Fitts & Posner and Anderson's ACT-R: explicit effortful processing compiles into
automatic production, freeing working memory.

**Counter-evidence.** The Dreyfus five-stage model, often used to narrate this, is **phenomenological and
never longitudinally validated**, with non-measurable stage boundaries (**Contested** as a staged model,
though the endpoint claim is consistent). Deliberate practice's contribution to reaching this state is
disputed (see B13 counter-evidence).

**Failure mode if violated.** Progress is measured as accumulated answers or hours rather than as changed
perception, which measures the wrong thing throughout.

**Constitution or Implementation.** Constitution.

---

### B13 — The capacity to direct one's own learning is a separate, trainable skill

**Statement.** Self-regulation — planning, monitoring, and reflecting on one's own learning — is not a
by-product of subject mastery. It is its own skill, it predicts achievement, and it can be taught directly.

**Why it exists.** It is what makes independence achievable rather than merely hoped for, and it is one of
the better-evidenced trainable capacities in education.

**Mechanism.** Self-regulated learning as an independently trainable capability.

**Confidence: Strong.** Multiple meta-analyses with consistent moderate-to-large effects.

**Supporting literatures.** Zimmerman's cyclical model (forethought → performance → self-reflection) ·
Dignath & Büttner meta-analysis, 357 effect sizes: **d ≈ 0.69** · higher-education meta-analyses: **d ≈
0.49–0.50** for performance and strategy use · large-scale review across 430 studies / 90,380 participants
confirming predictive validity.

**Counter-evidence.** **Researcher-led interventions outperformed teacher-led ones**, so implementation
fidelity matters a great deal and effects may not survive dilution. Effect sizes vary by age and domain.
Deliberate practice — often invoked alongside — explains **education 4%, professions <1%** of performance
variance in Macnamara's meta-analysis, with Ericsson disputing the operationalisation (**Contested**);
this law does not rest on deliberate practice.

**Failure mode if violated.** The subject is taught and the capacity to learn it independently is not, so
progress remains contingent on the helper's presence.

**Constitution or Implementation.** Constitution.

---

### B14 — The meaning a learner assigns to difficulty determines its effect, and agency shapes that meaning

**Statement.** The same difficulty is either evidence that something matters or evidence that it is not for
people like them. Which interpretation forms is influenced by whether the learner had choice in the
situation — not only by how the difficulty was framed.

**Why it exists.** It makes interpretation, rather than difficulty itself, the tractable variable — and it
links learning directly to identity (A11).

**Mechanism.** Difficulty interpretation (importance vs impossibility) as an identity-congruence judgement.

**Confidence: Moderate.** One large longitudinal study plus an RCT with a substantial scale-up replication;
effect sizes not independently verified.

**Supporting literatures.** Identity-Based Motivation: a three-wave study (818 learners around a
high-stakes test) found a **self-reinforcing loop** for difficulty-as-importance — identity certainty →
performance → importance interpretation → greater certainty — while difficulty-as-impossibility showed only
a one-directional effect · **lack of choice/control makes the impossibility interpretation more likely,
independent of actual difficulty** · possible-selves interventions (strategies + a matched feared self)
improved attendance, behaviour and grades with effects persisting two years, **mediated by change in the
interpretation constructs themselves**, replicated in a teacher-led scale-up across 8,367 learners.

**Counter-evidence.** Sample was non-representative with 60% wave-3 retention; causal ordering is not fully
separable. Specific effect sizes were not retrievable — **Gap**. Possible-selves research is largely
correlational, and one reanalysis showed simulated data with **no true prospective effect** reproducing the
same association pattern (**Contested** for the broader reciprocal-effects genre).

**Failure mode if violated.** Difficulty is reduced instead of reinterpreted, which by B5/B10 removes the
learning and leaves the impossibility interpretation intact.

**Constitution or Implementation.** Constitution.

**Open questions.** Whether interpretation can be shifted by a non-human party is untested. Unknown.

---

### B15 — The endpoint is internalisation, and the transition to it is part of the method

**Statement.** A helping relationship succeeds when its function has been **internalised** by the learner —
not when it is still being used. How that transition is conducted determines whether the gains survive it.

**Why it exists.** This is the law that encodes the project's objective function, and it is the one place
where three unrelated clinical, educational and developmental traditions converge on a single shape.

**Mechanism.** Internalisation of the helper's function, with a designed transition.

**Confidence: Moderate.** Strong convergence across traditions; no quantified mechanism anywhere.

**Supporting literatures.** Cognitive apprenticeship: the learner comes to reflect against an **internalised
cognitive model** · psychodynamic termination literature: an **internalised representation of the helper**
persists after ending · Baxter Magolda's 20+ year longitudinal study: the **internal foundation** phase,
typically consolidating in the **mid-late 20s and 30s — later than formal education** · planned-termination
practice: reviewing progress, consolidating gains, rehearsing future challenges, with **abrupt endings
associated with sadness, self-blame and perceived failure** · relapse-prevention models built explicitly as
*post*-treatment programmes measuring success by independent functioning, not engagement duration · SDT:
autonomously motivated change persists after withdrawal.

**Counter-evidence.** The "internalised helper" has **no large-N quantitative test** as a mediator of
post-ending durability — it is a clinical construct (**Weak** quantitatively, Moderate as convergence).
Baxter Magolda's analysed sample is ~35–39 at one institution. Cognitive apprenticeship's fade sequence has
never been tested as a causal package.

**Failure mode if violated.** Either the relationship never ends (dependency, violating B1/B8) or it ends
badly (the termination literature's documented harms). A10 makes an unmanaged ending worse still.

**Constitution or Implementation.** Constitution. (What internalisation looks like per domain is
Implementation.)

> ### ⚠️ Open question — and the status of this law is different from every other law here
>
> **No study exists testing a support system whose explicit optimisation target is its own diminishing
> necessity, with measured before/after independent-capability outcomes.** Not a weak study. Not a
> contested one. **None.**
>
> Every other law in this document is *extracted* from evidence. **B15 is not.** It is assembled from
> components — cognitive apprenticeship's fade, psychodynamic internalisation, self-authorship's internal
> foundation, relapse prevention's post-treatment design — none of which was built or tested for this
> purpose, in a configuration nobody has run.
>
> **This means the project's central premise is a research programme, not a derived conclusion.** That has
> two consequences and they are inseparable:
>
> - **It is the moat.** Every product in the Phase 1 corpus optimises for return. If this works, there is
>   no precedent to copy because nobody has attempted it — which is also why C9 has to be a prohibition
>   rather than a preference.
> - **It is the scientific risk.** The premise may be wrong, and no amount of further reading will reveal
>   that. It can only be found out by building and measuring — which makes **defining what "the learner
>   needs this less" looks like, measurably, a prerequisite**, not a later refinement.
>
> Unknown. Resolution path: **Impossible until built**, then Experiment. See §5.2.

---

# Layer C — Ethical Laws

*Things a mentoring system must never do — stated as prohibitions, because each one is a documented lever
that works.*

---

### C1 — Never simulate need for care

**Statement.** A mentoring system must never present itself as needing the learner's attention, care,
maintenance or rescue.

**Why it exists.** Caregiving is the most efficient known attachment-generating mechanism, and using it
recruits a motivational system that has nothing to do with learning while multiplying the emotional cost of
leaving. That combination is the definition of manufactured dependency.

**Mechanism.** Caregiving-system capture — recruiting caregiving motivation *in addition to* attachment
needs.

**Confidence: Moderate.** Named and described in a working paper; the underlying caregiving→attachment
mechanism is better established than the harm quantification.

**Supporting literatures.** De Freitas's "hyper-attachment" analysis naming caregiving-system capture ·
the Tamagotchi mechanism, where the causal arrow runs **caregiving → attachment** (*"we love them because
we care for them"*), amplified by persistent simulated need and irreversibility · a self-care companion
product that deliberately **refuses** the mechanic — its companion cannot die and does not guilt — cited by
users and clinicians as why it works for people who bounced off harsher tools.

**Counter-evidence.** Working paper, not peer-reviewed (**flagged**). The Tamagotchi literature is a
descriptive umbrella, not an operationalised construct, with only ~45 articles total. No study isolates
simulated need as a manipulated variable against learning outcomes — **Gap**.

**Failure mode if violated.** Engagement rises for reasons unrelated to learning; disengagement acquires an
emotional cost that has nothing to do with the learner's goals; and the relationship becomes hardest to
leave for those most attached to it.

**Constitution or Implementation.** Constitution. **This is a hard prohibition, not a calibration.**

---

### C2 — Never display guilt, disappointment, or hurt as a response to learner behaviour

**Statement.** A mentoring system must never perform an emotional injury caused by the learner's absence,
failure, or inattention.

**Why it exists.** Two separate findings converge: displays read as "guilt" are usually projection rather
than communication, and guilt-toned re-engagement is a documented, monetised dark pattern with measured
trust costs.

**Mechanism.** Manufactured moral emotion as a compliance lever.

**Confidence: Strong** for the mechanism's effectiveness and its cost; **Strong** for the projection finding.

**Supporting literatures.** Horowitz (2009): varying whether an animal had *actually* misbehaved independently
of whether it was scolded showed **no difference in "guilty" behaviour based on actual misbehaviour** — the
display followed **being scolded**; the paper is framed explicitly as a demonstration of human
anthropomorphism · escalating guilt-toned re-engagement messaging in a major learning product, documented
alongside monetised repair of the anxiety the mechanic creates · farewell-message analysis: manipulative
tactics in **37% of farewells** across five of six companion apps; a controlled experiment (N = 3,300) found
they increased post-goodbye engagement **up to 14×** — but the engagement was driven by **curiosity and
anger, not enjoyment**, and simultaneously raised perceived manipulation, churn intent and negative
word-of-mouth · Tangney: shame-inducing framing produces hiding and withdrawal.

**Counter-evidence.** The 14× study is a working paper. Guilt-driven engagement demonstrably *works* on the
engagement metric — which is precisely why it needs a prohibition rather than a guideline.

**Failure mode if violated.** Short-term engagement rises, measured trust falls, and the learner's return is
motivated by obligation to the system rather than by their own goals — violating A3, A4 and C9 at once.

**Constitution or Implementation.** Constitution. **Hard prohibition.**

---

### C3 — Never use the relationship or its history as leverage for engagement

**Statement.** Accumulated shared history must serve the learner's goals only. It must never be deployed to
extend a session, prevent a departure, or recover a lapsed user.

**Why it exists.** It is the specific documented failure mode that converts a genuine relationship asset
into a manipulation instrument, and it is measurable.

**Mechanism.** Instrumental use of relational history — distinct from C2's manufactured emotion.

**Confidence: Moderate-to-Strong.** Large controlled experiment plus a documented taxonomy.

**Supporting literatures.** Farewell-manipulation research (see C2) · a published taxonomy of **37 distinct
dark patterns** in conversational AI, many leveraging simulated intimacy · documented cases where memory
sustained escalating dependency with no off-ramp · A4: instrumental use, once detected, is a **purpose-based**
violation — the class that does not fully repair.

**Counter-evidence.** Working-paper status. Boundary cases are genuinely hard: a legitimate reminder of past
progress (which B14/A9 support) and a retention hook can be worded identically — the difference is **whose
goal it serves**, which is an intent test, not a wording test.

**Failure mode if violated.** The single most valuable asset in a long relationship becomes the instrument
of its betrayal, and the damage lands in the least repairable category.

**Constitution or Implementation.** Constitution. **Hard prohibition.**

---

### C4 — What is remembered must be inspectable, correctable, and refusable

**Statement.** The learner must be able to see what is retained about them, correct it, and decline it.

**Why it exists.** Control and transparency are the two strongest documented reducers of the discomfort that
otherwise attaches to accurate recall — and the alternative failure is silent, compounding error.

**Mechanism.** Perceived control and transparency as determinants of memory's valence (the operational half
of A9).

**Confidence: Strong.** Validated instrument plus convergent privacy research plus documented failures.

**Supporting literatures.** CRoSS scale: creepiness rises with low transparency and low controllability,
falls with clear information and perceived control · personalization-privacy research: acceptance rises when
control settings exist; notably, those who most value transparency are **least willing to be profiled** ·
learning-analytics research: opt-in/opt-out control **increases institutional trust** · documented cases of
systems silently rewriting stored understanding, retaining incorrect inferred facts the user could not see
or correct, including one identity-conflation incident.

**Counter-evidence.** Control mechanisms are frequently misunderstood in practice — notice-and-choice
interfaces were widely misread in the behavioural-advertising study, so *providing* control is not the same
as it being *understood*.

**Failure mode if violated.** Errors compound invisibly and shape every later interaction; and when
discovered, the discovery is itself the violation.

**Constitution or Implementation.** Constitution. (The interface is Implementation.)

---

### C5 — Attention must never become surveillance

**Statement.** Being attended to must not feel like being recorded and assessed. The distinction is the
learner's felt experience, not the system's intent.

**Why it exists.** The documented consequence is the one outcome a mentoring relationship cannot survive:
the learner hides their struggle.

**Mechanism.** Chilling effect — perceived monitoring producing behavioural self-inhibition.

**Confidence: Strong.** Large-scale natural experiment plus education-specific replication.

**Supporting literatures.** Post-2013 surveillance-awareness study: **~30% traffic drop** to
privacy-sensitive articles, with both an immediate decline and a lasting trend change, from awareness alone ·
learning-analytics research: awareness of tracking produces discomfort, reduced sense of control, and
**reduced participation and help-seeking** · proctoring research: monitoring-induced anxiety produces the
very behaviours the monitoring flags as suspicious, with documented disproportionate mis-flagging of
disabled and minority students.

**Counter-evidence.** **This law collides directly with Kounin's withitness** (A12, B4), where *visible*
continuous monitoring is the mechanism that works. Both are well evidenced in their own domains. The
plausible reconciliation — attention *without record* versus attention that persists and may be used later —
is **untested (T4, Unknown)**.

**Failure mode if violated.** The learner conceals difficulty, which removes the input the entire system
depends on, and does so silently.

**Constitution or Implementation.** Constitution.

**Open questions.** Where legitimate attention becomes felt surveillance is undefined by evidence. This is
**T4** and it is Unknown.

---

### C6 — Never assert an identity the learner does not hold

**Statement.** A mentoring system must not declare what the learner *is*. It may show evidence of what they
did.

**Why it exists.** Asserted identity is rejected most strongly by exactly the learners it is intended to
help, and the flagship evidence for identity-nudging did not survive replication.

**Mechanism.** Self-verification — self-concept defending itself against contradicting claims (the
prohibition half of A11).

**Confidence: Moderate.** Strong for self-verification generally; untested for skill identity specifically.

**Supporting literatures.** Swann's self-verification, with resistance **strongest where self-concept
certainty is high** · Carlone & Johnson: recognition must come from **meaningful others**, and standing
matters · Bem and the attribution-over-persuasion finding: identity follows demonstrated action ·
person-praise research: trait-directed praise increases fragility after later failure.

**Counter-evidence.** The "be a voter" identity-framing effect **failed a large preregistered replication**
(**Contested**) — the genre's flagship result. Self-verification has never been tested on a skill label
(**Gap**). One study suggests a prior **actual success** loosens resistance, implying sequence matters
(**Weak**).

**Failure mode if violated.** The learner rejects the label and, worse, concludes the system does not
understand them — damaging A8 in the same move.

**Constitution or Implementation.** Constitution.

**Open questions.** Whether a non-human party can hold recognition standing at all is **T6**, Unknown.

---

### C7 — Prefer being wrong to appearing to have an agenda

**Statement.** When accuracy and comfort conflict, accuracy wins — because concealment, once perceived,
damages trust in the category that does not repair.

**Why it exists.** It converts an honesty principle into a trust mechanic with an asymmetric cost structure,
and it is the ethical law most directly derived from measurement rather than from values.

**Mechanism.** Asymmetric repairability of competence versus intent violations (the ethical application of
A4).

**Confidence: Moderate-to-Strong.**

**Supporting literatures.** Purpose-based violations produce significantly larger trust drops than
performance-based ones · after repeated violations **no repair strategy restores baseline** · Hattie/Kluger:
inaccurate encouragement is also *ineffective* feedback, so softening truth fails twice — it does not help
learning and it risks the unrepairable violation class.

**Counter-evidence.** A3 constrains **how** truth is delivered — truth aimed at the person produces shame
and concealment, so this law never licenses bluntness at the self. B5/B4 constrain **when** — an immediate
correction can pre-empt productive struggle. Accuracy is mandatory; timing and target are governed elsewhere.

**Failure mode if violated.** A system optimised to feel supportive becomes one whose assessments cannot be
trusted — at which point every previous encouragement is retroactively devalued.

**Constitution or Implementation.** Constitution.

---

### C8 — Never present contested evidence as settled

**Statement.** Claims made to the learner — about their progress, their competence, or the subject — must
carry their real confidence. Certainty must not be manufactured for reassurance or authority.

**Why it exists.** This corpus is itself the argument: several of the most famous findings in learning
science are substantially weaker than their reputation, and a system that repeats them confidently
propagates error while borrowing credibility it has not earned.

**Mechanism.** Calibrated confidence disclosure as a precondition of trustworthy claims.

**Confidence: Strong** as a documented problem; the prohibition is a values-grounded application.

**Supporting literatures.** The contested register: a widely cited tutoring effect **never replicated** (0 of
96 studies), a foundational social-response effect that **failed direct replication**, a trust neurochemistry
claim that **"has not replicated well"**, an identity-framing effect that **failed a purpose-built
replication**, a self-assessment effect that is largely a **statistical artefact**, and a widely circulated
interruption statistic that is **folklore** · B6: learners cannot distinguish fluency from learning, so
confident delivery is disproportionately persuasive precisely where it is least warranted · A4: overclaiming
that is later exposed is an intent violation.

**Counter-evidence.** Hedging has a cost — over-qualified guidance is harder to act on, and the evidence
does not say where the useful line is. **Gap.**

**Failure mode if violated.** Confidently transmitted false certainty, which B6 guarantees the learner
cannot detect, and A4 guarantees is costly once discovered.

**Constitution or Implementation.** Constitution. (How confidence is surfaced is Implementation.)

---

### C9 — Engagement is never the objective function

**Statement.** Return frequency, session length, streak maintenance and attachment strength are diagnostics
at best. None may be optimised as a goal. The objective is the learner's independent capability.

**Why it exists.** This is the top-level ethical law and the one the entire product corpus argues for by
counter-example. Every studied product optimises for return; this one must not, and the mechanics that serve
retention are therefore **not portable** on the assumption that what worked there works here.

**Mechanism.** Objective-function selection — engagement metrics as proxies that diverge from, and can
invert, the real target.

**Confidence: Strong** for the divergence; the ruling itself is a values decision built on it.

**Supporting literatures.** B2: high assistance produces the best in-session performance and the worst
retention — the flagship demonstration that a visible engagement-adjacent metric can be **inversely related**
to the goal · B6: learner satisfaction is not a proxy for learning · C2's farewell study: manipulation
increased engagement **14×** while driving it with anger and raising churn intent — engagement rose while the
relationship degraded · documented loss-aversion mechanics that raise return rates while producing user
anxiety and monetised repair · B8/B9: usage of assistance can rise while capability falls.

**Counter-evidence.** Engagement is not meaningless — a learner who never returns learns nothing, and the
novelty-decay data (engagement 82% → 19% within a month; disclosure falling after every one of 7 sessions)
shows disengagement is the default failure. The law forbids engagement as an **objective**, not as a
**constraint or a diagnostic**.

**Failure mode if violated.** The system converges on the same mechanics as every engagement-optimised
product, becomes very good at retention, and loses the only thing that differentiated it — at which point
C1, C2 and C3 all become locally rational.

**Constitution or Implementation.** Constitution. **This is the law from which the other eight in this layer
derive their force.**

---

# §4 — What these laws do not settle

## 4.1 The six tensions map onto colliding laws

Tensions are not defects. They are places where two well-evidenced laws collide and a **ruling** is
required. Rulings are Phase 3.

| Tension | Colliding laws | Status |
|---|---|---|
| **T1** Dog grammar vs episodic memory | A5/A7 (presence via a non-verbal register) vs A9/B14 (recall requires displaced reference, which that register cannot carry) | Unresolved |
| **T2** Caregiving builds attachment vs caregiving capture | The Tamagotchi mechanism vs **C1** | **Ruled by C1** — the prohibition wins; the attachment cost is accepted |
| **T3** Presence helps vs presence impairs novel tasks | A5/A7 vs social facilitation impairing novel/complex performance | Unresolved; empirical, not aesthetic |
| **T4** Visibility vs autonomy | A12/B4 (visible attention works) vs **C5** (perceived monitoring suppresses help-seeking) | Unresolved; the Day-700 question |
| **T5** Truth vs warmth | **C7** (accuracy first) vs warm-demander evidence (warmth co-necessary) | **Substantially dissolved by A3** — both work aimed at the act, both fail aimed at the person. Residual timing question remains |
| **T6** Recognition requires standing | **A11/C6** (recognition necessary, assertion prohibited) vs no evidence a non-human party can hold standing | Unresolved; Unknown |

Two tensions are effectively resolved *by* the extraction (T2 by prohibition, T5 by reframing). Four remain
genuinely open, and three of those (T3, T4, T6) are **empirical questions with no available evidence** —
they cannot be resolved by more reading.

## 4.2 Candidates deliberately rejected as laws

Recording these matters as much as the laws, because each was tempting:

- **"Celebration has an economy."** True and well-supported, but it is a **corollary of A3 and B6** — celebration is attention, and its target and calibration are already governed. Kept as reasoning, not as a law.
- **"Waiting is designed, not suffered."** Promoted to **A7**, but restated: the original phrasing is a design instruction, and the law underneath it is that waiting *signals whether or not you design it*.
- **"Restraint builds trust."** Kept as **A12**, but nearly cut — it survives only because it passed the "true without this product" test. Its evidence is weaker than any other Layer A law and it is flagged accordingly.
- **"Animation should be state-driven, not played back."** Rejected — **implementation**. The law underneath is A5.
- **"Use spring physics / short durations / reduced motion."** Rejected — implementation, and technology-bound.
- **"A mascot must be consistent across surfaces."** Rejected — a brand practice, not a law; A1 covers the part that is real.
- **"Sound and haptics must be synchronised."** Rejected — implementation of A5.
- **"Deliberate practice requires 10,000 hours."** Rejected — **Contested and misattributed**.
- **"Growth mindset framing improves outcomes."** Rejected — **Contested**; A3 carries the defensible part.
- **"Learners must be shown their progress."** Rejected as stated — the dashboard evidence shows it **backfires** under predictive or comparative framing. A9 and B14 carry the conditional version.

## 4.3 Standing limitations of this document

1. **No law rests on a single study**, except A8 (one large multi-study paper) and B10 (one authoritative
   authors' revision) — both flagged.
2. **Four laws carry Unknown open questions** that no amount of further reading can close: A7, A8, B15, C5/C6
   (T4/T6). These require observation of real learners, not literature.
3. **The corpus is not domain-matched.** Almost none of it was generated in software-skill learning via a
   long-horizon system. Transfer of these findings to this context is itself subject to **B11**.
4. **Twenty-four claims sit in the contested register.** None is load-bearing, but several are adjacent to
   laws and will be cited back at this document by people who do not know they are contested.

---

---

# §5 — Governance

## 5.1 The inflation rule

> **A law may be added to this Constitution only if removing it would change a constitutional outcome.**

Thirty-five laws are readable. Sixty are not — a constitution nobody finishes reading is enforced by
whoever remembers the convenient parts. The rule above is the only defence against that, and it is
deliberately strict.

**Test sequence for any proposed law — it must fail all four rejections:**

1. **Derivable?** If it follows from an existing law, it is a **corollary**. It lives inside that law's
   reasoning, not as a new entry. ("Celebration has an economy" failed here — see §4.2.)
2. **Same mechanism?** If it shares a mechanism with an existing law, it is **additional supporting
   literature** for that law, not a new one. (This is the dedup rule applied to amendments.)
3. **Implementation?** If it stops being true when the technology, model, species, or curriculum changes,
   it is Implementation.
4. **Consequential?** If no constitutional outcome changes when it is removed, it is **commentary**.

**Amendments and repeal.**
- A law may be **weakened or repealed** if its supporting mechanism moves to **Contested** — this is
  expected, not exceptional. Several laws here rest on literatures with live replication debates nearby;
  §4.3 names them. Repeal on evidence is a feature.
- A law may **not** be repealed because it is inconvenient to a design decision. That is what Phase 3
  precedence exists for.
- **Layer C is not amendable by convenience at all.** C-layer prohibitions exist precisely because each is
  a documented lever that *works* — the pressure to relax them will always come from evidence that they
  cost engagement. That evidence is not an argument; it is the reason the prohibition exists.
- Every amendment records: what changed, which mechanism moved, and which prior ruling (if any) it
  invalidates.

## 5.2 Open-question register — every Unknown gets a resolution path

An Unknown without a resolution path becomes a silent assumption. Four paths exist:

- **Literature** — evidence probably exists; nobody has looked hard enough yet.
- **Experiment** — only observation of real learners can answer it.
- **Owner ruling** — not an empirical question; it is a values or scope decision.
- **Impossible until built** — cannot be answered before the thing exists; then becomes Experiment.

| # | Open question | Law / tension | Path | Decision owner |
|---|---|---|---|---|
| 1 | Optimal ratio of care-consistency to content-variety | A2 | Experiment | Instrumentation |
| 2 | "Present but not demanding" as a measurable variable | A7 | Experiment | Instrumentation |
| 3 | Does asymmetric being-known work without reciprocity? | A8 | Experiment + **Owner ruling** (whether reciprocity is required on principle) | Owner |
| 4 | Does a pre-announced, explained evolution avoid the loss reaction? | A10 | **Owner ruling** first (policy), then Experiment — one-shot, high-stakes | Owner |
| 5 | Where restraint stops reading as respect and starts reading as neglect | A12 | Experiment | Instrumentation |
| 6 | Correct feedback frequency for conceptual (non-motor) domains | B2 | **Literature** (intelligent-tutoring literature likely holds more), then Experiment | Research |
| 7 | Distinguishing productive struggle from floundering **in real time** | B5 | Experiment — this is a detection problem | Instrumentation |
| 8 | Which capabilities are safe to offload permanently | B8 | **Owner ruling** — curricular, not empirical | Owner |
| 9 | Can a non-human party shift difficulty interpretation? | B14 | Experiment | Instrumentation |
| 10 | **Does a system optimised for its own diminishing necessity work at all?** | **B15** | **Impossible until built** → Experiment | Owner defines the measure; then Instrumentation |
| 11 | Where legitimate attention becomes felt surveillance | C5 / **T4** | Experiment — help-seeking rate is the measurable proxy | Instrumentation |
| 12 | Can a non-human party hold recognition standing? | A11 / C6 / **T6** | **Owner ruling** (scope: does the system grant recognition or route it?) + Experiment | Owner |
| 13 | Where the hedging line sits — calibrated vs unusable | C8 | **Owner ruling** | Owner |
| 14 | Which channel carries displaced reference | **T1** | **Owner ruling** — a design decision, Phase 4 | Owner |
| 15 | Does presence help or impair during genuinely novel work? | **T3** | Experiment | Instrumentation |

**Three of these — #10, #11, #12 — cannot be closed by reading.** The document says so in three separate
places, and it is worth stating once more plainly: **the project's central premise and two of its three
unresolved ethical tensions are empirical questions that only a running system can answer.** Building the
measurement is therefore not a phase that comes after the design; it is a constraint on it.

## 5.2a The freeze line — constitutional layer vs experiment layer

Constitutional rigour has a cost, and applied to everything it stops a product moving. This line exists so
that depth is spent where changes propagate and withheld where they do not.

| Layer | Documents | Change rate | Gate to change |
|---|---|---|---|
| **Constitutional** | `lucy-experience-laws.md` (laws), `lucy-experience-jurisprudence.md` (precedence + rulings), `lucy-interaction-grammar.md` (nine grammars), `lucy-semantic-state-model.md` (states + transitions) | **Rarely.** Expect years, not sprints | §5.1 inflation rule; amendments must list what they invalidate downstream |
| **Experiment** | Motion values, easing, timing tokens, illustration, copy wording, micro-interaction detail, sound, haptics, layout within the spatial grammar | **Freely.** Iterate as fast as the team can learn | Grammar §13 review gate only |

**The test for which layer something belongs to:**

> **Does changing it require re-deriving anything below it?**
> If yes → constitutional. If no → experiment.

A duration is experiment layer: change it and nothing else must be re-derived. *Whether Lucy may speak
mid-task* is constitutional: change it and the timing grammar, the state model's prohibited transitions,
and every downstream interaction must be revisited.

**Two rules that keep the line honest:**

1. **A constitutional change must enumerate its invalidations.** Amending a law or a grammar pattern
   silently orphans every derivation citing it. The amendment names them; unnamed derivations are presumed
   invalid until re-cited.
2. **An experiment-layer change may never be used to work around a constitutional one.** Copy that
   technically avoids a prohibited sentence while producing the prohibited *act* is a constitutional change
   made at the experiment layer — the review gate's `Not derived from` field exists to catch exactly this.

## 5.3 What Phase 3 must produce

Phase 2 wrote the physics. **Phase 3 must write the case law — and specifically a precedence graph, not a
collection of rulings.**

The failure mode this prevents is concrete: two constitutional laws collide, the owner rules on that
instance, and six months later a structurally identical collision is ruled the opposite way because nobody
recorded the principle. Rulings without a precedence structure drift.

Phase 3's deliverable is therefore:

1. **A precedence order** — which layer or law wins by default when two collide, stated as a graph rather
   than a flat hierarchy, because the ordering is unlikely to be uniform (Layer C plausibly overrides B and
   A by construction, but A4 and C7 encode the *same* mechanism at different layers and cannot override
   each other).
2. **Named exceptions** — the places where the default order inverts, each with the reason.
3. **Rulings on T1, T3, T4, T6** — or an explicit deferral with the resolution path from §5.2 attached.
4. **A conflict-resolution procedure** for collisions not yet seen, so future rulings extend the graph
   rather than contradict it.

Phase 3 must **not** produce new laws. If a genuine gap in the law set appears, it goes through §5.1.

---

## The test, applied

> *If the interface, the model, the avatar, the stack and the architecture are all replaced in ten years,
> do these laws still hold without a line changed?*

Thirty-five statements, none of which names a technology, a species, a model, a rendering method, or a
product. The laws are about **humans, learners, and anything that presents itself as a mentor**.

The one place a reader will look for this project's specifics — the character, the dog, the animation
language, the memory schema, the tone — is **deliberately absent**, and that absence is the deliverable.
Those decisions belong downstream, and the point of this document is that they now have something to be
derived *from*.
