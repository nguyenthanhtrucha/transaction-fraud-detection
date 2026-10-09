import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// base './' keeps the built SPA host-agnostic (works from any sub-path).
// The dev server runs on 8000; the backend API is a separate origin set via
// VITE_API_BASE_URL (see .env.example).
export default defineConfig({
  base: './',
  cacheDir: '../../.local/vite-cache',
  plugins: [react()],
  server: { port: 8000, strictPort: true, open: true },
  preview: { port: 8000, strictPort: true },
  build: {
    // Route-level lazy imports live in App.jsx and AppShell.jsx. Shared vendor
    // modules are split further so no production chunk exceeds 500 kB.
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            {
              name: 'vendor',
              test: /node_modules/,
              maxSize: 400_000,
              entriesAware: true,
              includeDependenciesRecursively: false,
            },
          ],
        },
      },
    },
  },
});
