/*
 * Praxis924 — "Share on Instagram" for a journal post: previews the ready-made slides,
 * hands them to the phone's share sheet (or a zip on desktop), and copies the caption.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { Check, Copy, Download, Instagram, Loader2, Share2 } from "lucide-react"
import { Modal } from "@/shared/ui/modal"

type Props = { slug: string; title: string; slides: string[]; caption: string }

function save(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement("a")
  a.href = url
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 10_000)
}

export function SharePost(props: Props) {
  const [open, setOpen] = useState(false)
  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl font-bold text-sm bg-primary-container text-on-primary-container hover:bg-primary transition-all active:scale-[0.98]"
      >
        <Instagram className="w-4 h-4" />
        Share on Instagram
      </button>
      {open && <ShareModal {...props} onClose={() => setOpen(false)} />}
    </>
  )
}

function ShareModal({ slug, title, slides, caption, onClose }: Props & { onClose: () => void }) {
  // Fetched as soon as the modal opens: navigator.share() must run directly inside the tap,
  // and Safari rejects it if the files are still downloading at that point.
  const [files, setFiles] = useState<File[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    const abort = new AbortController()
    Promise.all(
      slides.map(async (url, i) => {
        const res = await fetch(url, { signal: abort.signal })
        if (!res.ok) throw new Error(`Slide ${i + 1} returned ${res.status}`)
        return new File([await res.blob()], `praxis924-${slug}-${i + 1}.png`, { type: "image/png" })
      }),
    )
      .then(setFiles)
      .catch(() => {
        if (!abort.signal.aborted) setError("The images didn't load. Close this and try again.")
      })
    return () => abort.abort()
  }, [slides, slug])

  const canShare = !!files && typeof navigator.canShare === "function" && navigator.canShare({ files })

  const copyCaption = async () => {
    try {
      await navigator.clipboard.writeText(caption)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      setError("Your browser blocked copying. Select the caption text and copy it by hand.")
    }
  }

  const share = async () => {
    if (!files) return
    try {
      await navigator.share({ files })
    } catch (e) {
      // Closing the share sheet rejects with AbortError. That is a choice, not a failure.
      if ((e as Error).name !== "AbortError") setError("Sharing didn't work. Download the images instead.")
    }
  }

  const download = async () => {
    if (!files) return
    const { zipSync, strToU8 } = await import("fflate")
    const entries: Record<string, Uint8Array> = { "caption.txt": strToU8(caption) }
    for (const f of files) entries[f.name] = new Uint8Array(await f.arrayBuffer())
    // PNGs are already compressed, so level 0 only bundles them.
    const zip = zipSync(entries, { level: 0 })
    save(new Blob([zip as Uint8Array<ArrayBuffer>], { type: "application/zip" }), `praxis924-${slug}.zip`)
  }

  const primary = "inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl font-bold text-sm bg-primary-container text-on-primary-container hover:bg-primary disabled:opacity-60 transition-colors"
  const secondary = "inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl font-bold text-sm border border-outline-variant text-on-surface hover:bg-surface-container-high disabled:opacity-60 transition-colors"

  return (
    <Modal
      onClose={onClose}
      title={`Share "${title}"`}
      icon={<Instagram className="w-4 h-4 text-primary shrink-0" />}
      maxWidthClass="max-w-3xl"
      footer={
        <div className="flex flex-col sm:flex-row sm:justify-end gap-2.5">
          {error && <p role="alert" className="text-sm text-error sm:mr-auto self-center">{error}</p>}
          <button onClick={download} disabled={!files} className={canShare ? secondary : primary}>
            {!files && !error ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
            Download all ({slides.length})
          </button>
          {canShare && (
            <button onClick={share} className={primary}>
              <Share2 className="w-4 h-4" /> Share images
            </button>
          )}
        </div>
      }
    >
      <div className="space-y-6">
        <div
          tabIndex={0}
          role="group"
          aria-label={`${slides.length} slides, scroll sideways`}
          className="flex gap-3 overflow-x-auto snap-x snap-mandatory scroll-px-5 pb-3 -mx-5 px-5"
        >
          {slides.map((src, i) => (
            // eslint-disable-next-line @next/next/no-img-element -- must be the exact file being shared
            <img
              key={src}
              src={src}
              alt={`Slide ${i + 1} of ${slides.length}`}
              width={1080}
              height={1350}
              className="snap-start shrink-0 w-[240px] h-auto rounded-xl border border-outline-variant/40"
            />
          ))}
        </div>

        <div>
          <div className="flex items-center justify-between gap-3 mb-2">
            <h4 className="text-sm font-bold text-on-surface">Caption</h4>
            <button
              onClick={copyCaption}
              className="inline-flex items-center gap-1.5 text-sm font-bold text-primary hover:underline underline-offset-4"
            >
              {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
              {copied ? "Copied" : "Copy caption"}
            </button>
          </div>
          <p className="whitespace-pre-line break-words text-sm leading-relaxed text-on-surface-variant bg-surface rounded-xl border border-outline-variant/40 p-4">
            {caption}
          </p>
        </div>

        <p className="text-sm text-on-surface-variant">
          Copy the caption first. Then add the images to one Instagram post, in order, and paste it.
        </p>
      </div>
    </Modal>
  )
}
