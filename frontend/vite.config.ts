import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The API's CORS and WebSocket origin allow-list only accepts port 5173.
export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
  },
})
