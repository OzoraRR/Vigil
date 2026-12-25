// Build a local, self-contained preview without the workbench API.
import { build } from "vite";
import { readFile, mkdir, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL(".", import.meta.url));
const folder = new URL("../artifacts/", import.meta.url);
const result = await build({
  root,
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    write: false,
    cssCodeSplit: false,
    lib: { entry: "prototype.tsx", name: "VigilPreview", formats: ["iife"] },
  },
});
const output = [result].flat().flatMap((r) => r.output);
const js = output.find((o) => o.type === "chunk").code;
const css = output.find((o) => o.fileName.endsWith(".css")).source;
const page = await readFile(new URL("prototype.html", import.meta.url), "utf8");
const html = page
  .replace("</head>", () => "<style>" + css + "</style></head>")
  .replace(
    /<script type="module"[^>]*><\/script>/,
    () => "<script>" + js.replaceAll("</script", "<\\/script") + "</script>",
  );
await mkdir(folder, { recursive: true });
await writeFile(new URL("Vigil-Prototype.html", folder), html);
