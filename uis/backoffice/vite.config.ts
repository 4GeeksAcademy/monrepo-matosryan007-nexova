import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

// In dev, /api is proxied to the FastAPI service so no CORS setup is needed.
// Bound to 127.0.0.1 (IPv4 loopback, not exposed to the network) because the
// app handles customer data; "localhost" may resolve to IPv6 only on Windows.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: '127.0.0.1',
    port: 5174,
    strictPort: true,
    open: true,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/auth': 'http://127.0.0.1:8000',
      '/users': 'http://127.0.0.1:8000',
      '/profiles': 'http://127.0.0.1:8000',
    },
  },
});
