"""
Enhanced configuration for Personal Sonnet System Session 4
Fixed for Pydantic v2 compatibility
"""
import os
from typing import Optional, List, Dict, Any

# FIX: Use pydantic-settings instead of pydantic BaseSettings
try:
    from pydantic_settings import BaseSettings
    from pydantic import Field, validator
except ImportError:
    # Fallback for older pydantic versions
    from pydantic import BaseSettings, Field, validator

class Settings(BaseSettings):
    """Enhanced application settings - compatible with your existing Session 3 structure"""
    
    # === EXISTING SESSION 3 SETTINGS (keep your current .env working) ===
    TOGETHER_AI_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None  
    OPENAI_API_KEY: Optional[str] = None
    
    # === NEW SESSION 4 SETTINGS ===
    # Environment
    environment: str = Field(default="development", description="Environment: development, staging, production")
    debug: bool = Field(default=True, description="Debug mode")
    log_level: str = Field(default="INFO", description="Logging level")
    
    # Database configuration
    database_url: Optional[str] = Field(None, description="Database URL (SQLite/PostgreSQL)")
    database_pool_size: int = Field(default=10, description="Database connection pool size")
    database_max_overflow: int = Field(default=20, description="Database max overflow connections")
    database_timeout: int = Field(default=30, description="Database query timeout (seconds)")
    
    # Cost tracking & budgets
    daily_budget_limit: Optional[float] = Field(None, ge=0, description="Daily spending limit ($)")
    monthly_budget_limit: Optional[float] = Field(None, ge=0, description="Monthly spending limit ($)")
    budget_alert_threshold: float = Field(default=0.8, ge=0.1, le=1.0, description="Budget alert threshold")
    cost_tracking_enabled: bool = Field(default=True, description="Enable cost tracking")
    
    # Analytics configuration
    analytics_enabled: bool = Field(default=True, description="Enable analytics collection")
    analytics_cache_duration: int = Field(default=300, description="Analytics cache duration (seconds)")
    performance_monitoring: bool = Field(default=True, description="Enable performance monitoring")
    usage_analytics: bool = Field(default=True, description="Enable usage analytics")
    
    # Provider configuration
    default_provider: str = Field(default="together_ai", description="Default AI provider")
    provider_timeout: int = Field(default=30, description="Provider request timeout (seconds)")
    max_retries: int = Field(default=3, description="Maximum retry attempts")
    retry_delay: float = Field(default=1.0, description="Retry delay (seconds)")
    
    # Circuit breaker settings
    circuit_breaker_enabled: bool = Field(default=True, description="Enable circuit breaker")
    circuit_breaker_failure_threshold: int = Field(default=5, description="Failures before opening circuit")
    circuit_breaker_recovery_timeout: int = Field(default=60, description="Circuit recovery timeout (seconds)")
    
    # Conversation settings
    max_conversation_length: int = Field(default=100, description="Maximum messages per conversation")
    conversation_context_window: int = Field(default=20, description="Messages to include in context")
    auto_title_generation: bool = Field(default=True, description="Auto-generate conversation titles")
    
    # Cache configuration
    cache_enabled: bool = Field(default=True, description="Enable response caching")
    cache_ttl: int = Field(default=3600, description="Cache TTL (seconds)")
    cache_max_size: int = Field(default=1000, description="Maximum cache entries")
    
    # Security settings
    api_key_required: bool = Field(default=False, description="Require API key for requests")
    allowed_origins: List[str] = Field(default=["*"], description="CORS allowed origins")
    rate_limit_enabled: bool = Field(default=False, description="Enable rate limiting")
    rate_limit_requests: int = Field(default=100, description="Requests per minute limit")
    
    # Backup settings
    auto_backup_enabled: bool = Field(default=True, description="Enable automatic backups")
    backup_interval_hours: int = Field(default=24, description="Backup interval (hours)")
    backup_retention_days: int = Field(default=30, description="Backup retention (days)")
    backup_path: str = Field(default="./backups", description="Backup directory path")
    
    # Provider-specific settings
    together_ai_base_url: str = Field(default="https://api.together.xyz/v1", description="Together AI base URL")
    together_ai_models: List[str] = Field(
        default=[
            "meta-llama/Llama-3.1-8B-Instruct-Turbo",
            "meta-llama/Llama-3.1-70B-Instruct-Turbo", 
            "meta-llama/Llama-3.1-405B-Instruct-Turbo"
        ],
        description="Available Together AI models"
    )
    together_ai_default_model: str = Field(default="meta-llama/Llama-3.1-8B-Instruct-Turbo", description="Default Together AI model")
    
    groq_base_url: str = Field(default="https://api.groq.com/openai/v1", description="Groq base URL")
    groq_models: List[str] = Field(
        default=[
            "llama-3.1-8b-instant",
            "llama-3.1-70b-versatile",
            "llama3-70b-8192",
            "mixtral-8x7b-32768"
        ],
        description="Available Groq models"
    )
    groq_default_model: str = Field(default="llama-3.1-8b-instant", description="Default Groq model")
    
    openai_base_url: str = Field(default="https://api.openai.com/v1", description="OpenAI base URL")
    openai_models: List[str] = Field(
        default=[
            "gpt-4o",
            "gpt-4o-mini", 
            "gpt-4-turbo",
            "gpt-4",
            "gpt-3.5-turbo"
        ],
        description="Available OpenAI models"
    )
    openai_default_model: str = Field(default="gpt-4o-mini", description="Default OpenAI model")
    
    # Performance settings
    request_timeout: int = Field(default=120, description="Request timeout (seconds)")
    connection_timeout: int = Field(default=10, description="Connection timeout (seconds)")
    read_timeout: int = Field(default=60, description="Read timeout (seconds)")
    max_concurrent_requests: int = Field(default=10, description="Maximum concurrent requests")
    
    # Development settings
    enable_dev_endpoints: bool = Field(default=True, description="Enable development endpoints")
    mock_ai_responses: bool = Field(default=False, description="Use mock AI responses")
    detailed_logging: bool = Field(default=True, description="Enable detailed logging")
    sql_echo: bool = Field(default=False, description="Echo SQL queries (debug)")
    
    # Feature flags
    enable_experimental_features: bool = Field(default=False, description="Enable experimental features")
    enable_advanced_analytics: bool = Field(default=True, description="Enable advanced analytics")
    enable_cost_optimization: bool = Field(default=True, description="Enable cost optimization")
    enable_health_monitoring: bool = Field(default=True, description="Enable health monitoring")
    
    @validator('database_url', pre=True, always=True)
    def set_database_url(cls, v):
        if v is None:
            # Default to SQLite in the backend directory
            return "sqlite:///./conversations.db"
        return v
    
    @validator('environment')
    def validate_environment(cls, v):
        valid_environments = ['development', 'staging', 'production']
        if v not in valid_environments:
            raise ValueError(f'Environment must be one of: {valid_environments}')
        return v
    
    @validator('default_provider')
    def validate_default_provider(cls, v):
        valid_providers = ['together_ai', 'groq', 'openai']
        if v not in valid_providers:
            raise ValueError(f'Default provider must be one of: {valid_providers}')
        return v
    
    @validator('log_level')
    def validate_log_level(cls, v):
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f'Log level must be one of: {valid_levels}')
        return v.upper()
    
    def get_provider_config(self, provider: str) -> Dict[str, Any]:
        """Get configuration for a specific provider"""
        configs = {
            'together_ai': {
                'api_key': self.TOGETHER_AI_API_KEY,
                'base_url': self.together_ai_base_url,
                'models': self.together_ai_models,
                'default_model': self.together_ai_default_model,
                'timeout': self.provider_timeout
            },
            'groq': {
                'api_key': self.GROQ_API_KEY,
                'base_url': self.groq_base_url,
                'models': self.groq_models,
                'default_model': self.groq_default_model,
                'timeout': self.provider_timeout
            },
            'openai': {
                'api_key': self.OPENAI_API_KEY,
                'base_url': self.openai_base_url,
                'models': self.openai_models,
                'default_model': self.openai_default_model,
                'timeout': self.provider_timeout
            }
        }
        return configs.get(provider, {})
    
    def get_fallback_chain(self) -> List[str]:
        """Get provider fallback chain based on availability"""
        chain = []
        
        # Add providers based on API key availability
        if self.GROQ_API_KEY:  # Fastest
            chain.append('groq')
        if self.TOGETHER_AI_API_KEY:  # Cost-effective
            chain.append('together_ai')
        if self.OPENAI_API_KEY:  # Reliable
            chain.append('openai')
        
        # Ensure default provider is first if available
        if self.default_provider in chain:
            chain.remove(self.default_provider)
            chain.insert(0, self.default_provider)
        
        return chain
    
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.environment == 'production'
    
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return self.environment == 'development'
    
    # Additional fields for backward compatibility with your existing .env
    max_daily_cost: Optional[float] = Field(None, description="Legacy: max daily cost (maps to daily_budget_limit)")
    cost_warning_threshold: Optional[float] = Field(None, description="Legacy: cost warning threshold")
    
    def __init__(self, **kwargs):
        # Handle legacy field mappings
        if 'max_daily_cost' in kwargs and kwargs['max_daily_cost'] is not None:
            if 'daily_budget_limit' not in kwargs:
                kwargs['daily_budget_limit'] = float(kwargs['max_daily_cost'])
        
        if 'cost_warning_threshold' in kwargs and kwargs['cost_warning_threshold'] is not None:
            if 'budget_alert_threshold' not in kwargs:
                # Convert to percentage (assuming threshold was in dollars)
                daily_limit = kwargs.get('daily_budget_limit') or kwargs.get('max_daily_cost')
                if daily_limit:
                    kwargs['budget_alert_threshold'] = float(kwargs['cost_warning_threshold']) / float(daily_limit)
                else:
                    kwargs['budget_alert_threshold'] = 0.8  # Default
        
        super().__init__(**kwargs)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields instead of raising errors
        
        # Environment variable aliases for backward compatibility
        env_prefix = ""  # No prefix, use direct names