# Frontend: build the Vite app, then serve it with Caddy (which also proxies /api to the backend and does HTTPS).
# Build context is the repo root (see docker-compose.yml).
FROM node:22-alpine AS build
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM caddy:2-alpine
COPY deploy/Caddyfile /etc/caddy/Caddyfile
COPY --from=build /src/dist /srv
