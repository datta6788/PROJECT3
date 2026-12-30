import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({mode}) => {
  const env = loadEnv(mode, '.', 'WYJ_');
  const target = env.WYJ_API_PROXY_TARGET || 'http://127.0.0.1:8000';
  const proxy = { '/api/v1': { target, changeOrigin: true } };
  return { plugins: [react()], server: { proxy }, preview: { proxy } };
});
