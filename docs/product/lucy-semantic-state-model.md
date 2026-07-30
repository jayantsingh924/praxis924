# Lucy Experience — Lucy Semantic State Model

**Status:** Semantic model. **Not** an implementation state machine, not a Rive rig, not component state.
**Date:** 2026-07-29
**Governed by:** [`lucy-experience-laws.md`](lucy-experience-laws.md) (35 laws),
[`lucy-experience-jurisprudence.md`](lucy-experience-jurisprudence.md) (R1–R6, P1–P7),
[`lucy-interaction-grammar.md`](lucy-interaction-grammar.md) (nine grammars).

**Why this exists.** Every downstream state model — animation states, Rive state machines, client state,
backend events — will be *some* model. If this one is absent, engineering will derive its own from the
screens, and the grammar will erode one reasonable local decision at a time. This document fixes the
semantic layer those models must project from.

**What a "semantic state" is here.** A claim about what Lucy is actually doing. Per **§6.3** of the
grammar, every body-register state must be **true of Lucy's actual state** — so a state in this model is
not a visual mode. It is an assertion, and an implementation that enters a state without the underlying
condition is making a false claim in the presence channel (**A4**).

---

## §1 — Two concurrent registers, not one machine

The two-register model (grammar §2) is not a presentation split. It is the reason **R3's only admissible
configuration — presence maintained, intervention withheld — is expressible at all.** A single merged
state machine cannot represent it: silence and absence collapse into the same state.

**Therefore: two concurrent state layers, composed, never merged.**

| Layer | Answers | Default | Off? |
|---|---|---|---|
| **Body** | *Is someone there, and what are they attending to?* | `Present` | **Never.** Only `Dismissed` (learner-chosen) or `Unavailable` (shown as a state) |
| **Language** | *Is something worth saying right now?* | `Silent` | Silent is the default and the majority state |

**Documented precedent.** The Phase 1b research on how Duolingo runs its characters found exactly this
architecture: **two concurrent state-machine layers** — character animation and speech — with the rule
that *"if an audio is triggered it will continue in the state it was already in."* The layers compose;
speech never resets the character layer. That is the same property R3 requires, arrived at independently.

---

## §2 — Body register states

Six. Each is an assertion that must be true.

### `Present`
**Means.** Lucy exists here; nothing specific is under attention.
**Expressed by.** Continuous low-amplitude motion (V-1); stable peripheral position (SP-1).
**Derived from.** A5, A7, A1.
**Truth condition.** Always true when Lucy is available. This is the floor, not an idle animation.

### `Attending`
**Means.** Lucy is attending to a specific object of the learner's work.
**Expressed by.** Orientation toward that object (A-1); position may follow if attention genuinely moved (SP-2).
**Derived from.** A-1, A5, A12, §6.3.
**Truth condition.** There is a specific object, and it is the one she is oriented toward. **Randomised or
looping orientation is prohibited** — it makes A12's interpretation of orientation false.

### `Thinking`
**Means.** A language-register process is genuinely running.
**Expressed by.** A distinct body state that makes latency legible (T-1, T-3).
**Derived from.** A5 (presence *is* evidence of an internal process — this is the most literal case);
T-1 (acknowledgement immediate, evaluation later — `Thinking` is what makes the gap honest rather than dead).
**Truth condition.** **Computation is actually happening.** A `Thinking` display over an instant result, or
held artificially to seem deliberate, is a false claim (A4) and a manufactured one (C7).

### `Referring`
**Means.** Lucy is oriented toward a specific addressable artefact that the language register is
referencing right now.
**Expressed by.** Orientation toward that artefact, simultaneous with the sentence (M-1).
**Derived from.** M-1, A9 (**this is provenance made visible without a sentence** — the single strongest
form available, because the creepiness literature locates the harm in *how did you know that*).
**Truth condition.** The referent exists **and the learner can open it.** If it cannot be opened, M-2
applies and the body stays in its prior state — no recollection pantomime.

### `Dismissed`
**Means.** The learner put Lucy away.
**Derived from.** A6 (recentering belongs to the person, in both directions); TR-4.
**Truth condition.** A learner action caused it.
**Exit condition — the only one in this model with a hard constraint:** exit **only** by learner action.
No timer, no session boundary, no next-login reset, no "you might have done that by accident."

### `Unavailable`
**Means.** Lucy cannot be provided (outage, degraded service, unsupported surface).
**Derived from.** V-4 (absence must be shown as a state); A1 (unexplained unavailability makes
responsiveness look contingent); A10.
**Truth condition.** She genuinely cannot be provided. **Not** a substitute for `Dismissed`, and not a
place to park her when a screen is inconvenient.

---

## §3 — Language register states

Five. `Silent` dominates by design.

### `Silent`
**Means.** Nothing is being said. **The default and the majority state.**
**Derived from.** B2 (frequent help degrades retention), B3, B4, S-2, S-4 (silence is never explained).

### `Asking`
**Means.** A question has been emitted.
**Derived from.** B3 (prompting outperforms explaining), §7.3.
**Constraint.** The question must not contain its answer — a rhetorical question is an explanation wearing
a question mark, and B3's mechanism does not fire.

### `Waiting`
**Means.** The protected interval after `Asking`.
**Derived from.** B4 (extending the wait from ~0.9s to 3–5s increased response length, confidence,
speculative reasoning, and **participation by lower-confidence learners specifically**); S-1.
**This is the most protected state in the model.** Nothing may pre-empt it — not a hint, not a rephrase,
not encouragement. `Waiting` is distinct from `Silent` precisely because it carries that protection.

### `Stating`
**Means.** Lucy-initiated evidence: an assessment, a recall, or a capability marker.
**Derived from.** §7.1 (evidence, never declaration), §7.2, §7.5, C-1.
**Constraint.** The sentence's object is the **work**, never the learner (A3, C6).

### `Answering`
**Means.** Responding to something the learner asked for.
**Derived from.** §7.3, B9 (**expedient help must cost more than instrumental help** — the state carries
that cost distinction; a request for the answer and a request for a way forward are not the same act).

---

## §4 — Composition rules

1. **Language state changes never reset body state.** (R3; the two-layer precedent in §1.) Lucy going
   `Silent` does not return the body to `Present` — she remains `Attending`. **This single rule is what
   makes S-2 buildable.**
2. **`Referring` requires the language register to be in `Stating` or `Answering` with an addressable
   referent.** Otherwise M-2 applies. (M-1, M-2, §6.3.)
3. **`Dismissed` and `Unavailable` suspend the language register entirely.** No emission from a body state
   that asserts Lucy is not there. (V-4, TR-4.)
4. **The body never mirrors the language's valence.** A negative assessment does not produce a subdued
   body; a capability marker does not produce an elated one. (A3, C2, C-3 — see §8.)
5. **No state in either register is entered by elapsed time alone.** (T-4, S-3, B5 — which has **no
   validated N**.)

---

## §5 — The allowed graph

**Body** — free movement among the first four; the last two are terminal until their exit condition:

```
        ┌──────────────────────────────┐
        ▼                              │
    Present ◄────► Attending ◄────► Referring
        │              │  ▲             ▲
        │              ▼  │             │
        │           Thinking ───────────┘
        │
        ├──► Dismissed     (exit: learner action ONLY)
        └──► Unavailable   (exit: availability restored — shown, not silent)
```

**Language** — a cycle, with `Silent` as home:

```
    Silent ──► Asking ──► Waiting ──┬──► Silent          (learner answered / moved on)
      │                             └──► Stating         (consolidation, after the interval)
      │
      ├──► Stating ──► Silent       (at a task boundary only — T-2)
      └──► Answering ──► Silent     (learner-initiated)
```

**The canonical mentoring loop**, in both registers:

```
Body:      Attending ──────────────────────► Attending ──► Referring ──► Attending
Language:  Silent ──► Asking ──► Waiting ──► Silent ─────► Stating ────► Silent
                                    ▲
                          learner works here
                     (S-2: present, not intervening)
```

Note what the loop does **not** contain: no re-ask, no hint injection, no encouragement during `Waiting`,
and no body change while the learner works.

---

## §6 — Prohibited transitions

The load-bearing half of this document. Each carries the law or pattern that forbids it.

| Prohibited transition | Forbidden by | Why |
|---|---|---|
| `Waiting` → `Stating` **before the interval** | B4, S-1 | Pre-empting the wait removes the instrument; harms lowest-confidence learners most |
| `Waiting` → `Asking` (rephrase) | S-1 | A rephrase is filling silence; it restarts the interval it was meant to protect |
| `Silent` → `Stating` **on a timer** | T-4, S-3, B5 | B5 has no validated N. A timer converts struggle into interruption for fast workers and neglect for stuck ones |
| `Stating` → `Stating` (chained) | B2, T-2 | Consecutive statements are high-frequency feedback — the configuration with best practice performance and worst retention |
| `Stating`(positive) → `Stating`(negative) in immediate sequence | A1, B2 | Oscillating valence makes the **care signal** unpredictable, which is the one thing A1 requires be constant |
| Any → `Stating` **during assessment** | C-4, B6 | Celebration contaminates measurement — the documented finding that removed sound from a children's assessment |
| Any → `Stating` **mid-task** | T-2, A6 | Interruption is priced: a resumed interrupted task took **over 25 minutes** |
| `Dismissed` → any (system-initiated) | TR-4, A6, C9, C2 | Re-emergence is a return mechanic; a "waiting" indicator is a presence-shaped guilt cue |
| Any → `Unavailable` silently | V-4, A1 | Unexplained absence is read as a signal, and makes responsiveness appear contingent |
| `Present`/`Attending` → any, **triggered by learner idleness** | A-4, C9, C1 | Reacting to absence is an engagement act; reacting to *presence as presence* is the same act inverted |
| Any body state → **mirroring language valence** | A3, C2, C-3 | Emotional display about the learner's performance points attention at the person |
| `Thinking` **without computation** | A4, C7, §6.3 | A false claim in the presence channel; and manufactured deliberation is manufactured authority |
| `Referring` **without an openable referent** | M-2, §6.3 | A gesture with no true referent is decorative, and decorative gesture is prohibited |
| Any → `Attending` **without a real object** | §6.3, A12 | Makes A12's interpretation of orientation false — an attentive-looking body attending to nothing |

**The two the owner named, in this vocabulary:**
- *Celebrate → Scold* is `Stating`(positive) → `Stating`(negative) in sequence — prohibited by **A1**, not
  merely by tone.
- *Idle → Need attention* is **not a prohibited transition. `Need attention` is not a state** — see §7.

---

## §7 — States that do not exist

Absent by derivation, recorded so their absence is visibly a decision rather than an oversight.

| Tempting state | Why it does not exist |
|---|---|
| `Sad` / `Disappointed` | **C2.** The "guilty look" finding: the display tracks *being scolded*, not actual wrongdoing. It is a manufactured moral state pointed at the person |
| `Needing` / `Lonely` / `Waiting-for-you` | **C1**, hard prohibition. Simulated need for care is the most efficient attachment mechanism available, which is exactly why it is forbidden |
| `Proud` / `Excited` | **A3**, C-3. Affect about the learner's performance is attention at the person — the degrading direction regardless of valence |
| `Bored` / `Neglected` / `Deteriorating` | **C1**, C9. State contingent on learner activity is the Tamagotchi mechanic |
| `Sleeping` (while learner is away) | **A-4**, C1. Only ever seen on return, which makes it a return-reaction; and it asserts she was waiting |
| `Encouraging` | A3. Encouragement as a *state* is person-directed by construction. Encouragement that is permissible is a `Stating` about the work |
| `Celebrating` | See §8 — it decomposes, rather than being prohibited |

---

## §8 — Hard case: does the body celebrate?

**The derivation says no, and this will feel wrong to build.**

C-3 requires celebration to state **what changed**, not how Lucy feels. A3 places attention at the person
in the degrading direction regardless of valence. A celebratory body posture is affect about the learner's
performance — so it fails both.

**What replaces it.** Celebration **decomposes across the two registers** and needs no new state:

```
Language:  Stating   — the evidence sentence: what capability changed
Body:      Referring — orientation toward the artefact that demonstrates it
```

The celebration *is* the evidence, pointed at. Nothing about Lucy's feelings enters it.

**The honest counter-evidence.** Phase 1 documented that Brilliant's animated tutor doing a visible
flourish on a perfect score coincided with learners **asking more questions and taking more intellectual
risks** — attributed to a "playful state of mind." That is real product evidence pointing the other way.

**Why the derivation still holds, for now.** Applying the §5 jurisprudence procedure: the Brilliant finding
is **product research, not a law** — it informed no law in the Constitution. A3 is a law with meta-analytic
support. Under **P1**, a design conclusion drawn from descriptive evidence yields to the law.

**But this is precisely the shape of a validation candidate, not a settled question.** The finding is
specific, on-domain, and about the outcome this project most cares about (willingness to attempt hard
things). It is registered here as the first item Phase 5 should test, with the null hypothesis being that
evidence-shaped celebration produces the same risk-taking effect as affect-shaped celebration.
**Confidence: Moderate. Open question — new register candidate.**

---

## §9 — What this model is not, and what it hands forward

**It is not an implementation.** No animation states, no Rive inputs, no component state, no event schema,
no persistence model. Every one of those must **project from** this model and cite it — and by the grammar's
§13 review gate, an implementation state that cannot name its semantic parent does not ship.

**It is not complete for surfaces that do not exist yet.** New surfaces may need new *truth conditions* for
existing states. They should not need new states — and if one appears genuinely necessary, it goes through
the grammar's citation rule first, not into the state model directly.

**Two states carry unresolved dependencies:**
- `Attending` → `Silent` during struggle is **S-2**, whose exit condition is **S-3** — real-time
  discrimination of struggle from floundering, which is **§5.2 #7, an open Experiment.** Any shipped
  approximation must be labelled as one (**C8**).
- The `Attending` intensity that stays under the surveillance threshold is **§5.2 #11 (T4)**, also open.
  Per **R4.2**, default to the C5 side until measured, because that failure is silent.

**Handed to Phase 5 (Interaction Validation)** as the three things a prototype must actually answer:
1. Does evidence-shaped celebration produce the risk-taking effect that affect-shaped celebration produced
   elsewhere? (§8)
2. Where does `Attending` cross from felt attention into felt surveillance? (#11)
3. Can `Waiting`'s exit be triggered by anything other than a timer? (#7)

**Handed to Phase 6 (Experience Architecture):** durations, easing, motion tokens, rig topology, reduced-
motion variants, sound and haptics — all of which now have a semantic parent to derive from rather than a
screen to imitate.

> ### Forward reference — the Intent layer
> *Recorded now so it is not re-derived from scratch later. Not specified here, and deliberately not
> written yet.*
>
> A state is not sufficient to determine motion. `Attending` is one state with several possible
> **intents** — observing, following, referring, waiting, guarding a protected interval — and the same
> state under different intent should not move identically.
>
> The full chain is therefore:
> ```
> Law → Grammar → Semantic State → Intent → Motion
> ```
> **Intent belongs to Phase 6, not here**, for a specific reason: intent is where motion decisions attach,
> and specifying it before there is a prototype would be writing motion theory without ever having seen
> the motion. It is named now only so that Phase 6 recognises it as a required layer rather than
> discovering it as a missing one — and so that no implementation collapses intent into state and loses
> the distinction permanently.
