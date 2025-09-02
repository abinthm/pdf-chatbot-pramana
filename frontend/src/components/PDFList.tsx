import React from 'react';
import { FileText, MessageSquare, Calendar } from 'lucide-react';
import { PDF } from '../types';

interface PDFListProps {
  pdfs: PDF[];
  onChatClick: (pdf: PDF) => void;
  isDark: boolean;
}

export const PDFList: React.FC<PDFListProps> = ({ pdfs, onChatClick, isDark }) => {
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  if (pdfs.length === 0) {
    return (
      <div className={`
        rounded-xl p-8 text-center transition-colors duration-200
        ${isDark ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'}
        shadow-lg border
      `}>
        <FileText className={`
          mx-auto h-16 w-16 mb-4
          ${isDark ? 'text-gray-600' : 'text-gray-400'}
        `} />
        <h3 className={`
          text-lg font-medium mb-2
          ${isDark ? 'text-gray-300' : 'text-gray-900'}
        `}>
          No PDFs uploaded yet
        </h3>
        <p className={`
          ${isDark ? 'text-gray-500' : 'text-gray-600'}
        `}>
          Upload your first PDF document to get started
        </p>
      </div>
    );
  }

  return (
    <div className={`
      rounded-xl p-6 transition-colors duration-200
      ${isDark ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'}
      shadow-lg border
    `}>
      <h2 className={`
        text-xl font-semibold mb-4
        ${isDark ? 'text-white' : 'text-gray-900'}
      `}>
        Uploaded Documents ({pdfs.length})
      </h2>

      <div className="space-y-3">
        {pdfs.map((pdf) => (
          <div
            key={pdf.id}
            className={`
              group p-4 rounded-lg border transition-all duration-200 hover:shadow-md
              ${isDark 
                ? 'bg-gray-700 border-gray-600 hover:bg-gray-650' 
                : 'bg-gray-50 border-gray-200 hover:bg-gray-100'
              }
            `}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-start space-x-3 flex-1 min-w-0">
                <div className={`
                  p-2 rounded-lg
                  ${isDark ? 'bg-blue-900/30' : 'bg-blue-100'}
                `}>
                  <FileText className="h-5 w-5 text-blue-600" />
                </div>
                
                <div className="flex-1 min-w-0">
                  <h3 className={`
                    font-medium truncate
                    ${isDark ? 'text-gray-200' : 'text-gray-900'}
                  `}>
                    {pdf.name}
                  </h3>
                  
                  <div className="flex items-center space-x-2 mt-1">
                    <Calendar className={`
                      h-3 w-3
                      ${isDark ? 'text-gray-500' : 'text-gray-400'}
                    `} />
                    <span className={`
                      text-xs
                      ${isDark ? 'text-gray-500' : 'text-gray-500'}
                    `}>
                      {formatDate(pdf.uploadDate)}
                    </span>
                  </div>
                </div>
              </div>

              <button
                onClick={() => onChatClick(pdf)}
                className={`
                  flex items-center space-x-2 px-4 py-2 rounded-lg
                  transition-all duration-200 font-medium text-sm
                  transform hover:scale-105 focus:outline-none focus:ring-2
                  ${isDark
                    ? 'bg-blue-600 hover:bg-blue-700 text-white focus:ring-blue-500'
                    : 'bg-blue-600 hover:bg-blue-700 text-white focus:ring-blue-500'
                  }
                `}
              >
                <MessageSquare className="h-4 w-4" />
                <span>Chat</span>
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};