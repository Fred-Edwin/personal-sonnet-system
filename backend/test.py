# test_ai_integration.py
"""
Test script for the AI integration functionality.
Run this to verify that the model router and Together AI provider are working correctly.
"""

import asyncio
import httpx
import json
import time
from typing import Dict, Any

BASE_URL = "http://127.0.0.1:8000"

async def test_health_check():
    """Test the health check endpoint"""
    print("🔍 Testing health check...")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/health")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data['status']}")
            print(f"   Providers available: {list(data['providers'].keys())}")
            for provider, status in data['providers'].items():
                status_emoji = "✅" if status else "❌"
                print(f"   {status_emoji} {provider}: {'healthy' if status else 'unhealthy'}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False

async def test_model_selection():
    """Test the model selection logic"""
    print("\n🧠 Testing model selection...")
    
    test_cases = [
        {"complexity_hint": "simple", "message_length": 50},
        {"complexity_hint": "normal", "message_length": 200},
        {"complexity_hint": "coding", "message_length": 500},
        {"complexity_hint": "complex", "message_length": 1000},
        {"complexity_hint": "normal", "preferred_provider": "together_ai"}
    ]
    
    async with httpx.AsyncClient() as client:
        for i, case in enumerate(test_cases):
            print(f"   Test {i+1}: {case}")
            
            response = await client.post(
                f"{BASE_URL}/api/test-model-selection",
                json=case
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Selected: {data['selected_model']} ({data['provider']}) - {data['reason']}")
            else:
                print(f"   ❌ Failed: {response.status_code}")

async def test_available_models():
    """Test the available models endpoint"""
    print("\n📋 Testing available models...")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/api/models")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Found {len(data['models'])} models")
            print(f"   Providers: {data['providers']}")
            print(f"   Default model: {data['default_model']}")
            
            # Show a few example models
            for model in data['models'][:3]:
                print(f"   • {model['key']}: {model['model_name']} (${model['cost_per_1k_input']:.3f}/$1k)")
            
            if len(data['models']) > 3:
                print(f"   ... and {len(data['models']) - 3} more models")
            
            return True
        else:
            print(f"❌ Failed to get models: {response.status_code}")
            return False

async def test_simple_chat():
    """Test a simple chat interaction"""
    print("\n💬 Testing simple chat...")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        chat_request = {
            "message": "Hello! Can you help me write a simple Python function to calculate fibonacci numbers?",
            "complexity_hint": "coding",
            "max_tokens": 500
        }
        
        print(f"   Sending: {chat_request['message'][:50]}...")
        start_time = time.time()
        
        response = await client.post(
            f"{BASE_URL}/api/chat",
            json=chat_request
        )
        
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Chat response received in {elapsed:.2f}s")
            print(f"   Model: {data['model_used']} ({data['provider_used']})")
            print(f"   Tokens: {data['tokens_used']['total_tokens']}")
            print(f"   Cost: ${data['cost']:.6f}")
            print(f"   Reasoning: {data['reasoning']}")
            print(f"   Response preview: {data['response'][:100]}...")
            
            return data['conversation_id']
        else:
            print(f"❌ Chat failed: {response.status_code}")
            try:
                error_data = response.json()
                print(f"   Error: {error_data.get('detail', 'Unknown error')}")
            except:
                print(f"   Raw error: {response.text}")
            return None

async def test_conversation_flow(conversation_id: str):
    """Test conversation continuation"""
    print("\n🔄 Testing conversation flow...")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Continue the conversation
        follow_up = {
            "message": "Can you also add error handling to that function?",
            "conversation_id": conversation_id,
            "complexity_hint": "coding"
        }
        
        response = await client.post(
            f"{BASE_URL}/api/chat",
            json=follow_up
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Follow-up response received")
            print(f"   Same conversation: {data['conversation_id'] == conversation_id}")
            print(f"   Tokens: {data['tokens_used']['total_tokens']}")
            
            # Get conversation history
            history_response = await client.get(
                f"{BASE_URL}/api/conversations/{conversation_id}"
            )
            
            if history_response.status_code == 200:
                history = history_response.json()
                print(f"✅ Conversation history: {len(history['messages'])} messages")
                print(f"   Total cost: ${history['total_cost']:.6f}")
                return True
            else:
                print(f"❌ Failed to get conversation history: {history_response.status_code}")
                return False
        else:
            print(f"❌ Follow-up failed: {response.status_code}")
            return False

async def test_usage_stats():
    """Test usage statistics"""
    print("\n📊 Testing usage statistics...")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/api/usage")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Usage stats retrieved")
            print(f"   Total requests: {data['total_requests']}")
            print(f"   Total tokens: {data['total_tokens']}")
            print(f"   Total cost: ${data['total_cost']:.6f}")
            
            if data['provider_usage']:
                print("   Provider breakdown:")
                for provider, stats in data['provider_usage'].items():
                    print(f"     {provider}: {stats['requests']} requests, ${stats['cost']:.6f}")
            
            return True
        else:
            print(f"❌ Failed to get usage stats: {response.status_code}")
            return False

async def run_all_tests():
    """Run all tests in sequence"""
    print("🚀 Starting AI Integration Tests")
    print("=" * 50)
    
    try:
        # Basic health and configuration tests
        health_ok = await test_health_check()
        if not health_ok:
            print("\n❌ Health check failed - make sure the server is running and Together AI API key is set")
            return
        
        await test_model_selection()
        
        models_ok = await test_available_models()
        if not models_ok:
            print("\n❌ Could not retrieve models")
            return
        
        # AI interaction tests
        conversation_id = await test_simple_chat()
        if conversation_id:
            await test_conversation_flow(conversation_id)
        
        await test_usage_stats()
        
        print("\n" + "=" * 50)
        print("🎉 All tests completed!")
        print("\nIf all tests passed, your AI integration is working correctly!")
        print("You can now:")
        print("• Send chat requests to /api/chat")
        print("• View conversations at /api/conversations")
        print("• Monitor usage at /api/usage")
        print("• Check available models at /api/models")
        
    except Exception as e:
        print(f"\n💥 Test suite failed with error: {e}")
        print("Make sure:")
        print("1. The FastAPI server is running (python main.py)")
        print("2. Your .env file has TOGETHER_AI_API_KEY set")
        print("3. You have internet connection for API calls")

if __name__ == "__main__":
    asyncio.run(run_all_tests())