# Personal Sonnet System - Claude Code Context

## Project Overview

A full-stack AI assistant application with intelligent provider routing, cost optimization, and interactive analytics dashboard.

**Status**: ✅ **Fully Operational** - All systems running with enhanced analytics dashboard

## System Architecture

### Backend (FastAPI + SQLite)
- **Location**: `D:\AI applications\personal-sonnet-system\`
- **Port**: `http://127.0.0.1:8000`
- **Database**: SQLite (`conversations.db`)
- **Language**: Python 3.x

**Key Features**:
- Multi-provider AI routing (Together AI, Groq, OpenAI)
- Cost-optimized model selection
- Circuit breaker pattern for reliability
- Real-time health monitoring
- Comprehensive usage analytics

### Frontend (Next.js + TypeScript)
- **Location**: `D:\AI applications\personal-sonnet-system\frontend\`
- **Port**: `http://localhost:3002` (auto-selected due to port conflicts)
- **Framework**: Next.js 14.2.31 with TypeScript
- **Styling**: Tailwind CSS + Headless UI

**Key Components**:
- Interactive chat interface with provider selection
- **Enhanced Analytics Dashboard** (newly implemented)
- Conversation history management
- System settings and health monitoring

## Recent Major Enhancement: Interactive Analytics Dashboard

### 📊 New Analytics Components

1. **AnalyticsDashboard.tsx** - Main dashboard component
   - Real-time metrics with auto-refresh (SWR)
   - Interactive Recharts visualizations
   - Time period selection (7d, 30d, 90d)
   - Responsive design with Framer Motion animations

2. **Analytics Types** (`frontend/types/analytics.ts`)
   - Complete TypeScript interfaces for all analytics data
   - Chart data structures and dashboard state management
   - Time range and filtering options

3. **Analytics Utilities** (`frontend/lib/analytics.ts`)
   - Data processing and transformation functions
   - Chart formatting and color schemes
   - Performance calculations and health scoring

### 📈 Dashboard Features

**KPI Cards**:
- Total Requests, Cost, Tokens, Active Providers
- Trend indicators and percentage changes
- Color-coded icons and responsive layout

**Interactive Charts**:
- **Provider Performance**: Bar chart comparing requests and response times
- **Token Distribution**: Pie chart showing usage by provider
- **Response Times**: Horizontal bar chart for easy comparison
- **Cost Efficiency**: Provider rankings with efficiency ratings

**Real-time Updates**:
- 30-second refresh for usage stats
- 60-second refresh for analytics data
- Live system health monitoring
- Graceful error handling and loading states

## API Endpoints

### Analytics Endpoints (Enhanced)
```
GET /api/usage              - Current usage statistics
GET /api/analytics?days=X   - Time-based analytics
GET /api/analytics/providers?days=X - Provider-specific data  
GET /api/costs/daily?date=X - Daily cost breakdown
GET /api/health            - System health status
```

### Chat & Conversation Endpoints
```
POST /api/chat             - Send chat message
GET /api/conversations     - List conversations
GET /api/conversations/:id - Get specific conversation
DELETE /api/conversations/:id - Delete conversation
POST /api/conversations/search - Search conversations
```

## Current System Status

### Active Providers
- **Groq**: 5 requests, ~0.64s avg response time, $0.0000985 cost
- **OpenAI**: 1 request, ~2.01s avg response time, $0.003383 cost
- **Together AI**: Available but unused in current session

### Performance Metrics
- **Total Requests**: 6
- **Total Tokens**: 1,741
- **Total Cost**: $0.0035
- **System Health**: 100% (Excellent)
- **Active Providers**: 2/3

## Development Commands

### Backend
```bash
cd "D:\AI applications\personal-sonnet-system"
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend  
```bash
cd "D:\AI applications\personal-sonnet-system\frontend"
npm run dev          # Development server
npm run build        # Production build
npm run type-check   # TypeScript validation
npm run lint         # ESLint checking
```

## Key Dependencies

### Frontend
- **Next.js 14.2.31** - React framework
- **Recharts 2.8.0** - Interactive charts (newly utilized)
- **Framer Motion 10.16.16** - Animations
- **SWR 2.2.4** - Data fetching and caching
- **Tailwind CSS 3.4.0** - Styling
- **TypeScript 5.3.3** - Type safety

### Backend
- **FastAPI** - Web framework
- **SQLite** - Database
- **Circuit Breaker** - Reliability pattern
- **Multiple AI Providers** - Together AI, Groq, OpenAI

## Project Structure

```
personal-sonnet-system/
├── main.py                          # FastAPI backend
├── conversations.db                 # SQLite database
├── frontend/
│   ├── app/page.tsx                # Main application with tabs
│   ├── components/
│   │   ├── ChatInterface.tsx       # Chat component
│   │   └── AnalyticsDashboard.tsx  # 🆕 Enhanced analytics
│   ├── types/
│   │   ├── index.ts                # Core types
│   │   └── analytics.ts            # 🆕 Analytics types
│   ├── lib/
│   │   ├── api.ts                  # API client
│   │   └── analytics.ts            # 🆕 Analytics utilities
│   └── package.json
└── CLAUDE.md                       # This context file
```

## Recent Session Accomplishments

### Phase 2 Enhancement: Interactive Analytics Dashboard
✅ **Completed Tasks**:
1. Analyzed existing basic analytics implementation
2. Tested all available analytics endpoints and data structure
3. Created comprehensive TypeScript types for analytics
4. Built utility functions for data processing and chart preparation
5. Implemented interactive Recharts components with real-time data
6. Updated main page to use new AnalyticsDashboard component
7. Fixed all TypeScript compilation errors
8. Successfully tested with multiple providers and diverse data

**Result**: Transformed basic stats display into a comprehensive, interactive analytics dashboard with real-time updates, beautiful visualizations, and actionable insights.

## Usage Notes for Future Sessions

1. **Both servers should be running**: Backend on 8000, Frontend on 3002
2. **Analytics data is live**: Dashboard updates automatically via SWR
3. **Multi-provider testing**: Make requests with different providers to see varied analytics
4. **TypeScript strict**: All components are fully typed and error-free
5. **Responsive design**: Dashboard works on all screen sizes
6. **Cost tracking**: Real-time cost monitoring across all providers

**Database persists all data** - conversation history and usage statistics are maintained between sessions.

The system now provides production-ready analytics capabilities suitable for monitoring AI usage patterns, costs, and performance in a real-world deployment.