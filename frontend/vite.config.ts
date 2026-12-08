import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig(({ command, mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const port = parseInt(env.VITE_PORT || process.env.PORT || '3000', 10)
  const apiUrl = env.VITE_API_URL?.trim()
  if (command === 'build' && !apiUrl) {
    throw new Error('Set VITE_API_URL to the backend origin (or / behind a same-origin API proxy).')
  }
  if (apiUrl && apiUrl !== '/') {
    const url = new URL(apiUrl)
    const protocolAllowed = url.protocol === 'https:' || (command === 'serve' && url.protocol === 'http:')
    if (!protocolAllowed || url.username || url.password || url.pathname !== '/' || url.search || url.hash) {
      throw new Error('VITE_API_URL must be a backend origin without credentials, path, query or fragment. Builds require HTTPS.')
    }
  }

  return {
    plugins: [react()],
    server: {
      port: port,
      host: true,
      proxy: {
        '/api': {
          target: env.LOCAL_API_PROXY_TARGET || 'http://127.0.0.1:8000',
          changeOrigin: true,
        }
      }
    }
  }
})
