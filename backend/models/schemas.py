"""
Pydantic models for API request/response validation and database schemas
Enhanced with advanced analytics and cost tracking features
"""
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from pydantic import BaseModel, Field, validator
from enum import Enum

# Enums for structured data
class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

class ProviderType(str, Enum):
    TOGETHER_AI = "together_ai"
    GROQ = "groq"
    OPENAI = "openai"

class TrendDirection(str, Enum):
    UP = "up"
    DOWN = "down"
    STABLE = "stable"

class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

# Request Models
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=50000, description="User message")
    conversation_id: Optional[str] = Field(None, description="Existing conversation ID")
    provider: Optional[str] = Field(None, description="Preferred provider")
    model: Optional[str] = Field(None, description="Preferred model")
    priority: Optional[str] = Field("normal", description="Request priority (low, normal, high)")
    context: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional context")
    
    @validator('message')
    def message_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Message cannot be empty')
        return v.strip()

class BudgetConfigRequest(BaseModel):
    daily_limit: Optional[float] = Field(None, ge=0, description="Daily spending limit")
    monthly_limit: Optional[float] = Field(None, ge=0, description="Monthly spending limit")
    alert_threshold: float = Field(0.8, ge=0.1, le=1.0, description="Alert threshold (0.1-1.0)")
    email_alerts: bool = Field(False, description="Enable email alerts")
    slack_alerts: bool = Field(False, description="Enable Slack alerts")

class AnalyticsRequest(BaseModel):
    days: int = Field(30, ge=1, le=365, description="Analysis period in days")
    providers: Optional[List[str]] = Field(None, description="Filter by providers")
    models: Optional[List[str]] = Field(None, description="Filter by models")

# Response Models
class MessageResponse(BaseModel):
    id: Optional[int] = None
    role: MessageRole
    content: str
    timestamp: datetime
    provider: Optional[str] = None
    model: Optional[str] = None
    cost: float = 0.0
    tokens_used: int = 0
    response_time: Optional[float] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class ConversationResponse(BaseModel):
    id: str
    title: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    total_cost: float = 0.0
    message_count: int = 0
    primary_provider: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    messages: List[MessageResponse] = Field(default_factory=list)

class ChatResponse(BaseModel):
    conversation_id: str
    message: MessageResponse
    total_cost: float
    provider_used: str
    model_used: str
    fallback_used: bool = False
    response_time: float
    
class ProviderHealthResponse(BaseModel):
    provider: str
    model: Optional[str] = None
    is_healthy: bool
    response_time: Optional[float] = None
    error_rate: float = 0.0
    last_error: Optional[str] = None
    requests_count: int = 0
    success_count: int = 0
    timestamp: datetime

class PerformanceMetricsResponse(BaseModel):
    provider: str
    model: str
    total_requests: int
    success_rate: float
    avg_response_time: float
    min_response_time: float
    max_response_time: float
    p95_response_time: float
    total_cost: float
    avg_cost_per_request: float
    total_tokens: int
    avg_tokens_per_request: float

class TrendDataResponse(BaseModel):
    period: str
    values: List[float]
    change_percent: float
    trend_direction: TrendDirection

class UsagePatternResponse(BaseModel):
    peak_hours: List[int]
    peak_days: List[str]
    avg_session_length: float
    most_used_providers: List[str]
    conversation_patterns: Dict[str, Any]

class CostSummaryResponse(BaseModel):
    date: str
    total_cost: float
    total_requests: int
    total_tokens: int
    providers: Dict[str, Dict[str, Any]]
    daily_budget: Optional[float] = None
    budget_remaining: Optional[float] = None
    budget_used_percent: Optional[float] = None

class OptimizationRecommendation(BaseModel):
    category: str
    priority: Priority
    title: str
    description: str
    impact: str

class AnalyticsReportResponse(BaseModel):
    report_period: str
    generated_at: datetime
    summary: Dict[str, Any]
    performance: Dict[str, Any]
    trends: Dict[str, Any]
    patterns: Dict[str, Any]
    recommendations: List[OptimizationRecommendation]

class DatabaseStatsResponse(BaseModel):
    conversations_count: int
    messages_count: int
    health_records_count: int
    cost_records_count: int
    oldest_conversation: Optional[datetime] = None
    newest_conversation: Optional[datetime] = None

class SystemHealthResponse(BaseModel):
    status: str
    database: Dict[str, Any]
    providers: Dict[str, ProviderHealthResponse]
    timestamp: datetime
    uptime: Optional[float] = None

class RealTimeMetricsResponse(BaseModel):
    timestamp: datetime
    activity: Dict[str, Any]
    provider_health: Dict[str, Dict[str, Any]]
    cost_today: float
    system_status: str

# Export/Import Models
class CostExportData(BaseModel):
    date: datetime
    provider: str
    model: str
    total_cost: float
    request_count: int
    token_count: int
    avg_cost_per_request: float
    avg_cost_per_token: float

class ConversationExportData(BaseModel):
    conversation: ConversationResponse
    export_format: str = "json"
    include_metadata: bool = True

class BackupRequest(BaseModel):
    backup_path: Optional[str] = None
    include_analytics: bool = True
    compress: bool = True

class BackupResponse(BaseModel):
    backup_path: str
    file_size: Optional[int] = None
    created_at: datetime
    includes_analytics: bool

# Search and Filter Models
class ConversationSearchRequest(BaseModel):
    query: Optional[str] = Field(None, description="Search in conversation content")
    provider: Optional[str] = Field(None, description="Filter by provider")
    date_from: Optional[datetime] = Field(None, description="Start date filter")
    date_to: Optional[datetime] = Field(None, description="End date filter")
    min_cost: Optional[float] = Field(None, ge=0, description="Minimum cost filter")
    max_cost: Optional[float] = Field(None, ge=0, description="Maximum cost filter")
    tags: Optional[List[str]] = Field(None, description="Filter by tags")
    limit: int = Field(50, ge=1, le=1000, description="Result limit")
    offset: int = Field(0, ge=0, description="Result offset for pagination")

class ConversationSearchResponse(BaseModel):
    conversations: List[ConversationResponse]
    total_count: int
    has_more: bool
    query_info: Dict[str, Any]

# Cache Management Models
class CacheStatsResponse(BaseModel):
    total_entries: int
    hit_rate: float
    miss_rate: float
    cache_size_mb: float
    oldest_entry: Optional[datetime] = None
    newest_entry: Optional[datetime] = None

class CacheManagementRequest(BaseModel):
    action: str = Field(..., regex="^(clear|refresh|optimize)$")
    target: Optional[str] = Field(None, description="Specific cache target")

# Provider Configuration Models
class ProviderConfigResponse(BaseModel):
    provider: str
    models: List[str]
    pricing: Dict[str, tuple]
    health_check_url: Optional[str] = None
    timeout: int = 30
    max_retries: int = 3
    circuit_breaker_threshold: int = 5

class ModelConfigResponse(BaseModel):
    name: str
    provider: str
    context_window: int
    input_cost_per_1k: float
    output_cost_per_1k: float
    speed_rating: int  # 1-5 scale
    quality_rating: int  # 1-5 scale
    capabilities: List[str]

# Error Models
class ErrorResponse(BaseModel):
    error: str
    details: Optional[str] = None
    error_code: Optional[str] = None
    timestamp: datetime
    request_id: Optional[str] = None

class ValidationErrorResponse(BaseModel):
    error: str = "Validation Error"
    details: List[Dict[str, Any]]
    timestamp: datetime

# Status Models
class StatusResponse(BaseModel):
    status: str
    message: Optional[str] = None
    timestamp: datetime

# Pagination Models
class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool

# Settings Models
class SystemSettingsResponse(BaseModel):
    default_provider: str
    fallback_chain: List[str]
    cache_enabled: bool
    analytics_enabled: bool
    cost_tracking_enabled: bool
    budget_alerts_enabled: bool
    max_conversation_length: int
    default_timeout: int
    circuit_breaker_enabled: bool

class SystemSettingsRequest(BaseModel):
    default_provider: Optional[str] = None
    fallback_chain: Optional[List[str]] = None
    cache_enabled: Optional[bool] = None
    analytics_enabled: Optional[bool] = None
    cost_tracking_enabled: Optional[bool] = None
    budget_alerts_enabled: Optional[bool] = None
    max_conversation_length: Optional[int] = Field(None, ge=1, le=1000)
    default_timeout: Optional[int] = Field(None, ge=5, le=300)
    circuit_breaker_enabled: Optional[bool] = None

# Webhook Models (for future integrations)
class WebhookConfig(BaseModel):
    url: str = Field(..., regex=r"^https?://")
    events: List[str]
    secret: Optional[str] = None
    enabled: bool = True

class WebhookEvent(BaseModel):
    event_type: str
    timestamp: datetime
    data: Dict[str, Any]
    conversation_id: Optional[str] = None

# Utility Models
class TokenUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost: float = 0.0

class ProviderStatus(BaseModel):
    name: str
    healthy: bool
    response_time: Optional[float] = None
    last_check: datetime
    error_count: int = 0
    success_count: int = 0

# Custom validators and utility functions
class APIResponse(BaseModel):
    """Generic API response wrapper"""
    success: bool = True
    data: Optional[Any] = None
    error: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    @classmethod
    def success_response(cls, data: Any = None):
        return cls(success=True, data=data)
    
    @classmethod
    def error_response(cls, error: str):
        return cls(success=False, error=error)

# Configuration for response models
class Config:
    json_encoders = {
        datetime: lambda v: v.isoformat(),
    }
    use_enum_values = True
    validate_assignment = True