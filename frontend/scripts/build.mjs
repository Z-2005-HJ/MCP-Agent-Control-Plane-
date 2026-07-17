import react from "@vitejs/plugin-react";
import { build } from "vite";

const outDir = process.env.FRONTEND_BUILD_OUT_DIR ?? "build-output";

try {
  await build({
    plugins: [react()],
    build: {
      outDir,
      emptyOutDir: false
    }
  });
} catch (error) {
  console.error(error);
  process.exitCode = 1;
}
