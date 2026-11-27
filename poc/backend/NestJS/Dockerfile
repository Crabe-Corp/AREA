# ==========================================
# Multi-stage Dockerfile pour le POC NestJS
# Sécurité : Image Alpine minimale + Utilisateur non-root
# ==========================================

# Étape 1 : Build de l'application
FROM node:22.13.0-alpine3.21 AS builder

WORKDIR /app

# Copie des manifestes de dépendances
COPY package*.json tsconfig.json ./

# Installation des dépendances avec versions verrouillées (package-lock.json)
RUN npm ci

# Copie du code source
COPY src/ ./src/

# Compilation TypeScript -> dist/
RUN npm run build

# Élagage des dépendances de dev pour ne conserver que la production
RUN npm prune --omit=dev

# ------------------------------------------
# Étape 2 : Image d'exécution de Production
# ------------------------------------------
FROM node:22.13.0-alpine3.21 AS runner

WORKDIR /app

ENV NODE_ENV=production
ENV PORT=8080

# Ajout d'outils minimaux pour le Healthcheck sans privilèges
RUN apk add --no-cache curl

# Copie des dépendances de production et du build compilé depuis l'étape 1
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/package.json ./package.json

# Mesure de sécurité SEC-* : Exécution avec l'utilisateur standard non-root 'node' (UID 1000)
USER node

EXPOSE 8080

# Healthcheck périodique sur le endpoint standard /about.json
HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8080/about.json || exit 1

# Démarrage du serveur compilé
CMD ["node", "dist/main.js"]
