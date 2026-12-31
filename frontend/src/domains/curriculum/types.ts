/*
 * Praxis924 — curriculum domain models: technologies, domains, frameworks, lessons,
 * exercises, research/generation runs, reviews and content sync. Mirrors the
 * backend's curriculum schemas. Shared by the admin console and learner surfaces.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */

/** One entry in a lesson's version history: what the lesson looked like immediately
 * BEFORE an AI action overwrote it. The list carries counts only — a payload is fetched
 * per revision, so opening History never ships four sections per row. */
export interface LessonRevision {
  id: string
  revision_number: number
  reason: string
  note?: string | null
  /** True = proposed AI content that has never been live (a draft an author may
   * publish or discard). False = history: this content WAS live at some point. */
  is_draft?: boolean
  lesson_status?: string | null
  section_count: number
  exercise_count: number
  content_chars: number
  created_at?: string | null
}

export interface LessonRevisionDetail extends LessonRevision {
  sections: { section_type: string; content?: string | null; score?: number | null; order_index?: number }[]
  exercises: { slot_key?: string | null; question?: string | null }[]
}

export interface Technology {
  id: string
  name: string
  slug: string
  description?: string | null
  icon?: string | null
  order_index: number
  is_active: boolean
  created_at: string
  // Only the admin LIST route computes these (one grouped query for the whole list);
  // single-technology reads leave them undefined — treat undefined as "unknown", not 0.
  path_count?: number | null
  lesson_count?: number | null
  /** Has content but no planned structure yet (one path, or all in the default "Core"). */
  needs_roadmap?: boolean | null
  /** Learner list only: published, live lessons under this technology (D10). */
  published_lesson_count?: number | null
}

// One of DOMAIN_KINDS (backend `models/content.py`) — a validated string, not a PG enum.
export type DomainKind = "core" | "specialization" | "framework" | "library" | "tool"

// The Domain level between Technology and Framework (V2, ADR-0011).
// Self-referencing tree: `parent_domain_id === null` means a top-level domain.
// `technology_id` is denormalized on every node and is safe to rely on — a domain
// never changes technology. Business identity is the slug path, never the UUID.
export interface Domain {
  id: string
  technology_id: string
  parent_domain_id: string | null
  name: string
  slug: string
  kind: DomainKind
  description?: string | null
  icon?: string | null
  order_index: number
  is_active: boolean
  created_at: string
}

// A Domain with its children resolved, for the admin tree view.
// A domain is a *branch* or a *leaf*, never both (backend D9): a domain that holds
// learning paths cannot take sub-domains, and vice versa. `depth` is 0-based.
export interface DomainNode extends Domain {
  children: DomainNode[]
  depth: number
}

/**
 * Rebuild the domain tree from the flat `/domains/all` response.
 *
 * The backend returns every domain of a technology flat, so the client assembles
 * the tree. Siblings are ordered by `order_index` then `name`, matching the
 * reorder endpoint's contract. Orphans (a parent missing from the payload) are
 * promoted to top level rather than silently dropped — losing a subtree would
 * hide content from admins with no visible error.
 */
export function buildDomainTree(domains: Domain[]): DomainNode[] {
  const byId = new Map<string, DomainNode>()
  const nodes: DomainNode[] = domains.map((d) => ({ ...d, children: [], depth: 0 }))
  for (const n of nodes) byId.set(n.id, n)

  const roots: DomainNode[] = []
  for (const node of nodes) {
    const parent = node.parent_domain_id ? byId.get(node.parent_domain_id) : undefined
    if (parent) parent.children.push(node)
    else roots.push(node)
  }

  const sortSiblings = (nodes: DomainNode[], depth: number) => {
    nodes.sort((a, b) => a.order_index - b.order_index || a.name.localeCompare(b.name))
    for (const n of nodes) {
      n.depth = depth
      sortSiblings(n.children, depth + 1)
    }
  }
  sortSiblings(roots, 0)
  return roots
}

/** Ancestor chain for a domain, root-first — the basis of breadcrumbs (C5). */
export function domainPath(domains: Domain[], domainId: string): Domain[] {
  const byId = new Map(domains.map((d) => [d.id, d]))
  const path: Domain[] = []
  const seen = new Set<string>()
  let cur = byId.get(domainId)
  while (cur && !seen.has(cur.id)) {
    seen.add(cur.id)          // cycles are impossible per the backend, but never hang the UI on bad data
    path.unshift(cur)
    cur = cur.parent_domain_id ? byId.get(cur.parent_domain_id) : undefined
  }
  return path
}

// Represents a Learning Path under a Domain.
// NB `technology_id` is NOT a column any more — the contract migration dropped it.
// It is a *derived* field the backend populates via `FrameworkOut.from_framework()`,
// alongside `domain_name` / `technology_name`. Treat all three as possibly absent and
// prefer `domain_id` for anything structural.
export interface Framework {
  id: string
  domain_id: string | null
  technology_id?: string | null
  domain_name?: string | null
  technology_name?: string | null
  name: string
  slug: string
  description?: string | null
  learning_outcome?: string | null
  order_index: number
  is_active: boolean
  created_at: string
  learning_level: "Foundation" | "Intermediate" | "Professional"
  display_order: number
  difficulty?: "Beginner" | "Intermediate" | "Advanced" | null
  path_type?: "core_language" | "framework" | "library" | "tool" | "platform" | "certification" | null
  estimated_duration?: string | null
  icon?: string | null
}

// AI-drafted (not yet persisted) Learning Path metadata — same shape as the
// editable Framework fields, without id/slug/technology_id/created_at.
export interface FrameworkMetadataDraft {
  name?: string | null
  description?: string | null
  learning_outcome?: string | null
  estimated_duration?: string | null
  difficulty?: "Beginner" | "Intermediate" | "Advanced" | null
  path_type?: "core_language" | "framework" | "library" | "tool" | "platform" | "certification" | null
  icon?: string | null
  display_order?: number | null
}

export interface CurriculumPathDraft extends FrameworkMetadataDraft {
  learning_level?: "Foundation" | "Intermediate" | "Professional" | null
}

export interface CurriculumDraftResponse {
  paths: CurriculumPathDraft[]
}

// ---------------- Curriculum Planner ----------------
// The planner PROPOSES a Technology -> Domain -> Learning Path structure. Planning
// and applying are separate calls because nothing may be created until the author
// approves — that separation lives in the API, not just in the wording on screen.

export interface PlannedPath extends CurriculumPathDraft {
  name?: string | null
  /** Automated review finding — e.g. a title that reads as a lesson, not a path. */
  review_flag?: string | null
  /** Set when this IS a path the technology already has: apply moves it, never duplicates it. */
  existing_id?: string | null
  lesson_count?: number
  /** The domain the existing path sits in today. */
  current_domain?: string | null
}

export interface PlannedDomain {
  name: string
  kind: DomainKind | string
  description?: string | null
  /** Why the planner thinks this is a distinct knowledge area — shown for review. */
  rationale?: string | null
  /** True when it matches a domain the technology already has, so apply reuses it. */
  existing: boolean
  display_order?: number | null
  paths: PlannedPath[]
}

export interface CurriculumPlan {
  technology: string
  domains: PlannedDomain[]
  /** Identifies the stored run, so approval can be recorded against its proposal. */
  run_id: string
  planner_version: string
  /** Domains the technology already has — shown so reuse is visible before planning. */
  existing_domains: string[]
  /** Paths the technology already has; every one appears somewhere in `domains`. */
  existing_paths?: { name: string; domain: string; lesson_count: number }[]
}

export interface ApplyPlanResult {
  domains_created: number
  domains_reused: number
  paths_created: number
  paths_moved?: number
  paths_kept?: number
  domains_removed?: number
  skipped: string[]
}

// ---------------- Lesson Planner (per Learning Path) ----------------
export interface PlannedLesson {
  title: string
  topic?: string | null
  level: "basic" | "intermediate" | "advanced"
  objective?: string | null
  review_flag?: string | null
}

export interface LessonPlan {
  path: string
  domain?: string | null
  lessons: PlannedLesson[]
  /** Reported after generation, never requested from the model. */
  count_warning?: string | null
}

export interface ApplyLessonPlanResult {
  lessons_created: number
  skipped: string[]
}

export type ContentStatus = "draft" | "optimized" | "published"
export type LessonLevel = "basic" | "intermediate" | "advanced"
export type GenerationStatus = "pending" | "generating" | "generated" | "failed"
export type SectionType =
  | "main_explanation"
  | "practical_explanation"
  | "key_principles"
  | "summary"
export type ExerciseType = "mcq" | "fill_blank" | "calculation"

/**
 * A lesson in the flat, cross-framework admin list (`GET /admin/content`).
 *
 * Separate from `ContentSummary` because that one is per-framework, where the path
 * is already known from context. This carries the path with it, and all three path
 * fields are nullable: the endpoint LEFT JOINs framework → domain → technology so a
 * lesson mid-migration still appears in the inventory instead of vanishing from it.
 */
export interface ContentListItem {
  id: string
  title: string
  slug: string
  level: LessonLevel
  status: ContentStatus
  generation_status: GenerationStatus
  framework_id: string | null
  framework_name: string | null
  technology_name: string | null
  technology_slug: string | null
  updated_at: string
}

export interface ContentListResponse {
  items: ContentListItem[]
  total: number
  /** Drives the filter-tab counts; keyed by GenerationStatus. */
  counts_by_generation_status: Record<string, number>
}

export interface ContentListParams {
  q?: string
  generation_status?: GenerationStatus
  status?: ContentStatus
  limit?: number
  offset?: number
}

export interface ContentSummary {
  id: string
  framework_id: string
  title: string
  slug: string
  topic?: string | null
  level: LessonLevel
  summary?: string | null
  status: ContentStatus
  generation_status: GenerationStatus
  version: number
  order_index: number
  created_at: string
  updated_at: string
  // Bulk-computed backend-side (never a per-lesson query) — mirrors LessonProvenance's
  // `mode`/`draft_pending` at list scale. `research_grounded` describes the LIVE lesson's own
  // citations only, same rule as provenance's `mode`; `has_draft` is independent of it.
  research_grounded?: boolean
  has_draft?: boolean
}

export interface ContentItem extends ContentSummary {
  content_format: string
  raw_content?: string | null
  optimized_content?: string | null
  generation_error?: string | null
  created_by?: string | null
}

export interface LessonSection {
  id: string
  section_type: SectionType
  content?: string | null
  score?: number | null
  rounds: number
  order_index: number
  /** Learner payload only: the headings that can be explained another way. `end_line` is the
   *  block's last line in `content`, counted from 1. */
  explain_blocks?: { id: string; end_line: number }[]
}

// ---------------- Learner-language translation workflow (Phase 3) ----------------
export interface TranslationSectionReview {
  section_id: string
  section_type: SectionType
  english_content?: string | null
  translation_id?: string | null
  content?: string | null           // null = no draft/published row yet
  status?: "draft" | "published" | null
  source_version?: number | null
  stale: boolean
}

export interface TranslationExerciseReview {
  exercise_id: string
  english_question: string
  english_options: string[]
  translation_id?: string | null
  question?: string | null
  options?: string[] | null
  solution?: string | null
  status?: "draft" | "published" | null
  source_version?: number | null
  stale: boolean
}

export interface TranslationReview {
  language: string
  lesson_version: number
  sections: TranslationSectionReview[]
  exercises: TranslationExerciseReview[]
}

export interface TranslationGenerateResult {
  translated_sections: number
  translated_exercises: number
  failed: string[]
}

export interface TranslationPublishResult {
  published_sections: number
  published_exercises: number
  blocked_sections: string[]
  blocked_exercises: string[]
}

export interface Exercise {
  id: string
  exercise_type: ExerciseType
  question: string
  options?: string[] | null
  answer?: string | null
  solution?: string | null
  order_index: number
  /** Learner-language feature (Phase 2 finding): the index into `options` that is
   *  correct, computed server-side from the CANONICAL English text before any
   *  translation overlay. Grade MCQs by this, not by comparing the picked option's
   *  (possibly localized) text against `answer` — that comparison breaks the moment
   *  `options` is displayed in a different language than `answer`. Falls back to
   *  text comparison when null (no options, or a malformed admin-authored row). */
  correct_option_index?: number | null
  /** Which version of the question this is; goes back with the answer. */
  content_version?: string | null
}

export type CitationMethod = "vector" | "keyword" | "fallback"

export interface Citation {
  id: string
  source_name?: string | null
  snippet: string
  score?: number | null          // cosine similarity 0..1 (vector search); null otherwise
  method: CitationMethod | string
  order_index: number
}

/** A data source this lesson's citations actually point at. */
export interface LessonGroundingPack {
  id?: string | null
  name?: string | null
  kind?: string | null              // "upload" | "research"
  pinned_version?: string | null
  license?: string | null
  trust_tier?: number | null
  status?: string | null
  source_url?: string | null
  chunk_count?: number | null
  // A lesson can carry research citations while the pack is NOW disabled or stale — that
  // means the next run will ground differently from this one, which is worth showing.
  is_disabled?: boolean | null
  is_stale?: boolean | null
  citation_count: number
}

/**
 * How a lesson's current content was grounded. `mode` is decided by the lesson's OWN
 * citations, not by whether its framework owns a pack — a ready pack can exist and still
 * not have grounded this lesson (generated before the pack, or research was off then).
 */
export interface LessonProvenance {
  lesson_id: string
  mode: "research" | "standard" | string
  // G7: on a PUBLISHED lesson, generation proposes into an unpublished draft instead of
  // writing citations live, so `mode` above legitimately stays "standard" (it describes the
  // LIVE content only) while a research-grounded draft is waiting for a human to publish it.
  // These three fields describe that PENDING PROPOSAL — never the live content, never an
  // input to `mode` — and exist specifically so a completed research run doesn't read as
  // "did nothing" just because nobody has reviewed and published the draft yet.
  draft_pending: boolean
  draft_citation_count: number
  draft_research_citation_count: number
  /** The RESOLVED platform state — context only, never an input to `mode`. A lesson stays
   *  `mode: "research"` after an admin turns research off: provenance describes how content was
   *  made, not current configuration. */
  research_enabled: boolean
  research_reason?: string | null
  research_kill_switch?: boolean
  citation_total: number
  citations_by_method: Record<string, number>
  research_citation_count: number
  evidence_chunk_count: number
  packs: LessonGroundingPack[]
  pinned_versions: string[]
  latest_generation_run_id?: string | null
  latest_generation_run_kind?: string | null
  latest_generation_run_status?: string | null
  latest_research_run_id?: string | null
  latest_research_run_status?: string | null
}

export interface LessonDetail extends ContentItem {
  sections: LessonSection[]
  exercises: Exercise[]
  citations: Citation[]
}

// ─────────────────────────── Research packs ───────────────────────────
// Mirrors backend app/schemas/research.py. Nothing here carries a provider credential,
// and nothing should ever be added that does — those schemas are the one place research
// secrets could plausibly leak, and their absence is asserted backend-side.

export type ResearchRunStatus = "queued" | "running" | "completed" | "failed"

/** A DataSource of kind "research" — a licensed, version-pinned corpus for one path. */
export interface ResearchPack {
  id: string
  framework_id: string
  name: string
  // Same lifecycle as an uploaded DataSource — a pack IS a DataSource, kind "research".
  // Only "ready" is usable: the workflow writes chunks incrementally and flips the status
  // last, so anything earlier would advertise a partial corpus.
  status: DataSourceStatus
  chunk_count: number
  embedded: boolean
  license?: string | null
  license_url?: string | null
  source_url?: string | null
  allowed_usage?: string | null
  pinned_version?: string | null
  trust_tier?: number | null
  retrieved_at?: string | null
  // `is_disabled` is the data-only kill switch — it removes the pack from retrieval
  // without deleting a chunk, which is why the path-level toggle maps onto it.
  // `is_stale` means the pinned version moved on: still usable and down-ranked, because
  // outdated evidence beats an unresearched seed.
  is_disabled: boolean
  is_stale: boolean
  error?: string | null
  created_at: string
}

/**
 * One pack-build attempt. The counters are the reason this type is worth rendering in
 * full: an over-filtering licence rule and a genuinely thin corpus look IDENTICAL from
 * the outside, and without `pre_gate_rejected` / `fetch_failed` / `license_rejected` vs
 * `sources_admitted` the feature gets written off as "research doesn't help" when one
 * rejection rule is actually at fault.
 */
export interface ResearchRun {
  id: string
  framework_id: string
  data_source_id?: string | null
  workflow_id?: string | null
  status: ResearchRunStatus
  pinned_version?: string | null
  sources_discovered: number
  pre_gate_rejected: number
  fetched: number
  fetch_failed: number
  license_rejected: number
  sources_admitted: number
  chunks_stored: number
  stored_bytes: number
  error?: string | null
  result_summary?: string | null
  started_at?: string | null
  finished_at?: string | null
  created_at: string
}

/** One Learning Path's whole research state in a single round-trip. */
export interface FrameworkResearch {
  framework_id: string
  // False ⇒ RESEARCH_ENABLED is off platform-wide and generation ignores every pack below.
  research_enabled: boolean
  // The pack generation would actually pick: ready, not disabled, freshest first.
  // Null ⇒ generation falls back to the dataset-or-seed path.
  active_pack_id?: string | null
  packs: ResearchPack[]
  latest_run?: ResearchRun | null
}

/**
 * Why research is or is not active. Callers BRANCH on this — it is a contract, not a label.
 * `kill_switch` is the operator's env-level shutdown and an admin cannot fix it, so the UI
 * must not offer to enable research; `platform_disabled` is a product decision it may offer
 * to reverse; `no_pack` / `pack_disabled` / `pack_not_ready` point at the Learning Path.
 */
export type ResearchReason =
  | "active"
  | "kill_switch"
  | "platform_disabled"
  | "no_pack"
  | "pack_disabled"
  | "pack_not_ready"

/** The resolved research decision. Mirrors the backend resolver — never recomputed here, so
 *  the console cannot disagree with the generation workflow about what is active. */
export interface ResearchControlState {
  active: boolean
  reason: ResearchReason | string
  /** The admin's stored switch, reported separately from `active` so the UI can show an admin
   *  their own setting even while the operator kill switch overrides it. */
  platform_setting: boolean
  kill_switch_engaged: boolean
  /** False only for the kill switch. Presenting an "enable" action there would be a button
   *  that cannot work, which is what makes a control feel broken. */
  offerable_to_admin: boolean
  updated_at?: string | null
  updated_by?: string | null
}

export interface BatchGenerateResult {
  queued: string[]
  /** Reported, never silent: an admin who selected twelve lessons must know which of them
   *  were not enqueued, or they wait for a run that never started. */
  skipped: { lesson_id: string; reason: string }[]
  research_active: boolean
  research_reason?: string | null
}

export type GenerationRunStatus = "queued" | "generating" | "generated" | "failed"

export interface GenerationRun {
  id: string
  lesson_id: string
  workflow_id?: string | null   // DBOS durable-workflow id (correlation/traceability)
  status: GenerationRunStatus
  kind: "generate" | "fill_gaps" | "revise"
  attempt: number
  chunks_used: number
  error?: string | null
  result_summary?: string | null
  // D3: `status` stays "failed" for a cancelled run (same re-runnable path as any other
  // failure) — this is the only signal that distinguishes "cancelled" from "actually failed".
  was_cancelled?: boolean
  queued_at?: string | null
  started_at?: string | null
  finished_at?: string | null
}

// ---------------- Independent lesson-quality review ----------------
export interface ValidatorFinding {
  validator: string
  severity: "error" | "warning"
  area: string          // stable area code, e.g. "duplicate" | "exercise" | "structure" | "gap"
  note: string
}

export interface AiReviewFinding {
  severity: "high" | "medium" | "low"
  area: "accuracy" | "pedagogy" | "completeness" | "beginner_friendly"
  note: string
  confidence: number    // 0-1
}

export interface AiReviewSuggestion {
  issue: string
  recommendation: string
  priority: "high" | "medium" | "low"
}

export interface AiReview {
  scores: { accuracy: number; pedagogy: number; completeness: number; beginner_friendly: number }
  findings: AiReviewFinding[]
  suggestions: AiReviewSuggestion[]
}

export type ReviewRunStatus = "open" | "acknowledged" | "dismissed"

export interface LessonReviewRun {
  id: string
  lesson_id: string
  generation_run_id?: string | null
  overall_score?: number | null
  accuracy_score?: number | null
  pedagogy_score?: number | null
  completeness_score?: number | null
  beginner_score?: number | null
  finding_count: number
  error_count: number
  gap_count: number
  prompt_version: string
  review_model?: string | null
  review_provider?: string | null
  validator_results: ValidatorFinding[]
  ai_review: AiReview | null
  review_duration_ms?: number | null
  status: ReviewRunStatus
  created_at?: string | null
}

// ---------------- Taxonomy classification (advisory create-Technology check) ----------------
export interface TaxonomyClassifyResult {
  kind: "technology" | "framework" | "library"
  parent_name?: string | null
  parent_technology_id?: string | null   // existing Technology to nest under, when matched
  confidence: number
  reason?: string | null
  source: "table" | "llm" | "none"
  suggest_framework: boolean
}

export type DataSourceStatus = "pending" | "indexing" | "ready" | "failed"

export interface DataSource {
  id: string
  framework_id: string
  name: string
  status: DataSourceStatus
  chunk_count: number
  embedded: boolean
  error?: string | null
  created_at: string
  /** "upload" | "research". The datasources endpoint returns BOTH, so any "your material"
   *  surface must filter — a research pack is not something the admin uploaded. */
  kind?: string | null
}

export interface ArrangeResult {
  order: string[]          // lesson ids in the AI-proposed teaching order
  rationale?: string | null
}

export interface ChallengeSummary {
  id: string
  title: string
  difficulty: string          // Easy | Medium | Hard
  topics: string[]
  blurb: string
}

export interface ChallengeExample {
  input: string
  output: string
  explanation?: string | null
}

export interface ChallengeFull extends ChallengeSummary {
  description: string
  starting_code: string
  examples: ChallengeExample[]
  constraints: string[]
  hints: string[]
  follow_up?: string | null
}

// -------- Feedback-driven syllabus restructure --------
export interface RestructurePlanItem {
  id?: string | null       // existing lesson to keep/rename; null = brand-new lesson
  title: string
  topic?: string
  level: string
  summary?: string | null
  action?: string | null   // keep | rename | add (from the preview)
  old_title?: string | null
}

export interface RestructureProposal {
  rationale?: string | null
  lessons: RestructurePlanItem[]
  removed: { id: string; title: string }[]
}

export interface RestructureResult {
  created: number
  updated: number
  removed: number
  skipped: string[]
  message: string
}

export const SECTION_LABELS: Record<SectionType, string> = {
  main_explanation: "Main Explanation",
  practical_explanation: "Practical Example",
  key_principles: "Key Points / Principles",
  summary: "Summary",
}

// ---- CCSS — Canonical Content Synchronization (ADR 0016). The backend decides every field
// (state, selectable, recommended_action); the frontend renders them verbatim, never re-derives. ----
// `unmanaged` = the pool has no manifest for the scope at all (audit finding F1). Distinct from
// `db_ahead`, which means the pool KNOWS the scope and this one lesson is newer.
export type SyncState = "in_sync" | "pool_ahead" | "db_ahead" | "unmanaged" | "diverged"
export interface SyncCounts {
  in_sync: number
  pool_ahead: number
  db_ahead: number
  unmanaged: number
  diverged: number
}
export interface SyncArtifact {
  kind: string
  path: string
  slug: string
  state: SyncState
  selectable: boolean
  recommended_action: "sync_to_db" | "sync_to_pool" | "manual_review"
}
export interface SyncDiff {
  scope: string
  /** Does the pool claim this scope (manifest.json present)? Backend-decided. */
  managed: boolean
  summary: SyncCounts
  pool_revision: string
  db_revision: string
  artifacts: SyncArtifact[]
}
export interface SyncStatus {
  synced: boolean
  counts: SyncCounts
  last_sync_at: string | null
  // `managed` is carried per scope rather than inferred from `summary.unmanaged > 0`: a pool-managed
  // scope that is empty on the DB side also has a zero count.
  scopes: { scope: string; managed: boolean; summary: SyncCounts }[]
}
export interface SyncCapabilities {
  can_pull: boolean
  can_push: boolean
  environment: string
}
export interface SyncRunRow {
  id: string
  direction: string
  scope: string
  result: string
  selected: number
  verified: number
  remaining: number
  duration_ms: number | null
  from_revision: string | null
  to_revision: string | null
  started_at: string | null
  finished_at: string | null
  actor_id: string | null
}

export type TrashKind = "technology" | "framework" | "content"

export interface TrashItem {
  kind: TrashKind
  id: string
  name: string
  deleted_at: string
  days_remaining: number
}

export interface IssueReportOut {
  id: string
  content_id: string
  section_id?: string | null
  reason: "incorrect" | "outdated" | "unclear" | "other"
  note?: string | null
  status: "open" | "resolved" | "dismissed"
  created_at: string
}

export interface ReportedCommentOut {
  id: string
  content_id: string
  content: string
  is_hidden: boolean
  created_at: string
  author: { id: string; full_name?: string | null; avatar_url?: string | null }
  report_count: number
  reasons: string[]
}

export interface ExerciseInput {
  exercise_type?: ExerciseType
  question?: string
  options?: string[] | null
  answer?: string | null
  solution?: string | null
  order_index?: number
}
