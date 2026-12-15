import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// As regras e os casos de teste ficam fora de web/ (são compartilhados com a
// versão Python), por isso o servidor de desenvolvimento pode ler a pasta de cima.
export default defineConfig({
  plugins: [react()],
  server: { fs: { allow: [".."] } },
});
