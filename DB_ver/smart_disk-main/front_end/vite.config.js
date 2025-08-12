import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 5173, // 指定端口，防止默认端口冲突
    proxy: {
      '/process_command': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
      },
      '/check_session': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
      },
      '/get_device_code': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
        //rewrite: (path) => path.replace(/^\/api/, '') // 去掉 /api 前缀
      },
      '/check_auth': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
      },
      '/logout': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
      },
       '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
        //rewrite: (path) => path.replace(/^\/api/, '') // 去掉 /api 前缀
    },
     '/static': {
      target: 'http://localhost:5000',
      changeOrigin: true,
    }


    }
  }
})