// Journal posts retired in the 2026-12 rewrite -> the post that covers the topic now.
// Anything without a successor goes to the index, so shared links never 404.
const RETIRED_POSTS = {
  'ai-graded-challenge': '/coding-challenges',
  practice: '/coding-challenges',
  'profile-onboarding': '/onboarding',
  'roadmap-progress': '/goal-to-roadmap',
  'fill-gaps': '/ai-lesson-generation',
  'rag-grounding': '/ai-lesson-generation',
  'ai-syllabus': '/ai-lesson-generation',
  'arch-ai': '/ai-lesson-generation',
  admin: '/lesson-drafts',
  follow: '/direct-messages',
  'syllabus-browse': '', 'lesson-viewer': '', 'content-pool': '', achievements: '', search: '',
  notifications: '', activity: '', notes: '', bookmarks: '', 'likes-discussions': '',
  contributions: '', auth: '', 'arch-stack': '', 'arch-glance': '', 'arch-backend': '',
  'arch-frontend': '', 'arch-cicd': '', 'arch-aws': '', 'arch-recipe': '', 'arch-claudemd': '',
}

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Dev-only overlay badge. Kept opposite Lucy's reserved lane (which is bottom-RIGHT
  // since the lane change) so it never lands on top of her and makes her state
  // unreadable during prototype work. No production effect.
  devIndicators: { position: 'bottom-left' },
  // Emit a self-contained server bundle (.next/standalone) so the production
  // image ships only the files it needs — no full node_modules copy.
  output: 'standalone',
  // Type errors DO fail the build — a silenced typecheck let real bugs (a
  // lucide icon given an invalid `title` prop, an unsafe enum index) ship
  // unnoticed. `npm run build` is now a real correctness gate again.
  typescript: { ignoreBuildErrors: false },
  // When the client uses the default relative API base ("/api/v1"), proxy those
  // requests to the backend over the internal Docker network. This keeps the
  // browser talking to its own origin (no CORS) and works on any host — not just
  // localhost. Override the target with BACKEND_INTERNAL_URL if the service name
  // differs. If NEXT_PUBLIC_API_URL is set to an absolute URL, the browser calls
  // the backend directly and these rewrites are simply never hit.
  async rewrites() {
    const target = process.env.BACKEND_INTERNAL_URL || 'http://backend:8000'
    return [
      { source: '/api/v1/:path*', destination: `${target}/api/v1/:path*` },
      // Profile photo uploads served directly by the backend (StaticFiles).
      { source: '/uploads/:path*', destination: `${target}/uploads/:path*` },
    ]
  },
  async redirects() {
    return [
      // People was folded into Messaging — keep old links working (temporary
      // redirect; not permanent in case the social hub's URLs evolve).
      { source: '/people', destination: '/messages', permanent: false },
      // The quiz moved from the practice workspace to the lesson's Quiz screen. Links to the
      // workspace's own tabs carry ?challenge= or ?tab= and stay there.
      {
        source: '/practice/:lessonId([0-9a-fA-F-]{36})',
        missing: [{ type: 'query', key: 'challenge' }, { type: 'query', key: 'tab' }],
        destination: '/learn/lessons/:lessonId?step=quiz',
        permanent: false,
      },
      { source: '/people/:path*', destination: '/messages', permanent: false },
      ...Object.entries(RETIRED_POSTS).map(([slug, to]) => (
        { source: `/blog/${slug}`, destination: `/blog${to}`, permanent: true }
      )),
    ]
  },
}

module.exports = nextConfig
