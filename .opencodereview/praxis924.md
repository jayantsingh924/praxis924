# Praxis924 house rules for review

These are the conventions of THIS codebase. They exist because an unguided review of
PR #41 produced 216 findings of which 11 were real — and the largest single bucket of
noise was deliberate decisions being reported as defects. Every rule below was written
against a specific false finding.

Report a finding only if you can name the concrete input or sequence that produces the
wrong behaviour. "Consider", "prefer", "for consistency" and "in some environments" are
not findings. When a comment in the code explains why something is the way it is, that
comment is the answer — do not report the thing it explains.

---

## Do NOT report these — they are settled decisions

**Markdown is not an XSS vector here.** `shared/ui/markdown/markdown.tsx` does not enable
`rehype-raw`, so react-markdown escapes HTML instead of rendering it. Never report
rendering lesson/exercise content through it as an injection risk.

**React escapes interpolated values.** Template strings and `{value}` in JSX are text
nodes. Do not report string interpolation into user-visible copy as injection. The only
real injection surface would be `dangerouslySetInnerHTML`, which this codebase does not
use.

**A learner's own data returned to that learner is not a PII leak.** Endpoints resolve
the user from the JWT server-side and scope every query by `user_id`. Showing someone
their own past answer is the product working.

**API response types are a frozen, additive-only contract.** Do not propose narrowing a
boundary type (`state: string`, `confidence: string`) to a union or enum — a future
additive server value must not become a client build failure. `confidence` is a string
enum (`""` | `provisional` | `high`), never a number. There are tests that fail the build
when these payloads change shape.

**There is no i18n layer.** The product is single-locale. Learner-facing copy lives in
`frontend/src/domains/mentor/lib/lucy-voice.ts` and is reviewed as product voice against a frozen Voice
Guide. Never suggest wrapping strings in a translation call, and never suggest rewording
learner-facing copy for tone.

**Long comments are intentional.** Comments here record *why* a decision was made and who
ruled on it. Do not report comment volume, phrasing, or references to rulings/ADRs.

**The copyright header carries the author's email.** It is on every file by policy.

**Tests are deliberately explicit.** They set up database facts directly and assert on
them, because the thing under test is usually a derivation — an abstracted fixture would
hide the facts that drive the assertion. Do not report repeated `db.add`/`db.commit`,
`is True` comparisons, or inline timestamps in tests.

**Fail-open reads are deliberate.** A failed progress/observation/state read must never
block a learner from reading a lesson, and Lucy must answer even when an optional context
block fails to build. `.catch(() => {})` on those paths is the decision, not an oversight.

---

## Architecture facts — check against these before reporting

- **`exercise_attempts.exercise_id` is nullable and `ON DELETE SET NULL` on purpose**
  (ADR 0010). Regeneration must never destroy learner history. Any query over attempts
  must tolerate `exercise_id IS NULL`; an inner join there IS a real finding.
- **Lesson state is DERIVED, never stored.** `lesson_state_service.derive()` is the one
  derivation. A surface that stores or re-derives state client-side IS a real finding.
- **All application LLM calls go through `app.integrations.ai.llm_service`.** This is
  the canonical shared wrapper after the backend modularization; it owns provider
  selection, retries, caching, and failover. LangChain/LangGraph code uses
  `app.integrations.ai.llm_runnable`. Native provider SDKs/classes must not be used by
  callers; CI enforces the LangChain and Google GenAI provider boundaries.
- **Schema changes are hybrid:** `create_all` makes new tables, Alembic alters existing
  ones. A column with a Python-side `default=` but no `server_default=` IS a real finding
  (the two paths build different schemas). An unconditional `op.create_table` in a
  migration IS a real finding.
- **Timestamps are timezone-aware.** `datetime.utcnow()` IS a real finding; use
  `datetime.now(timezone.utc)`.
- **Overlays use the primitives** — `shared/ui/side-panel.tsx`, `ui/modal.tsx`,
  `ui/focus-layer.tsx`. A hand-rolled `fixed inset-0` overlay IS a real finding.
- **A scrolling flex child needs `min-h-0`.** Its absence in a `flex-col` container with
  a sticky footer IS a real finding.

---

## DO hunt for these — this is where real defects have been found

- **Side effects inside a React state updater.** An updater may run more than once;
  anything that fires a dialog, a request, or a latch from inside one is a bug. Latches
  read from a closure inside an updater are stale.
- **`aria-modal` / `role="dialog"` without focus management** — no initial focus, no Tab
  trap, no focus restore.
- **Races between a write and the read that depends on it** — a UI advancing before the
  POST that justifies it has resolved.
- **Dead code:** a function or parameter with no callers, especially one that survived a
  refactor and still reads like a live path.
- **State initialised once from a prop that arrives late,** with no effect to pick up the
  later value.
- **Effects that leave stale data on screen** when their key changes, and unguarded
  `setState` after an out-of-order response resolves.
- **Missing `type="button"`** on a control that could end up inside a form.
- **N+1 database access on a request path**, and per-item queries inside a loop.

Severity should reflect the blast radius of the concrete failure you named. Do not label
something `critical` unless you have traced the input that reaches it.
