# Product Walkthrough — Completion State Machine (Step 1) · 2026-07-31

**Gate:** owner's Product Walkthrough Gate — *"treat this as a product review, not an
engineering review; if anything feels confusing, inconsistent, emotionally flat, or
breaks continuity, fix Step 1 first."*
**Method:** scenarios A–E walked as real learners against the running stack (fresh
accounts, real HTTP, no mocks), plus a vocabulary audit across every surface that names
a lesson's state.
**Result:** **2 defects found → both FIXED in Step 1** (not deferred). All scenarios
re-run green afterwards. Emotional/journey gaps found are logged, not silently fixed —
they belong to later steps the owner already ordered.

---

## Scenarios

| # | Scenario | Result |
|---|---|---|
| **A** | Happy path: unread → reading → finish reading → quiz (1 wrong) → review → practice → dashboard | ✅ 10/10 — ladder advanced correctly at every rung; summary, bulk endpoint, Lucy context and resume all agreed |
| **B** | Interrupted: reading → browser closed → returns later | ✅ state survives (`reading`). ⚠️ *presented* as plain "Reading" — the derived `interrupted` hint ("let's continue where we paused") is contract Amendment 2 future work, not built |
| **C** | Partial quiz: 2 of 10 answered → refresh → continue | ✅ **work preserved** (`2/10` before and after). This is the audit's C1 symptom already healed: the bar reads server facts, not session state |
| **D** | Practice first, then back to the lesson | 🔴 **DEFECT W1 — found & fixed** (below) |
| **E** | Logout → login again (fresh session) | ✅ `reviewed`, `10/10` — nothing lives in the client, so cross-device/session is structural |
| extra | Quiz with zero wrong answers | ✅ auto-`reviewed` — nothing to review never blocks the ladder (OQ-1 honoured, no dead end) |

---

## Defect W1 — the aggregate bridge fed itself back into the derivation 🔴 FIXED

**Symptom (walkthrough D):** a learner who did the quiz *without ever pressing "Finish
Reading"* came back with `reading_finished = true`. The system claimed an act the
learner never performed.

**Root cause:** `derive()` read `reading_finished = reading_finished_at OR completed`
as a D7 legacy allowance. But `sync_legacy_completed` (the aggregate bridge added the
same day) *writes* `completed` as soon as the quiz gate is earned — so the bridge's
output became a derivation input, and reading was **inferred from quiz completion**.
That breaks the contract's hardest rule: reading is TOLD, never inferred (C5/D4).

**Fix:** `reading_finished` is now a pure act (`reading_finished_at` only). The legacy
`completed` column may satisfy the **quiz gate** — never the reading act — so
pre-machine learners still never regress (protected even if a regeneration orphaned
their attempts, ADR 0010). Pinned by
`test_reading_finished_is_never_inferred_from_completion`.

**Product follow-through:** the lesson viewer now shows the finish-reading control
**only while the learner is actually reading** — once the quiz gate is earned, the
lesson stops asking for an act that is no longer the meaningful next step.

## Defect W2 — five vocabularies for one state 🔴 FIXED

The owner's rule: *one state, one word, everywhere.* The audit found otherwise:

| Surface | Said before | Says now |
|---|---|---|
| Dashboard Continue chip | *Not started* ✅ (canonical) | unchanged |
| Practice workspace header | **"Complete"** | canonical label (`Quiz done` / `Reviewed` / …) |
| Practice workspace actions | **"Completed"** (different word, same screen!) | canonical label |
| Browse / path page | **"DONE"** | **"Quiz done"** |
| /progress caption | **"lessons mastered"** ← overclaim the contract retired (D3) | **"lessons with the quiz done"** |
| Learning map | evidence words (`needs work`, `strong`) — a *different vocabulary on purpose* | unchanged (skill evidence ≠ lesson state) |

All lesson-state words now come from the single home `LESSON_STATE_LABELS`; no screen
invents a synonym. The `/progress` fix also closes the audit's H1 honesty finding.

---

## Not fixed here (deliberately — later steps the owner already ordered)

- **No finish moment after the quiz** — earning `quiz_done` still flips a pill rather
  than being an event with a handoff. This is the emotional audit's headline gap and is
  **Step 3 (Lesson Finish Experience)**, not a Step-1 defect.
- **`interrupted` presentation** (scenario B) — derived hint recorded in Amendment 2;
  wants the Step-3 language pass to land with it.
- **Dashboard says three things at once** — Today's Plan (planner), Mentor Notes
  (engine) and the week card can name different skills with two "Practice it now" CTAs.
  Journey audit H2/D6; **Step 5 (Dashboard IA)**.
- **Browse/path page** still reads the legacy aggregate for its checkmark (word is now
  canonical, the source is not). It is outside the owner's six surfaces; fold it into a
  later migration rather than widening Step 1.

## Verdict

Architecture and journey both hold under interruption, refresh, re-login and
out-of-order use; the two defects the walkthrough exposed are fixed and pinned by
tests (11 green). **Step 1 is ready for the owner's own localhost walkthrough.**
Step 2 (Attempts Read Path) remains unstarted by rule.
