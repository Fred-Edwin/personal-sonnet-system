# Save this as: models/error_handling.py

import asyncio
import time
import logging
from typing import Dict, List, Optional, Any, Callable, Awaitable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class CircuitState(Enum):
    CLOSED = "closed"       # Normal operation
    OPEN = "open"          # Circuit breaker tripped
    HALF_OPEN = "half_open" # Testing if service recovered

@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker"""
    failure_threshold: int = 5          # Number of failures before opening
    recovery_timeout: float = 60.0      # Seconds to wait before trying again
    success_threshold: int = 2          # Successes needed to close circuit
    timeout: float = 30.0               # Request timeout

@dataclass
class ProviderHealth:
    """Health status of a provider"""
    is_healthy: bool = True
    last_check: datetime = field(default_factory=datetime.now)
    consecutive_failures: int = 0
    consecutive_successes: int = 0
    circuit_state: CircuitState = CircuitState.CLOSED
    last_failure_time: Optional[datetime] = None
    total_requests: int = 0
    total_failures: int = 0
    avg_response_time: float = 0.0

class CircuitBreaker:
    """Circuit breaker implementation for provider reliability"""
    
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
    
    async def call(self, func: Callable[[], Awaitable[Any]]) -> Any:
        """Execute a function with circuit breaker protection"""
        
        if self.state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitState.HALF_OPEN
                logger.info("Circuit breaker moving to HALF_OPEN state")
            else:
                raise Exception("Circuit breaker is OPEN - service unavailable")
        
        try:
            start_time = time.time()
            
            # Execute with timeout
            result = await asyncio.wait_for(func(), timeout=self.config.timeout)
            
            elapsed = time.time() - start_time
            await self._on_success(elapsed)
            
            return result
            
        except asyncio.TimeoutError:
            await self._on_failure("Request timeout")
            raise Exception("Request timed out")
        except Exception as e:
            await self._on_failure(str(e))
            raise
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        if self.last_failure_time is None:
            return True
        
        return (datetime.now() - self.last_failure_time).total_seconds() > self.config.recovery_timeout
    
    async def _on_success(self, response_time: float):
        """Handle successful request"""
        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.config.success_threshold:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                self.success_count = 0
                logger.info("Circuit breaker reset to CLOSED state")
        else:
            self.failure_count = max(0, self.failure_count - 1)  # Gradually reduce failure count
    
    async def _on_failure(self, error: str):
        """Handle failed request"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.OPEN
            logger.warning("Circuit breaker reopened due to failure in HALF_OPEN state")
        elif self.failure_count >= self.config.failure_threshold:
            self.state = CircuitState.OPEN
            logger.warning(f"Circuit breaker opened after {self.failure_count} failures")

class ProviderHealthMonitor:
    """Monitor and track health of AI providers"""
    
    def __init__(self):
        self.provider_health: Dict[str, ProviderHealth] = {}
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.health_check_interval = 300  # 5 minutes
        self.last_health_check = {}
    
    def get_provider_health(self, provider_key: str) -> ProviderHealth:
        """Get health status for a provider"""
        if provider_key not in self.provider_health:
            self.provider_health[provider_key] = ProviderHealth()
        return self.provider_health[provider_key]
    
    def get_circuit_breaker(self, provider_key: str) -> CircuitBreaker:
        """Get circuit breaker for a provider"""
        if provider_key not in self.circuit_breakers:
            config = CircuitBreakerConfig()
            self.circuit_breakers[provider_key] = CircuitBreaker(config)
        return self.circuit_breakers[provider_key]
    
    async def record_request_start(self, provider_key: str):
        """Record the start of a request"""
        health = self.get_provider_health(provider_key)
        health.total_requests += 1
    
    async def record_success(self, provider_key: str, response_time: float):
        """Record a successful request"""
        health = self.get_provider_health(provider_key)
        health.consecutive_failures = 0
        health.consecutive_successes += 1
        health.is_healthy = True
        health.last_check = datetime.now()
        
        # Update average response time
        if health.avg_response_time == 0:
            health.avg_response_time = response_time
        else:
            health.avg_response_time = (health.avg_response_time * 0.8) + (response_time * 0.2)
    
    async def record_failure(self, provider_key: str, error: str):
        """Record a failed request"""
        health = self.get_provider_health(provider_key)
        health.consecutive_failures += 1
        health.consecutive_successes = 0
        health.total_failures += 1
        health.last_failure_time = datetime.now()
        
        # Mark as unhealthy after multiple failures
        if health.consecutive_failures >= 3:
            health.is_healthy = False
            logger.warning(f"Provider {provider_key} marked as unhealthy after {health.consecutive_failures} failures")
    
    def get_healthy_providers(self, provider_keys: List[str]) -> List[str]:
        """Get list of currently healthy providers"""
        healthy = []
        for provider_key in provider_keys:
            health = self.get_provider_health(provider_key)
            circuit_breaker = self.get_circuit_breaker(provider_key)
            
            # Consider healthy if:
            # 1. Health status is good AND
            # 2. Circuit breaker is not open
            if health.is_healthy and circuit_breaker.state != CircuitState.OPEN:
                healthy.append(provider_key)
        
        return healthy
    
    def should_health_check(self, provider_key: str) -> bool:
        """Check if it's time for a health check"""
        last_check = self.last_health_check.get(provider_key, 0)
        return (time.time() - last_check) > self.health_check_interval
    
    async def perform_health_check(self, provider_key: str, health_check_func: Callable[[], Awaitable[bool]]):
        """Perform health check for a provider"""
        try:
            is_healthy = await asyncio.wait_for(health_check_func(), timeout=10.0)
            health = self.get_provider_health(provider_key)
            
            if is_healthy:
                health.is_healthy = True
                health.consecutive_failures = 0
                logger.info(f"Health check passed for {provider_key}")
            else:
                await self.record_failure(provider_key, "Health check failed")
            
            self.last_health_check[provider_key] = time.time()
            
        except Exception as e:
            logger.error(f"Health check error for {provider_key}: {e}")
            await self.record_failure(provider_key, f"Health check error: {e}")
    
    def get_health_summary(self) -> Dict[str, Any]:
        """Get summary of all provider health"""
        summary = {}
        for provider_key, health in self.provider_health.items():
            circuit_breaker = self.circuit_breakers.get(provider_key)
            
            summary[provider_key] = {
                "is_healthy": health.is_healthy,
                "circuit_state": circuit_breaker.state.value if circuit_breaker else "unknown",
                "consecutive_failures": health.consecutive_failures,
                "total_requests": health.total_requests,
                "total_failures": health.total_failures,
                "failure_rate": health.total_failures / max(health.total_requests, 1),
                "avg_response_time": health.avg_response_time,
                "last_check": health.last_check.isoformat()
            }
        
        return summary

# Retry logic with exponential backoff
class RetryHandler:
    """Handle retries with exponential backoff"""
    
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0, max_delay: float = 10.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
    
    async def retry_with_backoff(self, 
                               func: Callable[[], Awaitable[Any]], 
                               exceptions: tuple = (Exception,),
                               retry_condition: Optional[Callable[[Exception], bool]] = None) -> Any:
        """
        Retry a function with exponential backoff.
        
        Args:
            func: Async function to retry
            exceptions: Tuple of exceptions to catch and retry
            retry_condition: Optional function to determine if exception should trigger retry
            
        Returns:
            Result of successful function call
        """
        
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                return await func()
            except exceptions as e:
                last_exception = e
                
                # Check if we should retry this specific exception
                if retry_condition and not retry_condition(e):
                    raise
                
                # Don't retry on last attempt
                if attempt == self.max_retries:
                    break
                
                # Calculate delay with exponential backoff
                delay = min(self.base_delay * (2 ** attempt), self.max_delay)
                logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay:.1f}s...")
                
                await asyncio.sleep(delay)
        
        # All retries exhausted
        raise last_exception

# Global health monitor instance
health_monitor = ProviderHealthMonitor()