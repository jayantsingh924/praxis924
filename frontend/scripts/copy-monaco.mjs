/*
 * Praxis924 — copy the Monaco editor into public/monaco so the site serves it itself.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * @monaco-editor/react loads Monaco from the jsDelivr CDN by default. The production
 * Content-Security-Policy allows scripts from this origin only, so the editor never
 * appeared there. Runs before `dev` and `build`; the copy is git-ignored.
 */
import { copyFileSync, cpSync, mkdirSync, readdirSync, rmSync } from "node:fs"
import { fileURLToPath } from "node:url"

const from = fileURLToPath(new URL("../node_modules/monaco-editor/min/vs", import.meta.url))
const out = fileURLToPath(new URL("../public/monaco", import.meta.url))

rmSync(out, { recursive: true, force: true })
cpSync(from, `${out}/vs`, { recursive: true })

// The worker files carry a hash that changes with each release. Give them stable names
// (workers/editor.js, workers/ts.js, …) that code-editor.tsx can point at.
mkdirSync(`${out}/workers`)
const names = readdirSync(`${from}/assets`).flatMap((file) => {
  const name = file.match(/^(\w+)\.worker-.*\.js$/)?.[1]
  if (!name) return []
  copyFileSync(`${from}/assets/${file}`, `${out}/workers/${name}.js`)
  return [name]
})
for (const needed of ["editor", "ts"]) {
  if (!names.includes(needed)) throw new Error(`monaco-editor no longer ships ${needed}.worker; update copy-monaco.mjs`)
}
