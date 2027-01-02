import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5174,
    proxy: {
      '/sermon': 'http://127.0.0.1:8001',
      '/projection': 'http://127.0.0.1:8001',
      '/auth': 'http://127.0.0.1:8001'
    }
  }
});