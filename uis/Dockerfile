# Web UIs (public site + backoffice): ONE Next.js app, run as two containers on different ports.
# Build context is the REPO ROOT (see docker-compose.yml): uis/web imports ../../src (alias @m2/*).
# Production image: multi-stage, production dependencies only, non-root, listens on 0.0.0.0.

# 1) all dependencies, needed to build
FROM node:22-alpine AS deps
WORKDIR /app/uis/web
COPY uis/web/package.json uis/web/package-lock.json ./
RUN npm ci

# 2) build
FROM node:22-alpine AS build
WORKDIR /app
COPY src ./src
COPY uis/web ./uis/web
COPY --from=deps /app/uis/web/node_modules ./uis/web/node_modules
WORKDIR /app/uis/web
# next.config.ts rewrites and NEXT_PUBLIC_* are fixed at BUILD time, so they are build args
# (public values only, never secrets). FASTAPI_URL must use the compose service name (http://api:8000).
ARG FASTAPI_URL
ARG NEXT_PUBLIC_API_URL
ARG NEXT_PUBLIC_BACKOFFICE_API_URL
ENV FASTAPI_URL=$FASTAPI_URL \
    NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL \
    NEXT_PUBLIC_BACKOFFICE_API_URL=$NEXT_PUBLIC_BACKOFFICE_API_URL \
    NEXT_TELEMETRY_DISABLED=1
RUN npm run build

# 3) production dependencies only (no TypeScript, ESLint, Jest, Tailwind...)
FROM node:22-alpine AS prod-deps
WORKDIR /app/uis/web
COPY uis/web/package.json uis/web/package-lock.json ./
RUN npm ci --omit=dev

# 4) final image: only what is needed to run
FROM node:22-alpine AS runner
WORKDIR /app/uis/web
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000
COPY --from=prod-deps --chown=node:node /app/uis/web/node_modules ./node_modules
COPY --from=build --chown=node:node /app/uis/web/.next ./.next
COPY --from=build --chown=node:node /app/uis/web/public ./public
COPY --from=build --chown=node:node /app/uis/web/package.json /app/uis/web/next.config.ts ./
USER node
# Public site 3000; the backoffice container sets PORT=3001 (same image).
EXPOSE 3000
# -H 0.0.0.0: reachable from outside the container. sh -c so ${PORT} is read at start; exec keeps node as PID 1.
CMD ["sh", "-c", "exec node_modules/.bin/next start -H 0.0.0.0 -p ${PORT}"]
