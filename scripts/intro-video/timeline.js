// Single source of truth for both cuts of the intro video.
//
// scene.html loads this as a script; music.py and voiceover.py read it as JSON
// (everything after "window.TIMELINES =" up to the final ";"). Keep it valid JSON:
// double quotes, no trailing commas, no comments inside the object.
//
// - "hero": the 23 s silent-first loop that autoplays in the landing-page hero.
// - "narrated": a 60 s voiced cut for YouTube, LinkedIn and "Watch the intro".
//   It has extra scenes (goal, jd, lesson, progress, community) and every scene
//   cut sits on a beat at 114 BPM (one beat = 0.526 s), so the music moves with
//   the picture. Each voice line is [start seconds, text]; the text
//   is spelled for the speech engine (e.g. "nine-two-four"), not for display.
window.TIMELINES = {
  "hero": {
    "duration": 23,
    "scenes": { "s1": [0, 3.4], "s2": [3.2, 7.6], "s3": [7.4, 11.6], "s4": [11.4, 15.8], "s5": [15.6, 19.6], "s6": [19.4, 23] }
  },
  "narrated": {
    "duration": 60.5,
    "scenes": {
      "s1": [0, 5.1], "goal": [4.9, 15.1], "jd": [14.9, 20.89], "s3": [20.69, 25.63], "lesson": [25.43, 31.94],
      "s4": [31.74, 37.73], "s5": [37.53, 43.52], "progress": [43.32, 47.73], "community": [47.53, 53.52], "s6": [53.32, 60.5]
    },
    "voice": [
      [0.6, "Meet Praxis nine-two-four. Your personal AI tutor, there for you twenty-four seven."],
      [5.25, "Choose who you want to become: agentic AI, applied AI, full stack, backend, dev-ops, solutions architect, or forward deployed engineer."],
      [15.25, "Or simply upload a job description, and Praxis builds a roadmap for that exact role."],
      [21.04, "Every step comes in order, and you can't skip ahead until you've truly got it."],
      [25.78, "Lucy teaches like a real tutor: patient, kind, and honest. Then a quick quiz makes sure it stuck."],
      [32.09, "Practise real code, and get line-by-line reviews that explain why, not just what's wrong."],
      [37.88, "Take mock interviews, scored out of a hundred, with an honest debrief on what to practise next."],
      [43.67, "Track your progress, and download your results any time."],
      [47.88, "And you never learn alone. Chat with other learners, follow their profiles, and see how they're growing."],
      [53.77, "Praxis nine-two-four. A personal tutor that knows what you know. Start practising, free."]
    ]
  }
};
