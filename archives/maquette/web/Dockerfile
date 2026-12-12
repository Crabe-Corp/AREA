# Multi-stage Dockerfile — Client Web React + Vite (Maquette AREA)
# Aligné avec poc/infra (nginx:1.27-alpine en version verrouillée)

# Étape 1 : Build du bundle React / Vite
FROM node:22.13.0-alpine3.21 AS builder

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY index.html tsconfig.json vite.config.ts ./
COPY src/ ./src/

RUN npm run build

# Étape 2 : Serveur statique Nginx minimal
FROM nginx:1.27.3-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80
