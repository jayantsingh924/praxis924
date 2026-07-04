/*
 * Praxis924 — Markdown renderer (dark-theme styled, no typography plugin needed).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useState } from "react"
import ReactMarkdown from "react-markdown"
import { Check, Copy, Sparkles, ChevronUp } from "lucide-react"
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter"
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism"
import { streamPost } from "../services/stream"

// Normalize common language aliases to what Prism understands.
const LANG_ALIASES: Record<string, string> = {
  py: "python", js: "javascript", jsx: "jsx", ts: "typescript", tsx: "tsx",
  sh: "bash", shell: "bash", zsh: "bash", yml: "yaml", "": "text", code: "text",
}

/** Fenced code block with a language header, copy button, syntax highlighting + line numbers. */
function CodeBlock({ className, children }: { className?: string; children: React.ReactNode }) {
  const [copied, setCopied] = useState(false)
  const [explaining, setExplaining] = useState(false)
  const [explanation, setExplanation] = useState("")
  const [showExplanation, setShowExplanation] = useState(false)

  const raw = (className || "").replace("language-", "").trim().toLowerCase()
  const lang = LANG_ALIASES[raw] ?? (raw || "text")
  const label = raw && raw !== "code" ? raw : "code"
  const text = String(children).replace(/\n$/, "")
  const lineCount = text.split("\n").length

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

      {/* Explanation panel */}
      {showExplanation && (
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

export function Markdown({ children }: { children: string }) {
  return (
    <div className="text-[15px] leading-7 text-on-surface space-y-4">
      <ReactMarkdown
        components={{
          h1: (p) => <h1 className="text-xl font-bold text-on-surface mt-6 mb-3" {...p} />,
          h2: (p) => <h2 className="text-lg font-bold text-on-surface mt-6 mb-3" {...p} />,
          h3: (p) => <h3 className="text-base font-bold text-primary mt-4 mb-1.5" {...p} />,
          p: (p) => <p className="text-on-surface-variant leading-7 mb-3 last:mb-0" {...p} />,
          ul: (p) => <ul className="list-disc pl-5 space-y-1.5 text-on-surface-variant marker:text-primary/50" {...p} />,
          ol: (p) => <ol className="list-decimal pl-5 space-y-1.5 text-on-surface-variant marker:text-primary/50 marker:font-semibold" {...p} />,
          li: (p) => <li className="leading-7 pl-1" {...p} />,
          strong: (p) => <strong className="text-on-surface font-semibold" {...p} />,
          a: (p) => <a className="text-primary hover:underline" {...p} />,
          blockquote: (p) => (
            <blockquote className="border-l-4 border-primary/40 pl-4 italic text-on-surface-variant my-3" {...p} />
          ),
          // `pre` is unwrapped so block code renders via our CodeBlock (which carries its own <pre>).
          pre: ({ children }) => <>{children}</>,
          code: ({ className, children, ...rest }) => {
            const isBlock = (className || "").includes("language-")
            if (isBlock) {
              return <CodeBlock className={className}>{children}</CodeBlock>
            }
            return (
              <code className="bg-[#0f1714] px-1.5 py-0.5 rounded text-xs font-mono text-primary" {...rest}>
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
