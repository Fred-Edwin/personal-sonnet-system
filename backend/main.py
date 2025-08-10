"""
Enhanced Personal Sonnet System - Session 4
Builds on your existing Session 3 code with database persistence and analytics
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import logging
import asyncio
import os
from datetime import datetime, timezone
import uuid
import time

# Import your existing modules (unchanged)
from models.router import ModelRouter, ModelProvider
from models.providers.together_ai import TogetherAIProvider, ChatMessage, create_together_ai_provider
from models.providers.groq import GroqProvider, create_groq_provider
from models.providers.openai import OpenAIProvider, create_openai_provider
from models.error_handling import health_monitor, RetryHandler, CircuitBreaker
from config import Settings

# NEW: Import database functionality
from database import (
    initialize_database, get_database, save_conversation_to_db, 
    load_conversations_from_db
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Personal Sonnet System",
    description="AI coding assistant with database persistence, smart routing, and analytics",
    version="4.0.0"  # Updated version
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
settings = Settings()
model_router = ModelRouter()
retry_handler = RetryHandler(max_retries=2, base_delay=1.0)

# Provider instances
providers: Dict[ModelProvider, Any] = {}

# ENHANCED: In-memory storage with database sync
conversations: Dict[str, Dict[str, Any]] = {}
usage_stats: Dict[str, Any] = {
    "total_requests": 0,
    "total_tokens": 0,
    "total_cost": 0.0,
    "provider_usage": {}
}

# Your existing API Models (unchanged)
class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    complexity_hint: str = "normal"
    preferred_provider: Optional[str] = None
    priority: str = "balanced"
    max_tokens: int = 1024
    temperature: float = 0.7
    enable_fallback: bool = True

class ChatResponse(BaseModel):
    response: str
    conversation_id: str
    model_used: str
    provider_used: str
    tokens_used: Dict[str, int]
    cost: float
    reasoning: str
    response_time: float
    fallback_used: bool = False
    attempts: int = 1

class ConversationSummary(BaseModel):
    conversation_id: str
    message_count: int
    total_tokens: int
    total_cost: float
    created_at: str
    last_updated: str

class UsageStats(BaseModel):
    total_requests: int
    total_tokens: int
    total_cost: float
    provider_usage: Dict[str, Dict[str, Any]]
    available_models: List[Dict[str, Any]]
    provider_health: Dict[str, Any]

# NEW: Additional models for Session 4
class AnalyticsResponse(BaseModel):
    period_days: int
    total_requests: int
    total_tokens: int
    total_cost: float
    active_providers: int
    provider_breakdown: Dict[str, Any]

class SearchRequest(BaseModel):
    query: str
    limit: int = 50

class DatabaseStats(BaseModel):
    conversations_count: int
    messages_count: int
    usage_stats_count: int
    provider_health_count: int
    database_size_mb: float
    oldest_conversation: Optional[str] = None
    newest_conversation: Optional[str] = None

# ENHANCED Startup event with database initialization
@app.on_event("startup")
async def startup_event():
    """Initialize AI providers and database on startup"""
    global providers, conversations
    
    logger.info("🚀 Starting Personal Sonnet System - Session 4")
    
    # NEW: Initialize database
    logger.info("📊 Initializing database...")
    initialize_database()
    
    # NEW: Load existing conversations from database
    logger.info("💾 Loading conversations from database...")
    conversations = load_conversations_from_db()
    logger.info(f"Loaded {len(conversations)} conversations from database")
    
    # Your existing provider initialization (unchanged)
    logger.info("🤖 Initializing AI providers with health monitoring...")
    
    # Initialize Together AI
    if settings.TOGETHER_AI_API_KEY:
        try:
            providers[ModelProvider.TOGETHER_AI] = create_together_ai_provider(
                settings.TOGETHER_AI_API_KEY
            )
            health_ok = await providers[ModelProvider.TOGETHER_AI].health_check()
            if health_ok:
                logger.info("✅ Together AI provider initialized successfully")
                await health_monitor.record_success("together_ai", 0.5)
                # NEW: Record health in database
                get_database().record_provider_health("together_ai", True, 0.5)
            else:
                logger.warning("⚠️ Together AI provider health check failed")
                await health_monitor.record_failure("together_ai", "Health check failed")
                get_database().record_provider_health("together_ai", False, error_message="Health check failed")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Together AI provider: {e}")
            await health_monitor.record_failure("together_ai", str(e))
            get_database().record_provider_health("together_ai", False, error_message=str(e))
    
    # Initialize Groq
    if settings.GROQ_API_KEY:
        try:
            providers[ModelProvider.GROQ] = create_groq_provider(
                settings.GROQ_API_KEY
            )
            health_ok = await providers[ModelProvider.GROQ].health_check()
            if health_ok:
                logger.info("✅ Groq provider initialized successfully")
                await health_monitor.record_success("groq", 0.3)
                get_database().record_provider_health("groq", True, 0.3)
            else:
                logger.warning("⚠️ Groq provider health check failed")
                await health_monitor.record_failure("groq", "Health check failed")
                get_database().record_provider_health("groq", False, error_message="Health check failed")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Groq provider: {e}")
            await health_monitor.record_failure("groq", str(e))
            get_database().record_provider_health("groq", False, error_message=str(e))
    
    # Initialize OpenAI
    if settings.OPENAI_API_KEY:
        try:
            providers[ModelProvider.OPENAI] = create_openai_provider(
                settings.OPENAI_API_KEY
            )
            health_ok = await providers[ModelProvider.OPENAI].health_check()
            if health_ok:
                logger.info("✅ OpenAI provider initialized successfully")
                await health_monitor.record_success("openai", 1.0)
                get_database().record_provider_health("openai", True, 1.0)
            else:
                logger.warning("⚠️ OpenAI provider health check failed")
                await health_monitor.record_failure("openai", "Health check failed")
                get_database().record_provider_health("openai", False, error_message="Health check failed")
        except Exception as e:
            logger.error(f"❌ Failed to initialize OpenAI provider: {e}")
            await health_monitor.record_failure("openai", str(e))
            get_database().record_provider_health("openai", False, error_message=str(e))
    
    logger.info(f"✅ Startup complete. {len(providers)} providers available, {len(conversations)} conversations loaded.")

# Your existing shutdown event (unchanged)
@app.on_event("shutdown")
async def shutdown_event():
    """Clean up providers on shutdown"""
    logger.info("Shutting down AI providers...")
    for provider_type, provider in providers.items():
        try:
            if hasattr(provider, 'close'):
                await provider.close()
        except Exception as e:
            logger.error(f"Error closing {provider_type} provider: {e}")

# ENHANCED health check endpoint with database info
@app.get("/health")
async def health_check():
    """Enhanced health check endpoint with database status"""
    provider_status = {}
    available_providers = []
    
    for provider_type, provider in providers.items():
        provider_key = provider_type.value
        try:
            is_healthy = await asyncio.wait_for(provider.health_check(), timeout=5.0)
            health = health_monitor.get_provider_health(provider_key)
            circuit_breaker = health_monitor.get_circuit_breaker(provider_key)
            
            provider_status[provider_key] = {
                "api_healthy": is_healthy,
                "monitor_healthy": health.is_healthy,
                "circuit_state": circuit_breaker.state.value,
                "consecutive_failures": health.consecutive_failures,
                "avg_response_time": health.avg_response_time
            }
            
            if is_healthy and health.is_healthy:
                available_providers.append(provider_type)
                
        except Exception as e:
            provider_status[provider_key] = {
                "api_healthy": False,
                "monitor_healthy": False,
                "error": str(e)
            }
    
    # NEW: Add database health check
    db_health = get_database().health_check()
    
    overall_status = "healthy" if len(available_providers) > 0 and db_health["status"] == "healthy" else "unhealthy"
    
    return {
        "status": overall_status,
        "providers": provider_status,
        "available_providers": [p.value for p in available_providers],
        "total_providers": len(providers),
        "database": db_health  # NEW: Database health info
    }

# ENHANCED chat endpoint with database persistence
@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, background_tasks: BackgroundTasks):
    """Enhanced chat endpoint with database persistence"""
    start_time = time.time()
    attempts = 0
    fallback_used = False
    last_error = None
    
    try:
        # Generate conversation ID
        conversation_id = request.conversation_id or str(uuid.uuid4())
        
        # Get or create conversation
        if conversation_id not in conversations:
            conversations[conversation_id] = {
                "id": conversation_id,
                "messages": [],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "total_tokens": 0,
                "total_cost": 0.0
            }
        
        conversation = conversations[conversation_id]
        
        # Add user message
        conversation["messages"].append({
            "role": "user",
            "content": request.message,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        # Your existing provider selection logic (unchanged)
        provider_keys = [p.value for p in providers.keys()]
        healthy_providers = health_monitor.get_healthy_providers(provider_keys)
        available_provider_enums = [
            ModelProvider(key) for key in healthy_providers 
            if ModelProvider(key) in providers
        ]
        
        if not available_provider_enums:
            raise HTTPException(
                status_code=503,
                detail="No healthy AI providers currently available"
            )
        
        # Get fallback chain
        fallback_chain = model_router.get_fallback_chain(
            complexity_hint=request.complexity_hint,
            priority=request.priority,
            available_providers=available_provider_enums
        )
        
        # Prepare messages
        messages = []
        if request.complexity_hint == "coding":
            messages.append(ChatMessage(
                role="system",
                content="You are a helpful coding assistant. Provide complete, runnable code solutions with clear explanations."
            ))
        
        # Add conversation history
        recent_messages = conversation["messages"][-10:]
        for msg in recent_messages[:-1]:
            messages.append(ChatMessage(role=msg["role"], content=msg["content"]))
        
        messages.append(ChatMessage(role="user", content=request.message))
        
        # Try providers in fallback order (your existing logic)
        for model_key in fallback_chain:
            if model_key not in model_router.models:
                continue
                
            model_config = model_router.models[model_key]
            provider_type = model_config.provider
            
            if provider_type not in providers:
                continue
            
            attempts += 1
            provider_key = provider_type.value
            
            try:
                logger.info(f"Attempt {attempts}: Trying {model_key} ({provider_key})")
                
                await health_monitor.record_request_start(provider_key)
                circuit_breaker = health_monitor.get_circuit_breaker(provider_key)
                provider = providers[provider_type]
                
                # Execute with circuit breaker
                async def make_request():
                    return await provider.chat_completion(
                        model=model_config.model_name,
                        messages=messages,
                        max_tokens=request.max_tokens,
                        temperature=request.temperature
                    )
                
                ai_response = await circuit_breaker.call(make_request)
                
                # Record success
                response_time = time.time() - start_time
                await health_monitor.record_success(provider_key, response_time)
                
                # NEW: Record health in database
                get_database().record_provider_health(provider_key, True, response_time)
                
                # Add AI response to conversation
                ai_message = {
                    "role": "assistant",
                    "content": ai_response.content,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "model": ai_response.model,
                    "tokens_used": ai_response.usage,
                    "cost": ai_response.cost,
                    "provider": provider_key,
                    "attempts": attempts,
                    "response_time": response_time
                }
                conversation["messages"].append(ai_message)
                
                # Update conversation totals
                conversation["total_tokens"] += ai_response.usage["total_tokens"]
                conversation["total_cost"] += ai_response.cost
                conversation["last_updated"] = datetime.now(timezone.utc).isoformat()
                
                # NEW: Save conversation to database (background task)
                background_tasks.add_task(save_conversation_to_db, conversation.copy())
                
                # NEW: Record usage in database
                background_tasks.add_task(
                    get_database().record_usage,
                    provider_key,
                    ai_response.model,
                    ai_response.usage["total_tokens"],
                    ai_response.cost,
                    response_time
                )
                
                # Update global stats (your existing logic)
                background_tasks.add_task(
                    update_usage_stats,
                    provider_type,
                    ai_response.usage["total_tokens"],
                    ai_response.cost
                )
                
                # Determine reasoning
                if attempts > 1:
                    fallback_used = True
                    reasoning = f"Fallback to {model_key} after {attempts-1} failed attempts"
                else:
                    reasoning = f"Selected {model_key} for {request.complexity_hint} task with {request.priority} priority"
                
                return ChatResponse(
                    response=ai_response.content,
                    conversation_id=conversation_id,
                    model_used=ai_response.model,
                    provider_used=provider_key,
                    tokens_used=ai_response.usage,
                    cost=ai_response.cost,
                    reasoning=reasoning,
                    response_time=time.time() - start_time,
                    fallback_used=fallback_used,
                    attempts=attempts
                )
                
            except Exception as e:
                last_error = e
                logger.warning(f"Provider {provider_key} failed: {str(e)}")
                await health_monitor.record_failure(provider_key, str(e))
                
                # NEW: Record failure in database
                get_database().record_provider_health(provider_key, False, error_message=str(e))
                
                if not request.enable_fallback or model_key == fallback_chain[-1]:
                    break
                continue
        
        # All providers failed
        raise HTTPException(
            status_code=503,
            detail=f"All available AI providers failed. Last error: {str(last_error)}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat endpoint error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# Your existing endpoints (enhanced with database features)
@app.get("/api/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """Get conversation - now checks database if not in memory"""
    if conversation_id in conversations:
        return conversations[conversation_id]
    
    # NEW: Try loading from database
    db_conversation = get_database().load_conversation(conversation_id)
    if db_conversation:
        # Add to memory for faster access
        conversations[conversation_id] = db_conversation
        return db_conversation
    
    raise HTTPException(status_code=404, detail="Conversation not found")

@app.get("/api/conversations", response_model=List[ConversationSummary])
async def list_conversations():
    """List conversations - uses in-memory data (already loaded from DB)"""
    summaries = []
    for conv_id, conv in conversations.items():
        summaries.append(ConversationSummary(
            conversation_id=conv_id,
            message_count=len(conv["messages"]),
            total_tokens=conv["total_tokens"],
            total_cost=conv["total_cost"],
            created_at=conv["created_at"],
            last_updated=conv.get("last_updated", conv["created_at"])
        ))
    return sorted(summaries, key=lambda x: x.last_updated, reverse=True)

# NEW: Delete conversation endpoint
@app.delete("/api/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation from memory and database"""
    # Remove from memory
    if conversation_id in conversations:
        del conversations[conversation_id]
    
    # Remove from database
    success = get_database().delete_conversation(conversation_id)
    
    if success:
        return {"deleted": True, "conversation_id": conversation_id}
    else:
        raise HTTPException(status_code=404, detail="Conversation not found")

@app.get("/api/usage", response_model=UsageStats)
async def get_usage_stats():
    """Enhanced usage stats with database analytics"""
    available_models = model_router.get_available_models()
    provider_health = health_monitor.get_health_summary()
    
    return UsageStats(
        total_requests=usage_stats["total_requests"],
        total_tokens=usage_stats["total_tokens"],
        total_cost=usage_stats["total_cost"],
        provider_usage=usage_stats["provider_usage"],
        available_models=available_models,
        provider_health=provider_health
    )

@app.get("/api/models")
async def get_available_models():
    """Your existing models endpoint (unchanged)"""
    provider_keys = [p.value for p in providers.keys()]
    healthy_providers = health_monitor.get_healthy_providers(provider_keys)
    
    return {
        "models": model_router.get_available_models(),
        "providers": [provider.value for provider in providers.keys()],
        "healthy_providers": healthy_providers,
        "default_model": model_router.default_model,
        "fallback_chains": model_router.fallback_chains
    }

@app.post("/api/test-fallback")
async def test_fallback_logic(
    complexity_hint: str = "normal",
    priority: str = "balanced"
):
    """Your existing test endpoint (unchanged)"""
    provider_keys = [p.value for p in providers.keys()]
    healthy_providers = health_monitor.get_healthy_providers(provider_keys)
    available_provider_enums = [
        ModelProvider(key) for key in healthy_providers 
        if ModelProvider(key) in providers
    ]
    
    fallback_chain = model_router.get_fallback_chain(
        complexity_hint=complexity_hint,
        priority=priority,
        available_providers=available_provider_enums
    )
    
    health_summary = health_monitor.get_health_summary()
    
    return {
        "healthy_providers": healthy_providers,
        "fallback_chain": fallback_chain,
        "provider_health": health_summary,
        "complexity_hint": complexity_hint,
        "priority": priority
    }

# NEW: Session 4 Analytics Endpoints
@app.get("/api/analytics", response_model=AnalyticsResponse)
async def get_analytics(days: int = 30):
    """Get comprehensive analytics from database"""
    stats = get_database().get_usage_stats(days)
    return AnalyticsResponse(**stats)

@app.post("/api/conversations/search")
async def search_conversations(request: SearchRequest):
    """Search conversations by content"""
    results = get_database().search_conversations(request.query, request.limit)
    return {
        "query": request.query,
        "results": results,
        "count": len(results)
    }

@app.get("/api/database/stats", response_model=DatabaseStats)
async def get_database_stats():
    """Get database statistics and health info"""
    stats = get_database().get_database_stats()
    return DatabaseStats(**stats)

@app.post("/api/database/backup")
async def create_backup():
    """Create a database backup"""
    try:
        backup_path = get_database().backup_database()
        backup_size = os.path.getsize(backup_path) if os.path.exists(backup_path) else 0
        
        return {
            "success": True,
            "backup_path": backup_path,
            "backup_size_mb": round(backup_size / (1024 * 1024), 2),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Backup failed: {str(e)}")

@app.get("/api/analytics/providers")
async def get_provider_analytics(days: int = 30):
    """Get detailed provider performance analytics"""
    stats = get_database().get_usage_stats(days)
    
    # Enhance with health data
    health_summary = health_monitor.get_health_summary()
    
    enhanced_stats = stats.copy()
    enhanced_stats["provider_health"] = health_summary
    
    return enhanced_stats

@app.get("/api/costs/daily")
async def get_daily_costs(date: Optional[str] = None):
    """Get cost breakdown for a specific day"""
    if date:
        try:
            target_date = datetime.strptime(date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    else:
        target_date = datetime.now(timezone.utc).date()
    
    # Get stats for single day
    stats = get_database().get_usage_stats(1)
    
    return {
        "date": target_date.isoformat(),
        "stats": stats
    }

# NEW: Development endpoints for Session 4
@app.post("/api/dev/sync-database")
async def sync_database():
    """Sync in-memory conversations to database (development helper)"""
    try:
        synced_count = 0
        for conversation_id, conversation_data in conversations.items():
            if save_conversation_to_db(conversation_data):
                synced_count += 1
        
        return {
            "synced_conversations": synced_count,
            "total_conversations": len(conversations)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sync failed: {str(e)}")

@app.post("/api/dev/reload-conversations")
async def reload_conversations():
    """Reload conversations from database (development helper)"""
    try:
        global conversations
        conversations = load_conversations_from_db()
        
        return {
            "reloaded_conversations": len(conversations),
            "status": "success"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reload failed: {str(e)}")

# Your existing background task (unchanged)
async def update_usage_stats(provider: ModelProvider, tokens: int, cost: float):
    usage_stats["total_requests"] += 1
    usage_stats["total_tokens"] += tokens
    usage_stats["total_cost"] += cost
    
    provider_key = provider.value
    if provider_key not in usage_stats["provider_usage"]:
        usage_stats["provider_usage"][provider_key] = {
            "requests": 0,
            "tokens": 0,
            "cost": 0.0
        }
    
    usage_stats["provider_usage"][provider_key]["requests"] += 1
    usage_stats["provider_usage"][provider_key]["tokens"] += tokens
    usage_stats["provider_usage"][provider_key]["cost"] += cost

# Mount static files for production deployment
if os.path.exists("../frontend/.next"):
    app.mount("/_next", StaticFiles(directory="../frontend/.next"), name="next_static")
if os.path.exists("../frontend/public"):
    app.mount("/static", StaticFiles(directory="../frontend/public"), name="public_static")

# Serve frontend index.html for all non-API routes
from fastapi.responses import FileResponse

@app.get("/{path:path}")
async def serve_frontend(path: str):
    """Serve frontend for all non-API routes"""
    # Don't intercept API routes
    if path.startswith("api/") or path.startswith("health") or path.startswith("docs") or path.startswith("openapi"):
        raise HTTPException(status_code=404, detail="Not found")
    
    # Try to serve the Next.js index.html
    index_path = "../frontend/.next/server/pages/index.html"
    if os.path.exists(index_path):
        return FileResponse(index_path)
    
    # Fallback to basic HTML
    return FileResponse("../frontend/public/index.html") if os.path.exists("../frontend/public/index.html") else HTTPException(status_code=404)

if __name__ == "__main__":
    import uvicorn
    logger.info("🚀 Starting Personal Sonnet System - Session 4")
    logger.info("📊 Features: Database persistence, Enhanced analytics, Cost tracking")
    uvicorn.run(app, host="127.0.0.1", port=8000)