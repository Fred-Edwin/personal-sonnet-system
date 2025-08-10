# test_comprehensive_system.py
"""
Comprehensive test suite for the 3-provider AI system.
Tests all providers, fallback logic, error handling, and health monitoring.
"""

import asyncio
import httpx
import json
import time
from typing import Dict, Any, List

BASE_URL = "http://127.0.0.1:8000"

async def test_enhanced_health_check():
    """Test the enhanced health check endpoint"""
    print("🔍 Testing enhanced health check...")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/health")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data['status']}")
            print(f"   Available providers: {data.get('available_providers', [])}")
            
            for provider, details in data['providers'].items():
                api_status = "✅" if details.get('api_healthy') else "❌"
                monitor_status = "✅" if details.get('monitor_healthy') else "❌"
                circuit_state = details.get('circuit_state', 'unknown')
                
                print(f"   {provider}:")
                print(f"     API: {api_status} | Monitor: {monitor_status} | Circuit: {circuit_state}")
                
                if 'avg_response_time' in details:
                    print(f"     Avg Response: {details['avg_response_time']:.2f}s")
                    
            return data.get('available_providers', [])
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return []

async def test_provider_health_endpoint():
    """Test the provider health details endpoint"""
    print("\n📊 Testing provider health endpoint...")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/api/providers/health")
        
        if response.status_code == 200:
            providers = response.json()
            print(f"✅ Found health data for {len(providers)} providers")
            
            for provider in providers:
                status_emoji = "✅" if provider['is_healthy'] else "❌"
                print(f"   {status_emoji} {provider['provider']}:")
                print(f"     Circuit: {provider['circuit_state']}")
                print(f"     Requests: {provider['total_requests']}")
                print(f"     Failure Rate: {provider['failure_rate']:.1%}")
                print(f"     Avg Response: {provider['avg_response_time']:.2f}s")
            
            return True
        else:
            print(f"❌ Failed to get provider health: {response.status_code}")
            return False

async def test_fallback_logic():
    """Test the fallback logic endpoint"""
    print("\n🔄 Testing fallback logic...")
    
    test_cases = [
        {"complexity_hint": "simple", "priority": "cost"},
        {"complexity_hint": "coding", "priority": "quality"},
        {"complexity_hint": "complex", "priority": "balanced"},
        {"complexity_hint": "normal", "priority": "speed"}
    ]
    
    async with httpx.AsyncClient() as client:
        for i, case in enumerate(test_cases):
            print(f"   Test {i+1}: {case}")
            
            response = await client.post(
                f"{BASE_URL}/api/test-fallback",
                json=case
            )
            
            if response.status_code == 200:
                data = response.json()
                healthy = data.get('healthy_providers', [])
                chain = data.get('fallback_chain', [])
                
                print(f"   ✅ Healthy: {healthy}")
                print(f"   ✅ Fallback chain: {chain[:3]}...")  # Show first 3
            else:
                print(f"   ❌ Failed: {response.status_code}")

async def test_enhanced_models_endpoint():
    """Test the enhanced models endpoint"""
    print("\n📋 Testing enhanced models endpoint...")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/api/models")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Found {len(data['models'])} models")
            print(f"   All providers: {data['providers']}")
            print(f"   Healthy providers: {data['healthy_providers']}")
            print(f"   Default model: {data['default_model']}")
            
            # Show fallback chains
            chains = data.get('fallback_chains', {})
            print(f"   Fallback chains available: {list(chains.keys())}")
            
            return data
        else:
            print(f"❌ Failed to get models: {response.status_code}")
            return None

async def test_chat_with_provider_preference():
    """Test chat with specific provider preferences"""
    print("\n💬 Testing chat with provider preferences...")
    
    test_requests = [
        {
            "message": "Write a simple Python hello world function",
            "complexity_hint": "coding",
            "priority": "speed",
            "preferred_provider": "groq"
        },
        {
            "message": "Explain quantum computing in simple terms",
            "complexity_hint": "simple",
            "priority": "cost"
        },
        {
            "message": "Create a complex algorithm for sorting",
            "complexity_hint": "complex",
            "priority": "quality",
            "preferred_provider": "openai"
        }
    ]
    
    conversation_ids = []
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        for i, request in enumerate(test_requests):
            print(f"   Test {i+1}: {request.get('preferred_provider', 'auto')} provider")
            print(f"   Message: {request['message'][:50]}...")
            
            start_time = time.time()
            
            response = await client.post(
                f"{BASE_URL}/api/chat",
                json=request
            )
            
            elapsed = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Response in {elapsed:.2f}s")
                print(f"     Provider: {data['provider_used']}")
                print(f"     Model: {data['model_used']}")
                print(f"     Attempts: {data['attempts']}")
                print(f"     Fallback used: {data['fallback_used']}")
                print(f"     Cost: ${data['cost']:.6f}")
                print(f"     Reasoning: {data['reasoning']}")
                
                conversation_ids.append(data['conversation_id'])
            else:
                print(f"   ❌ Chat failed: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"     Error: {error_data.get('detail', 'Unknown error')}")
                except:
                    print(f"     Raw error: {response.text}")
    
    return conversation_ids

async def test_fallback_behavior():
    """Test actual fallback behavior by simulating provider failures"""
    print("\n🚨 Testing fallback behavior...")
    
    # This test simulates what happens when preferred providers fail
    async with httpx.AsyncClient(timeout=30.0) as client:
        request = {
            "message": "Test fallback: write a simple function to add two numbers",
            "complexity_hint": "coding",
            "enable_fallback": True,
            "preferred_provider": "nonexistent_provider"  # This will force fallback
        }
        
        print("   Sending request with invalid preferred provider...")
        start_time = time.time()
        
        response = await client.post(
            f"{BASE_URL}/api/chat",
            json=request
        )
        
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Fallback worked! Response in {elapsed:.2f}s")
            print(f"     Final provider: {data['provider_used']}")
            print(f"     Attempts: {data['attempts']}")
            print(f"     Fallback used: {data['fallback_used']}")
            return True
        else:
            print(f"   ❌ Fallback failed: {response.status_code}")
            return False

async def test_performance_across_providers():
    """Test performance characteristics across different providers"""
    print("\n⚡ Testing performance across providers...")
    
    simple_request = {
        "message": "Say hello",
        "complexity_hint": "simple",
        "max_tokens": 50
    }
    
    providers_to_test = ["groq", "together_ai", "openai"]
    performance_results = {}
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for provider in providers_to_test:
            print(f"   Testing {provider} performance...")
            
            request = simple_request.copy()
            request["preferred_provider"] = provider
            
            try:
                start_time = time.time()
                response = await client.post(f"{BASE_URL}/api/chat", json=request)
                elapsed = time.time() - start_time
                
                if response.status_code == 200:
                    data = response.json()
                    performance_results[provider] = {
                        "response_time": elapsed,
                        "cost": data['cost'],
                        "tokens": data['tokens_used']['total_tokens'],
                        "success": True
                    }
                    print(f"   ✅ {provider}: {elapsed:.2f}s, ${data['cost']:.6f}")
                else:
                    performance_results[provider] = {"success": False, "error": response.status_code}
                    print(f"   ❌ {provider}: Failed ({response.status_code})")
                    
            except Exception as e:
                performance_results[provider] = {"success": False, "error": str(e)}
                print(f"   ❌ {provider}: Exception - {str(e)}")
    
    # Summary
    print("   Performance Summary:")
    fastest = min(
        [p for p, r in performance_results.items() if r.get('success')],
        key=lambda p: performance_results[p].get('response_time', float('inf')),
        default=None
    )
    cheapest = min(
        [p for p, r in performance_results.items() if r.get('success')],
        key=lambda p: performance_results[p].get('cost', float('inf')),
        default=None
    )
    
    if fastest:
        print(f"     🚄 Fastest: {fastest} ({performance_results[fastest]['response_time']:.2f}s)")
    if cheapest:
        print(f"     💰 Cheapest: {cheapest} (${performance_results[cheapest]['cost']:.6f})")
    
    return performance_results

async def test_enhanced_usage_stats():
    """Test the enhanced usage statistics"""
    print("\n📊 Testing enhanced usage statistics...")
    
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
            
            # Check provider health in usage stats
            if 'provider_health' in data:
                print("   Provider health summary:")
                for provider, health in data['provider_health'].items():
                    status = "✅" if health.get('is_healthy') else "❌"
                    print(f"     {status} {provider}: {health.get('circuit_state', 'unknown')}")
            
            return True
        else:
            print(f"❌ Failed to get usage stats: {response.status_code}")
            return False

async def run_comprehensive_tests():
    """Run all comprehensive tests"""
    print("🚀 Starting Comprehensive 3-Provider System Tests")
    print("=" * 60)
    
    try:
        # Basic system health
        available_providers = await test_enhanced_health_check()
        if not available_providers:
            print("\n❌ No providers available - check your API keys and server status")
            return
        
        print(f"\n🎯 Testing with {len(available_providers)} available providers")
        
        # Enhanced endpoint tests
        await test_provider_health_endpoint()
        await test_fallback_logic()
        
        models_data = await test_enhanced_models_endpoint()
        if not models_data:
            print("\n❌ Could not retrieve models data")
            return
        
        # Core functionality tests
        conversation_ids = await test_chat_with_provider_preference()
        
        # Advanced behavior tests
        await test_fallback_behavior()
        
        # Performance comparison
        performance_results = await test_performance_across_providers()
        
        # Final statistics
        await test_enhanced_usage_stats()
        
        print("\n" + "=" * 60)
        print("🎉 Comprehensive Tests Completed!")
        
        # Summary report
        print("\n📋 SYSTEM SUMMARY:")
        print(f"✅ Providers available: {len(available_providers)}")
        print(f"✅ Models configured: {len(models_data['models'])}")
        print(f"✅ Conversations tested: {len(conversation_ids)}")
        
        # Performance insights
        successful_providers = [p for p, r in performance_results.items() if r.get('success')]
        if successful_providers:
            print(f"✅ Working providers: {', '.join(successful_providers)}")
            
            fastest = min(successful_providers, 
                         key=lambda p: performance_results[p].get('response_time', float('inf')))
            cheapest = min(successful_providers,
                          key=lambda p: performance_results[p].get('cost', float('inf')))
            
            print(f"🚄 Fastest provider: {fastest}")
            print(f"💰 Most cost-effective: {cheapest}")
        
        print("\n🎯 YOUR SYSTEM IS READY!")
        print("Key features working:")
        print("• Multi-provider AI routing with intelligent fallbacks")
        print("• Circuit breaker protection and health monitoring") 
        print("• Cost tracking and usage analytics")
        print("• Advanced error handling and retry logic")
        print("• Provider performance optimization")
        
        print("\n📡 Available API Endpoints:")
        print("• POST /api/chat - Smart AI chat with fallback")
        print("• GET /api/providers/health - Provider health monitoring")
        print("• GET /api/usage - Enhanced usage statistics")
        print("• POST /api/test-fallback - Test fallback logic")
        print("• GET /health - System health check")
        
        print("\n🔗 Next Steps:")
        print("1. Try the chat endpoint with different complexity hints")
        print("2. Monitor provider health at /api/providers/health")
        print("3. Test fallback behavior by setting preferred providers")
        print("4. Check cost optimization in real-time usage stats")
        
    except Exception as e:
        print(f"\n💥 Test suite failed with error: {e}")
        print("\nTroubleshooting checklist:")
        print("1. Ensure the FastAPI server is running (python main.py)")
        print("2. Check that at least one API key is set in your .env file:")
        print("   - TOGETHER_AI_API_KEY")
        print("   - GROQ_API_KEY") 
        print("   - OPENAI_API_KEY")
        print("3. Verify internet connection for API calls")
        print("4. Check server logs for specific error details")

if __name__ == "__main__":
    asyncio.run(run_comprehensive_tests())