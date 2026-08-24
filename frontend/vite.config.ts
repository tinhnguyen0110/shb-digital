/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Backend base — canonical DUY NHẤT :8888 (D-38/D-74, CLAUDE.md §1), chủ port là backend,
// cấm mọc port mới. Override via VITE_API_PROXY_TARGET chỉ khi thật sự cần trỏ nơi khác.
const API_PROXY_TARGET = process.env.VITE_API_PROXY_TARGET ?? 'http://localhost:8888'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5555,
    // strictPort: 5555 bận mà im lặng nhảy cổng khác thì cả đội đo nhầm cửa sổ — thà nổ (T22-4).
    strictPort: true,
    proxy: {
      '/api': {
        target: API_PROXY_TARGET,
        changeOrigin: true,
        // SSE endpoint streams — keep the proxy connection open, don't buffer.
        ws: false,
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    // .archive/ giữ code bỏ đi (CLAUDE.md §2 mv thay rm) — KHÔNG chạy test/không tính coverage.
    exclude: ['**/node_modules/**', '**/dist/**', '**/.archive/**'],
  },
})
