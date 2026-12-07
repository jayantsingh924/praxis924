/*
 * Praxis924 — Markdown renderer (dark-theme styled, no typography plugin needed).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"
import { Check, Copy, Sparkles, ChevronUp, ChevronDown, Info, TriangleAlert, Lightbulb, Zap, Code2 } from "lucide-react"
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter"
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism"
import { streamPost } from "@/shared/api/stream"
import { LessonVisual } from "./lesson-visuals"

/** Recursively flatten a React node tree to its plain text — used only to sniff
 * a blockquote's leading label ("Note:", "Warning:", ...), never for rendering. */
function nodeToText(node: React.ReactNode): string {
  if (node === null || node === undefined || typeof node === "boolean") return ""
  if (typeof node === "string" || typeof node === "number") return String(node)
  if (Array.isArray(node)) return node.map(nodeToText).join("")
  if (typeof node === "object" && "props" in (node as any)) {
    return nodeToText((node as any).props?.children)
  }
  return ""
}

type CalloutKind = "note" | "warning" | "tip" | "tldr"

const CALLOUT_STYLES: Record<CalloutKind, { icon: typeof Info; box: string; icon_cls: string }> = {
  note: { icon: Info, box: "border-blue-500/25 bg-blue-500/[0.07]", icon_cls: "text-blue-400" },
  warning: { icon: TriangleAlert, box: "border-amber-500/25 bg-amber-500/[0.07]", icon_cls: "text-amber-400" },
  tip: { icon: Lightbulb, box: "border-emerald-500/25 bg-emerald-500/[0.07]", icon_cls: "text-emerald-400" },
  tldr: { icon: Zap, box: "border-primary/25 bg-primary/[0.07]", icon_cls: "text-primary" },
}

/** "Note:" / "Warning:" / "Tip:" / "TL;DR:" at the very start of a blockquote
 * (the convention lesson-generation prompts are instructed to use) -> callout kind. */
function detectCalloutKind(children: React.ReactNode): CalloutKind | null {
  const text = nodeToText(children).trim()
  const match = text.match(/^(Note|Warning|Tip|TL;DR)\s*:/i)
  if (!match) return null
  const key = match[1].toLowerCase().replace(";", "") as CalloutKind
  return key in CALLOUT_STYLES ? key : null
}

/** Renders a fenced ```mermaid block as an SVG diagram (dynamically imported —
 * mermaid touches the DOM, so it must never run during SSR). */
function MermaidDiagram({ code }: { code: string }) {
  const [svg, setSvg] = useState<string | null>(null)
  const [error, setError] = useState(false)
  const idRef = useRef(`mermaid-${Math.random().toString(36).slice(2)}`)

  useEffect(() => {
    let cancelled = false
    setSvg(null)
    setError(false)
    import("mermaid").then(async (mod) => {
      try {
        const mermaid = mod.default
        mermaid.initialize({ startOnLoad: false, theme: "dark", securityLevel: "strict", fontFamily: "inherit" })
        const { svg: rendered } = await mermaid.render(idRef.current, code)
        if (!cancelled) setSvg(rendered)
      } catch {
        if (!cancelled) setError(true)
      }
    })
    return () => { cancelled = true }
  }, [code])

  if (error) {
    return (
      <div className="my-4 rounded-lg border border-red-500/20 bg-red-500/5 px-3 py-2 text-xs text-red-400">
        Couldn't render this diagram.
      </div>
    )
  }
  if (!svg) {
    return <div className="my-4 h-28 rounded-xl border border-[#3a4a40]/30 bg-[#0d1512] animate-pulse" />
  }
  return (
    <div
      className="group my-4 flex justify-center overflow-x-auto rounded-xl border border-[#3a4a40]/40 bg-[#0d1512] p-4 [&_svg]:max-w-full"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  )
}

// Normalize common language aliases to what Prism understands.
const LANG_ALIASES: Record<string, string> = {
  py: "python", js: "javascript", jsx: "jsx", ts: "typescript", tsx: "tsx",
  sh: "bash", shell: "bash", zsh: "bash", yml: "yaml", "": "text", code: "text",
}

// A short inline example (a one-liner, a 3-4 line snippet) reads fine inline — collapsing
// it would cost a click to see something that was never intimidating. A big worked
// example is the thing that reads as a wall of code before the learner has even decided
// to engage with it. This is the line where a block crosses from "illustration" to
// "the thing you'd want to size up before diving in".
const LARGE_CODE_LINE_THRESHOLD = 8

/** Fenced code block with a language header, copy button, syntax highlighting + line numbers.
 * `explainable` gates the AI "Explain code" footer (needs an authed backend) — off on
 * public pages like the blog, where an anonymous visitor can't call the endpoint.
 *
 * `collapsible` (default false — every EXISTING caller keeps today's always-open
 * behavior unchanged) opts a surface into collapsing blocks longer than
 * `LARGE_CODE_LINE_THRESHOLD` behind a compact "Example Code · Show code" row.
 * Deliberately NOT the default: Lucy chat re-fetches the persisted message after
 * every turn (`chat/page.tsx`'s `loadSession`, which swaps the temp id for the real
 * one), which remounts this component — a block that streamed in open would flip
 * to freshly-collapsed the instant the turn finished, reading as a glitch rather
 * than a deliberate state. Enable this ONLY on static, fully-loaded content (the
 * lesson viewer's own sections), never on anything that re-renders mid-stream. */
function CodeBlock({ className, children, explainable = true, collapsible = false }: { className?: string; children: React.ReactNode; explainable?: boolean; collapsible?: boolean }) {
  const [copied, setCopied] = useState(false)
  const [explaining, setExplaining] = useState(false)
  const [explanation, setExplanation] = useState("")
  const [showExplanation, setShowExplanation] = useState(false)

  const raw = (className || "").replace("language-", "").trim().toLowerCase()
  const lang = LANG_ALIASES[raw] ?? (raw || "text")
  const label = raw && raw !== "code" ? raw : "code"
  const text = String(children).replace(/\n$/, "")
  const lineCount = text.split("\n").length
  const isLarge = collapsible && lineCount > LARGE_CODE_LINE_THRESHOLD
  const [codeOpen, setCodeOpen] = useState(!isLarge)

  const copy = () => {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    }
  }

  const explain = async () => {
    if (showExplanation) {
      setShowExplanation(false)
      return
    }
    setShowExplanation(true)
    if (explanation) return  // already fetched, just re-show
    setExplaining(true)
    setExplanation("")
    try {
      await streamPost("/content/explain-code", { code: text, language: lang }, (token) => {
        setExplanation((prev) => prev + token)
      })
    } catch {
      setExplanation("_Unable to explain code — please try again._")
    } finally {
      setExplaining(false)
    }
  }

  if (!codeOpen) {
    return (
      <button
        onClick={() => setCodeOpen(true)}
        className="group my-4 flex w-full items-center gap-3 rounded-xl border border-[#3a4a40]/40 bg-[#0d1512] px-4 py-3 text-left transition-colors hover:border-primary/30"
      >
        <span className="grid w-8 h-8 shrink-0 place-items-center rounded-lg bg-primary/10">
          <Code2 className="w-4 h-4 text-primary" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block text-sm font-semibold text-on-surface">Example Code</span>
          <span className="block text-xs text-on-surface-variant">{lineCount} lines · {label}</span>
        </span>
        <span className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold text-primary">
          <ChevronDown className="w-3.5 h-3.5" /> Show code
        </span>
      </button>
    )
  }

  return (
    <div className="group my-4 rounded-xl border border-[#3a4a40]/40 bg-[#0d1512] overflow-hidden shadow-[0_8px_30px_-14px_rgba(0,0,0,0.6)] transition-colors hover:border-primary/30">
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-2 bg-[#131c17] border-b border-[#3a4a40]/30 text-xs">
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-red-500/70 inline-block" />
          <span className="w-2.5 h-2.5 rounded-full bg-yellow-500/70 inline-block" />
          <span className="w-2.5 h-2.5 rounded-full bg-green-500/70 inline-block" />
          <span className="ml-2 font-mono uppercase tracking-wider text-on-surface-variant">{label}</span>
        </div>
        <button
          onClick={copy}
          className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-[#233029] text-on-surface-variant opacity-70 group-hover:opacity-100 hover:text-on-surface hover:bg-[#2a382f] transition-all active:scale-95"
        >
          {copied ? (
            <><Check className="w-3 h-3 text-emerald-300" /> Copied</>
          ) : (
            <><Copy className="w-3 h-3" /> Copy</>
          )}
        </button>
      </div>

      {/* Code */}
      <SyntaxHighlighter
        language={lang}
        style={vscDarkPlus}
        showLineNumbers={lineCount > 1}
        customStyle={{
          margin: 0,
          background: "transparent",
          padding: "0.9rem 1rem",
          fontSize: "0.8rem",
          lineHeight: 1.65,
          maxHeight: "70vh",
        }}
        codeTagProps={{ style: { fontFamily: "'JetBrains Mono', ui-monospace, monospace" } }}
        lineNumberStyle={{ minWidth: "2.4em", paddingRight: "1em", color: "#3a4a40", userSelect: "none" }}
      >
        {text}
      </SyntaxHighlighter>

      {/* Explain footer */}
      {explainable && (
      <div className="flex items-center justify-between px-3 py-2 border-t border-[#3a4a40]/30 bg-[#131c17] text-xs">
        <button
          onClick={explain}
          disabled={explaining}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border border-[#3a4a40]/50 text-on-surface-variant hover:text-on-surface hover:border-primary/40 hover:bg-[#1a2820] disabled:opacity-50 disabled:cursor-not-allowed transition-all active:scale-95"
        >
          {showExplanation ? (
            <><ChevronUp className="w-3 h-3" /> Hide explanation</>
          ) : explaining ? (
            <><Sparkles className="w-3 h-3 text-primary animate-pulse" /> Explaining…</>
          ) : (
            <><Sparkles className="w-3 h-3 text-primary" /> Explain code</>
          )}
        </button>
        <span className="text-[10px] uppercase tracking-widest text-on-surface-variant/30">Powered by AI</span>
      </div>
      )}

      {/* Explanation panel */}
      {explainable && showExplanation && (
        <div className="border-t border-[#3a4a40]/30 px-4 py-3 bg-[#0a1410]">
          {explaining && !explanation ? (
            <p className="text-sm text-on-surface-variant/50 animate-pulse">Generating explanation…</p>
          ) : (
            <div className="text-sm">
              <Markdown>{explanation}</Markdown>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export interface GlossaryEntry {
  term: string
  definition: string
}

export function Markdown({
  children, glossary, glossaryHighlight, explainable = true, collapsibleCode = false,
}: {
  children: string
  /** The lesson's full glossary (term -> definition). */
  glossary?: GlossaryEntry[]
  /** Lowercased term set: which of `glossary`'s terms should get an info badge
   * in THIS render (typically just the section where each term first appears —
   * computed once per lesson by the caller, not tracked via render-time state). */
  glossaryHighlight?: Set<string>
  /** Show the AI "Explain code" affordance on code blocks. Off for public pages
   * (e.g. the blog) where an anonymous reader can't reach the backend. */
  explainable?: boolean
  /** Let large code blocks start collapsed (see `CodeBlock`'s own note on why this
   * is opt-in, not the default): only for STATIC content that's fully present at
   * mount — the lesson viewer's own sections. Never for anything that streams or
   * gets replaced mid-render (Lucy chat, live explain-code output), where a block
   * remounting would flip from open to collapsed the instant new content lands. */
  collapsibleCode?: boolean
}) {
  const glossaryMap =
    glossary && glossary.length > 0
      ? new Map(glossary.map((g) => [g.term.trim().toLowerCase(), g.definition]))
      : null

  return (
    // Reading scale 18/16/15: section headings 18px, body 16px, captions/callouts 15px.
    // Body copy sits at on-surface/85 — the flat on-surface-variant read as washed-out
    // against long articles; captions keep the variant tone for contrast hierarchy.
    <div className="text-base leading-[1.75] text-on-surface space-y-4">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: (p) => <h1 className="text-xl font-bold text-on-surface mt-6 mb-3" {...p} />,
          h2: (p) => <h2 className="text-lg font-bold text-on-surface mt-6 mb-3" {...p} />,
          h3: (p) => <h3 className="text-lg font-bold text-primary mt-4 mb-1.5" {...p} />,
          p: (p) => <p className="text-on-surface/85 leading-[1.75] mb-3 last:mb-0 break-words" {...p} />,
          ul: (p) => <ul className="list-disc pl-5 space-y-1.5 text-on-surface/85 marker:text-primary/50" {...p} />,
          ol: (p) => <ol className="list-decimal pl-5 space-y-1.5 text-on-surface/85 marker:text-primary/50 marker:font-semibold" {...p} />,
          li: (p) => <li className="leading-7 pl-1" {...p} />,
          strong: (p) => {
            const key = nodeToText(p.children).trim().toLowerCase()
            const definition = glossaryHighlight?.has(key) ? glossaryMap?.get(key) : null
            if (definition) {
              return (
                <strong className="text-on-surface font-semibold">
                  {p.children}
                  <span
                    className="inline-flex items-center justify-center w-3.5 h-3.5 ml-1 rounded-full bg-primary/15 text-primary align-[2px] cursor-help hover:bg-primary/25 transition-colors"
                    title={definition}
                  >
                    <Info className="w-2.5 h-2.5" />
                  </span>
                </strong>
              )
            }
            return <strong className="text-on-surface font-semibold" {...p} />
          },
          a: (p) => <a className="text-primary hover:underline" {...p} />,
          blockquote: (p) => {
            const kind = detectCalloutKind(p.children)
            if (kind) {
              const { icon: Icon, box, icon_cls } = CALLOUT_STYLES[kind]
              return (
                <div className={`flex items-start gap-3 rounded-xl border ${box} px-4 py-4 my-4`}>
                  <Icon className={`w-4 h-4 mt-1 shrink-0 ${icon_cls}`} />
                  <div className="text-[15px] text-on-surface-variant leading-7 [&>p]:m-0 [&>p+p]:mt-2 [&_strong]:text-on-surface">
                    {p.children}
                  </div>
                </div>
              )
            }
            return (
              <blockquote className="border-l-4 border-primary/40 pl-4 italic text-on-surface-variant my-3" {...p} />
            )
          },
          // Wrapped in a horizontally-scrollable div — a wide table would
          // otherwise force the whole page to scroll sideways on a phone.
          table: (p) => (
            <div className="overflow-x-auto my-4 rounded-lg border border-[#3a4a40]/30">
              <table className="w-full text-sm border-collapse" {...p} />
            </div>
          ),
          th: (p) => <th className="border-b border-[#3a4a40]/30 px-3 py-2 text-left font-semibold text-on-surface bg-[#18221d] whitespace-nowrap" {...p} />,
          td: (p) => <td className="border-b border-[#3a4a40]/15 px-3 py-2 text-on-surface-variant" {...p} />,
          // `pre` is unwrapped so block code renders via our CodeBlock (which carries its own <pre>).
          pre: ({ children }) => <>{children}</>,
          code: ({ className, children, ...rest }) => {
            const isBlock = (className || "").includes("language-")
            if (isBlock) {
              const lang = (className || "").replace("language-", "").trim().toLowerCase()
              if (lang === "mermaid") {
                return <MermaidDiagram code={String(children).replace(/\n$/, "")} />
              }
              // Lesson visuals (LVS): ```visual:flow / :reveal / :memory / :bars /
              // :compare / :tokens — line-based specs that stay readable as plain
              // text in any renderer that doesn't know them.
              if (lang.startsWith("visual:")) {
                return <LessonVisual kind={lang.slice("visual:".length)} spec={String(children).replace(/\n$/, "")} />
              }
              return <CodeBlock className={className} explainable={explainable} collapsible={collapsibleCode}>{children}</CodeBlock>
            }
            return (
              <code className="bg-[#0f1714] px-1.5 py-0.5 rounded text-xs font-mono text-primary break-words" {...rest}>
                {children}
              </code>
            )
          },
        }}
      >
        {children}
      </ReactMarkdown>
    </div>
  )
}
