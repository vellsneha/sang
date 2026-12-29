# The owner's dashboard. Reached only through an SSH tunnel.
FROM node:22-bookworm-slim
ENV NEXT_TELEMETRY_DISABLED=1
RUN corepack enable
WORKDIR /srv
COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yam[l] ./
RUN pnpm install --frozen-lockfile
COPY frontend .
ARG API_URL=http://api:8100
RUN API_URL=$API_URL pnpm build
CMD ["node_modules/.bin/next", "start", "-H", "0.0.0.0", "-p", "3100"]
