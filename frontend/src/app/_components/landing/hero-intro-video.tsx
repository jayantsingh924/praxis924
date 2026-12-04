// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import { useEffect, useRef, useState } from "react"
import { Pause, Play, Volume2, VolumeX } from "lucide-react"
import { useReducedMotion } from "../../../components/motion/use-motion"

/**
 * The hero's intro video — the narrated cut (~60 s, voiceover + ducked music):
 * career track, JD upload, roadmap, lesson + quiz, code review, mock interview,
 * progress report and community, then the tagline.
 *
 * The video is RENDERED, not hand-edited. Its source is
 * scripts/intro-video/scene.html; `npm run render` there regenerates every file
 * in public/video/ (`--cut narrated` for this one). Change the copy there, not in a video editor.
 *
 * - Muted + playsInline is what lets browsers autoplay it (iOS included).
 * - It only plays while on screen, so it costs nothing once you scroll past.
 * - Reduced motion: it does not autoplay; the poster (the outro frame, which
 *   carries the tagline) shows until the visitor presses play.
 * - The pause button is required, not decoration: moving content longer than
 *   5 seconds must be pausable (WCAG 2.2.2).
 * - Sound: the file carries a soundtrack (scripts/intro-video/music.py), but it
 *   always STARTS muted. Browsers refuse to autoplay video with sound, and a page
 *   that makes noise unasked is worse. "Sound on" unmutes; that click is the user
 *   gesture browsers require, so it can also start playback if it was paused.
 */
export function HeroIntroVideo() {
  const ref = useRef<HTMLVideoElement>(null)
  const reducedMotion = useReducedMotion()
  const [playing, setPlaying] = useState(false)
  const [muted, setMuted] = useState(true)
  // Set once the visitor presses pause or play. After that, scrolling never
  // overrides their choice.
  const userChoice = useRef<"play" | "pause" | null>(null)

  useEffect(() => {
    const v = ref.current
    if (!v) return
    const obs = new IntersectionObserver(
      ([e]) => {
        if (e.isIntersecting) {
          const want = userChoice.current ?? (reducedMotion ? "pause" : "play")
          if (want === "play") v.play().catch(() => {})
        } else {
          v.pause()
        }
      },
      // Low on purpose: on a laptop only the video's top edge shows above the fold,
      // and it should already be playing there to pull the eye down.
      { threshold: 0.12 },
    )
    obs.observe(v)
    return () => obs.disconnect()
  }, [reducedMotion])

  const toggle = () => {
    const v = ref.current
    if (!v) return
    if (v.paused) {
      userChoice.current = "play"
      v.play().catch(() => {})
    } else {
      userChoice.current = "pause"
      v.pause()
    }
  }

  const toggleSound = () => {
    const v = ref.current
    if (!v) return
    v.muted = !v.muted
    setMuted(v.muted)
    if (!v.muted && v.paused) {
      userChoice.current = "play"
      v.play().catch(() => {})
    }
  }

  // Shared look for both controls.
  const control =
    "flex items-center justify-center gap-2 rounded-full border border-white/10 bg-black/45 backdrop-blur-md text-on-surface transition-opacity hover:bg-black/60 focus-visible:opacity-100"

  return (
    <div className="group relative rounded-2xl sm:rounded-3xl overflow-hidden border border-primary/15 bg-[#0f1714] shadow-[0_40px_120px_-30px_rgba(16,224,160,0.25)]">
      <video
        ref={ref}
        className="block w-full h-auto aspect-video"
        poster="/video/praxis-intro-narrated-poster.jpg"
        muted
        loop
        playsInline
        preload="metadata"
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        onVolumeChange={(e) => setMuted(e.currentTarget.muted)}
        aria-label="Praxis924 narrated intro: pick a career track, upload a job description, follow your roadmap, take lessons and quizzes, get code reviewed by Lucy, practise mock interviews, download your progress and join the community."
      >
        <source src="/video/praxis-intro-narrated.webm" type="video/webm" />
        <source src="/video/praxis-intro-narrated.mp4" type="video/mp4" />
      </video>

      <div className="absolute bottom-3 right-3 sm:bottom-4 sm:right-4 flex items-center gap-2">
        {/* While muted it is a labelled pill, so visitors can tell there is sound to
            turn on; once on, it shrinks to an icon beside pause. */}
        <button
          type="button"
          onClick={toggleSound}
          aria-label={muted ? "Turn intro video sound on" : "Mute intro video"}
          className={`${control} ${muted ? "h-9 px-3.5 text-xs font-semibold" : "w-9 h-9 opacity-60 group-hover:opacity-100"}`}
        >
          {muted ? (
            <>
              <VolumeX className="w-4 h-4" />
              <span>Sound on</span>
            </>
          ) : (
            <Volume2 className="w-4 h-4 text-primary" />
          )}
        </button>
        <button
          type="button"
          onClick={toggle}
          aria-label={playing ? "Pause intro video" : "Play intro video"}
          className={`${control} ${
            // Never fully hidden while playing: touch screens have no hover to reveal it.
            playing ? "w-9 h-9 opacity-60 group-hover:opacity-100" : "w-12 h-12 sm:w-14 sm:h-14 opacity-100"
          }`}
        >
          {playing ? <Pause className="w-4 h-4" /> : <Play className="w-5 h-5 sm:w-6 sm:h-6 translate-x-px" />}
        </button>
      </div>
    </div>
  )
}

export default HeroIntroVideo
