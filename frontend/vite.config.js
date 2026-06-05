import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/route': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/alternatives': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/nodes': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/edges': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      }
    }
  }
})
