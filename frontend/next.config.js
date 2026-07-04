/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Emit a self-contained server bundle (.next/standalone) so the production
  // image ships only the files it needs — no full node_modules copy.
  output: 'standalone',
  // Don't fail production builds on lint; CI runs lint as its own gate.
  eslint: { ignoreDuringBuilds: true },
}

module.exports = nextConfig
