/*
 * Praxis924 — admin: Learning Paths for a technology.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter, useSearchParams } from "next/navigation"
import Link from "next/link"
import { Plus, ArrowLeft, Edit, Trash2, X, ArrowUp, ArrowDown, Move } from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import {
  buildDomainTree,
  Framework,
  Technology,
  CurriculumPathDraft,
  Domain,
  DomainNode,
} from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import { Modal } from "@/shared/ui/modal"
import { DomainTree, groupFrameworksByDomain, orphanFrameworks } from "./_components/DomainTree"
import { DomainPicker, defaultDomainId } from "@/domains/curriculum/components/admin/DomainPicker"
import { CurriculumPlannerModal } from "./_components/CurriculumPlannerModal"
import { useDomainDnd } from "./_components/use-domain-dnd"
import { useDomainTreeState } from "./_components/use-domain-tree-state"

type LearningLevel = "Foundation" | "Intermediate" | "Professional"
type Difficulty = "Beginner" | "Intermediate" | "Advanced"
type PathType = "core_language" | "framework" | "library" | "tool" | "platform" | "certification"

const LEVEL_HELP: Record<LearningLevel, string> = {
  Foundation: "Basic concepts for beginners.",
  Intermediate: "Build practical skills.",
  Professional: "Real-world engineering.",
}

// Caps by grapheme count (Array.from splits on code points), not UTF-16 length —
// the native `maxlength` attribute miscounts multi-unit emoji and can silently
// block OS emoji-picker insertion (e.g. Win+.) even under the limit.
const capIcon = (value: string) => Array.from(value).slice(0, 4).join("")

const PATH_TYPE_LABELS: Record<PathType, string> = {
  core_language: "Core Language",
  framework: "Framework",
  library: "Library",
  tool: "Tool",
  platform: "Platform",
  certification: "Certification",
}

const EXAMPLE_ROLES = [
  "AI Engineer",
  "Backend Developer",
  "Embedded Engineer",
  "Data Scientist",
  "Full Stack Developer",
  "DevOps Engineer",
]

export default function AdminFrameworksPage() {
  const router = useRouter()
  const params = useParams()
  const techId = params.techId as string

  const [tech, setTech] = useState<Technology | null>(null)
  const [items, setItems] = useState<Framework[]>([])
  const [domains, setDomains] = useState<Domain[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Domain create/edit/delete (V2 tree). `domainParent` null = a new top-level domain.
  const [domainForm, setDomainForm] = useState<
    { mode: "create"; parent: DomainNode | null } | { mode: "edit"; domain: Domain } | null
  >(null)
  const [domainName, setDomainName] = useState("")
  const [domainKind, setDomainKind] = useState("specialization")
  const [savingDomain, setSavingDomain] = useState(false)
  // Which domain a new learning path lands in. Defaults to Core once domains load
  // (D3); the tree's per-row "Add learning path" button overrides it.
  const [createDomainId, setCreateDomainId] = useState<string | null>(null)
  const [deletingDomain, setDeletingDomain] = useState<Domain | null>(null)

  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const [learningLevel, setLearningLevel] = useState<LearningLevel>("Foundation")
  const [displayOrderStr, setDisplayOrderStr] = useState("")
  const [icon, setIcon] = useState("")
  const [estimatedDuration, setEstimatedDuration] = useState("")
  const [difficulty, setDifficulty] = useState<Difficulty | "">("")
  const [pathType, setPathType] = useState<PathType | "">("")
  const [saving, setSaving] = useState(false)
  const [generatingMetadata, setGeneratingMetadata] = useState(false)

  // Technology edit/delete states
  const [editingTech, setEditingTech] = useState<boolean>(false)
  const [editTechName, setEditTechName] = useState("")
  const [editTechDesc, setEditTechDesc] = useState("")
  const [updatingTech, setUpdatingTech] = useState(false)
  const [deletingTech, setDeletingTech] = useState(false)

  // Framework (Learning Path) edit/delete states
  const [editingFw, setEditingFw] = useState<Framework | null>(null)
  const [editFwName, setEditFwName] = useState("")
  const [editFwDesc, setEditFwDesc] = useState("")
  const [editFwLevel, setEditFwLevel] = useState<LearningLevel>("Foundation")
  const [editFwOrderStr, setEditFwOrderStr] = useState("")
  const [editFwIcon, setEditFwIcon] = useState("")
  const [editFwDuration, setEditFwDuration] = useState("")
  const [editFwDifficulty, setEditFwDifficulty] = useState<Difficulty | "">("")
  const [editFwPathType, setEditFwPathType] = useState<PathType | "">("")
  const [updatingFw, setUpdatingFw] = useState(false)
  const [deletingFw, setDeletingFw] = useState<Framework | null>(null)

  // Reordering states
  const [isReordering, setIsReordering] = useState(false)
  const [orderItems, setOrderItems] = useState<Framework[]>([])
  const [savingOrder, setSavingOrder] = useState(false)

  // AI curriculum generation states
  const [showCurriculumModal, setShowCurriculumModal] = useState(false)
  // `?plan=1&intent=…` (linked from Content Gaps) opens the planner pre-filled.
  const searchParams = useSearchParams()
  const [showPlanner, setShowPlanner] = useState(searchParams.get("plan") === "1")
  const plannerIntent = searchParams.get("intent") ?? ""
  const [targetRole, setTargetRole] = useState("")
  const [experienceLevel, setExperienceLevel] = useState("")
  const [targetDuration, setTargetDuration] = useState("")
  const [targetAudience, setTargetAudience] = useState("")
  const [currentExperience, setCurrentExperience] = useState("")
  const [learningGoal, setLearningGoal] = useState("")
  const [learningStyle, setLearningStyle] = useState("")
  const [generatingCurriculum, setGeneratingCurriculum] = useState(false)
  const [curriculumDrafts, setCurriculumDrafts] = useState<(CurriculumPathDraft & { _key: string })[] | null>(null)
  const [confirmingCurriculum, setConfirmingCurriculum] = useState(false)
  const [checkingGaps, setCheckingGaps] = useState(false)
  const [gapsNotice, setGapsNotice] = useState<string | null>(null)
  const [hasCheckedGaps, setHasCheckedGaps] = useState(false)
  const [showSkipReviewConfirm, setShowSkipReviewConfirm] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const [t, fws, doms] = await Promise.all([
        adminService.getTechnology(techId),
        adminService.listFrameworks(techId),
        adminService.listAllDomains(techId),
      ])
      setTech(t)
      setItems(fws)
      setDomains(doms)
      setCreateDomainId((prev) => (prev && doms.some((d) => d.id === prev) ? prev : defaultDomainId(doms)))
      setError(null)
    } catch (err) {
      setError(extractError(err, "Failed to load learning paths"))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [techId])

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!name.trim()) return
    // A learning path must land in a domain (V2): no technology-scoped create
    // exists on the client any more, so refuse rather than guess.
    const targetDomainId = createDomainId ?? defaultDomainId(domains)
    if (!targetDomainId) {
      setError("Create a domain first — learning paths live under a domain.")
      return
    }
    setSaving(true)
    try {
      await adminService.createFrameworkInDomain(targetDomainId, {
        name: name.trim(),
        description: description.trim() || undefined,
        learning_level: learningLevel,
        display_order: displayOrderStr.trim() ? parseInt(displayOrderStr.trim(), 10) : undefined,
        icon: icon.trim() || undefined,
        estimated_duration: estimatedDuration.trim() || undefined,
        difficulty: difficulty || undefined,
        path_type: pathType || undefined,
      } as any)
      setName("")
      setDescription("")
      setLearningLevel("Foundation")
      setDisplayOrderStr("")
      setIcon("")
      setEstimatedDuration("")
      setDifficulty("")
      setPathType("")
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to create learning path"))
    } finally {
      setSaving(false)
    }
  }

  // AI-assist: create a bare framework from just the name/level, draft its
  // metadata, then open it in the existing Edit modal for the admin to
  // review/edit before saving — no new modal, reuses handleStartEditFw/handleUpdateFw.
  const handleGenerateWithAI = async () => {
    if (!name.trim()) return
    // A learning path must land in a domain (V2): no technology-scoped create
    // exists on the client any more, so refuse rather than guess.
    const targetDomainId = createDomainId ?? defaultDomainId(domains)
    if (!targetDomainId) {
      setError("Create a domain first — learning paths live under a domain.")
      return
    }
    setGeneratingMetadata(true)
    try {
      const created = await adminService.createFrameworkInDomain(targetDomainId, {
        name: name.trim(),
        learning_level: learningLevel,
      } as any)
      const draft = await adminService.generateFrameworkMetadata(created.id, name.trim())
      setName("")
      setLearningLevel("Foundation")
      setDisplayOrderStr("")
      setIcon("")
      setEstimatedDuration("")
      setDifficulty("")
      setPathType("")
      setDescription("")
      await load()
      // Only layer defined draft fields onto the created row — a null/undefined
      // draft field (e.g. display_order) must not clobber the real persisted value.
      const merged: Framework = { ...created }
      for (const [key, value] of Object.entries(draft)) {
        if (value !== null && value !== undefined) {
          (merged as any)[key] = value
        }
      }
      handleStartEditFw(merged)
    } catch (err) {
      setError(extractError(err, "Failed to generate learning path with AI"))
    } finally {
      setGeneratingMetadata(false)
    }
  }

  // Technology handlers
  const handleStartEditTech = () => {
    if (!tech) return
    setEditTechName(tech.name)
    setEditTechDesc(tech.description || "")
    setEditingTech(true)
  }

  const handleUpdateTech = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!tech || !editTechName.trim()) return
    setUpdatingTech(true)
    try {
      await adminService.updateTechnology(tech.id, {
        name: editTechName.trim(),
        description: editTechDesc.trim() || null,
      })
      setEditingTech(false)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to update technology"))
    } finally {
      setUpdatingTech(false)
    }
  }

  const handleDeleteTech = async () => {
    if (!tech) return
    try {
      await adminService.deleteTechnology(tech.id)
      setDeletingTech(false)
      router.push("/admin")
    } catch (err) {
      setError(extractError(err, "Failed to delete technology"))
    }
  }

  // Framework (Learning Path) handlers
  const handleStartEditFw = (fw: Framework) => {
    setEditingFw(fw)
    setEditFwName(fw.name)
    setEditFwDesc(fw.description || "")
    setEditFwLevel(fw.learning_level || "Foundation")
    setEditFwOrderStr(fw.display_order ? String(fw.display_order) : "1")
    setEditFwIcon(fw.icon || "")
    setEditFwDuration(fw.estimated_duration || "")
    setEditFwDifficulty(fw.difficulty || "")
    setEditFwPathType(fw.path_type || "")
  }

  const handleUpdateFw = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editingFw || !editFwName.trim()) return
    setUpdatingFw(true)
    try {
      await adminService.updateFramework(editingFw.id, {
        name: editFwName.trim(),
        description: editFwDesc.trim() || null,
        learning_level: editFwLevel,
        display_order: editFwOrderStr.trim() ? parseInt(editFwOrderStr.trim(), 10) : 1,
        icon: editFwIcon.trim() || null,
        estimated_duration: editFwDuration.trim() || null,
        difficulty: editFwDifficulty || null,
        path_type: editFwPathType || null,
      } as any)
      setEditingFw(null)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to update learning path"))
    } finally {
      setUpdatingFw(false)
    }
  }

  const handleDeleteFw = async () => {
    if (!deletingFw) return
    try {
      await adminService.deleteFramework(deletingFw.id)
      setDeletingFw(null)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to delete learning path"))
    }
  }

  // Reorder handlers
  const handleStartReorder = () => {
    setOrderItems([...items])
    setIsReordering(true)
  }

  const handleMoveFw = (index: number, direction: "up" | "down") => {
    const nextIndex = direction === "up" ? index - 1 : index + 1
    if (nextIndex < 0 || nextIndex >= orderItems.length) return
    const updated = [...orderItems]
    const temp = updated[index]
    updated[index] = updated[nextIndex]
    updated[nextIndex] = temp
    setOrderItems(updated)
  }

  const handleSaveOrder = async () => {
    setSavingOrder(true)
    try {
      // Transitional: orders every learning path of the technology in one flat
      // list, which predates the Domain tier. See adminService.reorderFrameworks.
      await adminService.reorderFrameworks(techId, orderItems.map((f) => f.id))
      setIsReordering(false)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to save learning path order"))
    } finally {
      setSavingOrder(false)
    }
  }

  // AI curriculum generation handlers
  const handleOpenCurriculumModal = () => {
    setTargetRole("")
    setExperienceLevel("")
    setTargetDuration("")
    setTargetAudience("")
    setCurrentExperience("")
    setLearningGoal("")
    setLearningStyle("")
    setCurriculumDrafts(null)
    setGapsNotice(null)
    setHasCheckedGaps(false)
    setShowCurriculumModal(true)
  }

  const handlePickExampleRole = (role: string) => {
    setTargetRole(role)
  }

  const handleGenerateCurriculum = async () => {
    if (!targetRole.trim()) return
    setGeneratingCurriculum(true)
    try {
      const result = await adminService.generateCurriculum(techId, {
        target_role: targetRole.trim(),
        experience_level: experienceLevel.trim() || undefined,
        target_duration: targetDuration.trim() || undefined,
        target_audience: targetAudience.trim() || undefined,
        current_experience: currentExperience.trim() || undefined,
        learning_goal: learningGoal.trim() || undefined,
        learning_style: learningStyle.trim() || undefined,
      })
      setCurriculumDrafts(result.paths.map((p, i) => ({ ...p, _key: `${Date.now()}-${i}` })))
      setHasCheckedGaps(false)
    } catch (err) {
      setError(extractError(err, "Failed to generate curriculum"))
    } finally {
      setGeneratingCurriculum(false)
    }
  }

  const handleRemoveDraftPath = (key: string) => {
    setCurriculumDrafts((prev) => (prev ? prev.filter((p) => p._key !== key) : prev))
    setHasCheckedGaps(false) // edits after a review invalidate it — re-check before creating
  }

  const handleEditDraftPath = (key: string, field: keyof CurriculumPathDraft, value: string) => {
    setCurriculumDrafts((prev) =>
      prev ? prev.map((p) => (p._key === key ? { ...p, [field]: value } : p)) : prev
    )
    setHasCheckedGaps(false)
  }

  const handleCheckForGaps = async () => {
    if (!curriculumDrafts || curriculumDrafts.length === 0) return
    setCheckingGaps(true)
    setGapsNotice(null)
    try {
      const { suggestions, revised_paths } = await adminService.generateCurriculumGaps(techId, {
        target_role: targetRole.trim() || "-",
        paths: curriculumDrafts,
      })
      // revised_paths empty means "no merge needed" — never replace the draft with nothing.
      const base =
        revised_paths.length > 0
          ? revised_paths.map((p, i) => ({ ...p, _key: `merged-${Date.now()}-${i}` }))
          : curriculumDrafts
      const additions = suggestions.map((s, i) => ({ ...s, _key: `gap-${Date.now()}-${i}` }))
      setCurriculumDrafts([...base, ...additions])
      const notices = [
        revised_paths.length > 0 ? "AI merged some overly narrow paths into broader ones." : null,
        suggestions.length > 0 ? `AI suggested ${suggestions.length} missing prerequisite path(s).` : null,
      ].filter(Boolean)
      setGapsNotice(notices.length > 0 ? notices.join(" ") : "No gaps or granularity issues found.")
      setHasCheckedGaps(true)
    } catch (err) {
      setError(extractError(err, "Failed to check for curriculum gaps"))
    } finally {
      setCheckingGaps(false)
    }
  }

  const handleConfirmCurriculum = async () => {
    if (!curriculumDrafts || curriculumDrafts.length === 0) return
    // Generated curricula land in the technology's default domain; the admin can
    // then drag individual paths into place (C4).
    const targetDomainId = createDomainId ?? defaultDomainId(domains)
    if (!targetDomainId) {
      setError("Create a domain first — learning paths live under a domain.")
      return
    }
    setConfirmingCurriculum(true)
    try {
      // Sequential, in draft order, with display_order omitted so the backend
      // auto-appends within each learning_level group.
      for (const draft of curriculumDrafts) {
        await adminService.createFrameworkInDomain(targetDomainId, {
          name: draft.name || "Untitled Learning Path",
          description: draft.description || undefined,
          learning_outcome: draft.learning_outcome || undefined,
          learning_level: draft.learning_level || "Foundation",
          estimated_duration: draft.estimated_duration || undefined,
          difficulty: draft.difficulty || undefined,
          path_type: draft.path_type || undefined,
          icon: draft.icon || undefined,
        } as any)
      }
      setShowCurriculumModal(false)
      setCurriculumDrafts(null)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to create curriculum paths"))
    } finally {
      setConfirmingCurriculum(false)
    }
  }

  // Soft gate: nudge (banner, always visible when unchecked) + an explicit extra
  // confirmation click if the admin tries to create without ever running
  // "Check for Gaps" on the current draft — never a hard block, admin can override.
  const handleCreateClick = () => {
    if (!hasCheckedGaps) {
      setShowSkipReviewConfirm(true)
      return
    }
    handleConfirmCurriculum()
  }

  // ---------------- Domain tree (V2) ----------------
  const domainTree = buildDomainTree(domains)
  // One expansion-state instance shared between the tree and the drag layer, so
  // hover-to-expand during a drag opens the same tree the user is looking at.
  const treeState = useDomainTreeState(techId, domainTree)
  const dnd = useDomainDnd({
    techId,
    domains,
    frameworks: items,
    setDomains,
    setFrameworks: setItems,
    onError: setError,
    expand: treeState.expand,
    isExpanded: treeState.isExpanded,
  })
  const frameworksByDomain = groupFrameworksByDomain(items)
  // Frameworks whose domain is missing from the payload. Should be empty; shown
  // rather than dropped, because silently hiding content is worse than a warning.
  const orphans = orphanFrameworks(items, domains)

  const openCreateDomain = (parent: DomainNode | null) => {
    setDomainName("")
    setDomainKind(parent ? "specialization" : "core")
    setDomainForm({ mode: "create", parent })
  }

  const openEditDomain = (domain: Domain) => {
    setDomainName(domain.name)
    setDomainKind(domain.kind)
    setDomainForm({ mode: "edit", domain })
  }

  const handleSaveDomain = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!domainForm || !domainName.trim()) return
    setSavingDomain(true)
    try {
      const payload = { name: domainName.trim(), kind: domainKind as Domain["kind"] }
      if (domainForm.mode === "edit") {
        await adminService.updateDomain(domainForm.domain.id, payload)
      } else if (domainForm.parent) {
        await adminService.createSubdomain(domainForm.parent.id, payload)
      } else {
        await adminService.createDomain(techId, payload)
      }
      setDomainForm(null)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to save domain"))
    } finally {
      setSavingDomain(false)
    }
  }

  /**
   * Promote a nested domain back to the top level.
   *
   * Deliberately a button rather than only a drag: un-nesting by drag requires
   * hitting a small edge band on an auto-scrolling row, so a domain could be
   * dragged INTO a parent and then be effectively stuck there.
   */
  const handlePromoteDomain = async (domain: Domain) => {
    const previous = domains
    setDomains(domains.map((d) => (d.id === domain.id ? { ...d, parent_domain_id: null } : d)))
    try {
      await adminService.moveDomain(domain.id, null)
      await load()
    } catch (err) {
      setDomains(previous)
      setError(extractError(err, "Failed to move the domain to the top level"))
    }
  }

  const handleDeleteDomain = async () => {
    if (!deletingDomain) return
    try {
      await adminService.deleteDomain(deletingDomain.id)
      setDeletingDomain(null)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to delete domain"))
      setDeletingDomain(null)
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center gap-2 text-sm text-on-surface-variant">
        <Link href="/admin" className="inline-flex items-center gap-1 hover:text-on-surface">
          <ArrowLeft className="w-4 h-4" /> Technologies
        </Link>
        <span>/</span>
        <span className="text-on-surface">{tech?.name || "…"}</span>
      </div>

      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-on-surface">{tech?.name} — Learning Paths</h1>
            {tech && (
              <div className="flex items-center gap-1.5 shrink-0">
                <button
                  onClick={handleStartEditTech}
                  className="p-1.5 text-on-surface-variant hover:text-primary transition-colors"
                  title="Edit Technology"
                >
                  <Edit className="w-4 h-4" />
                </button>
                <button
                  onClick={() => setDeletingTech(true)}
                  className="p-1.5 text-on-surface-variant hover:text-red-400 transition-colors"
                  title="Delete Technology"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            )}
          </div>
          <p className="text-on-surface-variant text-sm mt-1">
            Add learning paths under this technology, then attach content to each.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <button
            onClick={() => setShowPlanner(true)}
            className="h-10 px-4 inline-flex items-center justify-center gap-2 rounded-lg bg-primary-container text-on-primary-container hover:bg-primary transition-all w-fit font-bold"
          >
            ✨ Plan Curriculum
          </button>
          <button
            onClick={handleOpenCurriculumModal}
            title="Legacy flat roadmap — proposes learning paths without domains"
            className="h-10 px-4 inline-flex items-center justify-center gap-2 rounded-lg border border-[#3a4a40]/40 text-on-surface-variant hover:border-primary/40 hover:text-primary transition-all w-fit"
          >
            Flat roadmap
          </button>
          {items.length > 1 && (
            <button
              onClick={handleStartReorder}
              className="h-10 px-4 inline-flex items-center justify-center gap-2 rounded-lg border border-[#3a4a40]/30 text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all w-fit font-semibold"
            >
              <Move className="w-4 h-4" /> Arrange Order
            </button>
          )}
        </div>
      </div>

      {tech?.needs_roadmap && items.length > 0 && (
        <div role="status" className="flex flex-wrap items-center gap-3 rounded-xl border border-amber-400/30 bg-amber-400/[0.07] px-4 py-3">
          <div className="flex-1 min-w-[16rem]">
            <p className="text-sm font-semibold text-amber-200">{tech.name} has no roadmap yet</p>
            <p className="text-[12px] text-amber-200/80">
              {items.length === 1 ? "Its only learning path stands alone" : "Its learning paths aren't organised into domains"}
              {" "}— learners can't see where it fits. Plan the curriculum: existing paths keep their
              lessons and move into the right domain.
            </p>
          </div>
          <button
            onClick={() => setShowPlanner(true)}
            className="h-9 px-3.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all"
          >
            ✨ Plan {tech.name} roadmap
          </button>
        </div>
      )}

      <form
        onSubmit={handleCreate}
        id="create-learning-path"
        className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 space-y-3"
      >
        <div className="flex flex-col md:flex-row gap-3 md:items-start">
          <div className="flex-1 space-y-1.5">
            <label className="text-xs uppercase tracking-wider text-on-surface-variant">Learning Path Name</label>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Core C"
              className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
            />
          </div>
          {/* A learning path belongs to a Domain, not to the Technology directly
              (V2). Defaults to Core; the tree's per-row add button preselects that
              row's domain instead. */}
          <div className="w-full md:w-56">
            <DomainPicker
              domains={domains}
              value={createDomainId}
              onChange={setCreateDomainId}
              id="create-path-domain"
            />
          </div>
          <div className="w-full md:w-44 space-y-1.5">
            <label className="text-xs uppercase tracking-wider text-on-surface-variant">Learning Level</label>
            <select
              value={learningLevel}
              onChange={(e) => setLearningLevel(e.target.value as LearningLevel)}
              className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary text-sm"
            >
              <option value="Foundation">Foundation</option>
              <option value="Intermediate">Intermediate</option>
              <option value="Professional">Professional</option>
            </select>
            <p className="text-[11px] text-on-surface-variant">{LEVEL_HELP[learningLevel]}</p>
          </div>
          <div className="w-full md:w-36 space-y-1.5">
            <label className="text-xs uppercase tracking-wider text-on-surface-variant">Display Order</label>
            <input
              type="number"
              value={displayOrderStr}
              onChange={(e) => setDisplayOrderStr(e.target.value)}
              placeholder="Auto"
              min="1"
              className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
            />
            <p className="text-[11px] text-on-surface-variant">Leave empty to append at the end.</p>
          </div>
        </div>

        <div className="flex flex-col md:flex-row gap-3 md:items-end">
          <div className="w-full md:w-20 space-y-1.5">
            <label className="text-xs uppercase tracking-wider text-on-surface-variant">Icon</label>
            <input
              value={icon}
              onChange={(e) => setIcon(capIcon(e.target.value))}
              placeholder="📘"
              className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-center text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
            />
          </div>
          <div className="w-full md:w-36 space-y-1.5">
            <label className="text-xs uppercase tracking-wider text-on-surface-variant">Duration (optional)</label>
            <input
              value={estimatedDuration}
              onChange={(e) => setEstimatedDuration(e.target.value)}
              placeholder="e.g. 4 Hours"
              className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
            />
          </div>
          <div className="w-full md:w-40 space-y-1.5">
            <label className="text-xs uppercase tracking-wider text-on-surface-variant">Difficulty (optional)</label>
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value as Difficulty | "")}
              className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary text-sm"
            >
              <option value="">Not set</option>
              <option value="Beginner">Beginner</option>
              <option value="Intermediate">Intermediate</option>
              <option value="Advanced">Advanced</option>
            </select>
          </div>
          <div className="w-full md:w-44 space-y-1.5">
            <label className="text-xs uppercase tracking-wider text-on-surface-variant">Type (optional)</label>
            <select
              value={pathType}
              onChange={(e) => setPathType(e.target.value as PathType | "")}
              className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary text-sm"
            >
              <option value="">Not set</option>
              {Object.entries(PATH_TYPE_LABELS).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </div>
          <div className="flex-1 space-y-1.5">
            <label className="text-xs uppercase tracking-wider text-on-surface-variant">Description (optional)</label>
            <input
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe what learners will achieve."
              className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
            />
          </div>
          <button
            type="button"
            onClick={handleGenerateWithAI}
            disabled={generatingMetadata || saving || !name.trim()}
            title="Create this learning path and let AI draft its description, duration, difficulty, type, and icon for you to review"
            className="h-11 px-5 inline-flex items-center justify-center gap-2 border border-primary/40 text-primary font-bold rounded-lg hover:bg-primary/10 transition-all disabled:opacity-60 shrink-0"
          >
            ✨ {generatingMetadata ? "Generating…" : "Generate with AI"}
          </button>
          <button
            type="submit"
            disabled={saving || generatingMetadata || !name.trim()}
            className="h-11 px-5 inline-flex items-center justify-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-60 shrink-0"
          >
            <Plus className="w-4 h-4" /> {saving ? "Creating…" : "Create Learning Path"}
          </button>
        </div>
      </form>

      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>
      )}

      {loading ? (
        <p className="text-on-surface-variant text-sm">Loading…</p>
      ) : (
        <>
          <DomainTree
            tree={domainTree}
            dnd={dnd}
            treeState={treeState}
            frameworksByDomain={frameworksByDomain}
            callbacks={{
              onAddTopLevelDomain: () => openCreateDomain(null),
              onAddSubdomain: (parent) => openCreateDomain(parent),
              onAddFramework: (domain) => {
                // Preselect the row's domain, then send the admin to the form —
                // the picker shows where it will land, so there is no guessing.
                setCreateDomainId(domain.id)
                setName("")
                document.getElementById("create-learning-path")?.scrollIntoView({ behavior: "smooth" })
              },
              onEditDomain: openEditDomain,
              onDeleteDomain: setDeletingDomain,
              onPromoteDomain: handlePromoteDomain,
              onOpenFramework: (fw) => router.push(`/admin/frameworks/${fw.id}`),
              onEditFramework: handleStartEditFw,
              onDeleteFramework: setDeletingFw,
            }}
          />

          {orphans.length > 0 && (
            <div className="rounded-lg bg-amber-500/10 border border-amber-500/20 p-3 text-sm text-amber-300">
              <p className="font-semibold">
                {orphans.length} learning path{orphans.length === 1 ? "" : "s"} not shown in the tree
              </p>
              <p className="text-xs mt-1 opacity-80">
                Their domain is missing or was not returned. They are listed here rather than
                hidden — open one to reassign it.
              </p>
              <div className="flex flex-wrap gap-2 mt-2">
                {orphans.map((fw) => (
                  <button
                    key={fw.id}
                    onClick={() => router.push(`/admin/frameworks/${fw.id}`)}
                    className="text-xs font-mono bg-[#0f1714] px-2 py-1 rounded hover:text-primary transition-colors"
                  >
                    {fw.name}
                  </button>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      {showPlanner && (
        <CurriculumPlannerModal
          techId={techId}
          technologyName={tech?.name ?? "this technology"}
          currentDomains={domains.filter((d) => !d.parent_domain_id).map((d) => d.name)}
          initialIntent={plannerIntent}
          onClose={() => {
            setShowPlanner(false)
            if (searchParams.get("plan")) router.replace(`/admin/technologies/${techId}`)
          }}
          onApplied={load}
        />
      )}

      {domainForm && (
        <Modal
          onClose={() => setDomainForm(null)}
          title={
            domainForm.mode === "edit"
              ? "Edit domain"
              : domainForm.parent
                ? `New sub-domain in ${domainForm.parent.name}`
                : "New top-level domain"
          }
        >
          <form onSubmit={handleSaveDomain} className="space-y-4">
            <div>
              <label className="block text-sm text-on-surface-variant mb-1">Name</label>
              <input
                value={domainName}
                onChange={(e) => setDomainName(e.target.value)}
                autoFocus
                required
                placeholder="e.g. Web Development"
                className="w-full bg-[#0f1714] border border-[#3a4a40]/40 rounded-lg px-3 py-2 text-sm text-on-surface focus:border-primary/60 outline-none"
              />
              <p className="text-xs text-on-surface-variant mt-1">
                The slug is generated from the name and is the domain&apos;s business identity.
              </p>
            </div>
            <div>
              <label className="block text-sm text-on-surface-variant mb-1">Kind</label>
              <select
                value={domainKind}
                onChange={(e) => setDomainKind(e.target.value)}
                className="w-full bg-[#0f1714] border border-[#3a4a40]/40 rounded-lg px-3 py-2 text-sm text-on-surface focus:border-primary/60 outline-none"
              >
                {["core", "specialization", "framework", "library", "tool"].map((k) => (
                  <option key={k} value={k}>{k}</option>
                ))}
              </select>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setDomainForm(null)}
                className="px-4 py-2 rounded-lg text-sm text-on-surface-variant hover:text-on-surface transition-colors"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={savingDomain || !domainName.trim()}
                className="px-4 py-2 rounded-lg bg-primary/15 text-primary text-sm font-semibold hover:bg-primary/25 disabled:opacity-40 transition-colors"
              >
                {savingDomain ? "Saving…" : domainForm.mode === "edit" ? "Save" : "Create"}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {deletingDomain && (
        <Modal onClose={() => setDeletingDomain(null)} title="Delete domain">
          <p className="text-sm text-on-surface-variant">
            Delete <span className="text-on-surface font-semibold">{deletingDomain.name}</span>?
          </p>
          <p className="text-xs text-on-surface-variant mt-2">
            A domain that still holds sub-domains or learning paths is rejected by the server —
            move its contents first.
          </p>
          <div className="flex justify-end gap-2 pt-4">
            <button
              onClick={() => setDeletingDomain(null)}
              className="px-4 py-2 rounded-lg text-sm text-on-surface-variant hover:text-on-surface transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleDeleteDomain}
              className="px-4 py-2 rounded-lg bg-red-500/15 text-red-400 text-sm font-semibold hover:bg-red-500/25 transition-colors"
            >
              Delete
            </button>
          </div>
        </Modal>
      )}

      {editingTech && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-md space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-on-surface">Edit Technology</h3>
              <button onClick={() => setEditingTech(false)} className="text-on-surface-variant hover:text-on-surface">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleUpdateTech} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Name</label>
                <input
                  value={editTechName}
                  onChange={(e) => setEditTechName(e.target.value)}
                  className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                  required
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Description</label>
                <textarea
                  value={editTechDesc}
                  onChange={(e) => setEditTechDesc(e.target.value)}
                  rows={3}
                  className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg p-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary resize-none text-sm"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setEditingTech(false)}
                  className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={updatingTech || !editTechName.trim()}
                  className="px-4 py-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-colors disabled:opacity-60"
                >
                  {updatingTech ? "Saving…" : "Save Changes"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {deletingTech && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-sm space-y-4">
            <h3 className="text-lg font-bold text-on-surface">Delete Technology?</h3>
            <p className="text-sm text-on-surface-variant">
              Are you sure you want to delete <span className="font-semibold text-on-surface">{tech?.name}</span>?
              This will permanently remove all associated learning paths, lessons, and content.
            </p>
            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setDeletingTech(false)}
                className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteTech}
                className="px-4 py-2 bg-red-500/20 text-red-400 font-bold rounded-lg hover:bg-red-500 hover:text-white transition-colors"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}

      {editingFw && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-md space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-on-surface">Edit Learning Path</h3>
              <button onClick={() => setEditingFw(null)} className="text-on-surface-variant hover:text-on-surface">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleUpdateFw} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Name</label>
                <input
                  value={editFwName}
                  onChange={(e) => setEditFwName(e.target.value)}
                  className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                  required
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Learning Level</label>
                <select
                  value={editFwLevel}
                  onChange={(e) => setEditFwLevel(e.target.value as LearningLevel)}
                  className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary text-sm"
                >
                  <option value="Foundation">Foundation</option>
                  <option value="Intermediate">Intermediate</option>
                  <option value="Professional">Professional</option>
                </select>
                <p className="text-[11px] text-on-surface-variant">{LEVEL_HELP[editFwLevel]}</p>
              </div>
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Display Order</label>
                <input
                  type="number"
                  value={editFwOrderStr}
                  onChange={(e) => setEditFwOrderStr(e.target.value)}
                  min="1"
                  className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                  required
                />
              </div>
              <div className="flex gap-3">
                <div className="w-20 space-y-1.5">
                  <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Icon</label>
                  <input
                    value={editFwIcon}
                    onChange={(e) => setEditFwIcon(capIcon(e.target.value))}
                    placeholder="📘"
                    className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-center text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                  />
                </div>
                <div className="flex-1 space-y-1.5">
                  <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Duration</label>
                  <input
                    value={editFwDuration}
                    onChange={(e) => setEditFwDuration(e.target.value)}
                    placeholder="e.g. 4 Hours"
                    className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                  />
                </div>
              </div>
              <div className="flex gap-3">
                <div className="flex-1 space-y-1.5">
                  <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Difficulty</label>
                  <select
                    value={editFwDifficulty}
                    onChange={(e) => setEditFwDifficulty(e.target.value as Difficulty | "")}
                    className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary text-sm"
                  >
                    <option value="">Not set</option>
                    <option value="Beginner">Beginner</option>
                    <option value="Intermediate">Intermediate</option>
                    <option value="Advanced">Advanced</option>
                  </select>
                </div>
                <div className="flex-1 space-y-1.5">
                  <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Type</label>
                  <select
                    value={editFwPathType}
                    onChange={(e) => setEditFwPathType(e.target.value as PathType | "")}
                    className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary text-sm"
                  >
                    <option value="">Not set</option>
                    {Object.entries(PATH_TYPE_LABELS).map(([value, label]) => (
                      <option key={value} value={value}>{label}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Description</label>
                <textarea
                  value={editFwDesc}
                  onChange={(e) => setEditFwDesc(e.target.value)}
                  rows={3}
                  className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg p-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary resize-none text-sm"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setEditingFw(null)}
                  className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={updatingFw || !editFwName.trim()}
                  className="px-4 py-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-colors disabled:opacity-60"
                >
                  {updatingFw ? "Saving…" : "Save Changes"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {deletingFw && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-sm space-y-4">
            <h3 className="text-lg font-bold text-on-surface">Delete Learning Path?</h3>
            <p className="text-sm text-on-surface-variant">
              Are you sure you want to delete <span className="font-semibold text-on-surface">{deletingFw.name}</span>?
              This will permanently remove all associated lessons and content.
            </p>
            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setDeletingFw(null)}
                className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteFw}
                className="px-4 py-2 bg-red-500/20 text-red-400 font-bold rounded-lg hover:bg-red-500 hover:text-white transition-colors"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}

      {isReordering && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-md space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-[#3a4a40]/20 pb-3">
              <h3 className="text-lg font-bold text-on-surface">Arrange Learning Path Order</h3>
              <button onClick={() => setIsReordering(false)} className="text-on-surface-variant hover:text-on-surface">
                <X className="w-5 h-5" />
              </button>
            </div>
            <p className="text-xs text-on-surface-variant">
              Use the Up and Down arrows to arrange the order of learning paths.
            </p>
            <div className="max-h-60 overflow-y-auto space-y-2 pr-1">
              {orderItems.map((item, idx) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between bg-[#0f1714] border border-[#3a4a40]/20 rounded-lg px-4 py-3"
                >
                  <span className="text-sm font-semibold text-on-surface">
                    {item.name} <span className="text-xs text-on-surface-variant">({item.learning_level})</span>
                  </span>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => handleMoveFw(idx, "up")}
                      disabled={idx === 0}
                      className="p-1.5 text-on-surface-variant hover:text-primary hover:bg-[#18221d] rounded disabled:opacity-30 disabled:hover:text-on-surface-variant disabled:hover:bg-transparent"
                    >
                      <ArrowUp className="w-4 h-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleMoveFw(idx, "down")}
                      disabled={idx === orderItems.length - 1}
                      className="p-1.5 text-on-surface-variant hover:text-primary hover:bg-[#18221d] rounded disabled:opacity-30 disabled:hover:text-on-surface-variant disabled:hover:bg-transparent"
                    >
                      <ArrowDown className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
            <div className="flex justify-end gap-3 pt-3 border-t border-[#3a4a40]/20">
              <button
                type="button"
                onClick={() => setIsReordering(false)}
                className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleSaveOrder}
                disabled={savingOrder}
                className="px-4 py-2 bg-primary text-[#0f1714] font-bold rounded-lg hover:bg-primary/95 transition-colors disabled:opacity-60"
              >
                {savingOrder ? "Saving Order…" : "Save Order"}
              </button>
            </div>
          </div>
        </div>
      )}

      {showCurriculumModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-2xl space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-[#3a4a40]/20 pb-3">
              <h3 className="text-lg font-bold text-on-surface">✨ Generate Curriculum</h3>
              <button
                onClick={() => setShowCurriculumModal(false)}
                className="text-on-surface-variant hover:text-on-surface"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {!curriculumDrafts ? (
              <div className="space-y-4">
                <p className="text-sm text-on-surface-variant">
                  Describe the learner's goal — AI will propose a full multi-level roadmap of learning
                  paths for {tech?.name}.
                </p>
                <div className="space-y-1.5">
                  <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">
                    Target Role
                  </label>
                  <input
                    value={targetRole}
                    onChange={(e) => setTargetRole(e.target.value)}
                    placeholder="e.g. AI Engineer"
                    className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                  />
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {EXAMPLE_ROLES.map((role) => (
                      <button
                        key={role}
                        type="button"
                        onClick={() => handlePickExampleRole(role)}
                        className="text-[11px] px-2.5 py-1 rounded-full border border-[#3a4a40]/30 text-on-surface-variant hover:border-primary/40 hover:text-primary transition-colors"
                      >
                        {role}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="flex gap-3">
                  <div className="flex-1 space-y-1.5">
                    <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">
                      Target Audience (optional)
                    </label>
                    <select
                      value={targetAudience}
                      onChange={(e) => setTargetAudience(e.target.value)}
                      className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                    >
                      <option value="">Not set</option>
                      <option value="Students">Students</option>
                      <option value="Working Professionals">Working Professionals</option>
                      <option value="Career Switchers">Career Switchers</option>
                      <option value="College Beginners">College Beginners</option>
                      <option value="Interview Preparation">Interview Preparation</option>
                    </select>
                  </div>
                  <div className="flex-1 space-y-1.5">
                    <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">
                      Current Experience (optional)
                    </label>
                    <select
                      value={currentExperience}
                      onChange={(e) => setCurrentExperience(e.target.value)}
                      className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                    >
                      <option value="">Not set</option>
                      <option value="No Programming">No Programming</option>
                      <option value="Basic Programming">Basic Programming</option>
                      <option value="Intermediate">Intermediate</option>
                      <option value="Experienced">Experienced</option>
                    </select>
                  </div>
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">
                    Learning Goal (optional)
                  </label>
                  <input
                    value={learningGoal}
                    onChange={(e) => setLearningGoal(e.target.value)}
                    placeholder="e.g. I want to become a Backend Engineer using Python."
                    className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                  />
                </div>
                <div className="flex gap-3">
                  <div className="flex-1 space-y-1.5">
                    <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">
                      Target Duration (optional)
                    </label>
                    <select
                      value={targetDuration}
                      onChange={(e) => setTargetDuration(e.target.value)}
                      className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                    >
                      <option value="">Not set</option>
                      <option value="1 Month">1 Month</option>
                      <option value="3 Months">3 Months</option>
                      <option value="6 Months">6 Months</option>
                      <option value="1 Year">1 Year</option>
                    </select>
                  </div>
                  <div className="flex-1 space-y-1.5">
                    <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">
                      Learning Style (optional)
                    </label>
                    <select
                      value={learningStyle}
                      onChange={(e) => setLearningStyle(e.target.value)}
                      className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                    >
                      <option value="">Not set</option>
                      <option value="Practical">Practical</option>
                      <option value="Balanced">Balanced</option>
                      <option value="Academic">Academic</option>
                      <option value="Interview Focused">Interview Focused</option>
                      <option value="Project Based">Project Based</option>
                    </select>
                  </div>
                </div>
                <div className="flex justify-end gap-3 pt-2">
                  <button
                    type="button"
                    onClick={() => setShowCurriculumModal(false)}
                    className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    onClick={handleGenerateCurriculum}
                    disabled={generatingCurriculum || !targetRole.trim()}
                    className="px-4 py-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-colors disabled:opacity-60"
                  >
                    {generatingCurriculum ? "Generating…" : "Generate Roadmap"}
                  </button>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <p className="text-sm text-on-surface-variant">
                  Review the proposed roadmap below — edit or remove paths, then confirm to create them.
                </p>
                {gapsNotice && (
                  <p className="text-xs text-primary bg-primary/10 border border-primary/20 rounded-lg px-3 py-2">
                    {gapsNotice}
                  </p>
                )}
                {curriculumDrafts.length === 0 ? (
                  <p className="text-sm text-on-surface-variant py-8 text-center">
                    No paths left in this draft. Cancel and generate again, or go back.
                  </p>
                ) : (
                  <div className="space-y-3">
                    {curriculumDrafts.map((draft) => (
                      <div
                        key={draft._key}
                        className="bg-[#0f1714] border border-[#3a4a40]/20 rounded-lg p-4 space-y-2"
                      >
                        <div className="flex items-center gap-2">
                          <span className="text-[10px] font-mono uppercase text-primary bg-[#18221d] px-2 py-0.5 rounded shrink-0">
                            {draft.learning_level || "Foundation"}
                          </span>
                          <input
                            value={draft.name || ""}
                            onChange={(e) => handleEditDraftPath(draft._key, "name", e.target.value)}
                            className="flex-1 h-9 bg-[#18221d] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                          />
                          <button
                            type="button"
                            onClick={() => handleRemoveDraftPath(draft._key)}
                            className="p-1.5 text-on-surface-variant hover:text-red-400 transition-colors shrink-0"
                            title="Remove this path"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                        <textarea
                          value={draft.description || ""}
                          onChange={(e) => handleEditDraftPath(draft._key, "description", e.target.value)}
                          rows={2}
                          className="w-full bg-[#18221d] border border-[#3a4a40]/30 rounded-lg p-2.5 text-on-surface text-xs focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary resize-none"
                        />
                        <div className="flex flex-wrap items-center gap-2 text-[11px] text-on-surface-variant">
                          {draft.icon && <span>{draft.icon}</span>}
                          {draft.estimated_duration && <span>{draft.estimated_duration}</span>}
                          {draft.difficulty && <span>{draft.difficulty}</span>}
                          {draft.path_type && <span>{PATH_TYPE_LABELS[draft.path_type]}</span>}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
                {!hasCheckedGaps && curriculumDrafts.length > 0 && (
                  <p className="text-xs text-amber-400 bg-amber-500/10 border border-amber-500/20 rounded-lg px-3 py-2">
                    ⚠ This draft hasn't been AI-reviewed for missing prerequisites or overly narrow paths.
                  </p>
                )}
                <div className="flex justify-between items-center gap-3 pt-2 border-t border-[#3a4a40]/20">
                  <button
                    type="button"
                    onClick={handleCheckForGaps}
                    disabled={checkingGaps || curriculumDrafts.length === 0}
                    title="Ask AI to review this roadmap for missing prerequisite topics"
                    className="px-4 py-2 border border-primary/40 text-primary rounded-lg hover:bg-primary/10 transition-colors disabled:opacity-60"
                  >
                    {checkingGaps ? "Checking…" : "✨ Check for Gaps"}
                  </button>
                  <div className="flex gap-3">
                  <button
                    type="button"
                    onClick={() => setCurriculumDrafts(null)}
                    className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
                  >
                    Back
                  </button>
                  <button
                    type="button"
                    onClick={handleCreateClick}
                    disabled={confirmingCurriculum || curriculumDrafts.length === 0}
                    className="px-4 py-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-colors disabled:opacity-60"
                  >
                    {confirmingCurriculum
                      ? "Creating…"
                      : `Create ${curriculumDrafts.length} Learning Path${curriculumDrafts.length === 1 ? "" : "s"}`}
                  </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {showSkipReviewConfirm && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-[60]">
          <div className="bg-[#18221d] border border-amber-500/30 rounded-xl p-6 w-full max-w-sm space-y-4">
            <h3 className="text-lg font-bold text-on-surface">Create without AI review?</h3>
            <p className="text-sm text-on-surface-variant">
              This draft hasn't been checked for missing prerequisites or overly narrow learning paths.
              Create anyway, or go back and run "Check for Gaps" first?
            </p>
            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setShowSkipReviewConfirm(false)}
                className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
              >
                Go Back
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowSkipReviewConfirm(false)
                  handleConfirmCurriculum()
                }}
                className="px-4 py-2 bg-amber-500/20 text-amber-400 font-bold rounded-lg hover:bg-amber-500 hover:text-[#0f1714] transition-colors"
              >
                Create Anyway
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
