import React, { useCallback, useState } from 'react';
import { Upload, FileText, CheckCircle, XCircle, Loader2 } from 'lucide-react';
import { api } from '../utils/api';
import { PDF, UploadProgress } from '../types';

interface PDFUploadProps {
  onUploadComplete: (pdf: PDF) => void;
  isDark: boolean;
}

export const PDFUpload: React.FC<PDFUploadProps> = ({ onUploadComplete, isDark }) => {
  const [isDragging, setIsDragging] = useState(false);
  const [uploads, setUploads] = useState<UploadProgress[]>([]);
  const [error, setError] = useState<string>('');

  const handleFiles = useCallback(async (files: FileList) => {
    const pdfFiles = Array.from(files).filter(file => file.type === 'application/pdf');
    
    if (pdfFiles.length === 0) {
      setError('Please select PDF files only.');
      return;
    }

    setError('');

    for (const file of pdfFiles) {
      const uploadId = `${file.name}-${Date.now()}`;
      const uploadProgress: UploadProgress = {
        fileName: file.name,
        progress: 0,
        status: 'uploading'
      };

      setUploads(prev => [...prev, uploadProgress]);

      try {
        const pdf = await api.uploadPDF(file, (progress) => {
          setUploads(prev => prev.map(upload => 
            upload.fileName === file.name 
              ? { ...upload, progress }
              : upload
          ));
        });

        setUploads(prev => prev.map(upload => 
          upload.fileName === file.name 
            ? { ...upload, status: 'complete', progress: 100 }
            : upload
        ));

        onUploadComplete(pdf);

        // Remove completed upload after delay
        setTimeout(() => {
          setUploads(prev => prev.filter(upload => upload.fileName !== file.name));
        }, 2000);

      } catch (err) {
        setUploads(prev => prev.map(upload => 
          upload.fileName === file.name 
            ? { ...upload, status: 'error' }
            : upload
        ));
        setError(`Failed to upload ${file.name}: ${err instanceof Error ? err.message : 'Unknown error'}`);
      }
    }
  }, [onUploadComplete]);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    handleFiles(e.dataTransfer.files);
  }, [handleFiles]);

  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      handleFiles(e.target.files);
    }
  }, [handleFiles]);

  return (
    <div className={`
      rounded-xl p-6 transition-colors duration-200
      ${isDark ? 'bg-gray-800' : 'bg-white'}
      shadow-lg border
      ${isDark ? 'border-gray-700' : 'border-gray-200'}
    `}>
      <h2 className={`
        text-xl font-semibold mb-4
        ${isDark ? 'text-white' : 'text-gray-900'}
      `}>
        Upload PDF Documents
      </h2>

      <div
        onDrop={handleDrop}
        onDragOver={(e) => e.preventDefault()}
        onDragEnter={() => setIsDragging(true)}
        onDragLeave={() => setIsDragging(false)}
        className={`
          border-2 border-dashed rounded-lg p-8 text-center transition-all duration-200
          ${isDragging
            ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
            : isDark
            ? 'border-gray-600 hover:border-gray-500'
            : 'border-gray-300 hover:border-gray-400'
          }
        `}
      >
        <Upload className={`
          mx-auto h-12 w-12 mb-4
          ${isDark ? 'text-gray-400' : 'text-gray-500'}
        `} />
        
        <p className={`
          text-lg font-medium mb-2
          ${isDark ? 'text-gray-200' : 'text-gray-900'}
        `}>
          Drop PDF files here, or click to browse
        </p>
        
        <p className={`
          text-sm
          ${isDark ? 'text-gray-400' : 'text-gray-600'}
        `}>
          Supports multiple PDF files
        </p>
        
        <input
          type="file"
          accept=".pdf"
          multiple
          onChange={handleFileSelect}
          className="hidden"
          id="pdf-upload"
        />
        
        <label
          htmlFor="pdf-upload"
          className={`
            inline-block mt-4 px-6 py-2 rounded-lg cursor-pointer
            transition-colors duration-200 font-medium
            ${isDark
              ? 'bg-blue-600 hover:bg-blue-700 text-white'
              : 'bg-blue-600 hover:bg-blue-700 text-white'
            }
          `}
        >
          Browse Files
        </label>
      </div>

      {error && (
        <div className={`
          mt-4 p-3 rounded-lg flex items-center space-x-2
          ${isDark ? 'bg-red-900/20 text-red-400' : 'bg-red-50 text-red-800'}
        `}>
          <XCircle className="h-5 w-5 flex-shrink-0" />
          <span className="text-sm">{error}</span>
        </div>
      )}

      {uploads.length > 0 && (
        <div className="mt-4 space-y-3">
          {uploads.map((upload, index) => (
            <div
              key={`${upload.fileName}-${index}`}
              className={`
                p-3 rounded-lg border transition-colors duration-200
                ${isDark ? 'bg-gray-700 border-gray-600' : 'bg-gray-50 border-gray-200'}
              `}
            >
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center space-x-2">
                  <FileText className="h-4 w-4 text-blue-600" />
                  <span className={`
                    text-sm font-medium truncate
                    ${isDark ? 'text-gray-200' : 'text-gray-900'}
                  `}>
                    {upload.fileName}
                  </span>
                </div>
                
                {upload.status === 'uploading' && (
                  <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
                )}
                {upload.status === 'complete' && (
                  <CheckCircle className="h-4 w-4 text-green-600" />
                )}
                {upload.status === 'error' && (
                  <XCircle className="h-4 w-4 text-red-600" />
                )}
              </div>
              
              <div className={`
                w-full h-2 rounded-full
                ${isDark ? 'bg-gray-600' : 'bg-gray-200'}
              `}>
                <div
                  className={`
                    h-2 rounded-full transition-all duration-300
                    ${upload.status === 'error'
                      ? 'bg-red-600'
                      : upload.status === 'complete'
                      ? 'bg-green-600'
                      : 'bg-blue-600'
                    }
                  `}
                  style={{ width: `${upload.progress}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};