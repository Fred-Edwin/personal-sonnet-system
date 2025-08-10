# models/providers/groq.py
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

class GroqProvider:
    """Groq provider implementation - optimized for speed"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.groq.com/openai/v1"
        self.client = httpx.AsyncClient(
            timeout=10.0,  # Shorter timeout for Groq's fast responses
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
        Send a chat completion request to Groq.
        
        Args:
            model: Model name (e.g., "llama3-8b-8192")
            messages: List of chat messages
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            stream: Whether to stream the response
            
        Returns:
            ChatResponse with generated content and metadata
        """
        
        # Convert our message format to Groq API format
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
            logger.info(f"Sending request to Groq with model: {model}")
            start_time = time.time()
            
            response = await self.client.post(
                f"{self.base_url}/chat/completions",
                json=payload
            )
            
            response.raise_for_status()
            result = response.json()
            
            elapsed_time = time.time() - start_time
            logger.info(f"Groq response received in {elapsed_time:.2f}s")
            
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
            
            # Calculate cost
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
            logger.error(f"Groq API error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Groq API error: {e.response.status_code}")
        except httpx.RequestError as e:
            logger.error(f"Groq request error: {str(e)}")
            raise Exception(f"Groq request failed: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in Groq provider: {str(e)}")
            raise Exception(f"Groq provider error: {str(e)}")
    
    async def stream_chat_completion(self, 
                                   model: str,
                                   messages: List[ChatMessage],
                                   max_tokens: int = 1024,
                                   temperature: float = 0.7) -> AsyncGenerator[str, None]:
        """
        Stream a chat completion response from Groq.
        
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
            logger.info(f"Starting streaming request to Groq with model: {model}")
            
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
            logger.error(f"Groq streaming error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Groq streaming error: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Streaming error: {str(e)}")
            raise Exception(f"Groq streaming failed: {str(e)}")
    
    def _calculate_cost(self, model: str, prompt_tokens: int, completion_tokens: int) -> float:
        """Calculate the cost for a request based on token usage"""
        
        # Cost per 1k tokens for Groq models (as of 2024)
        model_costs = {
            "llama3-8b-8192": {
                "input": 0.05, "output": 0.08
            },
            "llama3-70b-8192": {
                "input": 0.59, "output": 0.79
            },
            "llama-3.1-8b-instant": {
                "input": 0.05, "output": 0.08
            },
            "llama-3.1-70b-versatile": {
                "input": 0.59, "output": 0.79
            },
            "mixtral-8x7b-32768": {
                "input": 0.24, "output": 0.24
            },
            "gemma-7b-it": {
                "input": 0.07, "output": 0.07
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
        """Get list of available models from Groq"""
        
        try:
            response = await self.client.get(f"{self.base_url}/models")
            response.raise_for_status()
            
            models_data = response.json()
            return models_data.get("data", [])
            
        except Exception as e:
            logger.error(f"Failed to fetch available models: {str(e)}")
            return []
    
    async def health_check(self) -> bool:
        """Check if the Groq API is accessible"""
        
        try:
            response = await self.client.get(f"{self.base_url}/models", timeout=5.0)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Groq health check failed: {str(e)}")
            return False
    
    async def close(self):
        """Clean up the HTTP client"""
        await self.client.aclose()

# Utility function to create a provider instance
def create_groq_provider(api_key: str) -> GroqProvider:
    """Factory function to create a Groq provider"""
    return GroqProvider(api_key)