import React, { useState, useEffect } from 'react';
import { Header } from './components/Header';
import { PDFUpload } from './components/PDFUpload';
import { PDFList } from './components/PDFList';
import { ChatInterface } from './components/ChatInterface';
import { PDF } from './types';
import { api } from './utils/api';

function App() {
  const [pdfs, setPdfs] = useState<PDF[]>([]);
  const [selectedPdf, setSelectedPdf] = useState<PDF | null>(null);
  const [isDark, setIsDark] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string>('');

  // Initialize dark mode from localStorage
  useEffect(() => {
    const savedTheme = localStorage.getItem('theme');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    
    if (savedTheme === 'dark' || (!savedTheme && prefersDark)) {
      setIsDark(true);
      document.documentElement.classList.add('dark');
    } else {
      setIsDark(false);
      document.documentElement.classList.remove('dark');
    }
  }, []);

  // Load PDFs on mount
  useEffect(() => {
    loadPDFs();
  }, []);

  // Poll PDFs status in real-time if any document is in 'processing' or 'pending' state
  useEffect(() => {
    const hasProcessing = pdfs.some(pdf => pdf.status === 'processing' || pdf.status === 'pending');
    if (!hasProcessing) return;

    const interval = setInterval(async () => {
      try {
        const fetchedPdfs = await api.getPDFs();
        setPdfs(fetchedPdfs);
      } catch (err) {
        console.error('Error polling PDFs:', err);
      }
    }, 2500); // Poll every 2.5 seconds

    return () => clearInterval(interval);
  }, [pdfs]);

  const loadPDFs = async () => {
    try {
      setIsLoading(true);
      setError('');
      const fetchedPdfs = await api.getPDFs();
      setPdfs(fetchedPdfs);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load PDFs');
      console.error('Failed to load PDFs:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const toggleDarkMode = () => {
    setIsDark(prev => {
      const newDark = !prev;
      localStorage.setItem('theme', newDark ? 'dark' : 'light');
      
      if (newDark) {
        document.documentElement.classList.add('dark');
      } else {
        document.documentElement.classList.remove('dark');
      }
      
      return newDark;
    });
  };

  const handleUploadComplete = (pdf: PDF) => {
    setPdfs(prev => {
      // If the pdf is already in the list, update it, otherwise append
      const exists = prev.some(p => p.id === pdf.id);
      if (exists) {
        return prev.map(p => p.id === pdf.id ? pdf : p);
      }
      return [...prev, pdf];
    });
  };

  const handleChatClick = (pdf: PDF) => {
    setSelectedPdf(pdf);
  };

  const handleBackToList = () => {
    setSelectedPdf(null);
  };

  if (selectedPdf) {
    return (
      <div className={isDark ? 'dark' : ''}>
        <ChatInterface
          pdf={selectedPdf}
          onBack={handleBackToList}
          isDark={isDark}
        />
      </div>
    );
  }

  return (
    <div className={`min-h-screen transition-colors duration-200 ${
      isDark ? 'dark bg-gray-900' : 'bg-gray-50'
    }`}>
      <Header isDark={isDark} onToggleDarkMode={toggleDarkMode} />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="space-y-8">
          <PDFUpload onUploadComplete={handleUploadComplete} isDark={isDark} />
          
          {error && (
            <div className={`
              p-4 rounded-lg border
              ${isDark 
                ? 'bg-red-900/20 border-red-800 text-red-400' 
                : 'bg-red-50 border-red-200 text-red-800'
              }
            `}>
              <p className="text-sm">{error}</p>
              <button
                onClick={loadPDFs}
                className={`
                  mt-2 text-sm underline hover:no-underline
                  ${isDark ? 'text-red-300' : 'text-red-700'}
                `}
              >
                Try again
              </button>
            </div>
          )}

          {isLoading ? (
            <div className={`
              rounded-xl p-8 text-center
              ${isDark ? 'bg-gray-800' : 'bg-white'}
              shadow-lg border
              ${isDark ? 'border-gray-700' : 'border-gray-200'}
            `}>
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
              <p className={isDark ? 'text-gray-300' : 'text-gray-600'}>
                Loading your documents...
              </p>
            </div>
          ) : (
            <PDFList
              pdfs={pdfs}
              onChatClick={handleChatClick}
              isDark={isDark}
            />
          )}
        </div>
      </main>
    </div>
  );
}

export default App;