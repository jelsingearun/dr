import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 3000,
    proxy: {
      '/stats': { target: 'http://127.0.0.1:5000', changeOrigin: true, secure: false },
      '/video_feed': { target: 'http://127.0.0.1:5000', changeOrigin: true, secure: false },
      '/start-monitoring': { target: 'http://127.0.0.1:5000', changeOrigin: true, secure: false },
      '/stop-monitoring': { target: 'http://127.0.0.1:5000', changeOrigin: true, secure: false },
      '/reset': { target: 'http://127.0.0.1:5000', changeOrigin: true, secure: false },
      '/api': { target: 'http://127.0.0.1:5000', changeOrigin: true, secure: false }
    }
  }
})
