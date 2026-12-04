// Dev helper: screenshot scene.html at given timestamps → preview/t<sec>.png
//   node preview.mjs 6 10 14            (hero cut)
//   CUT=narrated node preview.mjs 6 10   (narrated cut)
import { chromium } from "playwright"
import { mkdirSync } from "node:fs"
import { pathToFileURL, fileURLToPath } from "node:url"
import { join, dirname } from "node:path"
const here = dirname(fileURLToPath(import.meta.url))
mkdirSync(join(here, "preview"), { recursive: true })
const b = await chromium.launch()
const p = await b.newPage({ viewport: { width: 1280, height: 720 } })
await p.goto(pathToFileURL(join(here, "scene.html")).href + `?capture=1&cut=${process.env.CUT || "hero"}`)
await p.evaluate(() => document.fonts.ready)
for (const t of process.argv.slice(2).map(Number)) {
  await p.evaluate((t) => window.__render(t), t)
  await p.screenshot({ path: join(here, "preview", `${process.env.CUT || "hero"}-t${t}.png`) })
}
await b.close()
