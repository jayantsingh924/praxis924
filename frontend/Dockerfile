# Praxis924 frontend — production image.
# Builds the Next.js app and ships the standalone server bundle on a slim,
# non-root runtime with a container healthcheck.

# ---- deps: install node_modules from the lockfile (cached layer) -------------
FROM node:20-alpine AS deps

WORKDIR /app

# .npmrc carries legacy-peer-deps=true for the React 19 peers.
COPY package.json package-lock.json .npmrc ./
RUN npm install

# ---- builder: compile the Next.js standalone output --------------------------
FROM node:20-alpine AS builder

WORKDIR /app

ENV NEXT_TELEMETRY_DISABLED=1 \
    NODE_OPTIONS="--max-old-space-size=1024"

ARG NEXT_PUBLIC_API_URL=/api/v1
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}

# SEO identity. NEXT_PUBLIC_* is inlined at build time, so these must arrive as
# build ARGs — passing them only at runtime leaves the compiled bundle pointing at
# the localhost default, which de-indexes the site (robots.ts treats a non-https
# origin as non-production) and breaks every canonical URL and link preview.
ARG NEXT_PUBLIC_SITE_URL=http://localhost:3000
ENV NEXT_PUBLIC_SITE_URL=${NEXT_PUBLIC_SITE_URL}
ARG NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION=
ENV NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION=${NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION}
ARG NEXT_PUBLIC_BING_SITE_VERIFICATION=
ENV NEXT_PUBLIC_BING_SITE_VERIFICATION=${NEXT_PUBLIC_BING_SITE_VERIFICATION}

# Plausible analytics. Unset = no script is rendered and no third-party request is
# made at all, which is what keeps dev/preview builds out of production stats.
ARG NEXT_PUBLIC_PLAUSIBLE_DOMAIN=
ENV NEXT_PUBLIC_PLAUSIBLE_DOMAIN=${NEXT_PUBLIC_PLAUSIBLE_DOMAIN}
ARG NEXT_PUBLIC_PLAUSIBLE_HOST=
ENV NEXT_PUBLIC_PLAUSIBLE_HOST=${NEXT_PUBLIC_PLAUSIBLE_HOST}

COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

# ---- runner: minimal runtime with only the standalone server -----------------
FROM node:20-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0

RUN apk add --no-cache curl \
    && addgroup -g 10001 -S nodejs \
    && adduser -S -u 10001 -G nodejs nextjs

# Standalone output bundles a minimal node_modules + server.js.
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static
COPY --from=builder --chown=nextjs:nodejs /app/public ./public

USER nextjs

EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -fsS http://localhost:3000/ || exit 1

CMD ["node", "server.js"]
