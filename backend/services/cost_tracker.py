"""
Advanced cost tracking and budget management service
Provides real-time cost monitoring, budget alerts, and optimization insights
"""
import os
from datetime import datetime, timedelta, date
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from collections import defaultdict
import logging
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc

from database import CostTracking, Message, db_session, get_database_manager

logger = logging.getLogger(__name__)

@dataclass
class BudgetAlert:
    """Budget alert configuration"""
    daily_limit: Optional[float] = None
    monthly_limit: Optional[float] = None
    alert_threshold: float = 0.8  # Alert at 80% of budget
    email_alerts: bool = False
    slack_alerts: bool = False

@dataclass
class CostSummary:
    """Cost summary for reporting"""
    total_cost: float
    request_count: int
    token_count: int
    avg_cost_per_request: float
    avg_cost_per_token: float
    top_provider: str
    top_model: str

@dataclass
class ProviderCostBreakdown:
    """Cost breakdown by provider"""
    provider: str
    total_cost: float
    request_count: int
    token_count: int
    models: Dict[str, Dict[str, float]]  # model -> {cost, requests, tokens}

class CostTracker:
    """Advanced cost tracking and budget management"""
    
    # Provider pricing per 1K tokens (input/output)
    PRICING = {
        "together_ai": {
            "meta-llama/Llama-3.1-8B-Instruct-Turbo": (0.18, 0.18),
            "meta-llama/Llama-3.1-70B-Instruct-Turbo": (0.88, 0.88),
            "meta-llama/Llama-3.1-405B-Instruct-Turbo": (5.0, 5.0),
            "default": (0.2, 0.2)
        },
        "groq": {
            "llama-3.1-8b-instant": (0.05, 0.08),
            "llama-3.1-70b-versatile": (0.59, 0.79),
            "llama3-70b-8192": (0.59, 0.79),
            "mixtral-8x7b-32768": (0.27, 0.27),
            "default": (0.1, 0.15)
        },
        "openai": {
            "gpt-4": (30.0, 60.0),
            "gpt-4-turbo": (10.0, 30.0),
            "gpt-4o": (5.0, 15.0),
            "gpt-4o-mini": (0.15, 0.6),
            "gpt-3.5-turbo": (0.5, 1.5),
            "default": (1.0, 3.0)
        }
    }
    
    def __init__(self, budget_config: Optional[BudgetAlert] = None):
        """Initialize cost tracker with optional budget configuration"""
        self.budget_config = budget_config or BudgetAlert()
        self._daily_cache = {}  # Cache for daily totals
        self._monthly_cache = {}  # Cache for monthly totals
        self._cache_timestamp = datetime.utcnow()
        logger.info("Cost tracker initialized with advanced analytics")
    
    def calculate_message_cost(self, provider: str, model: str, 
                             input_tokens: int, output_tokens: int = 0) -> float:
        """Calculate cost for a message based on token usage"""
        try:
            # Get pricing for provider/model
            provider_pricing = self.PRICING.get(provider.lower(), {})
            model_pricing = provider_pricing.get(model, provider_pricing.get("default", (0.1, 0.2)))
            
            input_price, output_price = model_pricing
            
            # Calculate cost (pricing is per 1K tokens)
            input_cost = (input_tokens / 1000) * input_price
            output_cost = (output_tokens / 1000) * output_price
            
            total_cost = input_cost + output_cost
            
            logger.debug(f"Cost calculation: {provider}/{model} - {input_tokens}+{output_tokens} tokens = ${total_cost:.6f}")
            return total_cost
            
        except Exception as e:
            logger.error(f"Cost calculation error: {e}")
            # Fallback cost estimation
            total_tokens = input_tokens + output_tokens
            return (total_tokens / 1000) * 0.5  # Conservative estimate
    
    def record_usage(self, conversation_id: str, provider: str, model: str,
                    input_tokens: int, output_tokens: int = 0, 
                    response_time: Optional[float] = None) -> float:
        """Record usage and return calculated cost"""
        try:
            cost = self.calculate_message_cost(provider, model, input_tokens, output_tokens)
            total_tokens = input_tokens + output_tokens
            
            # Clear cache if it's stale
            if (datetime.utcnow() - self._cache_timestamp).seconds > 300:  # 5 minutes
                self._daily_cache.clear()
                self._monthly_cache.clear()
                self._cache_timestamp = datetime.utcnow()
            
            # Record in cost tracking table
            today = datetime.utcnow().date()
            
            with db_session() as session:
                # Find or create daily record
                cost_record = session.query(CostTracking).filter(
                    and_(
                        CostTracking.date >= datetime.combine(today, datetime.min.time()),
                        CostTracking.date < datetime.combine(today + timedelta(days=1), datetime.min.time()),
                        CostTracking.provider == provider,
                        CostTracking.model == model
                    )
                ).first()
                
                if not cost_record:
                    cost_record = CostTracking(
                        date=datetime.utcnow(),
                        provider=provider,
                        model=model,
                        daily_budget=self.budget_config.daily_limit,
                        monthly_budget=self.budget_config.monthly_limit
                    )
                    session.add(cost_record)
                
                # Update totals
                cost_record.total_cost += cost
                cost_record.request_count += 1
                cost_record.token_count += total_tokens
                
                session.commit()
            
            # Check budget alerts
            self._check_budget_alerts(provider, cost)
            
            logger.info(f"Usage recorded: {provider}/{model} - ${cost:.6f}")
            return cost
            
        except Exception as e:
            logger.error(f"Failed to record usage: {e}")
            return 0.0
    
    def get_daily_costs(self, target_date: Optional[date] = None) -> Dict[str, Any]:
        """Get detailed daily cost breakdown"""
        if target_date is None:
            target_date = datetime.utcnow().date()
        
        try:
            with db_session() as session:
                # Get daily costs by provider
                costs = session.query(
                    CostTracking.provider,
                    CostTracking.model,
                    func.sum(CostTracking.total_cost).label('total_cost'),
                    func.sum(CostTracking.request_count).label('requests'),
                    func.sum(CostTracking.token_count).label('tokens')
                ).filter(
                    and_(
                        CostTracking.date >= datetime.combine(target_date, datetime.min.time()),
                        CostTracking.date < datetime.combine(target_date + timedelta(days=1), datetime.min.time())
                    )
                ).group_by(CostTracking.provider, CostTracking.model).all()
                
                # Organize results
                provider_breakdown = defaultdict(lambda: {"total_cost": 0, "models": {}})
                total_cost = 0
                total_requests = 0
                total_tokens = 0
                
                for cost in costs:
                    provider_breakdown[cost.provider]["total_cost"] += cost.total_cost
                    provider_breakdown[cost.provider]["models"][cost.model] = {
                        "cost": cost.total_cost,
                        "requests": cost.requests,
                        "tokens": cost.tokens
                    }
                    total_cost += cost.total_cost
                    total_requests += cost.requests
                    total_tokens += cost.tokens
                
                return {
                    "date": target_date.isoformat(),
                    "total_cost": total_cost,
                    "total_requests": total_requests,
                    "total_tokens": total_tokens,
                    "providers": dict(provider_breakdown),
                    "daily_budget": self.budget_config.daily_limit,
                    "budget_remaining": (self.budget_config.daily_limit - total_cost) if self.budget_config.daily_limit else None,
                    "budget_used_percent": (total_cost / self.budget_config.daily_limit * 100) if self.budget_config.daily_limit else None
                }
                
        except Exception as e:
            logger.error(f"Failed to get daily costs: {e}")
            return {"error": str(e)}
    
    def get_monthly_costs(self, year: Optional[int] = None, month: Optional[int] = None) -> Dict[str, Any]:
        """Get monthly cost breakdown"""
        now = datetime.utcnow()
        if year is None:
            year = now.year
        if month is None:
            month = now.month
        
        try:
            # Calculate month boundaries
            start_date = datetime(year, month, 1)
            if month == 12:
                end_date = datetime(year + 1, 1, 1)
            else:
                end_date = datetime(year, month + 1, 1)
            
            with db_session() as session:
                # Get monthly costs
                costs = session.query(
                    func.date(CostTracking.date).label('date'),
                    CostTracking.provider,
                    func.sum(CostTracking.total_cost).label('daily_total'),
                    func.sum(CostTracking.request_count).label('daily_requests'),
                    func.sum(CostTracking.token_count).label('daily_tokens')
                ).filter(
                    and_(
                        CostTracking.date >= start_date,
                        CostTracking.date < end_date
                    )
                ).group_by(func.date(CostTracking.date), CostTracking.provider).all()
                
                # Organize by date and provider
                daily_breakdown = defaultdict(lambda: defaultdict(lambda: {"cost": 0, "requests": 0, "tokens": 0}))
                provider_totals = defaultdict(lambda: {"cost": 0, "requests": 0, "tokens": 0})
                total_cost = 0
                total_requests = 0
                total_tokens = 0
                
                for cost in costs:
                    date_str = cost.date.isoformat()
                    daily_breakdown[date_str][cost.provider] = {
                        "cost": cost.daily_total,
                        "requests": cost.daily_requests,
                        "tokens": cost.daily_tokens
                    }
                    
                    provider_totals[cost.provider]["cost"] += cost.daily_total
                    provider_totals[cost.provider]["requests"] += cost.daily_requests
                    provider_totals[cost.provider]["tokens"] += cost.daily_tokens
                    
                    total_cost += cost.daily_total
                    total_requests += cost.daily_requests
                    total_tokens += cost.daily_tokens
                
                return {
                    "year": year,
                    "month": month,
                    "total_cost": total_cost,
                    "total_requests": total_requests,
                    "total_tokens": total_tokens,
                    "daily_breakdown": dict(daily_breakdown),
                    "provider_totals": dict(provider_totals),
                    "monthly_budget": self.budget_config.monthly_limit,
                    "budget_remaining": (self.budget_config.monthly_limit - total_cost) if self.budget_config.monthly_limit else None,
                    "budget_used_percent": (total_cost / self.budget_config.monthly_limit * 100) if self.budget_config.monthly_limit else None
                }
                
        except Exception as e:
            logger.error(f"Failed to get monthly costs: {e}")
            return {"error": str(e)}
    
    def get_cost_optimization_insights(self) -> Dict[str, Any]:
        """Get AI-driven cost optimization recommendations"""
        try:
            with db_session() as session:
                # Get last 30 days of data
                thirty_days_ago = datetime.utcnow() - timedelta(days=30)
                
                # Provider performance analysis
                provider_stats = session.query(
                    CostTracking.provider,
                    CostTracking.model,
                    func.sum(CostTracking.total_cost).label('total_cost'),
                    func.sum(CostTracking.request_count).label('requests'),
                    func.avg(CostTracking.total_cost / CostTracking.request_count).label('avg_cost_per_request')
                ).filter(
                    CostTracking.date >= thirty_days_ago
                ).group_by(CostTracking.provider, CostTracking.model).all()
                
                # Response time analysis from messages
                response_times = session.query(
                    Message.provider,
                    Message.model,
                    func.avg(Message.response_time).label('avg_response_time'),
                    func.count(Message.id).label('message_count')
                ).filter(
                    and_(
                        Message.timestamp >= thirty_days_ago,
                        Message.response_time.is_not(None)
                    )
                ).group_by(Message.provider, Message.model).all()
                
                # Generate insights
                insights = {
                    "analysis_period": "30 days",
                    "recommendations": [],
                    "cost_efficiency": {},
                    "performance_metrics": {}
                }
                
                # Cost efficiency analysis
                cheapest_provider = None
                cheapest_cost = float('inf')
                
                for stat in provider_stats:
                    provider_key = f"{stat.provider}/{stat.model}"
                    insights["cost_efficiency"][provider_key] = {
                        "total_cost": stat.total_cost,
                        "requests": stat.requests,
                        "avg_cost_per_request": stat.avg_cost_per_request
                    }
                    
                    if stat.avg_cost_per_request < cheapest_cost:
                        cheapest_cost = stat.avg_cost_per_request
                        cheapest_provider = provider_key
                
                # Performance analysis
                fastest_provider = None
                fastest_time = float('inf')
                
                for rt in response_times:
                    provider_key = f"{rt.provider}/{rt.model}"
                    insights["performance_metrics"][provider_key] = {
                        "avg_response_time": rt.avg_response_time,
                        "message_count": rt.message_count
                    }
                    
                    if rt.avg_response_time < fastest_time:
                        fastest_time = rt.avg_response_time
                        fastest_provider = provider_key
                
                # Generate recommendations
                if cheapest_provider:
                    insights["recommendations"].append({
                        "type": "cost_optimization",
                        "message": f"Most cost-effective option: {cheapest_provider} (${cheapest_cost:.6f}/request)",
                        "impact": "high"
                    })
                
                if fastest_provider:
                    insights["recommendations"].append({
                        "type": "performance_optimization",
                        "message": f"Fastest response time: {fastest_provider} ({fastest_time:.2f}s average)",
                        "impact": "medium"
                    })
                
                # Budget recommendations
                daily_avg = session.query(func.avg(CostTracking.total_cost)).filter(
                    CostTracking.date >= thirty_days_ago
                ).scalar() or 0
                
                if daily_avg > 0:
                    monthly_projection = daily_avg * 30
                    insights["recommendations"].append({
                        "type": "budget_planning",
                        "message": f"Monthly cost projection: ${monthly_projection:.2f} (${daily_avg:.2f}/day average)",
                        "impact": "low"
                    })
                
                return insights
                
        except Exception as e:
            logger.error(f"Failed to get optimization insights: {e}")
            return {"error": str(e)}
    
    def _check_budget_alerts(self, provider: str, cost: float):
        """Check and trigger budget alerts if needed"""
        try:
            if not (self.budget_config.daily_limit or self.budget_config.monthly_limit):
                return
            
            today = datetime.utcnow().date()
            
            with db_session() as session:
                # Check daily budget
                if self.budget_config.daily_limit:
                    daily_total = session.query(func.sum(CostTracking.total_cost)).filter(
                        and_(
                            CostTracking.date >= datetime.combine(today, datetime.min.time()),
                            CostTracking.date < datetime.combine(today + timedelta(days=1), datetime.min.time())
                        )
                    ).scalar() or 0
                    
                    if daily_total >= self.budget_config.daily_limit * self.budget_config.alert_threshold:
                        self._send_budget_alert("daily", daily_total, self.budget_config.daily_limit)
                
                # Check monthly budget
                if self.budget_config.monthly_limit:
                    month_start = datetime(today.year, today.month, 1)
                    monthly_total = session.query(func.sum(CostTracking.total_cost)).filter(
                        CostTracking.date >= month_start
                    ).scalar() or 0
                    
                    if monthly_total >= self.budget_config.monthly_limit * self.budget_config.alert_threshold:
                        self._send_budget_alert("monthly", monthly_total, self.budget_config.monthly_limit)
                        
        except Exception as e:
            logger.error(f"Budget alert check failed: {e}")
    
    def _send_budget_alert(self, period: str, current: float, limit: float):
        """Send budget alert notification"""
        percentage = (current / limit) * 100
        message = f"Budget Alert: {period.title()} spending at {percentage:.1f}% (${current:.2f}/${limit:.2f})"
        
        logger.warning(message)
        
        # TODO: Implement email/Slack notifications
        if self.budget_config.email_alerts:
            # Email alert implementation
            pass
        
        if self.budget_config.slack_alerts:
            # Slack alert implementation
            pass
    
    def export_cost_data(self, start_date: Optional[datetime] = None, 
                        end_date: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """Export cost data for external analysis"""
        try:
            if start_date is None:
                start_date = datetime.utcnow() - timedelta(days=30)
            if end_date is None:
                end_date = datetime.utcnow()
            
            with db_session() as session:
                costs = session.query(CostTracking).filter(
                    and_(
                        CostTracking.date >= start_date,
                        CostTracking.date <= end_date
                    )
                ).order_by(CostTracking.date).all()
                
                export_data = []
                for cost in costs:
                    export_data.append({
                        "date": cost.date.isoformat(),
                        "provider": cost.provider,
                        "model": cost.model,
                        "total_cost": cost.total_cost,
                        "request_count": cost.request_count,
                        "token_count": cost.token_count,
                        "avg_cost_per_request": cost.total_cost / max(cost.request_count, 1),
                        "avg_cost_per_token": cost.total_cost / max(cost.token_count, 1)
                    })
                
                return export_data
                
        except Exception as e:
            logger.error(f"Failed to export cost data: {e}")
            return []

# Global cost tracker instance
cost_tracker: Optional[CostTracker] = None

def initialize_cost_tracker(budget_config: Optional[BudgetAlert] = None):
    """Initialize global cost tracker"""
    global cost_tracker
    cost_tracker = CostTracker(budget_config)
    logger.info("Cost tracker initialized")

def get_cost_tracker() -> CostTracker:
    """Get cost tracker instance"""
    if cost_tracker is None:
        raise RuntimeError("Cost tracker not initialized. Call initialize_cost_tracker() first.")
    return cost_tracker