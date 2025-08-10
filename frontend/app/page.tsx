'use client';

import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import useSWR from 'swr';
import { 
  ChatBubbleLeftRightIcon,
  ChartBarIcon,
  FolderIcon,
  Cog6ToothIcon,
  HeartIcon,
  ExclamationTriangleIcon
} from '@heroicons/react/24/outline';

import ChatInterface from '@/components/ChatInterface';
import AnalyticsDashboard from '@/components/AnalyticsDashboard';
import { apiService } from '@/lib/api';
import { 
  ChatRequest, 
  ChatResponse, 
  Conversation, 
  ConversationSummary, 
  HealthStatus,
  UsageStats 
} from '@/types';

type Tab = 'chat' | 'analytics' | 'conversations' | 'settings';

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<Tab>('chat');
  const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Fetch system health and stats
  const { data: health, error: healthError } = useSWR('/health', () => apiService.getHealth(), {
    refreshInterval: 30000, // Refresh every 30 seconds
  });

  const { data: conversations, mutate: mutateConversations } = useSWR(
    '/conversations', 
    () => apiService.getConversations()
  );

  const { data: usageStats } = useSWR('/usage', () => apiService.getUsageStats(), {
    refreshInterval: 60000, // Refresh every minute
  });

  const handleSendMessage = async (request: ChatRequest): Promise<ChatResponse> => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await apiService.sendMessage(request);
      
      // Update current conversation
      if (response.conversation_id) {
        const updatedConversation = await apiService.getConversation(response.conversation_id);
        setCurrentConversation(updatedConversation);
        
        // Refresh conversations list
        mutateConversations();
      }
      
      return response;
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to send message';
      setError(errorMessage);
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const handleSelectConversation = async (conversationId: string) => {
    try {
      const conversation = await apiService.getConversation(conversationId);
      setCurrentConversation(conversation);
      setActiveTab('chat');
    } catch (err) {
      setError('Failed to load conversation');
    }
  };

  const handleNewConversation = () => {
    setCurrentConversation(null);
    setActiveTab('chat');
  };

  const tabs = [
    { id: 'chat' as Tab, name: 'Chat', icon: ChatBubbleLeftRightIcon },
    { id: 'analytics' as Tab, name: 'Analytics', icon: ChartBarIcon },
    { id: 'conversations' as Tab, name: 'History', icon: FolderIcon },
    { id: 'settings' as Tab, name: 'Settings', icon: Cog6ToothIcon },
  ];

  // System status indicator
  const getSystemStatus = () => {
    if (healthError) return { status: 'error', message: 'Connection error' };
    if (!health) return { status: 'loading', message: 'Checking...' };
    
    const healthyProviders = health.available_providers.length;
    const totalProviders = health.total_providers;
    
    if (healthyProviders === 0) {
      return { status: 'error', message: 'No providers available' };
    } else if (healthyProviders < totalProviders) {
      return { status: 'warning', message: `${healthyProviders}/${totalProviders} providers healthy` };
    } else {
      return { status: 'healthy', message: 'All systems operational' };
    }
  };

  const systemStatus = getSystemStatus();

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <div className="w-64 bg-white border-r border-gray-200 flex flex-col">
        {/* Logo/Header */}
        <div className="p-6 border-b border-gray-200">
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold text-sm">PS</span>
            </div>
            <div>
              <h1 className="text-lg font-semibold text-gray-900">Personal Sonnet</h1>
              <p className="text-xs text-gray-500">AI Assistant</p>
            </div>
          </div>
        </div>

        {/* System Status */}
        <div className="p-4 border-b border-gray-200">
          <div className="flex items-center space-x-2">
            <div className={`w-2 h-2 rounded-full ${
              systemStatus.status === 'healthy' ? 'bg-green-400' :
              systemStatus.status === 'warning' ? 'bg-yellow-400' :
              systemStatus.status === 'error' ? 'bg-red-400' :
              'bg-gray-400'
            }`} />
            <span className="text-xs text-gray-600">{systemStatus.message}</span>
          </div>
          
          {usageStats && (
            <div className="mt-2 text-xs text-gray-500">
              {usageStats.total_requests} requests • ${usageStats.total_cost.toFixed(4)}
            </div>
          )}
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4">
          <div className="space-y-1">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`w-full flex items-center space-x-3 px-3 py-2 text-sm font-medium rounded-lg transition-colors ${
                  activeTab === tab.id
                    ? 'bg-primary-100 text-primary-700'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`}
              >
                <tab.icon className="w-5 h-5" />
                <span>{tab.name}</span>
              </button>
            ))}
          </div>
        </nav>

        {/* New Chat Button */}
        <div className="p-4 border-t border-gray-200">
          <button
            onClick={handleNewConversation}
            className="w-full bg-primary-600 text-white py-2 px-4 rounded-lg text-sm font-medium hover:bg-primary-700 transition-colors"
          >
            New Conversation
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col">
        {/* Tab Content */}
        <main className="flex-1 overflow-hidden">
          {activeTab === 'chat' && (
            <ChatInterface
              conversation={currentConversation}
              onSendMessage={handleSendMessage}
              isLoading={isLoading}
              error={error}
            />
          )}
          
          {activeTab === 'analytics' && (
            <AnalyticsDashboard />
          )}
          
          {activeTab === 'conversations' && (
            <div className="p-6">
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="max-w-4xl"
              >
                <h2 className="text-2xl font-bold text-gray-900 mb-6">Conversation History</h2>
                
                {conversations && conversations.length > 0 ? (
                  <div className="space-y-4">
                    {conversations.map((conv) => (
                      <div
                        key={conv.conversation_id}
                        onClick={() => handleSelectConversation(conv.conversation_id)}
                        className="bg-white p-4 rounded-lg border border-gray-200 hover:border-primary-300 hover:shadow-sm cursor-pointer transition-all"
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex-1">
                            <h3 className="font-medium text-gray-900">
                              Conversation {conv.conversation_id.slice(0, 8)}...
                            </h3>
                            <p className="text-sm text-gray-500 mt-1">
                              {conv.message_count} messages • ${conv.total_cost.toFixed(4)} • 
                              {conv.total_tokens.toLocaleString()} tokens
                            </p>
                          </div>
                          <div className="text-right">
                            <p className="text-sm text-gray-500">
                              {new Date(conv.last_updated).toLocaleDateString()}
                            </p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="bg-white p-8 rounded-lg border border-gray-200 text-center">
                    <FolderIcon className="mx-auto h-12 w-12 text-gray-400" />
                    <h3 className="mt-2 text-lg font-medium text-gray-900">No Conversations Yet</h3>
                    <p className="mt-1 text-gray-500">Start a new conversation to see it here.</p>
                  </div>
                )}
              </motion.div>
            </div>
          )}
          
          {activeTab === 'settings' && (
            <div className="p-6">
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="max-w-4xl"
              >
                <h2 className="text-2xl font-bold text-gray-900 mb-6">Settings</h2>
                
                <div className="bg-white p-6 rounded-lg border border-gray-200">
                  <h3 className="text-lg font-medium text-gray-900 mb-4">System Information</h3>
                  
                  {health && (
                    <div className="space-y-4">
                      <div>
                        <h4 className="font-medium text-gray-700">Provider Status</h4>
                        <div className="mt-2 space-y-2">
                          {Object.entries(health.providers).map(([name, status]) => (
                            <div key={name} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                              <span className="font-medium">{name.replace('_', ' ')}</span>
                              <div className="flex items-center space-x-2">
                                {status.api_healthy ? (
                                  <span className="text-green-600 text-sm">✓ Healthy</span>
                                ) : (
                                  <span className="text-red-600 text-sm">✗ Unhealthy</span>
                                )}
                                {status.avg_response_time && (
                                  <span className="text-gray-500 text-sm">
                                    {status.avg_response_time.toFixed(2)}s
                                  </span>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                      
                      <div>
                        <h4 className="font-medium text-gray-700">Database</h4>
                        <div className="mt-2 p-3 bg-gray-50 rounded-lg">
                          <div className="flex items-center justify-between">
                            <span>Status</span>
                            <span className={health.database.status === 'healthy' ? 'text-green-600' : 'text-red-600'}>
                              {health.database.status}
                            </span>
                          </div>
                          <div className="flex items-center justify-between mt-1">
                            <span>Size</span>
                            <span className="text-gray-600">{health.database.size_mb.toFixed(2)} MB</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </motion.div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}