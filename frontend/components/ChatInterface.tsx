'use client';

import React, { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  PaperAirplaneIcon, 
  SparklesIcon,
  ClockIcon,
  CurrencyDollarIcon,
  CpuChipIcon,
  ExclamationTriangleIcon,
  CheckCircleIcon
} from '@heroicons/react/24/outline';
import { ChatRequest, ChatResponse, Message, Conversation, Provider, Priority, ComplexityHint } from '@/types';
import { formatCurrency, formatTokens, formatTime } from '@/lib/utils';

interface ChatInterfaceProps {
  conversation: Conversation | null;
  onSendMessage: (request: ChatRequest) => Promise<ChatResponse>;
  isLoading: boolean;
  error: string | null;
}

export default function ChatInterface({ 
  conversation, 
  onSendMessage, 
  isLoading, 
  error 
}: ChatInterfaceProps) {
  const [message, setMessage] = useState('');
  const [selectedProvider, setSelectedProvider] = useState<Provider | ''>('');
  const [priority, setPriority] = useState<Priority>('balanced');
  const [complexityHint, setComplexityHint] = useState<ComplexityHint>('normal');
  const [showSettings, setShowSettings] = useState(false);
  const [temperature, setTemperature] = useState(0.7);
  const [maxTokens, setMaxTokens] = useState(1024);
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [conversation?.messages]);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = textareaRef.current.scrollHeight + 'px';
    }
  }, [message]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim() || isLoading) return;

    const request: ChatRequest = {
      message: message.trim(),
      conversation_id: conversation?.id,
      preferred_provider: selectedProvider || undefined,
      priority,
      complexity_hint: complexityHint,
      temperature,
      max_tokens: maxTokens,
      enable_fallback: true
    };

    try {
      await onSendMessage(request);
      setMessage('');
    } catch (err) {
      console.error('Failed to send message:', err);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const getProviderIcon = (provider: string) => {
    switch (provider) {
      case 'together_ai': return '🤖';
      case 'groq': return '⚡';
      case 'openai': return '🧠';
      default: return '🤖';
    }
  };

  const getProviderColor = (provider: string) => {
    switch (provider) {
      case 'together_ai': return 'bg-blue-100 text-blue-800';
      case 'groq': return 'bg-purple-100 text-purple-800';
      case 'openai': return 'bg-green-100 text-green-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <div className="flex flex-col h-full bg-white">
      {/* Header */}
      <div className="flex-shrink-0 border-b border-gray-200 bg-white p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="flex items-center space-x-2">
              <SparklesIcon className="h-6 w-6 text-primary-600" />
              <h1 className="text-xl font-semibold text-gray-900">
                Personal Sonnet System
              </h1>
            </div>
            {conversation && (
              <div className="text-sm text-gray-500">
                {conversation.messages.length} messages • {formatCurrency(conversation.total_cost)}
              </div>
            )}
          </div>
          
          <button
            onClick={() => setShowSettings(!showSettings)}
            className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <CpuChipIcon className="h-5 w-5" />
          </button>
        </div>

        {/* Settings Panel */}
        <AnimatePresence>
          {showSettings && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="mt-4 p-4 bg-gray-50 rounded-lg"
            >
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Provider
                  </label>
                  <select
                    value={selectedProvider}
                    onChange={(e) => setSelectedProvider(e.target.value as Provider)}
                    className="w-full rounded-lg border-gray-300 text-sm focus:border-primary-500 focus:ring-primary-500"
                  >
                    <option value="">Auto-select</option>
                    <option value="groq">⚡ Groq (Fastest)</option>
                    <option value="together_ai">🤖 Together AI (Balanced)</option>
                    <option value="openai">🧠 OpenAI (Premium)</option>
                  </select>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Priority
                  </label>
                  <select
                    value={priority}
                    onChange={(e) => setPriority(e.target.value as Priority)}
                    className="w-full rounded-lg border-gray-300 text-sm focus:border-primary-500 focus:ring-primary-500"
                  >
                    <option value="cost">💰 Cost</option>
                    <option value="balanced">⚖️ Balanced</option>
                    <option value="speed">⚡ Speed</option>
                    <option value="quality">✨ Quality</option>
                  </select>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Complexity
                  </label>
                  <select
                    value={complexityHint}
                    onChange={(e) => setComplexityHint(e.target.value as ComplexityHint)}
                    className="w-full rounded-lg border-gray-300 text-sm focus:border-primary-500 focus:ring-primary-500"
                  >
                    <option value="simple">📝 Simple</option>
                    <option value="normal">💬 Normal</option>
                    <option value="complex">🧮 Complex</option>
                    <option value="coding">💻 Coding</option>
                  </select>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {!conversation || conversation.messages.length === 0 ? (
          <div className="text-center py-12">
            <SparklesIcon className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-2 text-lg font-medium text-gray-900">
              Start a conversation
            </h3>
            <p className="mt-1 text-gray-500">
              Ask me anything - I'll route to the best AI provider for your needs.
            </p>
          </div>
        ) : (
          <AnimatePresence initial={false}>
            {conversation.messages.map((msg, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div className={`max-w-3xl rounded-lg p-4 ${
                  msg.role === 'user' 
                    ? 'bg-primary-600 text-white' 
                    : 'bg-gray-100 text-gray-900'
                }`}>
                  {/* Message content */}
                  <div className="prose prose-sm max-w-none">
                    <div className="whitespace-pre-wrap">{msg.content}</div>
                  </div>
                  
                  {/* Message metadata */}
                  {msg.role === 'assistant' && (
                    <div className="mt-3 pt-3 border-t border-gray-200 flex flex-wrap items-center gap-3 text-xs text-gray-500">
                      {msg.provider && (
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${getProviderColor(msg.provider)}`}>
                          {getProviderIcon(msg.provider)} {msg.provider.replace('_', ' ')}
                        </span>
                      )}
                      
                      {msg.response_time && (
                        <span className="flex items-center gap-1">
                          <ClockIcon className="h-3 w-3" />
                          {formatTime(msg.response_time)}
                        </span>
                      )}
                      
                      {msg.cost && (
                        <span className="flex items-center gap-1">
                          <CurrencyDollarIcon className="h-3 w-3" />
                          {formatCurrency(msg.cost)}
                        </span>
                      )}
                      
                      {msg.tokens_used && (
                        <span className="flex items-center gap-1">
                          <CpuChipIcon className="h-3 w-3" />
                          {formatTokens(msg.tokens_used.total_tokens)}
                        </span>
                      )}
                      
                      {msg.attempts && msg.attempts > 1 && (
                        <span className="flex items-center gap-1 text-orange-600">
                          <ExclamationTriangleIcon className="h-3 w-3" />
                          {msg.attempts} attempts
                        </span>
                      )}
                    </div>
                  )}
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
        )}
        
        {/* Loading indicator */}
        {isLoading && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex justify-start"
          >
            <div className="bg-gray-100 rounded-lg p-4 max-w-xs">
              <div className="flex items-center space-x-2">
                <div className="flex space-x-1">
                  <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                  <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                  <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                </div>
                <span className="text-sm text-gray-500">Thinking...</span>
              </div>
            </div>
          </motion.div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      {/* Error message */}
      {error && (
        <div className="flex-shrink-0 mx-4 mb-4">
          <div className="bg-red-50 border border-red-200 rounded-lg p-3">
            <div className="flex">
              <ExclamationTriangleIcon className="h-5 w-5 text-red-400" />
              <div className="ml-3">
                <p className="text-sm text-red-800">{error}</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Input form */}
      <div className="flex-shrink-0 border-t border-gray-200 bg-white p-4">
        <form onSubmit={handleSubmit} className="flex space-x-3">
          <div className="flex-1">
            <textarea
              ref={textareaRef}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask me anything..."
              rows={1}
              className="w-full resize-none rounded-lg border-gray-300 text-sm focus:border-primary-500 focus:ring-primary-500 max-h-32"
              disabled={isLoading}
            />
          </div>
          <button
            type="submit"
            disabled={isLoading || !message.trim()}
            className="flex-shrink-0 inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-lg shadow-sm text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            <PaperAirplaneIcon className="h-4 w-4" />
          </button>
        </form>
        
        <div className="mt-2 flex items-center justify-between text-xs text-gray-500">
          <div>
            Press Enter to send, Shift+Enter for new line
          </div>
          <div className="flex items-center space-x-3">
            <span>Temperature: {temperature}</span>
            <span>Max tokens: {maxTokens.toLocaleString()}</span>
          </div>
        </div>
      </div>
    </div>
  );
}