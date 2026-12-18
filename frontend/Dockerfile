# ==========================================
# Retail AI Frontend - Multi-Stage Dockerfile
# ==========================================

# Stage 1: Build static assets with Node.js
FROM node:20-alpine as builder

WORKDIR /app

# Install dependencies
COPY package*.json ./
RUN npm ci

# Copy sources and build Vite production bundle
COPY . .
RUN npm run build

# Stage 2: Serve optimized assets with Nginx
FROM nginx:1.25-alpine

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
