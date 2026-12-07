/*
 * Praxis924 — public contact form API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

export type ContactTopic = "general" | "bug" | "content" | "contribute" | "partnership"

export interface ContactCreate {
  name: string
  email: string
  topic: ContactTopic
  message: string
  /** Honeypot — must stay empty. Real users never see the field that fills this. */
  website?: string
}

export interface ContactAccepted {
  ok: boolean
  message: string
}

export const contactService = {
  // The endpoint is public, but apiClient still attaches a JWT when one exists,
  // which is what lets the backend attribute a message to a logged-in account.
  submit: (data: ContactCreate): Promise<ContactAccepted> =>
    apiClient.post("/contact", data).then((r) => r.data),
}
