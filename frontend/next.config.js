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
  // Don't fail production builds on lint; CI runs lint as its own gate.
  eslint: { ignoreDuringBuilds: true },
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
      { source: '/people/:path*', destination: '/messages', permanent: false },
    ]
  },
}

module.exports = nextConfig
