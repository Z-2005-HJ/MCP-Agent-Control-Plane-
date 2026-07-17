import react from "@vitejs/plugin-react";
import { createServer } from "vite";

const server = await createServer({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 5173
  }
});

await server.listen();
server.printUrls();
