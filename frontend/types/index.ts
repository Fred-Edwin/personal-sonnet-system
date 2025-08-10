// Core API Types matching your backend schemas

export interface ChatRequest {
  message: string;
  conversation_id?: string;
  complexity_hint?: string;
  preferred_provider?: string;
  priority?: string;
  max_tokens?: number;
  temperature?: number;
  enable_fallback?: boolean;
}

export interface ChatResponse {
  response: string;
  conversation_id: string;
  model_used: string;
  provider_used: string;
  tokens_used: {
    total_tokens: number;
    input_tokens: number;
    output_tokens: number;
  };
  cost: number;
  reasoning: string;
  response_time: number;
  fallback_used: boolean;
  attempts: number;
}

export interface Message {
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  model?: string;
  tokens_used?: {
    total_tokens: number;
    input_tokens: number;
    output_tokens: number;
  };
  cost?: number;
  provider?: string;
  attempts?: number;
  response_time?: number;
}

export interface Conversation {
  id: string;
  messages: Message[];
  created_at: string;
  last_updated?: string;
  total_tokens: number;
  total_cost: number;
}

export interface ConversationSummary {
  conversation_id: string;
  message_count: number;
  total_tokens: number;
  total_cost: number;
  created_at: string;
  last_updated: string;
}

export interface UsageStats {
  total_requests: number;
  total_tokens: number;
  total_cost: number;
  provider_usage: Record<string, {
    requests: number;
    tokens: number;
    cost: number;
  }>;
  available_models: Array<{
    key: string;
    name: string;
    provider: string;
    context_window: number;
    cost_per_1k_input: number;
    cost_per_1k_output: number;
  }>;
  provider_health: Record<string, {
    is_healthy: boolean;
    consecutive_failures: number;
    avg_response_time: number;
  }>;
}

export interface AnalyticsResponse {
  period_days: number;
  total_requests: number;
  total_tokens: number;
  total_cost: number;
  active_providers: number;
  provider_breakdown: Record<string, any>;
}

export interface DatabaseStats {
  conversations_count: number;
  messages_count: number;
  usage_stats_count: number;
  provider_health_count: number;
  database_size_mb: number;
  oldest_conversation?: string;
  newest_conversation?: string;
}

export interface HealthStatus {
  status: 'healthy' | 'unhealthy';
  providers: Record<string, {
    api_healthy: boolean;
    monitor_healthy: boolean;
    circuit_state?: string;
    consecutive_failures?: number;
    avg_response_time?: number;
    error?: string;
  }>;
  available_providers: string[];
  total_providers: number;
  database: {
    status: string;
    conversations_count: number;
    messages_count: number;
    size_mb: number;
  };
}

export interface SearchRequest {
  query: string;
  limit?: number;
}

export interface SearchResult {
  query: string;
  results: Array<{
    conversation_id: string;
    messages: Message[];
    total_cost: number;
    created_at: string;
  }>;
  count: number;
}

// Provider and Model Types
export type Provider = 'together_ai' | 'groq' | 'openai';
export type Priority = 'low' | 'balanced' | 'high' | 'cost' | 'speed' | 'quality';
export type ComplexityHint = 'simple' | 'normal' | 'complex' | 'coding';

export interface ProviderModel {
  key: string;
  name: string;
  provider: Provider;
  context_window: number;
  cost_per_1k_input: number;
  cost_per_1k_output: number;
  speed_rating: number;
  quality_rating: number;
}

// UI State Types
export interface ChatUIState {
  isLoading: boolean;
  error: string | null;
  currentConversation: Conversation | null;
  selectedProvider?: Provider;
  selectedModel?: string;
  priority: Priority;
  complexityHint: ComplexityHint;
  temperature: number;
  maxTokens: number;
}

export interface DashboardData {
  healthStatus: HealthStatus;
  usageStats: UsageStats;
  analytics: AnalyticsResponse;
  databaseStats: DatabaseStats;
  conversations: ConversationSummary[];
}

// Theme and Settings
export interface ThemeSettings {
  mode: 'light' | 'dark';
  primaryColor: string;
  fontSize: 'small' | 'medium' | 'large';
}

export interface AppSettings {
  theme: ThemeSettings;
  defaultProvider?: Provider;
  defaultPriority: Priority;
  defaultComplexity: ComplexityHint;
  autoSave: boolean;
  showCosts: boolean;
  showTokens: boolean;
  enableNotifications: boolean;
}

// API Response Wrapper
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  timestamp: string;
}