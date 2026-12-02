/*
 * Praxis924 — choose the Domain a learning path belongs to.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useMemo } from "react"
import { buildDomainTree, type Domain, type DomainNode } from "../../../services/admin-service"

/**
 * Flatten the tree into indented options, depth-first.
 *
 * Kept as a separate pure function on purpose: it is the seam a searchable tree
 * picker drops into later. At 500+ domains a flat `<select>` stops being usable,
 * but everything around it — the value contract, the default, the D9 filtering —
 * stays identical, so only this rendering step has to change.
 */
export function flattenForPicker(
  tree: DomainNode[],
  isSelectable: (node: DomainNode) => boolean,
): Array<{ id: string; label: string; selectable: boolean }> {
  const out: Array<{ id: string; label: string; selectable: boolean }> = []
  const walk = (nodes: DomainNode[]) => {
    for (const n of nodes) {
      out.push({
        id: n.id,
        label: `${"  ".repeat(n.depth)}${n.depth > 0 ? "└ " : ""}${n.name}`,
        selectable: isSelectable(n),
      })
      walk(n.children)
    }
  }
  walk(tree)
  return out
}

/**
 * The technology's default landing domain — `Core` — matching the backend's
 * `get_or_create_default_domain`. Falls back to the first top-level domain so a
 * technology whose Core was renamed or removed still gets a sensible default.
 */
export function defaultDomainId(domains: Domain[]): string | null {
  const topLevel = domains.filter((d) => !d.parent_domain_id)
  const core = topLevel.find((d) => d.slug === "core") ?? topLevel.find((d) => d.kind === "core")
  return (core ?? topLevel[0])?.id ?? null
}

export function DomainPicker({
  domains,
  value,
  onChange,
  /** Domains that already hold sub-domains cannot also hold learning paths (D9). */
  disableBranches = true,
  label = "Domain",
  id = "domain-picker",
}: {
  domains: Domain[]
  value: string | null
  onChange: (domainId: string) => void
  disableBranches?: boolean
  label?: string
  id?: string
}) {
  const options = useMemo(() => {
    const tree = buildDomainTree(domains)
    return flattenForPicker(tree, (node) => !disableBranches || node.children.length === 0)
  }, [domains, disableBranches])

  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="text-xs uppercase tracking-wider text-on-surface-variant">
        {label}
      </label>
      <select
        id={id}
        data-testid="domain-picker"
        value={value ?? ""}
        onChange={(e) => onChange(e.target.value)}
        disabled={options.length === 0}
        className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary disabled:opacity-50"
      >
        {options.length === 0 && <option value="">No domains yet — create one first</option>}
        {options.map((o) => (
          <option key={o.id} value={o.id} disabled={!o.selectable}>
            {o.label}
            {!o.selectable ? " (holds sub-domains)" : ""}
          </option>
        ))}
      </select>
    </div>
  )
}
