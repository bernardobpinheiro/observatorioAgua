import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// GitHub Pages de projeto fica em https://<usuario>.github.io/<repo>/,
// não na raiz — sem isso os caminhos dos assets (JS/CSS) quebram em produção.
export default defineConfig({
  plugins: [react()],
  base: "/observatorioAgua/",
})
