import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // В разработке API отдаёт uvicorn на :8000, в Docker — тот же хост.
    proxy: { '/api': 'http://localhost:8000' },
  },
})
