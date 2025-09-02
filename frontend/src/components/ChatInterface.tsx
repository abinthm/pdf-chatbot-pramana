import React, { useState, useRef, useEffect } from 'react';
import { Send, ArrowLeft, Loader2, Settings } from 'lucide-react';
import { ChatMessage } from './ChatMessage';
import { ChatMessage as ChatMessageType, PDF, ChatResponse } from '../types';
import { api, supabase } from '../utils/api';

interface ChatInterfaceProps {
  pdf: PDF;
  onBack: () => void;
  isDark: boolean;
}

const GEMINI_MODELS = [
  { value: 'gemini-2.5-flash', label: 'Gemini 2.5 Flash (Fast)' },
  { value: 'gemini-1.5-flash', label: 'Gemini 1.5 Flash (Fast)' },
  { value: 'gemini-1.5-pro', label: 'Gemini 1.5 Pro (Accurate)' },
];

export const ChatInterface: React.FC<ChatInterfaceProps> = ({ pdf, onBack, isDark }) => {
  const [messages, setMessages] = useState<ChatMessageType[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [selectedModel, setSelectedModel] = useState(GEMINI_MODELS[0].value);
  const [showModelSelector, setShowModelSelector] = useState(false);
  const [error, setError] = useState<string>('');
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!inputValue.trim() || isLoading) return;

    const userMessage: ChatMessageType = {
      id: Date.now().toString(),
      type: 'user',
      content: inputValue,
      timestamp: new Date().toISOString(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);
    setError('');

    try {
      const response: ChatResponse = await api.askQuestion(
        inputValue,
        pdf.id,
        selectedModel,
        3 // matchCount
      );

      const botMessage: ChatMessageType = {
        id: (Date.now() + 1).toString(),
        type: 'bot',
        content: response.rag_answer || response.answer || 'No answer found.',
        timestamp: new Date().toISOString(),
        pdfName: response.pdfName,
        pageNumbers: response.pageNumbers,
        pageTexts: response.pageTexts,
        // Add a new property to hold image URLs (to be fetched below)
        images: [],
      };

      // If there are matches, fetch the image URLs from Supabase
      if (response.matches && response.matches.length > 0) {
        const pdfId = response.matches[0].pdf_id;
        const imageNames = response.matches.map((m: any) => `page_${String(m.page_number).padStart(3, '0')}.jpg`);
        const imageUrls: string[] = [];
        for (const imageName of imageNames) {
          const path = `${pdfId}/${imageName}`;
          console.log('Trying to fetch image:', path);
          const { data } = supabase
            .storage
            .from('pdfimg')
            .getPublicUrl(path);
          if (data && data.publicUrl) {
            imageUrls.push(data.publicUrl);
          }
        }
        botMessage.images = imageUrls;
      }

      setMessages(prev => [...prev, botMessage]);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to get answer');
      
      const errorMessage: ChatMessageType = {
        id: (Date.now() + 1).toString(),
        type: 'bot',
        content: 'Sorry, I encountered an error while processing your question. Please try again.',
        timestamp: new Date().toISOString(),
      };

      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e as any);
    }
  };

  return (
    <div className={`
      h-screen flex flex-col transition-colors duration-200
      ${isDark ? 'bg-gray-900' : 'bg-gray-50'}
    `}>
      {/* Header */}
      <div className={`
        flex items-center justify-between p-4 border-b
        ${isDark ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'}
      `}>
        <div className="flex items-center space-x-3">
          <button
            onClick={onBack}
            className={`
              p-2 rounded-lg transition-colors duration-200
              ${isDark ? 'hover:bg-gray-700' : 'hover:bg-gray-100'}
            `}
          >
            <ArrowLeft className="h-5 w-5" />
          </button>
          
          <div>
            <h2 className={`
              font-semibold truncate max-w-xs sm:max-w-md
              ${isDark ? 'text-white' : 'text-gray-900'}
            `}>
              {pdf.name}
            </h2>
            <p className={`
              text-sm
              ${isDark ? 'text-gray-400' : 'text-gray-600'}
            `}>
              Chat with PDF
            </p>
          </div>
        </div>

        <div className="relative">
          <button
            onClick={() => setShowModelSelector(!showModelSelector)}
            className={`
              flex items-center space-x-2 px-3 py-2 rounded-lg text-sm
              transition-colors duration-200
              ${isDark 
                ? 'bg-gray-700 hover:bg-gray-600 text-gray-200'
                : 'bg-gray-100 hover:bg-gray-200 text-gray-700'
              }
            `}
          >
            <Settings className="h-4 w-4" />
            <span className="hidden sm:inline">
              {GEMINI_MODELS.find(m => m.value === selectedModel)?.label.split(' ')[0]}
            </span>
          </button>

          {showModelSelector && (
            <div className={`
              absolute right-0 top-full mt-2 w-64 rounded-lg shadow-lg border z-10
              ${isDark ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'}
            `}>
              <div className="p-2">
                <p className={`
                  text-sm font-medium mb-2 px-2
                  ${isDark ? 'text-gray-200' : 'text-gray-900'}
                `}>
                  Select Gemini Model
                </p>
                {GEMINI_MODELS.map((model) => (
                  <button
                    key={model.value}
                    onClick={() => {
                      setSelectedModel(model.value);
                      setShowModelSelector(false);
                    }}
                    className={`
                      w-full text-left px-2 py-2 rounded text-sm transition-colors duration-200
                      ${selectedModel === model.value
                        ? isDark
                          ? 'bg-blue-600 text-white'
                          : 'bg-blue-600 text-white'
                        : isDark
                        ? 'hover:bg-gray-700 text-gray-200'
                        : 'hover:bg-gray-100 text-gray-900'
                      }
                    `}
                  >
                    {model.label}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4">
        <div className="max-w-4xl mx-auto">
          {messages.length === 0 ? (
            <div className="text-center mt-12">
              <div className={`
                mx-auto w-16 h-16 rounded-full flex items-center justify-center mb-4
                ${isDark ? 'bg-blue-600' : 'bg-blue-100'}
              `}>
                <Send className="h-8 w-8 text-blue-600" />
              </div>
              <h3 className={`
                text-xl font-semibold mb-2
                ${isDark ? 'text-gray-200' : 'text-gray-900'}
              `}>
                Start a conversation
              </h3>
              <p className={`
                ${isDark ? 'text-gray-400' : 'text-gray-600'}
              `}>
                Ask questions about the content in {pdf.name}
              </p>
            </div>
          ) : (
            <div className="space-y-1">
              {messages.map((message) => (
                <ChatMessage
                  key={message.id}
                  message={message}
                  isDark={isDark}
                />
              ))}
              
              {isLoading && (
                <div className="flex justify-start mb-4">
                  <div className={`
                    max-w-[80%] rounded-2xl px-4 py-3 shadow-sm
                    ${isDark ? 'bg-gray-700' : 'bg-white border border-gray-200'}
                  `}>
                    <div className="flex items-center space-x-2">
                      <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
                      <span className={`
                        text-sm
                        ${isDark ? 'text-gray-300' : 'text-gray-600'}
                      `}>
                        Thinking...
                      </span>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Error Message */}
      {error && (
        <div className={`
          mx-4 mb-2 p-3 rounded-lg
          ${isDark ? 'bg-red-900/20 text-red-400' : 'bg-red-50 text-red-800'}
        `}>
          <p className="text-sm">{error}</p>
        </div>
      )}

      {/* Input */}
      <div className={`
        p-4 border-t
        ${isDark ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'}
      `}>
        <form onSubmit={handleSubmit} className="max-w-4xl mx-auto">
          <div className="flex items-end space-x-2">
            <div className="flex-1">
              <textarea
                ref={inputRef}
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Ask a question about this PDF..."
                className={`
                  w-full resize-none rounded-lg border px-4 py-3 text-sm
                  transition-colors duration-200 focus:outline-none focus:ring-2
                  ${isDark
                    ? 'bg-gray-700 border-gray-600 text-gray-200 placeholder-gray-400 focus:ring-blue-500'
                    : 'bg-white border-gray-300 text-gray-900 placeholder-gray-500 focus:ring-blue-500'
                  }
                `}
                rows={1}
                style={{
                  minHeight: '44px',
                  maxHeight: '120px',
                }}
              />
            </div>
            
            <button
              type="submit"
              disabled={!inputValue.trim() || isLoading}
              className={`
                p-3 rounded-lg transition-all duration-200 
                focus:outline-none focus:ring-2 focus:ring-blue-500
                ${!inputValue.trim() || isLoading
                  ? isDark
                    ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                    : 'bg-gray-100 text-gray-400 cursor-not-allowed'
                  : 'bg-blue-600 hover:bg-blue-700 text-white transform hover:scale-105'
                }
              `}
            >
              <Send className="h-5 w-5" />
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};