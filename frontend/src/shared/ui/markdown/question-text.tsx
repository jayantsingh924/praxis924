/*
 * Praxis924 — quiz text: plain words, `inline code` and fenced code blocks.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * NOT full Markdown on purpose. Quiz text is full of `__init__`, `*args` and `<div>` written
 * without backticks; a Markdown parser would turn those into bold text or drop them, and change
 * what the question asks. Only code is given a shape here; every other character is shown as is.
 */
import { Fragment } from "react"
import { Markdown } from "./markdown"

/** Languages that may share a line with the code ("```bash python hello.py ```"). On such a
 *  one-line fence the first word is a label only if it is one of these. */
const ONE_LINE_LANGS = new Set(["python", "py", "bash", "sh", "shell", "javascript", "js", "typescript", "ts", "json", "sql", "yaml", "html", "css"])

type Part = { kind: "text"; text: string } | { kind: "code"; lang: string; code: string }

export function splitQuestion(source: string): Part[] {
  const parts: Part[] = []
  const fence = /```([\s\S]*?)```/g
  let last = 0
  for (let m = fence.exec(source); m; m = fence.exec(source)) {
    if (m.index > last) parts.push({ kind: "text", text: source.slice(last, m.index) })
    const labelled = m[1].match(/^([\w+#-]*)[ \t]*\r?\n([\s\S]*)$/)
    const oneLine = m[1].match(/^([\w+#-]+)[ \t]+([\s\S]*)$/)
    if (labelled) parts.push({ kind: "code", lang: labelled[1], code: labelled[2].trimEnd() })
    else if (oneLine && ONE_LINE_LANGS.has(oneLine[1].toLowerCase())) parts.push({ kind: "code", lang: oneLine[1], code: oneLine[2].trim() })
    else parts.push({ kind: "code", lang: "", code: m[1].trim() })
    last = m.index + m[0].length
  }
  if (last < source.length) parts.push({ kind: "text", text: source.slice(last) })
  return parts.filter((p) => (p.kind === "text" ? p.text.trim() : p.code) !== "")
}

function InlineCode({ text }: { text: string }) {
  return (
    <>
      {text.split(/(`[^`\n]+`)/g).map((s, i) =>
        s.length > 2 && s.startsWith("`") && s.endsWith("`")
          ? <code key={i} className="bg-[#0f1714] px-1.5 py-0.5 rounded text-[0.9em] font-mono text-primary break-words">{s.slice(1, -1)}</code>
          : <Fragment key={i}>{s}</Fragment>)}
    </>
  )
}

/** A question or explanation. `className` styles the words, not the code. */
export function QuestionText({ children, className = "" }: { children: string; className?: string }) {
  return (
    <>
      {splitQuestion(children).map((p, i) =>
        p.kind === "text"
          ? <p key={i} className={`whitespace-pre-wrap break-words ${className}`}><InlineCode text={p.text.trim()} /></p>
          // No "Explain code" button: on a quiz it would hand over the answer.
          : <Markdown key={i} explainable={false}>{`\`\`\`${p.lang || "text"}\n${p.code}\n\`\`\``}</Markdown>)}
    </>
  )
}

/** An answer option. It sits inside a button, so code stays inline-level: no block, no copy button. */
export function OptionText({ children }: { children: string }) {
  return (
    <>
      {splitQuestion(children).map((p, i) =>
        p.kind === "text"
          ? <span key={i} className="whitespace-pre-wrap break-words"><InlineCode text={p.text} /></span>
          : <code key={i} className="block whitespace-pre-wrap break-words font-mono text-xs">{p.code}</code>)}
    </>
  )
}
