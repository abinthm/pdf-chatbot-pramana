import React from 'react';
import { FileText, Bot } from 'lucide-react';
import { DarkModeToggle } from './DarkModeToggle';

interface HeaderProps {
  isDark: boolean;
  onToggleDarkMode: () => void;
}

export const Header: React.FC<HeaderProps> = ({ isDark, onToggleDarkMode }) => {
  return (
    <header className={`
      sticky top-0 z-50 border-b transition-colors duration-200
      ${isDark 
        ? 'bg-gray-900 border-gray-700' 
        : 'bg-white border-gray-200'
      }
    `}>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          <div className="flex items-center space-x-3">
            <div className="relative">
              <FileText className="h-8 w-8 text-blue-600" />
              <Bot className="h-4 w-4 text-blue-500 absolute -bottom-1 -right-1" />
            </div>
            <h1 className={`
              text-2xl font-bold bg-gradient-to-r from-blue-600 to-blue-800
              bg-clip-text text-transparent
            `}>
              PDF Chatbot
            </h1>
          </div>
          
          <DarkModeToggle isDark={isDark} onToggle={onToggleDarkMode} />
        </div>
      </div>
    </header>
  );
};