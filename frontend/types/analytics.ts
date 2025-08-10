// Enhanced analytics types for interactive dashboard

export interface ProviderHealthMetrics {
  is_healthy: boolean;
  circuit_state: 'closed' | 'open' | 'half-open';
  consecutive_failures: number;
  total_requests: number;
  total_failures: number;
  failure_rate: number;
  avg_response_time: number;
  last_check: string;
}

export interface ProviderBreakdown {
  requests: number;
  tokens: number;
  cost: number;
  avg_response_time: number;
}

export interface EnhancedUsageStats {
  total_requests: number;
  total_tokens: number;
  total_cost: number;
  provider_usage: Record<string, ProviderBreakdown>;
  available_models: Array<{
    key: string;
    provider: string;
    model_name: string;
    cost_per_1k_input: number;
    cost_per_1k_output: number;
    max_tokens: number;
    context_window: number;
  }>;
  provider_health: Record<string, ProviderHealthMetrics>;
}

export interface AnalyticsData {
  period_days: number;
  total_requests: number;
  total_tokens: number;
  total_cost: number;
  active_providers: number;
  provider_breakdown: Record<string, ProviderBreakdown>;
  provider_health?: Record<string, ProviderHealthMetrics>;
}

export interface DailyCostStats {
  date: string;
  stats: AnalyticsData;
}

// Chart data interfaces
export interface ChartDataPoint {
  date: string;
  requests: number;
  tokens: number;
  cost: number;
  [provider: string]: string | number;
}

export interface ProviderPerformanceData {
  provider: string;
  requests: number;
  avg_response_time: number;
  cost: number;
  tokens: number;
  success_rate: number;
  efficiency_score: number;
}

export interface CostTrendData {
  date: string;
  daily_cost: number;
  cumulative_cost: number;
  requests: number;
}

export interface TokenUsageData {
  provider: string;
  tokens: number;
  cost: number;
  requests: number;
  cost_per_token: number;
}

// Dashboard configuration types
export type TimeRange = '7d' | '30d' | '90d';

export interface DashboardFilters {
  timeRange: TimeRange;
  providers: string[];
  showInactive: boolean;
}

export interface ChartConfig {
  key: string;
  name: string;
  color: string;
  type?: 'monotone' | 'linear';
}

export interface MetricCard {
  title: string;
  value: string | number;
  change?: {
    value: number;
    type: 'increase' | 'decrease' | 'neutral';
  };
  trend?: number[];
  icon: string;
  color: string;
  description?: string;
}

// Real-time update types
export interface LiveMetrics {
  requests_per_minute: number;
  active_conversations: number;
  current_cost_rate: number;
  system_health: 'healthy' | 'degraded' | 'down';
}

export interface AnalyticsDashboardState {
  isLoading: boolean;
  error: string | null;
  filters: DashboardFilters;
  usageStats: EnhancedUsageStats | null;
  analyticsData: AnalyticsData | null;
  dailyCosts: DailyCostStats[] | null;
  liveMetrics: LiveMetrics | null;
  selectedProvider: string | null;
  chartView: 'overview' | 'detailed';
}