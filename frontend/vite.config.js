import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      injectRegister: 'auto',
      includeAssets: ['favicon.svg', 'pwa-icon.svg'],
      manifest: {
        name: 'SmartLivestock - AI Livestock Management',
        short_name: 'SmartLivestock',
        description: 'AI-Powered Livestock Health Monitoring and Disease Risk Management System',
        theme_color: '#020617',
        background_color: '#020617',
        display: 'standalone',
        orientation: 'portrait-primary',
        scope: '/',
        start_url: '/',
        icons: [
          {
            src: '/pwa-icon.svg',
            sizes: '192x192',
            type: 'image/svg+xml',
            purpose: 'any maskable'
          },
          {
            src: '/pwa-icon.svg',
            sizes: '512x512',
            type: 'image/svg+xml',
            purpose: 'any maskable'
          }
        ]
      },
      workbox: {
        // Cache application shell and static assets
        globPatterns: ['**/*.{js,css,html,ico,png,svg}'],
        // SPA offline navigation fallback: refresh on nested route works offline
        navigateFallback: '/index.html',
        navigateFallbackDenylist: [/^\/api/],
        // Do NOT cache authenticated API responses or sensitive data in service worker cache
        runtimeCaching: []
      },
      devOptions: {
        // Do not cache the Vite development server as a production application
        enabled: false
      }
    })
  ],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        secure: false,
      }
    }
  },
  preview: {
    port: 4173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        secure: false,
      }
    }
  }
})

