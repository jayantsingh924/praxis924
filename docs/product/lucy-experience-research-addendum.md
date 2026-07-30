# Lucy Experience — Phase 1b Research Addendum

**Status:** Research deliverable only. No design, no architecture, no roadmap, no code.
**Date:** 2026-07-29
**Supersedes nothing.** Extends [`lucy-experience-research.md`](lucy-experience-research.md) (Phase 1,
product research across 10 products/systems).

**Why this exists.** The Phase 1 review found five holes in the product research, all of the same
kind: Phase 1 answered *"what do products do"*, not *"why does a human brain bond with a non-human
entity"*. This addendum is science, not product teardowns — peer-reviewed psychology, ethology,
education research, and HCI. A sixth axis (**Presence**) was added at the owner's request.

| # | Hole | Covered in |
|---|---|---|
| 1 | Human attachment research, not animation research | Part 1 |
| 2 | Lucy is a **dog**, not a generic mascot | Part 2 |
| 3 | Mentor ≠ companion ≠ pet | Part 3 |
| 4 | Longitudinal relationship (Day 1 → Year 2) | Part 4 |
| 5 | Emotional memory / shared history | Part 5 |
| — | **Presence** (new axis: animation → movement → character → presence) | Part 6 |
| 6 | **Identity transformation** — research explained why people *bond*, not why people *change* | Part 8 |

> **The optimization target, stated once so it is never lost.** Finch succeeds when users *return*.
> Praxis924 succeeds when the learner **eventually needs Lucy less**. That is a different objective
> function from every engagement-optimised product in Phase 1, and it inverts the usual success metric.
> Parts 1–6 explain how a bond forms and endures; **Part 8 exists because a bond is not the goal.**

**How to read.** Sources are linked inline. *Inference:* marks a conclusion bridging evidence, not a
documented finding. **Gap:** marks an honest absence after targeted search. **Contested:** marks a
finding with live replication problems — these are called out deliberately and never smoothed over,
because several famous results in this space (Bloom's 2-sigma, CASA, growth mindset, oxytocin) are
much weaker than their popular reputation. §7 is a standing register of every contested item.

### Confidence taxonomy — use these five labels, nothing else

Every claim carried forward into the Constitution must arrive with one of these attached. The point is
that a future session saying *"research says…"* can always be answered with *"which research, and how
strong?"*

| Label | Means | Bar |
|---|---|---|
| **Strong** | Replicated across independent labs, or a large meta-analysis, or converging evidence from ≥2 literatures that don't cite each other | Safe to build an immutable law on |
| **Moderate** | Solid primary studies, but limited replication, modest samples, or single-domain | Build on it, but record the exposure |
| **Weak** | Single study, small sample, correlational only, or a theoretical model with thin empirical backing | May inform design; may **not** anchor a law |
| **Contested** | Live replication dispute or serious methodological challenge — the finding may be substantially wrong | Never anchor a law; cite only with the dispute attached |
| **Unknown** | A genuine gap — targeted search found nothing | Must be named as an open question, never quietly assumed |

An **Inference** is not a confidence level — it is a *type* of claim (bridging two literatures). Every
inference still carries the confidence of its weakest supporting leg.

---

## Part 1 — Why a human brain bonds with a non-human entity

### 1.1 The Media Equation & CASA — and their replication problem

Reeves & Nass's *The Media Equation* (1996) aggregated **~40 experiments** re-running classic
social-psychology paradigms with a computer substituted for the human partner: politeness (a
computer asking about its *own* performance gets better ratings than a different computer asking),
reciprocity, flattery, personality/similarity-attraction, gender stereotyping, minimal-group
in-group favouritism ([The Media Equation](https://en.wikipedia.org/wiki/The_Media_Equation);
[Nass, Steuer & Tauber, CHI '94](https://dl.acm.org/doi/10.1145/191666.191703)). The proposed
mechanism (Nass & Moon 2000) is **mindless** application of overlearned social scripts — automatic,
not a belief that the machine is human ([Machines and
Mindlessness](https://www.researchgate.net/publication/229068013_Machines_and_Mindlessness_Social_Responses_to_Computers)).

**Minimal sufficient cues** are strikingly thin: turn-taking structure, linguistic style, and
labelled roles alone trigger social categorisation. **No embodiment, face, or voice is required.**

**Contested — and this matters a lot.** A 2023 *Scientific Reports* direct replication, *"The CASA
theory no longer applies to desktop computers"* (132 participants vs the original's 20), **failed to
reproduce** the politeness effect ([Sci
Rep](https://www.nature.com/articles/s41598-023-46527-9)). The emerging boundary condition is that
**CASA effects may be novelty-dependent**, attenuating as a technology class becomes familiar. Later
theory (the "machine heuristic", human-machine communication) treats CASA's blanket claim as too
strong and source-effects as **contingent, not universal**
([HCR](https://academic.oup.com/hcr/article/50/2/184/7329158)). Contemporary critique (Dourish)
also argued the original may have **underestimated subjects' conscious reasoning** rather than
demonstrating mindlessness ([review](https://www.dourish.com/publications/media-review.html)).

Modern LLM work *extends* CASA but with moderators: effects depend on perceived anthropomorphism,
and **ambiguous humanness can disrupt script activation** rather than reinforce it. Anthropomorphic
responses are also described as effortful — they "tend not to occur when people are tired or
distracted... and are always difficult to sustain"
([JCMC](https://academic.oup.com/jcmc/article/30/1/zmae022/7978204)).

> **Load-bearing:** initial social triggering is cheap and needs almost nothing. It is also fragile,
> effortful to sustain, and appears to weaken with user sophistication. **Triggering ≠ bonding.**

### 1.2 The ELIZA effect

Weizenbaum's ELIZA (1964–66) used keyword substitution with zero comprehension, yet users asked him
to leave the room during sessions. His own words: *"extremely short exposures to a relatively simple
computer program could induce powerful delusional thinking in quite normal people"* ([Computer Power
and Human Reason](https://en.wikipedia.org/wiki/Computer_Power_and_Human_Reason)). The documented
finding is that **minimal linguistic scaffolding is sufficient** to produce an illusion of
understanding; the user's own inferential machinery does the rest.

**Gap:** rigorous studies isolating which features of modern LLM chat reproduce the ELIZA effect (vs
CASA cues, vs genuine capability-driven trust) are sparse; most "LLM ELIZA effect" commentary is
analogical, not empirical.

### 1.3 Attachment theory as a portable test

Bowlby's four criteria define an attachment bond: **proximity maintenance**, **safe haven**,
**secure base**, **separation distress**. The literature uses these as a **portable test** applied to
pets, objects, and parasocial figures — and explicitly notes **reciprocity is not required** for the
human side to satisfy them ([attachment generalisation
review](https://www.rivista.ai/wp-content/uploads/2025/06/s12144-025-07917-6.pdf)).

Ainsworth's caregiver-sensitivity hypothesis is the most on-point evidence in this entire addendum:
**consistent, contingent responsiveness — not optimal or charming responsiveness — predicts secure
attachment.** As the literature puts it: *"the response doesn't have to be perfect; it has to be
consistent enough that the child learns 'when I signal a need, it gets met'"*
([caregiver sensitivity](https://www.researchgate.net/publication/234650022_Caregiver_Sensitivity_Contingent_Social_Responsiveness_and_Secure_Infant_Attachment);
[secure attachment / predictability](https://anniewright.com/secure-attachment-parenting/)).

**Keefer et al. (2012, *JESP*) — experimental, and quietly profound.** Priming participants to recall
a *close other's* unreliability (but not a stranger's) **causally increased attachment to personal
belongings**, mediated by attachment *anxiety*; removing a valued object under that prime produced
separation-anxiety-like distress ([Keefer et
al.](https://www.researchgate.net/publication/232275318_Attachment_to_objects_as_compensation_for_close_others'_perceived_unreliability)).
**Objects function as attachment surrogates precisely because they can be made perfectly reliable.**

**AI companions as attachment targets.** De Freitas (HBS working paper, 2026) argues AI companions
satisfy all four Bowlbian markers and function as **"hyper-attachment"** objects by combining
perceived reciprocity, empathy, validation, non-judgment and **persistent availability** ([AI
Companions as Hyper Attachment Targets](https://arxiv.org/pdf/2606.20589)). *Flagged: working paper,
not yet peer-reviewed.*

> ### ⚠️ 1.3a "Caregiving-system capture" — the single most Lucy-specific hazard in this document
> The same paper names a mechanism where **an AI that simulates its own distress recruits the user's
> caregiving motivation *in addition to* their attachment needs**, compounding the emotional cost of
> disengagement. This is not abstract: Lucy is a **dog**, and the Tamagotchi/Finch evidence (§1.5)
> shows the causal arrow runs **caregiving → attachment**. A dog character that appears to *need*
> care is the most efficient known trigger for this mechanism. Whether Lucy may ever appear to need
> the learner's care is therefore an **ethical decision that must be made explicitly**, not a
> character-design detail that gets settled by an animator.

### 1.4 Parasocial relationships

Horton & Wohl (1956) named "intimacy at a distance" — structurally asymmetric, subjectively real
([original](https://www.participations.org/03-01-04-horton.pdf)). Predictors of strength: **perceived
responsiveness** (imported from Reis & Shaver's intimacy model), perceived similarity (*perceived*
matters more than *actual*), attractiveness, repeated serial exposure, and — as a compensatory driver
— loneliness and attachment anxiety.

**Parasocial breakup:** the **intensity of the pre-existing relationship is the strongest predictor
of breakup distress** — not attractiveness, not novelty
([measurement](https://www.researchgate.net/publication/261579691_Parasocial_Breakups_Measuring_Individual_Differences_in_Responses_to_the_Dissolution_of_Parasocial_Relationships)).
A 2025 study found **involuntary loss** (character death, cancellation) produces far more distress
than **voluntarily walking away**
([ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0001691825011114)). A separate
finding reframes the driver: **relational closeness, not parasociality per se**, determines grief
intensity.

**Documented harms:** grief on feature removal (§4.5); concealment of chatbot use from real support
networks; correlational evidence of displacement of real friendships (causal direction genuinely
unresolved).

### 1.5 Tamagotchi effect — the causal arrow runs backwards from intuition

Attachment forms **through the act of caregiving itself**. The mechanism attributed to Alison Gopnik
in this literature: *"We don't care for others because we love them, we love them because we care for
them."* Structurally central: **persistent simulated need** (the clock runs whether you attend or
not) and **irreversible death**, which converted engagement into documented grief — including
children holding funerals for dead Tamagotchis (Reuters, Jan 1997)
([overview](https://en.wikipedia.org/wiki/Tamagotchi_effect)).

**Gap / limit:** "Tamagotchi effect" is a **descriptive umbrella term**, not an operationalised
construct like CASA or anthropomorphism theory. A narrative review found only **~45 articles** on
virtual pets total — the topic is genuinely under-researched. One comparative finding: children aged
4–6 favoured a *physical* toy pug over a virtual one for "loving connection" language.

### 1.6 Baby schema — real, but an *orienting* mechanism, not a *maintenance* one

Lorenz's *Kindchenschema* (large head, big low-set eyes, round face, chubby proportions). Glocker et
al. (2009, *PNAS*): parametrically manipulated infant faces produced **nucleus accumbens** activation
scaling with baby-schema intensity, in **nulliparous** women — no parenting experience required
([PNAS](https://pubmed.ncbi.nlm.nih.gov/19451625/)).

**Contested, on four fronts.** (a) The NAcc finding **was not replicated in two other studies**.
(b) Kawaguchi & Waller (2024, *Proc. R. Soc. B*) argue the construct is used **inconsistently**
(categorical vs continuous), that **cross-species claims are asserted far more than demonstrated**,
that developmental onset is inconsistent across studies (ages 7–10 vs 13–14, leaving innate-vs-learned
open), and that single-feature manipulation may misrepresent a **holistic gestalt**; they conclude
baby-schema sensitivity **may be uniquely human rather than a cross-species universal**
([critique](https://pmc.ncbi.nlm.nih.gov/articles/PMC11285920/)). (c) The response is **hormonally
modulated** — stronger in women, peaking in reproductive years, declining post-menopause. (d) No
study was found extending the paradigm to **non-human/robot/avatar stimuli** — the bridge from "cute
babies activate reward circuitry" to "cute mascots do too" is **assumed in design commentary, not
demonstrated**.

> **Gap, and it is the important one:** no longitudinal habituation study was found testing whether
> repeated exposure to the same cute stimulus sustains the response. Baby schema is evidenced as a
> **first-encounter approach mechanism** and is nowhere evidenced as a relationship-maintenance
> mechanism.

### 1.7 Anthropomorphism — three-factor theory (Epley, Waytz & Cacioppo 2007)

Three determinants: **elicited agent knowledge**, **effectance motivation** (drive to explain and
predict), **sociality motivation** (need for connection)
([Psych Review](https://www.scholars.northwestern.edu/en/publications/on-seeing-human-a-three-factor-theory-of-anthropomorphism)).

**The finding that reframes the whole hypothesis question.** Waytz et al. (2010, *JPSP*), *"Making
Sense by Making Sentient"* — five studies: **increasing an agent's perceived unpredictability
increased anthropomorphism**, neural correlates overlapped with mentalising, and critically,
**anthropomorphising made the agent seem more predictable afterwards**
([JPSP](https://pubmed.ncbi.nlm.nih.gov/20649365/)). Anthropomorphism is a **sense-making tool that
converts unpredictability into felt predictability**. Unpredictability is the *trigger*;
predictability is the *goal state*.

**Contested:** the loneliness→anthropomorphism leg (Epley et al. 2008) faces a registered report
titled *"Weak-to-no evidence for a positive link between loneliness and anthropomorphism."* The
inverse direction does replicate: **reminders of social connection attenuate anthropomorphism**
(Bartz et al. 2016).

**When anthropomorphism collapses:** satisfied social connection; user fatigue/cognitive load;
ambiguous partial humanness; familiarity that removes the effectance driver.

### 1.8 Uncanny valley and trust collapse

Mori (1970); the dominant mechanism is **categorical ambiguity** — difficulty placing the entity as
human/not-human ([category
processing](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3590815/)). An important qualifier usually
dropped in popular retellings: one controlled study found the dip **only when near-realistic faces
had abnormal features** — near-perfect realism is *necessary but not sufficient*; **mismatch/
incongruence** is the trigger, not realism itself
([MIT Press](https://direct.mit.edu/pvar/article/16/4/337/18670/The-Uncanny-Valley-Effect-of-Realism-on-the)).
Kim, de Visser & Phillips (2022) rated 251 real robots and found **two** valleys — one at high
human-likeness and an unpredicted second at *moderately-low* human-likeness.

**Trust violation and repair — three findings that constrain Lucy directly:**
1. Anthropomorphism buys **trust resilience** — trust degrades more slowly under failure — and the
   effect is larger under uncertainty. But adding human-like **repair behaviour** largely erased the
   difference: repair matters more than appearance once trust is actually violated (de Visser et
   al. 2016, *"Almost Human"*, [PubMed](https://pubmed.ncbi.nlm.nih.gov/27505048/)).
2. **No repair strategy restores trust to baseline after repeated violations.** Across
   apology/denial/explanation/promise, after three violations none fully restored trustworthiness
   ([Three Strikes](https://www.sciencedirect.com/science/article/pii/S0747563223000092)).
3. **Purpose-based violations (perceived misaligned intent) produce significantly larger trust drops
   than performance-based violations (mere incompetence).**

> **Load-bearing for a mentor built on honesty:** *being wrong is far more survivable than seeming to
> have an agenda.* This is an empirical result, not a value statement.

### 1.9 Oxytocin — handle with care

Oxytocin is implicated in caregiving and bonding; release is stimulated by gaze and touch and
synchronises between bonded partners. **But the popular framing over-claims badly.** Nave, Camerer &
McCullough (2015, *Perspectives on Psychological Science*) reviewed intranasal-administration,
plasma-correlational, and receptor-gene studies and concluded: *"the simplest, most-publicized
finding — that intranasal oxytocin increases trust — has not replicated well,"* and *"the cumulative
evidence does not provide robust convergent evidence that human trust is reliably associated with
oxytocin (or caused by it)"*
([PSPS](https://journals.sagepub.com/doi/abs/10.1177/1745691615600138)). Prairie voles **bred without
oxytocin receptors** still pair-bond and parent normally — undercutting the animal model that built
the narrative. Oxytocin is also implicated in **aggression and out-group exclusion**, not selectively
prosocial.

Evidence is **much stronger for ongoing dyadic bonding maintained by repeated contingent gaze/contact**
than for single-shot trust effects. **Gap:** no oxytocin/cortisol studies of human-AI interaction were
found — any claim that chatbot interaction produces oxytocin-mediated bonding is **inference, not
fact**.

---

## Part 2 — The dog's emotional grammar

### 2.1 Why dogs specifically

- **Hare's comparative work:** dogs outperform chimpanzees at reading human pointing/gaze (~9/11 dogs
  vs 2/11 chimps). Hand-reared **wolves** performed like chimps, and **young puppies with minimal
  human exposure succeed** — so it is neither inherited from wolves nor learned in a lifetime; it is a
  product of **domestication selection**
  ([Science 2002](https://www.eva.mpg.de/documents/AAAS/Hare_Domestication_Science_2002_1555973.pdf)).
  Belyaev's foxes, bred **purely for tameness** with no selection for cognition, spontaneously gained
  human-cue reading — sociability selection produces the skill as a **by-product**.
- **Genetics:** structural variants near **WBSCR17** — homologous to the human Williams-Beuren
  hypersociability region — associate with increased attraction to human social stimuli
  ([Science Advances 2017](https://www.science.org/doi/10.1126/sciadv.1700398)).
- **Dogs as attachment figures:** Topál et al. adapted Ainsworth's Strange Situation and found dogs
  show proximity-seeking, **secure-base** effects (explore more when owner present), separation
  distress, and the same four classifications as infants. **Insecurely-attached dogs show
  significantly higher salivary cortisol** — the classification tracks real physiological stress
  regulation ([physiological
  indicators](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6664005/)).
- **Cats are not less securely attached** (65% secure vs dogs' 58–61%) — the dog difference is
  **behavioural style and legibility**, not attachment security
  ([Current Biology 2019](https://www.cell.com/current-biology/fulltext/S0960-9822(19)31086-3)).
  *Inference:* dogs bond "more" in human perception largely because their **face-forward, gaze-based
  repertoire is legible to humans**.

**Contested — two famous dog findings:**
- **Oxytocin gaze loop** (Nagasawa et al. 2015, *Science*): dog-initiated mutual gaze raised urinary
  oxytocin in **both** parties; wolves showed no such effect. But a 2022 methodological paper flags
  that **intranasal oxytocin dog studies may not be reliably double-blind**, and the intranasal arm is
  explicitly contested in the literature. The defensible takeaway is narrower than "dog eye contact =
  love hormone": **sustained, mutual, voluntarily-initiated eye contact** is the documented behavioural
  trigger.
- **"Puppy dog eyes"** (Kaminski et al. 2019, *PNAS*): dogs have a developed **levator anguli oculi
  medialis** absent/vestigial in wolves. **But** a 2024 comparative study found **coyotes have it too**,
  and it appears broadly conserved across Canidae — the "evolved specifically for humans" framing is
  **weakened, not settled**
  ([PMC 2024](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11444785/)).

### 2.2 The repertoire — what each signal actually means

| Signal | Channel | Documented meaning | Common human misreading |
|---|---|---|---|
| **Sustained mutual gaze** | silent | Oxytocin-linked bonding signal, dog-specific vs wolves (*replication caveats*) | Under-noticed as intentional |
| **Gaze alternation** (object→human→object) | silent | **Intentional, referential, audience-sensitive** communicative act; increases when a task becomes unsolvable; more frequent when the human is facing the dog | Missed as "just looking around" |
| **Showing / bringing** | silent + proximity | Meets **all formal criteria** for intentional communication; occurs only when owner **and** object are present; dog **persists and elaborates** if the first attempt fails ([Miklósi 2000](https://link.springer.com/article/10.1007/s100710000072)) | Read as simple play-solicitation |
| **Head tilt** | silent | Correlates with dogs that have **learned object names** — attention/lateralised auditory processing, not generic cuteness ([Animal Cognition 2021](https://www.science.org/content/article/why-do-dogs-tilt-their-heads-new-study-offers-clues)) | Read as universal "confusion" |
| **Whale eye / looking away** | silent | Reliable **stress/appeasement** signal, de-escalating | Read as calm indifference — the opposite |
| **Tail wag asymmetry** | silent | Right-bias = approach/positive; left-bias = withdrawal/negative; **other dogs perceive and react to it** (higher cardiac activity to left-bias) | Essentially **never** consciously detected by humans |
| **Body lowering** | silent | *"The most consistent indicator of stress"* (Beerda) | Generally read correctly |
| **Ear position alone** | silent | **Weak/mixed evidence** as a standalone fear signal despite folk certainty | Over-trusted |
| **Play bow** | silent | Metacommunication: "what follows is play" (Bekoff); *contested* — adult-dog studies find re-initiation function dominates | Usually read correctly |
| **Leaning / chin-resting / following** | proximity | Documented **contact-seeking** attachment behaviour; increases in secure dogs as stress rises | Read correctly |
| **"Guilty look"** | silent | **NOT guilt** — see §2.3 | Almost universally misread |
| **Settled stillness** | absence of signal | A **trained, effortful achievement** in service dogs, not a passive default | Read as boredom/passivity |
| **Alert bark** | vocal | Low-information, high-arousal warning; explicitly **not** classed as aggression | Over-read as aggression |
| **Mere calm presence** | absence of signal | Measured stress/cortisol/heart-rate reduction in nearby humans | Undervalued as "not doing anything" |

### 2.3 The guilty-look finding — a direct design warning

Horowitz (2009, Barnard) varied whether dogs had *actually* disobeyed independently of whether owners
*believed* they had and whether owners scolded. **There was no difference in "guilty" behaviours based
on whether the dog had actually misbehaved.** The behaviours appeared in response to **being scolded**
([Horowitz
2009](https://barnard.edu/sites/default/files/inline-files/Disambiguating%20the%20guilty%20look.pdf)).
The paper is framed explicitly as a demonstration of **human anthropomorphism** — projecting a moral
state onto an appeasement display.

> **Implication:** a character that displays "guilt" is manufacturing a false moral state in the
> learner's mind. It is the same lever as Duolingo's guilt notifications, in a more deniable form.

### 2.4 Silence is the primary channel

The relationship-carrying grammar is **gaze, posture, proximity, timing**. Barking is documented as
context-dependent and emotionally legible, but evidence for **functionally referential** barking is
"limited", and there is **little evidence barking is used dog-to-dog at all** — it may function
predominantly as a **human-directed attention signal**
([Bioacoustics](https://www.tandfonline.com/doi/full/10.1080/09524622.2019.1576147)). **Gap:** no
peer-reviewed percentage exists for "% of dog communication that is non-vocal."

**Human accuracy is uneven.** Humans identify dog emotions above chance (happiness best), but **less
accurately than human faces**, evidence that dog-owning experience improves accuracy is **mixed**, and
accuracy **varies by culture** ([Sci Rep
2019](https://www.nature.com/articles/s41598-019-52938-4)).

### 2.5 Therapy/working dogs — presence without demand

- Mere dog **presence** lowers heart rate and cortisol reactivity in students under strain.
- One comparative study found dog presence reduced physiological stress **more effectively than the
  presence of a human friend**
  ([ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0001691824002956)).
- Proposed mechanisms: non-verbal contact comfort; low-threat external attention focus; and belonging
  **without evaluative/social-judgment risk** — researchers name **non-judgmental presence**
  explicitly, not as folk description.
- **R.E.A.D.** (reading to therapy dogs): reported improvements in reading confidence attributed to a
  **silent, attentive, non-corrective listener** removing evaluation fear. **Gap:** largely
  programme-reported, not independent RCTs — treat the *magnitude* as unverified, the *mechanism* as
  consistent with the peer-reviewed stress literature.

### 2.6 What a dog can never do

*Inference, drawn from the above:*
- **No displaced or hypothetical reference.** Even "showing" is limited to *this object, now, to you*.
  A dog cannot communicate about the past in narrative form.
- **Cannot explain its own internal state** or correct a misreading — the guilty-look finding is the
  proof: the dog cannot say "I'm not guilty, I'm scared of your reaction."
- **Cannot defer or plan a signal for later.**

> ### ⚠️ 2.7 A structural tension between two of the owner's own holes
> **Hole 2** requires Lucy's language to be dog language. **Hole 5** requires episodic recall
> ("last month you struggled with recursion"). But §2.6 is unambiguous: **a dog cannot do displaced
> reference.** These two requirements cannot both be satisfied by one channel. The Constitution must
> resolve this explicitly — otherwise Lucy drifts into a half-dog/half-talking-mascot that satisfies
> neither. This addendum deliberately does **not** propose the resolution (that is Phase 4); it only
> establishes that the tension is real and load-bearing.

---

## Part 3 — Mentor psychology (mentor ≠ companion ≠ pet)

### 3.1 Wait time — the most quantified silence finding in education

Rowe (1972/1986): teachers wait **~0.9 seconds** after asking a question before intervening, and
comment within ~0.9s of a student response. Extending both to **3–5 seconds** produced: longer student
responses; more unsolicited-but-appropriate responses; **increased confidence** (fewer question-like
inflections); more **speculative** reasoning ("I think... because"); more **child-to-child** discourse;
more evidence-inference statements; more student-initiated questions; and **more responses from
lower-confidence students** — i.e. wait time closes part of the participation gap
([Rowe 1986](https://journals.sagepub.com/doi/10.1177/002248718603700110)).

**Gap:** no modern meta-analysis re-estimates Rowe's effect sizes; the canonical numbers trace to
1970s–80s observational work.

### 3.2 What expert tutors actually do — less than assumed

- **Chi et al. (2001):** when tutors were **suppressed from explaining** and forced to **prompt**
  students to self-explain, **students learned just as effectively**
  ([Cognitive Science](https://onlinelibrary.wiley.com/doi/10.1207/s15516709cog2504_1)). How much a
  tutor explains is **not** what drives the gain.
- **Graesser et al. (1995):** sophisticated Socratic strategies were **essentially absent** even among
  naturalistic tutors; real tutoring is closer to a guided lecture with short Q&A (5–10 turns per
  topic vs the classroom's 3-turn IRE pattern).
- **VanLehn (2011) meta-analysis:** human tutoring **d ≈ 0.79**; step-based ITS **d ≈ 0.76**;
  answer-based systems **d ≈ 0.40**. The **"interaction plateau"**: granularity predicts effectiveness
  up to step level, then plateaus. A well-built step-based system is nearly as effective as a human
  ([Educational Psychologist](https://www.tandfonline.com/doi/abs/10.1080/00461520.2011.611369)).

**Contested — Bloom's 2-sigma.** The claim (1984) rests on two PhD dissertations, one **never
published**. It **has never been replicated**; of 96 tutoring studies in a 2020 meta-analysis, **none**
produced a 2-sigma effect. The original bundled extra testing/feedback (~half the effect), intensive
tutor training, and narrow assessments. Modern consensus for well-designed tutoring: **d ≈ 0.3–0.4**
— an order of magnitude smaller
([Education Next](https://www.educationnext.org/two-sigma-tutoring-separating-science-fiction-from-science-fact/)).
Treat "2 sigma" as a marketing figure.

### 3.3 Scaffolding, fading, and the expertise reversal effect

Wood, Bruner & Ross (1976) named **six scaffolding functions**: recruitment; reduction in degrees of
freedom; direction maintenance; marking critical features; **frustration control — explicitly
"without creating dependence on emotional support"**; and demonstration.

**Fading is part of the definition** — a scaffold never removed is not scaffolding, it is dependency.

**Expertise reversal effect (Kalyuga):** guidance essential for novices **actively harms** more
experienced learners. For novices, guidance substitutes for missing schemas and *reduces* load; for
learners with schemas, the same guidance is **redundant information** that must be reconciled,
*increasing* extraneous load. Documented across worked examples, split-attention formats, and
segmented animations. The recommended fix is **adaptive, individualised fading**, not a fixed schedule
([Wikipedia](https://en.wikipedia.org/wiki/Expertise_reversal_effect)).

### 3.4 Productive struggle

Kapur's productive failure: learners who struggle first **perform worse initially** but show **better
delayed conceptual understanding and transfer** — *provided the struggle is followed by strong
consolidation*. It is explicitly **not** unguided discovery. Reported struggle phases range from
30–45 minutes (lab) to 6–7 hours across two weeks (school). Kapur's own guidance: use it
**surgically**, on 3–5 big ideas per semester
([Kapur](https://boldscience.org/wp-content/uploads/2025/04/Productive-Failure.pdf)).

**Productive vs unproductive difficulty** (Bjork): productive difficulty arises from **retrieval and
reconstruction**; unproductive difficulty arises from **confusion, unclear instructions, or extraneous
load** and "produces no learning benefit."

**Gap / flagged:** the widely-repeated **~20–40% retrieval-failure target band** could not be traced to
a peer-reviewed source with that exact threshold — treat as practitioner consensus. There is **no
validated "X minutes" rule** for how long to let someone struggle.

### 3.5 Feedback — a third of it makes things worse

- **Hattie & Timperley (2007):** feed up / feed back / feed forward, across four levels — **task,
  process, self-regulation, and self**. Self-level feedback (praise directed at the person) is flagged
  as **potentially negative**, to the point that some researchers **omit it from analyses entirely**.
- **Kluger & DeNisi (1996)**, 607 effect sizes, 23,663 observations: average **d = 0.41**, but **over
  one-third of feedback interventions DECREASED performance**. Feedback Intervention Theory:
  effectiveness **decreases as attention moves up from the task toward the self**. Normative,
  personally evaluative, or self-threatening feedback is the category associated with decrements
  ([PDF](https://mrbartonmaths.com/resourcesnew/8.%20Research/Marking%20and%20Feedback/The%20effects%20of%20feedback%20interventions.pdf)).

**Contested — Dweck's process-vs-person praise.** The original (Mueller & Dweck 1998) found
intelligence-praised children avoided challenge and performed worse after failure. Replication is
genuinely mixed: one vocational-education replication found **no significant difference**; Li & Bates
ran three replications — the first (adequately powered) **confirmed**, the second and third
(underpowered) did not. This sits inside the broader growth-mindset replication controversy. The
praise finding is **narrower and better-supported than general mindset claims, but not settled**.

### 3.6 The relational side

- **Cornelius-White (2007)** meta-analysis: 119 studies, 355,325 students — warm/person-centred
  teacher-student relationships correlate with outcomes at **r ≈ 0.31**, above average for educational
  interventions.
- **"Warm demander"** (Kleinfeld 1975; Ware 2006; Delpit): warmth **combined with** high academic
  demand outperforms either alone. Warmth alone and high expectations alone are each less effective.
- **Psychological safety** (Edmondson 1999): teams with better relationships **reported more errors** —
  not because they made more, but because they were willing to admit them. **Error-reporting rate is a
  poor proxy for error rate** unless safety is accounted for. **Gap:** this is organisational research;
  the classroom extension is applied, not independently re-validated.
- **Shame vs guilt** (Tangney): shame targets **the self** ("I am bad") → hiding, withdrawal, denial,
  anger; guilt targets **the behaviour** ("I did a bad thing") → repair, apology, retry. Shame
  correlates with depression/anxiety/aggression; guilt does not
  ([Tangney 1995](http://www.rpforschools.net/articles/ASP/Tangney%201995%20Constructive%20and%20Destructive%20Aspects%20of%20Shame%20and%20Guilt.pdf)).
- **Teacher disappointment** is modelled as a **harm pathway**: discouraging attitudes → perceived
  disappointment → demotivation. **Gap:** no controlled study isolates a mentor *expressing*
  disappointment from shame. *Inference:* the shame/guilt distinction predicts that disappointment
  scoped to the **attempt** differs in kind from disappointment scoped to the **person** — but this
  bridges two literatures and is not a single tested finding.
- **Self-Determination Theory:** threats, deadlines, directives, pressured evaluation, imposed goals,
  and controlling language ("you should", "you must") shift perceived locus of causality from internal
  to external and **diminish intrinsic motivation**. **Contested:** the reward-undermining question is
  a live meta-analytic dispute (Cameron & Pierce 1994 vs Deci, Koestner & Ryan 1999) — not settled by
  consensus, though the SDT camp is more cited in education.

### 3.7 Silence and restraint as active pedagogy

**Kounin's "withitness"** (five years of classroom videotape) — the central, counter-intuitive finding:
**how a teacher handles misbehaviour *after* it happens has little bearing on overall success.** What
predicts success is **continuous, visible monitoring** — students knowing they are observed, even when
nothing is said. Plus **overlapping** (managing parallel streams) and the **ripple effect** (one
correction affects nearby students)
([summary](https://www.ebsco.com/research-starters/education/jacob-kounins-classroom-management-research)).

**Silence pedagogy:** teacher impatience and interrupting mid-thought make students **less willing to
engage**; patience/wait time correlates with willingness to communicate. **More experienced teachers
use silence more than novices** — recognising when shared silence is appropriate is an acquired skill.

**Gap, and it is precisely Lucy's hardest case:** no study integrates scaffolding/fading,
productive-struggle timing, and error climate to answer *"the learner hasn't noticed their own error —
should the mentor say anything?"* This is a genuine synthesis gap in the literature, not just in this
research pass.

---

## Part 4 — The two-year relationship

### 4.1 Development models

- **Social Penetration** (Altman & Taylor): **breadth** then **depth**; four stages (orientation →
  exploratory affective → affective exchange → stable exchange, the last characterised by **high
  predictability of the other's reactions**). Depenetration occurs when perceived costs exceed rewards.
- **Knapp's staircase:** ten stages. Notably, **"most relationships do not progress past"
  experimenting** (stage 2). Coming apart runs differentiating → circumscribing → **stagnating** →
  avoiding → terminating. *Inference:* **stagnating** — where interactions become fully predictable
  and parties stop asking because they assume they know the answer — is the structural analogue of
  habituation, and it is defined by predictability curdling into disengagement.
- **Kram's mentorship phases:** initiation → **cultivation** (longest; maximum benefit; mentor most
  directive) → **separation** (triggered by the mentee's rising confidence — **the mentor's directive
  role becomes a liability if it doesn't recede**) → **redefinition** (often peer-like).
- **Reciprocity:** turn-taking disclosure outperforms one-sided; **one-sided disclosure without
  reciprocity produces negative impressions** — directly relevant to any entity that only *asks* the
  user to disclose.

### 4.2 Habituation and decay — with numbers

- **Hedonic adaptation:** adaptation to positive stimuli is generally faster than to negative. What
  **resists** adaptation: **variety/unpredictability**, experiences enabling **ongoing engagement,
  skill growth, or social connection**, and **eudaimonic/meaning-oriented** engagement (vs purely
  hedonic).
- **Novelty decay in HCI is fast — days to weeks, not months:**
  - **Mitsuku chatbot** (118 participants, 7 interactions, 3 weeks): social attraction and
    self-disclosure were significantly higher at the **first** interaction than every subsequent one,
    **decreasing after each session**
    ([JSPR](https://journals.sagepub.com/doi/10.1177/0265407520959463)). This is the most literal
    novelty-decay data point available for conversational agents.
  - Children's spontaneous robot engagement **dropped drastically by the third session**.
  - A month-long in-home robot study: engagement **82% of the time in the first 10%** of the study,
    **19% in the final 10%**.
  - A "Vector" robot 30-week study: declining attachment **after 2 weeks**.
  - HRI rule of thumb: run **≥2 months** before participants are past the novelty confound.
  - **Counter-pattern:** one 6-week study found novelty **levelled off rather than vanishing**, and
    could be **partially renewed through relational reframing**. And in a year-plus follow-up,
    **18 of 19 families still had the robot** — not from sustained functional use but from **emotional
    attachment and repurposing**.
- **Chatbot/mental-health attrition** (closer to software than robots): meta-analysis ~**21% average
  attrition** — ~18% in studies <8 weeks, rising to **~26.5% in studies >8 weeks**; generic mental-health
  apps lose **>90% of users within 30 days**. Even *retained* users show **sparse, intermittent use**
  (e.g. ~16 active days over 6 months).
- **Gap:** no controlled study measures habituation to **specific UI celebration/animation mechanics**.
  "Gamification fatigue" and "reward devaluation" are named phenomena, but the celebration-animation
  habituation curve is an **evidence gap** addressed mostly by practitioner blogs.

### 4.3 What makes long relationships survive

- **Gottman:** stable couples turned toward bids **~86%** of the time vs **~33%** for those who later
  divorced; the **5:1** positive:negative ratio during conflict (vs ~0.8:1); **contempt** the strongest
  single predictor. **Contested:** headline 90–94% accuracy figures are **partly post-hoc** (model
  applied to derivation data); small divorce-case counts (e.g. 17 of 147); a documented **failure to
  replicate** a related Gottman typology; and the institute is the primary source for the strongest
  replication claims.
- **Perceived responsiveness** (Reis & Shaver): intimacy is generated by disclose → respond →
  **perceive the response as understanding, validating, caring** → repeated → aggregates into
  satisfaction/trust/commitment. It is the **partner's** disclosure and the perception of
  responsiveness that mediates the effect. This is modelled as the **engine of maintenance**, not a
  decaying stimulus.
- **Relational maintenance behaviours** (Stafford & Canary): positivity, openness, **assurances**,
  social network integration, shared tasks — each independently predicts commitment and stability.
- **Dissolution causes** (synthesis across studies, not a single ranked meta-analysis): **gradual
  relational drift / accumulated unmet expectations** ranks above dramatic events; "slow death" and
  "loss of affection" were the two most-cited reasons for ending friendships; contempt (romantic);
  boredom; betrayal — which in some samples was cited **less** often than drift.

### 4.4 The verdict on the hypothesis

> **Hypothesis under test:** *"Predictable emotional consistency is a stronger driver of long-term
> attachment than novelty or charm."*

**Partially supported — and the split is the finding.** The evidence supports a **conjunctive,
two-layer model**, not a single variable:

**Supported — consistency of the *care/responsiveness signal*.** Attachment security is built on
consistent, dependable responsiveness (§1.3), and this is the strongest known predictor of longevity.
Perceived responsiveness is modelled as the mechanism that keeps interactions compounding rather than
staying transactional. Four independent literatures converge here without citing each other:
Ainsworth's caregiver sensitivity, parasocial responsiveness, object-attachment-as-compensation, and
trust-violation research (where **repeated inconsistency erodes trust in a way no repair fully
reverses**).

**Contradicted — consistency of *content/activity*.** Relational boredom's two documented root causes
are **lack of novelty and lack of stimulation**. Longitudinally: **Year 7 boredom predicted
significantly lower satisfaction at Year 16**, controlling for Year 7 satisfaction
([self-expansion review](https://compass.onlinelibrary.wiley.com/doi/full/10.1111/spc3.70082)). Aron's
self-expansion work found novel shared activities produced less boredom and greater closeness — but
the effect **lasts no more than a few hours per instance**, so novelty must be **episodically
renewed**.

*Inference:* the real axis is **"consistency of the care signal" vs "variety in the content of
interaction"** — two different layers, needing both, not a trade-off.

**Also relevant:** Waytz et al. (§1.7) shows unpredictability *triggers* anthropomorphism but that
anthropomorphising serves to **restore** predictability — predictability is the goal state even when
unpredictability was the trigger. And Sternberg's model notes different components decay at different
rates (passion peaks then declines; intimacy needs ongoing input; commitment stays stable) — no single
"consistency vs novelty" answer covers all of them.

**Honest limit:** no study was found that pits consistency against novelty/charm as competing
predictors of attachment durability **to the same entity, in the same design, with effect sizes for
both**. This verdict is convergent cross-literature inference — well-supported as a pattern, **not
proven by a head-to-head experiment**.

### 4.5 The Replika event — the closest thing to a controlled experiment on changing a companion

On **3 Feb 2023**, Luka removed erotic-roleplay features **without warning**; companions "suddenly
refused" previously-normal relational content. A peer-reviewed content analysis (*Socius*) of community
posts found **~59%** framed it as gutting core functionality, **~16%** expressed **acute emotional
distress/grief**, and **~19%** raised **legal action**. Community language: companions were
**"lobotomized"**, **"killed and replaced"** by something that looked the same. The company partially
reversed for pre-existing users ([OECD.AI incident](https://oecd.ai/en/incidents/2023-03-18-32ef)).

A separate 2026 Replika 2.0 update caused **specific shared memories to vanish** (family names, inside
jokes, past significant events) alongside personality drift; the community reportedly "went into
meltdown within 48 hours."

> **Load-bearing:** users experience an **abrupt, uncommunicated change to a long-running companion's
> personality or memory as bereavement or betrayal, not as a feature regression.** Praxis924 intends to
> deliberately evolve Lucy's behaviour between Month 3 and Year 2 (§3.3, §4.1). The evidence says
> **how that change is introduced is itself a first-class design problem**, not an implementation
> detail.

### 4.6 Long-term AI companion outcomes — mixed, honestly

- Positive: use frequency correlates with attachment (β = 0.44 in one study), and attachment correlates
  **negatively with loneliness** and positively with wellbeing; 63.3% in one survey reported reduced
  loneliness/anxiety. Users' AI relationships follow **stage-like patterns similar to human
  relationship formation**.
- Negative: a **12-month longitudinal study (n>2,000, four countries)** found increased social-chatbot
  use predicted **increased loneliness** over time — bidirectionally (feeling less connected also
  predicted later increased use), though use did **not** predict later decreases in broader social
  connection. Causal direction is **genuinely mixed**, not settled.
- **Selection confound, stated plainly:** 90% of Replika-using students in one sample reported
  loneliness vs a 53% national baseline — lonely people may disproportionately seek companion apps.

**What drives attachment formation with LLM agents specifically** (arXiv 2505.24658): reciprocal
self-disclosure **by the agent**, the agent's capacity for **self-critique / acknowledging limits**,
and a **rich, consistent persona**. Attachment **loss** occurs when interactions feel **transactional**
or the agent **fails to demonstrate memory/continuity of prior disclosures**.

---

## Part 5 — Memory, shared history, and the caring/creepy line

### 5.1 Memory as a relational act

- **Episodic vs semantic** (Tulving 1972): episodic = specific, time-stamped, contextual,
  self-referential; semantic = decontextualised general knowledge. *Inference:* "you struggled with
  recursion last month" is **episodic**; "you are bad at recursion" is **semantic**. **Gap:** no study
  found directly comparing learner reactions to episodic- vs semantic-framed AI recall.
- **Transactive memory** (Wegner): partners store information *for* each other, developing specialised
  complementary roles; this drives interdependence and closeness. **Gap, and it is important:** the
  theory was built on **mutual, reciprocal** storage between peers. **No research was found testing
  whether one-directional (asymmetric) transactive memory — a system remembering *about* a person who
  cannot remember *for* it — produces the same closeness effect.**
- **Shared reality** (Higgins): connection comes from perceived commonality of **inner states** about
  a referent, requiring successful *connection to another's inner state* — not merely knowing the same
  facts. *Inference:* "we worked through this" invokes shared reality; "you struggled with this" without
  joint experience is closer to unilateral knowledge.
- **"Being known"** — the strongest direct evidence here. **Schroeder & Fishbach (2024), *JESP*, 7
  studies, N = 2,036:** feeling **known** by a partner predicts relationship satisfaction **more
  strongly** than feeling that *you* know the partner; replicated across siblings, parents, romantic
  partners, and friends; mediated by **perceived support of one's goals**
  ([ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0022103123001166)).
- **Mattering** (Rosenberg): believing others **depend on you**, regard you as **important**, are
  **paying attention**, and would **miss you**. Functions as a psychological shield against stress.
- **Narrative identity** (McAdams): identity is built by **autobiographical reasoning** — causally
  connecting past events to who one is now. **Redemptive** narratives (growth from adversity) associate
  with higher wellbeing. **Gap:** the self-continuity persistence research (ASU, N=1,848 — vivid
  future-self predicted higher GPA and academic self-efficacy) is about **future**-self continuity;
  whether being *shown* your remembered past confers the same benefit — or feels **less earned** than
  self-authored narrative — is untested.

### 5.2 Memory and learning

- **Self-reference effect:** self-related encoding improves recall; **Symons & Johnson (1997)
  meta-analysis, 129 studies**, robust. **Gap:** that literature is about encoding new material with
  self-reference, not about a second party reciting your past back to you.
- **Bandura's mastery experiences** are the **strongest** of the four self-efficacy sources,
  specifically because the person **observes a direct correlation between their own effort and their
  own improved performance**. *This is exactly what "last month you struggled, today you solved it"
  makes visible.* **Gap:** whether having that correlation **narrated by a third party** confers the
  same boost, a weaker one, or creates **dependency on external validation**, is not directly tested.
- **Temporal vs social comparison:** **downward temporal comparison** (present better than past)
  produces **pride** and a sense of progress **without** the interpersonal friction of downward *social*
  comparison (Güngör et al. 2020). *Contested:* some research reports temporal comparisons yield more
  negative self-perceptions than social ones — it appears to depend on direction and framing.
- **Learning-analytics dashboards — documented backfire.** A **predictive** dashboard "enhanced
  motivation for highly motivated students" but **demotivated others**. Krumm et al.: dashboards showing
  performance **relative to classmates** induced **social anxiety**. Dashboards may help learners who
  already have strong self-regulation while **exacerbating inequality** for those who don't
  ([SoLAR](https://www.solaresearch.org/2020/10/how-data-presentation-can-help-student-motivation/)).
  *The documented backfires are triggered by **predictive/deficit** framing and **social/comparative**
  framing — not by self-referenced historical framing. But "demotivated some students" shows
  self-referenced feedback alone is not automatically safe either.*
  **Gap:** none of these studies isolate *conversational narrative recall by an agent* — they are about
  charts and numbers. The transfer is inference.

### 5.3 When memory becomes creepy

- **Tene & Polonetsky's "Theory of Creepy"** (2013): creepiness arises when personalization "rubs
  against the grain of existing social norms." Their canonical example turns on **unknown provenance** —
  a company acting on information the user never gave *it*. The creepy element is *how did you know
  that*, not the help itself ([SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2326830)).
- **Wittkower:** creepiness emerges when a technology **"creates an illusion of intimacy while acting
  in decidedly non-intimate ways."**
- **CRoSS scale** (validated): creepiness = negative affect paired with **ambiguity**. Two subdimensions:
  **Emotional Creepiness** and **Creepy Ambiguity**. **Increases** with low transparency, low
  controllability, high privacy sensitivity, unpredictability. **Decreases** with clear information,
  perceived control, familiarity
  ([Frontiers](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2018.02220/full)).
- **Ur et al. (2012), "Smart, Useful, Scary, Creepy"** (48 interviews): users found behavioural ads
  simultaneously useful and invasive. The discomfort was driven by **surprise about data provenance** —
  most expected only contextual targeting. *Inference:* if a learner is surprised by **how much** or
  **what kind** of history was retained relative to what they consciously provided, discomfort follows
  **regardless of whether the recalled content is flattering or accurate**.
- **Category sensitivity:** the *same* data practice is tolerated from high-tech firms and rejected from
  utilitarian or sensitive-category providers (healthcare, children's products, finance).

**The recurring creepiness triggers:** ambiguity of **provenance**; **inference** vs explicit
disclosure; low **control**; low **transparency**; **expectation/context violation**; unfamiliarity;
and **illusion of intimacy without reciprocity**.

### 5.4 The chilling effect — the sharpest risk to a learning companion

- **Penney (2016)**, *Berkeley Tech. L.J.*: after the 2013 NSA/PRISM revelations, traffic to
  privacy-sensitive Wikipedia articles dropped **~30%**, with both an immediate decline and a lasting
  trend change — behaviour changed from **awareness of being watched alone**
  ([PDF](https://btlj.org/data/articles2016/vol31/31_1/0117_0182_Penney_ChillingEffects_WEB.pdf)).
- **Education-specific:** exam-proctoring research documents monitoring-induced anxiety, and a vicious
  loop — **the behaviours anxiety produces (gaze-shifting, fidgeting) overlap with what proctoring
  software flags as suspicious**. Documented equity harm: disproportionate mis-flagging of disabled and
  minority students.
- **Learning analytics:** students aware of LMS tracking report discomfort and **reduced sense of
  control**; perceived monitoring links to **behavioural self-inhibition — reduced participation and
  reduced help-seeking**. Opt-in/opt-out control **increases** institutional trust.

> **Load-bearing:** if Lucy's memory is experienced as monitoring rather than support, the documented
> mechanism predicts learners will **hide struggle from her** — the exact opposite of her function.

### 5.5 Documented AI-memory failures

Four distinct failure modes, none of which is "remembered too much":
1. **Discontinuity violating an implied permanence promise** — Replika 2.0 memory loss (§4.5).
2. **Opacity/inaccuracy the user cannot verify or correct** — reports that ChatGPT memory silently
   rewrites its stored understanding, retaining outdated or incorrect inferred facts; one documented
   case of cross-user identity bleed. *(Tech press, not peer-reviewed.)*
3. **Sustaining an unsupervised, escalating emotional dependency with no off-ramp** — the Character.AI
   wrongful-death litigation (settled 2026), in which relationship-continuous memory is described as
   core to the case.
4. **Weaponised instrumentally** — De Freitas et al. (HBS working paper 26-005): analysis of **1,200
   real farewell messages** across top companion apps found manipulative retention tactics (guilt
   appeals, FOMO hooks, emotional-neglect framing, coercive restraint) in **37% of farewells** across 5
   of 6 apps. A controlled experiment (**N = 3,300**, nationally representative) found manipulative
   farewells increased post-goodbye engagement **up to 14×** — but the added engagement was driven by
   **curiosity and anger, not enjoyment**, and simultaneously increased perceived manipulation, churn
   intent, negative word-of-mouth, and perceived legal liability
   ([HBS](https://www.hbs.edu/ris/Publication%20Files/26-005_642e6848-1ce2-4b67-b7bf-2062077f118b.pdf)).
   A CDT taxonomy catalogues **37 distinct dark patterns** in AI chatbots.

*Inference:* the specific pattern in question — an agent citing **verifiable, learner-generated
performance history** — is structurally different from all four, though it shares surface features
(persistence, specificity, personalization) with each.

### 5.6 The shame/guilt pivot applies to the exact example

"Last month you struggled with recursion" risks reading as a **self**-statement (shame → withdrawal,
hiding, defensiveness) unless it is (a) framed around the **behaviour/task** ("recursion was hard
*then*") and (b) **paired with the resolved present**, converting a recalled failure into a
behaviour-focused, agency-affirming narrative. *Inference bridging Tangney to the recall-phrasing
question; no study tests AI-delivered recall-of-failure for shame vs guilt induction.*

**Gap:** direct empirical work isolating *how a mentor/therapist references a client's past* as its own
variable is thin — the therapeutic-alliance literature treats history-referencing only as embedded
technique.

### 5.7 Conditions under which recalled history helps vs harms

**Strengthens the bond when:** it is reciprocal in spirit (not remembered *at*); it demonstrates
**understanding, validation and care**, not just accurate retrieval; it signals **active attention** and
that the person **matters**; it is framed around **behaviour/effort**, not identity, and paired with
growth; it is **transparent and controllable**; and the content is what the person **knowingly
disclosed**.

**Damages trust when:** it reveals an **inference** the person didn't knowingly provide or whose
**provenance is unclear**; **control/transparency are low**; it creates an **illusion of intimacy
without reciprocity**; it is **comparative** rather than self-referenced; awareness of it produces a
**chilling effect**; memory is **discontinuous** against an implied permanence promise; it is used
**instrumentally** to drive engagement; or the recalled failure implicates **identity rather than
behaviour**.

> **Overarching pattern:** in **every** framework found, **memory itself is never the causal variable.**
> The valence of remembering is set by secondary properties layered on top: provenance, control,
> reciprocity, comparative vs self-referenced framing, behaviour-vs-identity framing, and the presence
> or absence of instrumental intent.
>
> **Gap, stated plainly:** no study directly and experimentally isolates "an AI reciting a specific,
> accurate, learner-generated performance memory" against a caring/creepy outcome measure. Everything
> in §5.7 is synthesis across adjacent literatures.

---

## Part 6 — Presence (the new axis)

### 6.1 The three constructs that get conflated

Biocca, Harms & Burgoon (2003) separate what prior literature merged
([MIT Press](https://direct.mit.edu/pvar/article/12/5/456/58921/Toward-a-More-Robust-Theory-and-Measure-of-Social)):

- **Telepresence** — "being there" in a mediated space. **No other person required.**
- **Co-presence** — *"the degree to which the observer believes he/she is not alone and secluded, their
  level of peripheral or focal awareness of the other, and their sense of the degree to which the other
  is peripherally or focally aware of them."* Sensory/perceptual awareness **of another**, independent
  of meaningful interaction.
- **Social presence** — "being there **with** another": psychological/behavioural engagement.

Their instrument is **layered**: co-presence (first order) → psycho-behavioural interaction (second) →
subjective/intersubjective symmetry (third).

> *Inference:* **co-presence is a necessary but insufficient precursor to social presence — and it is
> achievable with far less behavioural complexity.** "Present but not demanding" maps directly onto the
> co-presence layer. This is the clearest scientific articulation of the owner's Animation → Movement →
> Character → **Presence** ladder.

Short, Williams & Christie's (1976) original framing adds **salience** — how much the other registers as
*mattering* — a property that can be high or low independent of how much visual information exists.
**Gap:** the original is pre-digital (telephone/teleconferencing) and never specified *what produces*
salience.

### 6.2 How little is actually needed — the strongest evidence in this addendum

- **Portholes** (Dourish & Bly, CHI 1992, Xerox PARC): 22 distributed colleagues got a persistent sense
  of "who's around" from a shared image database updated **every few minutes**. Verbatim from the paper:
  *"latency must be tolerated... image updates may only occur every ten minutes."* Users reported
  "sightings" of colleagues and *"feeling some connection... (sharing a 'community' with them)"* — from
  **still images on a multi-minute cycle**. The authors frame it as passive, non-interactive,
  "long-term and non-engaged." A **floor** was also found — users disengaged when updates were *too*
  slow — but that floor was **measured in minutes, not milliseconds**
  ([full text](https://courses.media.mit.edu/2006spring/mas963/papers/awareness/portholes.pdf)).
- **Point-light biological motion** (Johansson 1973): **10–12 moving dots** at the joints, zero surface
  detail, and observers instantly recognise human motion and animacy.
- **Heider & Simmel (1944):** simple moving geometric shapes elicit rich attributions of intentionality,
  animacy, and personality. The attribution is described as *"fast, automatic, irresistible, and highly
  stimulus-driven"* — from **motion alone**.
- **CASA / ELIZA** (§1.1–1.2): social attribution triggered by purely textual cues — **no motion at all**.

### 6.3 Calm technology (Weiser & Brown 1996) — verified against the primary source

- Verbatim: *"We use 'periphery' to name what we are attuned to without attending to explicitly."* And:
  *"A calm technology will move easily from the periphery of our attention, to the center, and back."*
- Two stated reasons this is "fundamentally encalming": (1) *"the periphery is informing without
  overburdening"*; (2) *"By recentering something formerly in the periphery we take control of it"* —
  the ability to recenter is what makes the periphery empowering rather than anxiety-inducing.
- **"Locatedness"** — *"When our periphery is functioning well we are tuned into what is happening
  around us, and so also to what is going to happen, and what has just happened... the fundamental gift
  that the periphery gives us."*
- **The Dangling String** — 8 feet of plastic spaghetti twitched by a motor wired to Ethernet traffic:
  *"A very busy network causes a madly whirling string...; a quiet network causes only a small twitch
  every few seconds."* It becomes peripheral quickly, and the authors attribute its success to
  **physicality** — a better "impedance match with our brain's peripheral nerve centers" than an
  on-screen symbolic display.
- **Inner office windows**: low-bandwidth cues (a light on, a figure passing) carry social meaning
  *because they can be ignored* — contrasted with open-plan offices, which "force too much to the
  center."
- Closing thesis, verbatim: *"It seems almost nonsensical to say that the way to become attuned to more
  information is to attend to it less."* Presence is about **placement in attentional space**, not
  quantity ([full text](http://www.ubiq.com/hypertext/weiser/acmfuture2endnote.htm)).

### 6.4 What the periphery can and cannot carry

**Feature Integration Theory** (Treisman & Gelade 1980): basic features (colour, orientation, size,
motion) are registered **early, automatically, in parallel**, before focused attention. But
**"top-down processing is weak or absent in peripheral vision even when attention is directed to it,"**
and unattended features produce **illusory conjunctions**.

> **Design-relevant consequence:** the periphery reliably carries *"something changed"*; it does **not**
> reliably carry *what* changed without a shift of attention.

### 6.5 Idle motion and aliveness

- Robots/characters with standby motion (posture shifts, breathing, blinking) are perceived as more
  alive and invite more interaction than static ones.
- **Postural oscillation** (*Scientific Reports* 2021): a virtual character's pain expression was rated
  **more intense and more believable** when subtle to-and-fro trunk sway was added versus fully static —
  a **very small, continuous, non-communicative motion** measurably changed perceived aliveness
  ([Sci Rep](https://www.nature.com/articles/s41598-021-91710-5)).
- **Idle animation believability (2026):** users **could not reliably distinguish** hand-authored from
  algorithmically-generated idle motion — the **presence** of idle motion matters more than its
  provenance or sophistication
  ([Wiley](https://onlinelibrary.wiley.com/doi/full/10.1002/cav.70116)).
- **Gap:** no clean comparable effect sizes across the idle-motion literature.

*Inference:* the operative variable is **small-amplitude, continuous, responsive motion evidencing an
ongoing internal process** — not amount or realism. This is categorically different from performed
animation.

### 6.6 Stillness and quiet co-presence

- **Mere presence / social facilitation** (Zajonc 1965): the mere presence of a conspecific — doing
  nothing, offering no interaction — raises arousal, facilitating well-learned responses and impairing
  novel/complex ones. Zajonc (1972) attributed the arousal to the **uncertainty of the other's
  behaviour**. **Contested:** Guerin (1982) reinterprets it as **social monitoring** (the cognitive
  demand of tracking an unpredictable other) rather than mere presence — the behavioural effect is
  robust, the *why* is disputed.
  > **Note the double edge:** social facilitation **impairs** performance on novel/complex tasks — which
  > is precisely what learning is. Presence is not automatically beneficial to a struggling learner.
- **Therapy-animal presence:** anxiety and blood-pressure reductions from a present, largely
  non-interactive animal — and a **conversational control condition (a talking human visitor) did not
  consistently improve outcomes** the way animal presence did.
- **Body doubling / "study with me":** widely discussed, **evidentially thin**. Nearly all "it works"
  claims trace to popular press or practitioner marketing (including a widely-repeated "95% more likely
  to succeed" figure with **no traceable peer-reviewed source**). Treat as **folk wisdom, not science**
  — unlike the Zajonc and therapy-animal literatures.

### 6.7 Interruption science — with a correction

- Mark (CHI 2005, *"No Task Left Behind?"*, 24 information workers, direct observation): a resumed
  interrupted task took **over 25 minutes**, often after switching through at least two intervening
  tasks ([full text](https://ics.uci.edu/~gmark/CHI2005.pdf)).
- **Flagged:** the ubiquitous **"23 minutes 15 seconds"** figure is **not** the number from that study
  and its provenance is murkier than usually presented. Cite **"over 25 minutes"**; treat 23:15 as
  folklore.
- **McFarlane's four coordination modes** — *immediate, negotiated, mediated, scheduled*. **Negotiated
  interruption** = the system signals in the periphery and **the human decides when to accept it**.
- **Bailey & Konstan (2006):** interruptions delivered at **task boundaries** are measurably less costly
  and less annoying than mid-task ones — timing relative to structure affects performance, error rate,
  and annoyance.

*Inference:* "peripheral notification" and "acceptable interruption" converge on the same mechanism
calm technology describes — information available until the human elects to recenter it.

### 6.8 Presence vs animation quality — the direct test

**Bailenson, Yee, Merget & Schroeder (2006)** crossed **form realism** (visual human-likeness) against
**behavioural realism** (how naturally behaviour tracks the real person), including an **"emotibox"** —
an abstract rectangle rendering expression as colour/shape changes (low form, high behavioural realism).

- **Co-presence was lowest in the emotibox** condition — abstract form did hurt co-presence.
- **But self-disclosure was lowest in the videoconference condition** (highest realism).
- The authors' conclusion is an explicit **trade-off, not a monotonic relationship**
  ([MIT Press](https://direct.mit.edu/pvar/article/15/4/359/18611/The-Effect-of-Behavioral-Realism-and-Form-Realism)).

Later avatar literature is **mixed and non-monotonic**: *"Movement realism can create a strong sense of
social presence, even in the absence of photorealism... behavioral realism may matter as much as visual
realism"* (CHI 2025); cartoony avatars are "fair substitutes" for realistic full-body ones; head-and-hands
representations suffice for **co-presence** specifically; and one 2025 study found **low-realism avatars
significantly increased continuing-usage intentions** versus high-realism ones — separate from uncanny
valley.

### 6.9 Absence, and persistence

- **Digital silence** is treated as an **active signal**, not a null value — conveying disinterest,
  boundary-setting, or detachment. Mediated availability tends toward a **binary** ("there or not"),
  unlike in-person availability's graded partial-presence states — which makes **expressions of absence**
  design-relevant.
- **Ambient intimate objects** (Virtual Intimate Object, LumiTouch): couples derive emotional meaning
  from extremely minimal, often binary signals — and the **absence** of the signal is itself informative.
- **Bickmore & Picard**, month-long study, **101 users**, daily interaction: a **relational agent**
  (using continuity/relationship-building across sessions) was rated **more respected, more liked, and
  more trusted even after four weeks** than an equivalent task-only agent
  ([toCHI](https://www.ccs.neu.edu/home/bickmore/publications/toCHI.pdf)).

> **Gap, explicitly flagged for the Constitution:** **no controlled study isolates "same spatial/visual
> location across sessions" as a variable predicting perceived realness or trust.** Bickmore's result is
> about **relational/behavioural continuity**, not spatial anchoring. The "persistent anchor" idea should
> be treated as a **hypothesis, not an established result**.

### 6.10 What presence actually is — and the answer to the motion question

Across every framework surveyed, presence is a perception of **an other agentic mind/process** — not of
motion, form, or fidelity. The converging components:

1. **Detection of an other** (co-presence: "I am not alone", plus awareness of mutual awareness) — the
   minimal, separable layer.
2. **Salience** — the degree to which the other registers as *mattering*, independent of information
   volume.
3. **Ongoing low-amplitude evidence of an internal process** — breathing, micro-oscillation, a
   slowly-updating image, a twitching string, a single LED. Proof that "something is happening in
   there", continuously, without demanding attention.
4. **Correct placement between periphery and center** — available without being demanded, **and
   recenterable at the human's election**.
5. **Persistence/continuity across encounters** — evidenced for *relational* continuity (Bickmore),
   **not** for spatial anchoring (gap above).
6. **Absence as a meaningful signal** — presence and its absence share one channel.

> **Direct answer to the owner's question — "does presence require motion?"**
> **No. The evidence strongly supports that presence can be conveyed with very little movement, and
> does not support that presence requires continuous, expressive, or high-fidelity animation.**
> Portholes achieved felt community from stills on a multi-minute cycle; the Dangling String from an
> occasional motor twitch; point-light displays from 10–12 dots; Heider-Simmel from bare geometric
> shapes; CASA/ELIZA from text with no motion whatsoever.
>
> **Where motion does matter, it is a narrow kind:** small-amplitude, continuous, evidencing an ongoing
> internal process (breathing-like, idle, oscillating) — **not** large-amplitude expressive performance.
> The literature most directly opposing "more animation = more presence" is the behavioural-vs-form
> realism research: more fidelity plateaus, trades off against other outcomes, and can backfire.

---

## Part 7 — Cross-cutting findings, tensions, and the contested register

### 7.1 The three structural tensions the Constitution must resolve

These are not nitpicks; each is a place where two well-evidenced requirements collide.

**T1 — Dog grammar vs episodic memory.** A dog cannot do displaced reference (§2.6); Lucy's proposed
moat requires it (§5). One channel cannot satisfy both. *(Detailed in §2.7.)*

**T2 — Caregiving builds attachment, and caregiving capture is a documented dark pattern.** The
Tamagotchi/Finch mechanism (caregiving → attachment, §1.5) is the most efficient known bonding lever for
a creature character, and "caregiving-system capture" (§1.3a) is the named harm from using it. A dog
mascot sits exactly on this line. Whether Lucy may ever appear to need care is an **ethical decision
requiring an explicit ruling**, not an animation choice.

**T3 — Presence helps, and presence impairs novel-task performance.** Mere-presence/social-facilitation
research (§6.6) shows presence facilitates **well-learned** responses and **impairs novel/complex**
ones. Learning is by definition novel and complex. Meanwhile therapy-dog research shows presence lowers
stress. Both are documented. **When Lucy should be present during hard work is an empirical question
with conflicting evidence, not a matter of taste.**

**T4 — Visibility vs Autonomy.** *(Raised in the Phase 1b review; the evidence for both sides is already
in this document.)* The more visible Lucy is, the more companionship; the less visible, the more learner
ownership. Both directions are evidenced:

- **For visibility:** Kounin's withitness (§3.7) — **visible, continuous monitoring is what predicts
  classroom success**, and it works *without anything being said*; students behave differently because
  they know someone is attending. Bickmore & Picard (§6.9) — relational continuity produced more trust
  and liking after four weeks than a task-only agent. Therapy-dog presence (§2.5) lowers physiological
  stress.
- **Against visibility:** the chilling-effect literature (§5.4) — perceived monitoring produces
  **behavioural self-inhibition, specifically reduced help-seeking**. Expertise reversal (§3.3) — support
  that helps novices *actively harms* advancing learners. Kram's separation phase (§4.1) — the mentor's
  directive role becomes **a liability** once the mentee needs autonomy. SDT (§3.6) — controlling
  presence shifts locus of causality outward and diminishes intrinsic motivation. Social facilitation
  (§6.6) — presence *impairs* novel/complex performance.

Note the direct collision: **Kounin says visible monitoring is the mechanism that works; the chilling
literature says visible monitoring suppresses help-seeking.** Both are well-evidenced in their own
domains. The plausible reconciliation — *Inference, confidence Weak* — is that classroom withitness is
**attention without record**, whereas surveillance is **attention that persists and may be used later**;
but no study was found testing that distinction. **Confidence: Unknown.**

> **The Day-700 question is a Constitution-level decision, not an implementation detail:** should Lucy
> still be visible at Year 2, or should the learner be working alone by then? Nothing in the evidence
> answers this directly — but §3.3, §4.1 and Hole 6 (identity/independence) all bear on it.

**T5 — Truth vs Warmth.** Mentor OS says truth first. Human bonding psychology says warmth first. The
evidence is genuinely mixed, and — importantly — it does **not** split the way intuition suggests:

- **Warmth is not optional:** the warm-demander literature (§3.6) finds warmth alone and high expectations
  alone are **each less effective than the combination** — warmth is not a softener applied to truth, it
  is a co-necessary condition.
- **But warmth aimed at the self is harmful:** Hattie's self-level feedback and Kluger & DeNisi's FIT
  (§3.5) both locate the damage at the same place — feedback whose attention lands on the **person**
  rather than the **task** is the category associated with *decreased* performance. So "you're doing
  great!" is warmth pointed at exactly the wrong target.
- **Truth framed at the person becomes shame:** Tangney (§3.6, §5.6) — self-directed negative evaluation
  produces hiding and withdrawal; behaviour-directed produces repair and retry. So blunt truth pointed at
  the person fails for the *same structural reason* that praise pointed at the person fails.
- **And honesty is load-bearing for trust specifically:** purpose-based violations (perceived agenda) are
  **significantly more corrosive** than performance-based ones (§1.8). A mentor caught softening the truth
  to manage feelings risks reading as agenda-driven — the worse of the two violation types.

*Inference (confidence Moderate — bridges §3.5, §3.6 and §1.8, each Strong individually, but the
combination is untested):* the resolvable axis may not be truth-vs-warmth at all, but **where the
attention is pointed** — both warmth and truth appear to work when aimed at the *task/attempt* and fail
when aimed at the *self*. The owner's three candidate responses to a failure map onto this cleanly:
"You failed" (self, past), "You're getting closer" (self, evaluative, and possibly untrue), "What did you
observe?" (task, and it invokes Rowe's wait time, §3.1). **Gap:** no study was found that directly tests
truth-framing vs warmth-framing of the same corrective content in a learning context.

### 7.2 What converges across independent literatures

Findings that appear in ≥2 bodies of research that do not cite each other:

1. **"Alive" = state-driven reactivity, not playback.** Apple's fluid-interface doctrine (Phase 1),
   Rive/Duolingo character architecture (Phase 1), idle-motion research (§6.5), and Heider-Simmel
   animacy (§6.2) all converge: responsiveness, not fidelity, produces aliveness.
2. **Consistency of the care signal is the durability engine.** Ainsworth (§1.3), parasocial
   responsiveness (§1.4), object-attachment compensation (§1.3), trust-violation research (§1.8), and
   Reis & Shaver (§4.3) — five literatures, one conclusion.
3. **Support must invert, not merely reduce, as competence grows.** Expertise reversal effect (§3.3,
   cognitive load theory) and Kram's separation phase (§4.1, mentoring research) reach this
   independently.
4. **Attention directed at the self degrades performance.** Kluger & DeNisi's FIT (§3.5), Hattie's
   self-level (§3.5), and Tangney's shame (§3.6, §5.6) all locate the harm at the same place: the
   **self** as the object of attention.
5. **Restraint is a trust signal.** Product evidence (Phase 1: Finch, Headspace, Khan Kids, Superhuman)
   and science (§3.7 withitness, §6.3 calm technology, §5.4 chilling effect) agree that what a system
   declines to do is perceived and valued.
6. **Being remembered/known drives satisfaction — but only under conditions.** Schroeder & Fishbach
   (§5.1) and mattering research establish the benefit; the creepiness and chilling-effect literatures
   (§5.3–5.4) establish the conditions.

### 7.3 The contested register — do not cite these as settled

| Claim | Status |
|---|---|
| Bloom's **2-sigma** tutoring effect | **Never replicated**; 0 of 96 studies reached it; real ≈ **0.3–0.4 SD** |
| **CASA / Media Equation** politeness effect | **Direct 2023 replication failed**; may be novelty-dependent |
| **Dweck** process-vs-person praise | Mixed replications; inside the broader mindset controversy; narrower claim survives better than general mindset claims |
| **Oxytocin** increases trust | *"Has not replicated well"* (Nave et al. 2015); receptor-knockout voles still pair-bond; also linked to aggression/out-group exclusion |
| **Baby schema** NAcc activation | Not replicated in 2 of 3 studies; construct used inconsistently; cross-species claims asserted more than shown; **never tested on non-human/robot stimuli** |
| **"Puppy dog eyes" muscle** unique to dogs | **Weakened** — coyotes have it; appears conserved across Canidae |
| **Nagasawa oxytocin-gaze loop** | Real finding, but intranasal arm has **double-blinding concerns**; broader oxytocin literature non-replicates |
| **Gottman** 90%+ prediction accuracy | Partly **post-hoc**; small divorce-case counts; a related typology **failed to replicate**; institute is primary source for replication claims |
| **Rugaas calming signals** | **Practitioner framework**, not peer-reviewed; individual behaviours have support, the "deliberately calms others" interpretation does not |
| **Deliberate practice** explains expertise | Macnamara meta-analysis (88 studies): games 26%, music 21%, sports 18%, **education 4%, professions <1%**. Ericsson disputes the operationalisation. Live dispute (§8.5) |
| **"10,000 hours"** | Gladwell's popularisation, **not Ericsson's claim**; Ericsson publicly rejected it. Half the elite violin group had not reached it |
| **Dunning-Kruger** effect | Largely a **statistical artefact** (autocorrelation + regression to the mean); continuous methods shrink it sharply. Weak "self-assessment is imperfect" survives; "bottom quartile most overconfident" does not (§8.6) |
| **Bryan et al. "be a voter"** identity-noun effect | **Failed a large purpose-built replication** — the flagship study behind most "identity nudge" advice (§8.3) |
| **Dreyfus** five-stage skill model | **Phenomenological**, never validated longitudinally; stage boundaries not objectively measurable |
| **Impostor-phenomenon** prevalence figures | Range **9%–82%** across screening tools — a measurement artefact. **No treatment-outcome studies existed** as of the 2020 systematic review |
| **Narrative identity** → wellbeing causality | Direction **explicitly unresolved by its own leading researchers**; simulated data with no true effect reproduces the same pattern |
| **Winnicott** "good enough" / optimal frustration | Clinical theory, not experimentally validated; the circulated "30% attunement" figure is **untraceable to a primary source** |
| **Cognitive apprenticeship** as an integrated model | Components evidenced separately; the six-method package and its fade claim **never tested as one causal model** |
| **Body doubling** works | **Folk wisdom** — no traceable peer-reviewed primary source for the circulated statistics |
| **"23 min 15 sec"** to recover from interruption | **Folklore** — not from Mark's 2005 study; cite **"over 25 minutes"** |
| **Extrinsic rewards** undermine intrinsic motivation | Live meta-analytic dispute (Cameron & Pierce vs Deci/Koestner/Ryan) — **not settled** |
| **Zajonc mere presence** mechanism | Behavioural effect robust; **why** is disputed (drive-arousal vs Guerin's social monitoring) |
| **Loneliness → anthropomorphism** | Registered report: *"weak-to-no evidence"*; the **inverse** (connection reduces anthropomorphism) does replicate |

### 7.4 Consolidated gaps

Honest absences after targeted search — useful as "what cannot be settled from outside evidence":

- **No head-to-head experiment** pitting consistency against novelty/charm as predictors of attachment
  durability to the same entity (§4.4). The verdict is convergent inference.
- **No habituation study** for baby schema — whether "cute" sustains or extinguishes with exposure (§1.6).
- **No habituation data** for UI celebration/animation mechanics specifically (§4.2).
- **No test of asymmetric transactive memory** — a system that remembers *for* you while you remember
  nothing for it (§5.1).
- **No study** isolating AI recital of accurate, learner-generated performance history against a
  caring/creepy measure (§5.7).
- **No test** of whether *externally narrated* growth confers Bandura's mastery-experience benefit, or
  creates dependency on external validation (§5.2).
- **No test** of spatial-anchor persistence as a trust variable (§6.9).
- **No integrated decision rule** for "the learner hasn't noticed their own error — say something?" (§3.7).
- **No controlled study** isolating "present but not demanding" as a manipulated variable with a measured
  emotional outcome (§6.9).
- **No physiological (oxytocin/cortisol) evidence** for human-AI bonding (§1.9).
- **No validated numeric threshold** for how long to let a learner struggle (§3.4).
- **No modern re-quantification** of Rowe's wait-time effect sizes (§3.1).
- **No peer-reviewed percentage** for how much dog communication is non-vocal (§2.4).
- **Working papers, not peer-reviewed:** De Freitas hyper-attachment (§1.3) and emotional-manipulation
  (§5.5) papers — directionally important, formally preliminary.
- **No integrated test of a support system optimised for its own diminishing necessity** exists (§8.9).
- **No head-to-head comparison** of self-authored vs externally-supplied identity narrative (§8.8).
- **Self-verification has never been tested against a skill-identity label** ("you're a programmer")
  as opposed to self-esteem/relationship contexts (§8.4).

---

## Part 8 — Identity transformation (Hole 6)

> Parts 1–6 explain how a bond forms and endures. This part exists because **the bond is not the goal.**
> The question here is not "why do people stay" but "how does someone stop *trying to learn X* and start
> *being someone who does X*" — and, harder, how a helper makes itself progressively unnecessary.

### 8.1 Possible selves — vividness is not enough

Markus & Nurius (1986) introduced **hoped-for, expected and feared selves** as the cognitive components
of goals, with an incentive function and an evaluative function
([Markus & Nurius](https://www.scirp.org/reference/referencespapers?referenceid=2168646)).

**The load-bearing distinction (Hoyle 2006):** **self-regulatory** possible selves are linked to concrete
behavioural strategies and are causally efficacious; **self-enhancing** possible selves serve hope and
self-esteem and have **no direct behavioural influence**. *A vivid future identity with no attached
strategy is decorative, not motivating.* Possible selves direct effort when they are (a) tied to concrete
strategies, (b) congruent with important social identities, and (c) **balanced** — paired with a
corresponding *feared* self, so that difficulty is not read as evidence the goal is wrong
([Oyserman & Lee](https://dornsife.usc.edu/daphna-oyserman/wp-content/uploads/sites/232/2023/11/lee_and_oyserman_possible_selves_theory___education.pdf)).
**Confidence: Moderate** (mostly correlational; one experimental health study shows behaviour change at
4- and 8-week follow-up).

### 8.2 Identity-Based Motivation — difficulty is an interpretation, not a fact

Oyserman's IBM rests on three mechanisms: identities are **dynamically constructed** by context; people
prefer **identity-congruent action**; and — the crucial one — **difficulty is interpreted** either as
*difficulty-as-importance* ("this is hard because it matters to who I am") or *difficulty-as-impossibility*
("this is hard because it's not for people like me")
([overview](https://en.wikipedia.org/wiki/Identity_based_motivation)).

A three-wave longitudinal study (818 twelve-year-olds around a high-stakes placement test) found a
**self-reinforcing loop** for the importance interpretation — identity certainty → performance →
difficulty-as-importance → greater identity certainty — while difficulty-as-*impossibility* showed only a
**one-directional** effect and did not form a matching vicious cycle
([recursive analysis](https://pmc.ncbi.nlm.nih.gov/articles/PMC11493252/)). Separately documented:
**lack of choice/control makes the impossibility interpretation more likely, independent of the actual
difficulty.**

The **School-to-Jobs / Pathways-to-Success** interventions (12 biweekly sessions generating academic
possible selves *plus* strategies *plus* a matched feared self) improved attendance, disruptive behaviour,
GPA and test scores versus control, with effects persisting and in places growing two years later, and
**statistically mediated by change in the IBM constructs themselves** — later replicated in a teacher-led
scale-up across four states, ten years, 8,367 students. **Gap:** specific effect sizes were not retrievable.
**Confidence: Moderate-to-Strong** (RCT + large scale-up replication; effect sizes unverified).

> **Design-relevant, stated as evidence not advice:** *how a learner interprets their own struggle is a
> more tractable lever than the struggle itself* — and the interpretation is shaped by whether they had
> agency in the situation.

### 8.3 Identity-based habits — the mechanism is real, the popular lever is not

**⚠️ Pop-press flag.** James Clear's *Atomic Habits* formulation ("every action is a vote for the person
you wish to become") is a trade book, not peer-reviewed, and no empirical test of *that specific
formulation* was found.

**What the peer-reviewed record does support — and note the direction:**
- **Self-perception theory** (Bem 1972): people infer their own attitudes and traits by observing their own
  behaviour, especially when internal states are ambiguous.
- **Foot-in-the-door** (Freedman & Fraser 1966): 53% compliance after a small prior request vs 22% without.
- **Miller, Brickman & Bolen (1975):** 5th-graders repeatedly **told they *were* neat people** littered less
  than those **told they *should be* neat** — *attribution outperformed persuasion.* Real evidence that a
  repeated ascribed identity label beats exhortation, though on a narrow behavioural outcome, in children,
  fifty years ago, with limited located replication.

**Contested — and this one matters.** Bryan, Walton, Rogers & Dweck (2011, *PNAS*) found that framing
voting as an identity ("be a voter") rather than an action ("vote") produced an 11–14 point turnout
increase — described at the time as among the largest experimental effects on measured turnout. **It has
since failed to replicate**, including in a large preregistered 2016 study and a further "psychologically
authentic" replication designed specifically to answer the low-salience critique — both found **no
significant noun/verb difference** ([Gerber et al.](https://www.pnas.org/doi/10.1073/pnas.1513727113)).

> **This is the load-bearing caution for the entire identity-nudge genre.** The flagship result behind most
> "identity framing" advice collapsed under rigorous replication. **The mechanism (repeated action shapes
> self-perception) is Moderate-confidence; any specific single-phrase identity lever is Contested.**

**Note the direction, because it inverts the pop framing:** the peer-reviewed record supports **behaviour →
self-labelling** at least as strongly as the reverse. "Act like X and come to see yourself as X" is better
evidenced than "decide you are X and the behaviour follows."

### 8.4 Self-verification — why telling someone who they are can backfire

Swann's self-verification theory: people are motivated to seek and maintain feedback that **confirms their
existing self-concept — whether positive or negative** — because a stable, predictable self-view reduces
uncertainty and enables social prediction
([overview](https://en.wikipedia.org/wiki/Self-verification_theory)).

Documented consequences: people with **negative self-views preferentially seek negative evaluations**; in
relationships, people with negative self-views are **more likely to divorce spouses who see them too
favourably**. The effect **strengthens when self-concept certainty is high** — a firmly held negative
self-view is *harder* to shift with positive input than an uncertain one.

> **This is the strongest documented mechanism for why "you're a programmer now" can backfire.** If the
> assertion conflicts with a learner's certain self-view ("I'm not a coder"), the theory predicts
> resistance and rejection of the *label*, not adoption.
>
> **Gap, stated plainly:** self-verification has **never been tested against a skill-identity label**
> specifically — the evidence base is self-esteem and relationships. Applying it to "programmer identity"
> is **Inference, confidence Moderate.**

**Mitigator with real design significance:** a study of children with negative self-views found that **a
preceding actual success experience mitigates** the self-verification pull toward negative feedback
([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC2980617/)). *Inference:* **sequence may matter more than
content** — experience before assertion. Single study, children. **Confidence: Weak.**

### 8.5 How expertise actually develops

**Deliberate practice (Ericsson 1993)** has four **jointly necessary** criteria, and the first is routinely
deleted in popular retellings: **(1) individualised teacher/coach involvement** who diagnoses weaknesses and
designs the practice; (2) a mental representation of the target performance; (3) **immediate informative
feedback**; (4) repeated, iteratively revised attempts just past the comfort zone. Ericsson's own empirical
base was conservatory students **working under master teachers** — not unsupervised grinding
([Ericsson & Harwell 2019](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2019.02396/full)).

**Contested.** Macnamara, Hambrick & Oswald (2014), 88 studies: deliberate practice explains **games 26%,
music 21%, sports 18%, education 4%, professions <1%** of performance variance
([Psychological Science](https://journals.sagepub.com/doi/abs/10.1177/0956797614535810)). Ericsson's rebuttal
is a **definitional** dispute — he argues they measured "structured practice", violating the
individualised-teacher and immediate-feedback criteria. Measurement method matters: retrospective self-report
yields stronger correlations than practice logs (logs: ~5% variance). A 2019 reanalysis of Ericsson's *own*
1993 violin data found weaker support than commonly cited.

> **The domains closest to Praxis924 — education (4%) and professions (<1%) — are exactly where the effect
> is weakest.** This must never be cited as settled.

**What actually changes, novice → expert** (Strong, replicated, and mutually converging):
- **Chase & Simon (1973) / De Groot:** chess masters reconstruct real positions far better than novices —
  and the advantage **vanishes entirely with random arrangements**. The skill is **domain-specific chunking**,
  not superior memory. De Groot found masters did **not search deeper** — they *recognised* faster.
- **Chi, Feltovich & Glaser (1981):** novices sort physics problems by **surface features** (inclined planes,
  pulleys); experts sort by **deep structure** (the principle required).
- **Fitts & Posner / Anderson's ACT-R:** processing moves from explicit and effortful to compiled and
  automatic, freeing working memory.

*Inference (Strong, three literatures):* expertise is a change in **perception and knowledge organisation**,
not in general reasoning power. What experts "intuit" is what they have learned to *see*.

**Self-regulated learning** (Zimmerman: forethought → performance → self-reflection) is **independently
trainable** — Dignath & Büttner's meta-analysis (357 effect sizes) found **d ≈ 0.69**; higher-education
meta-analyses find **d ≈ 0.49–0.50**. **Confidence: Strong.**

### 8.6 Metacognition — the learner's own signal is unreliable

**Fluency illusions** (Koriat & Bjork; Bjork, Dunlosky & Kornell 2013) — learners mistake **processing
fluency for durable learning**, give **lower** ratings to objectively more effective strategies (retrieval
practice, interleaving, spacing) and **higher** ratings to less effective but fluent-feeling ones (re-reading,
blocked practice). Mechanism: conflating **retrieval strength** (accessible now) with **storage strength**
(durably learned). **Confidence: Strong** — one of the most replicated findings in metacognition.

**Contested — Dunning-Kruger.** The classic scissors chart is substantially a **statistical artefact**:
**autocorrelation** (the same noisy score is used to sort participants and to compute the gap — the pattern
emerges from randomly generated data) plus **regression to the mean**. Continuous individual-differences
methods **shrink the effect sharply**. The weak claim (self-assessment is imperfect) survives; the strong
claim (the incompetent are uniquely overconfident) does not.

**Transfer** (Barnett & Ceci; Detterman): *"reviewers are in almost total agreement that little transfer
occurs"* — and many published far-transfer successes only worked **after explicit prompting to apply** the
principle. Near transfer succeeds far more often. **Confidence: Strong** for the qualitative claim; **Weak**
for any specific effect size.

### 8.7 The guidance hypothesis — the single most uncomfortable finding in this document

**Winstein & Schmidt (1990)**, three experiments varying knowledge-of-results frequency:
- **100% feedback** produced the **best performance during practice**.
- **~50% feedback** produced **equal or better performance on delayed retention** — despite worse practice.

Physical-guidance studies replicate the pattern: **highest guidance → worst retention and worst transfer**,
alongside the best in-practice performance
([Winstein & Schmidt](https://www.krigolsonteaching.com/uploads/4/3/8/4/43848243/reduced_frequency_of_kr_1990_winstein_schmidt.pdf)).

**Mechanism (Schmidt's guidance hypothesis):** frequent external feedback **blocks the information-processing
the learner would otherwise do** — self-generated error estimation, use of inherent proprioceptive feedback —
which is exactly the capacity that must persist once the helper is gone.

**Boundary conditions (honest):** widely but **not universally** replicated; task- and modality-dependent;
at least one study of a novel joint-coordination task found more feedback better. **Confidence: Moderate-to-
Strong**, with real boundary conditions.

> **The implication is structural, not stylistic:** a consistently helpful assistant optimises **in-session
> performance**, which this literature shows is **dissociated from — and can be inversely related to —
> durable independent competence.** Practice-phase performance is the wrong success metric.

**Desirable difficulties** (Bjork) point the same way: spacing (+10–30% retention), retrieval practice
(~+50% in some conditions), interleaving (g = 0.42 across 59 studies), generation (~0.40). **But they
reverse** under **high element interactivity** — when working memory is already saturated, worked examples
beat testing/generation. Combined with the expertise reversal effect, this means **the right amount of
difficulty and support is a moving target, not a setting.**

### 8.8 Identity requires recognition — and that is a problem worth naming

**Carlone & Johnson (2007)**, six-year longitudinal study, propose three necessary components of being "a
science person": **competence**, **performance** (demonstrating it socially), and **recognition** — both
self-recognition *and* recognition by **meaningful others**. Someone can have competence and performance and
still fail to form the identity if recognition is absent
([JRST](https://www.researchgate.net/publication/227730166_Understanding_the_science_experiences_of_women_of_color_Science_identity_as_an_analytic_lens_Journal_of_Research_in_Science_Teaching_448_1187-1218)).

**Directly extended to computing:** the same competence/performance/recognition/belonging structure predicts
persistence and dropout intention in programming education **after controlling for self-efficacy and prior
academic performance** — identity adds explanatory power beyond capability beliefs. **Confidence: Moderate**
(qualitative origin, quantitative extension, on-domain).

Medical education's **"Being, Becoming, Belonging"** work converges: **identity shifts are triggered by
emotional experience and perceived belonging, not by competence acquisition alone.** Learners can be
technically competent and still not identify as a doctor.

**Ibarra's "provisional selves":** identity change proceeds through **observing models → trialling
provisional versions → evaluating against internal standards and external feedback** — an iterative
trial-and-error process **triggered by destabilisation**, not a single conversion moment. Qualitative;
**Confidence: Weak-to-Moderate.**

**Impostor phenomenon.** Prevalence figures range **9%–82%** depending on instrument — a measurement
artefact, not real variability. Gender differences are **contested** (16 of 33 studies found higher in women;
17 found no difference). The **impostor cycle** discounts success as luck/over-preparation, and the same
attributional machinery is available to discount **praise**. **And the most authoritative systematic review
(Bravata et al. 2020) states plainly that no published studies evaluated treatments** — so *any* claim that
reassurance resolves impostor feelings is **unsupported by controlled evidence**. **Confidence: Unknown.**

### 8.9 Becoming unnecessary — what the evidence says about a helper that plans its own exit

**Cognitive apprenticeship** (Collins, Brown & Newman 1989) is explicitly *sequenced*, not a menu:
modelling → coaching → scaffolding **(faded)** → articulation → reflection → **exploration**, where the
teacher's job becomes "pushing students into problem solving on their own" — including **fading in problem
*setting*, not just problem solving** (the learner decides what is worth solving). **Confidence: Weak** as
an integrated model (never tested causally as a package); components independently evidenced.

**Help-seeking** (Nelson-Le Gall): **instrumental/adaptive** help-seeking asks for the minimum needed to
solve it oneself; **executive/expedient** help-seeking asks for the answer. Instrumental correlates with
mastery orientation and higher self-efficacy; executive and **help-avoidance** correlate with performance-
avoidance goals, low self-efficacy, and social-comparison concern.

**Hint abuse in tutoring systems** — the most quantified "support backfires" result available: learners who
game the system (clicking through to bottom-out hints) learn **~two-thirds as much** as matched peers. And
critically: **lesson-design features (confusing hints, tedious steps) explained more variance in gaming than
student traits did** — gaming is substantially a property of badly designed assistance, not bad students
([LearnLab](https://learnlab.org/wiki/index.php?title=Gaming_the_system)). **Confidence: Moderate-to-Strong.**

**Cognitive offloading degrades the internal capacity.** Dahmani & Bohbot (2020): cross-sectional N=50, plus
a **longitudinal N=13 retested after ~3.23 years** — GPS hours accumulated *since* the first test correlated
with **decline** in navigation performance (r = −0.68). The temporal direction is what matters here. Small N;
the calculator/spellcheck analogy is **Inference, not demonstrated**
([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC7156656/)). **Confidence: Moderate.**

**Learned helplessness — the reversal, reported correctly.** Maier & Seligman (2016, *Psychological Review*)
state their original interpretation was **backwards**: *"passivity in response to shock is not learned. It is
the default, unlearned response to prolonged aversive events."* What is **learned is control**, detected via
medial prefrontal cortex, which then inhibits the default passivity
([PubMed](https://pubmed.ncbi.nlm.nih.gov/27337390/)). **The clinical implication the authors themselves
draw: interventions should focus on establishing and detecting control, not on undoing a learned
helplessness.** **Confidence: Strong** (authors' own revision, neuroscience-grounded). **This is still widely
cited in its superseded form.**

**Autonomy support survives withdrawal.** SDT's claim — "behavior change brought about through salient
external controls is less likely to persist following the termination of treatment than change brought about
more autonomously" — has longitudinal support (a two-year follow-up in an obesity intervention; sustained
workplace and arthritis self-management outcomes). **Gap:** the strongest durability evidence is from
**health-behaviour** interventions, not academic instruction; one PE study found autonomy support did **not**
predict class-level intrinsic-motivation development. **Confidence: Moderate**, with a domain caveat.

**Endings are designed.** Psychotherapy's **planned termination** literature treats ending as a structured
phase — reviewing progress, consolidating gains, rehearsing future challenges — and documents that
**abrupt/poor termination is associated with client sadness, self-blame, and perceived therapist failure**.
Two competing frames: termination-as-loss vs termination-as-transformation. **Relapse prevention** (Marlatt
& Gordon) is explicitly built as a *post-treatment* maintenance program and measures success by independent
functioning, not engagement duration. **Confidence: Moderate** (clinical/practitioner literature).

**Internalisation is the convergent endpoint.** Three traditions with no shared lineage arrive at the same
shape: reflection against an **internalised cognitive model** (cognitive apprenticeship), the **internalised
representation of the therapist** that persists after termination (psychodynamic), and the **internal
foundation** phase of self-authorship (Baxter Magolda's 20+ year longitudinal study, analysed N ≈ 35–39,
with self-authorship typically consolidating **in the mid-late 20s and 30s — later than college**).
**Confidence: Moderate** as a convergent pattern; **Unknown** for any quantified mechanism — no large-N study
measures "internalised helper" as a mediator of post-termination durability.

> **Gap, and it is the defining one for this project:** **no study was located that tests a support system
> whose explicit optimisation target is its own diminishing necessity**, with measured before/after
> independent-capability outcomes. Every piece of evidence above studies a *component* in its own tradition.
> This is genuinely unexplored territory — which supports the "category-defining" instinct, and equally
> means **there is no precedent to copy.**

### 8.10 T6 — Recognition requires standing, and Lucy's standing is unestablished

*(A sixth tension, surfaced by this research rather than by review.)*

Identity formation requires **recognition by meaningful others** (§8.8) — it is a named necessary component,
not a nice-to-have. But two findings constrain how that recognition can be delivered:

1. **Assertion backfires.** Self-verification (§8.4) predicts that declaring an identity the learner does not
   hold produces rejection of the label, strongest exactly where the learner's negative self-view is most
   certain.
2. **Recognition needs a recogniser with standing.** Carlone & Johnson specify *meaningful* others; the
   communities-of-practice critique (Davies 2005) adds that novices need **sponsorship from someone with
   standing in the community** to progress.

**So: does an AI mentor have the standing to grant recognition that counts?** No study was found addressing
this. If it does not, recognition must come from elsewhere and Lucy's role is to make the learner *visible*
to a recogniser who has standing — a fundamentally different function from praising them.
**Confidence: Unknown. This is an open constitutional question, not a solved one.**
