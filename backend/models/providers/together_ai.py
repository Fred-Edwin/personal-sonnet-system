# models/providers/together_ai.py
import httpx
import json
import logging
from typing import Dict, List, Optional, Any, AsyncGenerator
from dataclasses import dataclass
import time

logger = logging.getLogger(__name__)

@dataclass
class ChatMessage:
    """Standardized chat message format"""
    role: str  # "system", "user", "assistant"
    content: str

@dataclass
class ChatResponse:
    """Standardized chat response format"""
    content: str
    model: str
    usage: Dict[str, int]  # {"prompt_tokens": int, "completion_tokens": int, "total_tokens": int}
    finish_reason: str
    cost: float = 0.0

class TogetherAIProvider:
    """Together AI provider implementation"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.together.xyz/v1"
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
        )
    
    async def chat_completion(self, 
                            model: str,
                            messages: List[ChatMessage],
                            max_tokens: int = 1024,
                            temperature: float = 0.7,
                            stream: bool = False) -> ChatResponse:
        """
        Send a chat completion request to Together AI.
        
        Args:
            model: Model name (e.g., "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo")
            messages: List of chat messages
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            stream: Whether to stream the response
            
        Returns:
            ChatResponse with generated content and metadata
        """
        
        # Convert our message format to Together AI format
        api_messages = [
            {"role": msg.role, "content": msg.content} 
            for msg in messages
        ]
        
        payload = {
            "model": model,
            "messages": api_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": stream
        }
        
        try:
            logger.info(f"Sending request to Together AI with model: {model}")
            start_time = time.time()
            
            response = await self.client.post(
                f"{self.base_url}/chat/completions",
                json=payload
            )
            
            response.raise_for_status()
            result = response.json()
            
            elapsed_time = time.time() - start_time
            logger.info(f"Together AI response received in {elapsed_time:.2f}s")
            
            # Parse the response
            if "choices" not in result or len(result["choices"]) == 0:
                raise Exception("No choices in response")
            
            choice = result["choices"][0]
            content = choice["message"]["content"]
            finish_reason = choice.get("finish_reason", "unknown")
            
            # Extract usage information
            usage = result.get("usage", {})
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            total_tokens = usage.get("total_tokens", prompt_tokens + completion_tokens)
            
            # Calculate cost (this would be imported from the model config)
            cost = self._calculate_cost(model, prompt_tokens, completion_tokens)
            
            return ChatResponse(
                content=content,
                model=model,
                usage={
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": total_tokens
                },
                finish_reason=finish_reason,
                cost=cost
            )
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Together AI API error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Together AI API error: {e.response.status_code}")
        except httpx.RequestError as e:
            logger.error(f"Together AI request error: {str(e)}")
            raise Exception(f"Together AI request failed: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in Together AI provider: {str(e)}")
            raise Exception(f"Together AI provider error: {str(e)}")
    
    async def stream_chat_completion(self, 
                                   model: str,
                                   messages: List[ChatMessage],
                                   max_tokens: int = 1024,
                                   temperature: float = 0.7) -> AsyncGenerator[str, None]:
        """
        Stream a chat completion response from Together AI.
        
        Args:
            model: Model name
            messages: List of chat messages
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Yields:
            Chunks of generated text as they arrive
        """
        
        api_messages = [
            {"role": msg.role, "content": msg.content} 
            for msg in messages
        ]
        
        payload = {
            "model": model,
            "messages": api_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True
        }
        
        try:
            logger.info(f"Starting streaming request to Together AI with model: {model}")
            
            async with self.client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                json=payload
            ) as response:
                response.raise_for_status()
                
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]  # Remove "data: " prefix
                        
                        if data.strip() == "[DONE]":
                            break
                        
                        try:
                            chunk = json.loads(data)
                            if "choices" in chunk and len(chunk["choices"]) > 0:
                                delta = chunk["choices"][0].get("delta", {})
                                if "content" in delta:
                                    yield delta["content"]
                        except json.JSONDecodeError:
                            # Skip malformed chunks
                            continue
                            
        except httpx.HTTPStatusError as e:
            logger.error(f"Together AI streaming error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Together AI streaming error: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Streaming error: {str(e)}")
            raise Exception(f"Together AI streaming failed: {str(e)}")
    
    def _calculate_cost(self, model: str, prompt_tokens: int, completion_tokens: int) -> float:
        """Calculate the cost for a request based on token usage"""
        
        # Cost per 1k tokens for Together AI models (as of 2024)
        # These should ideally be imported from the model router config
        model_costs = {
            "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo": {
                "input": 0.18, "output": 0.18
            },
            "meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo": {
                "input": 0.88, "output": 0.88
            },
            "Qwen/Qwen2.5-7B-Instruct-Turbo": {
                "input": 0.20, "output": 0.20
            }
        }
        
        if model not in model_costs:
            logger.warning(f"Unknown model for cost calculation: {model}")
            return 0.0
        
        costs = model_costs[model]
        input_cost = (prompt_tokens / 1000) * (costs["input"] / 1000)  # Convert to dollars
        output_cost = (completion_tokens / 1000) * (costs["output"] / 1000)
        
        return input_cost + output_cost
    
    async def get_available_models(self) -> List[Dict[str, Any]]:
        """Get list of available models from Together AI"""
        
        try:
            response = await self.client.get(f"{self.base_url}/models")
            response.raise_for_status()
            
            models_data = response.json()
            return models_data.get("data", [])
            
        except Exception as e:
            logger.error(f"Failed to fetch available models: {str(e)}")
            return []
    
    async def health_check(self) -> bool:
        """Check if the Together AI API is accessible"""
        
        try:
            response = await self.client.get(f"{self.base_url}/models", timeout=5.0)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Together AI health check failed: {str(e)}")
            return False
    
    async def close(self):
        """Clean up the HTTP client"""
        await self.client.aclose()

# Utility function to create a provider instance
def create_together_ai_provider(api_key: str) -> TogetherAIProvider:
    """Factory function to create a Together AI provider"""
    return TogetherAIProvider(api_key)