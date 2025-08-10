# Security configuration and utilities for Personal Sonnet System backend

import os
import re
import hashlib
import secrets
from typing import Optional, List, Dict, Any
from fastapi import HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import time
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)

class SecurityConfig:
    """Security configuration for production deployment"""
    
    # Rate limiting configuration
    RATE_LIMIT_REQUESTS = int(os.getenv('RATE_LIMIT_REQUESTS', '60'))
    RATE_LIMIT_WINDOW = int(os.getenv('RATE_LIMIT_WINDOW', '60'))  # seconds
    
    # Input validation
    MAX_MESSAGE_LENGTH = int(os.getenv('MAX_MESSAGE_LENGTH', '10000'))
    MAX_CONVERSATION_ID_LENGTH = 50
    
    # Security patterns
    SUSPICIOUS_PATTERNS = [
        r'<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>',
        r'javascript:',
        r'vbscript:',
        r'onload\s*=',
        r'onerror\s*=',
        r'eval\s*\(',
        r'document\.cookie',
        r'document\.write',
    ]
    
    # Allowed origins for CORS (production)
    ALLOWED_ORIGINS = os.getenv('ALLOWED_ORIGINS', 'http://localhost:3000,http://localhost:3002').split(',')
    
    # Security headers
    SECURITY_HEADERS = {
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'X-XSS-Protection': '1; mode=block',
        'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
        'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline';",
        'Referrer-Policy': 'strict-origin-when-cross-origin',
    }

class RateLimiter:
    """In-memory rate limiter for API endpoints"""
    
    def __init__(self):
        self.requests: Dict[str, List[float]] = defaultdict(list)
        
    def is_allowed(self, identifier: str, max_requests: int = None, window: int = None) -> bool:
        """Check if request is allowed within rate limit"""
        max_requests = max_requests or SecurityConfig.RATE_LIMIT_REQUESTS
        window = window or SecurityConfig.RATE_LIMIT_WINDOW
        
        now = time.time()
        window_start = now - window
        
        # Clean old requests
        self.requests[identifier] = [
            timestamp for timestamp in self.requests[identifier]
            if timestamp > window_start
        ]
        
        # Check if under limit
        if len(self.requests[identifier]) >= max_requests:
            return False
            
        # Add current request
        self.requests[identifier].append(now)
        return True
        
    def reset(self, identifier: str = None):
        """Reset rate limit for identifier or all"""
        if identifier:
            self.requests.pop(identifier, None)
        else:
            self.requests.clear()

# Global rate limiter instance
rate_limiter = RateLimiter()

class InputValidator:
    """Input validation and sanitization utilities"""
    
    @staticmethod
    def sanitize_string(text: str) -> str:
        """Sanitize input string"""
        if not isinstance(text, str):
            return str(text)
            
        # Remove potentially dangerous characters
        text = re.sub(r'[<>]', '', text)  # Remove HTML tags
        text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
        text = re.sub(r'on\w+\s*=', '', text, flags=re.IGNORECASE)
        
        return text.strip()
    
    @staticmethod
    def validate_message(message: str) -> tuple[bool, Optional[str]]:
        """Validate chat message input"""
        if not message or not message.strip():
            return False, "Message cannot be empty"
            
        if len(message) > SecurityConfig.MAX_MESSAGE_LENGTH:
            return False, f"Message too long (max {SecurityConfig.MAX_MESSAGE_LENGTH} characters)"
        
        # Check for suspicious patterns
        for pattern in SecurityConfig.SUSPICIOUS_PATTERNS:
            if re.search(pattern, message, re.IGNORECASE):
                logger.warning(f"Suspicious pattern detected: {pattern}")
                return False, "Message contains potentially unsafe content"
                
        return True, None
    
    @staticmethod
    def validate_conversation_id(conv_id: str) -> tuple[bool, Optional[str]]:
        """Validate conversation ID format"""
        if not conv_id:
            return False, "Conversation ID cannot be empty"
            
        if len(conv_id) > SecurityConfig.MAX_CONVERSATION_ID_LENGTH:
            return False, "Conversation ID too long"
            
        # Check for valid UUID format
        uuid_pattern = r'^[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{12}$'
        if not re.match(uuid_pattern, conv_id):
            return False, "Invalid conversation ID format"
            
        return True, None
    
    @staticmethod
    def validate_provider(provider: str) -> tuple[bool, Optional[str]]:
        """Validate AI provider name"""
        allowed_providers = ['groq', 'together_ai', 'openai']
        
        if provider not in allowed_providers:
            return False, f"Invalid provider. Allowed: {', '.join(allowed_providers)}"
            
        return True, None
    
    @staticmethod
    def validate_priority(priority: str) -> tuple[bool, Optional[str]]:
        """Validate priority setting"""
        allowed_priorities = ['cost', 'balanced', 'speed', 'quality', 'low', 'high']
        
        if priority not in allowed_priorities:
            return False, f"Invalid priority. Allowed: {', '.join(allowed_priorities)}"
            
        return True, None

class SecurityHeaders:
    """Security headers middleware"""
    
    @staticmethod
    def add_security_headers(response):
        """Add security headers to response"""
        if os.getenv('PYTHON_ENV') == 'production':
            for header, value in SecurityConfig.SECURITY_HEADERS.items():
                response.headers[header] = value
        return response

def get_client_identifier(request: Request) -> str:
    """Get unique identifier for rate limiting"""
    # In production, you might want to use more sophisticated identification
    # considering proxy headers like X-Forwarded-For
    forwarded_for = request.headers.get('X-Forwarded-For')
    if forwarded_for:
        # Get first IP in case of multiple proxies
        client_ip = forwarded_for.split(',')[0].strip()
    else:
        client_ip = request.client.host if request.client else 'unknown'
    
    # Include user agent for additional uniqueness
    user_agent = request.headers.get('User-Agent', '')[:100]  # Limit length
    
    # Create hash of IP + User Agent for privacy
    identifier = hashlib.sha256(f"{client_ip}:{user_agent}".encode()).hexdigest()[:16]
    
    return identifier

async def check_rate_limit(request: Request, max_requests: int = None) -> bool:
    """Check if request is within rate limit"""
    if os.getenv('PYTHON_ENV') != 'production':
        return True  # Skip rate limiting in development
        
    identifier = get_client_identifier(request)
    return rate_limiter.is_allowed(identifier, max_requests)

async def validate_chat_request(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and sanitize chat request data"""
    errors = []
    
    # Validate message
    message = request_data.get('message', '')
    is_valid, error = InputValidator.validate_message(message)
    if not is_valid:
        errors.append(f"Message: {error}")
    else:
        request_data['message'] = InputValidator.sanitize_string(message)
    
    # Validate conversation_id if provided
    conv_id = request_data.get('conversation_id')
    if conv_id:
        is_valid, error = InputValidator.validate_conversation_id(conv_id)
        if not is_valid:
            errors.append(f"Conversation ID: {error}")
    
    # Validate provider if provided
    provider = request_data.get('preferred_provider')
    if provider:
        is_valid, error = InputValidator.validate_provider(provider)
        if not is_valid:
            errors.append(f"Provider: {error}")
    
    # Validate priority if provided
    priority = request_data.get('priority', 'balanced')
    is_valid, error = InputValidator.validate_priority(priority)
    if not is_valid:
        errors.append(f"Priority: {error}")
    
    # Validate numeric fields
    temperature = request_data.get('temperature')
    if temperature is not None:
        try:
            temp_float = float(temperature)
            if not (0 <= temp_float <= 2):
                errors.append("Temperature: must be between 0 and 2")
            else:
                request_data['temperature'] = temp_float
        except (ValueError, TypeError):
            errors.append("Temperature: must be a valid number")
    
    max_tokens = request_data.get('max_tokens')
    if max_tokens is not None:
        try:
            tokens_int = int(max_tokens)
            if not (1 <= tokens_int <= 32768):
                errors.append("Max tokens: must be between 1 and 32768")
            else:
                request_data['max_tokens'] = tokens_int
        except (ValueError, TypeError):
            errors.append("Max tokens: must be a valid integer")
    
    if errors:
        raise HTTPException(status_code=422, detail=f"Validation errors: {'; '.join(errors)}")
    
    return request_data

def generate_api_key() -> str:
    """Generate a secure API key for authentication"""
    return secrets.token_urlsafe(32)

class APIKeyAuth(HTTPBearer):
    """API Key authentication for production"""
    
    def __init__(self, auto_error: bool = True):
        super().__init__(auto_error=auto_error)
        self.api_keys = set(os.getenv('API_KEYS', '').split(',')) if os.getenv('API_KEYS') else set()
    
    async def __call__(self, request: Request) -> Optional[HTTPAuthorizationCredentials]:
        if os.getenv('PYTHON_ENV') != 'production':
            return None  # Skip authentication in development
            
        if not self.api_keys:
            return None  # No API keys configured
            
        credentials = await super().__call__(request)
        
        if credentials and credentials.credentials in self.api_keys:
            return credentials
            
        raise HTTPException(status_code=401, detail="Invalid API key")

# Security utilities for logging
def sanitize_log_data(data: Any) -> Any:
    """Sanitize data for secure logging"""
    if isinstance(data, str):
        # Remove potential sensitive information
        data = re.sub(r'api[_-]?key["\']?\s*[:=]\s*["\']?[a-zA-Z0-9_-]{20,}', '[API_KEY_REDACTED]', data, flags=re.IGNORECASE)
        data = re.sub(r'token["\']?\s*[:=]\s*["\']?[a-zA-Z0-9_-]{20,}', '[TOKEN_REDACTED]', data, flags=re.IGNORECASE)
        data = re.sub(r'password["\']?\s*[:=]\s*["\']?[^"\']{8,}', '[PASSWORD_REDACTED]', data, flags=re.IGNORECASE)
    elif isinstance(data, dict):
        return {key: sanitize_log_data(value) for key, value in data.items()}
    elif isinstance(data, list):
        return [sanitize_log_data(item) for item in data]
    
    return data

# Export main components
__all__ = [
    'SecurityConfig',
    'RateLimiter',
    'InputValidator',
    'SecurityHeaders',
    'rate_limiter',
    'check_rate_limit',
    'validate_chat_request',
    'generate_api_key',
    'APIKeyAuth',
    'sanitize_log_data',
]