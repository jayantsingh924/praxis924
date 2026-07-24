# Spec 6 — Justification Object

> **Status:** ✅ **locked (2026-07-24)** · **Freeze-sensitivity:** Low (data contract over Specs 3–5) ·
> **Depends on:** [Spec 3](03-assertion-policy.md) (Assertion), [Spec 4](04-diagnosis-engine.md)
> (Diagnosis), [Spec 5](05-action-planner.md) (recommendation + prediction) · **Implements:** Constitution
> **Article VI — Explainability** (D31–D37, D33's core).

## 1. Purpose

Every claim, diagnosis, and recommendation the engine already produces **carries its own justification**
(Spec 3 INV-20, Spec 4 INV-26, Spec 5 INV-34). Spec 6 defines the **single container** that holds it and
the **renderings** drawn from it. It is small by design — it invents nothing; it *standardizes* what the
upstream specs already emit, so D31 ("a decision doesn't exist until it can be justified") is one shape,
not five.

This is the spec that turns the honest engine into an **auditable** one — and makes Spec 3/5 learner-facing.

## 2. The object (D33 — one object, many renderings)

```
JustificationObject {
  subject            # skill_id | recommendation_id
  claim_or_action    # "Functions is a weak spot" | "review Functions, then 2 exercises"
  evidence           # FACTS: which attempts, when (from Spec 2/3 evidence_summary)
  diagnosis          # WHY: the primary cause (from Spec 4)
  expected_outcome   # PREDICTION (D17) — typed distinctly from evidence (D37)
  certainty          # how sure the system is (D6)
  alternatives       # what the planner considered and rejected, and why (dev/analytics only by default)
  rung               # D6 — governs what may be shown to the learner
  engine_version / rule_version   # D11
}
```
`evidence` (facts) and `expected_outcome` (prediction) are **distinct field types** so no rendering can
blur them (D37).

## 3. Renderings (all from the one object; they can never disagree — D33)

| Audience | Shape | Rules |
|---|---|---|
| **learner** | default = **one human sentence**, drill-down = evidence trail | progressive (D32); order **evidence → diagnosis → action** (D36); matches the question, not the system's knowledge (P6); a prediction appears **only at the Firm rung** (D17/D6); `alternatives` hidden by default |
| **developer** | the full audit trace | the reproducible view (D10) — same object, technical framing |
| **analytics** | structured record | for Spec 8 / Measure |

**D34 boundary:** the object's fields are **engine-derived**. Spec 9 (Lucy) *phrases* the learner
rendering into natural language and tone — it **adds no new facts and invents no reasons.** Spec 6 hands
Lucy the reason + evidence; Lucy wraps it in voice.

## 4. Invariants

| # | Invariant | From |
|---|---|---|
| INV-37 | **One object, multiple renderings that never disagree** — all views derive from the same object. | D33 |
| INV-38 | **`evidence` (facts) and `expected_outcome` (prediction) are distinctly typed** — no rendering may present a prediction as a fact. | D37 |
| INV-39 | The learner rendering follows **evidence → diagnosis → action** (never leads with the verdict). | D36 |
| INV-40 | A rendering **adds no fact absent from the object** (Lucy phrases, never invents — D34); the reason is engine-derived. | D34 |
| INV-41 | The learner rendering is **progressive** (one-line default + drill-down) and shows a prediction **only at the Firm rung**. | D32, D17, D6 |
| INV-42 | **No learner-facing claim/recommendation exists without a JustificationObject** — the object is the precondition, not an afterthought. | D31 |
| INV-43 | **JustificationObjects are immutable** — one generated for a recommendation never mutates. A state change or replay yields a *new* recommendation + a *new* object; the old is preserved for audit. (Same discipline as raw attempts, INV-15.) | D10, D11 |

## 5. Public interfaces

```
build_justification(assertion | diagnosis | recommendation) -> JustificationObject
render(object, audience, depth=default) -> Rendering          # learner rendering is phrased by Spec 9
```
Read-only; owns no learner data. Consumers: **Spec 9** (Lucy phrases the learner rendering),
**Spec 8** (analytics rendering), the admin/debug surface (developer rendering).

## 6. Dependencies & ADR links

- **Spec 3/4/5** produce the fields; Spec 6 standardizes the container.
- Feeds **Spec 9** (Lucy), **Spec 8** (Measure).
- **ADR-D (extended) — JustificationObject schema** as the core explainability contract (D33).

## 7. Freeze sensitivity — **Low**

Pure data contract over Specs 3–5; no content-hierarchy coupling of its own. Finalizable now.

## 8. Testable acceptance criteria

| AC | Asserts | Guards |
|---|---|---|
| AC-1 | learner / developer / analytics renderings of one object are mutually consistent (no contradiction) | INV-37 |
| AC-2 | A prediction is typed as prediction in every rendering; never shown as a fact | INV-38 |
| AC-3 | The learner rendering orders evidence → diagnosis → action, never verdict-first | INV-39 |
| AC-4 | A rendering contains no fact absent from the object (fuzz test on fields) | INV-40 (D34) |
| AC-5 | Below the Firm rung, the learner rendering omits the prediction; default depth is one sentence | INV-41 |
| AC-6 | Producing a learner-facing recommendation without a JustificationObject raises | INV-42 (D31) |
| AC-7 | Mutating a persisted JustificationObject is rejected; a changed input yields a new object, old preserved | INV-43 |

---

**Reconciliation summary:** standardizes what Specs 3–5 already emit into one auditable object with
consistent renderings (D33), fact/prediction separation (D37), causal-order + progressive learner view
(D36/D32), engine-derived reasons Lucy only phrases (D34), and the no-justification-no-claim precondition
(D31). Small, integrative, no new algorithms — exactly as expected.
