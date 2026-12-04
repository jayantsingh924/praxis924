# Intro videos

Two cuts of the Praxis924 intro. Only the narrated cut is committed to `frontend/public/video/`:

- **narrated** (`praxis-intro-narrated.*`, 60 s): voiceover plus ducked music. This is the one the landing-page hero plays (muted autoplay, voice on "Sound on"). It adds five scenes the hero cut skips: career tracks, JD upload, lesson + quiz, progress download and community.
- **hero** (`praxis-intro.*`, 23 s): music-only short cut. Not committed and not used by the site; render it if you need it.

Both are rendered from code, so the copy, timing or colours are changed here
and the videos are rebuilt. Nobody edits the video files directly.

| File | What it is |
| --- | --- |
| `timeline.js` | Scene timings for both cuts and the narrated cut's voice lines. The one file to edit for timing or script changes. |
| `scene.html` | The whole animation. Every frame is a pure function `render(t)` of time. Open it in a browser to watch a live preview. |
| `render.mjs` | Steps `render(t)` frame by frame in headless Chromium and encodes with ffmpeg. |
| `music.py` | Synthesises the soundtrack, `music.wav` (114 BPM, scene cuts on bar lines, effects synced to on-screen events). Needs Python with numpy and scipy. |
| `voiceover.py` | Speaks the narration with Piper (local neural TTS), cleans it up and mixes it over ducked music into `narrated-mix.wav`. Setup steps are in its header. |
| `preview.mjs` | Screenshots chosen timestamps into `preview/` so you can check a layout quickly. |

## Rebuild

```sh
cd scripts/intro-video
npm install
npx playwright install chromium
python music.py             # soundtrack → music.wav
npm run render              # 1920×1080 @ 30fps + music.wav → frontend/public/video/
node render.mjs --music my-track.mp3   # or use any other track (trimmed + faded)
node preview.mjs 6 10 14    # optional: stills at t=6s, 10s, 14s

# narrated cut
python music.py --cut narrated
python voiceover.py         # needs piper-tts + a voice model, see its header
node render.mjs --cut narrated
```

To use a human voiceover instead of TTS, record one WAV timed to the narrated cut
and run `python voiceover.py --vo my-take.wav`.

Outputs (hero cut; the narrated cut writes the same three with `-narrated` in the name):

- `praxis-intro.webm` (VP9, the first source browsers try)
- `praxis-intro.mp4` (H.264, the fallback for Safari and older browsers)
- `praxis-intro-poster.jpg` (the outro frame, shown before playback and when reduced motion is on)

## Storyboard (hero cut)

| Time | Scene |
| --- | --- |
| 0 – 3.4s | Title: "Learn with an AI mentor" |
| 3.2 – 7.6s | Onboarding: Lucy asks your goal, "Backend engineer" is picked |
| 7.4 – 11.6s | Roadmap: step 3 of 12 |
| 11.4 – 15.8s | Code review: N+1 query flagged on line 4 |
| 15.6 – 19.6s | Mock interview debrief: 86/100 |
| 19.4 – 23s | Outro: tagline and "Start practising — free" |

Narrated cut order: title → career track picker → JD upload → roadmap (locked steps) → lesson + quiz → code review → mock interview → progress + report download → profiles, follow and chat → outro. Scene windows for both cuts live in `timeline.js`. The first and last
0.3–0.45s fade to the page background so the loop has no visible seam.

## Sound

The video files carry the soundtrack, but the hero always starts the video muted.
Browsers block autoplay with sound, so a "Sound on" button lets the visitor
unmute it. The mix sits around -16 LUFS so unmuting is never startling. If
`music.wav` is missing, `render.mjs` produces silent files.

Lucy's poses come from `frontend/public/lucy/`. The page needs network access for
the Geist and JetBrains Mono web fonts.
