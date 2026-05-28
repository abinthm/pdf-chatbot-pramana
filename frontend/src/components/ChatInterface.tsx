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

  const [documentPages, setDocumentPages] = useState<string[]>([]);
  const [activePageNumber, setActivePageNumber] = useState<number | null>(null);

  // Pre-fetch all page image URLs
  useEffect(() => {
    if (pdf && pdf.id) {
      const urls: string[] = [];
      const total = pdf.totalPages || 0;
      const useSupabase = !!import.meta.env.VITE_SUPABASE_URL;
      const azureUrl = import.meta.env.VITE_AZURE_STORAGE_URL;
      const gcsBucket = import.meta.env.VITE_GCS_BUCKET_URL;
      for (let i = 1; i <= total; i++) {
        const imageName = `page_${String(i).padStart(3, '0')}.jpg`;
        if (useSupabase) {
          const path = `${pdf.id}/${imageName}`;
          const { data } = supabase.storage.from('pdfimg').getPublicUrl(path);
          if (data && data.publicUrl) {
            urls.push(data.publicUrl);
          }
        } else if (azureUrl) {
          urls.push(`${azureUrl}/pdfimg/${pdf.id}/${imageName}`);
        } else if (gcsBucket) {
          urls.push(`${gcsBucket}/pdfimg/${pdf.id}/${imageName}`);
        } else {
          urls.push(`/static/pdfimg/${pdf.id}/${imageName}`);
        }
      }
      setDocumentPages(urls);
    }
  }, [pdf]);

  // Smooth scroll right pane when active page changes
  useEffect(() => {
    if (activePageNumber !== null) {
      const element = document.getElementById(`pdf-page-${activePageNumber}`);
      if (element) {
        element.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }
  }, [activePageNumber]);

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

    const botMessageId = (Date.now() + 1).toString();
    const botMessage: ChatMessageType = {
      id: botMessageId,
      type: 'bot',
      content: '',
      timestamp: new Date().toISOString(),
      images: [],
    };

    setMessages(prev => [...prev, botMessage]);

    try {
      let isFirstToken = true;
      await api.askQuestionStream(
        inputValue,
        pdf.id,
        selectedModel,
        3, // matchCount
        // onToken
        (token) => {
          if (isFirstToken) {
            setIsLoading(false);
            isFirstToken = false;
          }
          setMessages(prev => prev.map(msg => {
            if (msg.id === botMessageId) {
              return {
                ...msg,
                content: msg.content + token,
              };
            }
            return msg;
          }));
        },
        // onMetadata
        (metadata) => {
          const matches = metadata.matches || [];
          let imageUrls: string[] = [];
          
          if (matches.length > 0) {
            const pdfId = matches[0].pdf_id;
            const useSupabase = !!import.meta.env.VITE_SUPABASE_URL;
            const azureUrl = import.meta.env.VITE_AZURE_STORAGE_URL;
            const gcsBucket = import.meta.env.VITE_GCS_BUCKET_URL;
            const imageNames = matches.map((m: any) => `page_${String(m.page_number).padStart(3, '0')}.jpg`);
            for (const imageName of imageNames) {
              if (useSupabase) {
                const path = `${pdfId}/${imageName}`;
                console.log('Fetching public url for:', path);
                const { data } = supabase.storage.from('pdfimg').getPublicUrl(path);
                if (data && data.publicUrl) {
                  imageUrls.push(data.publicUrl);
                }
              } else if (azureUrl) {
                imageUrls.push(`${azureUrl}/pdfimg/${pdfId}/${imageName}`);
              } else if (gcsBucket) {
                imageUrls.push(`${gcsBucket}/pdfimg/${pdfId}/${imageName}`);
              } else {
                imageUrls.push(`/static/pdfimg/${pdfId}/${imageName}`);
              }
            }
          }

          setMessages(prev => prev.map(msg => {
            if (msg.id === botMessageId) {
              // Construct citation fields expected by ChatMessage
              const pageNumbers = matches.map((m: any) => m.page_number || m.page_start);
              const pageTexts = matches.map((m: any) => ({
                pageNumber: m.page_number || m.page_start || 1,
                text: m.answer || m.text || '',
              }));
              return {
                ...msg,
                pdfName: pdf.name,
                pageNumbers: pageNumbers.length > 0 ? pageNumbers : undefined,
                pageTexts: pageTexts.length > 0 ? pageTexts : undefined,
                images: imageUrls,
              };
            }
            return msg;
          }));
        }
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to get answer');
      
      setMessages(prev => prev.map(msg => {
        if (msg.id === botMessageId) {
          return {
            ...msg,
            content: 'Sorry, I encountered an error while processing your question. Please try again.',
          };
        }
        return msg;
      }));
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

      {/* Main Split Container */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Pane: Chat Feed */}
        <div className={`
          flex-1 flex flex-col overflow-hidden border-r
          ${isDark ? 'border-gray-800 bg-gray-900' : 'border-gray-200 bg-gray-50'}
        `}>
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
                      onPageClick={(pageNum) => setActivePageNumber(pageNum)}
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

        {/* Right Pane: Document Canvas */}
        <div className={`
          hidden md:flex w-1/2 flex-col overflow-hidden
          ${isDark ? 'bg-gray-950 border-gray-800' : 'bg-gray-100 border-gray-200'}
        `}>
          {/* Viewer Header */}
          <div className={`
            p-3 border-b flex items-center justify-between
            ${isDark ? 'bg-gray-900/80 border-gray-800 text-gray-200' : 'bg-gray-50 border-gray-200 text-gray-700'}
          `}>
            <span className="text-sm font-medium">Document Preview ({pdf.totalPages || 0} pages)</span>
            {activePageNumber !== null && (
              <span className={`text-xs px-2 py-0.5 rounded-full ${isDark ? 'bg-blue-900/40 text-blue-300' : 'bg-blue-100 text-blue-700'}`}>
                Viewing Page {activePageNumber}
              </span>
            )}
          </div>

          {/* Pages Viewport */}
          <div className="flex-1 overflow-y-auto p-6 space-y-6">
            {documentPages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center p-6">
                <Loader2 className="h-8 w-8 animate-spin text-blue-600 mb-4" />
                <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-500'}`}>
                  Preparing document pages...
                </p>
              </div>
            ) : (
              documentPages.map((url, index) => {
                const pageNumber = index + 1;
                const isActive = activePageNumber === pageNumber;
                return (
                  <div
                    key={pageNumber}
                    id={`pdf-page-${pageNumber}`}
                    onClick={() => setActivePageNumber(pageNumber)}
                    className={`
                      relative group cursor-pointer transition-all duration-300 ease-out rounded-xl border-2 p-1 overflow-hidden
                      ${isActive
                        ? isDark
                          ? 'border-blue-500 bg-blue-950/20 shadow-lg shadow-blue-500/10 scale-[1.02]'
                          : 'border-blue-600 bg-blue-50 shadow-xl shadow-blue-500/10 scale-[1.02]'
                        : isDark
                          ? 'border-gray-800 hover:border-gray-700 bg-gray-900 hover:scale-[1.005]'
                          : 'border-gray-200 hover:border-gray-300 bg-white hover:scale-[1.005]'
                      }
                    `}
                  >
                    {/* Glowing pulse ring around active page */}
                    {isActive && (
                      <div className="absolute inset-0 border border-blue-400 rounded-lg animate-pulse pointer-events-none" />
                    )}

                    {/* Page tag */}
                    <div className={`
                      absolute top-3 left-3 z-10 text-xs font-semibold px-2.5 py-1 rounded-md shadow-sm transition-colors duration-200
                      ${isActive
                        ? 'bg-blue-600 text-white'
                        : isDark
                          ? 'bg-gray-800/90 text-gray-300 group-hover:bg-gray-700'
                          : 'bg-gray-100/90 text-gray-600 group-hover:bg-gray-200'
                      }
                    `}>
                      Page {pageNumber}
                    </div>

                    {/* Page Image */}
                    <div className="w-full flex justify-center bg-gray-500/5 rounded-lg overflow-hidden">
                      <img
                        src={url}
                        alt={`Page ${pageNumber}`}
                        className="max-w-full h-auto object-contain transition-transform duration-500 group-hover:scale-[1.01]"
                        loading="lazy"
                      />
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>
    </div>
  );
};