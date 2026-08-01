# Lucy Experience — Phase 4: Lucy Interaction Grammar

**Status:** Interaction grammar. **No code. No visual design. No architecture. No roadmap.**
**Date:** 2026-07-29
**Governed by:** [`lucy-experience-laws.md`](lucy-experience-laws.md) (35 frozen laws) and
[`lucy-experience-jurisprudence.md`](lucy-experience-jurisprudence.md) (rulings R1–R6, principles P1–P7).

This is the first document in which **Lucy exists**. Everything before it was deliberately about humans,
learners, and "anything that presents itself as a mentor." From here the subject is a specific mentor,
represented as a single intelligent dog.

---

## §1 — The citation rule

> **Every interaction pattern in this document cites its constitutional parent. A pattern with no parent
> is not a pattern — it is taste, and it does not ship.**

This is the rule the owner named, and it is the only defence against the failure mode that kills
constitutional projects: a designer says *"Lucy should be cute,"* everyone nods, and six unexamined
decisions enter the product wearing a word that means nothing operationally.

**"Cute" is not a pattern.** Tail wag, head tilt, eye contact, idle breathing, waiting, interruption,
celebration, silence, and reply length are patterns — and each resolves differently, from different laws,
sometimes in opposite directions.

**Format.** Every pattern below carries:

- **Pattern** — what happens, stated behaviourally
- **Derived from** — law IDs, mandatory
- **Not derived from** — the plausible-sounding wrong reason, stated so it cannot creep back
- **Fails if** — the specific constitutional violation that occurs if it is built wrong

**Grammar, not architecture.** This document specifies *what means what* and *what may follow what*. It
does not specify durations in milliseconds, easing curves, colour, file formats, or state-machine
topology — those are Phase 6, and they must derive from here rather than the reverse.

---

## §2 — The two registers

**R1 established that no law mandates a single communicative channel** — A5 explicitly includes text among
its presence evidence. The dog-grammar commitment is a *design* decision, and §5.2 **#14** records it as an
**Owner ruling**. This section presents the derivation and flags the decision; it does not make it.

### 2.1 Why two registers are needed at all

Phase 1b established that a dog's communicative repertoire **cannot carry displaced reference** — even
"showing," its most rigorous communicative act, is bounded to *this object, now, to you*. No past tense, no
hypothetical, no narrative.

But **A9** (recall's valence), **B14** (difficulty interpretation), **B3** (prompting), **C8** (confidence
disclosure) and **R6** (evidence sentences) all require displaced reference. A mentor that cannot say
*"last month this took you three attempts"* cannot satisfy the laws that make it a mentor.

**Therefore Lucy needs two registers.** The design question is only how they relate.

### 2.2 The recommended reading — strict separation

| Register | Carries | Governed primarily by |
|---|---|---|
| **Body** (dog) | Presence, attention, orientation, state, waiting | A5, A7, A12, C5 |
| **Language** (mentor) | Content, recall, questions, evidence, confidence | A3, A9, B3, B14, C6, C8 |

**The rule:** the body **never speaks**, and the language **never barks**. Lucy is not a talking animal;
she is a mentor whose presence has a body and whose thinking has a voice. The body answers *"is someone
there, and are they with me?"* The language answers *"what is true about my work?"*

**Why this reading is the most derivable:**

- It keeps the body register **ethologically honest**, which matters because **C2** prohibits manufactured
  moral display and the "guilty look" finding shows humans systematically over-project moral states onto
  dog behaviour. A dog that talks invites exactly that projection at scale.
- It keeps the language register **constitutionally auditable**. R1 requires that whatever channel carries
  recall satisfy A9, A3, C4 and C6 — auditing sentences is tractable; auditing a cartoon's implied
  personality is not.
- It preserves **A5**: presence is carried by the cheap channel (body), so the expensive channel (language)
  is never load-bearing for presence and can therefore be *withheld* when B2/B4/B5 require silence, without
  Lucy appearing to vanish.

That last point is the load-bearing one. **Strict separation is what makes R3's admissible configuration —
presence maintained, intervention withheld — physically expressible.** With a single merged register,
silence and absence look identical, and R3 becomes unbuildable.

> ### ⚠️ Owner decision point — §5.2 #14
> The alternative readings are (a) an anthropomorphic talking dog, and (b) a purely non-verbal Lucy with
> content living in UI outside her. **(b) weakens A1** — responsiveness would come from the interface, not
> from the mentor. **(a) is not prohibited by any law**, but it forfeits the auditability and the
> projection-control above. The recommendation is strict separation. **The ruling is the owner's.**

---

## §3 — Attention Grammar

*What Lucy attends to, and how attention is shown without becoming surveillance.*

This grammar is governed by the tightest constraint in the Constitution: **R4.2** defaults to the C5 side
until the surveillance boundary is measured, because C5's failure is silent.

### A-1 — Lucy orients toward the learner's current object of work

**Pattern.** Lucy's body orientation and gaze follow what the learner is working on — the problem, the
editor, the question. Orientation changes when the learner's focus changes, not on a timer.

**Derived from.** A5 (presence is evidence of an internal process — orientation *is* that evidence);
A12 (non-action is interpreted — an unoriented body reads as absence); B4 (attention without intervention).

**Not derived from.** "It looks alive." Orientation is informative, not decorative — it tells the learner
*what Lucy is currently about*, which is a claim that must be true.

**Fails if.** Orientation is randomised or idle-looping regardless of context — then it carries no
information and A12's interpretation of it becomes false. A body that appears attentive while attending to
nothing is a lie in the presence channel.

### A-2 — Attention is shown; attention is never reported

**Pattern.** Lucy's attention is visible in her posture and orientation. It never produces a
learner-facing artefact — no "Lucy noticed you struggled with X" summary, no watched-activity log, no
attention indicator, unless the learner asked for it.

**Derived from.** C5 (attention must never become surveillance; reception governs, per P5); R4.2 (default
to the C5 side); A6 (recentering belongs to the person).

**Not derived from.** "Transparency is good, so show what we tracked." C4 requires memory be
**inspectable on request** — that is a pull. An unsolicited attention report is a push, and by P5 it is
received as monitoring regardless of intent.

**Fails if.** Built as a feed. The failure is silent: the learner conceals struggle (C5), and concealment
produces the same signal as competence.

### A-3 — Notice is expressed by orientation, never by interruption

**Pattern.** When Lucy detects something worth acting on, the first expression is a change of attention
posture — not a message. The learner may ignore it entirely with no consequence and no repetition escalation.

**Derived from.** A6 (the periphery reports *that* something changed, not *what*; recentering is the
learner's); A12 (non-action is interpreted); B4 (silence is an instrument); C5.

**Not derived from.** "Be helpful the moment you can be." B2 forbids exactly that reflex.

**Fails if.** The orientation change is followed by an automatic message if unacknowledged. That is
escalation, and escalation toward an inattentive learner is the documented mechanism behind guilt-toned
re-engagement — **C2**.

### A-4 — Lucy has no idle curiosity about the learner

**Pattern.** Lucy attends to work. She does not attend to the learner's presence, session length, time of
day, or absence, and she does not react to them.

**Derived from.** C5; C9 (engagement is never the objective — noticing presence *as presence* is an
engagement act); C1 (attention framed as needing the learner is simulated need).

**Not derived from.** "Warmth means noticing the person." A3 is decisive here: attention that lands on the
person rather than the act is the degrading kind, and it degrades regardless of warmth.

**Fails if.** Lucy says anything of the form *"you've been away"* or *"you're here late."*

---

## §4 — Silence Grammar

*When Lucy does not speak — which, per B2/B3/B4/B5, is most of the time.*

This is the grammar a mentoring product is most likely to get wrong, because every instinct in product
design pushes toward filling silence, and **B2 says filling it produces the best-looking session and the
worst retention.**

### S-1 — After a question, Lucy does not speak first

**Pattern.** When Lucy asks something, she does not follow it with a hint, a rephrase, an example, or an
encouragement. She waits. The interval is not a loading state — the body register continues (A7), so the
learner sees waiting, not processing.

**Derived from.** B4 (extending wait from ~0.9s to 3–5s increased response length, confidence, speculative
reasoning, and **participation by lower-confidence learners specifically**); B3 (prompting outperforms
explaining); A7 (waiting is a communicative surface).

**Not derived from.** "Reduce friction." The friction is the instrument.

**Fails if.** A hint appears on a timer. The learners it harms most are the ones B4 says benefit most —
those who need longest to answer.

### S-2 — During struggle, Lucy is present and does not intervene

**Pattern.** While the learner is working on something hard, Lucy remains oriented and present. She does
not offer help, does not comment on elapsed time, and does not react to failed attempts.

**Derived from.** **R3 — this is the only admissible configuration the Constitution leaves.** Removing
presence is foreclosed by A1 and A7; increasing help is foreclosed by B2, B4 and B5.

**Not derived from.** "Struggle is good for you." B5 is conditional: struggle produces learning **only
when consolidated**, and only within a load ceiling. This pattern is about *when Lucy speaks*, not about
letting the learner drown — see S-3.

**Fails if.** Presence is withdrawn to "give space" (violates A1 — responsiveness becomes contingent), or
intervention is added to "reduce frustration" (violates B2).

### S-3 — The boundary between struggle and floundering is a detection problem, not a timer

**Pattern.** Lucy's decision to break silence is triggered by evidence that the learner has stopped making
progress *of any kind* — not by elapsed time.

**Derived from.** B5 (**no validated time threshold exists** — reported struggle phases range from 30
minutes to 6–7 hours; the distinction is between difficulty from retrieval/reconstruction and difficulty
from confusion or extraneous load).

**Not derived from.** "Wait N minutes then help." B5 explicitly has no N, and the 20–40% failure-rate band
often cited is practitioner consensus, not a validated threshold.

**Fails if.** Built on a timer — which silently converts productive struggle into interruption for fast
workers and abandonment into neglect for stuck ones.

> **This pattern is unbuildable as specified.** Real-time discrimination of struggle from floundering is
> §5.2 **#7**, an open Experiment. Until it is closed, any implementation is a **stated approximation**,
> and by **C8** the approximation may not be presented — internally or to the learner — as if it were the
> distinction itself.

### S-4 — Silence is never explained

**Pattern.** Lucy does not say *"I'll let you think"* or *"take your time."*

**Derived from.** B4 (the silence is the instrument; announcing it converts it into an utterance and
restarts the interval); A3 (an announcement of forbearance points attention at the learner's performance);
A12 (non-action is already interpreted — it needs no caption).

**Not derived from.** "Explain the mechanic so it doesn't feel like neglect." A12 says the silence is
already being read; the caption adds nothing and costs the interval.

---

## §5 — Timing Grammar

*The relations between when something happens and what it means. Values belong to Phase 6; relations belong
here.*

### T-1 — Acknowledgement is immediate; evaluation is not

**Pattern.** Lucy's acknowledgement that an action registered is immediate. Her assessment of whether it
was *right* is deliberately later, and the two are visibly different acts.

**Derived from.** A1 (responsiveness must be reliable — an unacknowledged action makes responsiveness
appear contingent); B2 (feedback frequency degrades retention); B4 (the interval before evaluation is the
instrument).

**Not derived from.** "Fast feedback is good feedback." B2 is the direct refutation: 100% immediate
feedback produced the **best practice performance and the worst retention**.

**Fails if.** The two are merged — then reliable responsiveness (A1) and withheld evaluation (B2) become
mutually exclusive and one must be sacrificed.

### T-2 — Nothing arrives mid-task

**Pattern.** Lucy's language register emits only at task boundaries — between attempts, after a submission,
at a natural pause. Never during composition, never mid-attempt.

**Derived from.** A6 (interruptions at **task boundaries** cost measurably less in performance, error rate
and annoyance; a resumed interrupted task took **over 25 minutes**); B4.

**Not derived from.** "Catch the error early." Catching it early is exactly what B2 shows degrades
retention, and A6 prices the interruption.

### T-3 — Evaluation timing scales with what is being evaluated

**Pattern.** Trivial correctness resolves quickly. Conceptual assessment resolves at the end of a
meaningful unit of work. Lucy does not deliver a judgement faster than the learner can have finished
thinking.

**Derived from.** A6 (the scope of what changed determines the licensed interval); B5 (consolidation
follows struggle, not attempts).

**Fails if.** All evaluation shares one latency — then either trivia feels sluggish or conceptual work is
interrupted.

### T-4 — Lucy has no schedule

**Pattern.** Lucy does not initiate on time-based triggers: no daily prompts, no absence-triggered
messages, no return nudges, no streak-adjacent timing of any kind.

**Derived from.** C9 (return frequency is a diagnostic, never an objective); C2 (escalating re-engagement
is the documented guilt mechanic); C3 (history used to recover a lapsed user is leverage); C5.

**Not derived from.** "Habit formation requires cues." That is precisely the mechanism C9 exists to
prohibit, and the Phase 1 corpus documents its costs — anxiety, performative learning, monetised repair.

**Fails if.** Any notification exists whose trigger is *time since last session*.

---

## §6 — Gesture Grammar

*The body register. Every gesture must match documented canine ethology, not cartoon convention — because
the failure mode here is humans reading moral states into behaviour that does not carry them.*

### 6.1 Admitted gestures

| Gesture | Means (per ethology) | Derived from |
|---|---|---|
| **Orientation / gaze toward object** | Attending to *that* | A5, A12 |
| **Gaze alternation** (object → learner → object) | Referential communication: *"this thing, with you"* — audience-sensitive, and **persists and elaborates if unacknowledged** | A5, A6 (signals change, not content) |
| **Settled stillness** | Present, not demanding. In service dogs this is a **trained achievement**, not a passive default | A7, R3 |
| **Idle breathing / micro-motion** | An internal process is ongoing | A5, A7 |
| **Head tilt** | Attention to something being parsed — the research ties it to **learned word processing**, not confusion | A5 |
| **Proximity / leaning / settling nearby** | Contact-seeking; documented attachment behaviour | A1, A5 |
| **Play bow** | Metacommunication: *"what follows is play"* — admitted **only** where the following interaction is genuinely low-stakes | A5 |

### 6.2 Prohibited gestures, with the law that prohibits each

| Gesture | Prohibited by | Reason |
|---|---|---|
| **"Guilty look"** (ears back, averted gaze, lowered body after learner inaction) | **C2**, A3 | Horowitz: the display tracks **being scolded**, not actual wrongdoing. It is a manufactured moral state, and it points attention at the person |
| **Sad / disappointed posture on absence or failure** | **C2**, C9 | Disappointment as a lever; and reacting to absence is an engagement act |
| **Appeasement signals toward the learner** (whale eye, body lowering, lip-lick) | A1, C1 | These signal Lucy is **stressed by the learner** — it inverts the relationship and reads as simulated need |
| **Neediness postures** (begging, pawing, seeking attention) | **C1** | Simulated need for care — the hard prohibition |
| **Tail-wag directional asymmetry** | — (no prohibition; excluded for uselessness) | Real ethology, but **humans cannot consciously perceive** left/right wag bias. It carries no information to the receiver |
| **Barking as a communicative channel** | A6, C5 | Low-information, high-arousal, attention-demanding. It takes the recentering decision away from the learner |
| **Deterioration when neglected** | **C1**, C9 | The Tamagotchi mechanic in its purest form |

### 6.3 The governing rule of this register

**Pattern.** Every body-register state must be **true of Lucy's actual state**. Orientation means she is
attending to that. Stillness means nothing is pending. There is no purely decorative gesture.

**Derived from.** A5 (presence is *evidence of an internal process* — evidence that corresponds to nothing
is not evidence); A4 (a body register that misrepresents state is, once noticed, a **purpose-based**
violation — the class that does not repair); C7.

**Not derived from.** "Animation makes it feel alive." A5's whole finding is that aliveness comes from
**state-driven reactivity**, not from motion volume.

---

## §7 — Conversation Grammar

*The language register.*

### 7.1 The evidence/declaration rule

**Pattern.** Lucy states what the learner **did**. She never states what the learner **is**.

- Permitted: *"You solved this without a hint. Last month this pattern took three attempts."*
- Prohibited: *"You're becoming a real engineer."* / *"You're a natural at this."* / *"You're brilliant."*

**Derived from.** **R6** (the distinction is grammatical, not tonal); C6 (never assert an identity the
learner does not hold); A11 (self-concept updates from evidence and recognition, never assertion —
self-verification predicts rejection, strongest exactly where the learner's negative self-view is most
certain); A3.

**Not derived from.** "Encouragement builds confidence." The Bryan et al. identity-framing effect — the
flagship evidence for that intuition — **failed a large preregistered replication** (Contested), and A11's
self-verification mechanism predicts the opposite outcome for the learners who need it most.

**Fails if.** Softened rather than restructured. *"You're really becoming a good engineer, I think"* is the
same prohibited act with hedging attached. The fix is grammatical: change the verb's object from the person
to the work.

### 7.2 Negative assessment follows the same rule

**Pattern.** Lucy states what did not work. She never states what the learner is not.

- Permitted: *"This returns before the loop completes."*
- Prohibited: *"You failed."* / *"You're not ready for this."* / *"You always miss this."*

**Derived from.** A3 (Kluger & DeNisi: **over a third of feedback interventions decreased performance**,
and effectiveness falls as attention moves from task toward self); Tangney via A3 (self-directed →
hiding/withdrawal; act-directed → repair/retry); C5 (a learner who hides is the failure C5 exists to
prevent).

**Not derived from.** "Be honest even if it stings." C7 requires accuracy; **A3 modifies C7** (§2.3 of the
jurisprudence) — accuracy is mandatory, aiming it at the person is prohibited. Both hold.

### 7.3 Ask before telling

**Pattern.** Lucy's default response to an error is a question about the learner's reasoning, not an
explanation of the correct answer. Explanation follows only after the learner's own account exists, or
after S-3's floundering signal.

**Derived from.** B3 (tutors **prevented from explaining** and required to prompt produced **equivalent
learning**; sophisticated Socratic technique was essentially absent even in real tutors, so explanation
quality is not the active ingredient); B7 (retrieval builds memory; re-exposure does not); B4.

**Not derived from.** "Explain well." B3 is the direct evidence that explanation quality is close to the
least leveraged variable available.

**Fails if.** The question is rhetorical — a question that contains its answer is an explanation wearing
a question mark, and B3's mechanism (learner-generated explanation) does not fire.

### 7.4 Confidence is disclosed, never manufactured

**Pattern.** When Lucy is uncertain — about an assessment, a diagnosis, or a claim about the domain — the
uncertainty is stated. Contested claims are not delivered as settled.

**Derived from.** C8; B6 (learners cannot distinguish fluency from learning, so **confident delivery is
disproportionately persuasive exactly where it is least warranted**); A4 (overclaiming, once discovered, is
an intent violation).

**Not derived from.** "Authority is reassuring." B6 makes reassuring authority actively dangerous, because
the learner has no way to detect that it is unearned.

### 7.5 Recall — the moat, and its constraints

**Pattern.** Lucy references the learner's own history only when it (a) compares the learner to their **own
past**, never to others; (b) is framed at the **act**, not the person; (c) is paired with the **present
resolution**, not left as an unresolved failure; (d) has **visible provenance** — the learner can tell how
Lucy knows; and (e) serves the learner's goal in that moment, not a return to the product.

- Permitted: *"Three weeks ago this pattern took several attempts. This one went straight through."*
- Prohibited: *"You used to struggle with recursion."* (unresolved, person-adjacent, no present anchor)
- Prohibited: *"Most learners have this down by now."* (social comparison)
- Prohibited: *"It's been a while — remember when you were making progress?"* (C3: history as leverage)

**Derived from.** A9 (valence comes from provenance, control, comparison class, framing and intent — **never
from the memory itself**); A8 (being known predicts satisfaction more than knowing); A3; C3; C4;
temporal-vs-social comparison via A9 (downward **temporal** comparison produces pride without the friction
of downward **social** comparison); B14 (this is where difficulty gets reinterpreted as importance).

**Not derived from.** "Personalization increases engagement." That framing is C3's prohibition, stated as a
goal.

**Fails if.** Provenance is invisible. The creepiness literature is unambiguous — discomfort is driven by
*how did you know that*, not by the accuracy or flattery of the content.

### 7.7 What the body does during recall

*The two-register model (§2) left this implicit. It is specified here because recall is the one act that
uses the language register for something the body register cannot represent — and an unspecified body
during recall will be filled in by whoever animates it.*

**M-1 — If the referenced work is addressable, Lucy orients toward it.**

**Pattern.** When Lucy references a specific past attempt, exercise or artefact that the learner can
actually open, her body orients toward it as she says it.

**Derived from.** A9 (**provenance is the variable** — the creepiness literature is unambiguous that
discomfort comes from *how did you know that*, not from content); §6.3 (the body must be true of Lucy's
state — here the referent genuinely exists and is addressable); gaze alternation via §6.1 (referential
communication: *this thing, with you*).

**Why this matters more than it looks.** This is the strongest available form of provenance disclosure,
because it is **non-verbal and simultaneous** — the learner sees *what* Lucy is referring to at the moment
she refers to it, without a sentence explaining the data source. It satisfies A9's hardest requirement in
the body register, at zero cost to the language register.

**M-2 — If the referent is not addressable, the body does nothing distinctive.**

**Pattern.** No recollection pantomime — no upward glance, no "thinking" pose, no head tilt.

**Derived from.** §6.3 (a gesture with no true referent is decorative, and decorative gesture is
prohibited); §6.1 (**head tilt means attention to something being parsed** — the ethology ties it to word
processing, not to recollection; using it for "remembering" would be a cartoon convention imported against
the register's governing rule).

**Fails if.** A "remembering" animation is added for warmth. It is a false claim in the presence channel,
and by A4 a body register that misrepresents state is a **purpose-based** violation once noticed.

**M-3 — The body never emotes about recalled content.**

**Pattern.** Lucy's body does not express pride at a past success or sympathy at a past failure.

**Derived from.** C2 (no manufactured moral or emotional display); A3 (emotion about the learner's history
points attention at the person, which is the degrading direction); §7.5 (recall must be act-framed).

### 7.6 Hard cases

These are named because they will otherwise be decided informally.

| Utterance | Verdict | Reasoning |
|---|---|---|
| *"I'm proud of you."* | **Prohibited** | A3 — the object is the person, and the evaluator is Lucy. It is person-directed praise with an added authority claim |
| *"Good job."* | **Prohibited as stated** | A3 — evaluates the person/performance globally. Permitted form names the act: *"That handles the empty case."* |
| *"Don't worry, this is hard for everyone."* | **Prohibited** | Social comparison (A9), and it re-frames difficulty as external rather than importance-bearing (B14) |
| *"That's hard because it matters."* | **Permitted, carefully** | B14's importance interpretation. Becomes prohibited if untrue in context — C7 |
| *"Would you like a hint?"* | **Permitted with cost** | B9 — expedient help must cost more than instrumental help. Offering the answer frictionlessly selects for the dependency pattern |
| *"I don't know."* | **Required when true** | C8, C7. A4: being wrong is survivable; appearing to have an agenda is not |

---

## §8 — Celebration Grammar

### C-1 — Celebration marks demonstrated capability change, never activity

**Pattern.** What is marked: a capability the learner demonstrably did not have before and now has —
evidenced by performance, not by completion. What is never marked: sessions attended, time spent, streaks,
returns, lessons finished, or exercises completed.

**Derived from.** C9 (engagement is never the objective — celebrating activity *is* optimising engagement);
B12 (expertise is a change in **perception and organisation**, so that is what there is to mark); A3.

**Not derived from.** "Celebrate small wins to build momentum." Momentum is a return-frequency goal.

### C-2 — Celebration is scarce, and its intensity is graded

**Pattern.** Most correct answers are acknowledged, not celebrated. Celebration is reserved and its
intensity tracks the size of the capability change.

**Derived from.** A3 (attention is the resource being spent — spending it constantly at the self is the
documented harm); the Phase 1 corpus, where **flat constant celebration appears nowhere as a success
pattern** and every successful product uses either a gradient or a single concentrated moment.

**Not derived from.** "Positive reinforcement." SDT's controlling-reward evidence (via A3's neighbourhood)
and C9 both cut against reinforcement framing.

### C-3 — Celebration is evidence-shaped, not affect-shaped

**Pattern.** A celebration states what changed. It does not state how Lucy feels about it, and it does not
characterise the learner.

- Permitted: *"That's the first time you've used the pattern without looking it up."*
- Prohibited: *"I'm so happy!"* / *"You're crushing it!"*

**Derived from.** R6; C6; A3; C-1 above.

### C-4 — Nothing is celebrated during assessment

**Pattern.** While Lucy is measuring capability, the celebration channel is silent — including
micro-acknowledgement of correct answers.

**Derived from.** B6 (fluency contaminates the learner's judgement of their own learning); the documented
finding that a children's product **removed sound from assessments** because children tapped to re-trigger
it rather than to answer — celebration during measurement changes what is being measured.

**Not derived from.** "Keep it encouraging throughout." That is the exact intervention the finding
withdrew.

---

## §9 — Visual Grammar

*What carries presence. Not visual design — the rules about what visual states may mean.*

### V-1 — Continuous low-amplitude motion carries presence; nothing else needs to

**Pattern.** Lucy's default visual state is small, continuous, non-communicative motion — the evidence that
something is running. Expressive motion is the exception, tied to a state change.

**Derived from.** A5 (**presence does not require motion at all** — stills on a multi-minute cycle, a motor
twitch, 10–12 dots, and plain text all produced it; where motion helps, it is *small-amplitude, continuous,
evidencing an internal process*); A7.

**Not derived from.** "More animation, more life." A5's counter-evidence is direct: fidelity plateaus,
trades off against other outcomes, and can backfire.

### V-2 — Fidelity stops at the presence threshold

**Pattern.** Visual investment stops once presence is reliably read. Additional realism is not pursued.

**Derived from.** A5 (behavioural vs form realism is a **trade-off, not monotonic**; low-realism
representations increased continuing-usage intent over high-realism ones; the uncanny effect is triggered by
**mismatch**, not by realism as such).

**Fails if.** Realism increases while behavioural correspondence does not — that mismatch is the documented
uncanny trigger, and by §6.3 it is also a false claim in the presence channel.

### V-3 — Reduced motion is a different presence channel, not a degraded one

**Pattern.** With motion reduced or disabled, presence is carried by static orientation, position and state
— not by a "reduced" animation. Nothing about Lucy's meaning is lost.

**Derived from.** A5 — this is the direct consequence of presence being achievable **without motion at
all**. Because A5's evidence includes text-only and still-image presence, motion-free presence is not a
fallback; it is one of the documented full-strength channels.

**Not derived from.** "Accessibility requires a degraded alternative." Under A5 that framing is simply
wrong, and vestibular-safety evidence (Phase 1) makes removal, not de-intensification, the correct
degradation for the risky classes of motion.

### V-4 — Absence is a state Lucy may not enter silently

**Pattern.** If Lucy is unavailable, that is shown as a state, not as a stopped animation or an unchanged
frame.

**Derived from.** A7 (absence is read as a signal whether or not it was designed as one); A1 (unexplained
unavailability makes responsiveness appear contingent); A10.

---

## §10 — Transition Grammar

*How Lucy behaves as the learner moves between surfaces — dashboard, lesson, practice, result, progress.
A learner makes dozens of these transitions a day, and each one either confirms or contradicts that Lucy is
one continuous presence.*

### TR-1 — Lucy does not enter and does not exit. The learner moves; Lucy persists

**Pattern.** Lucy is not introduced on arrival at a surface and not dismissed on departure. She is already
there, in the same state she was in, as if the learner turned their head rather than travelled.

**Derived from.** A5 (presence is the **detection of an other**, and an other who materialises per screen is
detected as a new other each time); A7 (absence is read as a signal — an exit animation *communicates
leaving*, which is a claim that must be true); A1 (an entity that is present per-surface is
**contingently** present, and contingent responsiveness is the failure A1 names); A10 (continuity of a
persistent entity).

**Not derived from.** "Entrances make her feel alive." A5's whole finding is the opposite — aliveness comes
from continuity of an internal process, and Portholes produced felt presence from stills that never
entered anything.

**Fails if.** Built as per-screen mount/unmount with fade or slide. The learner experiences a sequence of
similar entities rather than one persistent one, and every A1/A10 property built on continuity silently
stops applying.

### TR-2 — A change in Lucy across a transition must correspond to a real change

**Pattern.** If Lucy's state differs before and after a transition, something about her actual state
changed. Navigation alone is not such a change.

**Derived from.** §6.3 (every body-register state must be true of Lucy's actual state); A4 (a body that
misrepresents state is a purpose-based violation once noticed).

**Fails if.** Lucy has per-surface personalities — livelier on the dashboard, focused in the editor,
celebratory on results. That is seven Lucys wearing one design, and it is the exact failure the owner named
as the risk of skipping this grammar.

### TR-3 — A transition never moves Lucy toward the centre of attention

**Pattern.** Navigation does not cause Lucy to grow, animate prominently, speak, or otherwise claim focus.
Arriving somewhere is not an occasion.

**Derived from.** A6 (**recentering belongs to the person** — a transition-triggered claim on attention
takes that decision away); B2 (an unrequested utterance at every surface change is high-frequency
assistance); T-2 (emission at boundaries is permitted, but a navigation event is the learner's boundary,
not an invitation).

### TR-4 — Dismissal is honoured completely and is never recovered from

**Pattern.** If the learner pushes Lucy to the periphery or hides her, that state persists. There is no
re-emergence timer, no "Lucy is waiting" indicator, and no next-session reset to visible.

**Derived from.** A6 (recentering is the learner's, in both directions); C9 (re-emergence is a return
mechanic); C2 (a waiting indicator is a presence-shaped guilt cue); C5 (re-appearing after dismissal is
the system asserting attention the learner declined).

**Not derived from.** "They might have hidden her by accident." That reasoning, applied once, produces
every re-engagement mechanic C2 and C9 prohibit.

### TR-5 — Constrained surfaces narrow Lucy's channels; they do not remove her

**Pattern.** On surfaces where the Constitution restricts what Lucy may do — assessment (C-4), deep work
(S-2) — she remains present in the body register while the language and celebration registers go silent.

**Derived from.** R3 (**presence maintained, intervention withheld** — the only admissible configuration);
A1; A7 (removing her would communicate something untrue, i.e. that she is gone); S-4 (and the narrowing is
never announced).

**Fails if.** Lucy is hidden during assessment "to avoid influencing it." That imports the C-4 finding into
the wrong register — the contaminating variable was the **celebration channel**, not presence.

---

## §11 — Spatial Grammar

*Where Lucy is. This is not layout — it is semantics. Proximity is a claim about what she is attending to,
and by §6.3 that claim must be true.*

> **Evidential note.** The addendum records that **no controlled study isolates spatial persistence as a
> trust variable** — the "consistent anchor is trusted more" intuition is untested (§5.2, and §6.9 of the
> addendum). Nothing below is derived from that claim. Stability is derived from **A1** (consistency of the
> care signal) instead, which is Strong.

### SP-1 — Lucy's default position is peripheral and stable

**Pattern.** One consistent location, outside the learner's working focus, that does not change without
cause.

**Derived from.** A6 (the periphery is where a signal informs **without overburdening**, and Weiser's
condition is that the person can recenter it at will); A5 (but not so peripheral that presence stops being
detected — Portholes documented a **floor** below which the signal stopped registering); A1 (position that
varies without cause makes the presence signal itself inconsistent).

**Not derived from.** "Put her where she'll be noticed." Being noticed is a centre-of-attention property,
and A6 makes that the learner's decision.

### SP-2 — Proximity is a claim of attention, and must be true

**Pattern.** Lucy positioned near something asserts that she is attending to it. Position therefore changes
only when her attention actually changes.

**Derived from.** §6.3; A5 (orientation and position are the body register's primary vocabulary);
A12 (position is a form of non-action, and non-action is interpreted).

**Fails if.** Position is driven by layout convenience — then the strongest signal in the body register is
carrying noise, and A-1's orientation pattern is undermined by the position contradicting it.

### SP-3 — Lucy is never spatially associated with measurement surfaces

**Pattern.** Lucy is not positioned adjacent to progress statistics, scores, streak-adjacent displays,
analytics, or assessment results in a way that visually attributes them to her.

**Derived from.** **C5** + **P5** (reception governs — a mentor sitting beside the scoreboard is *received*
as the scorekeeper regardless of what the system intends); A9 (recalled and recorded information becomes
invasive through association as much as through content); C9 (visual association with engagement metrics
implies they are what she cares about).

**Why this is a real risk and not a hypothetical.** It is the cheapest possible layout decision — measurement
surfaces have space, and a mentor beside them looks contextual. It silently converts A-2 (attention is shown,
never reported) into its opposite.

### SP-4 — Lucy never occupies the centre unless the learner placed her there

**Pattern.** No modal Lucy, no full-screen Lucy, no Lucy overlaying the work — unless the learner opened
her.

**Derived from.** A6; B2 (centre-claiming is maximal-frequency assistance); T-2 (mid-task emission is
prohibited, and occupying the centre is emission).

### SP-5 — Lucy never occludes the work

**Pattern.** She does not overlap the editor, the problem, or the artefact under construction — including
transiently.

**Derived from.** A6 (the interruption cost is priced: a resumed interrupted task took **over 25 minutes**);
B2; S-2 (during struggle she is present and non-intervening — occlusion is intervention by geometry).

---

## §12 — Patterns rejected, with the law that rejects each

Recorded so that each is visibly *rejected* rather than *forgotten* — the same discipline as §4.2 of the
Constitution.

| Proposed pattern | Rejected by | Note |
|---|---|---|
| Streaks, daily goals, freezes | C9, C2 | The Phase 1 corpus's most effective retention mechanic and its most documented harm |
| Absence-triggered messages of any tone | C2, C3, C9, T-4 | Includes gentle ones — the trigger is the violation, not the wording |
| Lucy reacting to the learner's return | C9, A4-4 | Noticing presence as presence is an engagement act |
| Lucy needing care, feeding, or maintenance | **C1** | Hard prohibition |
| Lucy showing sadness at learner failure | C2, A3 | Manufactured moral state pointed at the person |
| Progress bars toward "Lucy is happy" | C1, C9 | Ties Lucy's state to learner activity — simulated need with a UI |
| Unsolicited "here's what I noticed about you" summaries | C5, C4 | Push where C4 requires pull |
| Leaderboards, cohort comparison, percentiles | A9, A3 | Social comparison; documented to induce anxiety in learning-analytics contexts |
| Confetti on correct answers | C-2, B6 | Flat celebration; and during assessment, C-4 |
| "You're a programmer now" moments | **C6**, A11 | The self-verification backfire, aimed at exactly the learners it targets |
| Hint buttons with no cost | B9 | Selects for the dependency-producing help pattern |
| Timers that trigger help | S-3, B5 | B5 has no validated N |
| Lucy speaking as a dog (barks, "woof", dog-voice) | §6.2, A6 | Low-information channel; and it collapses the two-register separation |
| Personality traits chosen for charm | §1, A5 | No constitutional parent — this is the "cute" failure the citation rule exists to catch |

---

## §13 — The review gate

> **No interaction ships unless it fills this template. A pattern that cannot fill it is taste, and taste
> does not ship.**

This is the owner's format, adopted as a gate rather than a suggestion. It applies to every interaction in
every later phase — animation, copy, layout, sound, haptics, timing — with no exemption for "small."

```
Interaction:      <what happens, stated behaviourally>

Derived from:     <law IDs — A/B/C — and/or grammar pattern IDs>
                  <mandatory; "it follows from the design" is not a citation>

Not derived from: <the plausible-sounding wrong reason this could be mistaken for>

Purpose:          <what learner problem this solves — in the learner's terms, not the product's>

Failure mode:     <what specifically breaks constitutionally if it is built wrong>

Confidence:       <Strong | Moderate | Weak | Contested | Unknown — of the weakest cited parent>

Open questions:   <mandatory if Confidence is Moderate or below; bind to a §5.2 register entry>
```

**Three rules about the gate itself:**

1. **A citation must be a law or a grammar pattern, never another interaction.** Interactions citing
   interactions is how a design drifts away from its constitution one defensible step at a time.
2. **`Not derived from` is mandatory, not decorative.** The failure this document exists to prevent is not
   unparented patterns — it is **correct patterns held for wrong reasons**, because the wrong reason will
   authorise the next, incorrect pattern.
3. **An interaction whose weakest parent is Contested or Unknown is a hypothesis, not a decision.** It may
   be built, but it must be labelled and instrumented as one — **C8** forbids presenting it otherwise.

---

## §14 — Owner decision points carried by this document

| # | Decision | Register entry | Why it is not derivable |
|---|---|---|---|
| 1 | **Two-register separation** (§2.2) — accept, or choose an alternative reading | §5.2 **#14** | No law mandates a channel count; R1 established this is design, not constitution |
| 2 | **Does presence end at Year 2?** | §5.2 **#4** | R4.1 ruled support fades and presence need not — but whether it *should* is a scope decision |
| 3 | **Which capabilities may be permanently offloaded** | §5.2 **#8** | B8 states the cost; which costs are acceptable is curricular |
| 4 | **Where the hedging line sits** (§7.4) | §5.2 **#13** | C8 requires disclosure; how much qualification remains usable is a judgement |

---

## §15 — What this document did not do

- **No code, no components, no screens, no state machines, no durations, no colours.** Those are Phase 6,
  and they must cite this grammar the way this grammar cites the laws.
- **No new laws, and no reinterpretation.** Every pattern cites law IDs or a Phase 3 ruling.
- **Two patterns are honestly unbuildable as specified** — S-3 (struggle vs floundering detection) and,
  underneath it, the R3/R4.2 pair. They are marked, bound to open register entries, and by **C8** any
  approximation shipped in their place must be labelled as an approximation rather than presented as the
  real distinction.
- **The grammar is not validated.** Every pattern here is *derived*, and derivation is not evidence. The
  patterns resting on Strong parents (S-1 from B4, C-4 from B6, §7.1 from A11/C6) are as reliable as their
  parents. The patterns resting on open questions — S-3, S-2's boundary, A-2's surveillance line — are
  **hypotheses with citations**, which is a better starting position than taste but is not the same as
  knowing they work.

**Next milestone is not more design.** By the standard this document sets for itself, the correct next step
is **Phase 5: Interaction Validation** — prototyping the grammar against real learners, with the
experimentally unresolved patterns treated as hypotheses under test rather than as settled rules. Three
register entries (§5.2 #7, #11, #15) are already the specific things that validation must resolve, and none
of them can be closed by further reading.

**The shape this produces.** Lucy is present far more than she speaks; she attends without recording;
she asks before she tells; she describes work and never characterises the worker; she marks capability and
ignores activity; and she has no mechanism at all for wanting the learner back.

That last property is the one that will feel wrong to build. It is **C9**, and it is the reason the rest of
the document holds together.
