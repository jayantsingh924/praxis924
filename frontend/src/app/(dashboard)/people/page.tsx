/*
 * Praxis924 — find and follow other learners.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useState, useRef } from "react"
import Link from "next/link"
import { Search, Loader2, UserPlus, UserCheck, Users2 } from "lucide-react"
import { socialService, PublicUser } from "../../../services/social-service"
import { extractError } from "../../../services/admin-service"

export default function PeoplePage() {
  const [query, setQuery] = useState("")
  const [results, setResults] = useState<PublicUser[]>([])
  const [loading, setLoading] = useState(false)
  const [searched, setSearched] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [followBusy, setFollowBusy] = useState<Record<string, boolean>>({})
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  const runSearch = (q: string) => {
    if (q.trim().length < 2) {
      setResults([])
      setSearched(false)
      return
    }
    setLoading(true)
    setError(null)
    socialService
      .search(q.trim())
      .then((rows) => {
        setResults(rows)
        setSearched(true)
      })
      .catch((err) => setError(extractError(err, "Search failed")))
      .finally(() => setLoading(false))
  }

  const onChange = (value: string) => {
    setQuery(value)
    if (debounceRef.current) clearTimeout(debounceRef.current)
    debounceRef.current = setTimeout(() => runSearch(value), 350)
  }

  const toggleFollow = async (user: PublicUser) => {
    setFollowBusy((b) => ({ ...b, [user.id]: true }))
    try {
      if (user.is_following) {
        await socialService.unfollow(user.id)
      } else {
        await socialService.follow(user.id)
      }
      setResults((prev) => prev.map((u) => (u.id === user.id ? { ...u, is_following: !u.is_following } : u)))
    } catch (err) {
      setError(extractError(err, "Could not update follow status"))
    } finally {
      setFollowBusy((b) => ({ ...b, [user.id]: false }))
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-on-surface flex items-center gap-2">
          <Users2 className="w-6 h-6 text-primary" /> Find learners
        </h1>
        <p className="text-sm text-on-surface-variant mt-1">
          Search for other learners, follow them, and see how far they've gotten in their courses.
        </p>
      </div>

      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-on-surface-variant" />
        <input
          value={query}
          onChange={(e) => onChange(e.target.value)}
          placeholder="Search by name or email…"
          className="w-full h-11 pl-10 pr-4 bg-[#18221d] border border-[#3a4a40]/30 rounded-xl text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
        />
        {loading && <Loader2 className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 animate-spin text-primary" />}
      </div>

      {error && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>}

      {searched && !loading && results.length === 0 && !error && (
        <p className="text-sm text-on-surface-variant">No learners found for "{query}".</p>
      )}

      <div className="space-y-2">
        {results.map((user) => (
          <div key={user.id} className="flex items-center gap-3 bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-3">
            <Link href={`/people/${user.id}`} className="flex items-center gap-3 flex-1 min-w-0">
              <div className="w-10 h-10 rounded-full bg-[#115e4a]/20 flex items-center justify-center border border-primary/20 shrink-0 overflow-hidden">
                {user.avatar_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={user.avatar_url} alt="" className="w-full h-full object-cover" />
                ) : (
                  <span className="text-sm font-bold text-primary">{user.full_name.charAt(0).toUpperCase()}</span>
                )}
              </div>
              <div className="min-w-0">
                <p className="text-sm font-semibold text-on-surface truncate">{user.full_name}</p>
                {user.target_role && <p className="text-xs text-on-surface-variant truncate">{user.target_role}</p>}
              </div>
            </Link>
            <button
              onClick={() => toggleFollow(user)}
              disabled={followBusy[user.id]}
              className={`shrink-0 h-9 px-3 inline-flex items-center gap-1.5 rounded-lg text-xs font-bold transition-all disabled:opacity-60 ${
                user.is_following
                  ? "border border-[#3a4a40]/30 text-on-surface-variant hover:text-red-300 hover:border-red-500/30"
                  : "bg-primary-container text-on-primary-container hover:bg-primary"
              }`}
            >
              {followBusy[user.id] ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : user.is_following ? (
                <UserCheck className="w-3.5 h-3.5" />
              ) : (
                <UserPlus className="w-3.5 h-3.5" />
              )}
              {user.is_following ? "Following" : "Follow"}
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}
