# OpenSpec — A Beginner's Guide (Praxis924)

> **Read this if:** you've heard "we use OpenSpec" or seen the `openspec/` folder and the
> `/opsx:*` commands, and you want to actually understand what they are and how to use them.
> No prior knowledge assumed.

---

## 1. The one-sentence idea

**OpenSpec makes you agree on *what* to build (and write it down) *before* you write the code.**

That's it. Everything else is machinery to support that one habit.

Without a process like this, a feature lives only in someone's head and in the code. Six months
later nobody remembers *why* it behaves the way it does, or what was deliberately left out.
OpenSpec forces the "what" and "why" into plain-English files that live in the repo next to the
code, get reviewed, and stay as a permanent record.

---

## 2. Two things you must not confuse: **specs** vs **changes**

This is the single most important distinction. OpenSpec has two kinds of documents:

| | **Specs** (`openspec/specs/`) | **Changes** (`openspec/changes/`) |
| --- | --- | --- |
| Question it answers | "How does the system behave **right now**?" | "What are we **about to** change?" |
| Analogy | The law currently on the books | A bill being debated |
| Lifespan | Permanent, always current | Temporary — deleted/archived once landed |
| Who edits it | Only via the sync step (see below) | You, while proposing/building |

A **change** is a *proposal*. When the work is done, its contents get folded into the **specs**
(the permanent truth), and the change folder is filed away into `archive/`. The specs are the
long-term memory; changes are the short-term working area.

> ⚠️ **You almost never hand-edit files in `openspec/specs/`.** The specs get updated *from* a
> change during the **sync** step. Editing specs directly bypasses the whole point (review +
> traceability). The exception: fixing an obvious typo.

---

## 3. The vocabulary (the 6 words you'll keep seeing)

- **Capability** — a slice of behavior the system provides, e.g. `chat`, `progress`,
  `lucy-safety-logging`. Each capability has *one* spec file: `openspec/specs/<capability>/spec.md`.
- **Requirement** — a single rule the system must obey. Written with the word **SHALL**
  ("The system SHALL run a safety check before returning a reply").
- **Scenario** — a concrete example of a requirement in action, written as
  **GIVEN / WHEN / THEN**. Scenarios are how you'd *test* the requirement.
- **Delta spec** — the "diff" for a capability that lives *inside a change*. It says what's being
  **ADDED / MODIFIED / REMOVED / RENAMED** in that capability. (Detailed in §6.)
- **Artifact** — one of the four files that make up a change: `proposal.md`, `design.md`,
  `tasks.md`, and the delta specs under `specs/`.
- **Schema** — the workflow flavor. This repo uses `spec-driven` (set in `openspec/config.yaml`).

---

## 4. How it's wired in *this* repo

```
openspec/
  config.yaml                     # schema: spec-driven  +  project context shown to the AI
  specs/                          # ← SOURCE OF TRUTH: current behavior, one folder per capability
    chat/spec.md
    lucy-personality/spec.md
    lucy-safety-logging/spec.md
    progress/spec.md
    ... (~19 capabilities)
  changes/                        # ← active proposals, one folder per change
    add-lesson-engagement-features/
      proposal.md                 #   WHY + WHAT (the pitch)
      design.md                   #   HOW (technical approach, trade-offs)
      tasks.md                    #   the checklist you tick off while building
      specs/                      #   delta specs (the diff to the capabilities)
        <capability>/spec.md
    archive/                      # ← landed changes, frozen, prefixed with the date
      2026-07-12-add-lucy-ai-teacher/
```

Two ways to drive it — they do the same things:

- **CLI** (`openspec …` in a terminal) — read-only inspection + validation + archive.
- **Chat** (`/opsx:…` in Claude) — the AI-assisted workflow that *writes* the artifacts for you.

> One repo-specific caveat, straight from `config.yaml`: the specs under `openspec/specs/` were
> **backfilled** to document features that shipped *before* OpenSpec was adopted. So a spec
> existing doesn't mean it went through a formal proposal. For **new** work, always use the full
> propose → apply → archive flow.

---

## 5. The lifecycle (the loop you'll actually run)

```
   ┌── explore ──┐
   │  (optional) │
   └──────┬──────┘
          ▼
      propose  ──►  apply  ──►  sync  ──►  archive
     (write the    (build it,   (fold delta   (file the
      proposal +    tick off     specs into    change into
      design +      tasks.md)    specs/)       archive/)
      tasks +
      delta specs)
```

| Step | Chat command | CLI command | What happens |
| --- | --- | --- | --- |
| **Explore** (optional) | `/opsx:explore` | — | Think a problem through *before* committing to a proposal. A brainstorming partner, produces no files. |
| **Propose** | `/opsx:propose "<idea>"` | — | Creates `changes/<name>/` with proposal, design, tasks, and delta specs in one shot. |
| **Apply** | `/opsx:apply` | — | Implements the tasks in `tasks.md`, ticking `- [ ]` → `- [x]` as it goes. |
| **Sync** | `/opsx:sync` | — | Merges the change's delta specs **into** `openspec/specs/` (updates the permanent truth). |
| **Archive** | `/opsx:archive` | `openspec archive <name>` | Moves the finished change to `changes/archive/YYYY-MM-DD-<name>/`. |
| **Inspect** | — | `openspec list` / `openspec view` | See active changes + task progress. |
| **Validate** | — | `openspec validate <name>` | Check a change (or `--type spec` a spec) is well-formed. |
| **Show** | — | `openspec show <name>` | Print a change's contents. |

**Sync vs archive — a subtlety worth internalizing:** you *can* sync (update the specs) while a
change is still active, then keep tweaking. **Archive is the "locked in, we're truly done"
signal** — once archived, the change is frozen. So the safe order is: finish building → sync →
**manually verify in the running app** → *then* archive. If verification turns up a small bug, it's
much easier to fix while the change is still active. (This is exactly the order we followed for the
Lucy change — see §7.)

---

## 6. Reading & writing a delta spec

A delta spec is the diff to a capability, and it uses exactly four section headers. Only include
the ones you need:

```markdown
## ADDED Requirements
### Requirement: <name>
The system SHALL <do something new>.

#### Scenario: <short label>
- **GIVEN** <starting state>
- **WHEN** <the trigger>
- **THEN** <the expected outcome>

## MODIFIED Requirements
### Requirement: <existing name>
<the full, updated requirement — you restate it, not just the changed line>

## REMOVED Requirements
### Requirement: <name to delete>

## RENAMED Requirements
- FROM: `### Requirement: <old name>`
- TO: `### Requirement: <new name>`
```

Rules of thumb:

- **Every requirement needs at least one scenario.** `openspec validate` will fail otherwise.
- Use **SHALL** for requirements (it's the formal "this is mandatory" word).
- Scenarios are **GIVEN / WHEN / THEN**, bolded exactly like above.
- When **syncing**, the delta is applied *intelligently* to the main spec: an ADDED requirement is
  inserted, a MODIFIED one replaces its old version, etc. The main spec then reads as a clean,
  current description with no "ADDED/MODIFIED" headers — those headers only live in the change.

---

## 7. A real worked example: the Lucy AI Teacher change

This change (`add-lucy-ai-teacher`, archived `2026-07-12`) is a good one to learn from because it
touched five capabilities. Here's the whole arc:

1. **Proposed** — a `changes/add-lucy-ai-teacher/` folder was created with `proposal.md` (why: give
   learners an AI teacher, "Lucy"), `design.md` (how: reuse the failover LLM path, a keyword safety
   guardrail rather than a second ML model, etc.), `tasks.md` (51 tasks), and **5 delta specs**:
   `chat`, `lucy-personality`, `lucy-error-correction`, `lucy-safety-logging`, `lucy-data-rights`.

2. **Applied** — the code was written, checking off all 51 tasks in `tasks.md`.

3. **A bug found during manual testing** — Lucy's safety guardrail used *one* fallback message for
   *everything*. So a learner typing "just give me the answer" got a crisis-line
   response ("please reach out to a crisis line…") — jarring and wrong. Because the change was still
   **active** (not archived), this was cheap to fix: the guardrail was split into categories
   (`classify_safety` → self-harm/harassment vs. cheat-request), each with its own fallback.

4. **Delta spec updated to match the fix** — the `lucy-safety-logging` delta spec's requirement was
   reworded from "a safe fallback response" to "a fallback **appropriate to the category**, with
   crisis-support language reserved for self-harm/harassment only." **Keeping the spec honest about
   what the code actually does is the whole point.**

5. **Synced** — `/opsx:sync` folded all 5 delta specs into `openspec/specs/` (creating
   `specs/lucy-safety-logging/spec.md` and `specs/lucy-data-rights/spec.md`, which are now the
   permanent record).

6. **Verified in the browser, then archived** — only after a human confirmed it worked was
   `openspec archive` run, moving the folder to
   `changes/archive/2026-07-12-add-lucy-ai-teacher/`.

The lesson: **the spec, the code, and reality all ended up saying the same thing** — and the order
(sync → verify → archive) meant the bug got caught while it was still easy to fix.

---

## 8. Cheat sheet

```bash
openspec list                      # active changes + task progress
openspec view                      # dashboard
openspec show <change>             # print a change
openspec status --change <name> --json   # machine-readable artifact/task status
openspec validate <change>         # is this change well-formed?
openspec validate <cap> --type spec       # is this main spec well-formed?
openspec archive <change>          # file a finished change away
```

```
/opsx:explore                      # think it through (no files)
/opsx:propose "<idea>"             # draft proposal + design + tasks + delta specs
/opsx:apply                        # implement the tasks
/opsx:sync                         # merge delta specs into openspec/specs/
/opsx:archive                      # archive the finished change
```

---

## 9. Gotchas & FAQ

- **"Do I edit `specs/` or `changes/`?"** — You *build* in a change (`changes/<name>/`). The
  `specs/` folder only changes via **sync**. Never hand-edit `specs/` for feature work.
- **"Validation failed with 'requirement has no scenario'."** — Every `### Requirement:` needs at
  least one `#### Scenario:` under it. Add one.
- **"Should I sync or archive first?"** — Sync, then **verify in the running app**, then archive.
  Archive = frozen; don't archive until you're sure.
- **"A spec exists but I never saw a proposal for it."** — Likely a *backfilled* spec (documented
  after the fact — see the note in `config.yaml`). Only *new* work is required to go through the
  full flow.
- **"CLI vs `/opsx`?"** — Use `/opsx:*` in chat to *write* artifacts (AI-assisted). Use the
  `openspec` CLI in a terminal to *inspect, validate, and archive*.
- **Where do finished, human-facing docs go?** — Not here. `openspec/` is the *workflow* for
  landing a change. Long-term reference docs (architecture, features, ops) live in `docs/` — see
  [docs/README.md](README.md). A change often *results in* an update to a `docs/` file.

---

## 10. Where to go next

- **`CLAUDE.md`** → the "Spec-driven changes (OpenSpec)" section is the authoritative, terse
  version of this guide.
- **`openspec/config.yaml`** → the project context the AI sees when drafting artifacts, and the
  place to add per-artifact rules (e.g. "keep proposals under 500 words").
- **`openspec/changes/archive/2026-07-12-add-lucy-ai-teacher/`** → a complete, real change to read
  end-to-end (proposal → design → tasks → 5 delta specs).
- **Official OpenSpec docs** → for the tool itself, beyond how this repo uses it.
