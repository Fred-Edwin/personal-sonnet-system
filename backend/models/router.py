# models/router.py
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class ModelProvider(Enum):
    TOGETHER_AI = "together_ai"
    GROQ = "groq"
    OPENAI = "openai"

@dataclass
class ModelConfig:
    """Configuration for a specific model"""
    provider: ModelProvider
    model_name: str
    cost_per_1k_input_tokens: float
    cost_per_1k_output_tokens: float
    max_tokens: int
    supports_system_messages: bool = True
    context_window: int = 4096

@dataclass
class ModelSelection:
    """Result of model selection with routing logic"""
    provider: ModelProvider
    model_name: str
    config: ModelConfig
    reason: str

class ModelRouter:
    """
    Smart model router that selects the best model for a given request
    based on cost, availability, and requirements.
    """
    
    def __init__(self):
        # Define available models with their configurations
        self.models: Dict[str, ModelConfig] = {
            # Together AI models (cost-effective)
            "llama-3.1-8b": ModelConfig(
                provider=ModelProvider.TOGETHER_AI,
                model_name="meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
                cost_per_1k_input_tokens=0.18,
                cost_per_1k_output_tokens=0.18,
                max_tokens=8192,
                context_window=131072
            ),
            "llama-3.1-70b": ModelConfig(
                provider=ModelProvider.TOGETHER_AI,
                model_name="meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
                cost_per_1k_input_tokens=0.88,
                cost_per_1k_output_tokens=0.88,
                max_tokens=8192,
                context_window=131072
            ),
            "qwen-2.5-7b": ModelConfig(
                provider=ModelProvider.TOGETHER_AI,
                model_name="Qwen/Qwen2.5-7B-Instruct-Turbo",
                cost_per_1k_input_tokens=0.20,
                cost_per_1k_output_tokens=0.20,
                max_tokens=8192,
                context_window=32768
            ),
            
            # Groq models (fast inference)
            "groq-llama-8b": ModelConfig(
                provider=ModelProvider.GROQ,
                model_name="llama3-8b-8192",
                cost_per_1k_input_tokens=0.05,
                cost_per_1k_output_tokens=0.08,
                max_tokens=8192,
                context_window=8192
            ),
            "groq-llama-70b": ModelConfig(
                provider=ModelProvider.GROQ,
                model_name="llama3-70b-8192",
                cost_per_1k_input_tokens=0.59,
                cost_per_1k_output_tokens=0.79,
                max_tokens=8192,
                context_window=8192
            ),
            "groq-llama-3.1-8b": ModelConfig(
                provider=ModelProvider.GROQ,
                model_name="llama-3.1-8b-instant",
                cost_per_1k_input_tokens=0.05,
                cost_per_1k_output_tokens=0.08,
                max_tokens=8192,
                context_window=131072
            ),
            "groq-mixtral": ModelConfig(
                provider=ModelProvider.GROQ,
                model_name="mixtral-8x7b-32768",
                cost_per_1k_input_tokens=0.24,
                cost_per_1k_output_tokens=0.24,
                max_tokens=32768,
                context_window=32768
            ),
            
            # OpenAI models (premium quality, fallback)
            "gpt-4o-mini": ModelConfig(
                provider=ModelProvider.OPENAI,
                model_name="gpt-4o-mini",
                cost_per_1k_input_tokens=0.15,
                cost_per_1k_output_tokens=0.60,
                max_tokens=16384,
                context_window=128000
            ),
            "gpt-4o": ModelConfig(
                provider=ModelProvider.OPENAI,
                model_name="gpt-4o",
                cost_per_1k_input_tokens=2.50,
                cost_per_1k_output_tokens=10.00,
                max_tokens=16384,
                context_window=128000
            ),
            "gpt-3.5-turbo": ModelConfig(
                provider=ModelProvider.OPENAI,
                model_name="gpt-3.5-turbo",
                cost_per_1k_input_tokens=0.50,
                cost_per_1k_output_tokens=1.50,
                max_tokens=4096,
                context_window=16385
            )
        }
        
        # Default routing preferences by speed and cost
        self.default_model = "groq-llama-8b"  # Fastest for general use
        self.fallback_chains = {
            "speed": ["groq-llama-8b", "groq-llama-3.1-8b", "llama-3.1-8b", "gpt-4o-mini"],
            "cost": ["groq-llama-8b", "llama-3.1-8b", "groq-llama-3.1-8b", "gpt-4o-mini"],
            "quality": ["gpt-4o", "gpt-4o-mini", "groq-llama-70b", "llama-3.1-70b"],
            "coding": ["gpt-4o-mini", "groq-llama-70b", "llama-3.1-70b", "gpt-4o"],
            "complex": ["gpt-4o", "llama-3.1-70b", "groq-llama-70b", "gpt-4o-mini"]
        }
    
    def select_model(self, 
                    message_length: int = 0, 
                    complexity_hint: str = "normal",
                    preferred_provider: Optional[ModelProvider] = None,
                    max_cost_per_1k: Optional[float] = None,
                    available_providers: Optional[List[ModelProvider]] = None,
                    priority: str = "balanced") -> ModelSelection:
        """
        Select the best model for a given request with intelligent fallback logic.
        
        Args:
            message_length: Approximate token count of the input
            complexity_hint: "simple", "normal", "complex", or "coding"
            preferred_provider: Specific provider to use if available
            max_cost_per_1k: Maximum cost per 1k tokens
            available_providers: List of currently available providers
            priority: "speed", "cost", "quality", or "balanced"
            
        Returns:
            ModelSelection with chosen model and reasoning
        """
        
        # Filter models based on constraints
        candidates = self.models.copy()
        
        # Filter by available providers
        if available_providers:
            candidates = {
                k: v for k, v in candidates.items() 
                if v.provider in available_providers
            }
            if not candidates:
                # No providers available - this should trigger error handling
                raise Exception("No AI providers currently available")
        
        # Filter by preferred provider
        if preferred_provider:
            preferred_candidates = {
                k: v for k, v in candidates.items() 
                if v.provider == preferred_provider
            }
            if preferred_candidates:
                candidates = preferred_candidates
            else:
                logger.warning(f"Preferred provider {preferred_provider} not available, using fallback")
        
        # Filter by cost constraint
        if max_cost_per_1k:
            cost_filtered = {
                k: v for k, v in candidates.items()
                if max(v.cost_per_1k_input_tokens, v.cost_per_1k_output_tokens) <= max_cost_per_1k
            }
            if cost_filtered:
                candidates = cost_filtered
            else:
                logger.warning(f"No models under cost limit ${max_cost_per_1k}/1k tokens, using cheapest available")
        
        # Select based on complexity and priority
        selected_model_key = self._select_by_strategy(complexity_hint, priority, candidates, message_length)
        
        if selected_model_key not in candidates:
            # Fallback to default
            selected_model_key = self._get_fallback_model(candidates)
            reason = f"Fallback model due to constraints"
        else:
            reason = f"Selected for {complexity_hint} task with {priority} priority"
        
        config = self.models[selected_model_key]
        
        return ModelSelection(
            provider=config.provider,
            model_name=config.model_name,
            config=config,
            reason=reason
        )
    
    def _select_by_strategy(self, complexity_hint: str, priority: str, candidates: Dict[str, ModelConfig], message_length: int) -> str:
        """Select model based on complexity and priority strategy"""
        
        # Determine the appropriate fallback chain
        if complexity_hint == "coding":
            chain_key = "coding"
        elif complexity_hint == "complex":
            chain_key = "complex"
        elif priority == "speed":
            chain_key = "speed"
        elif priority == "cost":
            chain_key = "cost"
        elif priority == "quality":
            chain_key = "quality"
        else:  # balanced
            if complexity_hint == "simple":
                chain_key = "cost"
            else:
                chain_key = "speed"
        
        # Try models in the selected chain order
        fallback_chain = self.fallback_chains.get(chain_key, self.fallback_chains["speed"])
        
        for model_key in fallback_chain:
            if model_key in candidates:
                return model_key
        
        # If no models from chain are available, return any available model
        return next(iter(candidates.keys())) if candidates else self.default_model
    
    def _get_fallback_model(self, candidates: Dict[str, ModelConfig]) -> str:
        """Get the best fallback model from available candidates"""
        if not candidates:
            return self.default_model
        
        # Try the speed chain as fallback
        for model_key in self.fallback_chains["speed"]:
            if model_key in candidates:
                return model_key
        
        # Return any available model
        return next(iter(candidates.keys()))
    
    def get_fallback_chain(self, 
                          complexity_hint: str = "normal",
                          priority: str = "balanced",
                          available_providers: Optional[List[ModelProvider]] = None) -> List[str]:
        """
        Get an ordered list of models to try as fallbacks.
        
        Args:
            complexity_hint: Task complexity
            priority: Selection priority
            available_providers: List of available providers
            
        Returns:
            Ordered list of model keys to try
        """
        
        # Determine the appropriate chain
        if complexity_hint == "coding":
            base_chain = self.fallback_chains["coding"]
        elif complexity_hint == "complex":
            base_chain = self.fallback_chains["complex"]
        elif priority == "speed":
            base_chain = self.fallback_chains["speed"]
        elif priority == "cost":
            base_chain = self.fallback_chains["cost"]
        elif priority == "quality":
            base_chain = self.fallback_chains["quality"]
        else:  # balanced
            if complexity_hint == "simple":
                base_chain = self.fallback_chains["cost"]
            else:
                base_chain = self.fallback_chains["speed"]
        
        # Filter by available providers if specified
        if available_providers:
            filtered_chain = [
                model_key for model_key in base_chain
                if model_key in self.models and self.models[model_key].provider in available_providers
            ]
            return filtered_chain if filtered_chain else base_chain
        
        return base_chain
    
    def get_available_models(self, provider: Optional[ModelProvider] = None) -> List[Dict[str, Any]]:
        """Get list of available models with their configurations"""
        models = self.models
        if provider:
            models = {k: v for k, v in models.items() if v.provider == provider}
        
        return [
            {
                "key": key,
                "provider": config.provider.value,
                "model_name": config.model_name,
                "cost_per_1k_input": config.cost_per_1k_input_tokens,
                "cost_per_1k_output": config.cost_per_1k_output_tokens,
                "max_tokens": config.max_tokens,
                "context_window": config.context_window
            }
            for key, config in models.items()
        ]
    
    def estimate_cost(self, model_key: str, input_tokens: int, output_tokens: int) -> float:
        """Estimate cost for a given model and token usage"""
        if model_key not in self.models:
            return 0.0
        
        config = self.models[model_key]
        input_cost = (input_tokens / 1000) * config.cost_per_1k_input_tokens
        output_cost = (output_tokens / 1000) * config.cost_per_1k_output_tokens
        
        return input_cost + output_cost