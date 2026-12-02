"use client"

import { useState, useEffect } from "react"

export default function MockInterviewPage() {
  const [seconds, setSeconds] = useState(765) // 12:45
  const [responseText, setResponseText] = useState("")
  const [questions, setQuestions] = useState([
    { id: 1, title: "Introduction & Background", status: "completed", rating: "Strong Response" },
    { id: 2, title: "Handling legacy code migration", status: "completed", rating: "Comprehensive" },
    { id: 3, title: "Scalability bottlenecks", status: "warning", rating: "Needs detail on Caching" },
    { id: 4, title: "Team technical conflict resolution", status: "active", rating: "In Progress" }
  ])

  useEffect(() => {
    const timer = setInterval(() => {
      setSeconds(prev => prev + 1)
    }, 1000)
    return () => clearInterval(timer)
  }, [])

  const formatTime = (totalSeconds: number) => {
    const mins = Math.floor(totalSeconds / 60)
    const secs = totalSeconds % 60
    return `${mins}:${secs.toString().padStart(2, "0")}`
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!responseText.trim()) return
    alert("Response submitted successfully! AI is analyzing...")
    setResponseText("")
  }

  return (
    <div className="flex flex-col lg:flex-row gap-6 h-[calc(100vh-140px)] overflow-hidden -mx-4 -my-4 md:-mx-6 md:-my-6 bg-[#0f1714]">
      {/* Central Interview Canvas */}
      <section className="flex-1 flex flex-col p-6 gap-6 overflow-y-auto">
        {/* Video / Interviewer view */}
        <div className="flex-1 min-h-[350px] relative rounded-2xl overflow-hidden glass-panel border border-[#3a4a40]/20 bg-[#18221d]/50 group">
          <img
            className="w-full h-full object-cover opacity-85"
            src="https://lh3.googleusercontent.com/aida-public/AB6AXuA1AyZKLQmLm15AqqiPNfoqVleVEAxOh4hbIelHjyRTJ1DwdBiiAs1Okbjs4Jd5nLb-KRlfILI34Nxda4CfmFGn_Ps8juPqW5DBm2cO0s3H1lWyW719ht-WBtyIJWUK0Sx8r5D54eTmvu-ir05NWHsQlJ0I6_LrMgbyn25yrnP321VR7Ss3L2O_PiYXjEQdm66k3J5i5iwR_2IcDAcAwlrdVttAhUuGbzkrIDpbWTk-6hnUGO3ifjREBBiFQeS31Ofk2OrzYxlQFo3z"
            alt="Sarah, AI Interviewer"
          />
          {/* Overlay Elements */}
          <div className="absolute inset-0 bg-gradient-to-t from-[#0f1714]/80 via-transparent to-transparent" />
          <div className="absolute top-4 left-4 flex items-center gap-2 px-3 py-1.5 bg-[#0f1714]/60 backdrop-blur-md rounded-full border border-white/10">
            <span className="material-symbols-outlined text-primary text-sm">videocam</span>
            <span className="text-xs font-medium tracking-tight text-white">AI INTERVIEWER: SARAH</span>
          </div>

          <div className="absolute bottom-6 left-6 right-6">
            <div className="glass-panel p-5 rounded-xl border-l-4 border-l-primary max-w-2xl bg-[#0f1714]/75">
              <p className="text-primary text-xs font-bold uppercase tracking-widest mb-1">Question 4 of 10</p>
              <h2 className="text-lg md:text-xl font-bold leading-snug text-white">
                "Can you describe a time when you had to resolve a significant technical conflict within your engineering team?"
              </h2>
            </div>
          </div>

          {/* Self View Mini — anchored top-right (not bottom-right) so it never
              overlaps the question box, which spans the full card width on mobile */}
          <div className="absolute top-4 right-4 w-20 h-14 sm:w-32 sm:h-24 rounded-lg overflow-hidden border-2 border-primary/40 shadow-2xl">
            <img
              className="w-full h-full object-cover"
              src="https://lh3.googleusercontent.com/aida-public/AB6AXuDYkv1rEEcXWb6LP57hIojmcxJTGw6NaDujUNM6KYJ7hfTvjmM97txT0RMTAKtjnl783hcTE_Yqwc7heLLNbLsCQEQrQl17xqeReRzEvaiL_vwd5LMwFO8QrkjTfC875NMoQB8TjDFyJ2iGl0arZGpXDKQAhykEDixscnYUu8jAA3EhqpFyJBhtQPy-QGuRDD-Tux6qyM-5bYrrebfJ9uWMAseAM-TwByuZ2X8SmOaDJrX4YZlPxw1kxRt9gVHVfyC0cf4oDrWnWTzI"
              alt="Self View"
            />
            <div className="absolute top-2 right-2 flex gap-1">
              <div className="w-1.5 h-1.5 rounded-full bg-primary animate-ping" />
            </div>
          </div>
        </div>

        {/* Input / Response Area — stacks vertically below sm: the fixed
            h-44 row plus a pr-44/absolute button overlay left almost no
            typable width once the w-40 voice panel sat alongside it on a
            phone screen. */}
        <div className="h-auto sm:h-44 shrink-0 flex flex-col sm:flex-row gap-3 sm:gap-4">
          <form onSubmit={handleSubmit} className="flex-grow relative flex flex-col">
            <textarea
              className="flex-1 min-h-[120px] bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 pr-4 sm:pr-44 text-sm text-[#eaf2ed] focus:ring-2 focus:ring-primary/40 focus:border-primary outline-none transition-all resize-none"
              placeholder="Type your response or click the microphone to speak..."
              value={responseText}
              onChange={(e) => setResponseText(e.target.value)}
            />
            {/* Below sm: normal flow under the textarea (room to breathe);
                at sm+: overlaid bottom-right like before, since there's
                enough width for both the text and the buttons. */}
            <div className="static sm:absolute sm:bottom-4 sm:right-4 mt-2 sm:mt-0 flex justify-end gap-2 sm:gap-stack-sm">
              <button
                type="button"
                className="w-10 h-10 rounded-full glass-card hover:bg-slate-800 flex items-center justify-center transition-all border border-[#3a4a40]/30"
              >
                <span className="material-symbols-outlined text-[#eaf2ed]">attachment</span>
              </button>
              <button
                type="submit"
                className="bg-primary text-[#04261b] px-6 py-2 rounded-lg font-bold hover:bg-[#5eead4] transition-all flex items-center gap-2"
              >
                <span>Submit</span>
                <span className="material-symbols-outlined text-sm">send</span>
              </button>
            </div>
          </form>
          <div className="w-full sm:w-40 h-20 sm:h-auto flex flex-col">
            <button
              onClick={() => alert("Recording started. Talk now...")}
              className="flex-grow flex flex-col items-center justify-center gap-2 bg-[#115e4a]/10 border-2 border-dashed border-secondary/40 rounded-xl hover:bg-[#115e4a]/20 transition-all group"
            >
              <div className="w-12 h-12 rounded-full bg-secondary-container flex items-center justify-center group-hover:scale-110 transition-transform">
                <span className="material-symbols-outlined text-[#10e0a0]">mic</span>
              </div>
              <span className="text-xs font-bold uppercase text-secondary">Voice Input</span>
            </button>
          </div>
        </div>
      </section>

      {/* Right Sidebar (AI Insights & History) */}
      <aside className="w-full lg:w-96 bg-[#0a100d] border-l border-[#3a4a40]/10 p-6 overflow-y-auto shrink-0 flex flex-col justify-between h-full">
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="font-title-md font-bold flex items-center gap-2">
              <span className="material-symbols-outlined text-primary">auto_awesome</span>
              Live AI Insights
            </h3>
            <div className="flex items-center gap-1.5 text-xs text-on-surface-variant font-code-label">
              <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
              <span>TIMER: {formatTime(seconds)}</span>
            </div>
          </div>

          {/* AI Feedback Blocks */}
          <div className="space-y-4">
            <div className="bg-primary/5 border-l-4 border-primary p-4 rounded-r-xl">
              <div className="flex items-center gap-2 mb-2">
                <span className="material-symbols-outlined text-primary text-sm">psychology</span>
                <span className="text-xs font-bold text-indigo-200 uppercase tracking-wider">Pacing Analysis</span>
              </div>
              <p className="text-xs text-[#eaf2ed] leading-relaxed">
                Your speech rate is optimal (140 wpm). Maintain this cadence for the behavioral questions.
              </p>
            </div>
            <div className="bg-tertiary-container/10 border-l-4 border-tertiary p-4 rounded-r-xl bg-surface-container-high/40">
              <div className="flex items-center gap-2 mb-2">
                <span className="material-symbols-outlined text-tertiary text-sm">lightbulb</span>
                <span className="text-xs font-bold text-tertiary uppercase tracking-wider">STAR Method Tip</span>
              </div>
              <p className="text-xs text-[#eaf2ed] leading-relaxed">
                You've covered the <strong className="text-primary font-semibold">Situation</strong> and{" "}
                <strong className="text-primary font-semibold">Task</strong>. Ensure you explicitly state the specific{" "}
                <strong className="text-primary font-semibold">Actions</strong> you took next.
              </p>
            </div>

            <div className="p-4 rounded-xl border border-[#3a4a40]/20 bg-[#18221d]">
              <p className="text-xs font-bold text-on-surface-variant uppercase mb-4">Question History</p>
              <div className="space-y-4">
                {questions.map((q) => (
                  <div key={q.id} className="flex gap-3">
                    <div
                      className={`mt-1 w-5 h-5 rounded-full flex items-center justify-center shrink-0 ${
                        q.status === "completed"
                          ? "bg-green-500/20 text-green-400"
                          : q.status === "warning"
                          ? "bg-yellow-500/20 text-yellow-400"
                          : "bg-primary/20 text-primary"
                      }`}
                    >
                      <span className="material-symbols-outlined text-[12px]">
                        {q.status === "completed" ? "check" : q.status === "warning" ? "warning" : "pending"}
                      </span>
                    </div>
                    <div className="text-xs">
                      <p className="text-on-surface-variant font-medium line-clamp-1">{q.title}</p>
                      <p
                        className={`font-bold mt-0.5 ${
                          q.status === "completed"
                            ? "text-primary"
                            : q.status === "warning"
                            ? "text-tertiary"
                            : "text-[#eaf2ed]"
                        }`}
                      >
                        {q.rating}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Metric Score */}
        <div className="p-5 rounded-2xl glass-card border border-primary/10 relative overflow-hidden mt-6">
          <div className="absolute -right-4 -bottom-4 w-24 h-24 bg-primary/10 blur-3xl rounded-full" />
          <h4 className="text-xs font-bold mb-4">Live Performance metrics</h4>
          <div className="space-y-4">
            <div>
              <div className="flex justify-between text-[11px] mb-1">
                <span className="text-on-surface-variant uppercase">Clarity</span>
                <span className="text-primary font-bold">88%</span>
              </div>
              <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                <div className="h-full bg-primary rounded-full" style={{ width: "88%" }} />
              </div>
            </div>
            <div>
              <div className="flex justify-between text-[11px] mb-1">
                <span className="text-on-surface-variant uppercase">Technical Depth</span>
                <span className="text-primary font-bold">74%</span>
              </div>
              <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                <div className="h-full bg-primary rounded-full" style={{ width: "74%" }} />
              </div>
            </div>
            <div>
              <div className="flex justify-between text-[11px] mb-1">
                <span className="text-on-surface-variant uppercase">Confidence</span>
                <span className="text-primary font-bold">92%</span>
              </div>
              <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                <div className="h-full bg-primary rounded-full" style={{ width: "92%" }} />
              </div>
            </div>
          </div>
        </div>
      </aside>
    </div>
  )
}
