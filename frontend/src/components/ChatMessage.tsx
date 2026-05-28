import React, { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { ChevronDown, ChevronRight, ChevronLeft, FileText, User, Bot, X, ZoomIn, ZoomOut } from 'lucide-react';
import { ChatMessage as ChatMessageType } from '../types';

interface ChatMessageProps {
  message: ChatMessageType;
  isDark: boolean;
  onPageClick?: (pageNumber: number) => void;
}

export const ChatMessage: React.FC<ChatMessageProps> = ({ message, isDark, onPageClick }) => {
  const [expandedPages, setExpandedPages] = useState<Set<number>>(new Set());
  const [lightboxIndex, setLightboxIndex] = useState<number | null>(null);
  const [zoom, setZoom] = useState<number>(1);
  
  const togglePageExpansion = (pageNumber: number) => {
    const newExpanded = new Set(expandedPages);
    if (newExpanded.has(pageNumber)) {
      newExpanded.delete(pageNumber);
    } else {
      newExpanded.add(pageNumber);
    }
    setExpandedPages(newExpanded);
  };

  const formatTime = (timestamp: string) => {
    return new Date(timestamp).toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const isUser = message.type === 'user';
  const hasImages = !isUser && Array.isArray(message.images) && message.images.length > 0;

  const openLightbox = (index: number) => {
    setLightboxIndex(index);
    setZoom(1);
  };

  const closeLightbox = () => {
    setLightboxIndex(null);
    setZoom(1);
  };

  const showPrev = () => {
    if (!hasImages || lightboxIndex === null) return;
    const total = message.images!.length;
    setLightboxIndex((lightboxIndex - 1 + total) % total);
  };

  const showNext = () => {
    if (!hasImages || lightboxIndex === null) return;
    const total = message.images!.length;
    setLightboxIndex((lightboxIndex + 1) % total);
  };

  const zoomIn = () => setZoom(z => Math.min(4, Number((z + 0.25).toFixed(2))));
  const zoomOut = () => setZoom(z => Math.max(0.5, Number((z - 0.25).toFixed(2))));
  const resetZoom = () => setZoom(1);

  useEffect(() => {
    if (lightboxIndex === null) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') closeLightbox();
      if (e.key === 'ArrowLeft') showPrev();
      if (e.key === 'ArrowRight') showNext();
      if (e.key === '+') zoomIn();
      if (e.key === '-') zoomOut();
      if (e.key.toLowerCase() === '0') resetZoom();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [lightboxIndex]);

  return (
    <div className={`
      flex ${isUser ? 'justify-end' : 'justify-start'} mb-4
      animate-in slide-in-from-bottom-2 duration-300
    `}>
      <div className={`
        max-w-[80%] ${isUser ? 'order-2' : 'order-1'}
      `}>
        <div className="flex items-end space-x-2 mb-1">
          {!isUser && (
            <div className={`
              p-1.5 rounded-full
              ${isDark ? 'bg-blue-600' : 'bg-blue-100'}
            `}>
              <Bot className="h-4 w-4 text-blue-600" />
            </div>
          )}
          
          <div
            className={`
              rounded-2xl px-4 py-3 shadow-sm
              ${isUser
                ? isDark
                  ? 'bg-blue-600 text-white'
                  : 'bg-blue-600 text-white'
                : isDark
                ? 'bg-gray-700 text-gray-200'
                : 'bg-white text-gray-900 border border-gray-200'
              }
            `}
          >
            <div className="prose prose-sm max-w-none dark:prose-invert prose-headings:mt-0 prose-p:my-2 prose-ul:my-2 prose-ol:my-2 prose-li:my-0">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
            </div>
            
            {!isUser && message.pdfName && (
              <div className={`
                mt-3 pt-3 border-t text-xs
                ${isDark ? 'border-gray-600 text-gray-400' : 'border-gray-200 text-gray-600'}
              `}>
                <div className="flex items-center space-x-1 mb-1">
                  <FileText className="h-3 w-3" />
                  <span className="font-medium">{message.pdfName}</span>
                </div>
                
                {message.pageNumbers && message.pageNumbers.length > 0 && (
                  <div>
                    Found on page{message.pageNumbers.length > 1 ? 's' : ''}: {message.pageNumbers.join(', ')}
                  </div>
                )}
              </div>
            )}
          </div>

          {isUser && (
            <div className={`
              p-1.5 rounded-full
              ${isDark ? 'bg-gray-700' : 'bg-gray-100'}
            `}>
              <User className="h-4 w-4 text-gray-600" />
            </div>
          )}
        </div>

        <div className={`
          text-xs ml-8
          ${isDark ? 'text-gray-500' : 'text-gray-500'}
          ${isUser ? 'text-right' : 'text-left'}
        `}>
          {formatTime(message.timestamp)}
        </div>

        {!isUser && message.pageTexts && message.pageTexts.length > 0 && (
          <div className="mt-3 ml-8">
            <div className={`
              rounded-lg border
              ${isDark ? 'bg-gray-800 border-gray-600' : 'bg-gray-50 border-gray-200'}
            `}>
              {message.pageTexts.map((pageText) => (
                <div key={pageText.pageNumber} className="border-b border-gray-200 dark:border-gray-700 last:border-b-0">
                  <button
                    onClick={() => {
                      togglePageExpansion(pageText.pageNumber);
                      if (onPageClick) onPageClick(pageText.pageNumber);
                    }}
                    className={`
                      w-full p-3 flex items-center justify-between text-left
                      hover:bg-opacity-50 transition-colors duration-150
                      ${isDark ? 'hover:bg-gray-700' : 'hover:bg-gray-100'}
                    `}
                  >
                    <div className="flex items-center space-x-2">
                      <FileText className="h-4 w-4 text-blue-600" />
                      <span className={`
                        text-sm font-medium
                        ${isDark ? 'text-gray-200' : 'text-gray-900'}
                      `}>
                        Page {pageText.pageNumber} Text
                      </span>
                    </div>
                    
                    {expandedPages.has(pageText.pageNumber) ? (
                      <ChevronDown className="h-4 w-4" />
                    ) : (
                      <ChevronRight className="h-4 w-4" />
                    )}
                  </button>
                  
                  {expandedPages.has(pageText.pageNumber) && (
                    <div className={`
                      p-3 text-xs leading-relaxed border-t
                      ${isDark ? 'bg-gray-750 border-gray-600 text-gray-300' : 'bg-white border-gray-200 text-gray-700'}
                    `}>
                      <div className="whitespace-pre-wrap font-mono">
                        {pageText.text}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Page Images Gallery */}
        {hasImages && (
          <div className="mt-3 ml-8">
            <div className={`
              rounded-lg border p-3
              ${isDark ? 'bg-gray-800 border-gray-600' : 'bg-gray-50 border-gray-200'}
            `}>
              <div className={`
                text-xs font-medium mb-2
                ${isDark ? 'text-gray-300' : 'text-gray-700'}
              `}>
                Page images from the cited context
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                {message.images!.map((src, idx) => {
                  const targetPage = message.pageNumbers && message.pageNumbers[idx] ? message.pageNumbers[idx] : idx + 1;
                  return (
                    <button
                      key={`${src}-${idx}`}
                      type="button"
                      onClick={() => {
                        if (onPageClick) {
                          onPageClick(targetPage);
                        }
                      }}
                      className="block group focus:outline-none"
                      title={`Scroll to Page ${targetPage} in preview`}
                    >
                      <img
                        src={src}
                        alt={`Page ${targetPage}`}
                        className="w-full h-32 object-cover rounded-md border border-gray-200 dark:border-gray-700 group-hover:opacity-90 transition-all duration-200 group-hover:scale-[1.02] group-hover:border-blue-500/50"
                        loading="lazy"
                      />
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {/* Lightbox Modal */}
        {hasImages && lightboxIndex !== null && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80">
            {/* Close overlay */}
            <button
              type="button"
              aria-label="Close"
              onClick={closeLightbox}
              className="absolute inset-0 cursor-zoom-out"
            />

            <div className="relative max-w-[95vw] max-h-[90vh] w-full h-full flex items-center justify-center p-4">
              {/* Prev */}
              <button
                type="button"
                onClick={e => { e.stopPropagation(); showPrev(); }}
                className="absolute left-4 top-1/2 -translate-y-1/2 p-2 rounded-full bg-white/20 hover:bg-white/30 text-white"
                aria-label="Previous image"
              >
                <ChevronLeft className="h-6 w-6" />
              </button>

              {/* Next */}
              <button
                type="button"
                onClick={e => { e.stopPropagation(); showNext(); }}
                className="absolute right-4 top-1/2 -translate-y-1/2 p-2 rounded-full bg-white/20 hover:bg-white/30 text-white"
                aria-label="Next image"
              >
                <ChevronRight className="h-6 w-6" />
              </button>

              {/* Image viewport */}
              <div
                className="relative mx-auto max-w-[90vw] max-h-[80vh] overflow-auto rounded-lg shadow-lg"
                onClick={e => e.stopPropagation()}
              >
                <img
                  src={message.images![lightboxIndex]}
                  alt={`Page ${lightboxIndex + 1}`}
                  className="block object-contain"
                  style={{ transform: `scale(${zoom})`, transformOrigin: 'center center' }}
                  onDoubleClick={() => setZoom(z => (z === 1 ? 2 : 1))}
                />
              </div>

              {/* Controls */}
              <div className="absolute bottom-6 left-1/2 -translate-x-1/2 flex items-center gap-2">
                <button
                  type="button"
                  onClick={e => { e.stopPropagation(); zoomOut(); }}
                  className="px-3 py-2 rounded-md bg-white/20 hover:bg-white/30 text-white text-sm flex items-center gap-2"
                >
                  <ZoomOut className="h-4 w-4" />
                  Zoom out
                </button>
                <button
                  type="button"
                  onClick={e => { e.stopPropagation(); resetZoom(); }}
                  className="px-3 py-2 rounded-md bg-white/20 hover:bg-white/30 text-white text-sm"
                >
                  Reset
                </button>
                <button
                  type="button"
                  onClick={e => { e.stopPropagation(); zoomIn(); }}
                  className="px-3 py-2 rounded-md bg-white/20 hover:bg-white/30 text-white text-sm flex items-center gap-2"
                >
                  <ZoomIn className="h-4 w-4" />
                  Zoom in
                </button>
              </div>

              {/* Close button */}
              <button
                type="button"
                onClick={e => { e.stopPropagation(); closeLightbox(); }}
                className="absolute top-4 right-4 p-2 rounded-full bg-white/20 hover:bg-white/30 text-white"
                aria-label="Close"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};