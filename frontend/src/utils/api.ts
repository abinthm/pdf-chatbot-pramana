import type { PDF, ChatResponse } from '../types';
import { createClient } from '@supabase/supabase-js';

// Backend API endpoint and paths
// In dev, we proxy "/api" to the real backend via vite.config.ts to avoid CORS.
const RAW_API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';
const UPLOAD_PATH = import.meta.env.VITE_API_UPLOAD_PATH || '/upload_pdf/';
const LIST_PDFS_PATH = import.meta.env.VITE_API_LIST_PATH || '/pdfs/';
const ASK_PATH = import.meta.env.VITE_API_ASK_PATH || '/ask/';

function normalizeBaseUrl(url: string): string {
  // Trim all trailing slashes so we can safely join paths
  return url.replace(/\/+$/, '');
}

function joinUrl(base: string, path: string): string {
  const normalizedBase = normalizeBaseUrl(base);
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  return `${normalizedBase}${normalizedPath}`;
}

const API_BASE_URL = normalizeBaseUrl(RAW_API_BASE_URL);

function toFrontEndPdf(raw: any): PDF {
  const id = raw?.id || raw?.pdf_id || raw?.document_id || raw?.uuid || '';
  const name = raw?.name || raw?.filename || raw?.file_name || raw?.original_filename || '';
  const uploadDate =
    raw?.uploadDate ||
    raw?.upload_date ||
    raw?.created_at ||
    raw?.timestamp ||
    new Date().toISOString();
  const size = raw?.size || raw?.bytes || raw?.file_size;
  const totalPages = raw?.total_pages || raw?.totalPages || raw?.processed_pages;
  const status = raw?.status;

  return { id, name, uploadDate, size, totalPages, status } as PDF;
}

function buildJsonHeaders(): Record<string, string> {
  return {
    'Content-Type': 'application/json',
    // Prevent ngrok browser warning interstitial which breaks JSON parsing
    'ngrok-skip-browser-warning': 'true',
  };
}

// Create Supabase client
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL;
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY;

export const supabase = createClient(
  supabaseUrl || 'https://your-project.supabase.co',
  supabaseAnonKey || 'your-anon-key'
);

// Mock data for demo purposes when backend is not available
// const mockPDFs: PDF[] = [];

export const api = {
  uploadPDF: async (file: File, _onProgress?: (progress: number) => void): Promise<PDF> => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(joinUrl(API_BASE_URL, UPLOAD_PATH), {
      method: 'POST',
      body: formData,
      headers: {
        // Avoid ngrok interstitials breaking responses
        'ngrok-skip-browser-warning': 'true',
      },
    });

    if (!response.ok) {
      throw new Error(`Failed to upload PDF: ${response.statusText}`);
    }

    const json = await response.json();
    return toFrontEndPdf(json);
  },

  getPDFs: async (): Promise<PDF[]> => {
    try {
      const response = await fetch(joinUrl(API_BASE_URL, LIST_PDFS_PATH), {
        headers: {
          'ngrok-skip-browser-warning': 'true',
        },
      });
      if (!response.ok) {
        if (response.status === 407 || response.statusText === 'Network Authentication Required') {
          throw new Error('Backend server requires authentication or is not accessible. Please check if your loca.lt tunnel is active and properly configured, or if a proxy requires authentication.');
        }
        // Try to include error details from the response
        let details = '';
        try {
          const errJson = await response.json();
          details = errJson?.detail || errJson?.message || '';
        } catch {
          // ignore
        }
        throw new Error(`Failed to fetch PDFs (${response.status}): ${response.statusText}${details ? ` - ${details}` : ''}`);
      }
      const json = await response.json();
      const items = Array.isArray(json) ? json : json?.items || json?.data || [];
      return (items as any[]).map(toFrontEndPdf);
    } catch (error) {
      if (error instanceof TypeError && error.message.includes('fetch')) {
        throw new Error('Cannot connect to backend server. Please ensure your loca.lt tunnel is running.');
      }
      throw error;
    }
  },

  askQuestion: async (
    question: string, 
    pdfId: string, 
    geminiModel?: string,
    matchCount?: number
  ): Promise<ChatResponse> => {
    try {
      const normalizedModel = geminiModel && !geminiModel.startsWith('models/')
        ? `models/${geminiModel}`
        : geminiModel;

      const response = await fetch(joinUrl(API_BASE_URL, ASK_PATH), {
        method: 'POST',
        headers: buildJsonHeaders(),
        body: JSON.stringify({
          question,
          pdf_id: pdfId,
          gemini_model: normalizedModel,
          match_count: matchCount,
        }),
      });

      const isJson = (response.headers.get('content-type') || '').includes('application/json');
      if (!response.ok) {
        let details = '';
        if (isJson) {
          try {
            const errJson = await response.json();
            details = errJson?.detail || errJson?.message || JSON.stringify(errJson);
          } catch {
            // ignore
          }
        } else {
          try {
            const text = await response.text();
            details = text?.slice(0, 300);
          } catch {
            // ignore
          }
        }
        throw new Error(`Failed to get answer (${response.status}): ${response.statusText}${details ? ` - ${details}` : ''}`);
      }

      // Return parsed JSON (if not JSON, this will throw and be caught below)
      return isJson ? response.json() : Promise.reject(new Error('Backend returned non-JSON response'));
    } catch (error) {
      if (error instanceof TypeError && error.message.includes('fetch')) {
        throw new Error('Cannot connect to backend server. Please ensure your tunnel is running and CORS is enabled.');
      }
      throw error as Error;
    }
  },

  askQuestionStream: async (
    question: string,
    pdfId: string,
    geminiModel?: string,
    matchCount?: number,
    onToken?: (token: string) => void,
    onMetadata?: (metadata: any) => void
  ): Promise<void> => {
    try {
      const normalizedModel = geminiModel && !geminiModel.startsWith('models/')
        ? `models/${geminiModel}`
        : geminiModel;

      const response = await fetch(joinUrl(API_BASE_URL, '/ask/stream/'), {
        method: 'POST',
        headers: buildJsonHeaders(),
        body: JSON.stringify({
          question,
          pdf_id: pdfId,
          gemini_model: normalizedModel,
          match_count: matchCount,
        }),
      });

      if (!response.ok) {
        let details = '';
        try {
          const errText = await response.text();
          details = errText.slice(0, 300);
        } catch {}
        throw new Error(`Failed to get stream (${response.status}): ${response.statusText}${details ? ` - ${details}` : ''}`);
      }

      if (!response.body) {
        throw new Error('Readable stream is not supported by your browser or backend.');
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        
        // Save the last element back to buffer (it might be incomplete)
        buffer = lines.pop() || '';

        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed || !trimmed.startsWith('data:')) continue;

          try {
            const dataStr = trimmed.substring(5).trim();
            if (!dataStr) continue;
            const parsed = JSON.parse(dataStr);
            
            if (parsed.type === 'metadata') {
              if (onMetadata) onMetadata(parsed);
            } else if (parsed.type === 'content') {
              if (onToken) onToken(parsed.text);
            } else if (parsed.type === 'error') {
              throw new Error(parsed.detail || 'Error during stream generation');
            }
          } catch (e) {
            console.error('Error parsing streaming data line:', trimmed, e);
          }
        }
      }
    } catch (error) {
      if (error instanceof TypeError && error.message.includes('fetch')) {
        throw new Error('Cannot connect to backend server. Please ensure your backend is running.');
      }
      throw error;
    }
  },
};