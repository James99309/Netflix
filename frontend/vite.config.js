import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// S8 perf: manual vendor chunks 让 echarts / x6 / amap 各自独立, 路由 chunk 只剩业务代码
// 三个 vendor 都是大块且基本不更新, 浏览器缓存命中率高 → 首屏只下载一次, 后续路由零额外字节
function vendorChunk(id) {
  if (!id.includes('node_modules')) return null
  if (id.includes('/echarts/') || id.includes('/vue-echarts/') || id.includes('/zrender/'))
    return 'vendor-echarts'
  if (id.includes('/@antv/x6'))
    return 'vendor-x6'
  if (id.includes('/lucide-vue-next/'))
    return 'vendor-lucide'
  return null
}

export default defineConfig({
  plugins: [vue()],
  build: {
    rollupOptions: {
      output: {
        manualChunks: vendorChunk,
      },
    },
    // 调大警告阈值: 拆分后 echarts vendor 可能 ~400KB, x6 vendor ~250KB, 都是合理范围
    chunkSizeWarningLimit: 600,
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:5001',
        changeOrigin: true,
      },
      '/uploads': {
        target: 'http://localhost:5001',
        changeOrigin: true,
      },
    },
  },
})
