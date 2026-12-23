/*
 * Praxis924 — admin content-management API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"
import { buildDomainTree } from "../types"
import type {
  LessonRevision,
  LessonRevisionDetail,
  Technology,
  Domain,
  Framework,
  FrameworkMetadataDraft,
  CurriculumPathDraft,
  CurriculumDraftResponse,
  PlannedDomain,
  CurriculumPlan,
  ApplyPlanResult,
  PlannedLesson,
  LessonPlan,
  ApplyLessonPlanResult,
  LessonLevel,
  ContentListResponse,
  ContentListParams,
  ContentSummary,
  ContentItem,
  LessonSection,
  TranslationReview,
  TranslationGenerateResult,
  TranslationPublishResult,
  Exercise,
  LessonProvenance,
  LessonDetail,
  ResearchPack,
  ResearchRun,
  FrameworkResearch,
  ResearchControlState,
  BatchGenerateResult,
  GenerationRun,
  ReviewRunStatus,
  LessonReviewRun,
  TaxonomyClassifyResult,
  DataSource,
  ArrangeResult,
  ChallengeSummary,
  ChallengeFull,
  RestructurePlanItem,
  RestructureProposal,
  RestructureResult,
  SyncDiff,
  SyncStatus,
  SyncCapabilities,
  SyncRunRow,
  TrashKind,
  TrashItem,
  IssueReportOut,
  ReportedCommentOut,
  ExerciseInput,
} from "../types"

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
  /** `warnings` is non-blocking, e.g. the lesson has no skill tag (fix-first-learner-onboarding 3.3). */
  publishContent: (id: string): Promise<ContentItem & { warnings?: string[] }> =>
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
