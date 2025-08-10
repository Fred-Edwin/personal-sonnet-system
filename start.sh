#!/bin/bash

# Railway deployment start script
echo "Starting Personal Sonnet System on Railway..."

# Set default port if not provided by Railway
export PORT=${PORT:-8000}

# Start backend server
echo "Starting backend on port $PORT..."
cd /app && python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT