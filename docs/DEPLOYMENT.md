# Personal Sonnet System - Deployment Guide

## Production Deployment Options

### Option 1: Railway (Recommended)

#### Prerequisites
- Railway account
- GitHub repository
- API keys for all providers

#### Steps
1. **Connect Repository**
   ```bash
   # Connect your GitHub repo to Railway
   # Railway will auto-detect the railway.toml configuration
   ```

2. **Environment Variables**
   Set these in Railway dashboard:
   ```
   TOGETHER_AI_API_KEY=your_together_ai_key
   GROQ_API_KEY=your_groq_key
   OPENAI_API_KEY=your_openai_key
   DATABASE_URL=postgresql://user:pass@host:port/db
   NODE_ENV=production
   ```

3. **Database Setup**
   - Add PostgreSQL plugin in Railway
   - Database will auto-migrate on first run

4. **Deploy**
   ```bash
   # Push to main branch triggers auto-deployment
   git push origin main
   ```

### Option 2: Docker Deployment

#### Local Docker Setup
```bash
# Clone repository
git clone <your-repo-url>
cd personal-sonnet-system

# Copy environment file
cp .env.production .env
# Edit .env with your API keys

# Build and run with Docker Compose
docker-compose up -d

# Check logs
docker-compose logs -f
```

#### Production Docker
```bash
# Build production image
docker build -t personal-sonnet-system .

# Run with environment variables
docker run -d \
  -p 80:80 \
  -e TOGETHER_AI_API_KEY=your_key \
  -e GROQ_API_KEY=your_key \
  -e OPENAI_API_KEY=your_key \
  --name personal-sonnet \
  personal-sonnet-system
```

### Option 3: Manual Deployment (VPS)

#### Server Requirements
- Ubuntu 20.04+ / CentOS 8+
- Python 3.12+
- Node.js 18+
- 1GB+ RAM
- 10GB+ disk space

#### Installation
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and Node.js
sudo apt install -y python3.12 python3-pip nodejs npm

# Clone and setup backend
git clone <your-repo-url>
cd personal-sonnet-system
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Setup frontend
cd frontend
npm install
npm run build

# Setup environment
cp .env.production .env
# Edit .env with your API keys

# Install PM2 for process management
npm install -g pm2

# Start services
pm2 start backend/main.py --name backend -- --host 0.0.0.0 --port 8000
pm2 start frontend/package.json --name frontend

# Setup auto-start
pm2 startup
pm2 save
```

## Environment Configuration

### Required Environment Variables
```bash
# AI Provider Keys (Required)
TOGETHER_AI_API_KEY=together_ai_key_here
GROQ_API_KEY=groq_key_here  
OPENAI_API_KEY=openai_key_here

# Database (Production)
DATABASE_URL=postgresql://user:pass@host:port/database

# Application
NODE_ENV=production
API_HOST=0.0.0.0
API_PORT=8000
FRONTEND_PORT=3000
```

### Optional Configuration
```bash
# Analytics
ANALYTICS_RETENTION_DAYS=90
ENABLE_ANALYTICS=true

# Performance
MAX_CONCURRENT_REQUESTS=100
REQUEST_TIMEOUT=30

# Logging
LOG_LEVEL=INFO
ENABLE_ACCESS_LOG=true
```

## Database Migration

### SQLite to PostgreSQL (Production)
```bash
# Export SQLite data
sqlite3 conversations.db .dump > export.sql

# Import to PostgreSQL
psql postgresql://user:pass@host:port/db < export.sql

# Update DATABASE_URL in .env
DATABASE_URL=postgresql://user:pass@host:port/db
```

## Monitoring & Maintenance

### Health Checks
```bash
# Backend health
curl http://your-domain/health

# Frontend health  
curl http://your-domain/

# Analytics data
curl http://your-domain/api/usage
```

### Log Monitoring
```bash
# Docker logs
docker-compose logs -f backend
docker-compose logs -f frontend

# PM2 logs
pm2 logs backend
pm2 logs frontend

# System logs
journalctl -u your-service -f
```

### Backup Strategy
```bash
# Database backup
pg_dump postgresql://user:pass@host:port/db > backup-$(date +%Y%m%d).sql

# Full system backup
tar -czf backup-$(date +%Y%m%d).tar.gz \
  --exclude=node_modules \
  --exclude=venv \
  --exclude=.git \
  .
```

## Performance Optimization

### Frontend Optimization
- Enable Next.js compression
- Configure CDN for static assets
- Enable service worker caching
- Optimize image loading

### Backend Optimization
- Use connection pooling
- Configure Redis caching
- Enable gzip compression
- Monitor memory usage

### Database Optimization
- Index frequently queried columns
- Regular VACUUM and ANALYZE
- Monitor slow queries
- Consider read replicas for high traffic

## Troubleshooting

### Common Issues

#### "Module not found" errors
```bash
# Reinstall dependencies
pip install -r requirements.txt
cd frontend && npm install
```

#### Database connection errors
```bash
# Check DATABASE_URL format
# Verify database is running
# Check network connectivity
```

#### API key errors
```bash
# Verify all three provider keys are set
# Test keys with direct API calls
# Check key permissions and quotas
```

#### Port binding errors
```bash
# Check if ports are already in use
netstat -tulpn | grep :8000
netstat -tulpn | grep :3000

# Kill conflicting processes
sudo lsof -ti:8000 | xargs sudo kill -9
```

### Performance Issues
- Monitor CPU and memory usage
- Check database query performance
- Analyze API response times
- Review error rates in logs

## Security Considerations

### Production Security
- Use HTTPS/SSL certificates
- Set strong environment passwords
- Regular security updates
- Monitor access logs
- Implement rate limiting
- Secure API key storage

### Firewall Configuration
```bash
# Allow necessary ports
sudo ufw allow 22    # SSH
sudo ufw allow 80    # HTTP
sudo ufw allow 443   # HTTPS
sudo ufw enable
```

## Scaling Considerations

### Horizontal Scaling
- Load balancer for frontend
- Multiple backend instances
- Database read replicas
- Redis for session storage

### Vertical Scaling
- Increase server resources
- Optimize memory usage
- Database performance tuning
- CDN for static assets

This deployment guide provides comprehensive instructions for deploying the Personal Sonnet System in production environments with proper monitoring, security, and scaling considerations.