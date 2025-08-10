"""
Advanced analytics service for performance monitoring and insights
Provides real-time metrics, trend analysis, and optimization recommendations
"""
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from collections import defaultdict, Counter
import logging
import statistics
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc, asc

from database import (
    Message, Conversation, ProviderHealth, CostTracking,
    db_session, get_database_manager
)

logger = logging.getLogger(__name__)

@dataclass
class PerformanceMetrics:
    """Performance metrics for a provider/model"""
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

@dataclass
class TrendData:
    """Trend analysis data"""
    period: str
    values: List[float]
    change_percent: float
    trend_direction: str  # "up", "down", "stable"

@dataclass
class UsagePattern:
    """Usage pattern analysis"""
    peak_hours: List[int]
    peak_days: List[str]
    avg_session_length: float
    most_used_providers: List[str]
    conversation_patterns: Dict[str, Any]

class AnalyticsService:
    """Advanced analytics and performance monitoring"""
    
    def __init__(self):
        """Initialize analytics service"""
        self._cache = {}
        self._cache_ttl = {}
        self._cache_duration = 300  # 5 minutes
        logger.info("Analytics service initialized")
    
    def _get_cached_or_compute(self, cache_key: str, compute_func, *args, **kwargs):
        """Get cached result or compute and cache"""
        now = datetime.utcnow()
        
        if (cache_key in self._cache and 
            cache_key in self._cache_ttl and 
            now < self._cache_ttl[cache_key]):
            return self._cache[cache_key]
        
        result = compute_func(*args, **kwargs)
        self._cache[cache_key] = result
        self._cache_ttl[cache_key] = now + timedelta(seconds=self._cache_duration)
        
        return result
    
    def get_real_time_metrics(self) -> Dict[str, Any]:
        """Get real-time system performance metrics"""
        try:
            with db_session() as session:
                now = datetime.utcnow()
                one_hour_ago = now - timedelta(hours=1)
                
                # Recent activity
                recent_messages = session.query(Message).filter(
                    Message.timestamp >= one_hour_ago
                ).count()
                
                recent_conversations = session.query(Conversation).filter(
                    Conversation.updated_at >= one_hour_ago
                ).count()
                
                # Average response time (last hour)
                avg_response_time = session.query(func.avg(Message.response_time)).filter(
                    and_(
                        Message.timestamp >= one_hour_ago,
                        Message.response_time.is_not(None)
                    )
                ).scalar() or 0
                
                # Provider health
                latest_health = session.query(
                    ProviderHealth.provider,
                    ProviderHealth.is_healthy,
                    ProviderHealth.response_time,
                    ProviderHealth.error_rate
                ).filter(
                    ProviderHealth.timestamp >= now - timedelta(minutes=15)
                ).order_by(ProviderHealth.timestamp.desc()).all()
                
                provider_health = {}
                for health in latest_health:
                    if health.provider not in provider_health:
                        provider_health[health.provider] = {
                            "healthy": health.is_healthy,
                            "response_time": health.response_time,
                            "error_rate": health.error_rate
                        }
                
                # Cost metrics (today)
                today_start = datetime.combine(now.date(), datetime.min.time())
                today_cost = session.query(func.sum(CostTracking.total_cost)).filter(
                    CostTracking.date >= today_start
                ).scalar() or 0
                
                return {
                    "timestamp": now.isoformat(),
                    "activity": {
                        "messages_last_hour": recent_messages,
                        "conversations_last_hour": recent_conversations,
                        "avg_response_time": round(avg_response_time, 3) if avg_response_time else 0
                    },
                    "provider_health": provider_health,
                    "cost_today": round(today_cost, 6),
                    "system_status": "healthy" if len([p for p in provider_health.values() if p["healthy"]]) > 0 else "degraded"
                }
                
        except Exception as e:
            logger.error(f"Failed to get real-time metrics: {e}")
            return {"error": str(e)}
    
    def get_provider_performance(self, days: int = 30) -> List[PerformanceMetrics]:
        """Get detailed provider performance analysis"""
        cache_key = f"provider_performance_{days}"
        return self._get_cached_or_compute(cache_key, self._compute_provider_performance, days)
    
    def _compute_provider_performance(self, days: int) -> List[PerformanceMetrics]:
        """Compute provider performance metrics"""
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            with db_session() as session:
                # Get message statistics
                message_stats = session.query(
                    Message.provider,
                    Message.model,
                    func.count(Message.id).label('total_requests'),
                    func.avg(Message.response_time).label('avg_response_time'),
                    func.min(Message.response_time).label('min_response_time'),
                    func.max(Message.response_time).label('max_response_time'),
                    func.sum(Message.cost).label('total_cost'),
                    func.sum(Message.tokens_used).label('total_tokens')
                ).filter(
                    and_(
                        Message.timestamp >= start_date,
                        Message.provider.is_not(None),
                        Message.model.is_not(None)
                    )
                ).group_by(Message.provider, Message.model).all()
                
                performance_metrics = []
                
                for stat in message_stats:
                    # Get response times for percentile calculation
                    response_times = session.query(Message.response_time).filter(
                        and_(
                            Message.provider == stat.provider,
                            Message.model == stat.model,
                            Message.timestamp >= start_date,
                            Message.response_time.is_not(None)
                        )
                    ).all()
                    
                    response_times = [rt[0] for rt in response_times if rt[0] is not None]
                    
                    # Calculate percentiles
                    p95_response_time = 0
                    if response_times:
                        response_times.sort()
                        p95_idx = int(0.95 * len(response_times))
                        p95_response_time = response_times[p95_idx] if p95_idx < len(response_times) else response_times[-1]
                    
                    # Calculate success rate (assuming errors don't record response times)
                    total_attempts = session.query(func.count(Message.id)).filter(
                        and_(
                            Message.provider == stat.provider,
                            Message.model == stat.model,
                            Message.timestamp >= start_date
                        )
                    ).scalar()
                    
                    success_rate = (stat.total_requests / total_attempts * 100) if total_attempts > 0 else 0
                    
                    metrics = PerformanceMetrics(
                        provider=stat.provider,
                        model=stat.model,
                        total_requests=stat.total_requests,
                        success_rate=round(success_rate, 2),
                        avg_response_time=round(stat.avg_response_time or 0, 3),
                        min_response_time=round(stat.min_response_time or 0, 3),
                        max_response_time=round(stat.max_response_time or 0, 3),
                        p95_response_time=round(p95_response_time, 3),
                        total_cost=round(stat.total_cost or 0, 6),
                        avg_cost_per_request=round((stat.total_cost or 0) / max(stat.total_requests, 1), 6),
                        total_tokens=stat.total_tokens or 0,
                        avg_tokens_per_request=round((stat.total_tokens or 0) / max(stat.total_requests, 1), 1)
                    )
                    
                    performance_metrics.append(metrics)
                
                # Sort by total requests (most used first)
                performance_metrics.sort(key=lambda x: x.total_requests, reverse=True)
                
                return performance_metrics
                
        except Exception as e:
            logger.error(f"Failed to compute provider performance: {e}")
            return []
    
    def get_usage_trends(self, days: int = 30) -> Dict[str, TrendData]:
        """Get usage trend analysis"""
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            with db_session() as session:
                # Daily message counts
                daily_messages = session.query(
                    func.date(Message.timestamp).label('date'),
                    func.count(Message.id).label('count')
                ).filter(
                    Message.timestamp >= start_date
                ).group_by(func.date(Message.timestamp)).order_by('date').all()
                
                # Daily costs
                daily_costs = session.query(
                    func.date(CostTracking.date).label('date'),
                    func.sum(CostTracking.total_cost).label('cost')
                ).filter(
                    CostTracking.date >= start_date
                ).group_by(func.date(CostTracking.date)).order_by('date').all()
                
                # Daily response times
                daily_response_times = session.query(
                    func.date(Message.timestamp).label('date'),
                    func.avg(Message.response_time).label('avg_time')
                ).filter(
                    and_(
                        Message.timestamp >= start_date,
                        Message.response_time.is_not(None)
                    )
                ).group_by(func.date(Message.timestamp)).order_by('date').all()
                
                trends = {}
                
                # Process message trends
                message_values = [row.count for row in daily_messages]
                if len(message_values) >= 2:
                    change_percent = ((message_values[-1] - message_values[0]) / max(message_values[0], 1)) * 100
                    direction = "up" if change_percent > 5 else "down" if change_percent < -5 else "stable"
                    
                    trends["messages"] = TrendData(
                        period=f"{days} days",
                        values=message_values,
                        change_percent=round(change_percent, 1),
                        trend_direction=direction
                    )
                
                # Process cost trends
                cost_values = [float(row.cost) for row in daily_costs]
                if len(cost_values) >= 2:
                    change_percent = ((cost_values[-1] - cost_values[0]) / max(cost_values[0], 0.001)) * 100
                    direction = "up" if change_percent > 5 else "down" if change_percent < -5 else "stable"
                    
                    trends["costs"] = TrendData(
                        period=f"{days} days",
                        values=cost_values,
                        change_percent=round(change_percent, 1),
                        trend_direction=direction
                    )
                
                # Process response time trends
                response_time_values = [float(row.avg_time) for row in daily_response_times if row.avg_time]
                if len(response_time_values) >= 2:
                    change_percent = ((response_time_values[-1] - response_time_values[0]) / max(response_time_values[0], 0.001)) * 100
                    direction = "up" if change_percent > 5 else "down" if change_percent < -5 else "stable"
                    
                    trends["response_times"] = TrendData(
                        period=f"{days} days",
                        values=response_time_values,
                        change_percent=round(change_percent, 1),
                        trend_direction=direction
                    )
                
                return trends
                
        except Exception as e:
            logger.error(f"Failed to get usage trends: {e}")
            return {}
    
    def get_usage_patterns(self, days: int = 30) -> UsagePattern:
        """Analyze usage patterns and behaviors"""
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            with db_session() as session:
                # Hourly usage analysis
                hourly_usage = session.query(
                    func.extract('hour', Message.timestamp).label('hour'),
                    func.count(Message.id).label('count')
                ).filter(
                    Message.timestamp >= start_date
                ).group_by(func.extract('hour', Message.timestamp)).all()
                
                hour_counts = defaultdict(int)
                for row in hourly_usage:
                    hour_counts[int(row.hour)] = row.count
                
                # Find peak hours (top 3)
                peak_hours = sorted(hour_counts.items(), key=lambda x: x[1], reverse=True)[:3]
                peak_hours = [hour for hour, count in peak_hours]
                
                # Daily usage analysis
                daily_usage = session.query(
                    func.extract('dow', Message.timestamp).label('day'),  # 0=Sunday, 6=Saturday
                    func.count(Message.id).label('count')
                ).filter(
                    Message.timestamp >= start_date
                ).group_by(func.extract('dow', Message.timestamp)).all()
                
                day_names = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
                day_counts = defaultdict(int)
                for row in daily_usage:
                    day_counts[day_names[int(row.day)]] = row.count
                
                peak_days = sorted(day_counts.items(), key=lambda x: x[1], reverse=True)[:3]
                peak_days = [day for day, count in peak_days]
                
                # Provider usage
                provider_usage = session.query(
                    Message.provider,
                    func.count(Message.id).label('count')
                ).filter(
                    and_(
                        Message.timestamp >= start_date,
                        Message.provider.is_not(None)
                    )
                ).group_by(Message.provider).order_by(desc('count')).all()
                
                most_used_providers = [row.provider for row in provider_usage[:3]]
                
                # Session length analysis (conversation duration)
                conversations = session.query(
                    Conversation.id,
                    Conversation.created_at,
                    Conversation.updated_at
                ).filter(
                    Conversation.created_at >= start_date
                ).all()
                
                session_lengths = []
                for conv in conversations:
                    if conv.updated_at and conv.created_at:
                        duration = (conv.updated_at - conv.created_at).total_seconds() / 60  # minutes
                        session_lengths.append(duration)
                
                avg_session_length = statistics.mean(session_lengths) if session_lengths else 0
                
                # Conversation patterns
                total_conversations = len(conversations)
                avg_messages_per_conv = session.query(func.avg(Conversation.message_count)).filter(
                    Conversation.created_at >= start_date
                ).scalar() or 0
                
                conversation_patterns = {
                    "total_conversations": total_conversations,
                    "avg_messages_per_conversation": round(avg_messages_per_conv, 1),
                    "avg_session_length_minutes": round(avg_session_length, 1)
                }
                
                return UsagePattern(
                    peak_hours=peak_hours,
                    peak_days=peak_days,
                    avg_session_length=round(avg_session_length, 1),
                    most_used_providers=most_used_providers,
                    conversation_patterns=conversation_patterns
                )
                
        except Exception as e:
            logger.error(f"Failed to analyze usage patterns: {e}")
            return UsagePattern(
                peak_hours=[],
                peak_days=[],
                avg_session_length=0,
                most_used_providers=[],
                conversation_patterns={}
            )
    
    def get_optimization_recommendations(self) -> List[Dict[str, Any]]:
        """Generate AI-driven optimization recommendations"""
        try:
            recommendations = []
            
            # Get performance data
            performance_metrics = self.get_provider_performance(30)
            usage_trends = self.get_usage_trends(30)
            usage_patterns = self.get_usage_patterns(30)
            
            # Performance recommendations
            if performance_metrics:
                # Find fastest provider
                fastest = min(performance_metrics, key=lambda x: x.avg_response_time)
                recommendations.append({
                    "category": "performance",
                    "priority": "high",
                    "title": "Speed Optimization",
                    "description": f"Consider using {fastest.provider}/{fastest.model} for time-critical tasks (avg: {fastest.avg_response_time}s)",
                    "impact": "Reduce response time by up to 50%"
                })
                
                # Find most cost-effective provider
                cheapest = min(performance_metrics, key=lambda x: x.avg_cost_per_request)
                recommendations.append({
                    "category": "cost",
                    "priority": "medium",
                    "title": "Cost Optimization",
                    "description": f"Use {cheapest.provider}/{cheapest.model} for routine tasks (${cheapest.avg_cost_per_request:.6f}/request)",
                    "impact": f"Potential savings: up to ${(max([p.avg_cost_per_request for p in performance_metrics]) - cheapest.avg_cost_per_request):.6f} per request"
                })
                
                # Reliability recommendations
                most_reliable = max(performance_metrics, key=lambda x: x.success_rate)
                if most_reliable.success_rate < 95:
                    recommendations.append({
                        "category": "reliability",
                        "priority": "high",
                        "title": "Reliability Improvement",
                        "description": f"Consider switching primary provider - current success rate: {most_reliable.success_rate}%",
                        "impact": "Improve reliability and reduce errors"
                    })
            
            # Usage pattern recommendations
            if usage_patterns.peak_hours:
                recommendations.append({
                    "category": "scheduling",
                    "priority": "low",
                    "title": "Peak Usage Optimization",
                    "description": f"Peak usage hours: {', '.join(map(str, usage_patterns.peak_hours))}:00. Consider load balancing during these times.",
                    "impact": "Better resource allocation during peak times"
                })
            
            # Trend-based recommendations
            if "costs" in usage_trends and usage_trends["costs"].trend_direction == "up":
                recommendations.append({
                    "category": "budget",
                    "priority": "medium",
                    "title": "Rising Cost Alert",
                    "description": f"Costs trending upward ({usage_trends['costs'].change_percent:+.1f}%). Review usage patterns and consider cheaper alternatives.",
                    "impact": "Prevent budget overruns"
                })
            
            if "response_times" in usage_trends and usage_trends["response_times"].trend_direction == "up":
                recommendations.append({
                    "category": "performance",
                    "priority": "medium",
                    "title": "Performance Degradation",
                    "description": f"Response times increasing ({usage_trends['response_times'].change_percent:+.1f}%). Consider switching to faster providers.",
                    "impact": "Maintain optimal user experience"
                })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Failed to generate recommendations: {e}")
            return []
    
    def generate_analytics_report(self, days: int = 30) -> Dict[str, Any]:
        """Generate comprehensive analytics report"""
        try:
            report = {
                "report_period": f"{days} days",
                "generated_at": datetime.utcnow().isoformat(),
                "summary": {},
                "performance": {},
                "trends": {},
                "patterns": {},
                "recommendations": []
            }
            
            # Get all analytics data
            real_time_metrics = self.get_real_time_metrics()
            performance_metrics = self.get_provider_performance(days)
            usage_trends = self.get_usage_trends(days)
            usage_patterns = self.get_usage_patterns(days)
            recommendations = self.get_optimization_recommendations()
            
            # Summary
            if performance_metrics:
                total_requests = sum(p.total_requests for p in performance_metrics)
                total_cost = sum(p.total_cost for p in performance_metrics)
                avg_response_time = statistics.mean([p.avg_response_time for p in performance_metrics if p.avg_response_time > 0])
                
                report["summary"] = {
                    "total_requests": total_requests,
                    "total_cost": round(total_cost, 6),
                    "avg_response_time": round(avg_response_time, 3),
                    "active_providers": len(set(p.provider for p in performance_metrics)),
                    "cost_per_request": round(total_cost / max(total_requests, 1), 6)
                }
            
            # Performance breakdown
            report["performance"] = {
                "by_provider": [
                    {
                        "provider": p.provider,
                        "model": p.model,
                        "requests": p.total_requests,
                        "success_rate": p.success_rate,
                        "avg_response_time": p.avg_response_time,
                        "total_cost": p.total_cost,
                        "cost_per_request": p.avg_cost_per_request
                    }
                    for p in performance_metrics
                ]
            }
            
            # Trends
            report["trends"] = {
                trend_name: {
                    "change_percent": trend.change_percent,
                    "direction": trend.trend_direction,
                    "period": trend.period
                }
                for trend_name, trend in usage_trends.items()
            }
            
            # Patterns
            report["patterns"] = {
                "peak_hours": usage_patterns.peak_hours,
                "peak_days": usage_patterns.peak_days,
                "avg_session_length": usage_patterns.avg_session_length,
                "most_used_providers": usage_patterns.most_used_providers,
                "conversation_stats": usage_patterns.conversation_patterns
            }
            
            # Recommendations
            report["recommendations"] = recommendations
            
            return report
            
        except Exception as e:
            logger.error(f"Failed to generate analytics report: {e}")
            return {"error": str(e)}

# Global analytics service instance
analytics_service: Optional[AnalyticsService] = None

def initialize_analytics():
    """Initialize global analytics service"""
    global analytics_service
    analytics_service = AnalyticsService()
    logger.info("Analytics service initialized")

def get_analytics_service() -> AnalyticsService:
    """Get analytics service instance"""
    if analytics_service is None:
        raise RuntimeError("Analytics service not initialized. Call initialize_analytics() first.")
    return analytics_service