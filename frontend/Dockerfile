# Multi-stage Dockerfile — Client Web React + Vite (AREA MVP)
# Aligné avec l'infra mercury (versions verrouillées, zéro :latest)

# Étape 1 : Build du bundle React / Vite
FROM node:22.13.0-alpine3.21 AS builder

WORKDIR /app

COPY src/web/package.json src/web/package-lock.json ./
RUN npm ci

COPY src/web/index.html src/web/tsconfig.json src/web/vite.config.ts ./
COPY src/web/public/ ./public/
COPY src/web/src/ ./src/

RUN npm run build

# Étape 2 : Serveur statique Nginx minimal
FROM nginx:1.27.3-alpine

COPY src/web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80
