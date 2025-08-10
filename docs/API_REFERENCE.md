# Personal Sonnet System - API Reference

## Base URL
- Development: `http://localhost:8000`
- Production: `https://your-domain.com`

## Authentication
Currently no authentication required (personal use system).

## Core Endpoints

### Chat API

#### POST /api/chat
Send a message to the AI system with intelligent provider routing.

**Request Body:**
```json
{
  "message": "string (required)",
  "conversation_id": "string (optional)",
  "preferred_provider": "groq|together_ai|openai (optional)",
  "priority": "cost|balanced|speed|quality (default: balanced)",
  "complexity_hint": "simple|normal|complex|coding (default: normal)",
  "temperature": "number (0-2, default: 0.7)",
  "max_tokens": "number (default: 1024)",
  "enable_fallback": "boolean (default: true)"
}
```

**Response:**
```json
{
  "response": "AI generated response",
  "conversation_id": "uuid",
  "model_used": "model_name",
  "provider_used": "groq|together_ai|openai",
  "tokens_used": {
    "prompt_tokens": 25,
    "completion_tokens": 150,
    "total_tokens": 175
  },
  "cost": 0.000175,
  "reasoning": "Why this provider/model was selected",
  "response_time": 1.234,
  "fallback_used": false,
  "attempts": 1
}
```

### Conversation Management

#### GET /api/conversations
List all conversations with pagination.

**Query Parameters:**
- `limit`: number (default: 50)
- `offset`: number (default: 0)

**Response:**
```json
[
  {
    "conversation_id": "uuid",
    "message_count": 6,
    "total_tokens": 1250,
    "total_cost": 0.00125,
    "created_at": "2025-08-10T09:30:00Z",
    "last_updated": "2025-08-10T09:45:00Z"
  }
]
```

#### GET /api/conversations/{id}
Get specific conversation with all messages.

**Response:**
```json
{
  "id": "uuid",
  "messages": [
    {
      "role": "user|assistant",
      "content": "message content",
      "timestamp": "2025-08-10T09:30:00Z",
      "model": "model_name",
      "provider": "provider_name",
      "tokens_used": {
        "total_tokens": 100,
        "input_tokens": 25,
        "output_tokens": 75
      },
      "cost": 0.0001,
      "response_time": 1.5
    }
  ],
  "created_at": "2025-08-10T09:30:00Z",
  "last_updated": "2025-08-10T09:45:00Z",
  "total_tokens": 1250,
  "total_cost": 0.00125
}
```

#### DELETE /api/conversations/{id}
Delete a specific conversation.

**Response:**
```json
{
  "deleted": true,
  "conversation_id": "uuid"
}
```

#### POST /api/conversations/search
Search conversations by content.

**Request Body:**
```json
{
  "query": "search term",
  "limit": 10
}
```

**Response:**
```json
{
  "query": "search term",
  "results": [
    {
      "conversation_id": "uuid",
      "messages": [/* matching messages */],
      "total_cost": 0.00125,
      "created_at": "2025-08-10T09:30:00Z"
    }
  ],
  "count": 5
}
```

### Analytics & Monitoring

#### GET /api/usage
Get current usage statistics.

**Response:**
```json
{
  "total_requests": 150,
  "total_tokens": 45000,
  "total_cost": 0.045,
  "provider_usage": {
    "groq": {
      "requests": 100,
      "tokens": 25000,
      "cost": 0.0025
    },
    "openai": {
      "requests": 40,
      "tokens": 15000,
      "cost": 0.015
    },
    "together_ai": {
      "requests": 10,
      "tokens": 5000,
      "cost": 0.005
    }
  },
  "available_models": [
    {
      "key": "groq-llama-8b",
      "provider": "groq",
      "model_name": "llama3-8b-8192",
      "cost_per_1k_input": 0.05,
      "cost_per_1k_output": 0.08,
      "max_tokens": 8192,
      "context_window": 8192
    }
  ],
  "provider_health": {
    "groq": {
      "is_healthy": true,
      "circuit_state": "closed",
      "consecutive_failures": 0,
      "total_requests": 100,
      "total_failures": 0,
      "failure_rate": 0.0,
      "avg_response_time": 0.65,
      "last_check": "2025-08-10T09:45:00Z"
    }
  }
}
```

#### GET /api/analytics?days={days}
Get analytics data for specified time period.

**Query Parameters:**
- `days`: number (7, 30, 90 - default: 30)

**Response:**
```json
{
  "period_days": 30,
  "total_requests": 150,
  "total_tokens": 45000,
  "total_cost": 0.045,
  "active_providers": 3,
  "provider_breakdown": {
    "groq": {
      "requests": 100,
      "tokens": 25000,
      "cost": 0.0025,
      "avg_response_time": 0.65
    }
  }
}
```

#### GET /api/analytics/providers?days={days}
Get detailed provider analytics.

**Response:**
```json
{
  "period_days": 30,
  "total_requests": 150,
  "total_tokens": 45000,
  "total_cost": 0.045,
  "active_providers": 3,
  "provider_breakdown": {
    "groq": {
      "requests": 100,
      "tokens": 25000,
      "cost": 0.0025,
      "avg_response_time": 0.65
    }
  },
  "provider_health": {
    "groq": {
      "is_healthy": true,
      "circuit_state": "closed",
      "consecutive_failures": 0,
      "total_requests": 100,
      "total_failures": 0,
      "failure_rate": 0.0,
      "avg_response_time": 0.65,
      "last_check": "2025-08-10T09:45:00Z"
    }
  }
}
```

#### GET /api/costs/daily?date={date}
Get daily cost breakdown.

**Query Parameters:**
- `date`: string (YYYY-MM-DD format, default: today)

**Response:**
```json
{
  "date": "2025-08-10",
  "stats": {
    "period_days": 1,
    "total_requests": 15,
    "total_tokens": 4500,
    "total_cost": 0.0045,
    "active_providers": 2,
    "provider_breakdown": {
      "groq": {
        "requests": 10,
        "tokens": 2500,
        "cost": 0.00025,
        "avg_response_time": 0.65
      }
    }
  }
}
```

### System Health

#### GET /health
System health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "providers": {
    "groq": {
      "api_healthy": true,
      "monitor_healthy": true,
      "circuit_state": "closed",
      "consecutive_failures": 0,
      "avg_response_time": 0.65
    }
  },
  "available_providers": ["groq", "together_ai", "openai"],
  "total_providers": 3,
  "database": {
    "status": "healthy",
    "conversations_count": 25,
    "database_path": "conversations.db",
    "database_size_mb": 1.5
  }
}
```

#### GET /api/database/stats
Database statistics and health.

**Response:**
```json
{
  "conversations_count": 25,
  "messages_count": 150,
  "usage_stats_count": 50,
  "provider_health_count": 300,
  "database_size_mb": 1.5,
  "oldest_conversation": "2025-08-01T10:00:00Z",
  "newest_conversation": "2025-08-10T09:45:00Z"
}
```

### Administrative

#### GET /api/models
Get available AI models and their configurations.

**Response:**
```json
[
  {
    "key": "groq-llama-8b",
    "provider": "groq",
    "model_name": "llama3-8b-8192",
    "cost_per_1k_input": 0.05,
    "cost_per_1k_output": 0.08,
    "max_tokens": 8192,
    "context_window": 8192
  }
]
```

#### POST /api/database/backup
Create database backup.

**Response:**
```json
{
  "backup_created": true,
  "filename": "backup-20250810-094500.db",
  "size_mb": 1.5,
  "timestamp": "2025-08-10T09:45:00Z"
}
```

## Error Responses

All endpoints return errors in this format:

```json
{
  "detail": "Error description",
  "error_code": "ERROR_TYPE",
  "timestamp": "2025-08-10T09:45:00Z"
}
```

### HTTP Status Codes
- `200`: Success
- `201`: Created
- `400`: Bad Request
- `404`: Not Found
- `422`: Validation Error
- `429`: Rate Limited
- `500`: Internal Server Error
- `503`: Service Unavailable

### Common Error Codes
- `INVALID_REQUEST`: Request validation failed
- `PROVIDER_UNAVAILABLE`: AI provider is down
- `CONVERSATION_NOT_FOUND`: Conversation ID doesn't exist
- `RATE_LIMIT_EXCEEDED`: Too many requests
- `DATABASE_ERROR`: Database operation failed
- `API_KEY_INVALID`: Provider API key is invalid

## Rate Limits
- Chat API: 60 requests per minute
- Analytics API: 120 requests per minute
- Other APIs: 100 requests per minute

## SDK Usage Examples

### cURL Examples
```bash
# Send chat message
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!", "priority": "speed"}'

# Get usage statistics
curl "http://localhost:8000/api/usage"

# Get conversation
curl "http://localhost:8000/api/conversations/uuid-here"
```

### JavaScript/TypeScript
```typescript
const response = await fetch('/api/chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    message: 'Hello!',
    priority: 'speed'
  })
});
const data = await response.json();
```

### Python
```python
import requests

response = requests.post('http://localhost:8000/api/chat', json={
    'message': 'Hello!',
    'priority': 'speed'
})
data = response.json()
```

This API provides comprehensive functionality for AI chat interactions, conversation management, analytics, and system monitoring with intelligent provider routing and cost optimization.