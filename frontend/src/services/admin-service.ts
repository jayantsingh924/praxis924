/*
 * Praxis924 — admin content-management API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "./api-client"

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
}

export interface ApplyPlanResult {
  domains_created: number
  domains_reused: number
  paths_created: number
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

export const adminService = {
  // ---------------- Content pool ----------------
  // Legacy exportPool/importPool/scanPool/importPoolDir (Markdown+quiz-YAML /admin/pool/* routes)
  // removed (F3, 2026-08-14): those routes now always refuse (410 LEGACY_POOL_ROUTE_DEPRECATED)
  // since they silently no-op against this repo's canonical JSON content_pool/. Canonical Content
  // Sync below (syncStatus/syncDiff/applyPull/applyPush) is the single supported path. See
  // docs/plans/f3-legacy-pool-routes-investigation.md.
  // CCSS read-only (Slice 1 backend): directional status badge + per-scope diff.
  syncStatus: (): Promise<SyncStatus> =>
    apiClient.get("/admin/sync/status").then((r) => r.data),
  syncDiff: (scope: string): Promise<SyncDiff> =>
    apiClient.get("/admin/sync/diff", { params: { scope } }).then((r) => r.data),
  // Slice 3A apply (selected only). Direction comes from the backend's recommended_action;
  // the caller just dispatches. Both run mandatory inline Verify server-side.
  syncPull: (scope: string, selected: string[], status = "draft"): Promise<Record<string, unknown>> =>
    apiClient.post("/admin/sync/pull", { scope, selected, status }).then((r) => r.data),
  syncPush: (scope: string, selected: string[]): Promise<Record<string, unknown>> =>
    apiClient.post("/admin/sync/push", { scope, selected }).then((r) => r.data),
  syncCapabilities: (): Promise<SyncCapabilities> =>
    apiClient.get("/admin/sync/capabilities").then((r) => r.data),
  syncHistory: (limit = 20): Promise<SyncRunRow[]> =>
    apiClient.get("/admin/sync/history", { params: { limit } }).then((r) => r.data),

  // ---------------- Technologies ----------------
  // ── Lesson version history (undo for AI actions) ────────────────────────
  listLessonRevisions: (contentId: string): Promise<LessonRevision[]> =>
    apiClient.get(`/admin/content/${contentId}/revisions`).then((r) => r.data),

  getLessonRevision: (contentId: string, revisionId: string): Promise<LessonRevisionDetail> =>
    apiClient.get(`/admin/content/${contentId}/revisions/${revisionId}`).then((r) => r.data),

  /** Put an AI draft live. Snapshots the current content first, so it is reversible. */
  publishLessonDraft: (contentId: string, revisionId: string): Promise<void> =>
    apiClient.post(`/admin/content/${contentId}/revisions/${revisionId}/publish-draft`).then(() => undefined),

  /** Throw an AI proposal away. Only drafts can be discarded — history is immutable. */
  discardLessonDraft: (contentId: string, revisionId: string): Promise<void> =>
    apiClient.delete(`/admin/content/${contentId}/revisions/${revisionId}/draft`).then(() => undefined),

  /** Restore is itself snapshotted server-side, so this is reversible. */
  restoreLessonRevision: (contentId: string, revisionId: string): Promise<void> =>
    apiClient.post(`/admin/content/${contentId}/revisions/${revisionId}/restore`).then(() => undefined),

  listTechnologies: (): Promise<Technology[]> =>
    apiClient.get("/admin/technologies").then((r) => r.data),
  getTechnology: (id: string): Promise<Technology> =>
    apiClient.get(`/admin/technologies/${id}`).then((r) => r.data),
  createTechnology: (payload: Partial<Technology>): Promise<Technology> =>
    apiClient.post("/admin/technologies", payload).then((r) => r.data),
  // Dry-run taxonomy check the create form runs BEFORE submitting — creates nothing.
  classifyTechnology: (payload: { name: string; description?: string }): Promise<TaxonomyClassifyResult> =>
    apiClient.post("/admin/technologies/classify", payload).then((r) => r.data),
  updateTechnology: (id: string, payload: Partial<Technology>): Promise<Technology> =>
    apiClient.patch(`/admin/technologies/${id}`, payload).then((r) => r.data),
  deleteTechnology: (id: string): Promise<void> =>
    apiClient.delete(`/admin/technologies/${id}`).then(() => undefined),

  // ---------------- Domains (V2, ADR-0011) ----------------
  // Top-level domains of a technology, or the children of `parentDomainId`.
  listDomains: (techId: string, parentDomainId?: string): Promise<Domain[]> =>
    apiClient
      .get(`/admin/technologies/${techId}/domains`, {
        params: parentDomainId ? { parent_domain_id: parentDomainId } : undefined,
      })
      .then((r) => r.data),
  // Every domain of a technology, flat — feed to `buildDomainTree` for the tree view.
  listAllDomains: (techId: string): Promise<Domain[]> =>
    apiClient.get(`/admin/technologies/${techId}/domains/all`).then((r) => r.data),
  getDomain: (domainId: string): Promise<Domain> =>
    apiClient.get(`/admin/domains/${domainId}`).then((r) => r.data),
  listDomainChildren: (domainId: string): Promise<Domain[]> =>
    apiClient.get(`/admin/domains/${domainId}/children`).then((r) => r.data),
  // Top-level domain (or pass parent_domain_id in the payload to nest).
  createDomain: (techId: string, payload: Partial<Domain>): Promise<Domain> =>
    apiClient.post(`/admin/technologies/${techId}/domains`, payload).then((r) => r.data),
  // Sub-domain under an existing parent. Rejected by the backend if the parent
  // already holds learning paths (branch-or-leaf, D9).
  createSubdomain: (parentDomainId: string, payload: Partial<Domain>): Promise<Domain> =>
    apiClient.post(`/admin/domains/${parentDomainId}/domains`, payload).then((r) => r.data),
  updateDomain: (domainId: string, payload: Partial<Domain>): Promise<Domain> =>
    apiClient.patch(`/admin/domains/${domainId}`, payload).then((r) => r.data),
  deleteDomain: (domainId: string): Promise<void> =>
    apiClient.delete(`/admin/domains/${domainId}`).then(() => undefined),
  // Re-parent within the same technology. `null` promotes the domain to top level.
  moveDomain: (domainId: string, newParentDomainId: string | null): Promise<Domain> =>
    apiClient
      .post(`/admin/domains/${domainId}/move`, { new_parent_domain_id: newParentDomainId })
      .then((r) => r.data),
  // Reorder siblings. `parentDomainId` scopes the sibling set; omit for top level.
  reorderDomains: (techId: string, order: string[], parentDomainId?: string | null): Promise<Domain[]> =>
    apiClient
      .patch(`/admin/technologies/${techId}/domains/reorder`, {
        order,
        parent_domain_id: parentDomainId ?? null,
      })
      .then((r) => r.data),
  listFrameworksInDomain: (domainId: string): Promise<Framework[]> =>
    apiClient.get(`/admin/domains/${domainId}/frameworks`).then((r) => r.data),
  createFrameworkInDomain: (domainId: string, payload: Partial<Framework>): Promise<Framework> =>
    apiClient.post(`/admin/domains/${domainId}/frameworks`, payload).then((r) => r.data),
  moveFramework: (fwId: string, newDomainId: string): Promise<Framework> =>
    apiClient.post(`/admin/frameworks/${fwId}/move`, { new_domain_id: newDomainId }).then((r) => r.data),

  // ---------------- Frameworks ----------------
  listFrameworks: (techId: string): Promise<Framework[]> =>
    apiClient.get(`/admin/technologies/${techId}/frameworks`).then((r) => r.data),
  getFramework: (fwId: string): Promise<Framework> =>
    apiClient.get(`/admin/frameworks/${fwId}`).then((r) => r.data),
  updateFramework: (fwId: string, payload: Partial<Framework>): Promise<Framework> =>
    apiClient.patch(`/admin/frameworks/${fwId}`, payload).then((r) => r.data),
  deleteFramework: (fwId: string): Promise<void> =>
    apiClient.delete(`/admin/frameworks/${fwId}`).then(() => undefined),
  /**
   * TRANSITIONAL — the last technology-scoped framework *write* in the client.
   *
   * Learning paths live in Domains, so ordering them in one flat technology-wide
   * list is a V1 shape. It is kept because no domain-scoped reorder endpoint
   * exists and the backend is frozen; removing the UI instead would drop
   * framework ordering altogether (C4 implements domain reorder and framework
   * move, deliberately not framework reorder). Replace with a domain-scoped
   * reorder in the next backend window.
   */
  reorderFrameworks: (techId: string, order: string[]): Promise<Framework[]> =>
    apiClient.patch(`/admin/technologies/${techId}/frameworks/reorder`, { order }).then((r) => r.data),
  generateFrameworkMetadata: (fwId: string, goal: string): Promise<FrameworkMetadataDraft> =>
    apiClient.post(`/admin/frameworks/${fwId}/generate-metadata`, { goal }).then((r) => r.data),
  generateCurriculum: (
    techId: string,
    profile: {
      target_role: string
      experience_level?: string
      target_duration?: string
      target_audience?: string
      current_experience?: string
      learning_goal?: string
      learning_style?: string
    }
  ): Promise<CurriculumDraftResponse> =>
    apiClient.post(`/admin/technologies/${techId}/generate-curriculum`, profile).then((r) => r.data),
  // Proposes a Domain -> Learning Path structure. Creates NOTHING.
  // `intent` is the real input. Role/audience/duration are optional hints — this
  // authors an official catalog, it does not build per-learner roadmaps (roadmap.py).
  planCurriculum: (
    techId: string,
    profile: {
      intent?: string
      target_role?: string
      experience_level?: string
      target_duration?: string
      target_audience?: string
      current_experience?: string
      learning_style?: string
    }
  ): Promise<CurriculumPlan> =>
    apiClient.post(`/admin/technologies/${techId}/plan-curriculum`, profile).then((r) => r.data),
  // Persists an APPROVED plan — exactly what it is given, nothing else.
  applyCurriculumPlan: (
    techId: string,
    domains: PlannedDomain[],
    runId?: string,
    notes?: string,
  ): Promise<ApplyPlanResult> =>
    apiClient
      .post(`/admin/technologies/${techId}/apply-curriculum-plan`, { domains, run_id: runId, notes })
      .then((r) => r.data),
  generateCurriculumGaps: (
    techId: string,
    payload: { target_role: string; paths: CurriculumPathDraft[] }
  ): Promise<{ suggestions: CurriculumPathDraft[]; revised_paths: CurriculumPathDraft[] }> =>
    apiClient.post(`/admin/technologies/${techId}/generate-curriculum/gaps`, payload).then((r) => r.data),

  // Proposes the lessons for one Learning Path. Creates NOTHING.
  planLessons: (fwId: string, notes?: string): Promise<LessonPlan> =>
    apiClient.post(`/admin/frameworks/${fwId}/plan-lessons`, { notes }).then((r) => r.data),
  // Creates the APPROVED lessons. Idempotent on title.
  applyLessonPlan: (fwId: string, lessons: PlannedLesson[]): Promise<ApplyLessonPlanResult> =>
    apiClient.post(`/admin/frameworks/${fwId}/apply-lesson-plan`, { lessons }).then((r) => r.data),

  // ---------------- Content ----------------
  /** Every lesson across all frameworks, filterable. Backs /admin/content. */
  listAllContent: (params: ContentListParams = {}): Promise<ContentListResponse> =>
    apiClient.get("/admin/content", { params }).then((r) => r.data),
  listContent: (fwId: string): Promise<ContentSummary[]> =>
    apiClient.get(`/admin/frameworks/${fwId}/content`).then((r) => r.data),
  generateSyllabus: (fwId: string, payload: { subject?: string; notes?: string }): Promise<ContentSummary[]> =>
    apiClient.post(`/admin/frameworks/${fwId}/syllabus`, payload).then((r) => r.data),
  generateAll: (fwId: string): Promise<{ status: string }> =>
    apiClient.post(`/admin/frameworks/${fwId}/generate-all`).then((r) => r.data),
  reorderContent: (fwId: string, order: string[]): Promise<ContentSummary[]> =>
    apiClient.patch(`/admin/frameworks/${fwId}/content/reorder`, { order }).then((r) => r.data),
  arrangeContent: (fwId: string): Promise<ArrangeResult> =>
    apiClient.post(`/admin/frameworks/${fwId}/content/arrange`).then((r) => r.data),
  // Feedback-driven syllabus restructure: preview then apply.
  proposeRestructure: (fwId: string, feedback: string): Promise<RestructureProposal> =>
    apiClient
      .post(`/admin/frameworks/${fwId}/restructure`, { feedback }, { timeout: 180000 })
      .then((r) => r.data),
  applyRestructure: (fwId: string, lessons: RestructurePlanItem[]): Promise<RestructureResult> =>
    apiClient
      .post(`/admin/frameworks/${fwId}/restructure/apply`, { lessons }, { timeout: 120000 })
      .then((r) => r.data),

  // ---------------- Data sources (RAG grounding) ----------------
  listDataSources: (fwId: string): Promise<DataSource[]> =>
    apiClient.get(`/admin/frameworks/${fwId}/datasources`).then((r) => r.data),
  uploadDataSource: (fwId: string, formData: FormData): Promise<DataSource> =>
    apiClient
      .post(`/admin/frameworks/${fwId}/datasource`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data),
  deleteDataSource: (dsId: string): Promise<void> =>
    apiClient.delete(`/admin/datasources/${dsId}`).then(() => undefined),
  getContent: (id: string): Promise<ContentItem> =>
    apiClient.get(`/admin/content/${id}`).then((r) => r.data),
  getContentFull: (id: string): Promise<LessonDetail> =>
    apiClient.get(`/admin/content/${id}/full`).then((r) => r.data),
  // How this lesson's CURRENT content was grounded. Separate from getContentFull on purpose:
  // it joins citations -> packs -> runs, which the hot lesson-detail read should not carry.
  getLessonProvenance: (id: string): Promise<LessonProvenance> =>
    apiClient.get(`/admin/content/${id}/provenance`).then((r) => r.data),
  // `useResearch` is TRI-STATE and `undefined` is NOT the same as `false`: undefined omits
  // the param entirely so the lesson keeps whatever choice it already stored (and a lesson
  // that never stored one keeps resolving a pack, i.e. the behaviour that predates the
  // flag). Serialising `false` by default here would turn research off for every caller
  // that never asked to — see ContentItem.use_research backend-side.
  generateContent: (id: string, useResearch?: boolean): Promise<ContentItem> =>
    apiClient
      .post(`/admin/content/${id}/generate`, undefined, {
        params: useResearch === undefined ? undefined : { use_research: useResearch },
      })
      .then((r) => r.data),
  // Runs as a durable DBOS workflow — returns immediately (generation_status "generating");
  // poll listRuns/getContentFull for the outcome (result_summary on the latest run).
  // NB fill-gaps grounds only through the dataset-or-seed path and never reads a research
  // pack, so `useResearch` here only records the choice for later full generations.
  fillGaps: (id: string, useResearch?: boolean): Promise<ContentItem> =>
    apiClient
      .post(`/admin/content/${id}/fill-gaps`, undefined, {
        params: useResearch === undefined ? undefined : { use_research: useResearch },
      })
      .then((r) => r.data),
  // D3: cooperative, NOT instant — sets a flag the workflow checks between its own step
  // boundaries. The in-flight step still finishes; the UI must not claim the run has already
  // stopped just because this call succeeded.
  cancelGeneration: (id: string): Promise<GenerationRun> =>
    apiClient.post(`/admin/content/${id}/generation/cancel`).then((r) => r.data),

  // ---------------- Research packs ----------------
  // Read the whole research state for a path in one round-trip. Answers the only question
  // that matters here — "is a lesson generated right now going to use research, and from
  // where?" — which a pack list alone cannot.
  // The resolved platform research state (env kill switch AND the admin setting) + why.
  getResearchControl: (): Promise<ResearchControlState> =>
    apiClient.get("/admin/research/state").then((r) => r.data),
  // Turning this on builds NO pack and makes no external call — it only allows lessons whose
  // framework already has a pack to be grounded in it.
  setResearchControl: (enabled: boolean): Promise<ResearchControlState> =>
    apiClient.put("/admin/research/state", { enabled }).then((r) => r.data),
  /** Generate several selected lessons. One durable run per lesson, so each retrieves its own
   *  evidence and persists its own citations. `useResearch` is TRI-STATE for the same reason
   *  as on the single-lesson route: undefined preserves each lesson's stored preference. */
  generateBatch: (
    lessonIds: string[],
    useResearch?: boolean,
    sectionsOnly = false,
  ): Promise<BatchGenerateResult> =>
    apiClient
      .post("/admin/content/generate-batch", {
        lesson_ids: lessonIds,
        use_research: useResearch,
        sections_only: sectionsOnly,
      })
      .then((r) => r.data),
  getFrameworkResearch: (fwId: string): Promise<FrameworkResearch> =>
    apiClient.get(`/admin/frameworks/${fwId}/research`).then((r) => r.data),
  // Starts an ASYNCHRONOUS pack build: the response is an accepted run, not a finished
  // pack. Poll getFrameworkResearch until latest_run reaches a terminal status, and never
  // treat a non-`ready` pack as usable — the workflow writes chunks incrementally and
  // flips the pack to ready only at the end.
  buildResearchPack: (
    fwId: string,
    payload?: { pinned_version?: string | null; exclusions?: string[] }
  ): Promise<ResearchRun> =>
    apiClient
      .post(`/admin/frameworks/${fwId}/research`, {
        pinned_version: payload?.pinned_version || null,
        exclusions: payload?.exclusions || [],
      })
      .then((r) => r.data),
  listResearchRuns: (fwId: string): Promise<ResearchRun[]> =>
    apiClient.get(`/admin/frameworks/${fwId}/research/runs`).then((r) => r.data),
  // The path-level "use external trusted sources" toggle maps onto these two. Disabling
  // removes the pack from retrieval without deleting evidence, so re-enabling restores
  // grounding with no rebuild.
  enableResearchPack: (packId: string): Promise<ResearchPack> =>
    apiClient.post(`/admin/research/packs/${packId}/enable`).then((r) => r.data),
  disableResearchPack: (packId: string): Promise<ResearchPack> =>
    apiClient.post(`/admin/research/packs/${packId}/disable`).then((r) => r.data),
  listRuns: (id: string): Promise<GenerationRun[]> =>
    apiClient.get(`/admin/content/${id}/runs`).then((r) => r.data),

  // ---------------- Independent lesson-quality review ----------------
  listReviewRuns: (id: string): Promise<LessonReviewRun[]> =>
    apiClient.get(`/admin/content/${id}/review-runs`).then((r) => r.data),
  // Runs one AI review synchronously (a few seconds); returns the new run.
  triggerReview: (id: string): Promise<LessonReviewRun> =>
    apiClient.post(`/admin/content/${id}/review-runs`, {}, { timeout: 120000 }).then((r) => r.data),
  updateReviewRunStatus: (id: string, runId: string, status: ReviewRunStatus): Promise<LessonReviewRun> =>
    apiClient
      .patch(`/admin/content/${id}/review-runs/${runId}`, { status })
      .then((r) => r.data),
  createContent: (
    fwId: string,
    payload: {
      title: string
      topic?: string
      level?: LessonLevel
      summary?: string
      order_index?: number
      source: unknown
      // Omit unless the admin explicitly chose. Undefined is serialised away by axios,
      // leaving the lesson's choice unspecified — which is what keeps a pack resolving.
      use_research?: boolean
    }
  ): Promise<ContentItem> =>
    apiClient.post(`/admin/frameworks/${fwId}/content`, payload).then((r) => r.data),
  uploadContent: (fwId: string, formData: FormData): Promise<ContentItem> =>
    apiClient
      .post(`/admin/frameworks/${fwId}/content/upload`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data),
  updateContent: (id: string, payload: Partial<ContentItem>): Promise<ContentItem> =>
    apiClient.patch(`/admin/content/${id}`, payload).then((r) => r.data),
  deleteContent: (id: string): Promise<void> =>
    apiClient.delete(`/admin/content/${id}`).then(() => undefined),
  optimizeContent: (id: string): Promise<ContentItem> =>
    apiClient.post(`/admin/content/${id}/optimize`).then((r) => r.data),
  publishContent: (id: string): Promise<ContentItem> =>
    apiClient.post(`/admin/content/${id}/publish`).then((r) => r.data),

  // ---------------- Coding challenges (persist-once, admin regenerate) ----------------
  listChallenges: (id: string): Promise<ChallengeSummary[]> =>
    apiClient.get(`/admin/content/${id}/challenges`, { timeout: 120000 }).then((r) => r.data),
  getChallenge: (id: string, challengeId: string): Promise<ChallengeFull> =>
    apiClient.get(`/admin/content/${id}/challenges/${challengeId}`, { timeout: 120000 }).then((r) => r.data),
  regenerateChallenges: (id: string): Promise<ChallengeSummary[]> =>
    apiClient.post(`/admin/content/${id}/challenges/regenerate`, {}, { timeout: 120000 }).then((r) => r.data),
  regenerateChallenge: (id: string, challengeId: string): Promise<ChallengeFull> =>
    apiClient
      .post(`/admin/content/${id}/challenges/${challengeId}/regenerate`, {}, { timeout: 120000 })
      .then((r) => r.data),

  // ---------------- Section / exercise editing ----------------
  updateSection: (sectionId: string, payload: { content?: string; score?: number }): Promise<LessonSection> =>
    apiClient.patch(`/admin/content/sections/${sectionId}`, payload).then((r) => r.data),
  reviseSection: (sectionId: string, instruction: string): Promise<LessonSection> =>
    apiClient
      .post(`/admin/content/sections/${sectionId}/revise`, { instruction }, { timeout: 180000 })
      .then((r) => r.data),
  // Non-persisting: returns { current, proposed } for a diff preview; the section
  // is NOT changed until the client persists the approved text via updateSection.
  previewSectionRevision: (sectionId: string, instruction: string): Promise<{ current: string; proposed: string }> =>
    apiClient
      .post(`/admin/content/sections/${sectionId}/revise/preview`, { instruction }, { timeout: 180000 })
      .then((r) => r.data),
  // Runs as a durable DBOS workflow — returns immediately (generation_status "generating");
  // poll listRuns/getContentFull for the outcome (result_summary on the latest run).
  reviseLesson: (contentId: string, instruction: string): Promise<ContentItem> =>
    apiClient.post(`/admin/content/${contentId}/revise`, { instruction }).then((r) => r.data),
  createExercise: (contentId: string, payload: ExerciseInput): Promise<Exercise> =>
    apiClient.post(`/admin/content/${contentId}/exercises`, payload).then((r) => r.data),
  updateExercise: (exerciseId: string, payload: Partial<ExerciseInput>): Promise<Exercise> =>
    apiClient.patch(`/admin/content/exercises/${exerciseId}`, payload).then((r) => r.data),
  reviseExercise: (exerciseId: string, instruction: string): Promise<Exercise> =>
    apiClient
      .post(`/admin/content/exercises/${exerciseId}/revise`, { instruction }, { timeout: 180000 })
      .then((r) => r.data),
  deleteExercise: (exerciseId: string): Promise<void> =>
    apiClient.delete(`/admin/content/exercises/${exerciseId}`).then(() => undefined),
  reorderExercises: (contentId: string, order: string[]): Promise<Exercise[]> =>
    apiClient.patch(`/admin/content/${contentId}/exercises/reorder`, { order }).then((r) => r.data),

  // ---------------- Learner-language translation workflow (Phase 3) ----------------
  // Generate -> Draft -> admin review/edit -> Publish. AI text is NEVER auto-published
  // (owner ruling) — generateTranslation() only ever produces/updates DRAFT rows;
  // publishTranslation() is the sole call that makes them learner-visible, and it
  // is blocked per-row if a draft was translated against an older lesson version.
  generateTranslation: (contentId: string, language: string): Promise<TranslationGenerateResult> =>
    apiClient
      .post(`/admin/content/${contentId}/translations/${language}/generate`, {}, { timeout: 180000 })
      .then((r) => r.data),
  getTranslationReview: (contentId: string, language: string): Promise<TranslationReview> =>
    apiClient.get(`/admin/content/${contentId}/translations/${language}`).then((r) => r.data),
  updateTranslationSection: (sectionId: string, language: string, content: string) =>
    apiClient
      .patch(`/admin/content/translations/sections/${sectionId}`, { content }, { params: { language } })
      .then((r) => r.data),
  updateTranslationExercise: (
    exerciseId: string, language: string,
    payload: { question?: string; options?: string[]; solution?: string },
  ) =>
    apiClient
      .patch(`/admin/content/translations/exercises/${exerciseId}`, payload, { params: { language } })
      .then((r) => r.data),
  publishTranslation: (contentId: string, language: string): Promise<TranslationPublishResult> =>
    apiClient.post(`/admin/content/${contentId}/translations/${language}/publish`, {}).then((r) => r.data),

  // Content issue reports (learner-flagged content problems)
  listIssueReports: (contentId: string, includeAll = false): Promise<IssueReportOut[]> =>
    apiClient
      .get(`/admin/content/${contentId}/issue-reports`, { params: { include: includeAll ? "all" : "open" } })
      .then((r) => r.data),
  updateIssueReportStatus: (reportId: string, status: "open" | "resolved" | "dismissed"): Promise<IssueReportOut> =>
    apiClient.patch(`/admin/content/issue-reports/${reportId}`, { status }).then((r) => r.data),

  // Discussion moderation
  listDiscussionReports: (): Promise<ReportedCommentOut[]> =>
    apiClient.get("/admin/discussions/reports").then((r) => r.data),
  /** The INBOX — every recent comment, reported or not. `/reports` is the moderation
   *  QUEUE and shows only reported ones, which is why a learner's ordinary post never
   *  reached an admin (dogfood D20). Same response shape; report_count is 0 for most. */
  listRecentDiscussion: (limit = 100): Promise<ReportedCommentOut[]> =>
    apiClient.get(`/admin/discussions/recent?limit=${limit}`).then((r) => r.data),
  hideComment: (commentId: string): Promise<void> =>
    apiClient.post(`/admin/discussions/comments/${commentId}/hide`).then(() => undefined),
  unhideComment: (commentId: string): Promise<void> =>
    apiClient.post(`/admin/discussions/comments/${commentId}/unhide`).then(() => undefined),
  deleteComment: (commentId: string): Promise<void> =>
    apiClient.delete(`/admin/discussions/comments/${commentId}`).then(() => undefined),

  // Trash (soft-deleted technologies/frameworks/lessons)
  listTrash: (): Promise<TrashItem[]> =>
    apiClient.get("/admin/trash").then((r) => r.data),
  restoreTrashItem: (kind: TrashKind, id: string): Promise<void> =>
    apiClient.post(`/admin/trash/${kind}/${id}/restore`).then(() => undefined),
  purgeTrashItem: (kind: TrashKind, id: string): Promise<void> =>
    apiClient.delete(`/admin/trash/${kind}/${id}`).then(() => undefined),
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

export function extractError(err: any, fallback = "Something went wrong"): string {
  const appMsg = err?.response?.data?.error?.message
  if (typeof appMsg === "string" && appMsg) return appMsg
  // FastAPI 422s put an ARRAY of {loc,msg,type} in detail — rendering that
  // object as a React child crashes the page, so normalize to a string.
  const detail = err?.response?.data?.detail
  if (Array.isArray(detail)) {
    const msgs = detail.map((d: any) => d?.msg ?? String(d)).filter(Boolean)
    if (msgs.length) return msgs.join("; ")
  } else if (typeof detail === "string" && detail) {
    return detail
  }
  return err?.message || fallback
}
