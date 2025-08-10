# Multi-stage Docker build for Personal Sonnet System

# Backend Stage
FROM python:3.12-slim as backend
WORKDIR /app/backend
COPY backend/ .
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

# Frontend Stage  
FROM node:18-alpine as frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci --only=production
COPY frontend/ .
RUN npm run build

FROM node:18-alpine as frontend
WORKDIR /app/frontend
COPY --from=frontend-builder /app/frontend/.next ./.next
COPY --from=frontend-builder /app/frontend/public ./public
COPY --from=frontend-builder /app/frontend/package*.json ./
RUN npm ci --only=production && npm cache clean --force
EXPOSE 3000
CMD ["npm", "start"]

# Full-stack production image
FROM nginx:alpine as production
COPY --from=frontend-builder /app/frontend/.next/static /usr/share/nginx/html/_next/static
COPY --from=frontend-builder /app/frontend/public /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]