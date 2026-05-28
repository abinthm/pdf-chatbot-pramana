import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  optimizeDeps: {
    exclude: ['lucide-react'],
  },
  server: {
    proxy: {
      // Use a relative base URL in the app ("/api") and proxy it to your backend
      '/api': {
        target: process.env.VITE_PROXY_TARGET || 'http://localhost:8000',
        changeOrigin: true,
        secure: true,
        headers: {
          // Avoid ngrok browser warning interstitial
          'ngrok-skip-browser-warning': 'true',
        },
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
      '/static': {
        target: process.env.VITE_PROXY_TARGET || 'http://localhost:8000',
        changeOrigin: true,
        secure: true,
      },
    },
  },
});
