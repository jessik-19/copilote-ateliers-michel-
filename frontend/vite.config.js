import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    include: ['tests/**/*.test.{js,jsx}'],
    setupFiles: './tests/setup.js',
    // Les tests ne dépendent pas du fichier .env.local de chacun.
    env: { VITE_API_URL: 'http://api.test' },
  },
})
