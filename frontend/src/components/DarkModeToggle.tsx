import React from 'react';
import { Moon, Sun } from 'lucide-react';

interface DarkModeToggleProps {
  isDark: boolean;
  onToggle: () => void;
}

export const DarkModeToggle: React.FC<DarkModeToggleProps> = ({ isDark, onToggle }) => {
  return (
    <button
      onClick={onToggle}
      className={`
        relative inline-flex h-10 w-20 items-center rounded-full
        transition-colors duration-200 ease-in-out focus:outline-none
        ${isDark ? 'bg-blue-600' : 'bg-gray-300'}
      `}
      aria-label="Toggle dark mode"
    >
      <span
        className={`
          inline-block h-8 w-8 transform rounded-full bg-white
          transition-transform duration-200 ease-in-out
          ${isDark ? 'translate-x-10' : 'translate-x-1'}
        `}
      >
        {isDark ? (
          <Moon className="h-5 w-5 text-blue-600 m-1.5" />
        ) : (
          <Sun className="h-5 w-5 text-yellow-500 m-1.5" />
        )}
      </span>
    </button>
  );
};