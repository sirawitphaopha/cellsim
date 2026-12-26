import { mkdirSync, writeFileSync } from "node:fs";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { type Plugin, defineConfig } from "vite";

/** รับภาพหน้าจอตอนตรวจงาน มีเฉพาะเซิร์ฟเวอร์ทดสอบ ไม่ติดไปกับเว็บจริง */
function devshot(): Plugin {
  return {
    name: "devshot",
    apply: "serve",
    configureServer(server) {
      server.middlewares.use("/api/devshot", (req, res) => {
        let body = "";
        req.on("data", (c: Buffer) => (body += c.toString("latin1")));
        req.on("end", () => {
          const { name, data } = JSON.parse(body) as {
            name: string;
            data: string;
          };
          const file = `.shots/${name.replace(/[^\w-]/g, "")}.${data.startsWith("data:image/png") ? "png" : "jpg"}`;
          mkdirSync(".shots", { recursive: true });
          writeFileSync(file, Buffer.from(data.slice(data.indexOf(",") + 1), "base64"));
          res.end(file);
        });
      });
    },
  };
}

export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss(), devshot()],
  build: {
    target: "es2023",
    chunkSizeWarningLimit: 900,
    // หน้าแรก หน้าขับยานดำน้ำ และหน้าแยกชิ้น
    rolldownOptions: { input: ["index.html", "dive.html", "parts.html"] },
  },
});
