// Renders scene.html into the hero intro video, frame by frame.
//
// Not a screen recording: each frame is produced by calling the page's
// render(t) at an exact timestamp and screenshotting it, then piping the
// frames into ffmpeg. Output is deterministic and never drops a frame.
//
//   cd scripts/intro-video && npm install && npx playwright install chromium
//   node render.mjs            # full quality
//   node render.mjs --fps 24   # faster draft
//   node render.mjs --music track.mp3   # use your own track instead of music.wav
//   node render.mjs --cut narrated      # the voiced 33 s cut (audio: narrated-mix.wav)
//
// Audio: music.wav (from `python music.py`) is muxed in when it exists. Pass
// --music to use any other file; it is trimmed to the video and faded out.
//
// Writes to frontend/public/video/: praxis-intro.mp4 (H.264), praxis-intro.webm
// (VP9) and praxis-intro-poster.jpg (the outro frame, used as the <video> poster).

import { chromium } from "playwright"
import ffmpegPath from "ffmpeg-static"
import { spawn } from "node:child_process"
import { existsSync, mkdirSync, rmSync, writeFileSync } from "node:fs"
import { dirname, join, resolve } from "node:path"
import { fileURLToPath, pathToFileURL } from "node:url"

const here = dirname(fileURLToPath(import.meta.url))
const outDir = resolve(here, "../../frontend/public/video")
const args = process.argv.slice(2)
const FPS = Number(args[args.indexOf("--fps") + 1]) || 30
const CUT = args.includes("--cut") ? args[args.indexOf("--cut") + 1] : "hero"
const base = CUT === "hero" ? "praxis-intro" : `praxis-intro-${CUT}`
// hero → music.wav (python music.py); narrated → narrated-mix.wav (python voiceover.py)
const defaultAudio = join(here, CUT === "hero" ? "music.wav" : `${CUT}-mix.wav`)
const musicArg = args.includes("--music") ? resolve(args[args.indexOf("--music") + 1]) : null
const music = musicArg ?? (existsSync(defaultAudio) ? defaultAudio : null)
const SCALE = 1.5 // 1280x720 CSS px → 1920x1080 frames

function run(argv) {
  return new Promise((ok, fail) => {
    const p = spawn(ffmpegPath, argv, { stdio: ["ignore", "inherit", "inherit"] })
    p.on("exit", (code) => (code === 0 ? ok() : fail(new Error(`ffmpeg exited ${code}`))))
  })
}

mkdirSync(outDir, { recursive: true })
const framesDir = join(here, ".frames")
rmSync(framesDir, { recursive: true, force: true })
mkdirSync(framesDir)

const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: SCALE })
await page.goto(pathToFileURL(join(here, "scene.html")).href + `?capture=1&cut=${CUT}`)
await page.evaluate(() => document.fonts.ready)
await page.waitForLoadState("load")
await page.evaluate(() => Promise.all([...document.images].map((i) => i.decode())))

const duration = await page.evaluate(() => window.__DURATION)
const total = Math.round(duration * FPS)
console.log(`Rendering ${total} frames @ ${FPS}fps …`)
for (let f = 0; f < total; f++) {
  await page.evaluate((t) => window.__render(t), f / FPS)
  await page.screenshot({ path: join(framesDir, `${String(f).padStart(5, "0")}.png`) })
  if (f % FPS === 0) process.stdout.write(`\r  ${Math.round((f / total) * 100)}%`)
}
// Poster: the outro, fully settled.
await page.evaluate((t) => window.__render(t), duration - 1.2)
writeFileSync(join(outDir, `${base}-poster.jpg`), await page.screenshot({ type: "jpeg", quality: 86 }))
await browser.close()
console.log("\r  100% — encoding")

const input = ["-y", "-framerate", String(FPS), "-i", join(framesDir, "%05d.png")]
// The hero autoplays muted; the track is heard only after the visitor unmutes.
const audioIn = music ? ["-i", music] : []
const audioFx = music
  ? ["-map", "0:v", "-map", "1:a", "-t", String(duration),
     "-af", `afade=t=out:st=${duration - 1.4}:d=1.4`]
  : ["-an"]
await run([...input, ...audioIn, ...audioFx, "-c:v", "libx264", "-preset", "slow", "-crf", "24",
  "-pix_fmt", "yuv420p", ...(music ? ["-c:a", "aac", "-b:a", "128k"] : []),
  "-movflags", "+faststart", join(outDir, `${base}.mp4`)])
await run([...input, ...audioIn, ...audioFx, "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "38",
  "-row-mt", "1", "-pix_fmt", "yuv420p", ...(music ? ["-c:a", "libopus", "-b:a", "96k"] : []),
  join(outDir, `${base}.webm`)])

rmSync(framesDir, { recursive: true, force: true })
console.log(`Done → ${outDir}${music ? ` (audio: ${music})` : " (silent)"}`)
