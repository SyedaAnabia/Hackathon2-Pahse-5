# ---------- Stage 1: Base ----------
FROM node:18-alpine AS base
WORKDIR /app
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

# Install required libraries
RUN apk add --no-cache libc6-compat

# ---------- Stage 2: Dependencies ----------
FROM base AS deps
WORKDIR /app

# Copy package files and install dependencies
COPY package*.json ./
RUN npm ci

# ---------- Stage 3: Builder ----------
FROM base AS builder
WORKDIR /app

# Copy installed node_modules from deps stage
COPY --from=deps /app/node_modules ./node_modules

# Copy all source files including tsconfig and next.config.js
COPY . .

# Optional: verify src folder is copied
RUN ls -la ./src

# Build Next.js app (standalone mode)
RUN npm run build

# ---------- Stage 4: Runner ----------
FROM base AS runner
WORKDIR /app

# Create non-root user
RUN addgroup --system --gid 1001 nodejs \
    && adduser --system --uid 1001 nextjs

# Copy necessary files from builder
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public
COPY --from=builder /app/package*.json ./

# Set ownership
RUN chown -R nextjs:nodejs /app
USER nextjs

# Expose port
EXPOSE 3000
ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

# Start Next.js standalone server
CMD ["node", "server.js"]
