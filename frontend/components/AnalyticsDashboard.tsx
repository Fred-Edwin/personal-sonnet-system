'use client';

import React, { useState, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import useSWR from 'swr';
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';
import {
  ChatBubbleLeftRightIcon,
  CurrencyDollarIcon,
  CpuChipIcon,
  ServerIcon,
  ClockIcon,
  ExclamationTriangleIcon,
  CheckCircleIcon,
  ArrowTrendingUpIcon,
  ArrowTrendingDownIcon,
  ChartBarIcon
} from '@heroicons/react/24/outline';

import { apiService } from '@/lib/api';
import {
  AnalyticsData,
  TimeRange,
  DashboardFilters,
  MetricCard
} from '@/types/analytics';
import { UsageStats } from '@/types';
import {
  PROVIDER_COLORS,
  generateMetricCards,
  calculateProviderPerformance,
  calculateTokenDistribution,
  calculateAvgResponseTimes,
  calculateCostEfficiency,
  calculateSystemHealthScore,
  formatCurrency,
  formatNumber,
  getTimeRangeLabel
} from '@/lib/analytics';

interface AnalyticsDashboardProps {
  className?: string;
}

const TIME_RANGES: TimeRange[] = ['7d', '30d', '90d'];

export default function AnalyticsDashboard({ className }: AnalyticsDashboardProps) {
  const [filters, setFilters] = useState<DashboardFilters>({
    timeRange: '7d',
    providers: [],
    showInactive: false
  });
  
  const [selectedChart, setSelectedChart] = useState<string>('overview');

  // Fetch data with SWR for real-time updates
  const { data: usageStats, error: usageError } = useSWR(
    '/usage',
    () => apiService.getUsageStats(),
    { refreshInterval: 30000 }
  );

  const { data: analyticsData, error: analyticsError } = useSWR(
    `/analytics-${filters.timeRange}`,
    () => apiService.getAnalytics(parseInt(filters.timeRange.replace('d', ''))),
    { refreshInterval: 60000 }
  );

  const { data: providerData, error: providerError } = useSWR(
    `/analytics-providers-${filters.timeRange}`,
    () => apiService.getProviderAnalytics(parseInt(filters.timeRange.replace('d', ''))),
    { refreshInterval: 60000 }
  );

  const isLoading = !usageStats || !analyticsData;
  const hasError = usageError || analyticsError || providerError;

  // Process data for charts
  const metricCards = useMemo(() => {
    return usageStats ? generateMetricCards(usageStats) : [];
  }, [usageStats]);

  const providerPerformance = useMemo(() => {
    return usageStats ? calculateProviderPerformance(usageStats) : [];
  }, [usageStats]);

  const tokenDistribution = useMemo(() => {
    return usageStats ? calculateTokenDistribution(usageStats) : [];
  }, [usageStats]);

  const responseTimeData = useMemo(() => {
    return usageStats ? calculateAvgResponseTimes(usageStats) : [];
  }, [usageStats]);

  const costEfficiency = useMemo(() => {
    return usageStats ? calculateCostEfficiency(usageStats) : [];
  }, [usageStats]);

  const systemHealth = useMemo(() => {
    return usageStats ? calculateSystemHealthScore(usageStats) : { score: 0, status: 'poor' as const };
  }, [usageStats]);

  // Custom tooltip component
  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-white p-3 border border-gray-200 rounded-lg shadow-lg">
          <p className="font-medium text-gray-900">{label}</p>
          {payload.map((entry: any, index: number) => (
            <p key={index} style={{ color: entry.color }} className="text-sm">
              {entry.name}: {typeof entry.value === 'number' && entry.value < 1 
                ? formatCurrency(entry.value) 
                : formatNumber(entry.value)}
            </p>
          ))}
        </div>
      );
    }
    return null;
  };

  if (hasError) {
    return (
      <div className="p-6">
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <div className="flex items-center">
            <ExclamationTriangleIcon className="h-5 w-5 text-red-400" />
            <div className="ml-3">
              <p className="text-red-800">Failed to load analytics data</p>
              <p className="text-red-600 text-sm mt-1">Please check your connection and try again.</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className={`p-6 ${className}`}>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="max-w-7xl mx-auto"
      >
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Analytics Dashboard</h2>
            <p className="text-gray-500 mt-1">Real-time insights into your AI usage patterns</p>
          </div>
          
          {/* Time Range Selector */}
          <div className="mt-4 sm:mt-0">
            <div className="flex bg-gray-100 rounded-lg p-1">
              {TIME_RANGES.map((range) => (
                <button
                  key={range}
                  onClick={() => setFilters(prev => ({ ...prev, timeRange: range }))}
                  className={`px-3 py-1 text-sm font-medium rounded-md transition-colors ${
                    filters.timeRange === range
                      ? 'bg-white text-primary-600 shadow-sm'
                      : 'text-gray-600 hover:text-gray-900'
                  }`}
                >
                  {getTimeRangeLabel(range)}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* System Health Score */}
        <div className="mb-6">
          <div className="bg-white rounded-lg border border-gray-200 p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3">
                <div className={`w-3 h-3 rounded-full ${
                  systemHealth.status === 'excellent' ? 'bg-green-400' :
                  systemHealth.status === 'good' ? 'bg-blue-400' :
                  systemHealth.status === 'fair' ? 'bg-yellow-400' :
                  'bg-red-400'
                }`} />
                <div>
                  <p className="text-sm font-medium text-gray-600">System Health</p>
                  <p className="text-lg font-semibold text-gray-900 capitalize">
                    {systemHealth.status} ({systemHealth.score.toFixed(0)}%)
                  </p>
                </div>
              </div>
              <CheckCircleIcon className="h-8 w-8 text-green-500" />
            </div>
          </div>
        </div>

        {/* Metric Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          {metricCards.map((card, index) => (
            <motion.div
              key={card.title}
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: index * 0.1 }}
              className="bg-white p-6 rounded-lg border border-gray-200 hover:shadow-md transition-shadow"
            >
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <p className="text-sm font-medium text-gray-600">{card.title}</p>
                  <p className="text-2xl font-bold text-gray-900 mt-1">{card.value}</p>
                  {card.change && (
                    <div className="flex items-center mt-2">
                      {card.change.type === 'increase' ? (
                        <ArrowTrendingUpIcon className="h-4 w-4 text-green-500" />
                      ) : card.change.type === 'decrease' ? (
                        <ArrowTrendingDownIcon className="h-4 w-4 text-red-500" />
                      ) : null}
                      <span className={`text-sm ml-1 ${
                        card.change.type === 'increase' ? 'text-green-600' :
                        card.change.type === 'decrease' ? 'text-red-600' :
                        'text-gray-500'
                      }`}>
                        {card.change.value.toFixed(1)}%
                      </span>
                    </div>
                  )}
                </div>
                <div className={`${card.color}`}>
                  {card.icon === 'ChatBubbleLeftRightIcon' && <ChatBubbleLeftRightIcon className="h-8 w-8" />}
                  {card.icon === 'CurrencyDollarIcon' && <CurrencyDollarIcon className="h-8 w-8" />}
                  {card.icon === 'CpuChipIcon' && <CpuChipIcon className="h-8 w-8" />}
                  {card.icon === 'ServerIcon' && <ServerIcon className="h-8 w-8" />}
                </div>
              </div>
              {card.description && (
                <p className="text-xs text-gray-500 mt-2">{card.description}</p>
              )}
            </motion.div>
          ))}
        </div>

        {/* Charts Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* Provider Performance Chart */}
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            className="bg-white p-6 rounded-lg border border-gray-200"
          >
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Provider Performance</h3>
            <div style={{ width: '100%', height: 300 }}>
              <ResponsiveContainer>
                <BarChart data={providerPerformance}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="provider" />
                  <YAxis />
                  <Tooltip content={<CustomTooltip />} />
                  <Legend />
                  <Bar dataKey="requests" fill={PROVIDER_COLORS.groq} name="Requests" />
                  <Bar dataKey="avg_response_time" fill={PROVIDER_COLORS.together_ai} name="Avg Response Time (s)" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </motion.div>

          {/* Token Distribution Chart */}
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            className="bg-white p-6 rounded-lg border border-gray-200"
          >
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Token Usage Distribution</h3>
            <div style={{ width: '100%', height: 300 }}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie
                    data={tokenDistribution}
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    dataKey="tokens"
                    nameKey="provider"
                  >
                    {tokenDistribution.map((entry, index) => (
                      <Cell 
                        key={`cell-${index}`} 
                        fill={PROVIDER_COLORS[entry.provider] || PROVIDER_COLORS.default} 
                      />
                    ))}
                  </Pie>
                  <Tooltip content={<CustomTooltip />} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </motion.div>

          {/* Response Times Chart */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white p-6 rounded-lg border border-gray-200"
          >
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Average Response Times</h3>
            <div style={{ width: '100%', height: 300 }}>
              <ResponsiveContainer>
                <BarChart data={responseTimeData} layout="horizontal">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" />
                  <YAxis dataKey="provider" type="category" width={80} />
                  <Tooltip content={<CustomTooltip />} />
                  <Bar dataKey="avg_time" fill="#8B5CF6" name="Response Time (s)" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </motion.div>

          {/* Cost Efficiency Chart */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white p-6 rounded-lg border border-gray-200"
          >
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Cost Efficiency</h3>
            <div className="space-y-4">
              {costEfficiency.map((item, index) => (
                <div key={item.provider} className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div 
                      className="w-4 h-4 rounded-full"
                      style={{ backgroundColor: PROVIDER_COLORS[item.provider] }}
                    />
                    <span className="font-medium capitalize">{item.provider}</span>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-medium">{formatCurrency(item.cost_per_request)}</p>
                    <p className="text-xs text-gray-500">{item.efficiency_rating}</p>
                  </div>
                </div>
              ))}
            </div>
          </motion.div>
        </div>

        {/* Loading State */}
        {isLoading && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {[...Array(4)].map((_, index) => (
              <div key={index} className="bg-white p-6 rounded-lg border border-gray-200">
                <div className="animate-pulse">
                  <div className="h-4 bg-gray-200 rounded w-1/3 mb-4"></div>
                  <div className="h-64 bg-gray-100 rounded"></div>
                </div>
              </div>
            ))}
          </div>
        )}
      </motion.div>
    </div>
  );
}