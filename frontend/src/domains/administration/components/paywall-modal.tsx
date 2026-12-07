/*
 * Praxis924 — app-wide paywall shown when a 402 subscription_required lands.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Driven by use-paywall-store (the api-client interceptor opens it). Mounted once
 * in the dashboard layout. Inert until SUBSCRIPTION_ENFORCED is on — no 402, no open.
 */
"use client"

import { useRouter } from "next/navigation"
import { Lock } from "lucide-react"
import { Modal } from "@/shared/ui/modal"
import { usePaywallStore } from "@/shared/store/use-paywall-store"

export function PaywallModal() {
  const router = useRouter()
  const open = usePaywallStore((s) => s.open)
  const hide = usePaywallStore((s) => s.hide)

  if (!open) return null

  return (
    <Modal
      onClose={hide}
      title="Subscription required"
      icon={<Lock className="w-4 h-4 text-primary" />}
      footer={
        <div className="flex gap-2 justify-end">
          <button
            onClick={hide}
            className="px-3 py-2 text-sm rounded-lg text-on-surface-variant hover:bg-[#233029] transition-colors"
          >
            Not now
          </button>
          <button
            onClick={() => { hide(); router.push("/billing") }}
            className="px-4 py-2 text-sm font-semibold rounded-lg bg-primary text-black hover:bg-primary/90 transition-colors"
          >
            View plans
          </button>
        </div>
      }
    >
      <p className="text-sm text-on-surface-variant leading-relaxed">
        Your free trial has ended, or you don't have an active subscription. Subscribe to keep
        learning — full curriculum, practice, coding challenges, and Lucy.
      </p>
    </Modal>
  )
}
