FROM node:22-bookworm-slim AS dependencies

WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm install --global pnpm@10.18.2
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

FROM dependencies AS builder

ARG NEXT_PUBLIC_SHOW_SETTINGS_MENU=false
ARG NEXT_PUBLIC_LK_RECORD_ENDPOINT=
ENV NEXT_PUBLIC_SHOW_SETTINGS_MENU=$NEXT_PUBLIC_SHOW_SETTINGS_MENU \
    NEXT_PUBLIC_LK_RECORD_ENDPOINT=$NEXT_PUBLIC_LK_RECORD_ENDPOINT
COPY frontend/ ./
RUN pnpm build

FROM node:22-bookworm-slim AS runtime

WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0 \
    PORT=3000
COPY --from=builder --chown=node:node /app/.next/standalone ./
COPY --from=builder --chown=node:node /app/.next/static ./.next/static
COPY --from=builder --chown=node:node /app/public ./public
USER node

EXPOSE 3000
CMD ["node", "server.js"]
