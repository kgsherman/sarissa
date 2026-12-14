import { defineConfig } from 'vite';
import fs from 'node:fs';
import path from 'node:path';

// Dev-only helper: the page can POST a PNG of the canvas to /__shot?name=x and it is written to viz/shots/x.png.
// Used from the console as `await sarissa.shot('name')` to capture full-resolution frames for review.
const shots = () => ({
  name: 'sarissa-shots',
  apply: 'serve',
  configureServer(server) {
    server.middlewares.use('/__shot', (req, res) => {
      if (req.method !== 'POST') { res.statusCode = 405; res.end(); return; }
      const name = (new URL(req.url, 'http://localhost').searchParams.get('name') || 'shot').replace(/[^\w-]/g, '');
      const chunks = [];
      req.on('data', (c) => chunks.push(c));
      req.on('end', () => {
        const dir = path.resolve(import.meta.dirname, 'shots');
        fs.mkdirSync(dir, { recursive: true });
        fs.writeFileSync(path.join(dir, `${name}.png`), Buffer.concat(chunks));
        res.end('ok');
      });
    });
  },
});

// Relative base so the built site (npm run build -> dist/) works from any folder or static host.
export default defineConfig({
  base: './',
  plugins: [shots()],
  server: { host: '127.0.0.1' },
  build: { target: 'es2022', chunkSizeWarningLimit: 1500 },
});
