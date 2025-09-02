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
        target: process.env.VITE_PROXY_TARGET || 'https://2f77c2869e20.ngrok-free.app',
        changeOrigin: true,
        secure: true,
        headers: {
          // Avoid ngrok browser warning interstitial
          'ngrok-skip-browser-warning': 'true',
        },
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
});
