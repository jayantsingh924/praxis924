/*
 * Praxis924 — Monaco-based code editor (client-only, app-matched dark theme).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import dynamic from "next/dynamic"
import { Loader2 } from "lucide-react"
import type { Monaco } from "@monaco-editor/react"

// Monaco touches `window` on import, so load it client-side only.
// Served from this origin (scripts/copy-monaco.mjs): the CSP blocks the default CDN.
const MonacoEditor = dynamic(() => import("@monaco-editor/react").then((m) => {
  m.loader.config({ paths: { vs: "/monaco/vs" } })
  return m.default
}), {
  ssr: false,
  loading: () => (
    <div className="flex h-full items-center justify-center bg-[#0f1714]">
      <Loader2 className="w-5 h-5 animate-spin text-primary" />
    </div>
  ),
})

export function CodeEditor({
  value,
  onChange,
  language = "python",
}: {
  value: string
  onChange: (v: string) => void
  language?: string
}) {
  return (
    <MonacoEditor
      height="100%"
      language={language}
      theme="praxis-dark"
      value={value}
      onChange={(v) => onChange(v ?? "")}
      beforeMount={(monaco: Monaco) => {
        // Monaco starts its workers from blob: URLs, which the CSP blocks. It installs that
        // setting while loading, so ours has to be applied here, after it.
        Object.assign(window, {
          MonacoEnvironment: {
            getWorker: (_: string, label: string) => new Worker(
              `/monaco/workers/${label === "javascript" || label === "typescript" ? "ts" : "editor"}.js`,
              { name: label },
            ),
          },
        })
        monaco.editor.defineTheme("praxis-dark", {
          base: "vs-dark",
          inherit: true,
          rules: [],
          colors: {
            "editor.background": "#0f1714",
            "editor.foreground": "#eaf2ed",
            "editorLineNumber.foreground": "#3a4a40",
            "editorLineNumber.activeForeground": "#10e0a0",
            "editor.lineHighlightBackground": "#18221d",
            "editor.selectionBackground": "#10e0a033",
            "editorCursor.foreground": "#10e0a0",
            "editorIndentGuide.background": "#233029",
            "editorGutter.background": "#0f1714",
            "editorWidget.background": "#18221d",
            "editorSuggestWidget.background": "#18221d",
          },
        })
      }}
      options={{
        minimap: { enabled: false },
        fontSize: 13,
        fontFamily: "'JetBrains Mono', ui-monospace, monospace",
        scrollBeyondLastLine: false,
        padding: { top: 14, bottom: 14 },
        tabSize: 4,
        automaticLayout: true,
        lineNumbersMinChars: 3,
        renderLineHighlight: "line",
        smoothScrolling: true,
        cursorBlinking: "smooth",
        scrollbar: { verticalScrollbarSize: 8, horizontalScrollbarSize: 8 },
      }}
    />
  )
}
