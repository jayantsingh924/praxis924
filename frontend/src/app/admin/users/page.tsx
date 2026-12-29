/*
 * Praxis924 — admin: User management (list, create, edit roles, activate, delete).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { useRouter } from "next/navigation"
import {
  Users, UserPlus, Search, ShieldCheck, User as UserIcon, Trash2, Check, X, Loader2,
} from "lucide-react"
import {
  adminUsersService, ManagedUser, UserRole, UserStats,
} from "@/domains/identity/api/admin-users-service"
import { extractError } from "@/shared/api/errors"
import { useAuthStore } from "@/shared/session/use-auth-store"

const PAGE_SIZE = 25

type RoleFilter = "" | UserRole
type StatusFilter = "" | "active" | "inactive"

export default function AdminUsersPage() {
  const router = useRouter()
  const { user: me } = useAuthStore()
  const [items, setItems] = useState<ManagedUser[]>([])
  const [total, setTotal] = useState(0)
  const [stats, setStats] = useState<UserStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [q, setQ] = useState("")
  const [roleFilter, setRoleFilter] = useState<RoleFilter>("")
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("")
  const [onlineOnly, setOnlineOnly] = useState(false)
  const [page, setPage] = useState(0)

  const [busyId, setBusyId] = useState<string | null>(null)
  const [showCreate, setShowCreate] = useState(false)
  const loadSeqRef = useRef(0)

  const load = useCallback(async () => {
    // Sequence guard: the debounce clears the timer but not an in-flight
    // request — a slow stale response must not overwrite fresher data.
    const seq = ++loadSeqRef.current
    setLoading(true)
    try {
      const params = {
        q: q.trim() || undefined,
        role: roleFilter || undefined,
        is_active: statusFilter === "" ? undefined : statusFilter === "active",
        is_online: onlineOnly ? true : undefined,
        skip: page * PAGE_SIZE,
        limit: PAGE_SIZE,
      }
      const [res, s] = await Promise.all([
        adminUsersService.list(params),
        adminUsersService.stats().catch(() => null),
      ])
      if (seq !== loadSeqRef.current) return
      setItems(res.items)
      setTotal(res.total)
      if (s) setStats(s)
      setError(null)
      // Deleting/filtering away the last row of the last page leaves `page`
      // pointing past the end — clamp back so the table isn't empty.
      if (page > 0 && res.total <= page * PAGE_SIZE) {
        setPage(Math.max(0, Math.ceil(res.total / PAGE_SIZE) - 1))
      }
    } catch (err) {
      if (seq === loadSeqRef.current) setError(extractError(err, "Failed to load users"))
    } finally {
      if (seq === loadSeqRef.current) setLoading(false)
    }
  }, [q, roleFilter, statusFilter, onlineOnly, page])

  // Fetch immediately on mount; debounce only on subsequent filter changes —
  // otherwise this page's first open always eats an extra 250ms it doesn't
  // need, which is what made it feel slower to open than every other admin
  // list page (none of which debounce their initial fetch).
  const isFirstLoad = useRef(true)
  useEffect(() => {
    if (isFirstLoad.current) {
      isFirstLoad.current = false
      load()
      return
    }
    const t = setTimeout(load, 250)
    return () => clearTimeout(t)
  }, [load])

  const mutate = async (id: string, fn: () => Promise<unknown>) => {
    setBusyId(id)
    setError(null)
    try {
      await fn()
      await load()
    } catch (err) {
      setError(extractError(err, "Action failed"))
    } finally {
      setBusyId(null)
    }
  }

  // One stray click must never hand out or take away access, so both ask first — like Delete.
  // Re-activating someone removes nothing and stays one click.
  const toggleRole = (u: ManagedUser) => {
    const who = `${u.full_name} (${u.email})`
    if (!confirm(u.role === "admin"
      ? `Remove admin access from ${who}? They will become a learner.`
      : `Make ${who} an admin? They will be able to manage all content and users.`)) return
    mutate(u.id, () =>
      adminUsersService.update(u.id, { role: u.role === "admin" ? "user" : "admin" })
    )
  }
  const toggleActive = (u: ManagedUser) => {
    if (u.is_active && !confirm(`Deactivate ${u.full_name} (${u.email})? They will not be able to sign in until you activate them again.`)) return
    mutate(u.id, () => adminUsersService.update(u.id, { is_active: !u.is_active }))
  }
  const removeUser = (u: ManagedUser) => {
    if (!confirm(`Delete ${u.full_name} (${u.email})? This cannot be undone.`)) return
    mutate(u.id, () => adminUsersService.remove(u.id))
  }

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-on-surface">Users</h1>
          <p className="text-on-surface-variant text-sm mt-1">
            Manage registered accounts — create admins, change roles, activate/deactivate, or remove users.
          </p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="h-10 px-4 inline-flex items-center justify-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all w-fit"
        >
          <UserPlus className="w-4 h-4" /> Add user
        </button>
      </div>

      {/* Stat tiles. "Online now" replaced the old "Active" tile — `active` is an
          account-enabled flag that equals `total` for any install that has never
          deactivated anyone (a rare admin action), so it duplicated Total instead
          of adding information. Online-right-now genuinely varies moment to
          moment, using the same presence signal as the "Online only" filter
          below. "Inactive" is relabelled "Deactivated" so it isn't misread as
          the engagement sense of "inactive" now that Online is on the same row. */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <StatTile label="Total users" value={stats.total} />
          <StatTile label="Admins" value={stats.admins} />
          <StatTile label="Online now" value={stats.online_now} live />
          <StatTile label="Deactivated" value={stats.inactive} />
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-col md:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-on-surface-variant" />
          <input
            value={q}
            onChange={(e) => { setPage(0); setQ(e.target.value) }}
            placeholder="Search by name or email…"
            className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg pl-10 pr-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
          />
        </div>
        <select
          value={roleFilter}
          onChange={(e) => { setPage(0); setRoleFilter(e.target.value as RoleFilter) }}
          className="h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
        >
          <option value="">All roles</option>
          <option value="admin">Admins</option>
          <option value="user">Learners</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => { setPage(0); setStatusFilter(e.target.value as StatusFilter) }}
          className="h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
        >
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="inactive">Inactive</option>
        </select>
        <label className="h-11 flex items-center gap-2 px-3 rounded-lg border border-[#3a4a40]/30 text-on-surface-variant cursor-pointer select-none">
          <input
            type="checkbox"
            checked={onlineOnly}
            onChange={(e) => { setPage(0); setOnlineOnly(e.target.checked) }}
            className="accent-primary"
          />
          Online only
        </label>
      </div>

      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>
      )}

      {/* Table */}
      {loading ? (
        <p className="text-on-surface-variant text-sm">Loading…</p>
      ) : items.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <Users className="w-10 h-10 mx-auto mb-3 opacity-50" />
          No users match these filters.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-[#3a4a40]/20">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-[#18221d] text-on-surface-variant text-xs uppercase tracking-wider">
                <th className="text-left font-medium px-4 py-3">User</th>
                <th className="text-left font-medium px-4 py-3">Role</th>
                <th className="text-left font-medium px-4 py-3">Status</th>
                <th className="text-left font-medium px-4 py-3 hidden md:table-cell">Joined</th>
                <th className="text-right font-medium px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((u) => {
                const isSelf = me?.id === u.id
                const busy = busyId === u.id
                return (
                  <tr
                    key={u.id}
                    onClick={() => router.push(`/admin/users/${u.id}`)}
                    title="View profile & progress"
                    className="border-t border-[#3a4a40]/10 hover:bg-[#18221d]/60 cursor-pointer"
                  >
                    <td className="px-4 py-3">
                      <div className="font-medium text-on-surface flex items-center gap-1.5">
                        <span
                          title={u.is_online ? "Online" : "Offline"}
                          className={`inline-block w-2 h-2 rounded-full ${
                            u.is_online ? "bg-emerald-400" : "bg-[#3a4a40]"
                          }`}
                        />
                        {u.full_name}
                        {isSelf && <span className="ml-2 text-[10px] text-primary">(you)</span>}
                      </div>
                      <div className="text-xs text-on-surface-variant">{u.email}</div>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded ${
                          u.role === "admin"
                            ? "text-primary bg-primary/10"
                            : "text-on-surface-variant bg-[#0f1714]"
                        }`}
                      >
                        {u.role === "admin" ? <ShieldCheck className="w-3 h-3" /> : <UserIcon className="w-3 h-3" />}
                        {u.role === "admin" ? "Admin" : "Learner"}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {u.is_active ? (
                        <span className="text-[11px] text-emerald-300 bg-emerald-500/10 px-2 py-0.5 rounded">Active</span>
                      ) : (
                        <span className="text-[11px] text-amber-300 bg-amber-500/10 px-2 py-0.5 rounded">Inactive</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-on-surface-variant hidden md:table-cell">
                      {new Date(u.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3" onClick={(e) => e.stopPropagation()}>
                      <div className="flex items-center justify-end gap-1.5">
                        {busy && <Loader2 className="w-4 h-4 animate-spin text-on-surface-variant" />}
                        <button
                          onClick={() => toggleRole(u)}
                          disabled={busy || isSelf}
                          title={isSelf ? "You can't change your own role" : u.role === "admin" ? "Demote to learner" : "Promote to admin"}
                          className="text-xs px-2.5 py-1.5 rounded-md border border-[#3a4a40]/30 text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all disabled:opacity-40"
                        >
                          {u.role === "admin" ? "Demote" : "Make admin"}
                        </button>
                        <button
                          onClick={() => toggleActive(u)}
                          disabled={busy || isSelf}
                          title={isSelf ? "You can't deactivate yourself" : u.is_active ? "Deactivate" : "Activate"}
                          className="text-xs px-2 py-1.5 rounded-md border border-[#3a4a40]/30 text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all disabled:opacity-40"
                        >
                          {u.is_active ? <X className="w-3.5 h-3.5" /> : <Check className="w-3.5 h-3.5" />}
                        </button>
                        <button
                          onClick={() => removeUser(u)}
                          disabled={busy || isSelf}
                          title={isSelf ? "You can't delete yourself" : "Delete user"}
                          className="text-xs px-2 py-1.5 rounded-md border border-red-500/20 text-red-300 hover:bg-red-500/10 transition-all disabled:opacity-40"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Pagination */}
      {total > PAGE_SIZE && (
        <div className="flex items-center justify-between text-sm text-on-surface-variant">
          <span>
            {page * PAGE_SIZE + 1}–{Math.min((page + 1) * PAGE_SIZE, total)} of {total}
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              disabled={page === 0}
              className="px-3 py-1.5 rounded-md border border-[#3a4a40]/30 hover:bg-[#1d2a23] disabled:opacity-40"
            >
              Prev
            </button>
            <span>{page + 1} / {totalPages}</span>
            <button
              onClick={() => setPage((p) => (p + 1 < totalPages ? p + 1 : p))}
              disabled={page + 1 >= totalPages}
              className="px-3 py-1.5 rounded-md border border-[#3a4a40]/30 hover:bg-[#1d2a23] disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      )}

      {showCreate && (
        <CreateUserModal
          onClose={() => setShowCreate(false)}
          onCreated={() => {
            setShowCreate(false)
            // If not on page 0, setPage(0) re-creates `load` and the debounce
            // effect refetches; calling the stale `load` here would use the old
            // page. On page 0 nothing changes, so call load directly.
            if (page === 0) load()
            else setPage(0)
          }}
        />
      )}
    </div>
  )
}

function StatTile({ label, value, live }: { label: string; value: number; live?: boolean }) {
  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
      <div className="flex items-center gap-2">
        {/* Same emerald dot the list rows use for is_online, so "live" reads as
            the same signal wherever it shows up on this page. */}
        {live && <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse shrink-0" />}
        <div className="text-2xl font-bold text-on-surface">{value}</div>
      </div>
      <div className="text-xs text-on-surface-variant mt-0.5">{label}</div>
    </div>
  )
}

function CreateUserModal({ onClose, onCreated }: { onClose: () => void; onCreated: () => void }) {
  const [email, setEmail] = useState("")
  const [fullName, setFullName] = useState("")
  const [password, setPassword] = useState("")
  const [role, setRole] = useState<UserRole>("user")
  const [saving, setSaving] = useState(false)
  const [err, setErr] = useState<string | null>(null)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!email.trim() || !fullName.trim() || password.length < 8) {
      setErr("Name, a valid email, and a password of at least 8 characters are required.")
      return
    }
    setSaving(true)
    setErr(null)
    try {
      await adminUsersService.create({
        email: email.trim(),
        full_name: fullName.trim(),
        password,
        role,
      })
      onCreated()
    } catch (e2) {
      setErr(extractError(e2, "Failed to create user"))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center bg-black/60 p-4" onClick={onClose}>
      <form
        onSubmit={submit}
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-md max-h-[90vh] overflow-y-auto bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 space-y-4"
      >
        <div className="flex items-center gap-2">
          <UserPlus className="w-5 h-5 text-primary" />
          <h2 className="text-lg font-bold text-on-surface">Create user</h2>
        </div>

        <div className="space-y-1.5">
          <label className="text-xs uppercase tracking-wider text-on-surface-variant">Full name</label>
          <input
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
          />
        </div>
        <div className="space-y-1.5">
          <label className="text-xs uppercase tracking-wider text-on-surface-variant">Email</label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
          />
        </div>
        <div className="space-y-1.5">
          <label className="text-xs uppercase tracking-wider text-on-surface-variant">Password (min 8 chars)</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
          />
        </div>
        <div className="space-y-1.5">
          <label className="text-xs uppercase tracking-wider text-on-surface-variant">Role</label>
          <select
            value={role}
            onChange={(e) => setRole(e.target.value as UserRole)}
            className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
          >
            <option value="user">Learner</option>
            <option value="admin">Admin</option>
          </select>
        </div>

        {err && <div className="text-sm text-red-400">{err}</div>}

        <div className="flex items-center justify-end gap-2 pt-1">
          <button
            type="button"
            onClick={onClose}
            className="h-10 px-4 rounded-lg border border-[#3a4a40]/30 text-on-surface hover:bg-[#1d2a23] transition-all"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={saving}
            className="h-10 px-5 inline-flex items-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-60"
          >
            {saving && <Loader2 className="w-4 h-4 animate-spin" />} Create
          </button>
        </div>
      </form>
    </div>
  )
}
