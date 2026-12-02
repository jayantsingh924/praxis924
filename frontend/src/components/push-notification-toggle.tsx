/*
 * Praxis924 — profile settings toggle to opt in/out of Web Push notifications
 * (new follower, achievement unlocked, streak reminders).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { Bell, BellOff, Loader2 } from "lucide-react"
import { pushService } from "../services/push-service"

function urlBase64ToUint8Array(base64: string): BufferSource {
  const padding = "=".repeat((4 - (base64.length % 4)) % 4)
  const base64Safe = (base64 + padding).replace(/-/g, "+").replace(/_/g, "/")
  const raw = atob(base64Safe)
  return Uint8Array.from(Array.from(raw).map((c) => c.charCodeAt(0))) as BufferSource
}

export function PushNotificationToggle() {
  const [supported, setSupported] = useState(false)
  const [subscribed, setSubscribed] = useState(false)
  const [loading, setLoading] = useState(false)
  const [vapidKey, setVapidKey] = useState<string | null>(null)

  useEffect(() => {
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) return
    setSupported(true)

    pushService.getVapidPublicKey().then((key) => {
      if (!key) return // push not configured server-side yet
      setVapidKey(key)
    }).catch(() => {})

    navigator.serviceWorker.ready.then((registration) =>
      registration.pushManager.getSubscription().then((sub) => setSubscribed(sub !== null))
    )
  }, [])

  const enable = async () => {
    if (!vapidKey) return
    setLoading(true)
    try {
      const permission = await Notification.requestPermission()
      if (permission !== "granted") return
      const registration = await navigator.serviceWorker.ready
      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(vapidKey),
      })
      await pushService.subscribe(subscription.toJSON() as PushSubscriptionJSON)
      setSubscribed(true)
    } finally {
      setLoading(false)
    }
  }

  const disable = async () => {
    setLoading(true)
    try {
      const registration = await navigator.serviceWorker.ready
      const subscription = await registration.pushManager.getSubscription()
      if (subscription) {
        await pushService.unsubscribe(subscription.endpoint)
        await subscription.unsubscribe()
      }
      setSubscribed(false)
    } finally {
      setLoading(false)
    }
  }

  if (!supported || !vapidKey) return null

  return (
    <section className="p-6 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 flex items-center justify-between gap-3">
      <div className="flex items-center gap-2 min-w-0">
        {subscribed ? <Bell className="w-4 h-4 text-primary shrink-0" /> : <BellOff className="w-4 h-4 text-on-surface-variant shrink-0" />}
        <div className="min-w-0">
          <p className="text-sm font-semibold text-on-surface">Push notifications</p>
          <p className="text-xs text-on-surface-variant truncate">
            New followers, achievements, and streak reminders.
          </p>
        </div>
      </div>
      <button
        type="button"
        onClick={subscribed ? disable : enable}
        disabled={loading}
        className={`shrink-0 inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-colors disabled:opacity-50 ${
          subscribed
            ? "bg-[#233029] text-on-surface-variant hover:text-on-surface"
            : "bg-primary text-[#04261b] hover:opacity-90"
        }`}
      >
        {loading && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
        {subscribed ? "Turn off" : "Turn on"}
      </button>
    </section>
  )
}
