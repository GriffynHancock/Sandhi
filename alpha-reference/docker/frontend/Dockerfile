# Multi-stage build for React frontend
# Stage 1: Builder - Build the React application
FROM node:20-alpine AS builder

# Set working directory
WORKDIR /build

# Copy package files (build context has space in dir name — use bind mount + cp)
RUN --mount=type=bind,source=.,target=/ctx \
    cp "/ctx/Sandhi UI/package.json" "/ctx/Sandhi UI/package-lock.json" .

# Install dependencies (including dev for build)
RUN npm ci --legacy-peer-deps

# Copy source code
RUN --mount=type=bind,source=.,target=/ctx \
    cp -r "/ctx/Sandhi UI/." .

# Build argument for API base URL
ARG VITE_API_BASE=http://localhost:8001/api
ENV VITE_API_BASE=${VITE_API_BASE}

# Remove any stale pre-built output before building
RUN rm -rf build dist

# Build the application
RUN npm run build

# Stage 2: Production - Serve with nginx
FROM nginx:alpine

# Install curl for healthcheck
RUN apk add --no-cache curl

# Copy custom nginx configuration
COPY docker/frontend/nginx.conf /etc/nginx/conf.d/default.conf

# Copy built application from builder
COPY --from=builder /build/build /usr/share/nginx/html

# Remove default nginx config
RUN rm -f /etc/nginx/conf.d/default.conf.default

# Create directories and fix permissions for non-root nginx
RUN mkdir -p /var/cache/nginx/client_temp /run && \
    touch /run/nginx.pid && \
    chown -R nginx:nginx /var/cache/nginx /run/nginx.pid && \
    chown -R nginx:nginx /usr/share/nginx/html && \
    chmod -R 755 /usr/share/nginx/html

# Switch to nginx user (non-root)
USER nginx

# Expose port
EXPOSE 80

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:80 || exit 1

# Start nginx
CMD ["nginx", "-g", "daemon off;"]
