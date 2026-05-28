export interface PDF {
  id: string;
  name: string;
  uploadDate: string;
  size?: number;
  totalPages?: number;
  status?: string;
}

export interface ChatMessage {
  id: string;
  type: 'user' | 'bot';
  content: string;
  timestamp: string;
  pdfName?: string;
  pageNumbers?: number[];
  pageTexts?: Array<{
    pageNumber: number;
    text: string;
  }>;
  images?: string[]; // URLs of page images
}

export interface ChatResponse {
  // Direct answer string from backend (optional if using RAG)
  answer?: string;
  // RAG answer field from backend
  rag_answer?: string;
  // Optional metadata fields used by UI when provided by backend
  pageNumbers?: number[];
  pdfName?: string;
  pageTexts?: Array<{
    pageNumber: number;
    text: string;
  }>;
  // Matches returned by backend for context display
  matches?: Array<{
    pdf_id: string;
    page_number: number;
    answer?: string;
  }>;
}

export interface UploadProgress {
  fileName: string;
  progress: number;
  status: 'uploading' | 'complete' | 'error';
}