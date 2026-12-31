/*
 * Praxis924 — Markdown lists of "**Title**: text" points, drawn by what each point is.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { AtSign, Lightbulb, Terminal, TriangleAlert, type LucideIcon } from "lucide-react"

type PointKind = "concept" | "command" | "attribute" | "name" | "tip" | "avoid"

const BOX = "rounded-lg border px-4 py-3"
/** A concept is most of every lesson, so it stays plain; what a learner looks up later stands out. */
const KINDS: Record<PointKind, { box: string; label?: string; icon?: LucideIcon; tone?: string }> = {
  concept: { box: "border-l-2 border-primary/50 py-1 pl-4" },
  command: { box: `${BOX} border-[#3a4a40]/50 bg-[#0d1512]`, label: "Command", icon: Terminal, tone: "text-primary" },
  attribute: { box: `${BOX} border-primary/25 bg-primary/[0.05]`, label: "Attribute", icon: AtSign, tone: "text-primary" },
  name: { box: `${BOX} border-[#3a4a40]/40 bg-[#18221d]/60` },
  tip: { box: `${BOX} border-emerald-500/25 bg-emerald-500/[0.07]`, label: "Tip", icon: Lightbulb, tone: "text-emerald-300" },
  avoid: { box: `${BOX} border-amber-500/25 bg-amber-500/[0.07]`, label: "Watch out", icon: TriangleAlert, tone: "text-amber-300" },
}

const COMMAND = /^(\$ )?(alembic|aws|curl|docker|docker-compose|dotnet|git|mypy|node|npm|npx|pip3?|pre-commit|pytest|python3?|ruff|uv|uvicorn)\s+\S/

const solid = (node: any): any[] => (node?.children ?? []).filter((c: any) => c.type !== "text" || c.value.trim())
const textOf = (node: any): string => (node.type === "text" ? node.value : (node.children ?? []).map(textOf).join(""))

/** Decided from the words of the point alone, so it works for every technology. */
function kindOf(title: string, hasCommand: boolean): PointKind {
  const name = title.trim().replace(/:$/, "")
  if (/^(avoid|never|don['’]?t|do not|warning|caution)\b/i.test(name)) return "avoid"
  if (/^(tips?|best practices?)\b/i.test(name)) return "tip"
  if (/^(\[[A-Z]|@\w)/.test(name)) return "attribute"
  if (hasCommand) return "command"
  // One word that is written like code: Program.cs, Ok(...), max_tokens, ActionResult<T>.
  return !/\s/.test(name) && /[_.(<]|[a-z][A-Z]/.test(name) ? "name" : "concept"
}

/** Marks each top-level list whose items all open with a bold title, so it is drawn as points.
 * It only marks: the text is parsed and rendered once, like any other Markdown, so a paragraph,
 * code block or nested list between or inside the points cannot be lost (Content Integrity First,
 * docs/architecture/architecture-principles.md A5). */
export function markPointCards() {
  return (tree: any) => {
    for (const list of tree.children) {
      if (list.tagName !== "ul" && list.tagName !== "ol") continue
      const items = solid(list).filter((c) => c.tagName === "li")
      const leads = items.map((li) => (solid(li)[0]?.tagName === "p" ? solid(li)[0] : li))
      if (items.length < 2 || !leads.every((lead) => solid(lead)[0]?.tagName === "strong")) continue
      list.properties.dataCards = true
      items.forEach((li, i) => {
        const title = solid(leads[i])[0]
        const commands = solid(leads[i]).filter((c) => c.tagName === "code" && COMMAND.test(textOf(c)))
        li.properties.dataCard = kindOf(textOf(title), commands.length > 0)
        // A numbered step keeps its number.
        if (list.tagName === "ol") li.properties.dataNumber = (Number(list.properties.start) || 1) + i
        // The title gets a line of its own, so the ":" or dash after it must not open the next one.
        const after = leads[i].children[leads[i].children.indexOf(title) + 1]
        if (after?.type === "text") after.value = after.value.replace(/^\s*[:—–-](\s+|$)/, "")
        // A point that opens with its command shows it on a line of its own, like a terminal.
        const opening = solid(leads[i])[1]
        for (const c of commands) c.properties.dataCommand = c === opening ? "line" : "inline"
      })
    }
  }
}

export function PointCard({ kind, number, children }: { kind: string; number?: number; children: React.ReactNode }) {
  const { box, label, icon: Icon, tone } = KINDS[kind as PointKind] ?? KINDS.concept
  const mono = kind === "attribute" || kind === "name"
  return (
    <li data-kind={kind} className={`flex items-start gap-3 ${box}`}>
      {number !== undefined && (
        <span data-chrome className="mt-0.5 grid h-6 min-w-6 shrink-0 place-items-center rounded-md bg-primary/10 px-1 text-xs font-bold text-primary">
          {number}
        </span>
      )}
      <div className="min-w-0 flex-1">
        {label && Icon && (
          <span data-chrome className={`mb-1 flex items-center gap-1.5 text-xs font-semibold ${tone}`}>
            <Icon className="h-3.5 w-3.5" aria-hidden="true" /> {label}
          </span>
        )}
        <div className={`text-[15px] leading-7 text-on-surface-variant [overflow-wrap:anywhere] [&>p]:!mb-0 [&>p+*]:mt-2 [&>:is(ul,ol)]:mt-1.5 [&>strong:first-child]:block [&>strong:first-child]:text-base [&>strong:first-child]:font-bold [&>p:first-child>strong:first-child]:block [&>p:first-child>strong:first-child]:text-base [&>p:first-child>strong:first-child]:font-bold ${mono ? "[&>strong:first-child]:font-mono [&>p:first-child>strong:first-child]:font-mono" : ""}`}>
          {children}
        </div>
      </div>
    </li>
  )
}
